"""Run the actual Humboldt camera function against a fixed signed coordinate grid."""
from itertools import product
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BUILD = HERE / "build"
H = ROOT / "build" / "humboldt"

# Preserve the full solver (including its helpers). Only replace the entry
# point with one that admits an explicit integer world-space test coordinate.
WRAPPER = r"""
fn main(input) {
    p = space(1)
    q = space(1)
    at = 0
    for i in 0 .. count(input, '\n') {
        for a in 0 .. 3 {
            sep = ' '
            if a == 2 { sep = '\n' }
            end = find(input, sep, at)
            p[a][0] = number(input[at:end])
            at = end + 1
        }
        project(p, q, 0)
        put(decimal(q[0][0]), " ", decimal(q[1][0]), " ", decimal(q[2][0]), "\n")
    }
}
"""


def main(rustc):
    source = (ROOT / "frontend/layout/volume.txt").read_text(encoding="utf-8")
    if source.count("fn main(input)") != 1:
        raise SystemExit("Unexpected Humboldt entry point")
    bridge = source.replace("fn main(input)", "fn original(input)") + WRAPPER
    path = BUILD / "Grid.txt"
    hb = BUILD / "Grid.hb"
    path.write_text(bridge, encoding="utf-8")
    subprocess.run([H, "make", path, "--output", hb], check=True)
    axis = [-1000, -999, -500, -1, 0, 1, 500, 999, 1000]
    inputs = [" ".join(map(str, p)) for p in product(axis, repeat=3)]
    data = "\n".join(inputs) + "\n"
    out = subprocess.run([H, "run", hb, "-"], input=data, encoding="utf-8", check=True,
                         stdout=subprocess.PIPE, timeout=10).stdout.splitlines()
    rows = "".join(f"{k} {v}\n" for k,v in zip(inputs, out, strict=True))
    (BUILD / "camera.txt").write_text(rows, encoding="utf-8")
    receiver = BUILD / "camera"
    subprocess.run([rustc, "--edition=2021", "-Dwarnings", "--extern",
                    f"splendida={BUILD / 'libsplendida.rlib'}", HERE / "camera.rs", "-o", receiver],
                   check=True)
    subprocess.run([receiver], input=rows, encoding="utf-8", check=True)


if __name__ == "__main__":
    main(sys.argv[1])
