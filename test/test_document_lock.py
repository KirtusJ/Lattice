"""The companion lock is a regular local file that survives JSON publication."""
import fcntl
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest

from core.document import Fault, blank
from core.storage import Store


class DocumentLock(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.store = Store(self.root / "draft.json")
        self.store.init(blank("Original"))
        self.lock = self.root / "draft.json.lock"
        self.target = self.root / "unrelated"
        self.change = [dict(op="rename", name="Updated")]

    def test_dangling_symlink_never_creates_target(self):
        self.lock.symlink_to(self.target)
        with self.assertRaises(Fault) as err:
            self.store.commit(self.change, 0)
        self.assertEqual(err.exception.field, "path")
        self.assertFalse(self.target.exists())
        self.assertTrue(self.lock.is_symlink())
        self.assertEqual(self.store.read(), blank("Original"))

    def test_symlink_never_waits_for_unrelated_lock(self):
        self.lock.symlink_to(self.target)
        with self.target.open("wb") as other:
            fcntl.flock(other.fileno(), fcntl.LOCK_EX)
            process = subprocess.run([Path(__file__).resolve().parents[1] / "lattice",
                                      "--db", self.store.path, "rename", "Updated"],
                                     capture_output=True, timeout=3)
            self.assertEqual(process.returncode, 2, process.stderr)
            self.assertIn(b"symlink", process.stderr)
        self.assertTrue(self.lock.is_symlink())
        self.assertEqual(self.store.read(), blank("Original"))

    def test_nonregular_lock_rejected(self):
        os.mkfifo(self.lock)
        with self.assertRaisesRegex(Fault, "regular"):
            self.store.commit(self.change, 0)
        self.assertEqual(self.store.read(), blank("Original"))

    def test_failed_write_releases_existing_lock(self):
        self.lock.write_bytes(b"unchanged")
        with self.assertRaises(Fault) as err:
            self.store.commit(self.change, 1)
        self.assertEqual(err.exception.code, "conflict")
        with self.lock.open("rb") as f:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertEqual(f.read(), b"unchanged")
        self.assertEqual(self.store.read(), blank("Original"))

    def test_private_lock_is_reused_after_publication(self):
        self.store.commit(self.change, 0)
        info = self.lock.stat()
        self.assertTrue(stat.S_ISREG(info.st_mode))
        self.assertEqual(stat.S_IMODE(info.st_mode) & 0o077, 0)
        self.store.commit(self.change, 1)
        self.assertEqual(self.lock.stat().st_ino, info.st_ino)
        self.assertEqual(self.store.read()["generation"], 2)
