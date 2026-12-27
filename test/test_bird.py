"""One offline review, tied to exact pins and a workspace digest."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest

from core import bird
from core.document import Fault, digest, encoded
from core.sample import sample
from core.storage import Store, commit_batch

ROOT = Path(__file__).resolve().parents[1]
H = ROOT / "build" / ("humboldt.exe" if os.name == "nt" else "humboldt")


class Bird(unittest.TestCase):
    def setUp(self):
        self.doc = sample("observatory")
        self.sheet = bird.sheet(self.doc, "paper")
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def reader(self, *args, status=0, data=None):
        response = subprocess.run([H, "run", ROOT / "ports/tailorbird/Lattice.txt", "-",
                                   *("=" + arg for arg in args)],
                                  input=self.sheet if data is None else data, capture_output=True, timeout=20)
        self.assertEqual(response.returncode, status, response.stderr)
        return response.stdout

    def test_bundled_example(self):
        self.assertEqual(self.sheet, (ROOT / "ports/tailorbird/review.txt").read_bytes())

    def test_drift_and_baseline(self):
        self.assertIn(b"cal@1  unsettled", self.reader("issues"))
        self.assertIn(b"2  paper@1", self.reader("impact", "cal@1"))
        self.assertIn(b"2  cal@1", self.reader("trace", "paper@1"))
        self.assertIn(b"Zero check", self.reader("show", "cal@1"))
        old = bird.sheet(self.doc, "paper", "Third bell")
        self.assertIn(b"cal@1  aligned", self.reader("list", data=old))
        self.assertIn(b"Choose an ID", self.reader("show", "cal@2", status=1))

    def test_note(self):
        note = self.reader("note", "cal@1", "Check the zero")
        for ext in ("json", "sqlite"):
            store = Store(self.folder / ("walk." + ext))
            store.init(self.doc)
            batch = bird.draft(store.read(), note, "note", "Investigation")
            commit_batch(store, batch)
            doc = store.read()
            self.assertEqual(doc["revisions"][-1]["links"][0]["version"], 1)
            self.assertEqual(doc["revisions"][-1]["body"], "Check the zero")
            with self.assertRaises(Fault):
                bird.draft(doc, note, "duplicate", "Again")
            self.assertEqual(encoded(store.read()), encoded(doc))

    def test_stale_and_malformed(self):
        note = self.reader("note", "cal@1", "Review")
        for bad in (b"", b"\xff", note + b"extra\n", note.replace(b"cal@1", b"cal@99"),
                    note.replace(digest(self.doc).encode(), b"0"*64)):
            with self.assertRaises(Fault):
                bird.draft(self.doc, bad, "new", "Note")
        for bad in (self.sheet[:-1], self.sheet + b"\n", self.sheet.replace(b"\n8\n", b"\n90000\n", 1)):
            self.assertEqual(self.reader("list", data=bad, status=1).count(b"Invalid"), 1)

    def test_cli_requires_explicit_apply_and_fresh_output(self):
        path = self.folder / "source.sqlite"
        store = Store(path)
        store.init(self.doc)

        def cli(*args, status=0):
            p = subprocess.run([sys.executable, ROOT / "lattice", "--db", path, *args],
                               capture_output=True, timeout=12)
            self.assertEqual(p.returncode, status, p.stderr)

        sheet = self.folder / "review.txt"
        cli("bird-pack", "paper", sheet)
        cli("bird-pack", "paper", sheet, "--lock", "Third bell", status=3)
        self.assertEqual(sheet.read_bytes(), self.sheet)
        note, batch = self.folder / "note.txt", self.folder / "batch.json"
        note.write_bytes(self.reader("note", "cal@1", "Check the zero"))
        cli("bird-note", note, "check", "Check", batch)
        self.assertEqual(store.read(), self.doc)
        cli("rename", "New workspace")
        cli("apply", batch, status=3)
        self.assertNotIn("check", store.read()["heads"])

    def test_cycle_does_not_repeat(self):
        store = Store(self.folder / "cycle.json")
        store.init(self.doc)
        store.commit([dict(op="revise", id="paper", links=[dict(to="paper", version=2)])],
                     self.doc["generation"])
        result = self.reader("trace", "paper@2", data=bird.sheet(store.read(), "paper"))
        self.assertEqual(result.count(b"paper@2"), 1)
