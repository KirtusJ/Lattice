"""Parse the MCP example table and check it against a disposable Rain study in both stores."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def check(db):
    def run(*args, data=None):
        return subprocess.check_output([ROOT / "lattice", "--db", db, *args], input=data, timeout=20)

    run("init", "Rain study")
    run("apply", ROOT / "schemas/examples/changes.json")
    doc = (ROOT / "docs/integration.md").read_text()
    rows = re.findall(r"^\| (lattice_\w+) \| \x60(.+?)\x60 \|$", doc, re.MULTILINE)
    require([name for name, _ in rows] == ["lattice_" + k for k in ("summary", "compare", "why", "packet", "apply")],
            "Revisit tool examples")
    calls = [{"id": i, "method": "tools/call", "params": {"name": name, "arguments": json.loads(args)}}
             for i, (name, args) in enumerate(rows, 2)]
    expected = [json.loads(run(*argv)) for argv in [
        ["summary"], ["compare", "rain", "1", "--to", "2"], ["why", "units", "chart", "--reverse"],
        ["packet", "chart", "--lock", "Draft"]]]
    init = {"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25",
            "capabilities": {}, "clientInfo": {"name": "quickstart", "version": "1"}}}
    for writer in (False, True):
        subset = calls if writer else calls[:-1]
        messages = [init, {"method": "notifications/initialized"}, *subset]
        wire = "".join(json.dumps(dict(m, jsonrpc="2.0")) + "\n" for m in messages)
        answers = run("mcp", *(["--allow-write"] if writer else []), data=wire.encode())
        hello, *replies = [json.loads(line) for line in answers.splitlines()]
        require(hello["result"]["serverInfo"]["name"] == "lattice", "Wrong server")
        for query, reply in zip(subset, replies, strict=True):
            require(reply["id"] == query["id"] and not reply["result"].get("isError"), query["params"]["name"])
            result = reply["result"]["structuredContent"]
            if query["id"] < 6:
                require(result["generation"] == 1 and result["value"] == expected[reply["id"]-2],
                        "CLI disagreement on " + query["params"]["name"])
            else:
                require(result["generation"] == 2, "Write failed")
        print(db.suffix, "write enabled" if writer else "read only", len(subset), "examples passed")
    obj = json.loads(run("export"))
    require(obj["generation"] == 2 and [x["name"] for x in obj["locks"]] == ["Draft", "Review"], "Wrong locks")


if __name__ == "__main__":
    with TemporaryDirectory() as d:
        for ext in ("sqlite", "json"):
            check(Path(d) / ("rain." + ext))
