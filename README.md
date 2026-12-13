# Codex orchestrator

A Codex skill and MCP stdio server for independent, prompt-only Pi reviews and Markdown drafts. Each request runs a fresh Pi process in a temporary directory. The host checks the answer and owns file changes.

## Local setup

Use Python 3.11+, uv and an authenticated Pi CLI supporting the options in scripts/server.py. Tested with Pi 1.9.0. In this clone run

```sh
UV_PROJECT_ENVIRONMENT=.venv uv sync --locked
.venv/bin/python -m unittest discover -s tests
```

Link the clone into ~/.agents/skills/codex-orchestrator if the skill is absent. Add the following to ~/.codex/config.toml using absolute paths for this clone and restart Codex.

```toml
[mcp_servers.codex-orchestrator]
command = "/absolute/path/to/codex-orchestrator/.venv/bin/python"
args = ["/absolute/path/to/codex-orchestrator/scripts/server.py"]
```

Call dispatch_worker with a sanitized prompt and optional timeout_s (1–1800 seconds). Poll get_run_status with the returned run_id. list_runs omits response bodies. Runs stay in memory until restart. A completed process can still give a poor answer.

## Trust boundary

Use only trusted local clients. Pi inherits the environment and uses its configured provider. Prompts are visible in process arguments and may leave the machine. Temporary directories and disabled tools do not sandbox the process. Exclude secrets and identifying data. Review returned text before use. Tests mock Pi and need no provider credentials.
