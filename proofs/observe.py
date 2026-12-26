"""Probe the in-process transaction engine with actual Canary-backed views.

No oracle is imported from the backend. Emit observations as data. The Lean
and Rust checkers compare the data with independent executable expectations.
"""
from itertools import product
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.document import blank, encoded, Fault, loads, validate
from core.workspace import View, apply

BUILD = Path(__file__).resolve().parent / "build"
ROLES = ["Seed", "Active", "Catalyst"]


def demand(ok, detail):
    if not ok:
        raise AssertionError(detail)


def tick():
    return "2026-12-26T12:00:00Z"


def initial(self_link, role, pin, head, chosen):
    goal = "S" if self_link else "D"
    changes = []
    if not self_link:
        changes.extend([{"op": "create", "id": "D", "title": "D"},
                        {"op": "revise", "id": "D", "body": "second"},
                        {"op": "revise", "id": "D", "body": "third"}])
    # Self v1..v3 share one pin in an imported, fully resolved graph.
    # Construct the historical fixture independently from the authoring API.
    changes.append({"op": "create", "id": "S", "title": "S", "role": ROLES[role],
                    "links": [{"to": goal, "version": 1 if self_link else pin}], "payload": {"data": [None, 1, "é"]}})
    if self_link:
        changes.extend([{"op": "revise", "id": "S", "body": "second"},
                        {"op": "revise", "id": "S", "body": "third"}])
    changes.extend([{"op": "select", "id": goal, "version": head},
                    {"op": "canon", "id": goal, "chosen": bool(chosen)},
                    {"op": "lock", "name": "before"}])
    doc, _ = apply(blank("Probe"), changes, 0, tick)
    if self_link:
        for revision in doc["revisions"]:
            revision["links"][0]["version"] = pin
    return validate(loads(encoded(doc))), goal


def probe(doc, lock=None):
    view = View(doc, lock)
    graph = view.graph("S")
    source, = [n for n in graph["nodes"] if n["id"] == "S"]
    link, = graph["edges"]
    demand(link["source"] == "S" and type(link["noCanon"]) is bool, link)
    fields = [ROLES.index(source["role"]), link["version"], link["head"],
              int(not link["noCanon"]), link["drift"], source["risk"], source["version"]]
    demand(all(type(x) is int and x >= 0 for x in fields), fields)
    return fields


def observe(base, goal, event):
    old = encoded(base)
    source = base["heads"]["S"]
    exact = View(base).trace("S", source)
    op = {"op": "select", "id": goal, "version": event}
    if event in (4, 5):
        op = {"op": "canon", "id": goal, "chosen": event == 5}
    elif event == 6:
        op = {"op": "repair", "id": "S", "targets": [goal]}
    elif event == 7:
        op = {"op": "revise", "id": goal, "body": "fourth"}
    elif event == 8:
        op = {"op": "lock", "name": "second"}
    try:
        out, _ = apply(base, [op], base["generation"], tick)
        accepted = 1
    except Fault as failure:
        demand(event == 6 and failure.code == "conflict", failure.detail())
        out, accepted = base, 0
    demand(old == encoded(base), "operation modified input")
    demand(out["generation"] == base["generation"] + accepted, "generation")
    for field in ("revisions", "locks"):
        demand(encoded(out[field][:len(base[field])]) == encoded(base[field]), field)
    if event == 8:
        demand(out["locks"][-1] == dict(base["locks"][0], name="second"), "second lock")
    demand(View(out).trace("S", source) == exact, "historical trace changed")
    return [accepted] + probe(base) + probe(out) + probe(out, "before")


def rows():
    for scenario in product(range(2), range(3), range(1, 4), range(1, 4), range(2)):
        base, goal = initial(*scenario)
        for event in range(1, 9):
            yield [*scenario, event, *observe(base, goal, event)]


def lean_line(row):
    demand(len(row) == 28 and all(type(x) is int and 0 <= x <= 8 for x in row), row)
    args = " ".join(map(str, row[:6]))
    expected = ",".join(map(str, row[6:]))
    return f"example : expectation {args} = [{expected}] := by decide +kernel\n"


def main():
    measured = list(rows())
    demand(len(measured) == 864, len(measured))
    header = "import Observe\nopen Lattice\n"
    (BUILD / "Observed.lean").write_text(header + "".join(map(lean_line, measured)), encoding="utf-8")
    (BUILD / "rows.txt").write_text("".join(" ".join(map(str, row)) + "\n" for row in measured), encoding="utf-8")
    # One mutation of the receipt for a Catalyst pin above a rolled-back head.
    wrong = next(row.copy() for row in measured if row[:6] == [0, 2, 3, 1, 1, 6])
    demand(wrong[11] == 2, wrong)
    wrong[11] = 0
    (BUILD / "Rejected.lean").write_text(header + lean_line(wrong), encoding="utf-8")
    print("Observed 864 transitions with before, after and lock reads, including historical traces")


if __name__ == "__main__":
    main()
