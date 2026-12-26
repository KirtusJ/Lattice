"""Exact portable UTF-8 byte ceiling on disposable files. Linux, local disk only."""
import json
from pathlib import Path
import resource
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core.document import MAX_BYTES, Fault, blank
from core.storage import Store
from core.workspace import apply
from test.test_storage import add, checksum, wire


def check(ok, msg):
    if not ok:
        raise AssertionError(msg)


def run(path):
    doc, _ = apply(blank("A"), [add("first")], 0, lambda: "2026-12-26T00:00:00Z")
    count, extra = divmod(MAX_BYTES - len(wire(doc)), 2)
    doc["revisions"][0]["body"] = "δ" * count + "x" * extra
    check(len(wire(doc)) == MAX_BYTES, "target size")
    before = checksum(doc)
    store = Store(path)
    store.init(doc)
    check(checksum(store.read()) == before, "failed exact size read")
    # A rename creates no revision and has no timestamp. Generation 1→2 has
    # the same width, so the longer name raises the document size by one byte.
    doc["generation"] = 2
    doc["name"] = "AB"
    check(len(wire(doc)) == MAX_BYTES + 1, "adverse size")
    try:
        store.commit([{"op": "rename", "name": "AB"}], 1)
    except Fault as exc:
        check(exc.code == "invalid" and "16 MiB" in str(exc), "different refusal")
    else:
        raise AssertionError("one byte above capacity accepted")
    check(checksum(store.read()) == before, "over-limit mutation published")
    receipt = store.commit([{"op": "rename", "name": "B"}], 1)
    doc["name"] = "B"
    after = checksum(doc)
    check(len(wire(doc)) == MAX_BYTES, "exact fit after repair")
    check(receipt["sha256"] == after == checksum(store.read()), "exact-size rename lost")
    return {"driver": store.driver, "accepted_bytes": MAX_BYTES, "rejected_bytes": MAX_BYTES+1,
            "before": before, "after": after}


if __name__ == "__main__":
    staging = Path(__file__).resolve().parent / "build"
    staging.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=staging) as tmp:
        for suffix in ("db", "json"):
            print(json.dumps(run(Path(tmp) / f"capacity.{suffix}")))
    print(json.dumps({"peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}))
