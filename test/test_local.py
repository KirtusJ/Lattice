"""Loopback service checks. Use a handler in memory for header contracts."""
from email.message import Message
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from core.document import blank
from core.storage import Store
from core.web import Handler, Library, Local
from backend.qa.identity import bodies


class LocalTests(TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.db = Store(Path(root.name) / "local.sqlite")
        self.db.init(blank("Default"))

    def test_filenames_with_same_workspace_key(self):
        library = Library(self.db)
        library.folder.mkdir()
        for suffix in [".sqlite", ".json"]:
            Store(library.folder / ("abc1234567890abc" + suffix)).init(blank(suffix[1:]))
        self.assertEqual([item["name"] for item in library.list()], ["Default", "sqlite"])

    def request(self, extra, *, readers=None):
        handler = object.__new__(Handler)
        handler.server = SimpleNamespace(host="local", token="t", library=Mock())
        handler.server.library.task.return_value = {}
        handler.headers = Message()
        for name, value in (("Host","local"), ("Origin","http://local"),
                            ("X-Lattice","t"), ("Content-Type","application/json"), *extra):
            handler.headers[name] = value
        handler.path = "/api"
        if readers:
            handler.path = "/check-packet"
            handler.server.readers = readers
        handler.rfile = BytesIO(b"{}")
        handler.reply = Mock()
        handler.do_POST()
        return handler.reply.call_args.kwargs.get("status", 200), handler.rfile.tell()

    def test_framing_checks_before_body_read(self):
        one = ("Content-Length", "2")
        self.assertEqual(self.request([one]), (200, 2))
        for extra in ([], [one, one], [one, ("Transfer-Encoding", "identity")],
                      [("Content-Length", "٢")], [("Content-Length","2,2")]):
            with self.subTest(extra=extra):
                self.assertEqual(self.request(extra), (400, 0))
        for name in ("X-Lattice","Origin","Host","Content-Type"):
            self.assertEqual(self.request([one, (name, "x")]), (403, 0))

    def test_worker_capacity_returns_after_failures(self):
        with Local(self.db, 0) as server:
            slots = server.workers
            for _ in range(12):
                self.assertTrue(slots.acquire(blocking=False))
            self.assertFalse(slots.acquire(blocking=False))
            sock = Mock()
            server.process_request(sock, ("local",0))
            self.assertIn(b"503", sock.sendall.call_args.args[0])
            slots.release()
            with patch("socketserver.ThreadingMixIn.process_request", side_effect=RuntimeError("launch")):
                with self.assertRaises(RuntimeError):
                    server.process_request(sock, ("local",0))
            self.assertTrue(slots.acquire(blocking=False))
            with patch("socketserver.ThreadingMixIn.process_request_thread", side_effect=RuntimeError("failed")):
                with self.assertRaises(RuntimeError):
                    server.process_request_thread(sock, ("local",0))
            self.assertTrue(slots.acquire(blocking=False))

    def test_packet_capacity_bound_before_parsing(self):
        with Local(self.db, 0) as server:
            readers = server.readers
            for _ in range(2):
                self.assertTrue(readers.acquire(blocking=False))
            one = [("Content-Length", "2")]
            self.assertEqual(self.request(one, readers=readers), (503, 0))
            readers.release()
            self.assertEqual(self.request(one, readers=readers), (400, 2))
            self.assertTrue(readers.acquire(blocking=False))

    def test_identity_bytes_need_symbol(self):
        path = self.db.path.with_suffix(".s")
        path.write_text(".text\n.byte 0\n")
        with self.assertRaises(ValueError):
            list(bodies(path))
