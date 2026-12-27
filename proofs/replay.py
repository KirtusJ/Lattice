"""Rebuild the pinned checking code. Only fresh observations can pass."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BUILD = HERE / "build"
MODEL = "35fea16e2343661858b3de32061dd0862c048b09782443b1735808abe6b75557"
RUST = "b69c12cb3403a7bd2673091126d92951807d7dc8234c92bc4471b85d910f5764"
PRINTS = {
    "Plane": {"projectedGap", "coincidence", "gramSquare", "sameGram", "noFlatFit"},
    "Atlas": {"translation", "uniformScale", "scaleOrder", "pathRatio", "axisStretchWitness"},
    "Pin": {"driftIff", "catalystIff", "warningIff", "repairSpec", "roleHistory",
            "accepted", "exactStates", "simulation", "closure"},
    "History": {"appendOnly", "sealCaptures", "inspectionStable", "exactPaths"},
    "Authoring": {"immediatelyClosed", "unresolvedAtBoundary"},
    "Reconcile": {"result", "targetsChosen", "oldEvidence", "completeAfter", "headOrder"},
    "Cycle": {"atomicBoundary"},
    "Observe": set(),
    "Volume": {"tdivBound", "axisBound", "framed", "fieldBound", "fieldCentered",
               "nudged", "aperture", "fieldAperture", "fieldBins", "between",
               "corners", "coverage", "missingCorner", "tooClose"},
    "Frame": {"endpoints", "hidden", "cutWitness", "stale", "detailVisible", "sameFrameWitness"},
    "RegionBounds": {"strictCuts", "conserveRows", "spatialHalves", "pageBound", "directFanout"},
    "Clock": {"untimed", "inclusive", "localStable", "stable", "linkStable", "endpointsAlone",
              "epochMono", "epochQuiet", "epochStable", "epochLinkStable"},
}
INPUTS = ["backend/build/liblattice.so", "backend/mesh.py", "core/document.py", "core/workspace.py",
          "core/regions.py", "core/web.py", "core/placement.py", "examples/Coast.json",
          "frontend/assets/regions.js", "core/sample.py", "core/temporal.py", "frontend/layout/volume.txt",
          "frontend/layout/field.txt", "build/humboldt", "examples/Local-Group.json", "core/atlas.py"]


def demand(ok, why):
    if not ok:
        raise SystemExit(why)


def run(*args, data=None, reject=False):
    p = subprocess.run(args, input=data, cwd=HERE, encoding="utf-8", stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, env=dict(os.environ, LEAN_PATH=str(BUILD)))
    if not reject or p.returncode != 1:
        print(p.stdout, end="", flush=True)
    demand(p.returncode == int(reject), f"unexpected exit {p.returncode} from {args[0]}")
    return p.stdout


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def inputs():
    return {name: sha(ROOT / name) for name in INPUTS}


def check_axioms(text, names):
    seen = set()
    for theorem, deps in re.findall(r"'Lattice\.([\w.]+)' depends on axioms: \[(.*?)\]", text, re.S):
        allowed = {"propext", "Quot.sound"}
        demand(set(map(str.strip, deps.split(","))) <= allowed, f"unexpected axiom for {theorem}")
        seen.add(theorem.rsplit(".", 1)[-1])
    for theorem in re.findall(r"'Lattice\.([\w.]+)' does not depend on any axioms", text):
        seen.add(theorem.rsplit(".", 1)[-1])
    demand(seen == names, f"axiom reports differ: {seen ^ names}")


def check_statements(rows):
    # Detect a missing example or a disagreement between what Lean and
    # Splendida actually receive. Keep the kernel transcript data-only.
    lines = (BUILD / "Observed.lean").read_text(encoding="utf-8").splitlines()
    demand(lines[:2] == ["import Observe", "open Lattice"], "unexpected generated preamble")
    demand(len(lines) == 866, "wrong number of generated kernel statements")
    for line, row in zip(lines[2:], rows.splitlines(), strict=True):
        match = re.fullmatch(r"example : expectation ([0-9 ]+) = \[([0-9,]+)\] := by decide \+kernel", line)
        demand(match and " ".join(match.groups()).replace(",", " ") == row, "evidence mismatch")


def replay(splendida, lean, rustc):
    demand((ROOT / INPUTS[0]).is_file(), "Build the graph engine with make -C backend first")
    demand((ROOT / "build/humboldt").is_file(), "Build the geometry tool with make ui first")
    before = inputs()
    (BUILD / "Splendida").mkdir(parents=True, exist_ok=True)
    proof = splendida / "proof/lean"
    module = proof / "Splendida/Invariant.lean"
    demand(sha(module) == MODEL, "Splendida Lean model changed")
    source = hashlib.sha256()
    for path in sorted((splendida / "src").rglob("*.rs")):
        source.update(path.relative_to(splendida).as_posix().encode() + b"\0")
        source.update(hashlib.sha256(path.read_bytes()).digest())
    demand(source.hexdigest() == RUST, "Splendida Rust sources changed")
    demand("version 4.19.0," in run(lean, "--version"), "Use Lean 4.19.0")
    run(rustc, "--version")
    options = (lean, "-j2", "-DwarningAsError=true")
    run(*options, f"--root={proof}", "-o", BUILD / "Splendida/Invariant.olean", module)
    for name, names in PRINTS.items():
        output = run(*options, "-o", BUILD / (name + ".olean"), name + ".lean")
        check_axioms(output, names)
    run(rustc, "--edition=2021", "--crate-name", "splendida", "--crate-type=rlib",
        "-o", "build/libsplendida.rlib", splendida / "src/lib.rs")
    run(rustc, "--edition=2021", "-Dwarnings", "--extern", "splendida=build/libsplendida.rlib",
        "receiver.rs", "-o", "build/receiver")
    run(sys.executable, "-B", "project.py", rustc)
    run(sys.executable, "-B", "frames.py")
    rejects = run(*options, BUILD / "LostLink.lean", reject=True)
    demand(rejects.count("tactic 'decide' proved") == 1 and "is false" in rejects,
           "unexpected response to missing section links")
    run(*options, BUILD / "SeenFrames.lean")
    print("Lean checked observed section links and rejected the empty-link mutation", flush=True)
    run(sys.executable, "-B", "space_time.py")
    rejects = run(*options, BUILD / "RejectedSpaceTime.lean", reject=True)
    demand(rejects.count("tactic 'decide' proved") == 2 and rejects.count("is false") == 2,
           "unexpected response to field and world-time mutations")
    run(*options, BUILD / "SpaceTime.lean")
    print("Lean checked field and world-time observations and rejected both mutations", flush=True)
    run(sys.executable, "-B", "observe.py")
    rows = (BUILD / "rows.txt").read_text(encoding="utf-8")
    run(BUILD / "receiver", data=rows)
    check_statements(rows)
    run(sys.executable, "-B", "grouped.py")
    rejected = run(*options, BUILD / "Rejected.lean", reject=True)
    demand("tactic 'decide' proved" in rejected and "is false" in rejected and
           "expectation 0 2 3 1 1 6" in rejected, "lean rejected for an unexpected reason")
    print("Lean correctly rejected the changed rollback observation", flush=True)
    run(*options, BUILD / "Observed.lean")
    demand(inputs() == before, "Implementation changed during replay. Run again.")
    print("Lean kernel checked all 864 observation statements")
    for name, digest in before.items():
        print(digest, name)


if __name__ == "__main__":
    # Native proof receipts can contain Unicode even under a C locale.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    replay(Path(sys.argv[1]).resolve(), *sys.argv[2:])
