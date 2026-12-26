"""Binding holds across the entire parent branch, not just its two ends."""
import unittest
from core.document import blank, encoded
from core.review import TAG, assessment
from core.workspace import View, apply


def write(doc, *changes):
    return apply(doc, list(changes), doc["generation"])[0]


def create(key, **props):
    return dict(op="create", id=key, title=key, **props)


def note(version):
    item = dict(type=TAG, subject="subject", version=version, outcome="Reviewed")
    return create("note", kind="Assessment", author="Ada", body="Count below 100", components=[item],
                  links=[dict(to="subject", type="reviews")])


class Attribution(unittest.TestCase):
    def check(self, doc, expected):
        saved = encoded(doc)
        v = View(doc)
        result = assessment(v, v.get("note"))
        self.assertEqual(result["author"] if result else None, expected)
        self.assertEqual(encoded(doc), saved)

    def test_no_preapproval(self):
        doc = write(blank("Before"), create("subject", body="82"), note(2))
        self.check(doc, None)
        doc = write(doc, dict(op="revise", id="subject", body="103"), dict(op="repair", id="note"))
        self.check(doc, None)

    def test_mechanical_successor_and_reason_edit(self):
        doc = write(blank("Authorship"), create("reading"), create("subject", links=[dict(to="reading")]),
                    create("other", links=[dict(to="reading")]), note(1))
        doc = write(doc, dict(op="revise", id="reading", body="103"),
                    dict(op="reconcile", ids=["other","note"], author="Bob"))
        self.check(doc, "Ada")
        doc = write(doc, dict(op="revise", id="note", body="82 at the time", author="Clare"))
        self.check(doc, "Clare")

    def test_fork_from_valid_ancestor(self):
        doc = write(blank("Fork"), create("subject", body="82"), note(1))
        doc = write(doc, dict(op="revise", id="subject", body="103"), dict(op="repair", id="note"))
        self.check(doc, None)
        doc = write(doc, dict(op="revise", id="note", base=1, body="The count was 82.", author="Dana"))
        self.check(doc, "Dana")

    def test_forward_reference_in_import(self):
        doc = write(blank("Order"), create("subject", body="82"), note(1))
        self.check(doc, "Ada")
        doc["revisions"].reverse()
        self.check(doc, None)
