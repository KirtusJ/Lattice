"""HTTP field reuse is conditional on lock, snapshot, and workspace identity."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from http.client import HTTPConnection
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Thread
from unittest import TestCase
from unittest.mock import patch

from core import field, web
from core.document import blank, digest, encoded
from core.storage import Store


def create(key):
    return dict(op="create", id=key, title=key)


class FieldResidency(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.store = self.fixture("main.sqlite", "a")
        self.server = web.Local(self.store, 0)
        self.addCleanup(self.server.server_close)
        worker = Thread(target=self.server.serve_forever, args=(0.01,))
        worker.start()
        self.addCleanup(worker.join)
        self.addCleanup(self.server.shutdown)
        self.args = dict(action="field", expected=1)

    def fixture(self, name, key):
        store = Store(self.folder / name)
        store.init(blank("Study"))
        store.commit([create(key), *(dict(op="lock", name=k) for k in "ABCDE"), create(key+"2")], 0)
        return store

    def read(self, status=200, **params):
        headers = {"Origin": "http://" + self.server.host, "X-Lattice": self.server.token,
                   "Content-Type": "application/json"}
        with closing(HTTPConnection(self.server.host, timeout=8)) as conn:
            conn.request("POST", "/api", encoded({**self.args, **params}), headers)
            r = conn.getresponse()
            body = r.read()
            self.assertEqual(r.status, status, body[:200])
            self.assertEqual(r.getheader("Cache-Control"), "no-store")
            self.assertEqual(len(body), int(r.getheader("Content-Length")))
            return body

    def test_concurrent_reads_reuse_bytes_and_direct_results_are_isolated(self):
        workspace = self.server.library.get("main")
        reference = encoded(workspace.handle(self.args))
        token = digest(self.store.read())
        with (patch.object(field, "field", wraps=field.field) as solve,
              patch.object(web, "encoded", wraps=web.encoded) as serialize,
              ThreadPoolExecutor(max_workers=4) as pool):
            answers = list(pool.map(lambda _: self.read(snapshot=token), range(6)))
            self.assertEqual(answers, [reference]*6)
            self.assertEqual((solve.call_count, serialize.call_count), (1, 1))
        direct = self.server.library.task(self.args)
        direct[0][1][0] = 99
        self.assertEqual(self.read(), reference)
        self.assertEqual(encoded(workspace.handle(self.args)), reference)

    def test_validation_and_distinct_locks(self):
        live = self.read()
        first = self.read(lock="A")
        self.assertNotEqual(live, first)
        self.read(409, expected=2)
        self.read(409, snapshot="0"*64)
        self.read(400, expected=True)
        self.read(400, lock=[])
        self.read(400, lock="missing")
        self.assertEqual(self.read(), live)
        self.assertEqual(self.read(lock="A"), first)

    def test_both_limits_and_lru(self):
        # All five locks have identical point counts. Separate keys exercise
        # eviction even when their serialized representations happen to agree.
        one = len(encoded(self.server.library.task(dict(self.args, lock="A"))))
        for limit, keys in ((one*2, "ABC"), (one*20, "ABCDE")):
            with (self.subTest(limit=limit), patch.object(web, "FIELD_REPLY_BUDGET", limit, create=True),
                  patch.object(field, "field", wraps=field.field) as solve):
                self.server.library._cached.cache_clear()
                for key in keys[:-1]:
                    self.read(lock=key)
                self.read(lock="A")
                self.read(lock=keys[-1])
                self.read(lock="A")
                self.assertEqual(solve.call_count, len(keys))
                self.read(lock="B")
                self.assertEqual(solve.call_count, len(keys) + 1)

    def test_no_retention_of_errors_or_oversized_replies(self):
        with patch.object(field, "field", side_effect=RuntimeError("test")):
            self.read(500)
        with (patch.object(web, "FIELD_REPLY_BUDGET", 1, create=True),
              patch.object(field, "field", wraps=field.field) as solve):
            self.assertEqual(self.read(), self.read())
            self.assertEqual(solve.call_count, 2)

    def test_json_workspace_and_same_generation_restore(self):
        folder = self.server.library.folder
        folder.mkdir()
        key = "0123456789abcdef"
        live = self.read()
        study = self.fixture(folder / (key+".json"), "b")
        original = self.read(space=key)
        self.assertNotEqual(original, live)
        token = digest(study.read())
        self.fixture("replacement.json", "c").path.replace(study.path)
        self.read(409, space=key, snapshot=token)
        after = self.read(space=key)
        self.assertEqual(json.loads(after)[0][0], "c")
        self.assertEqual(self.read(), live)

    def test_wal_commit_invalidates_live_and_lock(self):
        with closing(sqlite3.connect(self.store.path)) as db:
            self.assertEqual(db.execute("PRAGMA journal_mode=WAL").fetchone(), ("wal",))
            db.execute("BEGIN")
            db.execute("SELECT generation FROM workspace").fetchone()
            self.read()
            previous = self.read(lock="A")
            self.store.commit([create("b")], 1)
            self.read(409)
            with patch.object(field, "field", wraps=field.field) as solve:
                self.assertEqual(len(json.loads(self.read(expected=2))), 3)
                self.assertEqual(self.read(expected=2, lock="A"), previous)
                self.assertEqual(solve.call_count, 2)
