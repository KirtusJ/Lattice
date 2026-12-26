"""Independent finite tests of the implementation against the group contract."""
from collections import Counter
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.document import blank, encoded, Fault, validate
from core.sample import example
from core.workspace import apply, View


def demand(ok, detail):
    if not ok:
        raise AssertionError(detail)


def tick():
    return "2026-12-26T12:15:00Z"


def fixture(matrix, heads, missing):
    # Build a closed document independent of the transaction writer.
    out = blank("Group")
    out.update(heads=heads, unsettled=missing, generation=9)
    for i, key in enumerate("AB"):
        links = []
        for j, dest in enumerate("AB"):
            value = matrix[2 * i + j]
            if value:
                version = heads[dest] if value == 1 else 3 - heads[dest]
                links.append(dict(to=dest, type="cites", propagate=i != j, version=version))
        for v in (1, 2):
            out["revisions"].append(dict(
                id=key, version=v, parent=1 if v == 2 else None, title=f"{key} {v}",
                role=["Seed", "Active", "Catalyst"][i + v - 1], kind="Note",
                created=tick(), author="Old", facts={"V": v}, components=[{"key": key}],
                payload=[v, None, key], body="Evidence", rules={"use": [], "avoid": []},
                links=[dict(e) for e in links],
            ))
    out["locks"].append(dict(name="old", created=tick(), heads=dict(heads), unsettled=missing[:]))
    return validate(out)


def exercise(group, matrix, heads, missing, doc, submit=apply):
    slots = [(matrix[2 * i + j], dest) for i, key in enumerate("AB") if key in group
             for j, dest in enumerate("AB")]
    changed = any(state == 2 for state, _ in slots)
    blocked = any(state and dest in missing for state, dest in slots)
    before = encoded(doc)
    op = dict(op="reconcile", ids=list(group), author="New")
    try:
        after, receipt = submit(doc, [op], 9, tick)
    except Fault as fault:
        demand((not changed or blocked) and fault.code == "conflict", fault.detail())
        expected = "Choose canon before reconciling" if changed else "All selected pins match"
        demand(str(fault) == expected, "incorrect conflict reason")
        demand(fault.field in {dest for state, dest in slots if state and dest in missing}
               if changed else fault.field == "ids", "incorrect conflict field")
        demand(before == encoded(doc), "failed publication modified the workspace")
        return "no drift" if not changed else "no canon", None

    demand(changed and not blocked, "unexpected acceptance")
    demand(before == encoded(doc), "published in place")
    demand(after["generation"] == 10 and receipt["generation"] == 10, "generation")
    demand(after["locks"] == doc["locks"] and after["unsettled"] == missing, "lock/canon")
    demand(encoded(after["revisions"][:4]) == encoded(doc["revisions"]), "modified the past")
    versions = {k: 3 for k in group}
    demand(receipt["changes"] == [{"op": "reconcile", "versions": versions}], "receipt")
    expected_heads = heads | versions
    demand(after["heads"] == expected_heads, "allocated from selected head instead of latest")
    actual = {r["id"]: r for r in after["revisions"][4:]}
    demand(len(after["revisions"]) == 4 + len(group) and actual.keys() == versions.keys(), "members")
    for key in group:
        old = doc["revisions"][2 * "AB".index(key) + heads[key] - 1]
        expected = dict(old, author="New", created=tick(), parent=heads[key], version=3,
                        links=[dict(e, version=expected_heads[e["to"]]) for e in old["links"]])
        demand(encoded(actual[key]) == encoded(expected), f"incorrect successor {key}")
    live = View(after)
    demand(all(not e["drift"] and not e["noCanon"] for e in live.links if e["source"] in group),
           "group has direct warning")
    demand(View(after, "old").links == View(doc).links, "historical inspection changed")
    for k in "AB":
        demand(live.trace(k, heads[k]) == View(doc).trace(k), "historical path changed")
    return "success", (after["heads"], actual)


def exhaustive():
    result = Counter()
    for matrix in product(range(3), repeat=4):
        for positions in product((1, 2), repeat=2):
            heads = dict(zip("AB", positions))
            for missing in ([], ["A"], ["B"], ["A", "B"]):
                doc = fixture(matrix, heads, missing)
                orderings = []
                for group in ("A", "B", "AB", "BA"):
                    try:
                        outcome, selection = exercise(group, matrix, heads, missing, doc)
                    except Exception as exc:
                        raise AssertionError((matrix, heads, missing, group)) from exc
                    result[outcome] += 1
                    if len(group) == 2:
                        orderings.append((outcome, selection))
                demand(orderings[0] == orderings[1], "commit depends on group order")
    demand(sum(result.values()) == 5184, "incomplete grid")
    print("Group grid:", dict(result), "with 1,296 order comparisons")


def sensitivity():
    # Inject faults in the returned copy. Never alter the shared source.
    matrix = (0, 2, 1, 0)
    heads = {"A": 1, "B": 2}
    doc = fixture(matrix, heads, [])
    test = ("AB", matrix, heads, [], doc)
    demand(exercise(*test)[0] == "success", "lost clean cycle control")

    def bad_pin(*args):
        out, receipt = apply(*args)
        out["revisions"][-2]["links"][0]["version"] = 2  # old B head, not new B3
        return validate(out), receipt

    def bad_old(*args):
        out, receipt = apply(*args)
        out["revisions"][0]["role"] = "Catalyst"
        return validate(out), receipt

    def bad_lock(*args):
        out, receipt = apply(*args)
        out["locks"][0]["heads"]["A"] = 3
        return validate(out), receipt

    for mutant, reason in [(bad_pin, "incorrect successor A"), (bad_old, "modified the past"),
                           (bad_lock, "lock/canon")]:
        try:
            exercise(*test, submit=mutant)
        except AssertionError as exc:
            demand(str(exc) == reason, (mutant.__name__, str(exc)))
        else:
            raise AssertionError(f"Missed {mutant.__name__}")
    def stale_generation(*args):
        raise Fault("Workspace changed", "conflict", "expected")

    for grid, missing in [(matrix, ["A"]), ((0, 0, 0, 0), [])]:
        try:
            exercise("AB", grid, heads, missing, fixture(grid, heads, missing), submit=stale_generation)
        except AssertionError as exc:
            demand(str(exc) == "incorrect conflict reason", str(exc))
        else:
            raise AssertionError("Missed unrelated conflict code")
    print("Group sensitivity: clean cycle accepted, stale internal pin, edited past, moved lock and two substituted conflicts detected")


def boundaries():
    d = dict(op="create", id="D", title="Target")
    s = dict(op="create", id="S", title="Source")
    revision = dict(op="revise", id="D", body="v2")
    later = dict(s, links=[dict(to="D", version=2)])
    self_later = dict(s, links=[dict(to="S", version=2)])
    lock = dict(op="lock", name="boundary")
    invalid = [
        [d, later],
        [d, later, revision],
        [d, later, lock, revision],
        [d, s, dict(op="revise", id="S", links=later["links"]), revision],
        [self_later, dict(op="repair", id="S")],
        [self_later, lock, dict(op="revise", id="S", body="v2")],
        [d, later, dict(op="reconcile", ids=["D", "S"])],
    ]
    for ops in invalid:
        source = blank("Boundary")
        try:
            apply(source, ops, 0, tick)
        except Fault as failure:
            demand(failure.code == "missing" and failure.field == "links/version", failure.detail())
            demand(source == blank("Boundary"), "failed batch leaked data")
        else:
            raise AssertionError(ops)
    for valid in (
        [d, revision, later, lock],
        [dict(s, links=[dict(to="S", version=1)]), lock],
        [s, dict(op="revise", id="S", links=self_later["links"]), lock],
    ):
        out, _ = apply(blank("Control"), valid, 0, tick)
        link, = View(out, "boundary").links
        demand(not link["drift"] and not link["noCanon"], "valid control misclassified")
    print("Authored pins: 7 future references denied at their operation and 3 valid controls accepted")


def role_selection():
    # Selecting a *different source* may change the displayed role. The
    # earlier role cannot be overwritten or inferred from a warning.
    d, _ = apply(blank("Role"), [
        dict(op="create", id="D", title="Dependency"),
        dict(op="create", id="S", title="Source", role="Catalyst", links=[{"to": "D"}]),
        dict(op="lock", name="first"),
        dict(op="revise", id="D", title="Revised"),
        dict(op="revise", id="S", role="Active", links=[{"to": "D"}]),
        dict(op="lock", name="second"),
        dict(op="select", id="S", version=1),
    ], 0, tick)
    for lock, expected in (("first", ("Catalyst", 0)), ("second", ("Active", 0)),
                           (None, ("Catalyst", 2))):
        view = View(d, lock)
        demand((view.get("S")["role"], view.links[0]["drift"]) == expected, lock)
    print("Source reversal: historical roles preserved, drift follows the selected versions")


def glass_bay():
    d = example(small=True)
    old = View(d, "First survey")
    exact = old.trace("pack")
    keys = ("camera", "shots", "crew", "pack")
    demand(all(not n["risk"] for n in old.graph()["nodes"]), "old direct or downstream warning")
    order = (None, *keys)
    risks = [(1, 2, 2, 3), (0, 1, 1, 2), (0, 0, 1, 1), (0, 0, 0, 1), (0, 0, 0, 0)]
    payload = old.get("camera")["payload"]
    for event, expect in zip(order, risks):
        if event is not None:
            d, _ = apply(d, [dict(op="repair", id=event)], d["generation"], tick)
        live = View(d)
        scores = {n["id"]: n["risk"] for n in live.graph()["nodes"]}
        demand(tuple(scores[k] for k in keys) == expect, (event, scores))
        demand(live.get("camera")["role"] == "Catalyst", "changed explicit role")
        demand(live.get("camera")["payload"] == payload, "repair edited the decision")
        demand(View(d, "First survey").trace("pack") == exact, "changed locked evidence")
    print("Glass Bay: 5 states preserved role, payload, locked trace and expected shortest warning distances")


if __name__ == "__main__":
    boundaries()
    role_selection()
    glass_bay()
    sensitivity()
    exhaustive()
