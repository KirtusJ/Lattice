"""Historical inspector truth and CLI link compare-and-swap controls."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from core.cli import execute
from core.document import Fault, blank
from core.query import packet
from core.render import panel
from core.storage import Store
from core.workspace import View, apply


def create(key, **fields):
    return dict(op="create", id=key, title=key.upper(), **fields)


def view(*ops, lock=None):
    doc, _ = apply(blank("Proofs"), list(ops), 0)
    return View(doc, lock)


class HistoricalWarnings(unittest.TestCase):
    def test_old_branch_only(self):
        v = view(create("rules", kind="Protocol", rules=dict(use=["Draft only"], avoid=[])),
                 create("bridge", links=[dict(to="rules")]),
                 create("approval", links=[dict(to="bridge", propagate=True)]),
                 dict(op="revise", id="rules", body="Recheck"),
                 dict(op="revise", id="approval", links=[]))
        g = v.graph()
        self.assertNotIn("Indirect change", panel(v, g, "approval"))
        old = panel(v, g, "approval", 1)
        self.assertIn("Draft only", old)
        self.assertIn("Indirect change", old)
        self.assertIn("RULES is pinned at v1. Selected version is v2.", old)
        self.assertIn("data-id='bridge' data-version='1'", old)
        self.assertNotIn("data-a='explain'", old)  # this would trace the wrong branch
        self.assertEqual([w["id"] for w in packet(v, "approval", 1)["warnings"]],
                         ["approval", "rules"])

    def test_changed_branch_only(self):
        v = view(create("rules"), create("bridge", links=[dict(to="rules")]),
                 create("approval"), dict(op="revise", id="rules", body="Recheck"),
                 dict(op="revise", id="approval", links=[dict(to="bridge")]))
        g = v.graph()
        self.assertIn("Indirect change", panel(v, g, "approval"))
        self.assertIn("data-a='explain'", panel(v, g, "approval"))
        self.assertNotIn("class='alert", panel(v, g, "approval", 1))

    def test_lock_no_canon_and_nonforwarding_edges(self):
        v = view(create("rules"), create("bridge", links=[dict(to="rules")]),
                 create("approval", links=[dict(to="bridge")]),
                 dict(op="revise", id="approval", links=[]),
                 dict(op="canon", id="rules", chosen=False),
                 dict(op="lock", name="Disputed"),
                 dict(op="canon", id="rules", chosen=True), lock="Disputed")
        old = panel(v, v.graph(), "approval", 1)
        self.assertIn("RULES has no chosen canon.", old)
        self.assertIn("data-id='bridge' data-version='1'", old)
        live = View(v.doc)
        self.assertNotIn("class='alert", panel(live, live.graph(), "approval", 1))

    def test_reentry_of_historical_root(self):
        # B still cites A v3, which changed. Looking only at the unique trace
        # records and dropping the root would miss this edge back to A.
        v = view(create("a"), create("b"),
                 dict(op="revise", id="a", links=[dict(to="b")]),
                 dict(op="revise", id="b", links=[dict(to="a")]),
                 dict(op="reconcile", ids=["a", "b"]),
                 dict(op="revise", id="a", links=[]))
        old = panel(v, v.graph(), "a", 3)
        self.assertIn("Indirect change", old)
        self.assertIn("A is pinned at v3. Selected version is v4.", old)
        self.assertIn("data-id='b' data-version='3'", old)

    def test_direct_absent_from_lock(self):
        v = view(create("a"), dict(op="lock", name="Earlier"), create("b"),
                 dict(op="revise", id="a", links=[dict(to="b")]), lock="Earlier")
        old = panel(v, v.graph(), "a", 2)
        self.assertIn("Input needs review", old)
        self.assertIn("B v1 is outside this baseline.", old)
        self.assertNotIn("data-a='repair'", old)


class LinkGuard(unittest.TestCase):
    def exercise(self, suffix, action, expected):
        with TemporaryDirectory() as d:
            path = Path(d) / ("proofs." + suffix)
            store = Store(path)
            store.init(blank("Proofs"))
            store.commit([create(k) for k in "abcd"] + [
                dict(op="revise", id="a", links=[dict(to="b")])], 0)

            class Concurrent:
                def read(self):
                    read = store.read()
                    Store(path).commit([dict(op="revise", id="a",
                                             links=[dict(to="b"), dict(to="c")])], 1)
                    return read

                def commit(self, changes, expected, **kwargs):
                    return store.commit(changes, expected, **kwargs)

            args = dict(id="a", type="depends", target="d" if action == "link" else "b")
            if action == "link":
                args["propagate"] = True
            with self.assertRaises(Fault) as exc:
                execute(Concurrent(), action, dict(expected=expected, **args))
            self.assertEqual(exc.exception.code, "conflict")
            self.assertEqual(exc.exception.field, "expected")
            self.assertEqual(store.read()["generation"], 2)
            self.assertEqual([e["to"] for e in View(store.read()).get("a")["links"]], ["b", "c"])
            # A fresh read at the same requested generation must succeed.
            execute(store, action, dict(expected=2, **args))
            after = View(store.read()).get("a")
            self.assertEqual([e["to"] for e in after["links"]],
                             ["b", "c", "d"] if action == "link" else ["c"])
            if action == "link":
                self.assertTrue(after["links"][-1]["propagate"])
            store.verify()

    def test_stale_changes_and_fresh_retry(self):
        for suffix in ("sqlite", "json"):
            for action in ("link", "unlink"):
                for expected in (None, 1, 2):
                    with self.subTest(suffix=suffix, action=action, expected=expected):
                        self.exercise(suffix, action, expected)


if __name__ == "__main__":
    unittest.main()
