"""Local adverse controls for the workbench host. No remote service is required."""
from base64 import b64encode
from contextlib import closing
from hashlib import sha256
from http.client import HTTPConnection
import json
from pathlib import Path
import re
import sqlite3
from tempfile import TemporaryDirectory
from threading import Thread
from unittest import TestCase
from unittest.mock import patch

from adapters.mongo.__main__ import Parser
from core import storage
from core.document import Fault, blank, digest
from core.mcp_stdio import Server
from core.storage import Store
from core.web import Library, Local, Workspace
from demo import build
from test.test_ports import HELLO, READY, create, request, tool, wire


class HostReliability(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def store(self, name="main.json"):
        target = Store(self.root / name)
        target.init(blank(name))
        return target

    def test_tour_script_policy(self):
        # Hash the bytes between the actual tags including boundary newlines.
        with patch.object(build, "capture", return_value={}):
            html = build.build()
            body, = re.findall(r"<script>(.*?)</script>", html, re.S)
            token = b64encode(sha256(body.encode()).digest()).decode()
            self.assertIn("script-src 'sha256-" + token + "'", html.partition("</head>")[0][:1024])
            with patch.object(build, "script", return_value="/* </ScRiPt> */"), self.assertRaises(Fault):
                build.build()

    def test_mcp_binds_observed_snapshot_before_commit(self):
        for suffix in (".json", ".sqlite"):
            with self.subTest(driver=suffix):
                store = self.store("live" + suffix)
                other = self.store("restore" + suffix)
                server = Server(store, writable=True)
                server.handle(HELLO)
                server.handle(READY)
                observed = server.handle(tool(1, "summary"))["result"]["structuredContent"]["value"]
                self.assertEqual(observed["snapshot"], digest(store.read()))
                schema = next(t for t in server.tools if t["name"] == "lattice_apply")["inputSchema"]
                self.assertIn("snapshot", schema["properties"])
                self.assertNotIn("snapshot", schema["required"])
                update = dict(expected=0, changes=[create("note")])
                before = other.read()
                commit = store.commit

                def replace(*args, **kwargs):
                    other.path.replace(store.path)
                    return commit(*args, **kwargs)

                with patch.object(store, "commit", side_effect=replace):
                    stale = server.handle(tool(2, "apply", snapshot=observed["snapshot"], **update))["result"]
                self.assertTrue(stale["isError"])
                detail = json.loads(stale["content"][0]["text"])
                self.assertEqual((detail["code"], detail["field"]), ("conflict", "snapshot"))
                for invalid in (None, False, 3, "0"*63, "G"*64, "a"*64+"\n"):
                    bad = server.handle(tool(3, "apply", snapshot=invalid, **update))["result"]
                    self.assertTrue(bad["isError"])
                    self.assertEqual(json.loads(bad["content"][0]["text"])["code"], "invalid")
                self.assertEqual(store.read(), before)
                read = request(4, "resources/read", uri="lattice://workspace/summary")
                current = json.loads(server.handle(read)["result"]["contents"][0]["text"])
                ok = server.handle(tool(5, "apply", snapshot=current["snapshot"], **update))["result"]
                self.assertEqual(ok["structuredContent"]["value"]["sha256"], digest(store.read()))
                legacy = server.handle(tool(6, "apply", expected=1, changes=[create("second")]))["result"]
                self.assertFalse(legacy["isError"])

    def test_listing_preserves_residents_and_reuses_validated_metadata(self):
        library = Library(self.store())
        keys = [library.create(blank(str(i)), "sqlite" if i % 2 else "document")["key"]
                for i in range(7)]
        active = {key: library.get(key) for key in ["main", *keys[:3]]}
        for ws in active.values():
            ws.handle({"action": "state"})
        with patch("core.storage.validate", wraps=storage.validate) as validate:
            first = library.list()
            self.assertEqual(validate.call_count, 4)
        self.assertEqual(len(first), 8)
        self.assertTrue(all(library.get(key) is ws for key, ws in active.items()))
        with patch("core.storage.validate", side_effect=AssertionError("cold validation")):
            self.assertEqual(library.list(), first)
        # Same-generation replacement and damaged JSON must invalidate menu text.
        target = library.folder / (keys[-1] + ".json")
        self.store("updated.json").path.replace(target)
        def item():
            return next(row for row in library.list() if row["key"] == keys[-1])
        self.assertEqual(item()["name"], "updated.json")
        target.write_bytes(b"{")
        self.assertTrue(item()["disabled"])

    def test_menu_and_open_agree_when_a_second_driver_appears(self):
        library = Library(self.store())
        key = library.create(blank("Document"), "document")["key"]
        original = library.get(key)
        self.assertEqual(original.current()["name"], "Document")
        sibling = Store(library.folder / (key + ".sqlite"))
        sibling.init(blank("SQL"))
        self.assertEqual(library.list()[1]["name"], "SQL")
        self.assertEqual(library.get(key).current()["name"], "SQL")
        sibling.path.unlink()
        self.assertEqual(library.list()[1]["name"], "Document")
        self.assertIs(library.get(key), original)

    def test_listing_observes_uncheckpointed_wal(self):
        store = self.store("main.sqlite")
        library = Library(store)
        with closing(sqlite3.connect(store.path)) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("BEGIN")
            db.execute("SELECT generation FROM workspace").fetchone()
            self.assertEqual(library.list()[0]["records"], 0)
            store.commit([create("note")], 0)
            self.assertEqual(library.list()[0]["records"], 1)

    def test_menu_rechecks_sql_key_even_if_stat_matches(self):
        store = self.store("main.sqlite")
        library = Library(store)
        with patch("core.web.fingerprint", return_value=(1, 2, 3, 4)):
            self.assertEqual(library.list()[0]["name"], "main.sqlite")
            restored = self.store("restored.sqlite")
            restored.path.replace(store.path)
            self.assertEqual(library.list()[0]["name"], "restored.sqlite")
            with closing(sqlite3.connect(store.path)) as db, db:
                db.execute("DELETE FROM workspace")
            self.assertTrue(library.list()[0]["disabled"])

    def test_json_final_component_checked_at_open(self):
        store, other = self.store(), self.store("replacement.json")
        guard = store._guard

        def replace():
            guard()
            store.path.unlink()
            try:
                store.path.symlink_to(other.path)
            except OSError as exc:
                if getattr(exc, "winerror", None) == 1314:
                    self.skipTest("Creating symlinks requires Windows developer mode or privilege")
                raise

        with patch.object(store, "_guard", side_effect=replace), self.assertRaises(Fault):
            store.read()

    def test_sql_companions_checked_before_connection(self):
        store = self.store("main.sqlite")
        for suffix in ("-wal", "-shm", "-journal"):
            with self.subTest(suffix=suffix):
                path = Path(str(store.path) + suffix)
                try:
                    path.symlink_to(self.root / "absent")
                except OSError as exc:
                    if getattr(exc, "winerror", None) == 1314:
                        self.skipTest("Creating symlinks requires Windows developer mode or privilege")
                    raise
                with patch("core.storage.sqlite3.connect", side_effect=AssertionError("opened SQL")):
                    for action in (store.read, store.verify, lambda: store.sqlite_snapshot(None),
                                   lambda: store.commit([create("note")], 0)):
                        with self.assertRaises(Fault):
                            action()
                path.unlink()

    def test_sql_publication_refuses_orphan_companions(self):
        store = Store(self.root / "fresh.sqlite")
        old = Path(str(store.path) + "-journal")
        old.write_bytes(b"orphan")
        with self.assertRaises(Fault) as caught:
            store.init(blank("New"))
        self.assertEqual(caught.exception.code, "conflict")
        self.assertFalse(store.path.exists())
        self.assertEqual(old.read_bytes(), b"orphan")
        self.assertEqual(list(self.root.glob(".lattice-*")), [])

    def test_parser_enforces_no_abbreviation(self):
        parser = Parser(allow_abbrev=True)
        parser.add_argument("--archive")
        with self.assertRaises(Fault):
            parser.parse_args(["--arch", "a"])

    def test_post_unexpected_error_and_recovery(self):
        with Local(self.store(), 0) as server:
            thread = Thread(target=server.serve_forever, args=(.02,))
            thread.start()
            def post():
                headers = {"Origin": "http://" + server.host, "X-Lattice": server.token,
                           "Content-Type": "application/json"}
                with closing(HTTPConnection(server.host, timeout=5)) as client:
                    client.request("POST", "/api", wire(dict(action="generation")), headers)
                    response = client.getresponse()
                    return response.status, json.loads(response.read())
            try:
                with patch.object(server.library, "task", side_effect=KeyError("private detail")):
                    status, body = post()
                self.assertEqual(status, 500)
                self.assertIn("message", body)
                self.assertNotIn("private detail", str(body))
                self.assertEqual(post(), (200, {"generation": 0}))
            finally:
                server.shutdown()
                thread.join()

    def test_bad_editor_data_leaves_draft_reusable(self):
        store = self.store()
        workspace = Workspace(store)
        request_body = dict(action="apply", expected=0, changes=[create("x", components=[])],
                            jsonFields={"facts": '{"rating":1.0}'}, worldSpan=[3, 1])
        draft = wire(request_body)
        with self.assertRaises(Fault):
            workspace.handle(request_body)
        self.assertEqual(wire(request_body), draft)
        workspace.handle(dict(request_body, worldSpan=[1, 3]))
        self.assertEqual(wire(request_body), draft)
        self.assertIs(type(store.read()["revisions"][0]["facts"]["rating"]), float)

    def test_optional_editor_and_hidden_page_types(self):
        store = self.store()
        store.commit([create("card")], 0)
        workspace = Workspace(store)
        for request_body in (dict(action="editor", forwarding=1),
                             dict(action="panel", pages={"history": False})):
            with self.subTest(request_body=request_body), self.assertRaises(Fault):
                workspace.handle(dict(request_body, id="card"))
