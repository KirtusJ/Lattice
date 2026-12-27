"""Run from one built checkout. Include this script's absolute path when comparing revisions."""
import gc
import json
from pathlib import Path
import resource
import sys
import tempfile
from time import perf_counter, process_time

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT), str(ROOT / 'test')]
from core.cli import execute
from core.document import blank, digest, encoded
from core.query import query
from core.storage import Store
from regions_stress import fixture, row


def data(name):
    if name != "array":
        return fixture(name)
    doc = blank('Trial')
    r = row(0)
    r['payload'] = {"steps": list(range(250_000))}
    doc.update(revisions=[r], heads={r['id']: 1})
    return encoded(doc)


def sample(label, func, repeats=3):
    cpu, wall = [], []
    reference = None
    for _ in range(repeats):
        gc.collect()
        start = perf_counter()
        ticks = process_time()
        result = func()
        cpu.append((process_time() - ticks)*1000)
        wall.append((perf_counter() - start)*1000)
        fingerprint = digest(result)
        if reference is not None:
            assert fingerprint == reference
        reference = fingerprint
        del result
    def ms(times):
        return [round(value, 3) for value in times]
    print(json.dumps(dict(job=label, result=reference, processMs=ms(cpu), elapsedMs=ms(wall),
                          peakKiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)), flush=True)


def run(case):
    raw = data(case)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)/'case.json'
        path.write_bytes(raw)
        store = Store(path)
        doc = store.read()
        key = doc["revisions"][0]["id"]
        print(json.dumps(dict(case=case, bytes=len(raw), records=len(doc["heads"]),
                              edges=sum(len(r["links"]) for r in doc["revisions"]), source=digest(doc))), flush=True)
        sample("show", lambda: query(doc, dict(query="show", id=key)))
        sample("compare", lambda: query(doc, dict(query="compare", id=key, version=1)))
        sample("trace", lambda: query(doc, dict(query="trace", id=key)))
        sample("graph", lambda: query(doc, dict(query="graph")), 1)
        sample("openingDigest", lambda: digest(doc))
        sample("loadAndShow", lambda: query(store.read(), dict(query="show", id=key)), 1)
        sample("rename", lambda: execute(store, "rename", {"name": "Reread", "expected": doc["generation"]}), 1)
        assert store.read()["name"] == "Reread"


if __name__ == "__main__":
    for case in sys.argv[1:] or ("dense", "wide", "array"):
        run(case)
