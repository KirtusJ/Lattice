"""A review warning follows its own ancestry, independent of the displayed frame."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from core.document import blank
from core.web import Store, Workspace


class TimeJudgments(unittest.TestCase):
    def test_detail_matches_inspector_without_projecting_live_judgments(self):
        batch = json.loads(Path(__file__).with_name("time_judgments.json").read_text(encoding="utf-8"))
        with TemporaryDirectory() as folder:
            store = Store(Path(folder) / "swatches.json")
            store.init(blank("Swatches"))
            store.commit(batch["changes"], batch["expected"])
            w = Workspace(store)
            opening = w.handle(dict(action="generation", withSnapshot=True))
            read = dict(expected=opening["generation"], snapshot=opening["snapshot"])
            # Valid original, changed pin, restored pin, valid fork, malformed tag.
            for version, invalid in enumerate((False, True, True, False, True), 1):
                with self.subTest(version=version):
                    target = dict(read, id="check", version=version)
                    panel = w.handle(dict(target, action="panel"))["html"]
                    self.assertEqual("Review binding is invalid" in panel, invalid)
                    detail = w.handle(dict(target, action="timeDetail"))
                    self.assertIs(detail.get("reviewInvalid", False), invalid)
            # The live reviewer is selected now, but did not exist at step one.
            subject = dict(read, id="swatch", version=1)
            self.assertIn("class='verdict'", w.handle(dict(subject, action="panel"))["html"])
            self.assertEqual(w.handle(dict(subject, action="timeDetail")),
                             dict(body="Poppy", long=False, links=[], count=0, parent=None))
