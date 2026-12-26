"""Replay bounded-frame probes after make. Print one JSON result per case."""
import argparse
import gc
import json
from pathlib import Path
import random
import resource
import subprocess
import sys
from time import perf_counter_ns as clock
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core import archipelago, strata
from core.document import blank, digest, encoded, loads, validate
from core.placement import PLACE_TAG
from core.regions import Regions, SECTION_TAG
from core.workspace import View
from test_regions import check


def row(i, path=None, targets=(), point=None):
    parts = []
    if path is not None:
        parts.append(dict(type=SECTION_TAG, path=path))
    if point is not None:
        parts.append(dict(type=PLACE_TAG, xyz=point, featured=False))
    return dict(id=f"n{i:05}", version=1, parent=None, created="2026-12-26T00:00:00Z",
                title=f"R{i}", kind="Note", role="Seed", author="Probe", components=parts,
                body="", facts={}, rules=dict(use=[], avoid=[]), payload=None,
                links=[dict(to=f"n{j:05}", type="r", version=1, propagate=False) for j in targets])


def spine(bottom, top):
    for i in range(256):
        yield row(i, ["S"] * i, [i - 1] if i else [])
    for i in range(256, 256 + bottom):
        yield row(i, ["S"] * 256, [i - 1])
    for i in range(256 + bottom, 256 + bottom + top):
        yield row(i, [], [i - 1])


def pages():
    for i in range(256):
        for j in range(17):
            yield row(17 * i + j, ["A"] * i + [chr(65 + j)])


def clusters(point):
    # 256 completely disconnected 16-record cycles, interleaved by ID.
    for i in range(4096):
        yield row(i, targets=[(i + 256) % 4096], point=point)


CASES = {
    "archipelago": archipelago.build,
    "strata": strata.build,
    "cycles": lambda: clusters(None),
    "coincident": lambda: clusters([0, 0, 0]),
    "hub": lambda: (row(i, targets=[0] if i else []) for i in range(25000)),
    "dense": lambda: (row(i, targets=[(i + j) % 1000 for j in range(1, 201)])
                      for i in range(1000)),
    "wide": lambda: (row(i, [f"C{i:05}"]) for i in range(25000)),
    "thin-top": lambda: spine(11000, 0),
    "thin-bottom": lambda: spine(1, 24743),
    "nested-pages": pages,
    "long-labels": lambda: (row(i, ["🌱" * 48] * i) for i in range(257)),
}


def fixture(case):
    data = CASES[case]()
    if isinstance(data, dict):
        return encoded(data)
    doc = blank(case)
    rows = list(data)
    doc.update(revisions=rows, heads={r["id"]: 1 for r in rows})
    return encoded(doc)


def measure(case, data):
    start = clock()
    doc = validate(loads(data))
    snapshot = digest(doc)
    loaded = clock()
    view = View(doc)
    graph = view.graph()
    projected = clock()
    index = Regions(view, snapshot, graph)
    built = clock()
    root = encoded(index.frame())
    first = clock()

    # Run timings separately from the full public-frame and return-path checks.
    test = unittest.TestCase()
    replies = check(test, doc, index)
    capacity, visible, depth = [], 0, 0
    for reply in replies.values():
        f = json.loads(reply)
        depth = max(depth, len(f["trail"]))
        capacity.append(len(f["nodes"]))
        visible += len(f["edges"])
    naive = {}
    pos = 0
    for frame, n in enumerate(capacity):
        for i in range(pos, pos + n):
            naive[i] = frame
        pos += n
    pairs = set(view.edges)
    lexical = sum(naive[i] == naive[j] for i, j in pairs)
    keys = random.Random(719).choices(list(replies), k=1000)
    gc.collect()
    costs = []
    for key in keys:
        start_frame = clock()
        out = encoded(index.frame(key))
        costs.append(clock() - start_frame)
        test.assertEqual(out, replies[key])
    costs.sort()

    return dict(case=case, snapshot=snapshot, bytes=len(data), records=len(view.keys),
                pairs=len(pairs), shown=visible, lexical=lexical, frames=len(replies),
                depth=depth, rootBytes=len(root), maxBytes=max(map(len, replies.values())),
                loadMs=round((loaded - start)/1e6, 3), viewMs=round((projected - loaded)/1e6, 3),
                indexMs=round((built - projected)/1e6, 3), rootUs=round((first - built)/1e3, 3),
                sampleUs=[round(costs[i] / 1e3, 3) for i in (499, 949, 989, 999)],
                rssKiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=CASES, action="append")
    parser.add_argument("--worker", choices=CASES, help=argparse.SUPPRESS)
    opts = parser.parse_args()
    if opts.worker:
        print(json.dumps(measure(opts.worker, sys.stdin.buffer.read()), separators=(",", ":")))
    else:
        for name in opts.case or CASES:
            payload = fixture(name)
            subprocess.run([sys.executable, __file__, "--worker", name], input=payload, check=True)
            del payload
