"""The board is a view of selected ordinary records, including saved selections."""
import unittest

from core.board import cards
from core.document import blank, encoded
from core.workspace import View, apply


def projection(*ops):
    return apply(blank("Board"), list(ops), 0)[0]


def create(key, **fields):
    return dict(op="create", id=key, title=key, **fields)


def work(key, **fields):
    return create(key, kind="Work item", **fields)


class WorkBoard(unittest.TestCase):
    def test_status_is_explicit(self):
        doc = projection(create("not-work", facts={"status": "Done"}),
                         work("new", role="Catalyst", facts={"owner": ["X"]}),
                         work("mixed", role="Active", facts={"status": ["In progress"]}),
                         work("typo", role="Seed", facts={"status": "done"}),
                         work("finished", role="Seed", facts={"status": "Done"}),
                         dict(op="canon", id="finished", chosen=False))
        original = encoded(doc)
        rows = {r["id"]: r for r in cards(View(doc))}
        self.assertEqual({k: r["status"] for k, r in rows.items()},
                         dict(finished="Done", mixed=None, new=None, typo=None))
        self.assertEqual(rows["new"]["owner"], "")
        self.assertEqual(original, encoded(doc))

    def test_changed_pin_keeps_old_title_and_exact_version(self):
        doc = projection(create("stable"), create("first"),
                         work("w", links=[dict(to="stable"), dict(to="first")],
                              facts=dict(status="In progress", owner="Å" * 90), body="A" * 160),
                         dict(op="lock", name="Start"),
                         dict(op="revise", id="first", title="Renamed"),
                         dict(op="lock", name="Before conversion"),
                         dict(op="revise", id="w", kind="Other"),
                         dict(op="canon", id="w", chosen=False))
        original = encoded(doc)
        self.assertEqual(cards(View(doc)), [])
        [start] = cards(View(doc, "Start"))
        [before] = cards(View(doc, "Before conversion"))
        self.assertEqual(start["pin"], dict(id="stable", version=1, title="stable"))
        self.assertEqual(before["pin"], dict(id="first", version=1, title="first"))
        self.assertEqual(before["live"], dict(status="Off board", version=2, unsettled=True))
        self.assertEqual(before["owner"], "Å" * 79 + "…")
        self.assertEqual(before["excerpt"], "A" * 149 + "…")
        before["pin"].clear()
        self.assertEqual(original, encoded(doc))

    def test_direction_reversal_and_withdrawal(self):
        doc = projection(create("a"), create("b"), dict(op="revise", id="b", title="B2"),
                         work("w", links=[dict(to="a"), dict(to="b")]),
                         dict(op="select", id="b", version=1),
                         dict(op="lock", name="Back"),
                         dict(op="canon", id="a", chosen=False))
        [past] = cards(View(doc, "Back"))
        [current] = cards(View(doc))
        self.assertEqual(past["pin"], dict(id="b", version=2, title="B2"))
        self.assertEqual(current["pin"], dict(id="a", version=1, title="a"))

    def test_citation_cue_survives_only_status_moves(self):
        doc = projection(create("a"), work("w", links=[dict(to="a")], facts=dict(status="To do")),
                         dict(op="revise", id="a", title="New"),
                         dict(op="repair", id="w"),
                         dict(op="lock", name="Only pins"),
                         dict(op="revise", id="w", facts=dict(status="Done")),
                         dict(op="lock", name="Move"),
                         dict(op="revise", id="w", facts=dict(status="In progress"), author="New author"),
                         dict(op="lock", name="Second move"),
                         dict(op="revise", id="w", facts=dict(status="Done", owner="New owner")),
                         dict(op="lock", name="Owner edit"),
                         dict(op="revise", id="w", base=1, facts=dict(status="Done")),
                         dict(op="lock", name="Move without repair"),
                         dict(op="revise", id="w", base=1, links=[dict(to="a")], body="Reviewed"),
                         dict(op="lock", name="Content and pin"),
                         dict(op="revise", id="w", base=1, links=[dict(to="a", type="cites")]))
        positive = {"Only pins", "Move", "Second move"}
        for name in [lock["name"] for lock in doc["locks"]] + [None]:
            [row] = cards(View(doc, name))
            self.assertEqual(row.get("repinned", False), name in positive, name)
