"""Live stdio round trip against an isolated subprocess, using the official client."""

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

from hunchlog.core import TOOLS


@unittest.skipUnless(importlib.util.find_spec("mcp"), "install the mcp extra for transport tests")
class StdioTests(unittest.IsolatedAsyncioTestCase):
    async def test_all_tools_over_stdio(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "demo db.sqlite")
            cfg = StdioServerParameters(
                command=sys.executable, args=["-B", "-m", "hunchlog", "--db", path, "serve"]
            )
            async with stdio_client(cfg) as pipes, ClientSession(*pipes) as client:
                await client.initialize()
                tools = (await client.list_tools()).tools
                self.assertEqual({t.name for t in tools}, set(TOOLS))
                for t in tools:
                    self.assertNotIn("self", t.inputSchema["properties"])
                    self.assertNotIn("path", t.inputSchema["properties"])

                async def call(tool, **payload):
                    result = await client.call_tool(tool, payload)
                    self.assertFalse(result.isError, result.content)
                    return result.structuredContent or json.loads(result.content[0].text)

                await call("nomatch", query="titles", context="Missing method")
                await call(
                    "save",
                    name="titles",
                    summary="Translate product titles",
                    steps="Translate all words",
                    scope="Shop labels",
                    criterion="Preserve brand",
                    stop_if="Brand missing",
                    source="Demo",
                    example="Cedar cup",
                )
                check = {
                    "name": "titles",
                    "case_id": "fixture-1",
                    "claim": "Brands survive",
                    "falsifier": "Any renamed brand",
                    "criterion": "0 changes",
                }
                t = await call("predict", version=1, **check)
                await call(
                    "verify",
                    trial=t["id"],
                    finding="rejected",
                    task_status="blocked",
                    evidence="Brand translated once",
                    failure_kind="method",
                )
                self.assertTrue(
                    (
                        await client.call_tool("predict", {**check, "version": 1, "case_id": "tmp"})
                    ).isError
                )
                await call(
                    "revise",
                    name="titles",
                    version=1,
                    reason="Protect the brand",
                    steps="Translate description only",
                )
                check["case_id"] = "fixture-2"
                u = await call("reuse", version=2, adaptation="New brand and locale", **check)
                await call(
                    "verify",
                    trial=u["id"],
                    finding="supported",
                    task_status="partial",
                    evidence="0 changes in test",
                )
                self.assertEqual((await call("search", query="brand"))["matches"][0]["version"], 2)
                self.assertEqual(len((await call("show", name="titles"))["versions"]), 2)
                self.assertEqual((await call("status"))["states"]["titles"], "supported")
