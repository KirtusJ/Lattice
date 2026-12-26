"""Expose concrete field projections and selected tick views to Lean's kernel."""
from itertools import product
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.document import blank
from core.temporal import TIME_TAG, slice_graph
from core.workspace import apply

BUILD = ROOT / "proofs/build"
H = ROOT / "build/humboldt"
PREAMBLE = "import Volume\nimport Clock\nopen Lattice.Volume Lattice.Clock\n"
WRAPPER = r"""
fn main(input) {
    p = list(3)
    q = list(3)
    for a in 0 .. 3 { p[a] = list(1) q[a] = list(1) }
    values = list(3)
    at = 0
    for i in 0 .. count(input, '\n') {
        for a in 0 .. 3 {
            sep = ' '
            if a == 2 { sep = '\n' }
            end = find(input, sep, at)
            values[a] = number(input[at:end])
            p[a][0] = values[a]
            at = end + 1
        }
        frame(values)
        project(p, q, 0)
        for a in 0 .. 3 { put(decimal(values[a]), " ") }
        put(decimal(q[0][0]), " ", decimal(q[1][0]), " ", decimal(q[2][0]), "\n")
    }
}
"""


def check(expr, value):
    return f"example : {expr} = {value} := by decide +kernel\n"


def field():
    source = (ROOT / "frontend/layout/field.txt").read_text(encoding="utf-8")
    if source.count("fn main(input)") != 1:
        raise SystemExit("unexpected field entry point")
    path, hb = BUILD / "Field.txt", BUILD / "Field.hb"
    path.write_text(source.replace("fn main(input)", "fn original(input)") + WRAPPER, encoding="utf-8")
    subprocess.run([H, "make", path, "--output", hb], check=True)
    axis = [-9200, -501, -1, 0, 1, 337, 9200]
    cases = list(product(axis, repeat=3))
    data = "".join(f"{x} {y} {z}\n" for x,y,z in cases)
    out = subprocess.run([H, "run", hb, "-"], input=data, encoding="utf-8", check=True,
                         stdout=subprocess.PIPE, timeout=10).stdout.splitlines()
    for xyz, row in zip(cases, out, strict=True):
        x,y,z = xyz
        a,b,c,u,v,d = map(int, row.split())
        args = f"({min(xyz)}) ({max(xyz)})"
        mapped = ", ".join(f"field ({k}) {args}" for k in xyz)
        yield check(f"({mapped})", (a,b,c))
        yield check(f"fieldProjection ({x}) ({y}) ({z})", (u,v,d))


def world():
    windows = [None, (-10**9, -10**9), (-3, 3), (-3, -1), (0, 0), (1, 5),
               (2, 1000), (1000, 10**9), (10**9, 10**9)]
    batch, terms, links = [], {}, set()
    for i, span in enumerate(windows):
        key = f"n{i}"
        terms[key] = "none" if span is None else f"(some {span})"
        components = [] if span is None else [dict(type=TIME_TAG, start=span[0], end=span[1])]
        pins = [] if i == 0 else [dict(to=f"n{i-1}")]
        if pins:
            links.add((key, pins[0]["to"]))
        batch.append(dict(op="create", id=key, title=key, components=components, links=pins))
    doc = apply(blank("Sweep"), batch, 0, clock=lambda: "2026-12-26T00:00:00Z")[0]
    ticks = {-10**9, -10**9+1, *range(-4, 8), 999, 1000, 1001, 10**9-1, 10**9}
    for tick in sorted(ticks):
        view = slice_graph(doc, tick=tick)
        shown = {n["id"] for n in view["nodes"]}
        edges = {(e["source"], e["to"]) for e in view["edges"]}
        if len(shown) != len(view["nodes"]) or not shown <= terms.keys():
            raise SystemExit("unknown or duplicate tick record")
        if len(edges) != len(view["edges"]) or not edges <= links:
            raise SystemExit("unknown or duplicate tick link")
        expr = {k: f"visible {w} ({tick})" for k,w in terms.items()}
        for k, term in expr.items():
            yield check(term, str(k in shown).lower())
        for a,b in sorted(links):
            yield check(f"({expr[a]} && {expr[b]})", str((a,b) in edges).lower())


if __name__ == "__main__":
    geometry, tick = list(field()), list(world())
    if len(geometry) != 686 or len(tick) != 323:
        raise SystemExit("incomplete field or world-time observations")
    (BUILD / "SpaceTime.lean").write_text(PREAMBLE + "".join(geometry + tick), encoding="utf-8")
    (BUILD / "RejectedSpaceTime.lean").write_text(PREAMBLE +
        check("field (-1) (-1) 1", -9199) + check("visible (some (1,5)) 5", "false"), encoding="utf-8")
    print("343 native axis triples, 343 field projections, 323 tick observations")
