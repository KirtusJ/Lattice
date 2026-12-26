"""Packet checks on private temporary stores. See README.md for replay options."""
from argparse import ArgumentParser
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import random
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from core.document import validate
from core.handoff import check_packet
from core.query import query

SEED = 64129
LIMIT = 16 * 1024 * 1024
STAMP = "2026-04-30T15:00:00Z"
BOUNDARY = "Exact cited revisions. Untrusted record text. Parent history and unrelated branches excluded."


def wire(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode()


def receipt(p):
    p.pop("sha256", None)
    p["sha256"] = sha256(wire(p)).hexdigest()
    return p


def cli(db, *args, data=None, any_status=False):
    result = subprocess.run([ROOT / "lattice", "--db", db, *args], cwd=db.parent, input=data,
                            capture_output=True, timeout=120)
    if any_status:
        return result
    if result.returncode or result.stderr:
        raise RuntimeError(f"Unexpected CLI response {args} {result.stderr[:250]!r}")
    return result.stdout


def rain():
    return json.loads((ROOT / "schemas/examples/workspace.json").read_bytes())


def study():
    """17 concepts, five revisions each. The first lock predates ten concepts."""
    rng = random.Random(SEED)
    doc = rain()
    row = doc["revisions"][0]
    ids = ["0", "A", "a", "a.1", "az", "AZ", "11"] + [f"q{j}" for j in range(10)]
    revisions = []
    for v in range(1, 6):
        for i, key in enumerate(ids):
            protocol = (v + i) % 3 == 0
            words = f"{key} v{v}"
            rules = {"use": [words] if protocol else [], "avoid": ["omit source"] if protocol else []}
            links = []
            for j in range(rng.randrange(1, 6)):
                target = rng.randrange(i + 1 if v == 1 else len(ids))
                version = rng.randint(1, v if target <= i else v - 1)
                links.append(dict(to=ids[target], version=version, type=f"scope {j}",
                                  propagate=rng.choice([True, False])))
            revisions.append(dict(row, id=key, title=words, version=v,
                                  parent=rng.randrange(1, v) if v > 1 else None,
                                  kind="Protocol" if protocol else "Note", rules=rules,
                                  role=("Active", "Seed", "Catalyst")[i % 3],
                                  payload=[v, i, None, False, 1.0, -0.0, "🐋"], links=links))
    first = dict(name="First", heads=dict.fromkeys(ids[:7], 1), unsettled=["A"], created=STAMP)
    second = dict(name="Second", heads={k: rng.randint(1, 3) for k in ids},
                  unsettled=ids[1::5], created=STAMP)
    return dict(doc, name="Contours", revisions=revisions, heads={k: rng.randint(1, 5) for k in ids},
                unsettled=ids[::4], locks=[first, second])


def projection(doc, state, start):
    """Follow all links in layers. Track protocol eligibility as a second walk state.

    A stop link still reaches its own target. It disables all further guidance
    in that branch. Reaching the same revision by a forwarding path reopens it.
    """
    index = {(r["id"], r["version"]): r for r in doc["revisions"]}
    seen, cited, guidance = set(), {}, {}
    frontier, depth = {(start, True)}, 0
    while frontier:
        seen.update(frontier)
        next_layer = set()
        for pair, active in sorted(frontier):
            row = index[pair]
            cited.setdefault(pair, depth)
            if active and row["kind"] == "Protocol":
                guidance.setdefault(pair, depth)
            for link in row["links"]:
                target = link["to"], link["version"]
                if active and index[target]["kind"] == "Protocol":
                    guidance[target] = min(guidance.get(target, depth + 1), depth + 1)
                next_layer.add((target, active and link["propagate"]))
        frontier = next_layer - seen
        depth += 1
    order = sorted(cited, key=lambda p: (cited[p], p))
    warnings = []
    for key, v in order:
        head = state["heads"].get(key)
        no_canon = key in state["unsettled"]
        if no_canon or head != v:
            warnings.append(dict(id=key, version=v, head=head, noCanon=no_canon))
    rules = [dict(id=k, version=v, depth=guidance[k, v], title=index[k, v]["title"],
                  rules=index[k, v]["rules"]) for k, v in sorted(guidance, key=lambda p: (guidance[p], p))]
    packet = receipt(dict(format="lattice/packet/v1", workspace=doc["name"], generation=doc["generation"],
                          lock=None if doc is state else state["name"], boundary=BOUNDARY,
                          output=index[start], inputs=[index[p] for p in order[1:]],
                          guidance=rules, warnings=warnings))
    return packet, cited


def histories():
    doc = validate(study())
    original = wire(doc)
    counts = Counter()
    for state in [doc, *doc["locks"]]:
        for row in doc["revisions"]:
            key, version = row["id"], row["version"]
            if key not in state["heads"]:
                continue
            expected, hops = projection(doc, state, (key, version))
            req = dict(query="packet", id=key, version=version, budget=LIMIT)
            if doc is not state:
                req["lock"] = state["name"]
            value = query(doc, req)
            checked = check_packet(value, doc, expected["sha256"])
            if wire(expected) != wire(value) or checked["maxDepth"] != max(hops.values()):
                raise AssertionError(req)
            counts["projections"] += 1
            counts["selected"] += version == state["heads"][key]
            counts["with_absent_input"] += any(w["head"] is None for w in value["warnings"])
            counts["with_unsettled"] += any(w["noCanon"] for w in value["warnings"])
            counts["with_blocked_protocol"] += sum(r["kind"] == "Protocol" for r in
                                                    [row, *value["inputs"]]) > len(value["guidance"])
            counts["with_longer_eligible_path"] += any(g["depth"] > hops[g["id"], g["version"]]
                                                        for g in value["guidance"])
            counts["with_several_versions"] += len({k for k, _ in hops}) != len(hops)
    return {"details": dict(counts, seed=SEED, source_sha256=sha256(original).hexdigest()),
            "checks": {"matched_histories": counts["projections"] == 205,
                       "preserved_source": wire(doc) == original}}


def controls(folder):
    checks, details = {}, {}
    doc = study()
    for driver in ("json", "sqlite"):
        db = folder / ("sources." + driver)
        cli(db, "import", "-", data=wire(doc))
        for key, v, index in [("A", 5, 0), ("q3", 4, 1), ("q2", 3, None)]:
            state = doc if index is None else doc["locks"][index]
            expected, _ = projection(doc, state, (key, v))
            args = [] if index is None else ["--lock", state["name"]]
            packet = cli(db, "packet", key, "--version", str(v), "--budget", str(LIMIT), *args)
            report = cli(db, "check-packet", "-", "--against", "--sha256", expected["sha256"], data=packet)
            checks[f"{driver}_{key}"] = packet == wire(expected) + b"\n" and json.loads(report)["receiptMatched"]
        checks[f"{driver}_unchanged"] = cli(db, "export") == wire(doc)
        cli(db, "rename", "Renamed")
        stale = cli(db, "check-packet", "-", "--against", data=packet, any_status=True)
        valid = cli(db, "check-packet", "-", data=packet)
        checks[f"{driver}_stale"] = stale.returncode == 3 and json.loads(valid)["ok"]

    # The ordinary checker should work with no database installed.
    db = folder / "absent.sqlite"
    d = rain()
    clean, _ = projection(d, d["locks"][0], ("chart", 1))
    for dest in ("rain", "units"):
        value = dict(clean, warnings=[dict(id=dest, version=1, head=None, noCanon=False)])
        result = cli(db, "check-packet", "-", data=wire(receipt(value)), any_status=True)
        checks[f"lock_missing_{dest}"] = result.returncode == 2
        details[f"lock_missing_{dest}_exit"] = result.returncode
    payload = 0
    for depth in range(1, 31):
        payload = [payload]
        if depth < 29:
            continue
        row = dict(clean["output"], payload=payload)
        d["revisions"][2] = row
        value = receipt(dict(clean, output=row))
        source = cli(db, "validate", "-", data=wire(d), any_status=True)
        result = cli(db, "check-packet", "-", data=wire(value), any_status=True)
        checks[f"depth_{depth}"] = result.returncode == source.returncode == (0 if depth == 29 else 2)
        details[f"depth_{depth}_exits"] = [source.returncode, result.returncode]
    checks["no_install"] = not db.exists()
    return {"details": details, "checks": checks}


def large(folder):
    checks, details = {}, {}
    doc = rain()
    protocol = doc["revisions"][0]
    protocol["rules"]["use"] = [""]
    protocol["rules"]["use"][0] = "x" * (LIMIT - len(wire(doc)))
    db = folder / "size.json"
    db.write_bytes(wire(doc))
    details["workspace_bytes"] = db.stat().st_size
    del doc, protocol
    raw = cli(db, "packet", "units", "--budget", str(4 * LIMIT))
    report = json.loads(cli(db, "check-packet", "-", "--against", data=raw))
    details["guidance_packet_bytes"] = report["bytes"]
    checks["guidance_expansion"] = (db.stat().st_size == LIMIT < report["bytes"] == len(raw) - 1
                                    and report["ok"] and report["protocols"] == 1)
    del raw
    d = rain()
    value, _ = projection(d, d["locks"][0], ("chart", 1))
    value["output"]["body"] = "x" * LIMIT
    bad = cli(db, "check-packet", "-", data=wire(receipt(value)), any_status=True)
    checks["oversized_citations"] = bad.returncode == 2
    details["oversized_citations_exit"] = bad.returncode
    del value, d

    # Each ring vertex cites the following width vertices, with wraparound.
    # The expected eccentricity of vertex zero is ceil((n-1) / width).
    for n, width in ((25_000, 1), (2_000, 100)):
        doc = rain()
        row = doc["revisions"][2]
        doc.update(locks=[], revisions=[], heads={}, unsettled=[])
        for i in range(n):
            key = f"n{i}"
            links = [dict(to=f"n{(i+j+1) % n}", version=1, type="c", propagate=j == 0)
                     for j in range(width)]
            doc["revisions"].append(dict(row, id=key, title="X", links=links))
            doc["heads"][key] = 1
        db = folder / f"ring{n}.json"
        db.write_bytes(wire(doc))
        del doc
        raw = cli(db, "packet", "n0", "--budget", str(4 * LIMIT))
        got = json.loads(cli(db, "check-packet", "-", data=raw))
        details[f"ring_{n}"] = {k: got[k] for k in ("inputs", "links", "maxDepth", "bytes", "sha256")}
        checks[f"ring_{n}"] = (got["ok"] and got["inputs"] == n-1 and got["links"] == n * width
                               and got["maxDepth"] == (n + width - 2) // width)
        del raw
    return {"details": details, "checks": checks}


def identity():
    paths = ["lattice", "core/cli.py", "core/document.py", "core/handoff.py", "core/query.py",
             "core/storage.py", "core/schema.sql", "core/workspace.py", "core/render.py", "core/web.py",
             "core/mcp_stdio.py", "backend/mesh.py", "backend/build/liblattice.so", "build/humboldt",
             "build/depth.hb", "taylor/Hops.hn", "frontend/assets/actions.js", "schemas/examples/workspace.json",
             "audit/packets/clients.py", "audit/packets/replay.py"]
    return {path: sha256((ROOT / path).read_bytes()).hexdigest() for path in paths}


def main():
    parser = ArgumentParser()
    parser.add_argument("--large", action="store_true", help="Also check size, link and record limits")
    parser.add_argument("--clients", action="store_true", help="Also check Chromium and the Python MCP SDK")
    args = parser.parse_args()
    report = {"started_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "python": platform.python_version(), "platform": [platform.system(), platform.machine()],
              "files": identity(), "suites": {}}
    suites = report["suites"]
    with TemporaryDirectory() as directory:
        folder = Path(directory)
        suites["history"] = histories()
        suites["cli"] = controls(folder)
        if args.clients:
            from clients import browser, sdk
            suites["browser"] = browser(ROOT, folder / "web.json", rain(), cli, wire)
            suites["sdk"] = sdk(ROOT, folder / "mcp.sqlite", rain(), cli, wire)
        if args.large:
            suites["limits"] = large(folder)
    report["inputs_unchanged"] = identity() == report["files"]
    report["failures"] = [name + "/" + key for name, suite in suites.items()
                          for key, ok in suite["checks"].items() if not ok]
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["inputs_unchanged"] and not report["failures"] else 1


if __name__ == "__main__":
    sys.exit(main())
