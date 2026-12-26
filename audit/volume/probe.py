"""Run from a built checkout. Local geometry probes, no measurement of user outcomes."""
import argparse
from collections import Counter
from itertools import combinations
import json
import math
import pathlib
import random
import statistics as st
import sys
from time import perf_counter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from core.render import volume, _volume_positions
from core.sample import sample
from core.workspace import View
from test.test_volume import fixture, gaps, project, thickness


def corpus(seed, rounds):
    rng = random.Random(seed)
    for name in ('glass-bay', 'tide', 'review', 'observatory'):
        v = View(sample(name))
        yield name, v.keys, [(v.pos[e['source']], v.pos[e['to']]) for e in v.links]
    for i in range(rounds):
        for n in (4, 6, 9, 14, 17, 27, 40, 70, 108, 180):
            ids = [f'a{seed}_{i}_{n}_{j}' for j in range(n)]
            rng.shuffle(ids)
            path = [(j, j+1) for j in range(n-1)]
            tree = [(j, rng.randrange(j)) for j in range(1,n)]
            if i == 0:
                yield 'isolated', ids, []
                yield 'star', ids, [(0, j) for j in range(1,n)]
                yield 'path', ids, path
                yield 'cycle', ids, path+[(n-1, 0)]
                yield 'blocks', ids, [(a,b) for a,b in combinations(range(n), 2) if a//5 == b//5]
                edges = list(combinations(range(n),2))
                yield 'dense', ids, rng.sample(edges, min(len(edges), 2000))
            yield 'tree', ids, tree
            extra = [e for e in combinations(range(n), 2) if e[::-1] not in tree]
            yield 'web', ids, tree+rng.sample(extra, min(len(extra), n*2))


def probe(name, ids, edges):
    n = len(ids)
    _volume_positions.cache_clear()
    start = perf_counter()
    p = volume(fixture(ids, edges), ids)
    elapsed = (perf_counter()-start)*1000
    assert n == len(p) and all(len(row) == 3 and max(map(abs,row)) <= 1 for row in p)
    # Input-order replay with a separate native process, never a cache hit.
    _volume_positions.cache_clear()
    assert p == volume(fixture(ids, edges), ids[::-1])[::-1]
    single = list(edges)
    if single:
        removed = single.pop(len(single)//2)
    else:
        removed = (0,1)
        single.append(removed)
    alternate = volume(fixture(ids, single), ids)
    drifts = [math.dist(a,b) for k,(a,b) in enumerate(zip(p,alternate)) if k not in removed]
    neighbours = [math.dist(p[i],p[j]) for i,j in edges]
    projected = list(map(project,p))
    rotated = [project(pt, yaw=.82, pitch=.41) for pt in p]
    gap = gaps(projected)
    extent = [max(axis) - min(axis) for axis in zip(*p)]
    offcenter = max(abs(max(axis)+min(axis)) for axis in zip(*p))/2
    rms = math.sqrt(st.mean(sum(q*q for q in point) for point in p))
    total = st.mean(math.dist(a,b) for a,b in combinations(p,2))
    return dict(name=name, n=n, first=ids[0], edges=len(edges), ms=elapsed, min3=gaps(p),
                thickness=thickness(p), gap=gap, turned=gaps(rotated),
                edgeRatio=st.mean(neighbours)/total if neighbours else None,
                extent=min(extent), offcenter=offcenter, rms=rms, medianDrift=st.median(drifts),
                maxDrift=max(drifts))


def summary(rows):
    def describe(key):
        a = [r[key] for r in rows if r[key] is not None]
        print(key, 'min median max', *(round(v, 5) for v in (min(a),st.median(a),max(a))))
    print(len(rows), dict(Counter(r['name'] for r in rows)))
    for key in ['thickness', 'gap', 'turned', 'min3', 'edgeRatio', 'extent', 'offcenter',
                'rms', 'medianDrift', 'maxDrift', 'ms']:
        describe(key)
    for field in ('thickness', 'gap', 'min3', 'turned'):
        print(field, 'worst', [(r['name'],r['first'],round(r[field],4)) for r in sorted(rows,key=lambda x:x[field])[:4]])
    large = [r for r in rows if r['n']>=17]
    for field in ('gap','turned'):
        print('crowded',field,sum(r[field]<.08 for r in large),'/', len(large))
    sparse = [r for r in large if 0<r['edges']<=3*r['n']]
    print('sparse: average edge shorter than all pairs',sum(r['edgeRatio']<1 for r in sparse),'/',len(sparse))
    print('per-drawing median displacement on one edge edit, n >= 17',round(st.median(r['medianDrift'] for r in large),5))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed',default=98291,type=int)
    parser.add_argument('--rounds',default=6,type=int)
    parser.add_argument('--json',type=pathlib.Path)
    args = parser.parse_args()
    records = [probe(*case) for case in corpus(args.seed,args.rounds)]
    if args.json:
        args.json.write_text(json.dumps(records))
    summary(records)
