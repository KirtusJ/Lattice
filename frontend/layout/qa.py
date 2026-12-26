"""Rebuild the Humboldt layout and check its actual geometry and error contract."""
import argparse
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import random
import re
import statistics
import subprocess
import tempfile
import time

HERE = Path(__file__).resolve().parent
POINT = re.compile(rb"(-?[0-9]+) (-?[0-9]+)\n")
TIDE = [(2, 0), (2, 1), (3, 2), (4, 2), (5, 4), (5, 3)]
FIELD = TIDE + [
    (6, 1), (7, 4), (7, 6), (8, 5), (8, 7), (9, 8), (10, 5), (11, 10),
    (12, 11), (12, 8), (13, 0), (14, 13), (14, 3), (15, 14), (15, 10),
]


# Retained failure output on the first portrait conflict in stress_check.
L0_PORTRAIT = [
    (273, 1732), (162, 1481), (239, 1358), (112, 1793), (224, 1986), (204, 1431),
    (123, 1844), (106, 1986), (200, 1600), (180, 1540), (197, 1916), (80, 1917),
    (84, 1627), (155, 1733), (93, 1287), (44, 1555), (222, 1660), (-33, 1662),
    (170, 1213), (149, 2062), (122, 1360), (240, 1805), (23, 2060), (210, 1287),
]


def packet(n, edges, root=-1, w=820, h=620):
    return (f"{n} {w} {h} {root}\n" + "".join(f"{i} {j}\n" for i, j in edges)).encode()


def run(runtime, program, data, valid=True):
    start = time.perf_counter_ns()
    r = subprocess.run(
        [runtime, "run", program, "-"], input=data, capture_output=True, timeout=10
    )
    ms = (time.perf_counter_ns() - start) / 1e6
    if not valid:
        if r.returncode != 1 or r.stdout or not r.stderr:
            raise ValueError(f"expected rejection with no output for {data[:60]!r}, got {r}")
        return
    if r.returncode or r.stderr:
        raise ValueError(f"expected success for {data[:60]!r}, got {r.stderr!r}")
    rows = list(POINT.finditer(r.stdout))
    if b"".join(p[0] for p in rows) != r.stdout or len(rows) != int(data.split()[0]):
        raise ValueError(f"wrong coordinate count or grammar: {r.stdout[:100]!r}")
    return [(int(p[1]), int(p[2])) for p in rows], ms


def turn(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def crosses(a, b, c, d):
    return turn(a, b, c) * turn(a, b, d) < 0 and turn(c, d, a) * turn(c, d, b) < 0


def near(a, b, c, radius=16):
    # Exact point-to-segment distance comparison in squared pixels.
    if sum((x-y) * (z-y) for x, y, z in zip(c, a, b)) <= 0:
        return math.dist(a, c) < radius
    if sum((x-y) * (z-y) for x, y, z in zip(c, b, a)) <= 0:
        return math.dist(b, c) < radius
    return turn(a, b, c) ** 2 < radius**2 * sum((x-y)**2 for x, y in zip(a, b))


def label(a, b, c):
    # Axis-aligned 100 x 22 label centered 28 px under a vertex. Separating
    # axes are X, Y and the line normal. Contact at the boundary is counted.
    x, y = c[0], c[1] + 28
    if x + 50 < min(a[0], b[0]) or x - 50 > max(a[0], b[0]):
        return False
    if y + 11 < min(a[1], b[1]) or y - 11 > max(a[1], b[1]):
        return False
    return abs(turn(a, b, (x, y))) <= 50 * abs(b[1] - a[1]) + 11 * abs(b[0] - a[0])


def metrics(points, links):
    # Counts on straight edges. The interactive browser may draw curves.
    pairs = sorted({tuple(sorted((i, j))) for i, j in links if i != j})
    lines = [(points[i], points[j]) for i, j in pairs]
    n = len(points)
    overlaps = sum(abs(a[0]-b[0]) < 100 and abs(a[1]-b[1]) < 54
                   for a, b in itertools.combinations(points, 2))
    crossings = sum(crosses(*s, *t) for s, t in itertools.combinations(lines, 2))
    occluded = labels = 0
    for (i, j), (a, b) in zip(pairs, lines):
        for k in range(n):
            if k != i and k != j:
                occluded += near(a, b, points[k])
                labels += label(a, b, points[k])
    return overlaps, crossings, occluded, labels


def cases():
    yield "singleton", 1, []
    yield "pair", 2, [(0, 1)]
    yield "tide", 6, TIDE
    yield "field", 16, FIELD
    sample = json.loads((HERE.parents[1] / "samples" / "glass-bay.json").read_text(encoding="utf-8"))
    index = {name: i for i, name in enumerate(sorted(sample["heads"]))}
    mesh = [(index[r["id"]], index[e["to"]]) for r in sample["revisions"]
            if sample["heads"][r["id"]] == r["version"] for e in r["links"]]
    yield "glass-bay", len(index), mesh
    yield "path", 24, [(i+1, i) for i in range(23)]
    yield "star", 22, [(i, 0) for i in range(1, 22)]
    yield "tree", 23, [(i, (i-1)//2) for i in range(1, 23)]
    yield "ring", 21, [(i, (i+1)%21) for i in range(21)]
    yield "islands", 20, TIDE + [(i+6, j+6) for i, j in TIDE] + [(13, 14), (15, 16)]
    yield "isolated", 18, []
    yield "twins", 18, [(i, j) for i in (0, 1) for j in range(2, 18)]
    yield "braid", 19, [(i, (i+1)%19) for i in range(19)] + [
        (i, (i+4)%19) for i in range(0, 18, 3)
    ]
    yield "clique", 16, list(itertools.combinations(range(16), 2))
    yield "ladder", 24, [(i, i+2) for i in range(22)] + [(i, i+1) for i in range(0, 24, 2)]


def invalid():
    for n, w, h, root in [(0, 820, 620, -1), (181, 820, 620, -1),
                           (6, 399, 620, 3), (6, 3201, 620, 3),
                           (6, 820, 399, 3), (6, 820, 3201, 3),
                           (6, 820, 620, 6), (6, 820, 620, -2)]:
        yield packet(n, [], root, w, h)
    yield packet(6, [(1, 2)] * 2001)
    yield packet(6, [(0, 6)])
    yield packet(6, [(-1, 0)])
    yield packet(6, [(0, -1)])
    yield b""
    yield b"2 x 800 -1\n"
    yield b"2 800 800 -1"
    yield b"02 800 800 -1\n"
    yield b"2 800 800 -1\n1 0"
    yield b"2 800 800 -1\n0  1\n"
    yield b"2 800 800 -1\n 0 1\n"
    yield b"2 800 800 -1\n\n"
    yield b"2 800 800 -1\n1\x00 0\n"
    yield b"2 800 800 -1\n0 0\njunk\n"
    yield b"2 800 800 -1\n" + b"0" * 16101


def controls():
    # A defective metric could trivially report an empty result each time.
    if metrics(L0_PORTRAIT, [])[0] != 2:
        raise ValueError("failed to reproduce the initial portrait conflict count")
    if metrics([(0, 0), (0, 0)], []) != (1, 0, 0, 0):
        raise ValueError("failed to detect coincident nodes")
    if metrics([(0, 0), (200, 200), (0, 200), (200, 0)], [(0, 1), (2, 3)]) != (0, 1, 0, 0):
        raise ValueError("failed to detect a transverse crossing")
    if metrics([(0, 0), (200, 0), (100, 0), (100, -28)], [(0, 1)]) != (1, 0, 1, 1):
        raise ValueError("failed to distinguish label and node obstructions")
    if metrics([(0, 0), (0, 200), (200, 0)], [(0, 1), (2, 0)]) != (0, 0, 0, 0):
        raise ValueError("unexpected conflict on a clean drawing")


def spacing(points):
    for a, b in itertools.combinations(points, 2):
        if abs(a[0] - b[0]) < 116 and abs(a[1] - b[1]) < 72:
            raise ValueError(f"violated padded clearance at {a} and {b}")


def check(runtime, program, stress=False):
    controls()
    print("fixture       n    m   boxes  crossings   nodes  labels    median ms")
    for name, n, edges in cases():
        data = packet(n, edges)
        points, ms = run(runtime, program, data)
        times = [ms]
        for duplicate in [data, packet(n, [(j, i) for i, j in reversed(edges)] * 2 + [(0, 0)])]:
            again, ms = run(runtime, program, duplicate)
            times.append(ms)
            if points != again:
                raise ValueError(f"unstable geometry in {name}")
        root = n // 2
        focused, _ = run(runtime, program, packet(n, edges, root))
        expected = [(410 + x - points[root][0], 310 + y - points[root][1]) for x, y in points]
        if focused != expected:
            raise ValueError(f"focus changed geometry in {name}")
        spacing(points)
        boxes, cross, nodes, labels = metrics(points, edges)
        print(f"{name:11} {n:3} {len(edges):4} {boxes:7} {cross:10} {nodes:7} {labels:7} {statistics.median(times):12.2f}")
        if boxes:
            raise ValueError(f"overlap in {name}")
        if name in {"tide", "field", "path", "tree", "ring", "islands"} and (cross or nodes or labels):
            raise ValueError(f"regression on a clean reference drawing in {name}")
        if name == "glass-bay" and (cross > 1 or nodes or labels):
            raise ValueError("Glass Bay clearance regression")
    failures = list(invalid())
    for sample in failures:
        run(runtime, program, sample, False)
    print(f"{len(failures)} malformed packets rejected without positions")
    if stress:
        stress_check(runtime, program)
        for seed in [3391, 20261226]:
            panel(runtime, program, seed)
        long_meshes(runtime, program)


def stress_check(runtime, program):
    timings = []
    rng = random.Random(90210)
    for n in [1, 2, 6, 14, 17, 24, 48, 90, 127, 180]:
        for w, h in [(400, 400), (820, 620), (3200, 3200), (3200, 400), (400, 3200)]:
            for m in [0, n * 2, 2000]:
                edges = [(rng.randrange(n), rng.randrange(n)) for _ in range(m)]
                data = packet(n, edges, rng.randint(-1, n-1), w, h)
                points, ms = run(runtime, program, data)
                timings.append(ms)
                spacing(points)
    print(f"{len(timings)} stress cases, median {statistics.median(timings):.2f} ms, maximum {max(timings):.2f} ms")


def panel(runtime, program, seed):
    """Forty trees and trees with chords, shuffled to remove index cues."""
    rng = random.Random(seed)
    results = []
    times = []
    for extra in [0, 3, 8, 14]:
        for n in [14, 16, 18, 19, 20, 21, 22, 23, 24, 25]:
            links = [(i, rng.randrange(i)) for i in range(1, n)]
            missing = [(i, j) for i in range(n) for j in range(i) if (i, j) not in links]
            links.extend(rng.sample(missing, extra))
            permutation = list(range(n))
            rng.shuffle(permutation)
            edges = [(permutation[i], permutation[j]) for i, j in links]
            points, ms = run(runtime, program, packet(n, edges))
            spacing(points)
            results.append(metrics(points, edges))
            times.append(ms)
    print(f"seed {seed}, {len(results)} drawings, sums {tuple(map(sum, zip(*results)))}, "
          f"median {statistics.median(times):.2f} ms, maximum {max(times):.2f} ms")


def long_meshes(runtime, program):
    # The L2 spiral gave 264 crossings on a simple 180-node chain.
    rng = random.Random(2026)
    total = 0
    for n in [51, 100, 180]:
        for closed in [False, True]:
            ids = list(range(n))
            for attempt in range(3):
                if attempt:
                    rng.shuffle(ids)
                edges = [(ids[i], ids[(i+1) % n]) for i in range(n-1+closed)]
                points, _ = run(runtime, program, packet(n, edges))
                spacing(points)
                summary = metrics(points, edges)
                if any(summary):
                    raise ValueError(f"long mesh conflict n={n} closed={closed} metrics={summary}")
                total += 1
    print(f"{total} long paths and rings, no measured conflicts")


def accepts(data):
    """Independent reference grammar for the one-byte substitution sweep."""
    if not re.fullmatch(rb"\d+ \d+ \d+ -?\d+\n(?:\d+ \d+\n)*", data):
        return False
    header, *rows = data.splitlines()
    n, w, h, root = map(int, header.split())
    edges = [tuple(map(int, row.split())) for row in rows]
    return (1 <= n <= 180 and 400 <= w <= 3200 and 400 <= h <= 3200
            and -1 <= root < n and len(edges) <= 2000
            and all(0 <= v < n for pair in edges for v in pair)
            and packet(n, edges, root, w, h) == data)


def mutate(runtime, program):
    data = packet(3, [(2, 1)], 1)
    accepted = rejected = 0
    for i, original in enumerate(data):
        for value in range(256):
            if value == original:
                continue
            changed = data[:i] + bytes([value]) + data[i+1:]
            if accepts(changed):
                points, _ = run(runtime, program, changed)
                spacing(points)
                accepted += 1
            else:
                run(runtime, program, changed, False)
                rejected += 1
    print(f"{accepted + rejected} single-byte replacements, {accepted} accepted, {rejected} rejected")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--humboldt", default=os.environ.get("HUMBOLDT", "humboldt"))
    parser.add_argument("--stress", action="store_true")
    parser.add_argument("--mutate", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        program = Path(folder) / "layout.hb"
        subprocess.run([args.humboldt, "make", HERE / "layout.txt", "--output", program], check=True)
        print("HB03", hashlib.sha256(program.read_bytes()).hexdigest())
        check(args.humboldt, program, args.stress)
        if args.mutate:
            mutate(args.humboldt, program)


if __name__ == "__main__":
    main()
