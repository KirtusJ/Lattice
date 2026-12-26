"""Deterministic UI meshes. All titles, evidence and timestamps are synthetic."""
def mesh(n, shape):
    def label(i):
        return f'n{i:05d}'

    def refs(i):
        if shape == 'clique':
            return [j for j in range(n) if j != i]
        if shape == 'cycle':
            # A loop, both directions between 0 and 1, an external tail, an island.
            return [[0, 1, 1], [0], [1], []][i]
        if shape == 'path':
            return [i-1] if i else []
        raise ValueError(shape)

    rows = []
    for i in range(n):
        title = f'Station {i:05d}'
        if shape == 'cycle':
            title += ' · ' + 'WWWW' * 36
        links = [dict(to=label(j), version=1, type=f'cites-{k}', propagate=False)
                 for k,j in enumerate(refs(i))]
        rows.append(dict(id=label(i), title=title, links=links, version=1, parent=None,
                         role=('Catalyst','Active','Seed')[i % 3], kind='Note', author='QA',
                         body='', facts={}, components=[], payload=None, rules={'use':[], 'avoid':[]},
                         created='2026-12-26T00:00:00Z'))
    return {'format':'lattice/v1', 'name':f'{shape} {n}', 'generation':1, 'revisions':rows,
            'heads':{r['id']:1 for r in rows}, 'unsettled':[], 'locks':[]}


def pins(doc, ids):
    """Collapse parallels only when counting drawn arrows. A warning should win."""
    chosen = set(ids)
    lookup = {}
    for r in doc['revisions']:
        a = r['id']
        if a not in chosen or r['version'] != doc['heads'][a]:
            continue
        for e in r['links']:
            b = e['to']
            if b in chosen:
                stale = b in doc['unsettled'] or doc['heads'][b] != e['version']
                lookup[a,b] = stale or lookup.get((a,b), False)
    return sorted([a,b,flag] for (a,b),flag in lookup.items())


def hops(doc, root, reverse):
    edges = [(b,a) if reverse else (a,b) for a,b,_ in pins(doc,doc['heads'])]
    seen = {root}
    for _ in range(2):
        seen |= {b for a,b in edges if a in seen}
    return seen
