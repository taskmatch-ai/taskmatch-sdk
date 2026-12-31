# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==2.4.1"]
# ///
"""Anonymous TaskMatch connectivity check with the official Python MCP client.

Run: uv run mcp_client_check.py --demo
Or:  python -m pip install mcp==2.4.1
     python mcp_client_check.py --demo
Tests (offline): python -m unittest -v mcp_client_check

Only --demo connects to the public endpoint. The script posts nothing to GitHub.
"""

import argparse
import asyncio
import json
import platform
import unittest
from importlib.metadata import version
from types import SimpleNamespace
from unittest.mock import AsyncMock

ENDPOINT = "https://taskmatch.ai/api/v1/protocols/mcp"
TOOL = "human_task_demo"


def is_demo(result):
    """Fail closed on errors, malformed replies and ambiguous text blocks."""
    if result.is_error:
        return False
    data = result.structured_content
    if data is None:
        if len(result.content) != 1 or result.content[0].type != "text":
            return False
        try:
            data = json.loads(result.content[0].text)
        except (ValueError, TypeError):
            return False
    return isinstance(data, dict) and data.get("demo") is True


async def listed(client):
    cursor = None
    seen = set()
    for _ in range(20):
        page = await client.list_tools(cursor=cursor)
        if any(tool.name == TOOL for tool in page.tools):
            return True
        cursor = page.next_cursor
        if cursor is None:
            return False
        if cursor in seen:
            raise ValueError("Repeated cursor")
        seen.add(cursor)
    raise ValueError("Page limit reached")


async def probe(client):
    if not await listed(client):
        return "no", "not called"
    result = await client.call_tool(TOOL, {"task_category": "translation_review"})
    return "yes", "yes" if is_demo(result) else "unconfirmed"


async def run():
    from mcp import Client

    status = "connect"
    protocol = "unknown"
    found = sample = "unknown"
    try:
        async with asyncio.timeout(30):
            async with Client(ENDPOINT) as client:
                protocol = client.protocol_version
                status = "discovery or demo"
                found, sample = await probe(client)
                status = "disconnect"
        status = "ok" if sample == "yes" else "check result"
    except Exception as exc:
        # Keep server payloads and transport details out of the report.
        status = f"{status} ({type(exc).__name__})"
    print(
        f"mcp {version('mcp')} / Python {platform.python_version()} | "
        f"{platform.system()} | listed={found} | demo={sample} | "
        f"MCP {protocol} | {status}"
    )
    return 0 if status == "ok" else 1


class CheckTests(unittest.IsolatedAsyncioTestCase):
    @staticmethod
    def reply(text):
        return SimpleNamespace(
            is_error=False, structured_content=None,
            content=[SimpleNamespace(type="text", text=text)],
        )

    async def test_empty_page_with_cursor_and_one_fixed_call(self):
        client = AsyncMock()
        client.list_tools.side_effect = [
            SimpleNamespace(tools=[], next_cursor="next"),
            SimpleNamespace(tools=[SimpleNamespace(name=TOOL)], next_cursor=None),
        ]
        client.call_tool.return_value = self.reply('{"demo": true}')
        self.assertEqual(await probe(client), ("yes", "yes"))
        client.list_tools.assert_awaited_with(cursor="next")
        client.call_tool.assert_awaited_once_with(
            "human_task_demo", {"task_category": "translation_review"}
        )

    async def test_missing_tool_stops_before_call(self):
        client = AsyncMock()
        client.list_tools.return_value = SimpleNamespace(tools=[], next_cursor=None)
        self.assertEqual(await probe(client), ("no", "not called"))
        client.call_tool.assert_not_awaited()

    async def test_repeated_cursor_stops_before_call(self):
        client = AsyncMock()
        client.list_tools.return_value = SimpleNamespace(tools=[], next_cursor="x")
        with self.assertRaisesRegex(ValueError, "Repeated cursor"):
            await probe(client)
        client.call_tool.assert_not_awaited()

    def test_strict_demo_flag(self):
        for text in ("bad JSON", "null", "[]", "{}", '{"demo": "true"}', '{"demo": 1}'):
            self.assertFalse(is_demo(self.reply(text)))
        result = self.reply('{"demo": true}')
        result.content *= 2
        self.assertFalse(is_demo(result))

    def test_structured_reply_and_error(self):
        result = self.reply("Sample")
        result.structured_content = {"demo": True}
        self.assertTrue(is_demo(result))
        result.is_error = True
        self.assertFalse(is_demo(result))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", required=True,
                        help="Connect to TaskMatch and request one simulated review.")
    parser.parse_args()
    raise SystemExit(asyncio.run(run()))
