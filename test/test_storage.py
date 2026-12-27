"""Driver parity, publication races and process-crash controls on disposable files."""
from contextlib import closing, contextmanager
from copy import deepcopy
import errno
import hashlib
import json
import multiprocessing as mp
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from core import storage
from core.document import MAX_BYTES, Fault, blank
from core.storage import Store, publish


EXTENSIONS = (".json", ".db")
EXIT_AT_WINDOW = 77
RACERS = 4
STEPS = 4


def wire(doc):
    return json.dumps(doc, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def checksum(doc):
    return hashlib.sha256(wire(doc)).hexdigest()


def without_dates(doc):
    # Ignore only the server-generated clock fields, never payload fields.
    value = deepcopy(doc)
    for row in value["revisions"] + value["locks"]:
        del row["created"]
    return wire(value)


def add(name, **fields):
    return dict(op="create", id=name, title=name, **fields)


def _race(path, number, barrier, sender):
    """Exercise the same files from fresh interpreters. No inherited store handles."""
    store = Store(path)
    token = f"worker-{number}"
    result = {}
    for label, action in (
        ("init", lambda: store.init(blank(token))),
        ("commit", lambda: store.commit([add(token)], 0)),
        ("publish", lambda: publish(path.parent / "export", token.encode())),
    ):
        barrier.wait(timeout=30)
        try:
            action()
            result[label] = "won"
        except Fault as exc:
            result[label] = exc.code
    barrier.wait(timeout=30)
    seen = store.read()
    result["initial"] = (seen["name"], tuple(seen["heads"]))
    barrier.wait(timeout=30)
    # Read/compare/write with explicit retry. Each ID is unique so lost updates
    # cannot hide behind two writers choosing the same title.
    revisions = []
    rejected = 0
    for step in range(STEPS):
        for _ in range(100):
            state = store.read()
            if len(state["heads"]) != state["generation"]:
                raise AssertionError("partial publication")
            try:
                receipt = store.commit([add(f"{token}-{step}")], state["generation"])
            except Fault as exc:
                if exc.code != "conflict":
                    raise
                rejected += 1
            else:
                revisions.append(receipt["generation"])
                break
        else:
            raise AssertionError("retry ceiling reached")
    result.update(commits=revisions, retries=rejected)
    sender.send(result)
    sender.close()


def race(path):
    ctx = mp.get_context("spawn")
    barrier = ctx.Barrier(RACERS)
    jobs = []
    try:
        for number in range(RACERS):
            reader, sender = ctx.Pipe(duplex=False)
            process = ctx.Process(target=_race, args=(path, number, barrier, sender))
            process.start()
            sender.close()
            jobs.append((process, reader))
        for process, _ in jobs:
            process.join(timeout=45)
            if process.exitcode != 0:
                raise AssertionError(f"worker exit {process.exitcode}")
        return [r.recv() for _, r in jobs]
    finally:
        for process, reader in jobs:
            if process.is_alive():
                process.kill()
                process.join()
            reader.close()
            process.close()


def _crash(path, window):
    """Exit without Python cleanup at a precise point in one real commit."""
    store = Store(path)
    if store.document:
        if window == "before":
            storage._replace = lambda *args: os._exit(EXIT_AT_WINDOW)
        else:
            storage._fsync_dir = lambda *args: os._exit(EXIT_AT_WINDOW)
    elif window == "before":
        save = Store._save

        def stop_after_save(*args):
            save(*args)
            os._exit(EXIT_AT_WINDOW)

        Store._save = staticmethod(stop_after_save)
    else:
        sql = Store._sql

        @contextmanager
        def stop_after_commit(self, write):
            with sql(self, write) as db:
                yield db
            if write:
                os._exit(EXIT_AT_WINDOW)

        Store._sql = stop_after_commit
    # Larger than the reference SQLite page cache. No forced-journal shortcut.
    store.commit([add("second", body="x" * (4 << 20), links=[{"to": "first"}]),
                  {"op": "lock", "name": "after"}], 1)


def crash(path, window):
    ctx = mp.get_context("spawn")
    job = ctx.Process(target=_crash, args=(path, window))
    job.start()
    try:
        job.join(timeout=30)
        if job.exitcode != EXIT_AT_WINDOW:
            raise AssertionError(f"crash point missed, exit {job.exitcode}")
    finally:
        if job.is_alive():
            job.kill()
            job.join()
        job.close()


class StorageTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory(prefix="lattice-storage-")
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)

    def empty(self, ext, stem="field ?#% 海"):
        if os.name == "nt":
            stem = stem.replace("?", "")
        store = Store(self.root / (stem + ext))
        store.init(blank("Alpha"))
        return store

    def assertWhole(self, store, expected):
        got = Store(store.path).read()
        self.assertEqual(checksum(got), checksum(expected))
        self.assertEqual(store.verify(), {
            "ok": True, "driver": store.driver, "sha256": checksum(expected),
            "generation": expected["generation"], "records": len(expected["heads"]),
            "revisions": len(expected["revisions"]), "locks": len(expected["locks"])})
        if store.document:
            self.assertEqual(store.path.read_bytes(), wire(expected))

    def assertViews(self, store, doc):
        objects, links = [], []
        for r in doc["revisions"]:
            if doc["heads"][r["id"]] != r["version"]:
                continue
            objects.append((r["id"], r["version"], r["title"], r["role"],
                            int(r["id"] not in doc["unsettled"])))
            for j, e in enumerate(r["links"]):
                target = e["to"]
                links.append((r["id"], r["version"], j, target, e["version"], e["type"],
                              int(e["propagate"]), doc["heads"][target],
                              int(e["version"] != doc["heads"][target]),
                              int(target in doc["unsettled"])))
        with closing(sqlite3.connect(store.path.as_uri() + "?mode=ro", uri=True)) as db:
            self.assertEqual(db.execute(
                "SELECT id,version,title,role,settled FROM objects ORDER BY id"
            ).fetchall(), sorted(objects))
            self.assertEqual(db.execute(
                "SELECT source,revision,ordinal,target,pin,relation,propagate,head,drift,"
                "no_canon FROM dependencies ORDER BY source,revision,ordinal"
            ).fetchall(), sorted(links))

    def test_cross_driver_history_locks_and_payloads(self):
        document, sql = (self.empty(ext) for ext in EXTENSIONS)
        payload = {"created": "user field", "é": [None, True, False, 0, -0.0, 0.125],
                   "é": "A\0B\n«引用»", "limits": [2**53-1, -(2**53-1), "9007199254740992"]}
        batches = [
            [add("p", kind="Protocol", rules={"use": ["record"], "avoid": ["guess"]}),
             add("a", payload=payload, components=[{"data": payload}],
                 links=[{"to": "p", "propagate": True}]),
             add("b", role="Catalyst", links=[{"to": "a"}, {"to": "a", "type": "cites"}]),
             {"op": "lock", "name": "first"}],
            [{"op": "revise", "id": "a", "title": "Changed"},
             {"op": "canon", "id": "a", "chosen": False}, {"op": "lock", "name": "open"}],
            [{"op": "canon", "id": "a", "chosen": True}, {"op": "repair", "id": "b"},
             {"op": "revise", "id": "a", "base": 1, "body": "fork"}],
            [{"op": "select", "id": "a", "version": 1}, {"op": "rename", "name": "Beta"}],
            [{"op": "revise", "id": "a", "links": [{"to": "b"}]},
             {"op": "reconcile", "ids": ["a", "b"]}, {"op": "lock", "name": "cycle"}],
        ]
        for generation, ops in enumerate(batches):
            values = []
            for store in (document, sql):
                previous = store.read()
                receipt = store.commit(ops, generation)
                current = store.read()
                self.assertEqual(receipt["generation"], generation + 1)
                self.assertEqual(receipt["sha256"], checksum(current))
                for key in ("locks", "revisions"):
                    self.assertEqual(wire(current[key][:len(previous[key])]), wire(previous[key]))
                self.assertEqual(wire(current["revisions"][1]["payload"]), wire(payload))
                self.assertWhole(store, current)
                values.append(without_dates(current))
            self.assertEqual(values[0], values[1])
            self.assertViews(sql, current)
        for source, ext in ((document, ".db"), (sql, ".json")):
            target = Store(self.root / ("import" + ext))
            target.init(source.read())
            self.assertWhole(target, source.read())

    def test_rejected_batches_never_publish_a_prefix(self):
        for ext in EXTENSIONS:
            store = self.empty(ext)
            store.commit([add("a")], 0)
            before = store.read()
            for op, expected, code in (
                (add("new"), 0, "conflict"), (add("a"), 1, "conflict"),
                (add("bad", links=[{"to": "missing"}]), 1, "missing"),
                (add("bad", links=[{"to": "a", "version": 7}]), 1, "missing"),
                (add("bad", payload=float("nan")), 1, "invalid"),
                (add("bad", body="x" * MAX_BYTES), 1, "invalid"),
            ):
                with self.subTest(ext=ext, expected=expected, code=code):
                    with self.assertRaises(Fault) as caught:
                        store.commit([add("prefix"), op], expected)
                    self.assertEqual(caught.exception.code, code)
                    self.assertWhole(store, before)
            store.commit([add("next")], 1)
            self.assertEqual(store.read()["heads"], {"a": 1, "next": 1})

    def test_unreadable_existing_document_not_overwritten(self):
        store = self.empty(".json")
        for data in (b'{"format":', b'{"a":0,"a":1}', b'\xff', wire(blank("ok")) + b" " * MAX_BYTES):
            store.path.write_bytes(data)
            with self.assertRaises(Fault):
                store.commit([add("a")], 0)
            self.assertEqual(checksum_bytes(store.path), hashlib.sha256(data).digest())

    def test_exclusive_publication_and_guard(self):
        for ext in EXTENSIONS:
            store = self.empty(ext)
            before = checksum_bytes(store.path)
            with self.assertRaises(Fault):
                store.init(blank("Replacement"))
            with self.assertRaises(Fault):
                publish(store.path, b"new")
            alias = self.root / ("alias" + ext)
            try:
                alias.symlink_to(store.path)
            except OSError as exc:
                if getattr(exc, "winerror", None) == 1314:
                    self.skipTest("Creating symlinks requires Windows developer mode or privilege")
                raise
            with self.assertRaises(Fault):
                Store(alias).commit([add("other")], 0)
            self.assertEqual(checksum_bytes(store.path), before)
            self.assertWhole(store, blank("Alpha"))

    def test_sql_schema_projection_and_authority_drift(self):
        for i, statement in enumerate((
            "DROP VIEW dependencies",
            "CREATE VIEW sqliteX AS SELECT 1",
            "UPDATE links SET relation='changed'",
            "UPDATE revisions SET title='changed'",
            "UPDATE workspace SET name='changed'",
        )):
            with self.subTest(statement=statement):
                store = self.empty(".db", f"case{i}")
                store.commit([add("a"), add("b", links=[{"to": "a"}])], 0)
                store.verify()
                with closing(sqlite3.connect(store.path)) as db, db:
                    db.execute(statement)
                with self.assertRaises(Fault) as caught:
                    store.verify()
                self.assertEqual(caught.exception.code, "damaged")

    def test_prepublication_write_failures(self):
        for ext in EXTENSIONS:
            store = self.empty(ext)
            before = store.read()
            fail = OSError(errno.ENOSPC, "test failure before publish")
            if store.document:
                hook = patch.object(storage.os, "fsync", side_effect=fail)
            else:
                original = Store._save

                def after_inserts(*args, original=original, fail=fail):
                    original(*args)
                    raise fail

                hook = patch.object(Store, "_save", staticmethod(after_inserts))
            with hook, self.assertRaises(OSError):
                store.commit([add("a"), {"op": "lock", "name": "should abort"}], 0)
            self.assertWhole(store, before)
            self.assertEqual(list(self.root.glob(".lattice-*")), [])
            store.commit([add("retry")], 0)
            self.assertEqual(store.read()["heads"], {"retry": 1})

    def test_directory_sync_error_requires_readback(self):
        store = self.empty(".json")
        with patch.object(storage, "_fsync_dir", side_effect=OSError(errno.EIO, "sync failed")):
            with self.assertRaises(OSError):
                store.commit([add("a")], 0)
        # Replacement already happened. A caller cannot infer rollback from the error.
        self.assertEqual(store.read()["heads"], {"a": 1})
        with self.assertRaises(Fault) as caught:
            store.commit([add("a")], 0)
        self.assertEqual(caught.exception.code, "conflict")

    def test_four_process_publication_and_compare_write(self):
        for ext in EXTENSIONS:
            with self.subTest(ext=ext):
                path = self.root / ext[1:] / ("race" + ext)
                path.parent.mkdir()
                workers = race(path)
                winners = {}
                for action in ("init", "commit", "publish"):
                    states = [w[action] for w in workers]
                    self.assertCountEqual(states, ["won"] + (RACERS-1)*["conflict"])
                    winners[action] = f"worker-{states.index('won')}"
                for worker in workers:
                    self.assertEqual(worker["initial"], (winners["init"], (winners["commit"],)))
                self.assertEqual((path.parent / "export").read_text(), winners["publish"])
                n = 1 + RACERS*STEPS
                self.assertEqual(sorted(g for w in workers for g in w["commits"]), list(range(2, n+1)))
                store = Store(path)
                doc = store.read()
                self.assertEqual(doc["generation"], n)
                self.assertEqual(set(doc["heads"]), {winners["commit"]} |
                                 {f"worker-{i}-{j}" for i in range(RACERS) for j in range(STEPS)})
                self.assertWhole(store, doc)

    def test_process_exit_before_and_after_publication(self):
        for ext in EXTENSIONS:
            for window in ("before", "after"):
                with self.subTest(ext=ext, window=window):
                    store = self.empty(ext, window)
                    store.commit([add("first")], 0)
                    before = store.read()
                    crash(store.path, window)
                    if not store.document and window == "before":
                        journal = Path(str(store.path) + "-journal")
                        self.assertTrue(journal.exists() and journal.stat().st_size > 512)
                        with journal.open("rb") as f:
                            if f.read(8) != bytes.fromhex("d9 d5 05 f9 20 a1 63 d7"):
                                self.skipTest("Hot-journal spill not observed with this SQLite configuration")
                    if window == "before":
                        self.assertWhole(store, before)
                        store.commit([add("retry")], 1)
                        self.assertEqual(store.read()["heads"], {"first": 1, "retry": 1})
                    else:
                        current = store.read()
                        self.assertEqual(current["generation"], 2)
                        self.assertEqual(current["heads"], {"first": 1, "second": 1})
                        self.assertEqual(current["locks"][0]["heads"], current["heads"])
                        self.assertEqual(current["revisions"][0], before["revisions"][0])
                        self.assertTrue(current["revisions"][1]["body"] == "x" * (4 << 20))
                        self.assertWhole(store, current)
                        with self.assertRaises(Fault) as caught:
                            store.commit([add("retry")], 1)
                        self.assertEqual(caught.exception.code, "conflict")


def checksum_bytes(path):
    return hashlib.sha256(path.read_bytes()).digest()


if __name__ == "__main__":
    unittest.main()
