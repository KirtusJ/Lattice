"""Fixed stress scenarios. No extrapolation from these local wall-clock samples."""
import json
import platform
import sys
import time
from itertools import product
from statistics import median

from test_mesh import mesh, oracle


def require(test, name):
    if not test:
        raise AssertionError(name)


def timed(name, args, check, function=mesh.analyze):
    elapsed = []
    for _ in range(3):
        t = time.perf_counter_ns()
        result = function(*args)
        elapsed.append(round((time.perf_counter_ns() - t) / 1_000_000, 3))
        check(result)
        del result
    print(json.dumps({"fixture": name, "elapsed_ms": elapsed, "median_ms": median(elapsed)}),
          flush=True)


def chain():
    n = 250_000
    root = n // 2
    edges = [(i, i+1) for i in range(n - 1)]

    def check(d):
        require(d["cycles"] == [] and d["orphans"] == [], "chain topology")
        require(d["incoming"] == [0] + [1]*(n-1), "chain in-degree")
        require(d["outgoing"] == [1]*(n-1) + [0], "chain out-degree")
        require(d["impact"] == list(range(root, -1, -1)) + [-1]*(n-root-1), "chain reverse")
        require(d["dependencies"] == [-1]*root + list(range(n-root)), "chain forward")

    timed("chain-250000", (n, edges, root), check)
    target = list(range(n))
    timed("witness-250000", (n, edges, 0, n-1),
          lambda out: require(out == target, "full path"), mesh.path)
    edges.append((n-1, 0))

    def ring(d):
        require(d["cycles"] == list(range(n)) and d["orphans"] == [], "ring topology")
        require(d["incoming"] == d["outgoing"] == [1]*n, "ring degree")
        require(d["impact"] == [0] + list(range(n-1, 0, -1)), "ring reverse")
        require(d["dependencies"] == list(range(n)), "ring forward")

    timed("ring-250000", (n, edges, 0), ring)


def dense():
    n = 512
    edges = list(product(range(n), repeat=2))
    edges.extend([(n-1, n), (n, n+1)])

    def check(d):
        require(d["cycles"] == list(range(n)) and d["orphans"] == [n+2], "clique topology")
        require(d["incoming"] == [n]*n + [1, 1, 0], "clique in-degree")
        require(d["outgoing"] == [n]*(n-1) + [n+1, 1, 0, 0], "clique out-degree")
        require(d["impact"] == [0] + [1]*(n-1) + [-1]*3, "clique reverse")
        require(d["dependencies"] == [0] + [1]*(n-1) + [2, 3, -1], "clique forward")

    timed("clique-tail-isolate-262146-edges", (n+3, edges, 0), check)


def sparse():
    n = 25_000
    edges = [(i, 0) for i in range(1, n)] * 8 + [(1, 0)] * 8

    def check(d):
        require(d["cycles"] == [] and d["orphans"] == [], "star topology")
        require(d["incoming"] == [200_000] + [0]*(n-1), "star in-degree")
        require(d["outgoing"] == [0, 16] + [8]*(n-2), "star out-degree")
        require(d["impact"] == [0] + [1]*(n-1), "star reverse")
        require(d["dependencies"] == [0] + [-1]*(n-1), "star forward")

    timed("star-25000-parallel-200000-edges", (n, edges, 0), check)


def revisions():
    rows = [(7, 8, 2), (9, 8, 0), (8, 8, 2), (7, 8, 1)] * 50_000
    target = [2, 1, 0, 1] * 50_000
    timed("pins-200000", (rows,), lambda out: require(out == target, "pins"), mesh.pins)


def exhaustive():
    edges = list(product(range(4), repeat=2))
    count = 0
    for mask in range(1 << len(edges)):
        chosen = [e for i, e in enumerate(edges) if mask & (1 << i)]
        for root in range(4):
            args = (4, chosen, root)
            require(mesh.analyze(*args) == oracle(*args), args)
            count += 1
    require(count == 262144, "coverage")
    print(json.dumps({"fixture": "four-vertex-all-directed-subsets", "roots_checked": count}))


if __name__ == "__main__":
    print(json.dumps({"python": platform.python_version(), "machine": platform.machine(),
                      "platform": sys.platform, "timer": "perf_counter_ns"}))
    mesh.analyze(1, [], 0)  # Exclude dynamic loading from timed calls.
    for scenario in chain, dense, sparse, revisions, exhaustive:
        scenario()
