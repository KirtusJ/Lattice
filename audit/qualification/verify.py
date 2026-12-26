"""Check the candidate's tested files and the public transcript copies, offline."""
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NORMALIZED = {"build", "functional", "layout", "canary", "proofs", "sdk"}
FOLLOWUPS = {"audit/histories/README.md"}
# The two new labels and their expectations have a separate qualification.
RC3_CHANGES = {
    "core/report.py": "10a32037865eb7e00e6199d81268d5ae97f15f8b3937716e63827b3f124114fe",
    "frontend/assets/actions.js": "f76df32df17de7ef8103b644f8bafa23d332ccc44d92ad8d9916bd759749d15e",
    "audit/reader/replay.py": "64e7924dffa09642fa5c214a5c2296ae8692b06a7e50e202ce2227fab11d811e",
}


def ensure(condition, message):
    if not condition:
        raise SystemExit(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify(root):
    manifest = HERE / "inputs.json"
    result = json.loads((HERE / "rc2.json").read_text())
    ensure(digest(manifest) == result["inputs"], "Manifest changed")
    ensure(result["inputs_unchanged"] and not result["failed"] and result["full"], "Incomplete run")
    files = json.loads(manifest.read_text())
    ensure(len(files) == 183, "Incomplete source list")
    changed = set()
    for name, expected in files.items():
        source = root / name
        ensure(source.is_file() and source.resolve().is_relative_to(root), "Missing source " + name)
        if digest(source) != expected:
            changed.add(name)
    substitutions = changed - FOLLOWUPS
    if substitutions:
        ensure(substitutions == set(RC3_CHANGES) and
               all(digest(root / p) == d for p, d in RC3_CHANGES.items()),
               "Changed source " + repr(sorted(changed)))
        print("RC3 substitutions detected. This compares the RC2 record only.")
    print(len(files) - len(changed), "of", len(files), "listed RC2 inputs byte-identical")
    for name in sorted(changed):
        print("Later evidence or correction:", name)
    stages = {s["stage"]: s for s in result["stages"]}
    ensure(len(stages) == len(result["stages"]) == 21, "Stage count")
    saved = json.loads((HERE / "transcripts.json").read_text())
    ensure(set(stages) == set(saved), "Stage list")
    for name, row in stages.items():
        path = HERE / "stages" / (name + ".txt")
        ensure(row["exit"] == 0 and digest(path) == saved[name], "Stage mismatch " + name)
        if name not in NORMALIZED:
            ensure(saved[name] == row["sha256"], "Changed transcript " + name)
    print("21 stage receipts and displayed transcripts consistent; six use normalized local paths")


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve() if len(sys.argv) == 2 else ROOT)
