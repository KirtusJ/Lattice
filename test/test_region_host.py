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


class FrameWire(unittest.TestCase):
    def test_selection_and_replacement(self):
        from core.document import digest, loads

        with running() as (server, store):
            ops = [dict(op="create", id="hidden", title="Submerged", components=[
                {"type": "lattice/section/v1", "path": ["Deep"]}]),
                   dict(op="create", id="surface", title="Shown", components=[
                       {"type": "lattice/section/v1", "path": []}], links=[{"to": "hidden", "type": "uses"}]),
                   dict(op="lock", name="First")]
            store.commit(ops, 0)
            request = {"action": "region"}
            status, data = post(server, request)
            self.assertEqual(status, 200, data)
            self.assertNotIn(b"hidden", data)
            self.assertNotIn(b"Submerged", data)
            root = loads(data)
            self.assertEqual(root['snapshot'], digest(store.read()))
            self.assertEqual(root['omitted'], 1)
            self.assertEqual(root['edges'], [])
            child = dict(request, key=root["groups"][0]["key"])
            self.assertEqual(post(server, child)[0], 400)
            child["snapshot"] = root["snapshot"]
            self.assertEqual(post(server, dict(child, lock="First"))[0], 400)
            self.assertEqual(post(server, dict(child, extra=True))[0], 400)
            self.assertEqual(loads(post(server, child)[1])["nodes"][0]["id"], "hidden")
            excerpt = dict(action="timeDetail", expected=1, version=1, id="surface",
                           snapshot=root["snapshot"], regionExcerpt=True)
            status, data = post(server, excerpt)
            self.assertEqual(status, 200, data)
            self.assertEqual(set(loads(data)), {"count", "body", "long"})
            self.assertNotIn(b"hidden", data)
            other = Store(store.path.with_name("other.sqlite"))
            other.init(blank("Other"))
            other.commit(ops, 0)
            other.path.replace(store.path)
            for stale in (child, excerpt):
                self.assertEqual(post(server, stale)[0], 409)
            self.assertEqual(loads(post(server, request)[1])["name"], "Other")

    def test_simultaneous_open(self):
        from concurrent.futures import ThreadPoolExecutor
        from unittest.mock import patch
        import time
        from core.regions import Regions

        with running() as (server, store):
            start = threading.Barrier(6)
            from functools import lru_cache
            original = server.library._open

            def delayed(key):
                time.sleep(.02)
                return original(key)

            def read(_):
                start.wait(4)
                return post(server, {"action": "region"})

            with patch.object(server.library, "_cached", lru_cache(maxsize=4)(delayed)), \
                    patch("core.regions.Regions", wraps=Regions) as build, ThreadPoolExecutor(6) as pool:
                responses = list(pool.map(read, range(6)))
            self.assertEqual(build.call_count, 1)
            self.assertEqual(len(set(responses)), 1)
            self.assertEqual(responses[0][0], 200)
