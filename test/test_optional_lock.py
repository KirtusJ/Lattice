"""Keep read-only imports independent of the POSIX document lock."""
from pathlib import Path
import subprocess
import sys
import unittest

PROBE = """
import sys
sys.modules["fcntl"] = None
from pathlib import Path
from tempfile import TemporaryDirectory
from core.web import forwarders
from core.storage import _document_lock
from core.document import Fault

assert callable(forwarders)
with TemporaryDirectory() as folder:
    try:
        with _document_lock(Path(folder)/'workspace.json'):
            raise AssertionError("an unavailable lock must not succeed")
    except Fault as exc:
        assert "POSIX" in str(exc), str(exc)
    assert not list(Path(folder).iterdir())
"""


class OptionalLock(unittest.TestCase):
    @unittest.skipIf(sys.platform == "win32", "Windows has its own document lock")
    def test_web_import_without_fcntl(self):
        trial = subprocess.run([sys.executable, "-B", "-c", PROBE],
                               cwd=Path(__file__).resolve().parents[1],
                               capture_output=True, text=True, timeout=15)
        self.assertEqual(trial.returncode, 0, trial.stderr)
