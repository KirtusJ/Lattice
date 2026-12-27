"""Project pinned LVDB v1.0.2 source files into the offline input table.

Usage: python3 extract.py /path/to/local_volume_database > candidate.csv
Only data files are read. No upstream code or YAML objects are executed.
"""
import csv
from hashlib import sha256
from io import StringIO
from pathlib import Path
import sys

# Git 24fe36ac7e6576055c165df551d58b68912f52cd with LF endings.
INPUTS = {
    "data/dwarf_mw.csv": "530e7ad5c841c888383b25ec78fca4805ee8bca7cd19cada9c2a5f7b0298d182",
    "data/dwarf_m31.csv": "d98825a87008cc09def23d283971668c295876df6d20cf79343bacbb698220cc",
    "data/dwarf_local_field.csv": "d569e695d06cad2266ade07b256307d4eef3b8617c74f149c81a352d4f115d1f",
    "data_input/mw.yaml": "b8724d64d1f6e7b836e5397f28b64ae61a01a0c07b0cca19c193e1edc71f519c",
    "data_input/m_031.yaml": "32f718c012786de2b235723ad4d7e68de8fa55be4f89b493fc9fe9ac1dcb5c1f",
    "data_input/m_033.yaml": "ce457e414ce79e903c5cb43da6831d79fc7c662760b3b3e1f1f8582b75f95e40",
}
COLUMNS = (
    "key name confirmed_real confirmed_dwarf ra dec "
    "distance_modulus distance_modulus_em distance_modulus_ep ref_distance "
    "distance distance_em distance_ep "
    "rhalf rhalf_em rhalf_ep ref_structure "
    "rhalf_physical rhalf_physical_em rhalf_physical_ep"
).split()


def anchor(text):
    # A fixed set of single-line scalars in the three byte-checked sources.
    fields = {}
    for line in text.splitlines():
        key, sep, value = line.strip().partition(": ")
        if sep and key in COLUMNS:
            if key in fields:
                raise ValueError(f"Repeated anchor property {key}")
            fields[key] = value
    return fields


def extract(base):
    buf = StringIO()
    writer = csv.DictWriter(buf, ["table", *COLUMNS], lineterminator="\n")
    writer.writeheader()
    for src, expected in INPUTS.items():
        data = (base / src).read_bytes()
        if sha256(data).hexdigest() != expected:
            raise ValueError(f"Unexpected input {src}. Check version and LF endings.")
        text = data.decode("utf-8")
        if src.endswith(".yaml"):
            writer.writerow(dict(table="anchor", **anchor(text)))
        else:
            for row in csv.DictReader(StringIO(text)):
                writer.writerow(dict(table=Path(src).stem, **{key: row[key] for key in COLUMNS}))
    return buf.getvalue().encode("utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    sys.stdout.buffer.write(extract(Path(sys.argv[1])))
