"""Time projection acceptance cases and counterexamples."""
import unittest

from core.cli import read_command
from core.document import Fault, blank, encoded, validate
from core.query import query
from core.temporal import TIME_TAG, TICK_MAX, slice_graph, span
from core.workspace import View, apply


def interval(start, end):
    return dict(type=TIME_TAG, start=start, end=end)


def create(key, **fields):
    return dict(op="create", id=key, title=key.upper(), **fields)


def study():
    return apply(blank("Crossing"), [
        create("rule", components=[interval(-2, 3)]),
        create("pilot", role="Catalyst", links=[dict(to="rule"), dict(to="rule", type="checks")]),
        create("chart", links=[dict(to="pilot")]),
        dict(op="lock", name="Launch"),
        dict(op="revise", id="rule", title="Winter", components=[interval(8, 8)]),
        dict(op="canon", id="rule", chosen=False),
        dict(op="lock", name="Disputed"),
        dict(op="revise", id="rule", base=1, title="Fork", components=[interval(-7, -3)]),
        dict(op="select", id="rule", version=1),
        dict(op="canon", id="rule", chosen=True)
    ], 0, clock=lambda: "2026-12-26T00:00:00Z")[0]


def nodes(result):
    return {n["id"]: n for n in result["nodes"]}


class Temporal(unittest.TestCase):
    def test_saved_state_cannot_reveal_every_selection(self):
        shared = [create("a"), dict(op="revise", id="a", title="Later")]
        choices = [dict(op="select", id="a", version=v) for v in (1, 2)]

        def clock():
            return "2026-12-26T00:00:00Z"

        first, receipt_a = apply(blank("History"), shared, 0, clock)
        second, receipt_b = apply(blank("History"), shared + choices, 0, clock)
        self.assertNotEqual(receipt_a["changes"], receipt_b["changes"])
        self.assertEqual(encoded(first), encoded(second))
        self.assertEqual(slice_graph(first, step=2), slice_graph(second, step=2))

    def test_live_and_lock_graph_parity(self):
        doc = study()
        before = encoded(doc)
        for lock in (None, "Launch", "Disputed"):
            result = slice_graph(doc, lock=lock)
            graph = View(doc, lock).graph()
            self.assertEqual(result["mode"], "lock" if lock else "live")
            self.assertEqual(result["edges"], graph["edges"])
            self.assertEqual(result["omitted"], 0)
            for shown, expected in zip(result["nodes"], graph["nodes"], strict=True):
                for key in ("id", "title", "role", "kind", "version", "unsettled", "risk",
                            "incoming", "outgoing"):
                    self.assertEqual(shown[key], expected[key])
        disputed = slice_graph(doc, lock="Disputed")
        self.assertTrue(nodes(disputed)["rule"]["unsettled"])
        self.assertTrue(all(e["noCanon"] for e in disputed["edges"] if e["to"] == "rule"))
        self.assertEqual(nodes(disputed)["chart"]["risk"], 2)
        disputed["edges"][0]["version"] = 77
        nodes(disputed)["rule"]["span"][0] = -17
        self.assertEqual(encoded(doc), before)

    def test_prefix_is_append_order_even_for_forks_and_equal_timestamps(self):
        doc = study()
        self.assertEqual(doc["generation"], 1)
        empty = query(doc, read_command("slice --step 0"))
        self.assertEqual((empty["nodes"], empty["edges"], empty["event"]), ([], [], None))
        for step, row in enumerate(doc["revisions"], 1):
            result = query(doc, read_command(f"slice --step {step}"))
            self.assertEqual(result["event"], {k: row[k] for k in ("id", "version", "title", "created", "parent")})
            self.assertTrue(all(n["unsettled"] is None for n in result["nodes"]))
            self.assertTrue(all(e["noCanon"] is None for e in result["edges"]))
            self.assertEqual(result["generation"], 1)
            self.assertEqual(result["step"], step)
        self.assertEqual(result["event"]["parent"], 1)
        self.assertEqual(nodes(result)["rule"]["version"], 3)
        self.assertEqual(nodes(result)["rule"]["span"], [-7, -3])
        self.assertEqual(nodes(result)["chart"]["risk"], 2)
        self.assertEqual([e["drift"] for e in result["edges"] if e["source"] == "pilot"], [2, 2])
        self.assertEqual(nodes(slice_graph(doc))["rule"]["version"], 1)

    def test_prefix_never_borrows_future_revisions(self):
        doc = study()
        # A valid file can order references before the target's first or next revision.
        rows = doc["revisions"]
        doc["revisions"] = [rows[1], rows[2], rows[0], rows[3], rows[4]]
        rows[1]["links"][1]["version"] = 2
        validate(doc)
        for step, count in [(2, 2), (3, 1), (4, 0)]:
            result = slice_graph(doc, step=step)
            shown = nodes(result)
            self.assertEqual(result["omitted"], count)
            self.assertEqual(shown["pilot"]["outside"], count)
            self.assertEqual(shown["pilot"]["outgoing"], 2 - count)
            self.assertEqual(shown["pilot"]["risk"], 1)
            self.assertEqual(shown["chart"]["risk"], 2)
            if step < 4:
                self.assertNotIn("Winter", str(result))
                self.assertFalse(any(e["version"] == 2 for e in result["edges"]))

    def test_world_tick_and_untimed_records(self):
        doc = study()
        for t in [-TICK_MAX, -7, -3, -2, 0, 3, 4, 8, TICK_MAX]:
            active = -2 <= t <= 3
            result = query(doc, read_command(f"slice --tick {t}"))
            self.assertIsNone(result["event"])
            self.assertEqual(result["mode"], "tick")
            self.assertEqual(result["tick"], t)
            self.assertEqual(set(nodes(result)), {"chart", "pilot"} | ({"rule"} if active else set()))
            self.assertEqual(nodes(result)["pilot"]["outside"], 0 if active else 2)
            self.assertEqual(result["omitted"], 0 if active else 2)
            self.assertTrue(all(n["risk"] == 0 for n in result["nodes"]))
            self.assertEqual(len(result["edges"]), 3 if active else 1)

    def test_malformed_spans_stay_visible(self):
        valid = interval(4, 4)
        for items in [[valid, valid], [dict(valid, extra="x")], [dict(type=TIME_TAG)],
                      [interval(3, 2)], [interval(True, 2)], [interval(1.0, 2)],
                      [interval(-TICK_MAX - 1, 0)], [interval(0, TICK_MAX + 1)],
                      [interval("3", 4)], [interval(0, None)], [valid, dict(type=TIME_TAG)]]:
            with self.subTest(items=items):
                doc, _ = apply(blank("Fault"), [create("a", components=items)], 0)
                n = nodes(slice_graph(doc, tick=-5))["a"]
                self.assertTrue(n["spanError"])
                self.assertIsNone(n["span"])
        foreign = dict(type="lattice/time/v2", start=5, end=2)
        self.assertEqual(span(dict(components=[foreign])), (None, False))
        self.assertEqual(span(dict(components=[foreign, valid])), ([4, 4], False))
        self.assertEqual(span(dict(components=[interval(-TICK_MAX, TICK_MAX)])),
                         ([-TICK_MAX, TICK_MAX], False))

    def test_exclusive_and_bounded_selectors(self):
        doc = study()
        for params in [dict(step=0, tick=0), dict(step=0, lock="Launch"), dict(tick=0, lock="Launch"),
                       dict(step=-1), dict(step=6), dict(step=True), dict(step="1"), dict(step=None),
                       dict(tick=False), dict(tick=1.0), dict(tick=TICK_MAX + 1), dict(tick=-TICK_MAX - 1),
                       dict(lock="No such baseline"), dict(version=1), dict(id="rule")]:
            with self.subTest(params=params), self.assertRaises(Fault):
                query(doc, dict(query="slice", **params))
        with self.assertRaises(Fault):
            read_command("slice --tick 0 --step 0")
        for params in [{}, dict(step=0), dict(tick=0)]:
            result = slice_graph(blank("Empty"), **params)
            self.assertEqual(result["nodes"], [])
            self.assertEqual(result["edges"], [])
            self.assertEqual(result["omitted"], 0)


if __name__ == "__main__":
    unittest.main()
