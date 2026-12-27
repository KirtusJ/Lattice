"""Exercise the installed request boundary on disposable loopback databases."""
from contextlib import contextmanager
import http.client
from pathlib import Path
import socket
import tempfile
import threading
import unittest
import sys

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


def post(server, body, *, path='/api', short=False, timeout=6):
    client = http.client.HTTPConnection(server.host, timeout=timeout)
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

    @unittest.skipIf(sys.platform == "win32", "POSIX directory sync")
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
            excerpt = dict(action="timeDetail", expected=1, version=1, key="root", id="surface",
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


def get(server, path):
    client = http.client.HTTPConnection(server.host, timeout=6)
    try:
        client.request("GET", path)
        result = client.getresponse()
        return result.status, result.read()
    finally:
        client.close()


class Operator(unittest.TestCase):
    def test_startup_reuses_validated_opening(self):
        from unittest.mock import patch
        with patch.object(Store, "_load", wraps=Store._load) as load:
            with running(regions_only=True) as (server, store):
                self.assertEqual(load.call_count, 1)
                self.assertEqual(post(server, {"action": "region"})[0], 200)
                self.assertEqual(load.call_count, 1)
                store.commit([{"op": "rename", "name": "Edited"}], 0)
                self.assertIn(b'"name":"Edited"', post(server, {"action": "region"})[1])

    def test_reader_scope(self):
        from core.document import loads
        with running(regions_only=True) as (server, store):
            store.commit([{"op": "create", "title": "Top", "id": "head"},
                          {"op": "create", "title": "Deep", "id": "leaf",
                           "components": [{"type": "lattice/section/v1", "path": ["Sea"]}]}], 0)
            before = store.read()
            status, shell = get(server, "/")
            self.assertEqual(status, 200)
            self.assertIn(b'content="regions-only"', shell)
            self.assertEqual(get(server, "/regions"), (status, shell))
            self.assertEqual(get(server, "/app.js")[0], 404)
            status, data = post(server, {"action": "region"})
            self.assertEqual(status, 200)
            root = loads(data)
            child = {"action": "region", "snapshot": root["snapshot"], "key": root["groups"][0]["key"]}
            status, data = post(server, child)
            self.assertEqual(status, 200, data)
            excluded = [dict(action=op) for op in ("state", "export", "new", "command", "spaces", "field")]
            excluded.append(dict(action="apply", snapshot=root["snapshot"], expected=1,
                                 changes=[{"op": "rename", "name": "Changed"}]))
            excluded.append(dict(child, space="aaaaaaaaaaaaaaaa"))
            detail = dict(action="timeDetail", snapshot=root["snapshot"], expected=1, version=1, id="leaf")
            for op in [*excluded, detail]:
                self.assertEqual(post(server, op)[0], 403)
            for route in ("/import/document", "/import/sqlite", "/report", "/check-packet"):
                self.assertEqual(post(server, before, path=route)[0], 403)
            excerpt = dict(detail, regionExcerpt=True, key=child["key"])
            self.assertEqual(post(server, excerpt)[0], 200)
            for bad in ({"key": "root"}, {"version": True}, {"id": "head"}, {"version": None}):
                self.assertEqual(post(server, {**excerpt, **bad})[0], 400)
            self.assertEqual(post(server, {"action": "region", "key": "a"*8200})[0], 400)
            self.assertEqual(before, store.read())
            self.assertFalse(server.library.folder.exists())

    def test_overload_recovers(self):
        with running(workers=1) as (server, store):
            self.assertTrue(server.workers.acquire(timeout=1))
            try:
                self.assertEqual(get(server, "/")[0], 503)
            finally:
                server.workers.release()
            self.assertEqual(get(server, "/")[0], 200)

    def test_real_cli(self):
        import json
        import subprocess
        import signal
        import time
        executable = str(Path(__file__).resolve().parents[1] / "lattice")
        with tempfile.TemporaryDirectory() as root:
            db = Path(root) / "operator.sqlite"
            cmd = [sys.executable, executable, "--db", str(db)]
            serve = [*cmd, "serve", "--announce", "--port", "0", "--workers", "2"]
            for extra in (["--regions-only"], ["--workers", "13"], ["--workers", "0"]):
                proc = subprocess.run(serve+extra, capture_output=True, timeout=5)
                self.assertEqual(proc.returncode, 2, proc.stderr)
                self.assertFalse(db.exists())
            store = Store(db)
            store.init(blank("Reader"))
            store.commit([{"op": "create", "id": "test", "title": "Child",
                           "components": [{"type": "lattice/section/v1", "path": ["Nested"]}]}], 0)
            frame = json.loads(subprocess.check_output(cmd+["regions"], timeout=5))
            key = frame["groups"][0]["key"]
            walk = cmd + ["regions", key]
            self.assertEqual(subprocess.run(walk, capture_output=True, timeout=5).returncode, 2)
            walk += ["--snapshot", frame["snapshot"]]
            selected = subprocess.check_output(walk, timeout=5)
            self.assertEqual(json.loads(selected)["nodes"][0]["id"], "test")
            locate = cmd+["regions", "--locate", "test", "--snapshot", frame["snapshot"]]
            self.assertEqual(subprocess.check_output(locate, timeout=5), selected)
            for invalid in (["--locate", "other"], ["--locate", "test", "root"]):
                self.assertEqual(subprocess.run(cmd+["regions", *invalid], capture_output=True,
                                                timeout=5).returncode, 2)
            store.commit([{"op": "rename", "name": "Replaced"}], 1)
            self.assertEqual(subprocess.run(walk, capture_output=True, timeout=5).returncode, 3)
            self.assertEqual(subprocess.run(locate, capture_output=True, timeout=5).returncode, 3)
            if sys.platform != "win32":
                self.check_signals(serve, signal, time)

    def check_signals(self, serve, signal, time):
        import subprocess
        import json
        for sig in (signal.SIGTERM, signal.SIGINT):
            with subprocess.Popen(serve+["--regions-only"], stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE) as proc:
                try:
                    import select
                    self.assertTrue(select.select([proc.stdout], [], [], 5)[0])
                    ready = json.loads(proc.stdout.readline())
                    self.assertEqual(set(ready), {"mode", "url", "version", "workers"})
                    self.assertEqual((ready["workers"], ready["mode"]), (2, "regions-only"))
                    self.assertRegex(ready["url"], r"^http://127\.0\.0\.1:[0-9]+/regions$")
                    host = ready["url"].split("/")[2]
                    # Keep an accepted request mid-header. Stop intake,
                    # then finish that request and require the full shell.
                    with socket.create_connection(("127.0.0.1", int(host.split(":")[1])), 4) as client:
                        client.sendall(f"GET /regions HTTP/1.0\r\nHost: {host}\r\n".encode())
                        # A response on a second connection witnesses the accept loop advancing.
                        barrier = http.client.HTTPConnection(host, timeout=4)
                        barrier.request("GET", "/mark.svg")
                        self.assertEqual(barrier.getresponse().status, 200)
                        barrier.close()
                        proc.send_signal(sig)
                        time.sleep(.35)
                        self.assertIsNone(proc.poll())
                        client.sendall(b"\r\n")
                        with http.client.HTTPResponse(client) as response:
                            response.begin()
                            self.assertEqual(response.status, 200)
                            self.assertIn(b"</html>", response.read())
                    self.assertEqual(proc.wait(timeout=4), 0)
                    self.assertEqual(proc.stderr.read(), b"")
                finally:
                    if proc.poll() is None:
                        proc.kill()
