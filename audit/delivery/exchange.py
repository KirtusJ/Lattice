"""Replay the OS engine against desktop data and validate real guest saves."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from core.document import encoded, loads, validate
from core.sample import sample
from core.storage import Store

OS_COMMIT = "cb269496096fc30b97993efab3ea14d5721df196"


def check(source, tmp):
    if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source).decode().strip() != OS_COMMIT:
        raise SystemExit("Use Tailorbird OS at " + OS_COMMIT)
    subprocess.run(["git", "diff", "--quiet", "HEAD", "--"], cwd=source, check=True)
    h = ROOT / "build" / ("humboldt.exe" if os.name == "nt" else "humboldt")
    subprocess.run([sys.executable, source / "tests/lattice.py", h], check=True)
    shutil.copyfile(source / "tests/programs/lattice.txt", tmp / "cases.txt")
    for name in ("lattice", "json", "words"):
        shutil.copyfile(source / "lib" / (name + ".txt"), tmp / (name + ".txt"))
    binary = tmp / "checks.hb"
    subprocess.run([h, "make", tmp / "cases.txt", "--output", binary], check=True)
    def trial(raw, action):
        return subprocess.check_output([h, "run", binary, "-", "=" + action, "--memory", "400000000",
                                        "--steps", "50000000000"], input=raw, timeout=60)

    examples = sorted((ROOT / "examples").glob("*.json")) + sorted((ROOT / "samples").glob("*.json"))
    for path in examples + [source / "assets/first-light.json", HERE / "guest.json", HERE / "blank-start.json",
                            HERE / "persisted.json", HERE / "combined.json"]:
        raw = path.read_bytes().strip()
        before = validate(loads(raw))
        if trial(raw, "echo") != raw:
            raise RuntimeError(path)
        updated = validate(loads(trial(raw, "revise")))
        if updated["revisions"][:-1] != before["revisions"] or updated["generation"] != before["generation"] + 1:
            raise RuntimeError("History changed")
        print(path.name, len(raw), "bytes. Revisions", len(before["revisions"]), "Echo + append OK")

    if (source / "assets/first-light.json").read_bytes() != encoded(sample("first-light")):
        raise RuntimeError("First Light changed")
    for name in ("guest", "persisted", "combined", "blank-start"):
        contents = validate(loads((HERE / (name + ".json")).read_bytes()))
        for ext in ("json", "sqlite"):
            store = Store(tmp / (name + "." + ext))
            store.init(contents)
            if encoded(store.read()) != encoded(contents):
                raise RuntimeError(store.path)
            print(name, ext, store.verify()["sha256"])
        if name == "blank-start":
            if contents["heads"] != {"stage": 1} or contents["name"] != "field book":
                raise RuntimeError("Unexpected new project")
            continue
        version = 2 if name == "guest" else 1
        db = tmp / (name + ".sqlite")
        ctx = loads(subprocess.check_output([sys.executable, ROOT / "lattice", "--db", db, "review-context", "proof"]))
        if not any(j["subjectVersion"] == version and j["outcome"] == "Revisit" for j in ctx["judgments"]):
            raise RuntimeError(f"Missing review of proof@{version}")
        print(f"Guest assessment of proof@{version} returned intact")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(sys.argv[1]).resolve(), Path(tmp))
