"""Run from built repo. Temporary synthetic data and ordinary local adapters only."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path.cwd()))
from core.cli import parser, execute
from core.document import Fault, blank, encoded, digest
from core.storage import Store
from core.workspace import apply


def fixture(target):
    changes = [dict(op="create", id=x, title=x) for x in ("west", "east", "extra")]
    changes.append(dict(op="create", id="root", title="Measurements • Δ", links=[dict(to=target)]))
    return apply(blank("Study"), changes, 0, lambda: "2026-12-26T00:00:00Z")[0]


class RestoreBeforeWrite(Store):
    """A quiescent restore after CLI read, before the real commit opens the file."""
    def commit(self, *args, **kwargs):
        os.replace(self.replacement, self.path)
        return super().commit(*args, **kwargs)


def check(folder, ext, cmd):
    path = folder/("a."+ext)
    path.unlink(missing_ok=True)
    db = RestoreBeforeWrite(path)
    db.init(fixture("west"))
    db.replacement = folder/("b."+ext)
    clean = fixture("east")
    Store(db.replacement).init(clean)
    args = vars(parser().parse_args([cmd, "root", "extra" if cmd == "link" else "west"]))
    for k in ("command", "db", "pretty"):
        args.pop(k)
    refused = False
    try:
        execute(db, cmd, args)
    except Fault as exc:
        assert exc.code == "conflict", exc
        refused = True
    doc = db.read()
    report = db.verify()
    links = [x["to"] for x in doc["revisions"][-1]["links"]]
    print(ext, cmd, "refused", refused, "generation", doc["generation"], "links", links,
          "verified", report["ok"])
    return refused and encoded(clean) == encoded(doc)


def control(folder, ext):
    path = folder/("c."+ext)
    db = RestoreBeforeWrite(path)
    db.init(fixture("west"))
    before = db.read()
    db.replacement = folder/("d."+ext)
    clean = fixture("east")
    Store(db.replacement).init(clean)
    try:
        db.commit([{"op": "rename", "name": "Survey"}], 1, snapshot=digest(before))
        raise AssertionError("snapshot mismatch accepted")
    except Fault as exc:
        assert exc.code == "conflict" and encoded(clean) == encoded(db.read())
    print(ext, "explicit snapshot control refused")
    assert subprocess.check_output(["./lattice", "--db", path, "export"]) == encoded(clean)
    print(ext, "canonical CLI export intact")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        results = []
        for ext in ("json", "sqlite"):
            control(Path(work), ext)
            for cmd in ("link", "unlink"):
                results.append(check(Path(work), ext, cmd))
        assert all(results), "commit used contents from a different opening"
