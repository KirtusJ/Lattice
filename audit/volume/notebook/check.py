"""Read an untouched example, then replay the investigation on two disposable stores."""
import argparse
from collections import Counter
import json
from pathlib import Path
import posixpath
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[3]
GUIDE = "docs.integration"
MCP = GUIDE + ".mcp-tools-and-resources"
TIME = GUIDE + ".choose-a-time-view"
COMMAND = "README.command-line"


def sources(doc):
    from build import build, git

    assert build() == doc
    files = {}
    snapshots = {(r["id"], r["version"]): r for r in doc["revisions"]}
    locks = {item["name"]: item["heads"] for item in doc["locks"]}
    for row in doc["revisions"]:
        facts = row["facts"]
        commit, path = facts["commit"], facts["path"]
        spec = commit + ":" + path
        if spec not in files:
            assert git("rev-parse", spec).strip() == facts["blob"]
            files[spec] = git("show", spec).splitlines(keepends=True)
        assert row["body"] == "".join(files[spec][facts["start"]-1:facts["end"]]), spec
        for edge in row["links"]:
            assert edge["version"] == locks[commit[:7]][edge["to"]], row["id"]
            target = snapshots[edge["to"], edge["version"]]
            dest = target["facts"]["path"]
            if edge["type"] == "contains":
                assert dest == path and facts["end"] < target["facts"]["start"]
                assert target["body"].index(" ") == row["body"].index(" ") + 1
            else:
                href = posixpath.relpath(dest, posixpath.dirname(path)) if dest != path else ""
                if target["kind"] == "Section":
                    href += "#" + re.sub(r"[^\w -]", "", target["title"].lower()).replace(" ", "-")
                assert edge["type"] == "cites" and f"]({href})" in row["body"], href
    print("Matched both Git trees,", len(files), "file snapshots and all excerpts and pins")


def cli(db, *args, data=None, reject=None):
    result = subprocess.run([sys.executable, ROOT / "lattice", "--db", db, *args],
                            input=data, capture_output=True)
    if reject:
        assert result.returncode and json.loads(result.stderr)["code"] == reject, result
        return json.loads(result.stderr)
    result.check_returncode()
    return json.loads(result.stdout)


def exercise(db, doc):
    assert cli(db, "verify")["ok"] and cli(db, "export") == doc
    assert cli(db, "search", "lattice_slice")["matches"][0]["id"] == MCP
    assert cli(db, "search", "lattice_slice", "--lock", "abe0b79")["total"] == 0
    assert "14 read tools" in cli(db, "show", "README.mcp")["body"]
    assert "fourteen read" in cli(db, "show", MCP, "--lock", "abe0b79")["body"]
    assert "fifteen read" in cli(db, "show", MCP)["body"]

    route = cli(db, "why", COMMAND, TIME)
    assert route["path"] == [COMMAND, GUIDE, TIME]
    pin = route["relations"][0][0]
    assert (pin["version"], pin["head"]) == (1, 2)
    trace = {r["id"]: r["version"] for r in cli(db, "trace", COMMAND)}
    assert trace[GUIDE] == 1 and TIME not in trace
    cli(db, "packet", COMMAND, reject="too_large")
    packet = cli(db, "packet", COMMAND, "--budget", "131072")
    inputs = {r["id"]: r["version"] for r in packet["inputs"]}
    assert {COMMAND: 1, **inputs} == trace
    data = json.dumps(packet).encode()
    receipt = cli(db, "check-packet", "-", "--against", data=data)
    assert (receipt["ok"], receipt["inputs"], receipt["warnings"]) == (True, 50, 9)

    route = cli(db, "why", "audit.volume.time", TIME)
    assert route["path"] == ["audit.volume.time", "audit.volume.time.question-and-contract", TIME]
    assert [hop[0]["type"] for hop in route["relations"]] == ["contains", "cites"]
    step = cli(db, "slice", "--step", "232")["nodes"]
    saved = cli(db, "slice", "--lock", "abe0b79")["nodes"]
    assert len(step) == len(saved) == 232
    assert {(r["id"], r["version"]) for r in step} == {(r["id"], r["version"]) for r in saved}
    assert all(r["unsettled"] is None for r in step)
    assert all(r["unsettled"] is False for r in saved)
    changes = cli(db, "diff", "abe0b79", "--after", "5868bb9")
    assert Counter((r["before"], r["after"]) for r in changes) == {(None, 1): 60, (1, 2): 20}
    assert len(cli(db, "diagnostics")["direct"]) == 20
    print(db.suffix, "verified export, searches, paths, exact packet, prefix and baselines")
    return data


def run(path, compare_git):
    doc = json.loads(path.read_bytes())
    if compare_git:
        sources(doc)
    with TemporaryDirectory() as work:
        copy = Path(work) / "copy.json"
        sql = Path(work) / "copy.sqlite"
        copy.write_bytes(path.read_bytes())
        cli(sql, "import", copy)
        packet = exercise(copy, doc)
        assert exercise(sql, doc) == packet

        # The historical source now pins a different version, at the SAME generation.
        output = next(r for r in doc["revisions"] if r["id"] == COMMAND)
        next(e for e in output["links"] if e["to"] == GUIDE)["version"] = 2
        copy.write_text(json.dumps(doc), encoding="utf-8")
        assert cli(copy, "verify")["generation"] == 2
        error = cli(copy, "check-packet", "-", "--against", data=packet, reject="conflict")
        assert error["field"] == "output", error
        print("Rejected a different citation at the same generation")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable Python assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("notebook", type=Path)
    parser.add_argument("--git", action="store_true", help="Also regenerate and compare to source objects")
    args = parser.parse_args()
    run(args.notebook, args.git)
