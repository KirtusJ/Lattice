"""Directed simple path comparison including loops, duplicate arcs, reverse order."""
from itertools import permutations, product
from pathlib import Path
import sys
sys.path.insert(0, str(Path.cwd()))
from backend.mesh import path
if not __debug__:
    raise RuntimeError('Assertions required')
checks = 0
for n in [1,2,3,4]:
    vertices = range(n)
    all_edges = list(product(vertices, repeat=2))
    candidates = {}
    for a,b in all_edges:
        candidates[a,b] = [[a]] if a==b else [
            [a, *middle, b] for k in range(n-1)
            for middle in permutations([i for i in vertices if i not in (a,b)],k)]
    for mask in range(1<<len(all_edges)):
        edges = [e for j,e in enumerate(all_edges) if mask>>j & 1]
        available = set(edges)
        probe = list(reversed(edges)) + edges[::3]
        for a,b in all_edges:
            expected = next((p for p in candidates[a,b] if all(e in available for e in zip(p,p[1:]))),[])
            assert expected==path(n,probe,a,b), (n,probe,a,b,expected)
            checks+=1
    print(n, 'vertices', checks, 'cumulative route comparisons',flush=True)
