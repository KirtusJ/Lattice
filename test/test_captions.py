"""Detail payloads are small, read-only and explicitly versioned."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from core.document import Fault, blank
from core.web import Workspace, Store


class Captions(unittest.TestCase):
    def test_exact_excerpt(self):
        for db in ["a.json", "a.sqlite"]:
            with TemporaryDirectory() as folder:
                store = Store(Path(folder) / db)
                store.init(blank("Excerpt"))
                store.commit([dict(op="create", id="a", title="A", body="x"*500),
                              dict(op="create", id="b", title="B", body="Hello\nthere")], 0)
                w = Workspace(store)
                p = dict(action="captions", expected=1, keys=[["b",1],["a",1]],
                         snapshot=w.handle(dict(action="generation", withSnapshot=True))["snapshot"])
                before = w.handle(dict(action="export"))
                self.assertEqual(w.handle(p), ["Hello\nthere","x"*95+"…"])
                for bad in [dict(expected=True), dict(snapshot=""), dict(keys=["b"]),
                            dict(keys=[["b",None]]), dict(keys=[["b",True]]),
                            dict(keys=[["b",1]]*9), dict(keys=[["a",2]]), dict(keys=[])]:
                    with self.assertRaises(Fault):
                        w.handle({**p, **bad})
                with self.assertRaises(Fault):
                    w.handle({k:v for k,v in p.items() if k!="snapshot"})
                self.assertEqual(w.handle(dict(action="export")), before)
                store.commit([dict(op="revise", id="a", body="Updated")], 1)
                with self.assertRaises(Fault):
                    w.handle(p)
                p.update(expected=2,keys=[["a",2],["a",1]],
                         snapshot=w.handle(dict(action="generation", withSnapshot=True))["snapshot"])
                self.assertEqual(w.handle(p), ["Updated","x"*95+"…"])
