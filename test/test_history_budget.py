"""Check early history limits with small canonical documents and a fixed clock."""
import unittest
from unittest.mock import Mock, patch

from core import document
from core.workspace import apply


def clock():
    return "2026-01-01T00:00:00Z"


def create(key="a", **fields):
    return dict(op="create", id=key, title="Draft", body='Line\n"☄"\\🪐' * 10, **fields)


def batch(doc, changes):
    return apply(doc, changes, doc["generation"], clock)


class HistoryBudget(unittest.TestCase):
    def check_stop(self, source, changes, collection, count):
        before = document.encoded([source, changes])
        final, _ = batch(source, changes)
        # Cut a byte from the two arrays at a specific append, even within
        # a multi-record reconcile. The initial document must fit in full.
        end = len(source[collection]) + count
        self.assertGreater(len(final[collection]), end)
        final[collection] = final[collection][:end]
        cap = sum(len(document.encoded(final[k])) for k in ("revisions", "locks")) - 1
        self.assertLess(len(document.encoded(source)), cap)
        tick = Mock(wraps=clock)
        with patch.object(document, "MAX_BYTES", cap), self.assertRaises(document.Fault) as error:
            apply(source, changes, source["generation"], tick)
        self.assertEqual(error.exception.detail(),
                         dict(code="invalid", field="", message="Document exceeds 16 MiB"))
        self.assertEqual(document.encoded([source, changes]), before)
        self.assertEqual(tick.call_count, count)

    def test_revisions_inherit_body(self):
        source, _ = batch(document.blank("Work"), [create(), dict(op="lock", name="Start")])
        edits = [dict(op="revise", id="a", title=f"Edit {i}") for i in range(12)]
        self.check_stop(source, edits, "revisions", 3)

    def test_locks_share_budget_with_revisions(self):
        source, _ = batch(document.blank("Work"), [create(), dict(op="canon", id="a", chosen=False)])
        self.check_stop(source, [dict(op="lock", name=f"Lock {i}") for i in range(6)], "locks", 3)

    def test_reconcile_checks_each_member(self):
        source, _ = batch(document.blank("Work"), [
            create(), create("b", links=[dict(to="a")]), create("c"),
            dict(op="revise", id="a", title="New")])
        self.check_stop(source, [dict(op="reconcile", ids=["a", "b", "c"])], "revisions", 2)

    def test_mutable_fields_may_shrink_before_final_validation(self):
        source, _ = batch(document.blank("Work"), [create()] + [
            dict(op="revise", id="a", title=f"v{n}") for n in range(2, 10)])
        ops = [dict(op="rename", name="星" * 155), dict(op="canon", id="a", chosen=False),
               dict(op="revise", id="a", title="Ten"), dict(op="lock", name="Archive"),
               dict(op="select", id="a", version=1), dict(op="canon", id="a", chosen=True),
               dict(op="rename", name="A")]
        result, receipt = batch(source, ops)
        size = len(document.encoded(result))
        self.assertGreater(len(document.encoded(batch(source, ops[:4])[0])), size)
        with patch.object(document, "MAX_BYTES", size):
            self.assertEqual(batch(source, ops), (result, receipt))
        with patch.object(document, "MAX_BYTES", size - 1), self.assertRaisesRegex(
                document.Fault, "Document exceeds 16 MiB"):
            batch(source, ops)

    def test_canonical_results_across_operation_prefixes(self):
        ops = [create(), create("b", links=[dict(to="a")]),
               dict(op="revise", id="a", title="Changed"), dict(op="repair", id="b"),
               dict(op="revise", id="a", author="Δ"), dict(op="reconcile", ids=["a", "b"]),
               dict(op="canon", id="a", chosen=False), dict(op="lock", name="Archive"),
               dict(op="select", id="a", version=1), dict(op="canon", id="a", chosen=True),
               dict(op="rename", name="A")]
        trials = []
        for stop in range(1, len(ops) + 1):
            source = document.blank("Notes")
            expected = batch(source, ops[:stop])
            size = len(document.encoded(expected[0]))
            with patch.object(document, "MAX_BYTES", size - 1), self.assertRaises(document.Fault) as error:
                batch(source, ops[:stop])
            trials.append(error.exception.detail())
            for cap in (size, size + 1):
                with self.subTest(stop=stop, cap=cap), patch.object(document, "MAX_BYTES", cap):
                    actual = batch(source, ops[:stop])
                    self.assertEqual(actual, expected)
                    trials.append(actual)
        # Canonical documents, receipts and faults recorded on alpha.5 (66209d1).
        self.assertEqual(document.digest(trials),
                         "a7ee6902286a5e7f14b8e8886b316f1c96e73c882f577990da92b8e8e5b47e61")

    def test_non_json_values_keep_validation_faults(self):
        for bad, message in ((float("nan"), "Unsupported floating point value"),
                             ({3: "value", "1": "z"}, "Expected string key"),
                             ("\ud800", "Invalid Unicode scalar"), (set(), "Value is not JSON")):
            with self.subTest(message=message), self.assertRaisesRegex(document.Fault, message):
                batch(document.blank("Work"), [create(payload=bad)])
        # Operation errors still precede deferred JSON validation.
        with self.assertRaises(document.Fault) as error:
            batch(document.blank("Work"), [create(payload=float("nan")), create()])
        self.assertEqual((error.exception.code, error.exception.field), ("conflict", "id"))
