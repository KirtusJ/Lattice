"""Exercise the installed request boundary on disposable loopback databases."""
from contextlib import contextmanager
import http.client
from pathlib import Path
import socket
import tempfile
import threading
import unittest

from core.document import blank, encoded
from core.storage import Store
from core.web import Local


@contextmanager
def running(**options):
    with tempfile.TemporaryDirectory() as root:
        store = Store(Path(root) / 'test.sqlite')
        store.init(blank('Test'))
        with Local(store, 0, **options) as server:
            worker = threading.Thread(target=server.serve_forever, args=(.02,))
            worker.start()
            try:
                yield server, store
            finally:
                server.shutdown()
                worker.join(4)
                assert not worker.is_alive()


def post(server, body, *, path='/api', short=False):
    client = http.client.HTTPConnection(server.host, timeout=6)
    try:
        data = encoded(body)
        headers = {'Origin': 'http://' + server.host, 'X-Lattice': server.token,
                   'Content-Type': 'application/json', 'Content-Length': str(len(data) + int(short))}
        client.request('POST', path, data, headers)
        if short:
            client.sock.shutdown(socket.SHUT_WR)
        result = client.getresponse()
        return result.status, result.read()
    finally:
        client.close()


class Requests(unittest.TestCase):
    def test_cancelled_upload(self):
        with running() as (server, store):
            status, _ = post(server, blank('Cancelled'), path='/import/document', short=True)
            self.assertFalse(server.library.folder.exists(), 'Incomplete transfer published')
            self.assertEqual(status, 400)


class Publication(unittest.TestCase):
    def test_closed_before_cleanup(self):
        from unittest.mock import patch
        from core import storage
        from core.document import Fault

        with tempfile.TemporaryDirectory() as root:
            target = Path(root) / "result"
            target.write_bytes(b"kept")
            f = storage._new_file(target)
            unlink = Path.unlink

            def checked(path, **kwargs):
                self.assertTrue(f.closed, "Temp file still open")
                return unlink(path, **kwargs)

            with patch.object(storage, "_new_file", return_value=f), patch.object(Path, "unlink", checked):
                with self.assertRaisesRegex(Fault, "Destination exists"):
                    storage.publish(target, b"replacement")
            self.assertEqual(target.read_bytes(), b"kept")
            self.assertFalse(Path(f.name).exists())

    def test_unsupported_directory_sync(self):
        from unittest.mock import patch
        from core import storage
        from core.document import Fault
        with tempfile.TemporaryDirectory() as root, patch.object(storage.os, "O_DIRECTORY", None, create=True):
            for ext in ("json", "sqlite"):
                target = Path(root) / ("entry." + ext)
                with self.assertRaisesRegex(Fault, "directory sync"):
                    Store(target).init(blank("Untouched"))
            self.assertEqual(list(Path(root).iterdir()), [])
