"""Measure the whole-field layout in a built checkout. No population inference."""
import argparse
from itertools import combinations
import math
import pathlib
import random
from statistics import fmean, median
import sys
from time import perf_counter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from core.field import field, _positions
from test.test_field import scene
from test.test_volume import project, thickness


def corpus(seed, large):
    rng = random.Random(seed)
    sizes = (181, 1024, 25000) if large else (181, 1024)
    for n in sizes:
        ids = [f'n{seed}-{i}' for i in range(n)]
        rng.shuffle(ids)
        path = [(i, i+1) for i in range(n-1)]
        yield 'isolated', ids, []
        yield 'chain', ids, path
        yield 'cycle', ids, path + [(n-1, 0)]
        yield 'star', ids, [(0, i) for i in range(1, n)]
        yield 'tree', ids, [(i, rng.randrange(i)) for i in range(1, n)]
        yield 'groups', ids, [pair for i in range(0, n, 6)
                              for pair in combinations(range(i, min(n, i+6)), 2)]
        # Small-world clusters, with a single bridge per boundary.
        yield 'bridges', ids, path + [(i, rng.randrange(i//30*30, i))
                                     for i in range(n) if i % 30 for _ in range(2)]
        yield 'random', ids, [(i, rng.randrange(n)) for i in range(n) for j in range(8)]
        if n == 181:
            yield 'complete', ids, list(combinations(range(n), 2))


def crowded(points, gap):
    """Fraction of points with another closer than gap (exact cell search)."""
    bins, hits = {}, set()
    for i, (x, y) in enumerate(points):
        a, b = math.floor(x/gap), math.floor(y/gap)
        for u in range(a-1, a+2):
            for v in range(b-1, b+2):
                for j in bins.get((u, v), ()):
                    if math.dist(points[i], points[j]) < gap:
                        hits.update((i, j))
        bins.setdefault((a, b), []).append(i)
    return len(hits) / len(points)


def controls():
    cloud = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)]
    assert thickness(cloud) == 1
    assert thickness([(x, y, x+y) for x, y, _ in cloud]) == 0
    assert crowded([(0., 0.), (1., 1.)], .1) == 0.
    assert crowded([(0., 0.), (-.01, .01), (1., 1.)], .1) == 2/3


def probe(name, ids, edges, seed):
    n = len(ids)
    _positions.cache_clear()
    start = perf_counter()
    p = field(scene(ids, edges))
    ms = (perf_counter() - start) * 1000
    assert len(p) == n
    assert all(len(q) == 3 and max(map(abs, q)) <= 1 for q in p)
    assert all(max(axis) == -min(axis) for axis in zip(*p))
    assert len(set(map(tuple, p))) == n
    depth = thickness(p)
    assert depth > 0
    _positions.cache_clear()
    rev = [(n-1-j, n-1-i) for i, j in reversed(edges)]
    assert p == field(scene(ids[::-1], rev))[::-1]
    pairs = sorted({tuple(sorted((i, j))) for i, j in edges if i != j})
    rng = random.Random(seed + n)
    random_pairs = [rng.sample(range(n), 2) for j in range(2*n)]
    def ratio(points):
        if not pairs:
            return 0
        return (fmean(math.dist(points[i], points[j]) for i, j in pairs) /
                fmean(math.dist(points[i], points[j]) for i, j in random_pairs))
    changed = pairs.copy()
    if changed:
        edit = changed.pop(len(changed)//2)
    else:
        edit = (0, 1)
        changed.append(edit)
    alt = field(scene(ids, changed))
    drift = [math.dist(u, v) for i, (u, v) in enumerate(zip(p, alt)) if i not in edit]
    noise = field(scene(ids, []))
    gap = .55/math.sqrt(n)
    initial = crowded(list(map(project, p)), gap)
    rotated = crowded([project(pt, .82, .41) for pt in p], gap)
    return (name, n, len(edges), ms, depth, ratio(p), ratio(noise),
            median(drift), max(drift), initial, rotated)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=230114)
    parser.add_argument('--large', action='store_true')
    args = parser.parse_args()
    controls()
    print('family n pins ms depth linkRatio noiseRatio medianDrift maxDrift initial rotated')
    for case in corpus(args.seed, args.large):
        row = probe(*case, args.seed)
        print(*row[:3], *(round(x, 5) for x in row[3:]), flush=True)
