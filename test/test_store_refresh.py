"""A web reader must see committed store changes without rebuilding on every poll."""
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from core.document import Fault, blank
from core.storage import Store
from core.web import Workspace, fingerprint


class StoreRefresh(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = Store(Path(folder.name) / "Harbor #2.sqlite")
        self.store.init(blank("Before"))
        self.reader = Workspace(self.store)

    def test_uncheckpointed_wal_commit_refreshes_generation_and_views(self):
        # Keep a separate snapshot open across the writer's commit. A checkpoint
        # must not be needed to make the commit visible to a new reader.
        with closing(sqlite3.connect(self.store.path)) as observer:
            self.assertEqual(observer.execute("PRAGMA journal_mode=WAL").fetchone(), ("wal",))
            observer.execute("BEGIN")
            self.assertEqual(observer.execute("SELECT generation FROM workspace").fetchone(), (0,))
            self.assertEqual(self.reader.handle({"action": "state"})["nodes"], [])
            before = fingerprint(self.store.path)
            writer = Store(self.store.path)
            writer.commit([dict(op="create", id="ship", title="Keel")], 0)
            self.assertEqual(fingerprint(self.store.path), before)
            self.assertEqual(observer.execute("SELECT generation FROM workspace").fetchone(), (0,))
            self.assertEqual(writer.read()["generation"], 1)
            self.assertEqual(self.reader.handle({"action": "generation"}), {"generation": 1})
            state = self.reader.handle({"action": "state"})
            self.assertEqual([n["id"] for n in state["nodes"]], ["ship"])
            with self.assertRaises(Fault) as err:
                self.reader.handle(dict(action="query", expected=0, request={"query": "summary"}))
            self.assertEqual(err.exception.code, "conflict")

    def test_wal_commit_during_reload_belongs_to_next_snapshot(self):
        writer = Store(self.store.path)
        with closing(sqlite3.connect(self.store.path)) as observer:
            self.assertEqual(observer.execute("PRAGMA journal_mode=WAL").fetchone(), ("wal",))
            self.assertEqual(self.reader.current()["generation"], 0)
            for generation in range(1, 20, 2):
                writer.commit([dict(op="rename", name="First")], generation - 1)

                def interleave(db, generation=generation):
                    writer.commit([dict(op="rename", name="Second")], generation)
                    return Store._load(db)

                # The writer commits after the key was read, before loading
                # records. The next poll must pick up exactly that change.
                with patch.object(self.store, "_load", side_effect=interleave) as reload:
                    current = self.reader.current()
                    self.assertEqual(reload.call_count, 1)
                self.assertEqual((current["generation"], current["name"]), (generation, "First"))
                following = self.reader.current()
                self.assertEqual((following["generation"], following["name"]), (generation+1, "Second"))

    def test_identical_stat_during_rollback_journal_commits(self):
        # Simulate coarser timestamps without relying on the test file system's resolution.
        with patch("core.web.fingerprint", return_value=fingerprint(self.store.path)):
            self.assertEqual(self.reader.current()["name"], "Before")
            for i, name in enumerate(("Middle", "Latest")):
                Store(self.store.path).commit([dict(op="rename", name=name)], i)
                self.assertEqual(self.reader.current()["name"], name)

    def test_same_generation_different_content(self):
        with patch("core.web.fingerprint", return_value=fingerprint(self.store.path)):
            self.assertEqual(self.reader.current()["name"], "Before")
            other = Store(self.store.path.with_name("new.sqlite"))
            other.init(blank("Replacement"))
            os.replace(other.path, self.store.path)
            self.assertEqual(self.reader.current()["name"], "Replacement")

    def test_missing_workspace_row_cannot_reuse_cache(self):
        with patch("core.web.fingerprint", return_value=fingerprint(self.store.path)):
            self.reader.current()
            with closing(sqlite3.connect(self.store.path)) as db, db:
                db.execute("DELETE FROM workspace")
            with self.assertRaises(Fault) as err:
                self.reader.current()
            self.assertEqual(err.exception.code, "damaged")

    def test_warm_polls_reuse_validated_doc_and_graph(self):
        with patch.object(Store, "_load", wraps=Store._load) as load:
            state = self.reader.handle(dict(action="state"))
            for _ in range(10):
                self.assertEqual(self.reader.handle(dict(action="generation")), {"generation": 0})
                self.assertIs(self.reader.handle(dict(action="state"))["nodes"], state["nodes"])
            self.assertEqual(load.call_count, 1)
