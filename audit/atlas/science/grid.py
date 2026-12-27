"""Use Lean 4.19.0 to compare emitted centre distances against sky-coordinate intervals."""
from decimal import Decimal
import hashlib
from itertools import combinations
import json
import math
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from check import ANCHORS, INPUT, ROOT, catalogue, chord, spherical
from core.atlas import project
from core.document import encoded, loads, validate


SCALE = 100_000_000  # integral grid per kpc
MODEL = "35fea16e2343661858b3de32061dd0862c048b09782443b1735808abe6b75557"


def coordinates(p):
    values = [x * SCALE for x in p["xyz"]]
    assert all(x == int(x) for x in values), "grid precision changed"
    return "⟨" + ",".join(str(int(x)) for x in values) + "⟩"


def tests():
    pts = project(validate(loads(INPUT.read_bytes())))["points"]
    # Read canonical decimal tokens without a second floating conversion.
    points = {p["id"]: p for p in json.loads(encoded(pts), parse_float=Decimal)}
    sky = {k: spherical(row) for k, row in catalogue().items()}
    assert len(sky) == 106 and set(sky) == set(points)
    comparisons = list(combinations(ANCHORS, 2)) + [("lmc", "smc")]
    for key in sorted(sky.keys() - set(ANCHORS)):
        for anchor in ANCHORS:
            comparisons.append((key, anchor))
    assert len(comparisons) == 313
    statements = []
    for a, b in comparisons:
        # Origin subtraction and rounding can cost up to sqrt(3) units
        # across the two endpoints. Use an outward-rounded interval.
        ref = SCALE * chord(sky[a], sky[b])
        lo, hi = math.floor(ref - 2), math.ceil(ref + 2)
        assert 0 < lo < hi
        val = f"d2 {coordinates(points[a])} {coordinates(points[b])}"
        statements.append(f"example : sq {lo} ≤ {val} ∧ {val} ≤ sq {hi} := by decide +kernel")
    # Remove one digit of X in M31. The first independent interval must reject.
    x = int(points["m_031"]["xyz"][0] * SCALE)
    mutant = statements[0].replace(str(x), str(x // 10))
    assert x > 0 and mutant != statements[0]
    return statements, mutant


def run():
    if not __debug__:
        raise SystemExit("Assertions required")
    source = Path(os.environ["SPLENDIDA_DIR"]).resolve() / "proof/lean"
    model = source / "Splendida/Invariant.lean"
    assert hashlib.sha256(model.read_bytes()).hexdigest() == MODEL
    lean = os.environ.get("LEAN", "lean")
    assert "version 4.19.0," in subprocess.check_output([lean, "--version"], text=True)
    statements, mutant = tests()
    with TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / "Splendida").mkdir()

        def check(*args, reject=False):
            p = subprocess.run([lean, "-j2", "-DwarningAsError=true", *args], cwd=d,
                               env=dict(os.environ, LEAN_PATH=str(d)), text=True,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               encoding="utf-8", timeout=120)
            if reject:
                if p.returncode != 1 or "tactic 'decide' proved" not in p.stdout or "is false" not in p.stdout:
                    raise RuntimeError("Failed to detect the specific mutation\n" + p.stdout[:1000])
            elif p.returncode:
                raise RuntimeError(p.stdout[:1000])
            else:
                print(p.stdout, end="")

        check(f"--root={source}", "-o", "Splendida/Invariant.olean", model)
        check(f"--root={ROOT / 'proofs'}", "-o", "Atlas.olean", ROOT / "proofs/Atlas.lean")
        preamble = "import Atlas\nopen Lattice.Atlas\n"
        (d / "Wrong.lean").write_text(preamble + mutant + "\n", encoding="utf-8")
        check("Wrong.lean", reject=True)
        (d / "Observed.lean").write_text(preamble + "\n".join(statements) + "\n", encoding="utf-8")
        check("Observed.lean")
        print(f"Lean checked {len(statements)} centre intervals and rejected the altered M31 X.")


if __name__ == "__main__":
    run()
