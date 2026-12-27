"""Project a byte-checked all.iter.2.v40.group into the offline Virgo CSV.

Usage: python3 -B examples/virgo/extract.py /path/to/all.iter.2.v40.group
The input is data. No upstream code is imported or executed.
"""
from collections import Counter
import csv
from decimal import Decimal
from hashlib import sha256
from io import StringIO
from pathlib import Path
import sys


# ekourkchi/GalaxyGroups at 19e98da0015b0462133133a23915e6d633614ad3 (LF).
SOURCE_HASH = "af8d213d4b19318d116f6115b7015eefc5f8fd06c2699e7ab5f745363d631056"
COLUMNS = "pgc objname flag nest ra dec gl gb coordinate_src dcf2 ed DM eDM mDist".split()


def extract(path):
    data = path.read_bytes()
    if sha256(data).hexdigest() != SOURCE_HASH:
        raise ValueError("Unexpected GalaxyGroups input. Check the commit, file and LF endings.")
    lines = iter(data.decode("ascii").splitlines())
    keys = [s.strip() for s in next(lines).split("|")]
    out = StringIO()
    writer = csv.DictWriter(out, ["line", *COLUMNS], lineterminator="\n")
    writer.writeheader()
    counts = Counter()
    selected = set()
    for line, text in enumerate(lines, 2):
        row = dict(zip(keys, (s.strip() for s in text.split("|")), strict=True))
        flag = int(row["flag"])
        counts[flag] += 1
        if flag not in (0, 1) or not 2 < Decimal(row["dcf2"]) <= 25:
            continue
        pgc = int(row["pgc"])
        if pgc in selected:
            raise ValueError(f"Duplicate selected PGC {pgc} at line {line}")
        selected.add(pgc)
        writer.writerow(dict(line=line, **{key: row[key] for key in COLUMNS}))
    if counts != {-1: 4, 0: 7273, 1: 7717, 2: 1541} or len(selected) != 1352:
        raise ValueError("Unexpected input population or selection")
    return out.getvalue().encode("ascii")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    sys.stdout.buffer.write(extract(Path(sys.argv[1])))
