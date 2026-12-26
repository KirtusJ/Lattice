"""Bounded Unix argv round trip. Run from a built Lattice checkout."""
import json
import os
from pathlib import Path
import subprocess
import tempfile


def run(*args):
    return subprocess.run(['./lattice','--db','examples/Coast.json',*args],timeout=12,
                          env=dict(os.environ,LC_ALL='C.UTF-8'),capture_output=True)


def trial(tmp,command,good):
    target = os.fsencode(tmp)+b'/'+command.encode()+(b'-\xc3\xa9' if good else b'-\xff')
    op = [command] if command=='export' else [command,tmp/'packet.json']
    p = run(*op,target)
    published = os.path.isfile(target)
    print(command, "valid" if good else "non-UTF8", "exit", p.returncode, "published", published,
          "traceback", b'Traceback' in p.stderr)
    if good:
        assert p.returncode==0 and published and json.loads(p.stdout)['path']==os.fsdecode(target)
        return True
    return p.returncode == 2 and not published and 'message' in json.loads(p.stderr)


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        p=run('packet','summary')
        assert p.returncode==0
        (tmp/'packet.json').write_bytes(p.stdout)
        results=[trial(tmp,command,good) for command in ('export','report') for good in (True,False)]
        assert all(results), 'Unrepresentable output path must fail before publishing'
