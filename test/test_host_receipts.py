"""A write receipt must name the actual opening and use a UTF-8 path."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from core.cli import execute, parser
from core.document import Fault, blank, encoded
from core.storage import Store
from core.workspace import apply

ROOT = Path(__file__).resolve().parents[1]


def study(target):
    changes = [dict(op="create", id=x, title=x) for x in ("west", "east", "extra")]
    changes.append(dict(op="create", id="root", title="Measurements · Δ", links=[dict(to=target)]))
    return apply(blank("Study"), changes, 0, lambda: "2026-12-26T00:00:00Z")[0]


class RestoreBeforeWrite(Store):
    """Swap two closed files after the CLI has read its source."""
    def commit(self, *args, **kwargs):
        os.replace(self.replacement, self.path)
        return super().commit(*args, **kwargs)


class Receipts(unittest.TestCase):
    def test_same_generation_restoration(self):
        commands = (["link", "root", "extra"], ["unlink", "root", "west"],
                    ["rename", "Expedition"], ["revise", "root", "--body", "Sample"])
        for ext in ("json", "sqlite"):
            for command in commands:
                for extra in ([], ["--expected", "1"]):
                    with self.subTest(ext=ext, args=command+extra), tempfile.TemporaryDirectory() as folder:
                        db = RestoreBeforeWrite(Path(folder) / ("study." + ext))
                        db.init(study("west"))
                        db.replacement = Path(folder) / ("other." + ext)
                        replacement = study("east")
                        Store(db.replacement).init(replacement)
                        opts = vars(parser().parse_args(command + extra))
                        opts.pop("db")
                        opts.pop("pretty")
                        with self.assertRaises(Fault) as caught:
                            execute(db, opts.pop("command"), opts)
                        self.assertEqual((caught.exception.code, caught.exception.field), ("conflict", "snapshot"))
                        self.assertEqual(encoded(db.read()), encoded(replacement))
                        self.assertTrue(db.verify()["ok"])

    @unittest.skipUnless(os.name == "posix", "Unix byte paths only")
    def test_output_paths_checked_before_publication(self):
        db = ROOT / "examples/Coast.json"

        def invoke(*args):
            return subprocess.run([sys.executable, ROOT / "lattice", "--db", db, *args], timeout=15,
                                  env=dict(os.environ, PYTHONUTF8="1"), capture_output=True)

        with tempfile.TemporaryDirectory() as folder:
            packet = Path(folder) / "packet.json"
            result = invoke("packet", "summary")
            self.assertEqual(result.returncode, 0)
            packet.write_bytes(result.stdout)
            for cmd in (["export"], ["report", packet]):
                for pretty in ([], ["--pretty"]):
                    with self.subTest(command=cmd, pretty=pretty):
                        parent = os.fsencode(folder) + b"/" + cmd[0].encode() + str(len(pretty)).encode()
                        result = invoke(*pretty, *cmd, parent + b"/bad-\xff")
                        self.assertFalse(os.path.exists(parent))
                        self.assertEqual(result.returncode, 2)
                        self.assertEqual(json.loads(result.stderr)["field"], "path")
                        self.assertEqual(result.stdout, b"")
                        valid = parent + "/Côte".encode()
                        result = invoke(*pretty, *cmd, valid)
                        self.assertEqual(result.returncode, 0)
                        self.assertTrue(os.path.isfile(valid))
                        self.assertEqual(json.loads(result.stdout)["path"].encode(), valid)
