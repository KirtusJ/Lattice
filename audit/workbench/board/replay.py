"""Run with PYTHONPATH=. and a trusted incoming Lattice checkout as the argument."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

from core.board import STATUSES, cards
from core.document import MAX_RECORDS, blank, digest, encoded, validate
from core.sample import sample
from core.storage import Store
from core.workspace import View


def compatibility(old, db):
    store = Store(db)
    start = sample("first-light")
    store.init(start)
    g = start["generation"]
    command = [sys.executable, "-BE", old / "lattice", "--db", db]

    def old_apply(expected, *ops):
        return subprocess.run([*command, "apply", "-"], timeout=30, capture_output=True,
                              input=encoded(dict(expected=expected, changes=ops)))

    def move(status):
        return dict(op="revise", id="send", facts=dict(owner="Jules", status=status))

    store.commit([move("Done"), dict(op="lock", name="B1")], g, snapshot=digest(start))
    stale = old_apply(g, move("In progress"))
    assert stale.returncode == 3 and b"conflict" in stale.stderr, stale
    prior = store.read()
    assert prior["generation"] == g + 1
    assert encoded(prior) == subprocess.check_output([*command, "export"], timeout=30)
    moved = old_apply(g + 1, move("In review"), dict(op="lock", name="B2"),
                      dict(op="canon", id="proof", chosen=False))
    assert moved.returncode == 0, moved
    changed = store.read()
    assert View(changed).unsettled == {"proof"}
    store.commit([dict(op="select", id="send", version=1),
                  dict(op="canon", id="proof", chosen=True)], g + 2, snapshot=digest(changed))
    final = store.read()
    for lock, label in [(None, "To do"), ("B1", "Done"), ("B2", "In review")]:
        view = View(final, lock)
        [item] = [card for card in cards(view) if card["id"] == "send"]
        assert item["status"] == label and item["pin"]["version"] == 1
        args = ["--lock", lock] if lock else []
        old_bytes = subprocess.check_output([*command, "show", "send", *args], timeout=30)
        assert encoded(view.get("send")) + b"\n" == old_bytes
    assert start["revisions"] == final["revisions"][:len(start["revisions"])]
    assert [r["id"] for r in final["revisions"][len(start["revisions"]):]] == ["send", "send"]
    print(db.suffix, "stale request refused, two moves, two locks, canon and rollback agree")


def crowded():
    doc = blank("Crowded")
    ts = "2026-12-27T00:00:00Z"
    for i in range(MAX_RECORDS):
        key = f"w{i:05d}"
        links = [dict(to="w00000", version=1, type="uses", propagate=False)] if i else []
        doc["revisions"].append(dict(id=key, version=1, parent=None, created=ts, author="Local",
                                     title=key, body="Open the cited record", role="Seed", kind="Work item",
                                     facts=dict(status=STATUSES[i % 4]), links=links, components=[],
                                     payload=None, rules=dict(use=[], avoid=[])))
        doc["heads"][key] = 1
        doc["unsettled"].append(key)
    doc["locks"].append(dict(name="Held", created=ts, heads=doc["heads"].copy(),
                             unsettled=doc["unsettled"].copy()))
    validate(doc)
    view = View(doc, "Held")
    times = []
    for _ in range(5):
        start = perf_counter()
        rows = cards(view)
        times.append(round(perf_counter() - start, 4))
        assert len(rows) == len({r["id"] for r in rows}) == MAX_RECORDS
        assert all(row["live"]["unsettled"] for row in rows)
        assert [sum(r["status"] == label for r in rows) for label in STATUSES] == [6250] * 4
        assert sum("pin" in row for row in rows) == MAX_RECORDS - 1
        del rows
    print("Bytes", len(encoded(doc)), "cards", MAX_RECORDS, "five projection times (seconds)", times)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O so assertions remain active.")
    with TemporaryDirectory() as directory:
        for suffix in (".json", ".sqlite"):
            compatibility(Path(sys.argv[1]).resolve(), Path(directory) / ("project" + suffix))
    crowded()
