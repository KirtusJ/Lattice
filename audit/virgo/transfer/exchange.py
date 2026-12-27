"""Run with python3 -B -m audit.virgo.transfer.exchange after make all."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
import subprocess
from tempfile import TemporaryDirectory


def wire(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False,
                      separators=(',', ':'), sort_keys=True).encode()


def cli(db, *args, data=b'', status=0, raw=False):
    proc = subprocess.run(['./lattice', '--db', str(db), *map(str, args)],
                          capture_output=True, input=data, timeout=45)
    assert proc.returncode == status, (args, proc.returncode, proc.stderr[:256])
    assert not (proc.stdout if status else proc.stderr), args
    result = proc.stderr if status else proc.stdout
    return result if raw else json.loads(result)


def mcp(db, calls, generation, version='2025-11-25'):
    requests = []

    def send(method, params, notify=False):
        request = dict(jsonrpc='2.0', method=method, params=params)
        if not notify:
            request['id'] = len(requests)
        requests.append(request)

    send('initialize', dict(protocolVersion=version, capabilities={},
                            clientInfo=dict(name='exchange', version='1')))
    send('notifications/initialized', {}, True)
    send('tools/list', {})
    for name, args in calls:
        send('tools/call', dict(name='lattice_' + name, arguments=args))
    answer = cli(db, 'mcp', data=b''.join(wire(r) + b'\n' for r in requests), raw=True)
    rows = [json.loads(line) for line in answer.rstrip(b'\n').split(b'\n')]
    assert [r['id'] for r in rows] == [r['id'] for r in requests if 'id' in r]
    assert all(r['jsonrpc'] == '2.0' and 'error' not in r for r in rows)
    assert rows[0]['result']['protocolVersion'] == version
    tools = rows[1]['result']['tools']
    assert len(tools) == 15 and all(t['annotations']['readOnlyHint'] for t in tools)
    answers = []
    for (name, args), row in zip(calls, rows[2:], strict=True):
        tool = next(t for t in tools if t['name'] == 'lattice_' + name)
        result = row['result']
        assert not result['isError'], row
        body = result['structuredContent']
        assert result['content'] == [dict(type='text', text=wire(body).decode())]
        assert body['generation'] == generation
        # Read the same query through the terminal, using the announced argument names.
        required = tool['inputSchema']['required']
        argv = [name, *(args[key] for key in required)]
        for key in args.keys() - set(required):
            if args[key] is True:
                argv.append('--' + key)
            else:
                argv.extend(['--' + key, args[key]])
        assert cli(db, *argv, raw=True) == wire(body['value']) + b'\n', (name, args)
        answers.append(body['value'])
    print('CLI and MCP', db.suffix, version, len(calls), 'calls,', len(set(n for n, _ in calls)),
          'tools, text and structured content agree', flush=True)
    return answers


def transfer(folder, original):
    db, restored = folder/'étude #1.sqlite', folder/'restored.json'
    data = wire(original)
    snapshot = sha256(data).hexdigest()
    assert cli(db, 'validate', '-', data=data)['ok']
    assert cli(db, 'import', '-', data=data)['sha256'] == snapshot
    cli(db, 'export', restored)
    assert restored.read_bytes() == data
    for path in (restored, db):
        check = cli(path, 'verify')
        assert check['ok'] and check['sha256'] == snapshot
        assert cli(path, 'export', raw=True) == data
        cli(path, 'import', '-', data=data, status=3)
        assert cli(path, 'verify') == check
    with sqlite3.connect(db.as_uri() + '?mode=ro', uri=True) as conn:
        assert dict(conn.execute('SELECT id, version FROM objects')) == original['heads']
        revs = [json.loads(x) for x, in conn.execute('SELECT document FROM revisions ORDER BY seq')]
        assert wire(revs) == wire(original['revisions'])
    conn.close()
    print('JSON → SQLite → JSON', len(data), 'bytes,', snapshot, 'overwrite rejected', flush=True)
    return db, restored, snapshot


def region_census(doc, snapshot, lock):
    # Walk the public projection in memory. Compare authored paths against
    # the original components, even below page and subdivision boundaries.
    from core.regions import Regions
    from core.workspace import View
    tree = Regions(View(doc, lock), snapshot)
    seen, frames = {}, set()

    def walk(key, path, count):
        assert key not in frames
        frames.add(key)
        frame = tree.frame(key)
        assert frame['count'] == count and frame['snapshot'] == snapshot
        nodes, groups = frame['nodes'], frame['groups']
        assert len(nodes) + len(groups) <= 16
        assert len(nodes) + sum(g['count'] for g in groups) == count
        for node in nodes:
            assert node['id'] not in seen
            seen[node['id']] = path
        for g in groups:
            walk(g['key'], path + ([g['title']] if g['kind'] == 'authored' else []), g['count'])

    walk('root', [], len(doc['heads']))
    assert seen == {r['id']: next(c['path'] for c in r['components'] if c['type'] == 'lattice/section/v1')
                    for r in doc['revisions']}
    print('Regions', len(frames), 'frames,', len(seen), 'paths exactly once,', lock or 'live', flush=True)
    return tree


def run(folder):
    for name, sample in [('Virgo', 'virgo'), ('Local-Group', 'local-group')]:
        published = Path('docs/example', name + '.html').read_bytes()
        raw = wire(json.loads(Path('examples', name + '.json').read_bytes()))
        for suffix in ('.sqlite', '.json'):
            path = folder / (name + suffix)
            cli(path, 'init', '--sample', sample)
            assert cli(path, 'export', raw=True) == raw
            offline = folder/(path.name + '.html')
            cli(path, 'atlas', '--output', offline)
            assert offline.read_bytes() == published, name
        print('init --sample', sample, 'both stores match workspace and shipped HTML', flush=True)
    source = Path('examples/Virgo.json')
    doc = json.loads(source.read_bytes())
    rows = {r['id']: r for r in doc['revisions']}
    local = {k for k, r in rows.items() if r['facts'].get('list') == 'Local Group'}
    cluster = {k for k, r in rows.items() if r['facts'].get('nest') == 41220}
    assert (len(rows), len(local), len(cluster)) == (1458, 106, 161)
    assert local.isdisjoint(cluster)
    lock = doc['locks'][0]['name']
    db, restored, snapshot = transfer(folder, doc)
    for path, selection in [(db, None), (restored, lock)]:
        flags = ['--lock', selection] if selection else []
        atlas = cli(path, 'atlas', *flags)
        assert atlas['snapshot'] == snapshot and atlas['lock'] == selection and atlas['omitted'] == 0
        assert len(atlas['points']) == len(rows)
        assert {p['id'] for p in atlas['points']} == set(rows)
        for point in atlas['points']:
            row = rows[point['id']]
            metric, = (c for c in row['components'] if c['type'] == 'lattice/metric/v1')
            for key in ('space', 'unit', 'frame'):
                assert atlas[key] == metric[key]
            for key in ('xyz', 'radius', 'measure', 'source', 'priority'):
                assert wire(point[key]) == wire(metric[key]), (row['id'], key)
            assert point['info'].get('list') == row['facts'].get('list')
            assert point['info']['distance_ref'] == row['facts']['distance_ref']
        report = folder/(path.name + '.html')
        cli(path, 'atlas', *flags, '--output', report)
        encoded, = re.findall(rb"<meta name='atlas-packet' content='([^']+)'>", report.read_bytes())
        assert b64decode(encoded, validate=True) == wire(atlas)
        print('Atlas', selection or 'live', len(rows), 'points, source references, HTML and JSON agree', flush=True)
        tree = region_census(doc, snapshot, selection)
        for key in ('mw', 'pgc_41361', 'pgc_5060076'):
            found = cli(path, 'regions', '--locate', key, *flags)
            assert found == tree.locate(key)
            assert cli(path, 'regions', found['key'], '--snapshot', snapshot, *flags) == found
        cli(path, 'regions', found['key'], '--snapshot', snapshot,
            *([] if selection else ['--lock', lock]), status=2)

    calls = [('summary', {}), ('show', dict(id='pgc_41361', lock=lock)),
             ('versions', dict(id='mw')), ('compare', dict(id='mw', version=1)),
             ('packet', dict(id='pgc_41361', lock=lock)), ('trace', dict(id='mw')),
             ('guidance', dict(id='mw')), ('graph', dict(id='mw')),
             ('slice', dict(step=106)), ('impact', dict(id='mw')),
             ('dependencies', dict(id='pgc_41361')), ('why', dict(id='mw', target='pgc_41361', reverse=True)),
             ('diagnostics', {}), ('diff', dict(before=lock)),
             ('search', dict(text='Virgo Cluster', limit=500)), ('slice', dict(tick=-10**9)),
             ('slice', dict(lock=lock)), ('search', dict(text='Virgo Cluster', offset=160, limit=1))]
    answers = mcp(db, calls, doc['generation'])
    summary, show, versions, compare, packet, trace, guidance, graph, prefix, impact, deps, why, diagnostic, diff, search, tick, saved, last = answers
    assert summary['records'] == summary['revisions'] == 1458
    assert wire(show) == wire(packet['output']) == wire(rows['pgc_41361'])
    assert not packet['inputs'] and cli(restored, 'check-packet', '-', '--against', data=wire(packet))['ok']
    assert len(versions) == 1 and versions[0]['selected'] and not compare['changes']
    assert len(trace) == 1 and trace[0]['id'] == 'mw' and trace[0]['depth'] == 0
    assert not any((impact, deps, guidance, diff, why['found'], graph['edges']))
    assert sorted(diagnostic['orphan']) == sorted(rows)
    assert set(n['id'] for n in prefix['nodes']) == local
    assert all(n['unsettled'] is None for n in prefix['nodes'])
    assert tick['nodes'] == saved['nodes'] and {n['id'] for n in tick['nodes']} == set(rows)
    assert {n['id'] for n in search['matches']} == cluster and search['total'] == 161
    assert last['matches'] == search['matches'][160:]
    assert cli(db, 'export', raw=True) == wire(doc) == cli(restored, 'export', raw=True)
    print('PASS Virgo 106 local, 161 cluster, 1458 untimed, packet across stores and search page boundary')


if __name__ == '__main__':
    with TemporaryDirectory() as root:
        run(Path(root))
