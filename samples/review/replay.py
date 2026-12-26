"""Build a decision from the archived browser results and challenge its successor."""
import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = "audit/browser/results.json"
SAMPLE = HERE / "browser.json"
RUNS = ("B4", "B4.1", "B4.3", "B4.5")

# One illustrative assignment per unchanged method. The original results have no claim labels.
GROUPS = {
    "c3": ("Edits & drafts", {
        "baseline_and_canon": "Baseline and canon",
        "decision_and_successive_repairs": "Camera repair",
        "history_actions_fork_and_reversal": "Historical actions",
        "self_pin_successor": "Self pin",
        "group_repair": "Group repair",
        "delayed_workspace_preserves_draft": "Unsaved draft",
    }),
    "c4": ("Navigation", {
        "graph_navigation": "Graph navigation",
        "settings_and_pins": "Settings and pins",
        "duplicate_preserves_filtered_view": "Filtered list",
        "short_landscape": "Landscape controls",
        "small_portrait": "Portrait controls",
        "delayed_inspector": "Inspector switch",
        "unchanged_content_and_svg_revision": "SVG revision and text",
        "template_and_guidance": "Template and guidance",
    }),
    "c5": ("Data exchange", {
        "exchange_both_drivers": "Import and export",
        "integrated_cli_and_concurrent_writer": "Concurrent edit",
        "json_boundaries": "JSON boundaries",
        "delayed_download": "Download name",
    }),
}
PLANS = {
    "B4": "Reproduce the Camera pin loss before relying on a revised decision. Also check history, delayed requests and JSON input.",
    "B4.1": "Camera repair now passes. Repeat all three delayed requests and check the narrow layouts, filtered list and self pin.",
    "B4.3": "Check the filename after starting a Camera download and switching to Tide gauge. Retest drafts while the workspace list loads. The inspector switch passed.",
    "B4.5": "Keep the two delay cases as regressions. Both passed in this run. Explore other response orderings before generalizing.",
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def evidence():
    data = json.loads((ROOT / SOURCE).read_bytes())
    tests = ["test_" + k for _, cases in GROUPS.values() for k in cases]
    runs = {}
    for run in data["runs"]:
        label = run["baseline"]
        if label not in RUNS:
            continue
        outcomes = run["methods"]
        check(label not in runs and set(tests) <= outcomes.keys(), f"Missing or ambiguous results for {label}")
        check(set(outcomes.values()) <= {"ok", "FAIL"} and run["total"] == len(outcomes)
              and run["passed"] == list(outcomes.values()).count("ok"), f"Check {label} totals")
        runs[label] = run
    check(tuple(runs) == RUNS, "Review the order or coverage of source runs")
    # The audit describes a changed dense test and a later fraction case.
    common = set.intersection(*(set(r["methods"]) for r in runs.values()))
    common.remove("test_bounded_mesh_and_list")
    check(len(tests) == len(common) == 18 and set(tests) == common, "Check the common method assignment")
    check([sum(r["methods"][k] == "ok" for k in tests) for r in runs.values()] == [6, 11, 16, 18],
          "The totals changed. Review the example plans before rebuilding.")
    return data, runs, tests


def pin(key, relation):
    return {"to": key, "type": relation, "propagate": True}


def record(key, title, kind, body, payload, *, role="Active", **fields):
    return dict(op="create", id=key, title=title, kind=kind, body=body, payload=payload,
                role=role, author="Review example", **fields)


def batches():
    data, runs, tests = evidence()
    rule = record("scope", "Same 18 tests", "Protocol",
                  "Use the common methods from four archived Chromium runs. B4.4 sampled only four cases. "
                  "The dense test changed and the fraction case joined later.",
                  {"source": SOURCE, "common_test_prefix_sha256": data["common_test_prefix_sha256"],
                   "methods": tests, "assignment": "Illustrative groups for audit/plan.md C3–C5",
                   "timestamps": "Fixture clock on 26 December 2026"},
                  role="Catalyst", rules={
                      "use": ["Compare the same 18 methods and check the exact tree before changing the plan."],
                      "avoid": ["Keep conclusions within these runs. No release decision follows from this example."]})
    for i, label in enumerate(RUNS):
        run = runs[label]
        methods = run["methods"]
        failed = [k for k in tests if methods[k] == "FAIL"]
        score = f"{len(tests) - len(failed)}/{len(tests)}"
        whole = f"{run['passed']}/{run['total']}"
        log = record("run", "Browser run", "Observation",
                     f"{label} passed {score} common methods and {whole} across the recorded suite. "
                     "Open Payload for the full tree ID and every outcome.",
                     {"source": SOURCE, "date_utc": data["date_utc"], "runtime": data["runtime"], **run},
                     facts={"Baseline": label, "Common": score, "Full run": whole, "Tree": run["tree"][:12]},
                     links=[pin("scope", "compared under")])
        claims = []
        for key, (name, cases) in GROUPS.items():
            subset = {"test_" + k: methods["test_" + k] for k in cases}
            failures = [title for k, title in cases.items() if "test_" + k in failed]
            count = f"{len(subset) - len(failures)}/{len(subset)}"
            detail = f"{label} passed {len(subset) - len(failures)} of {len(subset)} checks."
            if failures:
                detail += "\n\nFailed checks" + "".join("\n• " + title for title in failures)
            claims.append(record(key, name, "Claim", detail,
                                 {"claim": key.upper(), "baseline": label, "allPassed": not failures,
                                  "methods": subset}, facts={"Group": key.upper(), "Passed": count},
                                 links=[pin("run", "tested in")]))
        plan = record("action", "Next tests", "Decision", PLANS[label],
                      {"baseline": label, "failedMethods": failed, "purpose": "Example test priorities"},
                      role="Catalyst", facts={"Based on": label, "Common": score},
                      links=[pin(k, "weighs") for k in GROUPS])
        steps = [log, *claims, plan]
        if i:
            for op in steps:
                op["op"] = "revise"
        else:
            steps.insert(0, rule)
        steps.append({"op": "lock", "name": label})
        yield steps


def raw(db, *args, stdin=b""):
    return subprocess.check_output([ROOT / "lattice", "--db", db, *args], input=stdin, timeout=20)


def cli(db, *args, **kwargs):
    return json.loads(raw(db, *args, **kwargs))


def commit(db, changes, generation):
    batch = {"expected": generation, "changes": changes}
    return cli(db, "apply", "-", stdin=json.dumps(batch).encode())["generation"]


def mcp_packet(db):
    # Read-only stdio client. All writes in this example use CLI apply or reconcile.
    hello = {"protocolVersion": "2025-11-25", "capabilities": {},
             "clientInfo": {"name": "review-example", "version": "1"}}
    frames = [
        {"id": 1, "method": "initialize", "params": hello},
        {"method": "notifications/initialized"},
        {"id": 2, "method": "tools/call",
         "params": {"name": "lattice_packet", "arguments": {"id": "action"}}},
    ]
    wire = "".join(json.dumps(dict(jsonrpc="2.0", **msg)) + "\n" for msg in frames)
    first, response = [json.loads(line) for line in raw(db, "mcp", stdin=wire.encode()).splitlines()]
    check(first["result"]["protocolVersion"] == hello["protocolVersion"] and response["id"] == 2,
          "Unexpected MCP reply")
    return response["result"]["structuredContent"]["value"]


def fixture(db):
    # Replace only Lattice's generated created fields. Leave all evidence, including run times, intact.
    doc = cli(db, "export")
    order = ["scope", "run", *GROUPS, "action"]
    for r in doc["revisions"]:
        r["created"] = f"2026-12-26T00:{r['version']:02d}:{order.index(r['id']):02d}Z"
    for i, lock in enumerate(doc["locks"], 1):
        lock["created"] = f"2026-12-26T00:{i:02d}:59Z"
    return json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def replay(folder, args):
    build = folder / "build.sqlite"
    db = folder / "review.json"
    gen = cli(build, "init", "Browser review")["generation"]
    *history, last = batches()
    for steps in history:
        gen = commit(build, steps, gen)
    gen = commit(build, last[:1], gen)  # Leave B4.5 evidence one revision ahead of the decision.
    published = fixture(build)
    cli(db, "import", "-", stdin=published)
    check(raw(db, "export") == published, "JSON import changed the fixture")
    if not args.build:
        check(published == SAMPLE.read_bytes(), "The checked sample differs from the replay")

    packet = mcp_packet(db)
    check(packet == cli(db, "packet", "action"), "CLI and MCP packets differ")
    check(cli(db, "check-packet", "-", "--against", stdin=json.dumps(packet).encode())["ok"],
          "Packet did not reproduce from the source")
    prior = cli(db, "packet", "action", "--lock", "B4.3")
    check(set(prior["output"]["payload"]["failedMethods"]) ==
          {"test_delayed_download", "test_delayed_workspace_preserves_draft"}, "Check the B4.3 plan")
    check(not prior["warnings"] and packet["output"] == prior["output"] and packet["inputs"] == prior["inputs"],
          "New evidence changed the pinned decision")
    check(packet["warnings"] == [{"id": "run", "version": 3, "head": 4, "noCanon": False}],
          "Expected exactly one older input in the packet")
    diagnostics = cli(db, "diagnostics")
    check(sorted(e["source"] for e in diagnostics["direct"]) == sorted(GROUPS)
          and diagnostics["indirect"] == ["action"], "Unexpected impact")
    check([r["id"] for r in packet["guidance"]] == ["scope"], "Lost comparison rule")
    print("The B4.3 decision cites Browser run v3. Run v4 flagged three claims and one downstream decision.")

    # A negative control. Matching pins alone cannot update an interpretation.
    control = folder / "pins.sqlite"
    cli(control, "import", "-", stdin=published)
    cli(control, "reconcile", *GROUPS, "action", "--expected", str(gen))
    aligned = cli(control, "packet", "action")
    check(not aligned["warnings"] and aligned["output"]["payload"] == prior["output"]["payload"]
          and any(r["id"] == "run" and r["version"] == 4 for r in aligned["inputs"]),
          "Unexpected behavior after changing pins alone")
    print("Pins alone cleared every warning and kept the old list of failed methods.")

    commit(db, last[1:], gen)
    revised = cli(db, "packet", "action")
    check(not revised["warnings"] and not revised["output"]["payload"]["failedMethods"]
          and revised["output"]["payload"]["baseline"] == "B4.5", "Review the proposed successor")
    historical = cli(db, "packet", "action", "--lock", "B4.3")
    check(historical["inputs"] == prior["inputs"] and historical["output"] == prior["output"],
          "Earlier citation history changed")
    for output, doc in [(args.build, published), (args.follow_up, fixture(db))]:
        if output:
            with TemporaryDirectory(dir=folder) as scratch:
                fresh = Path(scratch) / "fixture.sqlite"
                cli(fresh, "import", "-", stdin=doc)
                cli(fresh, "export", output)
    print("Revised the claims and plan for B4.5. All 18 common methods passed. B4.3 inputs survived.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, help="Save a fresh copy instead of comparing with the checked sample")
    parser.add_argument("--follow-up", type=Path, help="Also export the revised decision to a new file")
    with TemporaryDirectory() as tmp:
        replay(Path(tmp), parser.parse_args())
