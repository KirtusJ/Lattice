"""Six simultaneous clients. Reads may see different commits but never regress."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from time import perf_counter

from core.document import digest
from core.sample import sample
from core.storage import Store
from core.web import Library


def exercise(folder, rounds):
    source = sample("first-light")
    count = len(source["heads"])
    main = Store(folder / "main.sqlite")
    main.init(source)
    lib = Library(main)
    keys = ["main"] + [lib.create(source, mode)["key"] for mode in ("document", "sqlite") * 3 + ("document",)]
    resident = {k: lib.get(k) for k in keys[:4]}
    for ws in resident.values():
        ws.current()
    start = Barrier(6)

    def write(key):
        writer = Store(resident[key].store.path)
        start.wait(timeout=10)
        for i in range(rounds):
            doc = writer.read()
            assert len(doc["heads"]) == count + i
            writer.commit([dict(op="create", id=f"note-{i}", title=f"Entry {i}")],
                          doc["generation"], snapshot=digest(doc))

    def read(key):
        start.wait(timeout=10)
        last = count
        for _ in range(rounds):
            doc = lib.task(dict(action="export", space=key))
            now = len(doc["heads"])
            assert last <= now <= count + rounds
            assert doc["generation"] - source["generation"] == now - count
            last = now

    def scan():
        start.wait(timeout=10)
        last = {k: count for k in keys}
        for _ in range(rounds):
            current = {row["key"]: row["records"] for row in lib.list()}
            assert set(current) == set(keys)
            assert all(last[k] <= current[k] <= count + rounds for k in keys)
            last = current

    began = perf_counter()
    with ThreadPoolExecutor(6) as pool:
        jobs = [pool.submit(f, k) for k in keys[:2] for f in (read, write)]
        jobs.extend(pool.submit(scan) for _ in range(2))
        for job in jobs:
            job.result(timeout=120)
    assert all(lib.get(k) is ws for k, ws in resident.items())
    expected = {k: count + (rounds if k in keys[:2] else 0) for k in keys}
    assert {row["key"]: row["records"] for row in lib.list()} == expected
    assert all(resident[k].store.verify()["records"] == expected[k] for k in keys[:2])
    print(rounds, "rounds per client in", round(perf_counter() - began, 3), "seconds")


if __name__ == "__main__":
    with TemporaryDirectory() as root:
        exercise(Path(root), 100)
