"""A hand-calculated history. Run with python3 -B -m audit.virgo.transfer.branches."""
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from .exchange import cli, mcp, transfer, wire

EARLY = 'First · 台北'
LATER = 'Second · 名'
END = 10**9


def interval(start, end):
    return dict(type='lattice/time/v1', start=start, end=end)


def metric(xyz):
    return dict(type='lattice/metric/v1', xyz=xyz, frame='Bench', space='physical', unit='mm',
                radius=None, priority=50, measure='Point only', source='Synthetic')


def site(*path):
    return dict(type='lattice/section/v1', path=['Site', *path])


def fixture(folder):
    doc = folder / 'draft.json'
    cli(doc, 'init', 'Temporal bench')
    changes = [
        dict(op='create', id='p', title='Rule', kind='Protocol', rules=dict(use=['v1'], avoid=[]),
             components=[interval(-END, -1), site()]),
        dict(op='create', id='b', title='Probe', components=[interval(0, 0), site(), metric([3, 4, 12])],
             links=[dict(to='p'), dict(to='p', type='calibration')]),
        dict(op='create', id='a', title='Readout', role='Catalyst', links=[dict(to='b', propagate=True)],
             components=[interval(1, -1), metric([0, -0.0, 0]), site(None)]),
        dict(op='lock', name=EARLY),
        dict(op='revise', id='b', components=[metric([-1e-12, 1e12, 0]), interval(0, 0), site()]),
        dict(op='revise', id='p', rules=dict(use=['v2'], avoid=[])),
        dict(op='create', id='x', title='Note', payload={'label': 'Θ "east"\n𝄞', 'size': 1.0}),
        dict(op='revise', id='a', links=[dict(to='b', propagate=True), dict(to='x')]),
        dict(op='lock', name=LATER),
        dict(op='select', id='b', version=1),
        dict(op='canon', id='p', chosen=False)]
    cli(doc, 'apply', '-', data=wire(dict(expected=0, changes=changes)))
    result = cli(doc, 'export')
    # Reproducible exchange bytes across runs. Neither ordering nor visibility
    # may depend on a distinct revision timestamp.
    for row in result['revisions'] + result['locks']:
        row['created'] = '2026-12-27T00:00:00Z'
    return result


def run(folder):
    original = fixture(folder)
    db, saved, snapshot = transfer(folder, original)
    with sqlite3.connect(db.as_uri() + '?mode=ro', uri=True) as conn:
        assert conn.execute('SELECT source,target,pin,head,drift,no_canon FROM dependencies '
                            'ORDER BY source,target').fetchall() == [
            ('a', 'b', 2, 1, 1, 0), ('a', 'x', 1, 1, 0, 0),
            ('b', 'p', 1, 2, 1, 1), ('b', 'p', 1, 2, 1, 1)]
    conn.close()
    calls = [('slice', dict(tick=t)) for t in (-END, -1, 0, 1, END)]
    calls += [('slice', dict(step=i)) for i in (0, 3, 4, 7)]
    calls += [('slice', dict(lock=EARLY)), ('slice', dict(lock=LATER)), ('slice', {}),
              ('packet', dict(id='a', lock=EARLY, version=2)),
              ('diff', dict(before=LATER)), ('search', dict(text='Θ "east"\n𝄞')),
              ('why', dict(id='p', target='a', reverse=True)), ('guidance', dict(id='a'))]
    answers = mcp(saved, calls, 1, version='2025-06-18')
    # Expected visible IDs, risk in this same order, and number of omitted pins.
    expected = [('apx', [0, 0, 0], 1), ('apx', [0, 0, 0], 1),
                ('abx', [1, 0, 0], 2), ('ax', [0, 0], 1), ('ax', [0, 0], 1),
                ('', [], 0), ('abp', [0, 0, 0], 0), ('abp', [1, 0, 0], 0),
                ('abpx', [2, 1, 0, 0], 0), ('abp', [0, 0, 0], 0),
                ('abpx', [2, 1, 0, 0], 0), ('abpx', [1, 1, 0, 0], 0)]
    for frame, (ids, risks, omitted) in zip(answers[:12], expected, strict=True):
        nodes = frame['nodes']
        assert [(n['id'], n['risk']) for n in nodes] == list(zip(ids, risks)), frame
        assert frame['omitted'] == sum(n['outside'] for n in nodes) == omitted
        assert sum(n['incoming'] for n in nodes) == sum(n['outgoing'] for n in nodes) == len(frame['edges'])
        assert [n['id'] for n in nodes if n['spanError']] == (['a'] if ids else [])
    packet, diff, search, why, guidance = answers[12:]
    assert [(w['id'], w['version'], w['head']) for w in packet['warnings']] == [
        ('a', 2, 1), ('b', 2, 1), ('x', 1, None)]
    assert cli(db, 'check-packet', '-', '--against', data=wire(packet))['ok']
    assert [(r['id'], r['before'], r['after'], r['unsettled']) for r in diff] == [
        ('b', 2, 1, False), ('p', 2, 2, True)]
    assert [n['id'] for n in search['matches']] == ['x']
    assert why['path'] == ['p', 'b', 'a'] and list(map(len, why['relations'])) == [2, 1]
    assert len(guidance) == 1 and guidance[0]['rules']['use'] == ['v1'] and guidance[0]['depth'] == 2
    print('PASS five ticks, four prefixes, two locks and live, later packet under old lock, parallel pins')
    for path in (db, saved):
        for lock, a_risk, b_version in [(EARLY, 0, 1), (LATER, 2, 2), (None, 1, 1)]:
            flags = ['--lock', lock] if lock else []
            atlas = cli(path, 'atlas', *flags)
            a, b = atlas['points']
            assert a['id'] == 'a' and a['risk'] == a_risk and wire(a['xyz']) == b'[0,-0.0,0]'
            assert b['id'] == 'b' and b['version'] == b_version
            assert b['xyz'] == ([-1e-12, 1e12, 0] if b_version == 2 else [3, 4, 12])
            assert atlas['omitted'] == (1 if lock == EARLY else 2)
            frame = cli(path, 'regions', '--locate', 'b', *flags)
            assert frame['omitted'] == 1 and len(frame['edges']) == 1
            hidden = cli(path, 'regions', '--locate', 'a', *flags)
            assert hidden['nodes'][0]['risk'] == a_risk and hidden['title'] == 'Unnamed section'
        changes = [dict(op='rename', name='Draft'), dict(op='lock', name=EARLY)]
        cli(path, 'apply', '-', data=wire(dict(expected=1, changes=changes)), status=3)
        assert cli(path, 'export', raw=True) == wire(original)
        mixed = metric([1, 2, 3])
        mixed['unit'] = 'cm'
        cli(path, 'revise', 'b', '--data', wire(dict(components=[mixed])).decode())
        assert cli(path, 'atlas', status=2)['field'] == 'b'
        assert len(cli(path, 'atlas', '--lock', EARLY)['points']) == 2
        cli(path, 'regions', '--locate', 'a', '--snapshot', snapshot, status=3)
        cli(path, 'check-packet', '-', '--against', data=wire(packet), status=3)
        assert cli(path, 'verify')['generation'] == 2
        print('PASS', path.suffix, 'signed zero, extrema, rollback, mixed-unit rejection, stale region and packet')


if __name__ == '__main__':
    with TemporaryDirectory() as root:
        run(Path(root))
