"""Rehearse a visual refresh in Lattice. The default command only verifies."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "audit/virgo/guide")]
import rendered  # noqa: E402
from core.document import blank, digest, encoded  # noqa: E402
from core.query import query  # noqa: E402
from core.storage import Store  # noqa: E402
from core.workspace import apply  # noqa: E402

OUT = HERE / "Gallery.json"
SOURCE = '0a2d8a70368c59be9cd7024bfe91f3ed5e19c576'


def build():
    prior = {}
    for row in (ROOT/"audit/virgo/SHA256SUMS").read_text(encoding="utf-8").splitlines():
        value, name = row.split('  ', 1)
        if name.startswith('docs/screens/'):
            prior[name] = value
    rows = rendered.require(ROOT, json.loads((ROOT/'audit/virgo/guide/expected.json').read_bytes()))
    live = {row['path']: sha256((ROOT/row['path']).read_bytes()).hexdigest() for row in rows}
    assert prior.keys() <= live.keys()
    assert len(prior) == 17 and len(live) == 22
    assert len(set(live.values())) == len(live)
    bundle = {}
    for row in rows:
        bundle.setdefault(row['path'], []).append(dict(page=row['page'], alt=row['alt']))
    # Reconstructed stages. Fixed example timestamps are labels, not capture times.
    doc = blank('Lattice · Visual review')
    def save(name, changes):
        nonlocal doc
        created = f"2026-12-27T04:{doc['generation']:02d}:00Z"
        doc = apply(doc, changes+[dict(op='lock', name=name)], doc['generation'], lambda: created)[0]
        result = query(doc, dict(query="diagnostics"))
        print(name, 'direct', len(result['direct']), 'indirect', len(result['indirect']))
        return result

    def key(path):
        return Path(path).stem

    def refs(paths):
        return [dict(to=key(path), type='shows', propagate=False) for path in sorted(paths)]

    def picture(path, checksum, commit):
        return dict(op='create', id=key(path), title=Path(path).name, kind='Capture', role='Active',
                    facts=dict(path=path, sha256=checksum, source=commit))

    first = [picture(path, prior[path], '7f98dd8') for path in sorted(prior)]
    first += [dict(op='create', id='pages', title='Check every image against its guide',
                   body='Retain the original selection while screens change.', kind='Work item',
                   role='Active', facts=dict(status='Done'), links=refs(prior)),
              dict(op='create', id='publish', title='Publish the reading set', kind='Work item',
                   role='Active', facts=dict(status='Done'), links=refs(['pages']))]
    assert not save('Previous set', first)['direct']
    edits = [dict(picture(p, h, SOURCE), op='revise' if p in prior else 'create')
             for p,h in sorted(live.items()) if prior.get(p) != h]
    result = save('Captures replaced', edits)
    assert len(result['direct']) == 14 and result['indirect'] == ['publish']
    check = dict(op='revise', id='pages', links=refs(live), payload=bundle,
                 facts=dict(status='In review'), body='Check the ordered captions and exact files in the guides.')
    result = save('Caption review', [check])
    assert [(r['source'], r['to']) for r in result['direct']] == [('publish','pages')]
    close = [dict(op='revise', id='pages', facts=dict(status='Done')),
             dict(op='revise', id='publish', links=refs(['pages']),
                  body='The workbench guides use the new set of 22 views.')]
    result = save('Reading set', close)
    assert not result['direct'] and not result['indirect']
    return encoded(doc)+b'\n'


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    data = build()
    if sys.argv[1:] == ['--write-new']:
        with OUT.open('xb') as stream:
            stream.write(data)
    elif len(sys.argv) > 1:
        raise SystemExit('Only --write-new creates a missing catalogue')
    assert OUT.read_bytes() == data
    doc = json.loads(data)
    for extension in ('sqlite', 'json'):
        with TemporaryDirectory() as d:
            store = Store(Path(d)/('review.'+extension))
            store.init(doc)
            loaded = store.read()
            assert digest(loaded) == digest(doc)
            for lock, count in zip(doc['locks'], [17, 17, 17, 22], strict=True):
                packet = query(loaded, dict(query='packet', id='publish', lock=lock['name'], budget=1000000))
                assert len(packet['inputs']) == count+1
            print(extension, digest(loaded))


if __name__ == '__main__':
    main()
