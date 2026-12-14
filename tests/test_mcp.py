import sys
import tempfile
import unittest
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

class MCPTests(unittest.IsolatedAsyncioTestCase):
    async def test_local_entry_point_has_only_read_tools(self):
        script = Path(__file__).resolve().parents[1] / "server.py"
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "example.txt").write_text("synthetic fixture")
            config = StdioServerParameters(command=sys.executable, args=[str(script), "--root", tmp])
            async with stdio_client(config) as (reader, writer):
                async with ClientSession(reader, writer) as session:
                    await session.initialize()
                    listing = await session.list_tools()
                    self.assertEqual({t.name for t in listing.tools}, {"list_directory", "find_files", "read_text"})
                    for tool, args, expected in [
                        ("list_directory", {}, "example.txt"),
                        ("find_files", {"query": "exam"}, "example.txt"),
                        ("read_text", {"path": "example.txt"}, "synthetic fixture"),
                    ]:
                        result = await session.call_tool(tool, args)
                        self.assertFalse(result.isError, result)
                        self.assertIn(expected, str(result))
