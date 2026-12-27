"""Contend two local CLI writers on each disposable copy of Virgo."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from threading import Barrier
from .exchange import cli, wire


def run(folder, suffix):
    path = folder / ('virgo' + suffix)
    receipt = cli(path, 'init', '--sample', 'virgo')
    opening = cli(path, 'export')
    lock = opening['locks'][0]['name']
    gate = Barrier(2, timeout=15)
    ids = ['mw', 'pgc_41361']
    before = {k: next(r for r in opening['revisions'] if r['id'] == k) for k in ids}

    def edit(key):
        changes = [dict(op='revise', id=key, title='Review ' + key),
                   dict(op='canon', id=key, chosen=False),
                   dict(op='lock', name='Review ' + key)]
        body = wire(dict(changes=changes, expected=opening['generation']))
        gate.wait()
        return subprocess.run(['./lattice', '--db', path, 'apply', '-'], input=body,
                              capture_output=True, timeout=30)

    with ThreadPoolExecutor(2) as pool:
        replies = list(pool.map(edit, ids))
    codes = [r.returncode for r in replies]
    assert sorted(codes) == [0, 3], [(r.returncode, r.stderr) for r in replies]
    key = ids[codes.index(0)]
    accepted = json.loads(replies[codes.index(0)].stdout)
    rejected = json.loads(replies[codes.index(3)].stderr)
    assert rejected['code'] == 'conflict' and rejected['field'] == 'expected'
    final = cli(path, 'export')
    assert accepted['sha256'] == cli(path, 'verify')['sha256']
    assert final['generation'] == opening['generation'] + 1 == accepted['generation']
    assert final['heads'] == dict(opening['heads'], **{key: 2})
    assert final['unsettled'] == [key] and final['locks'][:-1] == opening['locks']
    last = final['locks'][-1]
    assert last['heads'] == final['heads'] and last['unsettled'] == [key] and last['name'] == 'Review ' + key
    assert wire(final['revisions'][:-1]) == wire(opening['revisions'])
    row = final['revisions'][-1]
    assert wire(row) == wire(dict(before[key], parent=1, version=2, title='Review ' + key,
                                  created=row['created'], author='Local'))
    assert cli(path, 'show', key, '--lock', lock) == before[key]
    stale = cli(path, 'regions', '--locate', key, '--lock', lock, '--snapshot', receipt['sha256'], status=3)
    assert stale['code'] == 'conflict'
    print(suffix, 'one commit, one expected-generation conflict, correct heads, history and locks, stale read rejected')


if __name__ == '__main__':
    with TemporaryDirectory() as root:
        for suffix in ('.sqlite', '.json'):
            run(Path(root), suffix)
