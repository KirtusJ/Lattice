"""Compile Taylor's checked table into a Lattice workspace and introduce a disputed zero."""
import argparse
import csv
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.document import blank, encoded
from core.workspace import apply


def build():
    values = {
        "obs": {"datum": "blue quay mark", "bell": 3},
        "gauge": {"printedCm": 148},
        "cal": {"offsetCm": 6},
        "level": {"heightCm": 142, "calculation": "148 - 6"},
        "staff": {"units": "cm"},
        "frame": {"ticksCm": [140, 144]},
        "sight": {"heightCm": 142, "calculation": "(140 + 144) / 2"},
        "paper": {"agreementCm": 142, "bell": 3},
    }
    steps = []
    with (ROOT / "taylor/glassfin.csv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            links = [{"to": key, "type": "uses"} for key in row.pop("inputs").split()]
            steps.append(dict(row, op="create", links=links, author="Taylor",
                              payload=values[row["id"]]))
    steps.extend([
        {"op": "lock", "name": "Third bell"},
        {"op": "revise", "id": "cal", "author": "Lattice exercise",
         "body": "A later check suggests an 8 cm offset. Was it taken against the same blue mark? Confirm before using either correction.",
         "payload": {"offsetCm": 8, "datumConfirmed": False}},
        {"op": "canon", "id": "cal", "chosen": False},
    ])
    ticks = iter(f"2026-12-26T08:{i:02d}:00Z" for i in range(60))
    return apply(blank("Glassfin Observatory"), steps, 0, ticks.__next__)[0]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    target = ROOT / "samples/observatory.json"
    data = encoded(build()) + b"\n"
    if args.check:
        if data != target.read_bytes():
            raise SystemExit("Observatory fixture differs from the table and exercise")
        print("Glassfin Observatory matches")
    else:
        target.write_bytes(data)
