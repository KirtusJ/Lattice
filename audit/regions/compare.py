"""Compare a verified historical index with the current one on the same View."""
import gc
import hashlib
import json
from pathlib import Path
import sys
from time import perf_counter_ns
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "test"))
from regions_stress import fixture, digest, loads, validate, View, Regions


def equivalent(old, new):
    todo = [("root", "root")]
    seen = set()
    while todo:
        a, b = todo.pop()
        if a in seen:
            raise AssertionError("duplicate frame")
        seen.add(a)
        oa, nb = old.frame(a), new.frame(b)
        for frame in (oa, nb):
            for item in [frame] + frame["trail"]:
                item["key"] = item["key"].split(".")[-1]
            if frame["parent"] is not None:
                frame["parent"] = frame["parent"].split(".")[-1]
        for u, v in zip(oa["groups"], nb["groups"], strict=True):
            todo.append((u["key"], v["key"]))
            for group in (u, v):
                group["key"] = group["key"].split(".")[-1]
        if oa != nb:
            raise AssertionError("non-key change")
    return len(seen)


def compare(case, control):
    doc = validate(loads(fixture(case)))
    view, snapshot = View(doc), digest(doc)
    graph = view.graph()
    result = dict(case=case, snapshot=snapshot, old=[], new=[])
    for i in range(6):
        pair = [("old", control), ("new", Regions)]
        if i % 2:
            pair.reverse()
        trees = {}
        for name, make in pair:
            gc.collect()
            start = perf_counter_ns()
            trees[name] = make(view, snapshot, graph)
            result[name].append(round((perf_counter_ns() - start) / 1e6, 3))
        if i == 0:
            result["checked"] = equivalent(trees["old"], trees["new"])
    print(json.dumps(result, separators=(",", ":")), flush=True)


if __name__ == "__main__":
    reference = ROOT / "core/_r1_index.py"
    expected = "8b93d497521f200deabaa83c684b6846af5f7f74c3497388258fc83c154b01ee"
    if not reference.is_file() or hashlib.sha256(reference.read_bytes()).hexdigest() != expected:
        raise SystemExit("Stage core/regions.py from 2722d59 as core/_r1_index.py in a fresh checkout")
    from core._r1_index import Regions as control

    for case in ("thin-top", "thin-bottom", "wide", "nested-pages", "long-labels", "strata", "dense"):
        compare(case, control)
