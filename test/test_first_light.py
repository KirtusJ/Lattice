"""Exercise Taylor's four moves against real selections in both stores."""
from pathlib import Path
import tempfile
import unittest

from core.document import digest
from core.query import query
from core.review import assessment
from core.sample import sample
from core.storage import Store
from core.workspace import View


class FirstLight(unittest.TestCase):
    def test_original(self):
        doc = sample("first-light")
        self.assertEqual(doc, sample("first-light"))
        self.assertEqual(len([r for r in doc["revisions"] if r["kind"] == "Work item"]), 7)
        before = query(doc, dict(query="diagnostics", lock="Print proof"))
        self.assertEqual(before["direct"], [])
        after = query(doc, dict(query="diagnostics"))
        self.assertEqual([(w["source"], w["to"]) for w in after["direct"]], [("proof", "room")])
        self.assertIn("send", after["indirect"])

    def test_taylor(self):
        for suffix in ("json", "sqlite"):
            with self.subTest(driver=suffix), tempfile.TemporaryDirectory() as temp:
                store = Store(Path(temp) / ("show." + suffix))
                store.init(sample("first-light"))

                def write(*ops):
                    doc = store.read()
                    store.commit(list(ops), doc["generation"], snapshot=digest(doc))

                def move(status):
                    r = View(store.read()).get("send")
                    return dict(op="revise", id="send", facts=dict(r["facts"], status=status))

                write(move("Done"), dict(op="lock", name="B1"))
                write(move("In review"), dict(op="lock", name="B2"))
                write(dict(op="revise", id="proof", body="Friday at 7 pm.",
                           links=[dict(to="room", type="uses", propagate=False)]))
                doc = store.read()
                for lock, label in (("B2", "In review"), ("B1", "Done"), ("Print proof", "To do")):
                    view = View(doc, lock)
                    self.assertEqual(view.get("send")["facts"]["status"], label)
                    self.assertEqual(view.get("send")["links"][0]["version"], 1)
                live = View(doc)
                self.assertEqual(live.get("send")["facts"]["status"], "In review")
                self.assertEqual(live.get("proof")["links"][0]["version"], 2)
                self.assertEqual(assessment(live, live.get("timing"))["version"], 1)
                self.assertEqual(live.get("proof")["version"], 2)

    def test_night(self):
        from core.workspace import apply
        from core.review import repinned
        before = sample("first-light")
        original = View(before).get("proof")
        after = apply(before, [dict(op="repair", id="proof")], before["generation"])[0]
        current = View(after)
        proof = current.get("proof")
        pin, = proof["links"]
        self.assertEqual(current.get(pin["to"], pin["version"])["facts"]["Start"], "19:00")
        self.assertEqual(current.get("proof", 1), original)
        self.assertEqual(original["body"], proof["body"])
        self.assertIn("6 pm", proof["body"])
        self.assertTrue(repinned(current, proof))
        self.assertEqual(query(after, dict(query="diagnostics"))["direct"][0]["to"], "proof")

    def test_status_after_citation_change(self):
        from core.workspace import apply
        from core.review import repinned
        doc = sample("first-light")
        change = dict(op="revise", id="proof", facts={"owner": "Mira", "status": "Done"})
        steps = [dict(op="repair", id="proof"), change,
                 dict(change, facts={"owner": "Mira", "status": "In review"}),
                 dict(op="revise", id="proof", body="Friday at 7 pm."),
                 dict(change, base=2)]
        view = View(apply(doc, steps, doc["generation"])[0])
        self.assertEqual([repinned(view, view.get("proof", i)) for i in range(1, 7)],
                         [False, True, True, True, False, True])

    def test_unchanged_save_and_combined_move(self):
        from core.workspace import apply
        from core.review import repinned
        doc = sample("first-light")
        steps = [dict(op="repair", id="proof"),
                 dict(op="revise", id="proof", author="Second operator"),
                 dict(op="revise", id="proof", base=1, facts=dict(status="Done", owner="Mira"),
                      links=[dict(to="room", type="uses", propagate=False)])]
        v = View(apply(doc, steps, doc["generation"])[0])
        self.assertEqual([repinned(v, v.get("proof", i)) for i in (2, 3, 4)], [True]*3)
