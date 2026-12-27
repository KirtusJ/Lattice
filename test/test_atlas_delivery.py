"""Local delivery of the same metric snapshot by CLI, offline file and host."""
from base64 import b64decode
from contextlib import closing, contextmanager
from html.parser import HTMLParser
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

from core.document import encoded, loads
from core.storage import Store
from core.web import Local
from test.test_region_host import post


ROOT = Path(__file__).resolve().parents[1]


class Embedded(HTMLParser):
    def __init__(self):
        super().__init__()
        self.packets = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == 'meta' and values.get('name') == 'atlas-packet':
            self.packets.append(b64decode(values['content'], validate=True))


@contextmanager
def serve(store, **opts):
    with Local(store, 0, **opts) as server:
        worker = Thread(target=server.serve_forever, args=(.02,))
        worker.start()
        try:
            yield server
        finally:
            server.shutdown()
            worker.join(4)
            assert not worker.is_alive()


class Delivery(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.store = Store(self.root / "catalogue.json")
        self.doc = loads((ROOT / "examples/Local-Group.json").read_bytes())
        self.store.init(self.doc)

    def cli(self, *args, status=0):
        p = subprocess.run([sys.executable, ROOT / "lattice", "--db", self.store.path, "atlas", *args],
                           capture_output=True, timeout=15, env=dict(os.environ, PYTHONUTF8="1"))
        self.assertEqual(p.returncode, status, p.stderr)
        self.assertFalse(p.stdout if status else p.stderr)
        return json.loads(p.stderr if status else p.stdout)

    def test_saved_selection_and_published_receipt(self):
        name = self.doc["locks"][0]["name"]
        data = self.cli("--lock", name)
        self.assertEqual(data["lock"], name)
        self.assertEqual(data["snapshot"], self.store.verify()["sha256"])
        destination = self.root / "Repère.html"
        receipt = self.cli("--lock", name, "--output", destination)
        self.assertEqual(receipt["snapshot"], data["snapshot"])
        self.assertEqual(receipt["points"], len(data["points"]))
        self.assertEqual(receipt["lock"], name)
        self.assertEqual(receipt["path"], str(destination))
        raw = destination.read_bytes()
        page = Embedded()
        page.feed(raw.decode("utf-8"))
        page.close()
        self.assertEqual(page.packets, [encoded(data)])
        self.assertEqual(self.cli("--output", destination, status=3)["code"], "conflict")
        self.assertEqual(destination.read_bytes(), raw)
        if os.name == "posix":
            path = os.fsencode(self.root) + b"/invalid-\xff.html"
            self.assertEqual(self.cli("--output", path, status=2)["field"], "path")
            self.assertFalse(os.path.exists(path))

    def test_loopback_matches_cli_and_rejects_old_opening(self):
        data = self.cli()
        request = dict(action="atlas", snapshot=data["snapshot"])
        with serve(self.store) as server:
            code, body = post(server, request)
            self.assertEqual(code, 200)
            self.assertEqual(body, encoded(data))
            self.assertEqual(post(server, {"action": "atlas"})[0], 400)
            # Replace a different file at the same generation.
            other = Store(self.root / "other.json")
            other.init(dict(self.doc, name="Replacement"))
            other.path.replace(self.store.path)
            self.assertEqual(post(server, request)[0], 409)
            fresh = self.cli()
            self.assertNotEqual(fresh["snapshot"], data["snapshot"])
            self.assertEqual(post(server, dict(request, snapshot=fresh["snapshot"])), (200, encoded(fresh)))

    def test_restricted_server_withholds_atlas(self):
        with serve(self.store, regions_only=True) as server:
            with closing(HTTPConnection(server.host, timeout=6)) as client:
                client.request("GET", "/atlas")
                with client.getresponse() as response:
                    self.assertEqual(response.status, 404)
                    response.read()
            snapshot = self.store.verify()["sha256"]
            self.assertEqual(post(server, dict(action="atlas", snapshot=snapshot))[0], 403)
