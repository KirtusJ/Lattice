"""Count menu invalidations on eight temporary workspaces in each format."""
from pathlib import Path
import platform
import sqlite3
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from unittest.mock import patch

from core import storage
from core.document import digest, encoded
from core.sample import sample
from core.storage import Store
from core.web import Library


def measure(doc, driver):
    with TemporaryDirectory() as root:
        first = Store(Path(root) / ("main.json" if driver == "document" else "main.sqlite"))
        first.init(doc)
        library = Library(first)
        for _ in range(7):
            library.create(doc, driver)
        resident = library.get("main")
        resident.current()
        elapsed, counts = [], []
        original = storage.validate

        def counted(document):
            counts[-1] += 1
            return original(document)

        with patch.object(storage, "validate", counted):
            for _ in range(6):
                counts.append(0)
                start = perf_counter_ns()
                rows = library.list()
                elapsed.append((perf_counter_ns() - start) / 1e6)
                assert len(rows) == 8 and len({r["key"] for r in rows}) == 8
                assert all(r["name"] == doc["name"] and r["records"] == len(doc["heads"]) for r in rows)
        print(driver, "retained", resident is library.get("main"), "validations", counts)
        print("milliseconds", *[round(t, 3) for t in elapsed], "repeat median", round(median(elapsed[1:]), 3))


if __name__ == "__main__":
    print(platform.python_version(), "SQLite", sqlite3.sqlite_version)
    source = sample("strata")
    print(len(source["heads"]), "records", len(encoded(source)), "bytes", digest(source))
    for mode in ("document", "sqlite"):
        measure(source, mode)
