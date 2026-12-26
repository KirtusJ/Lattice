"""Run the independent kernel proof and its finite packet controls from source."""
from copy import deepcopy
from itertools import product
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from core.document import Fault, blank, digest, validate
from core.handoff import check_packet, crosscheck
from core.query import packet
from core.workspace import View, apply

KEYS = ("out", "guide", "relay", "later")
INPUTS = [("guide", 1), ("relay", 1), ("guide", 2), ("later", 1)]


def demand(ok, why):
    if not ok:
        raise SystemExit(why)


def document(relay, second, direct, old, later, loop):
    def protocol(key, links, op="create"):
        return dict(op=op, id=key, title=key, kind="Protocol", links=links,
                    rules=dict(use=[op + " " + key], avoid=[]))

    def link(key, forward, version=1):
        return dict(to=key, version=version, type=f"pin-{version}", propagate=forward)

    ops = [protocol("later", []), protocol("guide", []),
           protocol("guide", [link("later", later)], "revise"),
           dict(op="create", id="relay", title="Relay",
                links=[link("guide", old), link("guide", second, 2)]),
           protocol("out", [link("out", loop), link("guide", direct), link("relay", relay)]),
           dict(op="create", id="extra", title="Unrelated")]
    return apply(blank("Relay"), ops, 0, clock=lambda: "2026-01-01T00:00:00Z")[0]


def certified(edges, depths):
    # Local conditions of Packet.certify, with -1 standing for none.
    if any(d < -1 for d in depths) or [i for i, d in enumerate(depths) if d == 0] != [0]:
        return False
    for v, d in enumerate(depths):
        if d > 0 and not any(y == v and depths[x] == d-1 for x, y in edges):
            return False
    return all(depths[x] < 0 or 0 <= depths[y] <= depths[x]+1 for x, y in edges)


def observe(flags):
    doc = document(*flags)
    obj = packet(View(doc), "out")
    records = [obj["output"], *obj["inputs"]]
    pairs = [(r["id"], r["version"]) for r in records]
    demand(pairs == [("out", 1), *INPUTS], (flags, "wrong projection"))
    demand(check_packet(obj, against=doc)["ok"], (flags, "source comparison failed"))
    # Vertex indices follow packet order, distinct from concept numbers in Fixture.lean.
    links = [(0, 2), (2, 3), (0, 1), (2, 1), (3, 4), (0, 0)]
    actual = [((i, pairs.index((e["to"], e["version"]))), e["propagate"])
              for i, row in enumerate(records) for e in row["links"]]
    demand(sorted(actual) == sorted(zip(links, flags, strict=True)), (flags, "wrong pins"))
    forward = [e for e, enabled in zip(links, flags, strict=True) if enabled]
    for edges in (links, forward):
        demand(certified(edges, crosscheck(5, edges)), (flags, "wrong distances", edges))
    rows = [(KEYS.index(g["id"]), g["version"], g["depth"]) for g in obj["guidance"]]
    options = " ".join(str(b).lower() for b in flags[:2])
    return f"example : expected {options} = {rows} := by decide +kernel\n"


def reject(obj, reason, against=None):
    obj.pop("sha256")
    obj["sha256"] = digest(obj)
    try:
        check_packet(obj, against=against)
    except Fault as error:
        demand(str(error) == reason, f"Unexpected refusal {error}")
        return
    raise SystemExit(f"Missing refusal for {reason}")


def controls():
    doc = document(True, False, False, True, True, True)
    obj = packet(View(doc), "out")
    dropped = deepcopy(obj)
    dropped["inputs"].pop()
    reject(dropped, "Missing cited snapshot")
    extra = deepcopy(obj)
    extra["inputs"].append(View(doc).get("extra"))
    reject(extra, "Unrelated input in packet")
    longer = deepcopy(obj)
    longer["guidance"][1]["depth"] = 2
    reject(longer, "Inconsistent guidance")

    # Delete both the last citation and its target from the projection.
    changed = deepcopy(doc)
    for row in changed["revisions"]:
        if (row["id"], row["version"]) == ("guide", 2):
            row["links"] = []
    smaller = packet(View(validate(changed)), "out")
    demand(check_packet(smaller)["inputs"] == 3, "Expected an internally consistent subset")
    reject(smaller, "Packet differs from current workspace projection", doc)
    demand(not certified([(0, 1), (0, 2), (2, 1)], [0, 2, 1]), "Missed shorter route")
    demand(not certified([(0, 1), (1, 2)], [0, 1, 1]), "Missed absent predecessor")
    print("4 packet refusals, 1 offline acceptance and 2 incorrect distance tables distinguished")


def replay(lean):
    def run(*args, source=None, negative=False):
        result = subprocess.run([lean, *args], input=source, encoding="utf-8", stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT)
        demand(result.returncode == int(negative), result.stdout or "Unexpected Lean result")
        return result.stdout

    version = run("--version")
    demand("version 4.19.0," in version, "Use Lean 4.19.0")
    print(version.strip())
    options = ("-j2", "-DwarningAsError=true")
    reports = run(*options, HERE / "Packet.lean")
    names = ("paths", "exactVertices", "omittedLink", "certify", "directOrForwarded")
    demand(reports.splitlines() == [f"'Lattice.Packet.{name}' does not depend on any axioms"
                                   for name in names], reports)
    print(reports, end="")
    controls()
    fixture = (HERE / "Fixture.lean").read_text(encoding="utf-8")
    rows = [observe(bits) for bits in product((False, True), repeat=6)]
    run(*options, "--stdin", source=fixture + "".join(rows))
    wrong = rows[0].replace("(1, 1, 1)", "(1, 1, 2)")
    failure = run(*options, "--stdin", source=fixture + wrong, negative=True)
    demand("tactic 'decide' proved" in failure and "is false" in failure and
           "expected false false" in failure, failure)
    print(f"Lean checked {len(rows)} guidance lists and rejected the altered direct depth")


if __name__ == "__main__":
    replay(sys.argv[1] if len(sys.argv) > 1 else "lean")
