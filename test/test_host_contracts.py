"""Loopback, layout-cache and portable-reader controls for alpha.2 review."""
from contextlib import closing
from html.parser import HTMLParser
from http.client import HTTPConnection
import json
import os
from pathlib import Path
from struct import unpack
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from core import field
from core.document import blank, encoded
from core.storage import Store
from core.web import Local
from demo import build


class HostContracts(unittest.TestCase):
    def test_generation_is_a_json_integer(self):
        with TemporaryDirectory() as root:
            store = Store(Path(root) / "test.json")
            store.init(blank("Harbor"))
            with Local(store, 0) as server:
                worker = Thread(target=server.serve_forever, args=(0.02,))
                worker.start()
                try:
                    self.check_generation(server, store)
                finally:
                    server.shutdown()
                    worker.join()

    def check_generation(self, server, store):
        headers = {"Origin": "http://" + server.host, "X-Lattice": server.token,
                   "Content-Type": "application/json"}

        def call(action, expected):
            msg = dict(action=action, id="a", ids=["a"], version=1, expected=expected)
            with closing(HTTPConnection(server.host, timeout=8)) as conn:
                conn.request("POST", "/api", encoded(msg), headers)
                r = conn.getresponse()
                return r.status, json.loads(r.read())

        self.assertEqual(call("timeIndex", 0)[0], 200)
        with self.subTest(generation=0):
            self.assertEqual(call("timeIndex", False)[0], 400)
        store.commit([dict(op="create", id="a", title="Point")], 0)
        before = store.path.read_bytes()
        for action in ("timeIndex", "timeDetail", "field", "volume"):
            self.assertEqual(call(action, 1)[0], 200)
            self.assertEqual(call(action, 0)[0], 409)
            for bad in (True, 1.0, "1", None, -1, 2**53):
                with self.subTest(action=action, expected=repr(bad)):
                    status, detail = call(action, bad)
                    self.assertEqual(status, 400)
                    self.assertEqual(detail["code"], "invalid")
                    if bad != 2**53:  # Unsafe integers are refused by the JSON reader first.
                        self.assertEqual(detail["field"], "expected")
        self.assertEqual(before, store.path.read_bytes())

    def test_equivalent_geometry_reuses_one_field_packet(self):
        # The two distinct pairs have the same low index. Input ordering,
        # orientation, duplicate pins and loops must not enter the cache key.
        field._positions.cache_clear()
        self.addCleanup(field._positions.cache_clear)
        g = SimpleNamespace(keys=["a", "b", "c"], edges=[(0, 2), (0, 1)])
        with patch.object(field, "native", wraps=field.native) as renderer:
            one = field.field(g)
            first = renderer.call_args.args[1]
            g.edges = [(1, 0), (0, 0), (2, 0), (0, 1)]
            self.assertEqual(one, field.field(g))
            self.assertEqual(renderer.call_count, 1)
            self.assertEqual(unpack("<II", first[-8:]), (1 << 16, 2 << 16))
            g.edges = [(1, 2)]
            field.field(g)
            self.assertEqual(renderer.call_count, 2)

    def test_utf8_outside_locale(self):
        root = Path(__file__).resolve().parents[1]
        script = """
from unittest.mock import patch
from demo import build
with patch.object(build, 'capture', return_value={}):
    html = build.build()
assert 'Lattice' in html
"""
        env = dict(os.environ, LC_ALL="C", PYTHONUTF8="0", PYTHONCOERCECLOCALE="0")
        proc = subprocess.run([sys.executable, "-B", "-X", "warn_default_encoding",
                               "-W", "error::EncodingWarning", "-c", script],
                              env=env, cwd=root, capture_output=True, timeout=20)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_license_text_cannot_close_or_rewrite_template(self):
        sample = '<https://example.org> & &lt; </ScRiPt> </pre> {{DRIVER}} /icons.svg#x \u03bb'
        with TemporaryDirectory() as d:
            (Path(d) / "LICENSE").write_text(sample, encoding="utf-8")
            with patch.object(build, "ROOT", Path(d)), patch.object(build, "capture", return_value={}):
                html = build.build()
        # No script evaluation should be required to recover a notice.
        class Credits(HTMLParser):
            found = False
            body = ""

            def handle_starttag(self, tag, attrs):
                if tag == "pre" and dict(attrs).get("id") == "creditText":
                    self.found = True

            def handle_endtag(self, tag):
                if tag == "pre":
                    self.found = False

            def handle_data(self, text):
                if self.found:
                    self.body += text

        credits = Credits()
        credits.feed(html)
        self.assertTrue(credits.body.startswith(sample + "\n\n"), credits.body[:100])
