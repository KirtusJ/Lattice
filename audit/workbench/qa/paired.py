"""Alternate two built checkouts on copies of one trusted, closed SQLite project."""
from pathlib import Path
import argparse
import json
import subprocess
import sys
import time


def trial(path, number):
    import tempfile
    import shutil
    with tempfile.TemporaryDirectory() as folder:
        dest = Path(folder) / "data.sqlite"
        shutil.copyfile(path, dest)
        measure_copy(dest, number)


def measure_copy(path, number):
    sys.path.insert(0, str(Path.cwd()))
    from core.storage import Store
    from core.document import digest
    from core.query import query

    store = Store(path)
    row = []

    def measure(f):
        start = time.monotonic()
        result = f()
        row.append(round((time.monotonic()-start)*1000, 3))
        return result

    doc = measure(store.read)
    ctx = measure(lambda: query(doc, {'query': 'diagnostics'}))
    token = digest(doc)
    changes = [dict(op='rename', name='Observation ' + number)]
    measure(lambda: store.commit(changes, doc['generation'], snapshot=token))
    check = store.read()
    assert check['generation'] == doc['generation'] + 1
    print(json.dumps([row, digest(ctx), digest(check)]))


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('previous', type=Path)
    parser.add_argument('workbench', type=Path)
    parser.add_argument('database', type=Path)
    args = parser.parse_args()
    path = args.database
    if not path.is_file() or path.is_symlink() or any(
            Path(str(path) + ext).exists() for ext in ('-wal', '-shm', '-journal')):
        parser.error('Supply a closed, standalone SQLite copy')
    print('trial,build,readMs,diagnosticsMs,renameMs', flush=True)
    for n in range(10):
        results = []
        order = ['previous', 'workbench']
        for k in order if n % 2 == 0 else reversed(order):
            command = [sys.executable, '-B', str(Path(__file__).resolve()), '--copy', str(path.resolve()), str(n)]
            row, *check = json.loads(subprocess.check_output(command, cwd=getattr(args, k)))
            results.append(check)
            print(n, k, *row, sep=',', flush=True)
        assert results[0] == results[1], n


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    if len(sys.argv) == 4 and sys.argv[1] == '--copy':
        trial(Path(sys.argv[2]), sys.argv[3])
    else:
        run()
