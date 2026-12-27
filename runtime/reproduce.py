"""Check the bundled executable against a separate interpreter's bootstrap."""
import argparse
import gzip
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

SOURCE = '32e42db79d6a222f8ee434e8cf417022855d6b6c'
PIN = 'c78645390d945f449e1641b918d857e2d8fd304234eccc57c333fe3386611294'


def verify(repository):
    data = gzip.decompress(Path(__file__).with_name('humboldt-linux-x86_64.gz').read_bytes())
    if hashlib.sha256(data).hexdigest() != PIN:
        raise SystemExit('Unexpected local executable')
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        # Use committed blobs, independent of checkout filters and edits.
        git = ['git', '--no-replace-objects', '-C', str(repository)]
        objects = subprocess.check_output(git + ['ls-tree', '-r', '-z', SOURCE])
        for entry in objects.split(b'\0'):
            if not entry:
                continue
            header, path = entry.split(b'\t', 1)
            mode, kind, oid = header.split()
            if kind != b'blob' or mode not in (b'100644', b'100755'):
                raise SystemExit('Unexpected tree entry')
            dst = root / os.fsdecode(path)
            if not dst.resolve().is_relative_to(root):
                raise SystemExit('Unexpected path')
            dst.parent.mkdir(exist_ok=True, parents=True)
            dst.write_bytes(subprocess.check_output(git + ['cat-file', 'blob', oid.decode()]))
        if (root/'humboldt').read_bytes() != data:
            raise SystemExit('Bundled executable differs from pinned upstream')
        print('Pinned source', SOURCE, flush=True)
        subprocess.run(['python3', '-I', 'tests/bootstrap.py', 'python3 -I tests/second.py run'],
                       check=True, timeout=1800, cwd=root)
        print('Linux bytes match', len(data), PIN)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repository', type=Path, help='Trusted local Humboldt Git repository')
    verify(parser.parse_args().repository)
