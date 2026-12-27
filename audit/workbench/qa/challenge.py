"""Exercise failures of the verification ledger on copies."""
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout
from io import StringIO
from check import HERE, jobs


def challenge():
    with TemporaryDirectory() as temporary:
        root = Path(temporary)
        for p in HERE.glob('product7*'):
            copyfile(p, root / p.name)
        table = root / 'product7.tsv'
        log = root / 'product7-native.txt'
        rows = table.read_bytes().splitlines(keepends=True)
        changed = rows[1].replace(b'\t0\t', b'\t1\t', 1)
        assert changed != rows[1]
        with redirect_stdout(StringIO()):
            jobs('product7', root)
        for name, path, altered in [
            ('missing job', table, b''.join(rows[:-1])),
            ('duplicate job', table, b''.join(rows[:-1] + rows[1:2])),
            ('different outcome', table, b''.join([rows[0], changed, *rows[2:]])),
            ('changed text', log, log.read_bytes() + b' '),
        ]:
            path.write_bytes(altered)
            try:
                jobs('product7', root)
            except AssertionError:
                print('Rejected', name)
            else:
                raise AssertionError('Accepted ' + name)
            copyfile(HERE / path.name, path)
        jobs('product7', root)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    challenge()
