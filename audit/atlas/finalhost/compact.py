"""Benchmark a fresh workspace and compact replies from a built checkout.

Run with one or more checkout directories, earliest first. Every root is
tested twice, in forward then reverse order. Results print as NDJSON.
"""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
import time


def fingerprint(data):
    return hashlib.sha256(data).hexdigest()


def run():
    root = Path.cwd()
    sys.path[:0] = [str(root), str(root / "test")]
    from core.document import encoded
    from core.web import Workspace
    from core.storage import Store
    from regions_stress import fixture

    modules = {name: fingerprint(Path(name).read_bytes()) for name in (
        "core/web.py", "core/atlas.py", "core/workspace.py", "test/regions_stress.py"
    ) if Path(name).exists()}
    with TemporaryDirectory() as scratch:
        for case in ("wide", "hub", "strata"):
            path = Path(scratch) / "study.json"
            path.write_bytes(fixture(case))
            workspace = Workspace(Store(path))
            req = dict(action="state", compact=True)
            times = []
            for i in range(9):
                start = time.process_time_ns()
                reply = workspace.handle(req)
                data = encoded(reply)
                times.append(round((time.process_time_ns() - start) / 1e6, 3))
                if not i:
                    wire = data
                assert data == wire and "metric" not in reply
            # Request, validation, projection and serialization above are
            # unmodified. Ignore location and version for cross-build parity.
            for name in ("cli", "preferenceKey", "version"):
                del reply[name]
            print(json.dumps(dict(case=case, modules=modules, source=workspace.snapshot,
                                  openingMs=times[0], warmMs=times[1:], records=len(reply["nodes"]),
                                  normalized=fingerprint(encoded(reply)))))


def compare(roots):
    jobs = defaultdict(list)
    parity = {}
    order = list(enumerate(roots))
    for index, root in order + order[::-1]:
        raw = subprocess.check_output([sys.executable, "-B", Path(__file__).resolve(), "--run"],
                                      cwd=root, timeout=180)
        for row in map(json.loads, raw.splitlines()):
            case = row["case"]
            value = (row["source"], row["normalized"])
            assert parity.setdefault(case, value) == value
            jobs[index, case].extend(row["warmMs"])
            print(json.dumps({"build": index, **row}), flush=True)
    for (index, case), samples in sorted(jobs.items()):
        print(json.dumps(dict(build=index, case=case, n=len(samples),
                              medianWarmMs=round(median(samples), 3))))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    if sys.argv[1:] == ["--run"]:
        run()
    else:
        compare(sys.argv[1:] or ["."])
