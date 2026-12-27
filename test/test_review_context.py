"""A handoff follows outgoing pins. Only a separate read collects incoming judgments."""
import unittest

from core.cli import read_command
from core.document import Fault, blank, digest, encoded
from core.handoff import check_packet
from core.query import query
from core.review import TAG
from core.workspace import apply


def write(doc, *changes):
    return apply(doc, list(changes), doc["generation"], lambda: "2026-12-26T00:00:00Z")[0]


def create(key, **kwargs):
    return dict(op="create", id=key, title=key, **kwargs)


def review(key, subject, version, outcome="Disagree", reason="Δ <b>check units</b>"):
    return create(key, kind="Assessment", body=reason, author="Reviewer",
                  components=[dict(type=TAG, subject=subject, version=version, outcome=outcome)],
                  links=[dict(to=subject, version=version, type="reviews")])


def context(doc, key="out", **options):
    return query(doc, dict(query="review-context", id=key, **options))


def nodes(doc, **options):
    return {r["id"]: r for r in query(doc, dict(query="graph", **options))["nodes"]}


def scenario():
    return write(blank("Trial"),
                 create("data"), create("middle", links=[dict(to="data")]),
                 create("out", links=[dict(to="middle"), dict(to="data")]),
                 dict(op="lock", name="Before"),
                 review("old", "data", 1), review("root", "out", 1, "Revisit"),
                 dict(op="lock", name="Checked"),
                 dict(op="revise", id="data", body="new"), review("new", "data", 2),
                 dict(op="revise", id="root", body="Changed reason", author="Sam"),
                 create("other"), review("elsewhere", "other", 1))


class ReviewContext(unittest.TestCase):
    def test_exact_join_and_locked_selection(self):
        doc = scenario()
        prior = encoded(doc)
        packet = query(doc, dict(query="packet", id="out"))
        check_packet(packet, doc)
        self.assertEqual([r["id"] for r in packet["inputs"]], ["data", "middle"])
        self.assertNotIn(b"Reviewer", encoded(packet))
        result = context(doc)
        self.assertEqual(result["packetSha256"], packet["sha256"])
        self.assertEqual(result["subjects"], 3)
        old, root = result["judgments"]
        self.assertEqual(old, dict(id="old", version=1, subject="data", subjectVersion=1,
                                   subjectHead=2, subjectNoCanon=False, noCanon=False,
                                   outcome="Disagree", author="Reviewer", reason="Δ <b>check units</b>"))
        self.assertEqual((root["id"], root["version"], root["reason"], root["author"]),
                         ("root", 2, "Changed reason", "Sam"))
        self.assertEqual(context(doc, lock="Before")["judgments"], [])
        locked = query(doc, read_command('review-context out --version 1 --lock Checked'))
        self.assertEqual(locked, context(doc, lock="Checked"))
        self.assertEqual(locked["judgments"][0]["subjectHead"], 1)
        self.assertNotIn(b"Changed reason", encoded(locked))
        self.assertEqual(locked["judgments"][1]["version"], 1)
        self.assertEqual(locked["packetSha256"], query(doc, dict(query="packet", id="out", lock="Checked"))["sha256"])
        old.clear()
        self.assertEqual(encoded(doc), prior)

    def test_nonselected_and_unsettled_are_different(self):
        doc = scenario()
        graph = nodes(doc)
        self.assertTrue(graph["old"]["historicalReview"])
        self.assertEqual(graph["old"]["reviewOutcome"], "Disagree")
        self.assertFalse(graph["new"]["historicalReview"])
        self.assertFalse(nodes(doc, lock="Checked")["old"]["historicalReview"])
        self.assertEqual(graph["old"]["risk"], 1)
        self.assertIn("old", [e["source"] for e in query(doc, dict(query="diagnostics"))["direct"]])
        for target in ("data", "old"):
            with self.subTest(withdrawn=target):
                withdrawn = write(doc, dict(op="canon", id=target, chosen=False))
                node = nodes(withdrawn)["old"]
                self.assertFalse(node["historicalReview"])
                self.assertTrue(node["reviewPending"])
                old = context(withdrawn)["judgments"][0]
                self.assertEqual(old["noCanon"], target == "old")
                self.assertEqual(old["subjectNoCanon"], target == "data")
        rolled = nodes(write(doc, dict(op="select", id="data", version=1)))
        self.assertFalse(rolled["old"]["historicalReview"])
        self.assertTrue(rolled["new"]["historicalReview"])

    def test_no_transfer_no_revival_and_valid_fork(self):
        doc = write(scenario(), dict(op="repair", id="old"))
        for expected_version in (2, 3):
            if expected_version == 3:
                original = review("old", "data", 1)
                doc = write(doc, dict(op="revise", id="old", links=original["links"]))
            self.assertEqual(doc["heads"]["old"], expected_version)
            self.assertTrue(nodes(doc)["old"]["reviewInvalid"])
            self.assertFalse(nodes(doc)["old"]["historicalReview"])
            self.assertEqual(context(doc, "data", version=1)["judgments"], [])
            self.assertEqual([j["id"] for j in context(doc, "data")["judgments"]], ["new"])
        doc = write(doc, dict(op="revise", id="old", base=1, title="Clarified", author="Operator"))
        self.assertTrue(nodes(doc)["old"]["historicalReview"])
        self.assertEqual(context(doc)["judgments"][0]["author"], "Reviewer")

    def test_cycle_parallel_and_two_versions(self):
        doc = write(scenario(), dict(op="revise", id="out",
                    links=[dict(to="out"), dict(to="data", version=1), dict(to="data", type="using")]))
        result = context(doc)
        self.assertEqual(result["subjects"], 3)
        self.assertEqual([j["id"] for j in result["judgments"]], ["new", "old"])
        self.assertEqual([j["id"] for j in context(doc, version=1)["judgments"]], ["old", "root"])

    def test_budget_is_complete_and_separate(self):
        doc = write(scenario(), dict(op="revise", id="old", body="µ" * 33000))
        result = context(doc, budget=100000)
        size = len(encoded(result))
        self.assertEqual(context(doc, budget=size), result)
        self.assertEqual(result.pop("sha256"), digest(result))
        for params in ({}, {"budget": size-1}):
            with self.assertRaises(Fault) as err:
                context(doc, **params)
            self.assertEqual(err.exception.code, "too_large")
            self.assertIn(str(size), str(err.exception))
        for params in ({"budget": True}, {"version": None}, {"lock": "missing"}, {"extra": 1}):
            with self.assertRaises(Fault):
                context(doc, **params)
        self.assertEqual(query(doc, dict(query="packet", id="out"))["format"], "lattice/packet/v1")
