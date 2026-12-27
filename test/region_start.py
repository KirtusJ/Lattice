"""Compare real restricted CLI launch to first data. Supply trusted local checkout paths."""
from contextlib import closing
import argparse
from hashlib import sha256
from http.client import HTTPConnection
import json
from pathlib import Path
import re
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter
from types import SimpleNamespace

from regions_stress import fixture
from test_region_host import post
from core.document import loads
from core.storage import Store


def measure(root, db):
    start = perf_counter()
    with subprocess.Popen([sys.executable, root / "lattice", "--db", db, "serve", "--port", "0", "--announce",
                           "--regions-only"], stdout=subprocess.PIPE) as proc:
        try:
            host = json.loads(proc.stdout.readline())["url"].split("/")[2]
            ready = perf_counter()
            with closing(HTTPConnection(host, timeout=15)) as client:
                client.request("GET", "/regions")
                token = re.search(rb'name="lattice-session" content="([^"]+)"', client.getresponse().read())[1]
            server = SimpleNamespace(host=host, token=token.decode())

            def read():
                status, data = post(server, {"action": "region"}, timeout=60)
                if status != 200:
                    raise RuntimeError(status)
                return data

            first = read()
            display = perf_counter()
            warm = []
            for _ in range(24):
                before = perf_counter()
                if first != read():
                    raise ValueError("unstable frame bytes")
                warm.append((perf_counter()-before)*1000)
            return dict(readyMs=round((ready-start)*1000, 2), dataMs=round((display-ready)*1000, 2),
                        totalMs=round((display-start)*1000, 2), warmMedianMs=round(median(warm), 3),
                        bytes=len(first), sha256=sha256(first).hexdigest())
        finally:
            proc.terminate()
            proc.wait(timeout=15)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("control", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--cases", nargs="+", default=["strata", "thin-top", "wide", "dense"])
    opts = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        for case in opts.cases:
            data = fixture(case)
            for driver in ("json", "sqlite"):
                path = Path(tmp) / (case+"."+driver)
                Store(path).init(loads(data))
                hashes = set()
                for arm in ("control", "candidate", "candidate", "control"):
                    result = measure(getattr(opts, arm).resolve(), path)
                    hashes.add(result["sha256"])
                    print(json.dumps(dict(case=case, driver=driver, arm=arm, **result)), flush=True)
                if len(hashes) != 1:
                    raise ValueError("control and candidate disagree")
