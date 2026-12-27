"""Mutation guards for supported Python read boundaries."""
import unittest
from unittest.mock import patch

from core.document import blank, encoded
from core.query import READS, query
from core.render import layout
from core.workspace import View, apply


def study():
    return apply(blank("Projection"), [
        dict(op="create", id="p", title="Protocol", kind="Protocol", rules={"use":["Check"], "avoid":[]}),
        dict(op="create", id="r", title="Position", facts={"metres": [8, -0.0]},
             components=[{"type":"metrology", "err": {"plus": 1.0}}],
             payload=[{"gain": [1.0]}], links=[dict(to="p")]),
        dict(op="lock", name="Original"),
        dict(op="revise", id="p", rules={"use":["Recheck"], "avoid":[]}),
        dict(op="revise", id="r", body="New calculation"),
        dict(op="revise", id="r", components=[{"type":"metrology", "err":{"plus": 0.125}}]),
    ], 0, lambda: "2026-12-26T00:00:00Z")[0]


def containers(obj):
    """Identify mutable JSON objects. Immutable keys and primitive values may be shared."""
    if isinstance(obj, (dict, list)):
        yield id(obj)
        for value in (obj.values() if isinstance(obj, dict) else obj):
            yield from containers(value)


class Ownership(unittest.TestCase):
    def test_all_query_families(self):
        requests = {
            "summary": {}, "show": {"id":"r"}, "versions": {"id":"r"},
            "compare": {"id":"r", "version":1}, "packet": {"id":"r"},
            "trace": {"id":"r"}, "guidance": {"id":"r"}, "graph": {},
            "slice": {"tick":5}, "impact": {"id":"p"}, "dependencies": {"id":"r"},
            "why": {"id":"r", "target":"p"}, "diagnostics": {}, "diff": {"before":"Original"},
            "search": {"text":"Position"}, "review-context": {"id":"r"},
        }
        self.assertEqual(set(requests), set(READS))
        doc = study()
        for name, args in requests.items():
            with self.subTest(name=name):
                req = dict(query=name, **args)
                first, second = query(doc, req), query(doc, req)
                self.assertEqual(encoded(first), encoded(second))
                ids = set(containers(first))
                self.assertTrue(ids.isdisjoint(containers(doc)))
                self.assertTrue(ids.isdisjoint(containers(second)))

    def test_show_behaves_like_decoding_json_even_for_repeated_containers(self):
        shared = [1.0, -0.0]
        doc = apply(blank("Data"), [dict(op="create", id="v", title="Vectors",
                                           payload={"a": shared, "b": shared})], 0)[0]
        row = query(doc, dict(query="show", id="v"))
        row["payload"]["a"].clear()
        self.assertEqual(encoded(row["payload"]["b"]), b"[1.0,-0.0]")

    def test_history_reads_skip_selected_edge_projection(self):
        doc = study()
        requests = {"show": {}, "versions": {}, "compare": {"version": 1},
                    "packet": {}, "review-context": {}, "trace": {}, "guidance": {}}
        with patch("core.workspace.mesh.pins", side_effect=AssertionError("built selected edges")):
            for name, args in requests.items():
                with self.subTest(name=name):
                    result = query(doc, dict(query=name, lock="Original", id="r", **args))
                    self.assertTrue(result)

    def test_locked_revision_unchanged_after_show(self):
        doc = study()
        before = encoded(doc)
        row = query(doc, dict(query="show", id="r", version=2))
        row["facts"]["metres"][0] = 98
        row["components"][0]["err"]["plus"] = 9
        row["payload"][0]["gain"].clear()
        row["links"][0]["version"] = 2
        self.assertEqual(encoded(doc), before)
        self.assertEqual(query(doc, dict(query="show", id="r", lock="Original"))["facts"]["metres"][0], 8)

    def test_guidance_and_compare_do_not_write_rules(self):
        doc = study()
        before = encoded(doc)
        for item in query(doc, dict(query="guidance", id="r")):
            item["rules"]["use"].append("Injected")
        for value in query(doc, dict(query="compare", id="p", version=1))["changes"]["rules"].values():
            value["use"].clear()
        self.assertEqual(encoded(doc), before)

    def test_reused_layout_does_not_reuse_output(self):
        doc = study()
        first = layout(View(doc), ["r", "p"], 635, 502)
        original = encoded(first)
        first[0][0] = 987654
        first.pop()
        with patch("core.render.native", side_effect=AssertionError("expected a cache hit")):
            again = layout(View(doc), ["r", "p"], 635, 502)
        self.assertEqual(encoded(again), original)
