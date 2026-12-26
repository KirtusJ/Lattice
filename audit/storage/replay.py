"""Bounded Linux storage replay. Run from the root with python3 audit/storage/replay.py."""
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import resource
import sqlite3
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from core.document import blank
from core.storage import Store
from core.workspace import apply
from test.test_storage import (RACERS, STEPS, StorageTests, add, checksum, crash,
                               race, wire, without_dates)

SOURCES = ("core/document.py", "core/workspace.py", "core/storage.py", "core/schema.sql",
           "test/test_storage.py", "audit/storage/replay.py")
SAMPLES, WAVES = 3, 3
CASES = StorageTests()


def require(ok, problem):
    if not ok:
        raise AssertionError(problem)


def locked_inputs():
    return {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in SOURCES}


def measure(fn, *args):
    start = time.perf_counter_ns()
    value = fn(*args)
    return value, round((time.perf_counter_ns() - start) / 1_000_000, 3)


def fixture():
    doc = blank("Payload replay")
    for base in range(0, 4000, 1000):
        ops = []
        for i in range(base, base + 1000):
            links = [{"to": f"r{j}", "type": "uses", "propagate": j % 3 == 0}
                     for j in range(max(0, i - 4), i)]
            ops.append(add(f"r{i}", role=["Seed", "Active", "Catalyst"][i % 3],
                           body="δ → sample " * 8, facts={"reading": i / 8},
                           components=[{"units": "ms"}], links=links,
                           payload={"source": i, "created": "fixed", "valid": True}))
        doc, _ = apply(doc, ops, doc["generation"], lambda: "2026-12-26T00:00:00Z")
    return doc


def publication(path):
    store = Store(path)
    workers, duration = measure(race, path)
    winners = {}
    for label in ("init", "commit", "publish"):
        results = [w[label] for w in workers]
        require(results.count("won") == 1 and results.count("conflict") == RACERS-1,
                (label, results))
        winners[label] = f"worker-{results.index('won')}"
    for worker in workers:
        require(worker["initial"] == (winners["init"], (winners["commit"],)), "reader mismatch")
    require((path.parent / "export").read_text() == winners["publish"], "wrong export")
    n = RACERS*STEPS + 1
    require(sorted(g for w in workers for g in w["commits"]) == list(range(2, n+1)),
            "repeated or lost generation")
    doc = store.read()
    expected = {winners["commit"]} | {f"worker-{i}-{j}" for i in range(RACERS) for j in range(STEPS)}
    require(doc["generation"] == n and set(doc["heads"]) == expected, "record loss")
    CASES.assertWhole(store, doc)
    return dict(elapsed_ms=duration, winners=winners, records=n,
                retries=[w["retries"] for w in workers])


def kill_window(path, window):
    store = Store(path)
    store.init(blank("Before"))
    store.commit([add("first")], 0)
    prior = store.read()
    crash(path, window)
    result = {"driver": store.driver, "window": window,
              "leftover_temp_files": len(list(path.parent.glob(".lattice-*")))}
    if not store.document and window == "before":
        journal = Path(str(path) + "-journal")
        with journal.open("rb") as file:
            result["header"] = file.read(8).hex()
        result["journal_bytes"] = journal.stat().st_size
        require(result["journal_bytes"] > 512 and result["header"] == "d9d505f920a163d7",
                "No hot-journal observation. Check cache, journal and SQLite build.")
    # Verify as the very first observer. The unit test instead reads first.
    check, result["verify_ms"] = measure(store.verify)
    doc = store.read()
    if window == "before":
        require(wire(doc) == wire(prior), "lost previous generation")
    else:
        require(doc["generation"] == 2 and doc["heads"] == {"first": 1, "second": 1}
                and doc["locks"][0]["heads"] == doc["heads"]
                and doc["revisions"][0] == prior["revisions"][0]
                and doc["revisions"][1]["body"] == "x" * (4 << 20), "missing publication")
    require(check["sha256"] == checksum(doc), "read/verify mismatch")
    result["observed_generation"] = doc["generation"]
    return result


def load(path, base):
    store = Store(path)
    _, init_ms = measure(store.init, base)
    result = {"driver": store.driver, "init_ms": init_ms, "read_ms": [], "commit_ms": [],
              "verify_ms": [], "normalized_sha256": []}
    if not store.document:
        with closing(sqlite3.connect(str(path))) as db:
            result["sqlite_defaults"] = {p: db.execute(f"PRAGMA {p}").fetchone()[0]
                                         for p in ("journal_mode", "synchronous", "page_size",
                                                   "cache_size", "cache_spill")}
    previous = base
    for step in range(SAMPLES):
        ops = [{"op": "revise", "id": f"r{i}", "body": f"batch {step} row {i}"}
               for i in range(100+32*step, 132+32*step)]
        ops.append({"op": "lock", "name": f"checkpoint-{step}"})
        receipt, commit_ms = measure(store.commit, ops, previous["generation"])
        current, read_ms = measure(store.read)
        check, verify_ms = measure(store.verify)
        result["commit_ms"].append(commit_ms)
        result["read_ms"].append(read_ms)
        result["verify_ms"].append(verify_ms)
        require(receipt["sha256"] == check["sha256"] == checksum(current), "generation digest")
        require(receipt["generation"] == check["generation"] == previous["generation"]+1,
                "generation count")
        for k in ("locks", "revisions"):
            require(wire(current[k][:len(previous[k])]) == wire(previous[k]), "history changed")
        for item, op in zip(current["revisions"][-32:], ops[:32], strict=True):
            require(item["id"] == op["id"] and item["version"] == 2 and
                    item["parent"] == 1 and item["body"] == op["body"]
                    and current["heads"][item["id"]] == 2, "updated revision mismatch")
        require(current["locks"][-1]["heads"] == current["heads"], "incomplete lock")
        result["normalized_sha256"].append(hashlib.sha256(without_dates(current)).hexdigest())
        previous = current
    result.update(stored_bytes=path.stat().st_size, portable_bytes=len(wire(previous)),
                  records=len(previous["heads"]), revisions=len(previous["revisions"]),
                  links=sum(len(r["links"]) for r in previous["revisions"]),
                  locks=len(previous["locks"]))
    if not store.document:
        CASES.assertViews(store, previous)
    return result


def replay(root):
    record = {"utc_start": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "inputs": locked_inputs(), "python": platform.python_version(),
              "platform": platform.system(), "kernel": platform.release(),
              "machine": platform.machine(), "sqlite": sqlite3.sqlite_version,
              "timer": "time.perf_counter_ns", "workers_per_wave": RACERS,
              "retry_writes_per_worker": STEPS, "races": {}, "crash": [], "load": []}
    for ext in ("db", "json"):
        waves = []
        for i in range(WAVES):
            folder = root / f"race-{ext}-{i}"
            folder.mkdir()
            waves.append(publication(folder / f"workspace.{ext}"))
        record["races"][ext] = waves
        for window in ("before", "after"):
            folder = root / f"crash-{ext}-{window}"
            folder.mkdir()
            record["crash"].append(kill_window(folder / f"workspace.{ext}", window))
    doc = fixture()
    record["base_bytes"] = len(wire(doc))
    record["base_sha256"] = checksum(doc)
    for ext in ("db", "json"):
        record["load"].append(load(root / f"size.{ext}", doc))
    require(record["load"][0]["normalized_sha256"] == record["load"][1]["normalized_sha256"],
            "driver discrepancy outside generated timestamps")
    record["peak_parent_rss_kib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    require(locked_inputs() == record["inputs"], "core changed during replay")
    return record


if __name__ == "__main__":
    staging = HERE / "build"
    staging.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=staging) as directory:
        report, report_ms = measure(replay, Path(directory))
    print(json.dumps(dict(report, total_ms=report_ms), indent=2, sort_keys=True))
