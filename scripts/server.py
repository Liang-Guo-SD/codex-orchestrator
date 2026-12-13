"""Dispatch independent Pi reviews over MCP stdio."""
import asyncio
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from uuid import uuid4

from mcp.server.mcpserver import MCPServer

server = MCPServer("codex-orchestrator")
runs = {}
tasks = set()


async def review(run, prompt, timeout_s):
    binary = shutil.which("pi") or str(Path.home() / ".local/bin/pi")
    try:
        with TemporaryDirectory(prefix="codex-pi-") as workspace:
            process = await asyncio.create_subprocess_exec(
                binary, "-p", "--no-session", "--no-tools", "--no-extensions",
                "--no-mcp", "--no-skills", "--no-prompt-templates",
                "--no-context-files", "--no-approve", "Task supplied by Codex:\n" + prompt,
                cwd=workspace, stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
            )
            try:
                output, _ = await asyncio.wait_for(process.communicate(), timeout_s)
            except (TimeoutError, asyncio.CancelledError):
                if process.returncode is None:
                    process.kill()
                await process.wait()
                raise
            run.update(
                status="completed" if process.returncode == 0 else "failed",
                exit_code=process.returncode, output=output.decode(errors="replace"),
            )
    except TimeoutError:
        run.update(status="timeout", output="")
    except OSError as error:
        run.update(status="failed", output=str(error))


@server.tool()
async def dispatch_worker(prompt: str, timeout_s: int = 300) -> dict:
    """Start a fresh Pi review with no tools. Supply only deidentified evidence."""
    if not prompt.strip() or len(os.fsencode(prompt)) > 60_000:
        raise ValueError("Provide a nonempty prompt under 60,001 bytes.")
    if not 1 <= timeout_s <= 1800:
        raise ValueError("timeout_s must be between 1 and 1800.")
    run_id = uuid4().hex
    run = runs[run_id] = {"run_id": run_id, "status": "running"}
    task = asyncio.create_task(review(run, prompt, timeout_s))
    tasks.add(task)
    task.add_done_callback(tasks.discard)
    return dict(run)


@server.tool()
def get_run_status(run_id: str) -> dict:
    """Return status and review output after the worker exits."""
    if run_id not in runs:
        raise ValueError("Unknown run ID in this MCP session.")
    return dict(runs[run_id])


@server.tool()
def list_runs() -> list[dict]:
    """List task IDs and states in this MCP session."""
    return [{key: value for key, value in run.items() if key != "output"}
            for run in reversed(runs.values())]


if __name__ == "__main__":
    server.run()
