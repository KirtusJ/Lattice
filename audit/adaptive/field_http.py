"""Loopback field endpoint first and repeated requests.

Run after make all with python3 -B audit/adaptive/field_http.py. Pass --large
for both size limits. The fixture generator imports Playwright but this test
does not open a browser. Run one process per build being compared.
"""
import argparse
from contextlib import closing
from hashlib import sha256
from http.client import HTTPConnection
import json
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from audit.volume.limits import data
from core.document import digest, encoded
from core.field import _positions
from core.storage import Store
from core.web import Local


def request(server, body):
    headers = {"Origin": "http://" + server.host, "X-Lattice": server.token,
               "Content-Type": "application/json"}
    start = perf_counter()
    with closing(HTTPConnection(server.host, timeout=60)) as conn:
        conn.request("POST", "/api", body, headers)
        reply = conn.getresponse()
        payload = reply.read()
    elapsed = (perf_counter() - start) * 1000
    assert reply.status == 200, reply.status
    assert reply.getheader("Cache-Control") == "no-store"
    assert int(reply.getheader("Content-Length")) == len(payload)
    return payload, round(elapsed, 3)


def measure(records, degree, suffix):
    doc = data(records, degree)
    params = dict(action="field", expected=doc["generation"], snapshot=digest(doc))
    body = encoded(params)
    _positions.cache_clear()
    with TemporaryDirectory() as folder:
        store = Store(Path(folder) / ("sample." + suffix))
        store.init(doc)
        with Local(store, 0) as server:
            worker = Thread(target=server.serve_forever, args=(0.01,))
            worker.start()
            try:
                first, cold = request(server, body)
                times = []
                for _ in range(7):
                    value, ms = request(server, body)
                    assert value == first
                    times.append(ms)
                assert len(json.loads(first)) == records
                assert encoded(server.library.task(params)) == first
            finally:
                server.shutdown()
                worker.join()
        assert digest(store.read()) == params["snapshot"]
        print(json.dumps(dict(records=records, links=records*degree, suffix=suffix, bytes=len(first),
                              sha256=sha256(first).hexdigest(), first_ms=cold,
                              repeat_ms=times, median_ms=median(times))), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--large", action="store_true")
    args = parser.parse_args()
    cases = [(16, 16, "json"), (1024, 4, "json"), (1024, 4, "sqlite")]
    if args.large:
        cases.extend([(25000, 3, "json"), (1000, 200, "json")])
    for row in cases:
        measure(*row)
