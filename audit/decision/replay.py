"""Reconstruct the RC1 and RC2 recommendations from archived evidence, then try a false shortcut."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
QUAL = ROOT / "audit/qualification"
CANDIDATES = ("b3ae65359a36208b4e44d8502cf18e3dccc6e6f4", "4e6a5202e4c1257b61b9682ebf9980b090cf42b6")
TARGETS = ("test_literal_and_encoded_search", "test_batch_depth_excludes_transport_fields")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def cite(*ids):
    return [{"to": key, "type": "weighs", "propagate": True} for key in ids]


def read(relative):
    return (ROOT / relative).read_bytes()


def observations(i):
    label = f"RC{i}"
    path = f"audit/qualification/rc{i}.json"
    summary = json.loads(read(path))
    stages = summary["stages"]
    require(len(stages) == len(set(x["stage"] for x in stages)) == 21 and
            summary["full"] and summary["inputs_unchanged"] and not summary["failed"] and
            all(v["exit"] == 0 for v in stages), "Review the stage record")
    return dict(id="suite", kind="Observation", title="Full run",
                body=f"{label} passed all 21 recorded stages. The checks changed between candidates.",
                facts={"Candidate": label, "Stages": "21/21"},
                payload={"commit": CANDIDATES[i-1], "file": path, "inputs": summary["inputs"],
                         "started": summary["started"], "finished": summary["finished"],
                         "recordSha256": sha256(read(path)).hexdigest()}, links=cite("rule"))


def history():
    rc1, rc2 = observations(1), observations(2)
    require(rc1["payload"]["inputs"] != rc2["payload"]["inputs"], "Expected changed inputs")
    first = "audit/acceptance/rc1.md"
    findings = read(first).decode()
    require(CANDIDATES[0] in findings and 'Workers at "Pier 4"' in findings and
            "MCP apply accepted only 27" in findings, "Revisit examiner report")
    rule = dict(id="rule", title="Review rule", kind="Protocol", role="Catalyst",
                body="Check a release proposal against both the suite and the objections.",
                rules={"use": ["Name the commit, failed examples, changed checks and residual limits."],
                       "avoid": ["Do not infer authorization, authorship or deployment readiness from passing checks."]})
    exceptions = dict(id="press", title="Press archive", kind="Observation",
                      body="Five literal searches missed. The MCP envelope used two levels of the argument depth allowance.",
                      payload={"source": first, "red": "354dcbb75fe0644a20be12500a38f61b759470a8",
                               "reportSha256": sha256(read(first)).hexdigest()}, links=cite("rule"))
    hold = dict(id="action", kind="Decision", title="Recommendation", role="Catalyst",
                body="Hold RC1 for a search and depth correction. Repeat the failing cases and the full suite.",
                payload={"candidate": "RC1", "recommendation": "hold"}, links=cite("suite", "press"))
    yield [dict(op="create", author="Lattice review", **r) for r in (rule, rc1, exceptions, hold)] + [
        {"op": "lock", "name": "RC1 objections"}]

    log = "audit/qualification/stages/functional.txt"
    report = read(log).decode().splitlines()
    for name in TARGETS:
        require(len([x for x in report if x.startswith(name + " ") and x.endswith(" ... ok")]) == 1,
                "Missing regression " + name)
    corrected = dict(id="press", body="The new literal search and depth regression methods passed on RC2.",
                     payload={"source": log, "methods": list(TARGETS), "transcriptSha256": sha256(read(log)).hexdigest()})
    inspector = "audit/qualification/stages/inspector.txt"
    text = read(inspector).decode()
    data = json.loads(text[text.index("{"):])
    star = data["star"]
    require(not data["failures"] and star["ordered"] and star["records"] == 4999 and
            star["pages"] == 200 and star["geometry"]["labelHits"] == 9, "Revisit mesh qualification")
    mesh = dict(op="create", id="star", title="Dense view", kind="Observation", author="Lattice review",
                body="Nine edge contacts with unrelated captions remained in the 5,000-node star. "
                     "The inspector returned all 4,999 dependents in order across 200 pages.",
                payload={"source": inspector, "transcriptSha256": sha256(read(inspector)).hexdigest(),
                         "captionContacts": 9, "dependents": 4999, "pages": 200}, links=cite("rule"))
    yield [dict(op="revise", author="Lattice review", **r) for r in (rc2, corrected)] + [mesh]
    yield [dict(op="revise", id="action", author="Lattice review", links=cite("suite", "press", "star"),
                body="Advance RC2 to final review for a local single-user Linux x86-64 alpha. "
                     "Use the inspector for dense cases. Keep release approval separate.",
                payload={"candidate": "RC2", "recommendation": "consider local alpha"}),
           {"op": "lock", "name": "RC2 proposal"}]


def run(db, *args, data=None):
    return subprocess.check_output([ROOT / "lattice", "--db", db, *args], input=data, timeout=30)


def obj(db, *args, data=None):
    return json.loads(run(db, *args, data=data))


def edit(db, n, changes):
    b = json.dumps({"expected": n, "changes": changes}).encode()
    require(obj(db, "apply", "-", data=b)["generation"] == n+1, "Generation mismatch")


def replay(d, build):
    db = d / "scratch.sqlite"
    require(obj(db, "init", "Release review")["generation"] == 0, "Expected fresh DB")
    initial, results, proposal = history()
    edit(db, 0, initial)
    original = obj(db, "packet", "action")
    edit(db, 1, results)
    pending = obj(db, "packet", "action")
    require(pending["output"] == original["output"] and pending["inputs"] == original["inputs"] and
            sorted(w["id"] for w in pending["warnings"]) == ["press", "suite"], "Missing exposure")
    scratch = d / "shortcut.json"
    obj(scratch, "import", "-", data=run(db, "export"))
    obj(scratch, "repair", "action", "--expected", "2")
    shortcut = obj(scratch, "packet", "action")
    require(not shortcut["warnings"] and shortcut["output"]["payload"] == original["output"]["payload"] and
            not any(s["id"] == "star" for s in shortcut["inputs"]), "Expected obsolete advice")
    print("Changing pins alone left RC1 on hold with no warnings and no dense-view evidence.")
    edit(db, 2, proposal)
    doc = obj(db, "export")
    # The clocks below date the exercise, not the measurements. Exact run times are in the payloads.
    for i, entry in enumerate(doc["revisions"]):
        entry["created"] = f"2026-12-26T00:00:{i:02d}Z"
    for lock, s in zip(doc["locks"], (3, 7), strict=True):
        lock["created"] = f"2026-12-26T00:00:{s:02d}Z"
    outputs = {}
    for ext in ("json", "sqlite"):
        fresh = d / ("approved-for-review." + ext)
        obj(fresh, "import", "-", data=json.dumps(doc).encode())
        prior = obj(fresh, "packet", "action", "--lock", "RC1 objections")
        packet = run(fresh, "packet", "action")
        current = json.loads(packet)
        require(not prior["warnings"] and prior["output"]["payload"]["candidate"] == "RC1" and
                {s["id"]: s["version"] for s in prior["inputs"]} == {"suite": 1, "press": 1, "rule": 1},
                "Wrong history")
        require(not current["warnings"] and current["output"]["payload"]["candidate"] == "RC2" and
                {s["id"]: s["version"] for s in current["inputs"]} == {"suite": 2, "press": 2, "rule": 1, "star": 1}
                and [s["id"] for s in current["guidance"]] == ["rule"], "Wrong proposal")
        require(obj(fresh, "check-packet", "-", "--against", data=packet)["ok"], "Projection mismatch")
        files = {"review.json": run(fresh, "export"), "proposal.packet.json": packet}
        require(not outputs or outputs == files, "Cross-store difference")
        outputs = files
    source = d / "proposal.json"
    source.write_bytes(outputs["proposal.packet.json"])
    obj(fresh, "report", source, d / "proposal.html")
    outputs["proposal.html"] = (d / "proposal.html").read_bytes()
    for name, value in outputs.items():
        if build:
            with (build / name).open("xb") as f:
                f.write(value)
        else:
            require((HERE / name).read_bytes() == value, "Difference in " + name)
        print(sha256(value).hexdigest(), len(value), name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, help="Write copies to an existing directory instead of comparing")
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        replay(Path(tmp), args.build)
