"""The companion lock is a regular local file that survives JSON publication."""
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest

from core.document import Fault, blank
from core.storage import Store


if os.name == "posix":
    import fcntl


@unittest.skipUnless(os.name == "posix", "POSIX flock and FIFO semantics")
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


@unittest.skipUnless(os.name == "nt", "Win32 handles and byte-range locks")
class WindowsDocumentLock(unittest.TestCase):
    def test_open_reader_sees_its_own_revision(self):
        from core.winfiles import open_regular
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "sample.json")
            store.init(blank("Original"))
            before = store.path.read_bytes()
            with os.fdopen(open_regular(store.path), "rb") as reader:
                store.commit([dict(op="rename", name="Updated")], 0)
                self.assertEqual(reader.read(), before)
            self.assertEqual(store.read()["name"], "Updated")

    def test_publication_preserves_exact_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            expected = set()
            for size in range(1, 13):
                name = "\U0001f30a " + "x" * size + ".json"
                store = Store(folder / name)
                store.init(blank("Before"))
                store.commit([dict(op="rename", name="After")], 0)
                self.assertEqual(store.read()["name"], "After")
                expected.update((name, name + ".lock"))
                self.assertEqual({p.name for p in folder.iterdir()}, expected)

    def test_companion_is_stable_and_released_on_failure(self):
        import msvcrt
        from core.storage import _document_lock
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "sample.json")
            store.init(blank("Original"))
            lock = store.path.with_name("sample.json.lock")
            lock.write_bytes(b"unchanged")
            ino = lock.stat().st_ino
            with _document_lock(store.path):
                with self.assertRaises(OSError):
                    lock.unlink()
                with lock.open("r+b") as other, self.assertRaises(OSError):
                    msvcrt.locking(other.fileno(), msvcrt.LK_NBLCK, 1)
            with self.assertRaises(Fault):
                store.commit([dict(op="rename", name="Stale")], 1)
            with lock.open("r+b") as other:
                msvcrt.locking(other.fileno(), msvcrt.LK_NBLCK, 1)
                msvcrt.locking(other.fileno(), msvcrt.LK_UNLCK, 1)
            store.commit([dict(op="rename", name="New")], 0)
            self.assertEqual(lock.stat().st_ino, ino)
            self.assertEqual(lock.read_bytes(), b"unchanged")
