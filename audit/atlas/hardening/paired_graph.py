"""Measure the graph path alone, alternating the two constructors in one process."""
import gc
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter_ns, process_time_ns

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT), str(ROOT/'test')]
from regions_stress import fixture
from core.document import digest, loads, validate
from core.workspace import View

CONTROL = '226d427bd1c9f34c28f303fb9c39b6d1b9ae4859ccdb5ce263556360d82c22e1'


def trial(case, old):
    doc = validate(loads(fixture(case)))
    original = digest(doc)
    reference = None
    samples = []
    pair = [("old", old), ("new", View)]
    for run in range(12):
        for name, cls in pair:
            gc.collect()
            start = perf_counter_ns()
            cpu = process_time_ns()
            projection = cls(doc)
            middle = process_time_ns()
            graph = projection.graph()
            stop = process_time_ns()
            elapsed = perf_counter_ns() - start
            # Include timing only through creation. Hash and dispose outside the timed region.
            fingerprint = digest(graph)
            reference = reference or fingerprint
            assert reference == fingerprint
            samples.append(dict(pair=run + 1, label=name, viewCpuUs=(middle-cpu)//1000,
                                graphCpuUs=(stop-middle)//1000, totalWallUs=elapsed//1000))
            del projection, graph
        pair.reverse()
    assert digest(doc) == original
    print(json.dumps(dict(case=case, source=original, graph=reference, samples=samples)), flush=True)


if __name__ == '__main__':
    control = ROOT/'core/_before_revision_view.py'
    if not control.is_file() or sha256(control.read_bytes()).hexdigest() != CONTROL:
        sys.exit("Stage b723838 core/workspace.py as core/_before_revision_view.py in a fresh test checkout")
    from core._before_revision_view import View as original_view
    for name in ["dense", "wide"]:
        trial(name, original_view)
