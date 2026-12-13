import asyncio
import unittest
from unittest.mock import AsyncMock, Mock, patch
from scripts import server as s


class ReviewTests(unittest.IsolatedAsyncioTestCase):
    async def test_limits(self):
        for prompt, seconds in [(" ", 5), ("文"*20001, 5), ("ok", 0), ("ok", 1801)]:
            with self.assertRaises(ValueError):
                await s.dispatch_worker(prompt, seconds)
        with self.assertRaises(ValueError):
            s.get_run_status("missing")

    @patch("asyncio.create_subprocess_exec")
    async def test_prompt_is_data(self, launch):
        proc = launch.return_value
        proc.returncode = 0
        proc.communicate = AsyncMock(return_value=(b"draft", None))
        run = await s.dispatch_worker("--help")
        await asyncio.gather(*s.tasks)
        args = launch.call_args.args
        self.assertIn("--no-tools", args)
        self.assertFalse(args[-1].startswith("-"))
        self.assertEqual(s.get_run_status(run["run_id"])["output"], "draft")
        self.assertNotIn("output", s.list_runs()[0])

    @patch("asyncio.create_subprocess_exec")
    async def test_timeout(self, launch):
        proc = launch.return_value
        proc.returncode = None
        proc.kill = Mock()
        proc.communicate = AsyncMock(side_effect=TimeoutError)
        run = {}
        await s.review(run, "check", 1)
        self.assertEqual(run["status"], "timeout")
        proc.kill.assert_called_once()
