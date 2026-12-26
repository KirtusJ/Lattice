"""Full traversal cost through the restricted CLI server, using four readers."""
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import http.client
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'test'))
from regions_stress import fixture
from test_region_host import post


def census(case):
    raw = fixture(case)
    doc = json.loads(raw)
    expected = {r['id']: r for r in doc['revisions']}
    assert len(expected) == len(doc['heads']) == len(doc['revisions'])
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / 'case.json'
        path.write_bytes(raw)
        start = time.monotonic()
        with subprocess.Popen([ROOT / 'lattice', '--db', path, 'serve', '--regions-only',
                               '--workers', '8', '--port', '0', '--announce'], stdout=subprocess.PIPE) as proc:
            try:
                host = json.loads(proc.stdout.readline())['url'].split('/')[2]
                with closing(http.client.HTTPConnection(host, timeout=15)) as client:
                    client.request('GET', '/regions')
                    token = re.search(rb'name="lattice-session" content="([^"]+)"', client.getresponse().read())[1]
                server = SimpleNamespace(host=host, token=token.decode())
                status, first = post(server, dict(action='region'), timeout=30)
                assert status == 200
                cold = time.monotonic() - start
                snap = json.loads(first)['snapshot']

                def read(key):
                    code, data = post(server, dict(action='region', key=key, snapshot=snap), timeout=20)
                    assert code == 200, (key, code)
                    return data

                queue = deque([('root', (), len(expected))])
                seen = set()
                total = depth = largest = shown = omitted = 0
                with ThreadPoolExecutor(4) as workers:
                    while queue:
                        batch = [queue.popleft() for _ in range(min(32, len(queue)))]
                        for (key, trail, count), body in zip(batch, workers.map(read, [x[0] for x in batch])):
                            if key == 'root':
                                assert body == first
                            assert key not in seen
                            seen.add(key)
                            frame = json.loads(body)
                            assert (frame['key'], frame['snapshot'], frame['count']) == (key, snap, count)
                            assert tuple(t['key'] for t in frame['trail']) == trail
                            assert frame['parent'] == (trail[-1] if trail else None)
                            groups, nodes = frame['groups'], frame['nodes']
                            assert len(nodes) + len(groups) <= 16
                            assert len(nodes) + sum(g['count'] for g in groups) == count
                            ids = [n['id'] for n in nodes]
                            local = set()
                            lost = 0
                            for node in nodes:
                                r = expected.pop(node['id'])
                                assert node['title'] == r['title'] and node['version'] == r['version']
                                for link in r['links']:
                                    if link['to'] in ids:
                                        local.add((r['id'], link['to']))
                                    else:
                                        lost += 1
                            assert {(ids[i], ids[j]) for i, j in frame['edges']} == local
                            assert len(local) == len(frame['edges']) and frame['omitted'] == lost
                            shown += len(local)
                            omitted += lost
                            for g in groups:
                                assert set(g) == {'key', 'kind', 'title', 'xyz', 'count'}
                                queue.append((g['key'], trail + (key,), g['count']))
                            total += len(body)
                            largest = max(largest, len(body))
                            depth = max(depth, len(trail))
                assert not expected and read('root') == first
            finally:
                proc.terminate()
                proc.wait(8)
        assert proc.returncode == 0 and path.read_bytes() == raw
        print(json.dumps(dict(case=case, heads=len(doc['heads']), frames=len(seen), depth=depth,
                              local=shown, omitted=omitted, sourceBytes=len(raw), rootBytes=len(first),
                              maxBytes=largest, traversalBytes=total, coldSeconds=round(cold, 3),
                              wallSeconds=round(time.monotonic()-start, 3))), flush=True)


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Please enable assertions.')
    for name in sys.argv[1:] or ('nested-pages', 'thin-top', 'thin-bottom', 'hub', 'dense', 'wide'):
        census(name)
