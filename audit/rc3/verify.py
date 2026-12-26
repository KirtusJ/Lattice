"""Compare a checkout or extraction to the inspected RC3 inputs and saved transcripts."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NORMALIZED = {"build", "functional", "layout", "canary", "proofs", "sdk"}


def require(ok, text):
    if not ok:
        raise SystemExit(text)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(name):
    return json.loads((HERE / name).read_bytes())


def check(root):
    run = load("result.json")
    require(run["inputs"] == digest(HERE / "inputs.json"), "Manifest changed")
    require(run["full"] and run["inputs_unchanged"] and not run["failed"], "Incomplete run")
    inputs, extras = load("inputs.json"), load("other.json")
    require(len(inputs) == 220 and len(extras) == 10 and not (inputs.keys() & extras.keys()),
            "Unexpected source list")
    changed = set()
    for name, expected in (inputs | extras).items():
        f = root / name
        require(f.is_file() and not f.is_symlink() and f.resolve().is_relative_to(root), "Missing " + name)
        if digest(f) != expected:
            changed.add(name)
    require(changed <= {"README.md"}, "Changed " + repr(sorted(changed)))
    require((root / "lattice").stat().st_mode & 0o100, "Missing executable bit on lattice")
    print("220/220 qualification inputs match. Additional RC3 files matching:", 10-len(changed), "of 10")
    if changed:
        print("The root README has a later review index.")
    stages = {s["stage"]: s for s in run["stages"]}
    saved = load("transcripts.json")
    require(len(stages) == len(run["stages"]) == 21 and set(stages) == set(saved), "Stage list")
    for name, stage in stages.items():
        require(stage["exit"] == 0 and digest(HERE / "stages" / (name + ".txt")) == saved[name],
                "Missing or changed stage " + name)
    normalized = {name for name, stage in stages.items() if stage["sha256"] != saved[name]}
    require(normalized == NORMALIZED, "Unexpected normalization")
    print("21 recorded stage exits and transcripts match. Six transcripts have normalized paths.")
    fit = load("fit.json")
    expected = digest(HERE / "fit.json")
    require(fit["mesh_sha256"] == digest(root / "frontend/assets/mesh.js"), "Wrong layout source")
    for tag in ("rc1", "rc2", "rc3"):
        probes = (HERE / (tag + "-firefox.txt")).read_bytes()
        require(b"Ran 48 tests in " in probes and probes.rstrip().endswith(b"OK"), "Firefox " + tag)
        receipt = load("fit-digests.json")[tag]
        doc = fit
        if expected != receipt:
            f = tag + "-fit.json"
            require(digest(HERE / f) == receipt, "Fit record " + tag)
            doc = load(f)
        for key in ("chromium", "firefox"):
            results = doc[key]["results"]
            require(not doc[key]["failures"] and len(results) == 22 and
                    sum(row.get("correctTaps") or 0 for row in results.values()) == 34,
                    "Viewport checks " + key + " " + tag)
    print("Three Firefox summaries and paired viewport records consistent.")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve() if len(sys.argv) == 2 else ROOT)
