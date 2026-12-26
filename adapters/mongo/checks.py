"""Offline controls. No MongoClient is created and no database URI is needed."""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from bson import BSON

from core.document import MAX_BYTES, SAFE_INT, Fault, blank, digest, encoded
from core.storage import Store
from core.workspace import apply
from . import archive as a

ROOT = Path(__file__).resolve().parents[2]


def fixture():
    data = {"$key": [{"field.name": "δ\x00北"}, -0.0, None, True, 2**53-1],
            "nul\x00key": "Ω", "large": "9007199254740992"}
    ops = [{"op": "create", "id": "a", "title": "Cloud", "payload": data},
           {"op": "create", "id": "b", "title": "Ice", "role": "Catalyst",
            "links": [{"to": "a", "propagate": True}]},
           {"op": "lock", "name": "original"},
           {"op": "revise", "id": "a", "title": "Rain"},
           {"op": "canon", "id": "a", "chosen": False}]
    return apply(blank("Field"), ops, 0, lambda: "2026-12-26T00:00:00Z")[0]


def full_snapshot(archive):
    doc = fixture()
    room = a.MAX_BSON - len(BSON.encode(a.snapshot(archive, doc)))
    doc["revisions"][0]["body"] = "x" * room
    return doc


def cli(*args, uri=None):
    env = {k: os.environ[k] for k in ("PATH", "PYTHONPATH", "TMPDIR") if k in os.environ}
    if uri is not None:
        env["LATTICE_MONGO_URI"] = uri
    return subprocess.run([sys.executable, "-B", "-m", "adapters.mongo", *map(str, args)],
                          cwd=ROOT, env=env, capture_output=True, timeout=40)


class Offline(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_both_drivers_exact_history_and_opaque_payload(self):
        doc = fixture()
        for src, dest in (("a.json", "a.db"), ("b.db", "b.json")):
            source, target = self.root / src, self.root / dest
            Store(source).init(doc)
            item = a.capture("Series", source)
            packed = self.root / (src + ".bson")
            a.write_bson(item, packed)
            archive = a.read_bson(packed)
            self.assertEqual(archive["payload"], encoded(doc))
            self.assertEqual(a.summary(archive)["bson_bytes"], packed.stat().st_size)
            self.assertEqual(archive["sha256"], digest(doc))
            self.assertEqual(a.restore(archive, target, digest(doc))["state"], "restored")
            self.assertEqual(encoded(Store(target).read()), encoded(doc))
            with self.assertRaises(Fault):
                a.restore(archive, target)
            with self.assertRaises(Fault):
                a.write_bson(archive, packed)

    def test_malformed_and_duplicate_bson(self):
        blob = BSON.encode(a.snapshot("S", fixture()))
        field = BSON.encode({"schema": a.SCHEMA})[4:-1]
        duplicate = (len(blob)+len(field)).to_bytes(4, "little") + blob[4:-1] + field + b"\0"
        f = self.root / "a.bson"
        for invalid in (b"", b"{}", blob[:-1], blob+blob, duplicate):
            f.write_bytes(invalid)
            with self.assertRaises(Fault):
                a.read_bson(f)

    def test_identity_capacity_and_address_guards(self):
        doc = fixture()
        for bad in (False, -1, 2.5, SAFE_INT + 1):
            with self.assertRaises(Fault):
                a.key("a", bad)
        for bad in ("bad stream", "a:b", "../path", "$op", "", 4):
            with self.assertRaises(Fault):
                a.snapshot(bad, doc)
        self.assertLess(a.key("a", 9), a.key("a", 10))
        self.assertLess(a.key("a", 10), a.key("a", SAFE_INT))
        for generation in (0, 2**31, SAFE_INT):
            large = dict(doc, generation=generation)
            result = BSON.encode(a.snapshot("field", large)).decode()
            self.assertEqual(a.unpack(result)["generation"], generation)
        with self.assertRaises(Fault):
            a.unpack(a.snapshot("a", doc), address=a.key("b", doc["generation"]))

    def test_damaged_and_noncanonical_snapshots_never_install(self):
        doc = fixture()
        item = a.snapshot("a", doc)
        target = self.root / "fresh.json"
        for key, change in (
            ("sha256", "0"*64), ("_id", "L1:other:0000000000000001"), ("payload", b"{}"),
            ("records", True), ("locks", 2), ("generation", 1), ("schema", "other"),
            ("payload", bytearray(item["payload"])), ("bytes", len(item["payload"])-1),
        ):
            with self.subTest(key=key), self.assertRaises(Fault):
                a.restore(dict(item, **{key: change}), target)
        padded = item["payload"] + b" "
        with self.assertRaises(Fault):
            a.restore(dict(item, payload=padded, bytes=len(padded)), target)
        with self.assertRaises(Fault):
            a.restore(item, target, "0"*64)
        self.assertFalse(target.exists())

    def test_invisible_bad_pin_rejected(self):
        doc = fixture()
        bad = deepcopy(doc)
        bad["revisions"][1]["links"][0]["version"] = 3
        body = encoded(bad)
        # An internally consistent digest alone must never bypass Lattice validation.
        item = dict(a.metadata("series", bad, body), payload=body)
        with self.assertRaises(Fault):
            a.unpack(item)

    def test_complete_bson_size_not_just_payload(self):
        doc = full_snapshot("full")
        item = a.snapshot("full", doc)
        self.assertEqual(len(BSON.encode(item)), a.MAX_BSON)
        self.assertEqual(a.summary(item)["bson_bytes"], a.MAX_BSON)
        self.assertLess(len(item["payload"]), MAX_BYTES)
        doc["name"] += "x"
        self.assertLess(len(encoded(doc)), MAX_BYTES)
        with self.assertRaises(Fault) as caught:
            a.snapshot("full", doc)
        self.assertEqual(caught.exception.code, "capacity")
        source = self.root / "oversize.json"
        Store(source).init(doc)
        # A valid Lattice document too big for its BSON envelope fails locally.
        process = cli("archive", "full", source)
        self.assertEqual(json.loads(process.stderr)["error"]["code"], "capacity")

    def test_source_change_during_capture(self):
        src = self.root / "source.json"
        Store(src).init(fixture())
        with patch.object(Store, "verify", return_value={"sha256": "0"*64}):
            with self.assertRaises(Fault) as error:
                a.capture("series", src)
            self.assertEqual(error.exception.code, "conflict")

    def test_failed_directory_sync_requires_verified_readback(self):
        target = self.root / "restore.json"
        item = a.snapshot("field", fixture())
        with patch("core.storage._fsync_dir", side_effect=OSError("injected sync error")):
            with self.assertRaises(OSError):
                a.restore(item, target)
        self.assertEqual(Store(target).verify()["sha256"], item["sha256"])
        with self.assertRaises(Fault) as caught:
            a.restore(item, target)
        self.assertEqual(caught.exception.code, "conflict")

    def test_no_implicit_connection_or_argument_echo(self):
        marker = "PRIVATE_SENTINEL"
        for result, code in ((cli("list", "field"), "config"),
                             (cli("list", "field", "--uri", marker), "usage"),
                             (cli("list", "field", uri=marker), "config")):
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json.loads(result.stderr)["error"]["code"], code)
            self.assertNotIn(marker.encode(), result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
