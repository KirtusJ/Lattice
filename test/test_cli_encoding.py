"""The executable writes UTF-8 even when the process locale defaults to ASCII."""
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from core.document import blank, encoded
from core.query import query
from core.storage import Store

EXE = Path(__file__).resolve().parents[1] / "lattice"


class TerminalEncoding(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Store(Path(tmp.name) / "file.json")
        self.store.init(blank("Records"))
        self.store.commit([dict(op="create", id="entry", title="台北 · élève ✶")], 0)
        self.doc = self.store.read()

    def run_cli(self, *args, data=b""):
        env = dict(os.environ, LC_ALL="C", PYTHONCOERCECLOCALE="0",
                   PYTHONUTF8="0", PYTHONIOENCODING="ascii")
        proc = subprocess.run([sys.executable, "-B", EXE, "--db", self.store.path, *args],
                              input=data, capture_output=True, env=env, timeout=8)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout, proc.stderr

    def test_pretty_and_help(self):
        with self.subTest(command="help"):
            help_text, _ = self.run_cli("--help")
            self.assertIn("Local dependency mesh", help_text.decode("utf-8"))
        with self.subTest(command="pretty"):
            pretty, _ = self.run_cli("--pretty", "show", "entry")
            self.assertIn("台北 · élève ✶".encode(), pretty)
            self.assertEqual(json.loads(pretty), query(self.doc, dict(query="show", id="entry")))

    def test_shell_invalid_line_does_not_consume_next_command(self):
        commands = b"search \xff\n" + "search 台北\nexit\n".encode()
        out, messages = self.run_cli("shell", data=commands)
        self.assertIn(b"UTF-8", messages)
        self.assertIn("台北 · élève ✶".encode(), out)
        self.assertEqual(json.loads(out), query(self.doc, dict(query="search", text="台北")))
        self.assertEqual(self.store.read(), self.doc)

    def test_non_file_streams(self):
        output = StringIO()
        args = [str(EXE), "--db", str(self.store.path)]
        with (patch.multiple(sys, stdin=StringIO("show entry\nquit\n"), stdout=output, stderr=StringIO(),
                             argv=args + ["shell"]), self.assertRaises(SystemExit) as exc):
            runpy.run_path(str(EXE), run_name="__main__")
        self.assertEqual(exc.exception.code, 0)
        self.assertEqual(json.loads(output.getvalue()), query(self.doc, dict(query="show", id="entry")))
        pipe = BytesIO()
        with (patch.multiple(sys, stdout=SimpleNamespace(buffer=pipe), stderr=StringIO(),
                             argv=args + ["export"]), self.assertRaises(SystemExit) as exc):
            runpy.run_path(str(EXE), run_name="__main__")
        self.assertEqual(exc.exception.code, 0)
        self.assertEqual(pipe.getvalue(), encoded(self.doc))
