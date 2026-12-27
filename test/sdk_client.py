"""Optional interoperability test. Run with the official Python MCP SDK installed."""
import asyncio
import json
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

BIN = str(Path(__file__).resolve().parents[1] / "lattice")


async def check(db, write):
    args = ["--db", db, "mcp"] + (["--allow-write"] if write else [])
    params = StdioServerParameters(command=sys.executable, args=[BIN, *args])
    async with stdio_client(params) as (r, w), ClientSession(r, w) as s:
        hello = await s.initialize()
        await s.send_ping()
        tools = {t.name for t in (await s.list_tools()).tools}
        assert ("lattice_apply" in tools) == write
        items = await s.list_resources()
        assert len(items.resources) == 5
        assert "lattice_compare" in tools
        for resource in items.resources:
            result = await s.read_resource(resource.uri)
            doc = json.loads(result.contents[0].text)
            assert doc
            if "/v1/" in str(resource.uri):
                assert doc["$id"] == str(resource.uri)
        delta = await s.call_tool("lattice_compare", {"id":"gauge", "version":1})
        assert delta.structuredContent["value"]["changes"]["payload"]["after"]["cm"] == 103
        for selector in [{}, {"tick": -42}, {"step": 0}, {"step": 7}, {"lock": "First survey"}]:
            frame = await s.call_tool("lattice_slice", selector)
            flags = [item for k, v in selector.items() for item in ("--" + k, str(v))]
            cli = json.loads(subprocess.check_output([sys.executable, BIN, "--db", db, "slice", *flags]))
            assert not frame.isError and frame.structuredContent["value"] == cli
            assert json.loads(frame.content[0].text) == frame.structuredContent
        assert (await s.call_tool("lattice_slice", {"step": 0, "tick": 0})).isError
        result = await s.call_tool("lattice_packet", {"id": "pack"})
        packet = result.structuredContent["value"]
        assert not result.isError and packet["output"]["id"] == "pack"
        assert len(packet["inputs"]) == 5 and packet["warnings"][0]["id"] == "gauge"
        assert json.loads(result.content[0].text) == result.structuredContent
        for bad in [{"id": "pack", "budget": 64}, {"id": "gone"}]:
            assert (await s.call_tool("lattice_packet", bad)).isError
        if write:
            observed = (await s.call_tool("lattice_summary", {})).structuredContent["value"]
            assert observed["generation"] == 1
            b = {"expected": 1, "snapshot": observed["snapshot"], "changes": [{"op": "repair", "id": "camera"}]}
            # Replace a closed workspace between messages. Keep its generation
            # and every ID so only the digest distinguishes these two openings.
            copy = json.loads(subprocess.check_output([sys.executable, BIN, "--db", db, "export"]))
            copy["name"] = "Restored survey"
            other = Path(db).with_name("restored" + Path(db).suffix)
            subprocess.run([sys.executable, BIN, "--db", other, "import", "-"], check=True,
                           input=json.dumps(copy).encode(), stdout=subprocess.DEVNULL)
            other.replace(db)
            stale = await s.call_tool("lattice_apply", b)
            assert stale.isError and json.loads(stale.content[0].text)["field"] == "snapshot"
            assert json.loads(subprocess.check_output([sys.executable, BIN, "--db", db, "export"])) == copy
            current = (await s.call_tool("lattice_summary", {})).structuredContent["value"]
            b["snapshot"] = current["snapshot"]
            response = await s.call_tool("lattice_apply", b)
            assert not response.isError and response.structuredContent["generation"] == 2
            receipt = json.loads(subprocess.check_output([sys.executable, BIN, "--db", db, "verify"]))
            assert response.structuredContent["value"]["sha256"] == receipt["sha256"]
            assert (await s.call_tool("lattice_apply", b)).isError
        print(hello.protocolVersion, len(tools), "tools. Write enabled", write)


async def main():
    print("MCP Python SDK", version("mcp"))
    with TemporaryDirectory() as t:
        for suffix in ("json", "sqlite"):
            db = t + "/tide." + suffix
            subprocess.run([sys.executable, BIN, "--db", db, "init", "--sample", "tide"], check=True, stdout=subprocess.DEVNULL)
            await check(db, False)
            await check(db, True)
            shown = subprocess.check_output([sys.executable, BIN, "--db", db, "show", "camera"])
            assert json.loads(shown)["version"] == 2


if __name__ == "__main__":
    asyncio.run(main())
