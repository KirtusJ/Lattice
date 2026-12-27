"""Local adapters. No client-supplied path or SQL crosses the server boundary."""
from contextlib import closing, contextmanager
import errno
import os
from pathlib import Path
import re
import sqlite3
import stat
import tempfile

from .document import MAX_BYTES, Fault, digest, encoded, fields, loads, number, require, validate
from .workspace import apply


if os.name == "nt":
    from .winfiles import replace as _replace
else:
    _replace = os.replace


def _require_sync():
    if os.name == "nt":
        return
    require(getattr(os, "O_DIRECTORY", None) is not None,
            "Publication needs POSIX directory sync support", "path")


def _fsync_dir(path):
    if os.name == "nt":
        # File data is flushed in _staged. No POSIX directory durability claim.
        return
    fd = os.open(path, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _new_file(path):
    return tempfile.NamedTemporaryFile(mode="wb", dir=path.parent, prefix=".lattice-", delete=False)


@contextmanager
def _document_lock(path):
    if os.name == "nt":
        from .winfiles import open_regular, msvcrt
        fd = open_regular(path.with_name(path.name + ".lock"), lock=True)
        try:
            msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
            yield
        finally:
            os.close(fd)  # Closing releases the byte-range lock, including on crash.
        return
    try:
        import fcntl
    except ImportError:
        raise Fault("Document updates require a POSIX file lock", field="path") from None
    # Lock the stable companion, since each publication replaces the document.
    # Refuse a symlink during open, without a check-then-open race.
    lock = path.with_name(path.name + ".lock")
    try:
        fd = os.open(lock, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise Fault("Open a workspace lock without a symlink", field="path") from None
        raise
    try:
        require(stat.S_ISREG(os.fstat(fd).st_mode), "Expected a regular workspace lock", "path")
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


@contextmanager
def _staged(path, data):
    """Close the file before linking, replacing or removing it."""
    _require_sync()
    temp = _new_file(path)
    name = Path(temp.name)
    try:
        with temp as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        yield name
    finally:
        name.unlink(missing_ok=True)


def _wire_path(path):
    """Paths can appear in JSON receipts and in the browser shell."""
    try:
        str(path).encode("utf-8")
    except UnicodeEncodeError:
        raise Fault("Use a UTF-8 path", field="path") from None
    return path


def publish(path, data):
    """Write a fresh export without overwriting an existing destination."""
    path = _wire_path(Path(path))
    _require_sync()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with _staged(path, data) as temp:
        try:
            os.link(temp, path)
        except FileExistsError:
            raise Fault("Destination exists. Choose a fresh path.", "conflict", "path") from None
        _fsync_dir(path.parent)


def _text(x):
    return encoded(x).decode()


def validate_snapshot(snapshot):
    require(type(snapshot) is str and re.fullmatch("[0-9a-f]{64}", snapshot),
            "Expected a lowercase SHA-256 digest", "snapshot")


def commit_batch(store, data):
    """CLI and MCP accept the same batch. Only omission opts out of binding."""
    fields(data, "expected changes", optional="snapshot")
    if "snapshot" in data:
        validate_snapshot(data["snapshot"])
    return store.commit(data["changes"], data["expected"], snapshot=data.get("snapshot"))


def _guard_companions(path, *, fresh=False):
    """Preflight only. SQLite reopens names and requires a trusted local directory."""
    for suffix in ("-wal", "-shm", "-journal"):
        try:
            mode = path.with_name(path.name + suffix).lstat().st_mode
        except FileNotFoundError:
            continue
        require(stat.S_ISREG(mode), "Expected a regular SQLite companion without a symlink", "path")
        require(not fresh, "SQLite companion exists. Choose a fresh path.", "path", "conflict")


def _check_snapshot(snapshot, checksum, generation, expected):
    # Keep generation conflicts distinguishable from same-generation restores.
    require(number(expected, "expected", 0) == generation, "The workspace changed. Reload before editing.",
            "expected", "conflict")
    require(snapshot == checksum, "The workspace changed. Copy the draft before reloading.",
            "snapshot", "conflict")


class Store:
    def __init__(self, path):
        self.path = _wire_path(Path(path).expanduser().absolute())
        self.document = self.path.suffix.lower() == ".json"
        self.driver = "document" if self.document else "sqlite"

    def init(self, doc):
        validate(doc)
        if self.document:
            publish(self.path, encoded(doc))
            return
        _require_sync()
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with _new_file(self.path) as f:
            temp = Path(f.name)
        try:
            _guard_companions(temp, fresh=True)
            with closing(sqlite3.connect(temp, isolation_level=None)) as db:
                db.execute("PRAGMA foreign_keys=ON")
                db.executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
                with db:
                    db.execute("BEGIN")
                    self._save(db, doc, 0, 0)
            _guard_companions(self.path, fresh=True)
            os.link(temp, self.path)
            _fsync_dir(self.path.parent)
        except FileExistsError:
            raise Fault("Workspace exists. Choose a fresh path.", "conflict", "path") from None
        finally:
            temp.unlink(missing_ok=True)

    @contextmanager
    def _sql(self, write):
        uri = self.path.as_uri() + ("?mode=rw" if write else "?mode=ro")
        with closing(sqlite3.connect(uri, uri=True, timeout=5, isolation_level=None)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                if not write:
                    try:
                        db.execute("SELECT count(*) FROM sqlite_master").fetchone()
                    except sqlite3.OperationalError as exc:
                        if getattr(exc, "sqlite_errorcode", None) != sqlite3.SQLITE_READONLY_ROLLBACK:
                            raise
                        db.rollback()
                        # A hot journal requires a writable connection. Only SQLite
                        # touches its recovery files. Retry the read once.
                        self._guard()
                        with closing(sqlite3.connect(self.path.as_uri() + "?mode=rw", uri=True,
                                                     isolation_level=None)) as recover:
                            recover.execute("PRAGMA trusted_schema=OFF")
                            recover.execute("SELECT count(*) FROM sqlite_master").fetchone()
                        db.execute("BEGIN")
                yield db

    @staticmethod
    def _save(db, doc, old_revs, old_locks):
        db.execute("INSERT OR REPLACE INTO workspace VALUES (1,?,?,?,?,?)",
                   (doc["format"], doc["name"], doc["generation"], _text(doc["unsettled"]), digest(doc)))
        added = doc["revisions"][old_revs:]
        db.executemany("INSERT INTO revisions VALUES (?,?,?,?,?,?,?,?,?,?)",
                       ((i, r["id"], r["version"], r["parent"], r["title"], r["kind"], r["role"],
                         r["created"], r["author"], _text(r)) for i, r in enumerate(added, old_revs)))
        db.executemany("INSERT INTO links VALUES (?,?,?,?,?,?,?)",
                       ((r["id"], r["version"], j, e["to"], e["version"], e["type"], e["propagate"])
                        for r in added for j, e in enumerate(r["links"])))
        unsettled = set(doc["unsettled"])
        db.executemany("INSERT OR REPLACE INTO heads VALUES (?,?,?)",
                       ((k, v, k not in unsettled) for k, v in doc["heads"].items()))
        db.executemany("INSERT INTO locks VALUES (?,?,?)",
                       ((i, l["name"], _text(l)) for i, l in enumerate(doc["locks"][old_locks:], old_locks)))

    @staticmethod
    def _load(db, *, snapshot=None, expected=None):
        row = db.execute("SELECT format, name, generation, unsettled, sha256 FROM workspace WHERE singleton=1").fetchone()
        require(row is not None, "Missing workspace row", code="damaged")
        fmt, name, gen, unsettled, checksum = row
        doc = {"format": fmt, "name": name, "generation": gen, "unsettled": loads(unsettled),
               "revisions": [loads(r[0]) for r in db.execute("SELECT document FROM revisions ORDER BY seq")],
               "heads": dict(db.execute("SELECT id,version FROM heads ORDER BY id")),
               "locks": [loads(r[0]) for r in db.execute("SELECT document FROM locks ORDER BY seq")]}
        validate(doc)
        require(digest(doc) == checksum, "Workspace digest differs. Restore a known export.", code="damaged")
        if snapshot is not None:
            _check_snapshot(snapshot, checksum, gen, expected)
        return doc

    def _guard(self):
        try:
            mode = self.path.lstat().st_mode
        except FileNotFoundError:
            raise Fault("No workspace. Run lattice init first.", "missing", "path") from None
        require(stat.S_ISREG(mode), "Open a regular workspace directly, without a symlink", "path")
        if not self.document:
            _guard_companions(self.path)

    def read(self):
        self._guard()
        if self.document:
            try:
                if os.name == "nt":
                    from .winfiles import open_regular
                    fd = open_regular(self.path)
                else:
                    fd = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            except OSError as exc:
                if exc.errno == errno.ELOOP:
                    raise Fault("Open a workspace without a symlink", field="path") from None
                raise
            with os.fdopen(fd, "rb") as f:
                require(stat.S_ISREG(os.fstat(fd).st_mode), "Expected a regular workspace", "path")
                return validate(loads(f.read(MAX_BYTES + 1)))
        with self._sql(False) as db:
            return self._load(db)

    def sqlite_snapshot(self, previous):
        """Read a cache key and, on change, its document in one SQL snapshot."""
        self._guard()
        with self._sql(False) as db:
            key = db.execute("SELECT generation, sha256 FROM workspace WHERE singleton=1").fetchone()
            require(key is not None, "Missing workspace row", code="damaged")
            return key, None if key == previous else self._load(db)

    def commit(self, changes, expected, *, snapshot=None):
        """Compare the caller's optional content digest under the same lock as the write."""
        self._guard()
        if self.document:
            with _document_lock(self.path):
                before = self.read()
                if snapshot is not None:
                    _check_snapshot(snapshot, digest(before), before["generation"], expected)
                after, receipt = apply(before, changes, expected)
                with _staged(self.path, encoded(after)) as tmp:
                    _replace(tmp, self.path)
                    _fsync_dir(self.path.parent)
            return receipt
        with self._sql(True) as db:
            before = self._load(db, snapshot=snapshot, expected=expected)
            after, receipt = apply(before, changes, expected)
            self._save(db, after, len(before["revisions"]), len(before["locks"]))
        return receipt

    def verify(self):
        """Check also the derived SQL columns. Read paths use the validated JSON."""
        self._guard()
        if self.document:
            doc = self.read()
        else:
            with self._sql(False) as db:
                doc = self._load(db)
                require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)] and
                        not db.execute("PRAGMA foreign_key_check").fetchall(),
                        "SQL checks failed", code="damaged")
                with closing(sqlite3.connect(":memory:")) as ref:
                    ref.executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
                    schema = "SELECT type,name,tbl_name,sql FROM sqlite_master WHERE name NOT GLOB 'sqlite_*' ORDER BY 1,2"
                    require(db.execute(schema).fetchall() == ref.execute(schema).fetchall(),
                            "SQL schema differs from lattice/v1", "schema", "damaged")
                    self._save(ref, doc, 0, 0)
                    for table in ("workspace", "revisions", "heads", "links", "locks"):
                        query = f"SELECT * FROM {table} ORDER BY 1,2,3"
                        require(db.execute(query).fetchall() == ref.execute(query).fetchall(),
                                "Projection differs from stored snapshots", table, "damaged")
        return {"ok": True, "driver": self.driver, "sha256": digest(doc), "generation": doc["generation"],
                "records": len(doc["heads"]), "revisions": len(doc["revisions"]), "locks": len(doc["locks"])}
