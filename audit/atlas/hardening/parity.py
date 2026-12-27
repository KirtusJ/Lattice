"""Print deterministic result digests for comparing two built archives."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import sys

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parents[1]/"prelogic")]
from check import author
from core.document import Fault, encoded
from core.query import query


def probes(doc, rng):
    for state in [*doc['locks'], doc]:
        scope = {} if state is doc else dict(lock=state['name'])
        key = rng.choice(sorted(state['heads']))
        for name in ('show', 'versions', 'compare', 'packet', 'trace', 'guidance'):
            req = dict(query=name, id=key, **scope)
            if name == 'compare':
                req['version'] = 1
            yield req
            yield dict(req, id='absent')
            yield dict(req, lock='missing')
            if name != "versions":
                for version in (1, 4, 5):
                    yield dict(req, version=version)
        yield dict(query="packet", id=key, budget=1, **scope)


def main():
    rng = random.Random(981661)
    totals = Counter()
    witness = hashlib.sha256()
    for _ in range(100):
        doc = author(rng)
        original = encoded(doc)
        witness.update(original + b'\n')
        for req in probes(doc, rng):
            try:
                data = dict(ok=query(doc, req))
                totals['accepted'] += 1
            except Fault as exc:
                data = dict(error=exc.detail())
                totals[exc.code] += 1
            witness.update(encoded([req, data]) + b'\n')
        assert original == encoded(doc)
    print(json.dumps(dict(counts=totals, sha256=witness.hexdigest()), sort_keys=True))


if __name__ == "__main__":
    main()
