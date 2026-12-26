"""Sequential qualification on a disposable, unpacked Lattice source tree."""
from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shlex
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def source_manifest():
    # Exclude build directories, test byproducts, caches and Git metadata.
    files = {}
    for folder in ("backend", "core", "frontend", "runtime", "taylor", "proofs",
                   "schemas", "adapters", "samples", "test", "audit"):
        for p in sorted((ROOT/folder).rglob("*")):
            if set(p.relative_to(ROOT).parts) & {"build", "__pycache__", ".cache"}:
                continue
            if p.is_file():
                files[str(p.relative_to(ROOT))] = sha256(p.read_bytes()).hexdigest()
    for name in ("Makefile", "lattice"):
        files[name] = sha256((ROOT / name).read_bytes()).hexdigest()
    return files


def steps(full, mongo):
    yield "build", "make all"
    yield "functional", "make test"
    yield "review-example", "python3 -B samples/review/replay.py"
    yield "observatory", "python3 -B taylor/glassfin.py --check"
    yield "layout", "python3 -B frontend/layout/qa.py --humboldt build/humboldt --stress" + (" --mutate" if full else "")
    yield "history", "python3 -B audit/histories/replay.py --cases 3"
    yield "ports", "python3 -B audit/ports/loopback.py -v"
    if not full:
        return
    yield "canary", "make -C backend reproduce stress"
    yield "proofs", "make proofs"
    yield "schemas", "python3 -B schemas/check.py -v"
    yield "sdk", "make sdk"
    yield "reader", "python3 -B audit/reader/replay.py -v"
    yield "map", "python3 -B audit/map/replay.py -v"
    yield "browser", "python3 -B test/browser.py -v"
    chrome = os.getenv("LATTICE_CHROMIUM")
    renderer = "python3 -B audit/mesh/replay.py" + (" --chromium " + shlex.quote(chrome) if chrome else "")
    yield "mesh", renderer
    yield "inspector", renderer + " --star"
    yield "packets", "python3 -B audit/packets/replay.py --large --clients"
    yield "storage", "python3 -B audit/storage/replay.py"
    yield "envelope", "python3 -B audit/storage/limits.py"
    yield "mongo-offline", "python3 -B -m adapters.mongo.checks"
    if mongo:
        yield "mongo-live", "python3 -B -m adapters.mongo.live --mongod " + shlex.quote(mongo)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def run():
    p = ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path, help="New local output folder outside this checkout")
    p.add_argument("--full", action="store_true", help="Include external tools, proofs, browsers and intensive replays")
    p.add_argument("--mongod", help="Opt in to a disposable loopback server and crash test in --full")
    args = p.parse_args()
    dest = args.out.resolve()
    if dest.is_relative_to(ROOT) or args.mongod and not args.full:
        p.error("Use a fresh output directory outside the project, and --full for --mongod")
    dest.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", LC_ALL="C.UTF-8")
    for key in ("PYTHONOPTIMIZE","LATTICE_DB","LATTICE_ROOT","LATTICE_MONGO_URI"):
        env.pop(key, None)
    if not __debug__:
        p.error("Run with Python assertions enabled")
    before = source_manifest()
    manifest = json.dumps(before, indent=2, sort_keys=True).encode() + b"\n"
    (dest / "inputs.json").write_bytes(manifest)
    result = {"started": now(), "platform": platform.system() + " " + platform.machine(),
              "python": platform.python_version(), "full": args.full,
              "inputs": sha256(manifest).hexdigest(), "stages": []}
    elapsed = time.monotonic()
    for name, cmd in steps(args.full, str(Path(args.mongod).resolve()) if args.mongod else None):
        stamp = time.monotonic()
        print(now(), "begin", name, flush=True)
        out = dest / (name + ".log")
        try:
            with out.open("wb") as f:
                status = subprocess.run(shlex.split(cmd), cwd=ROOT, env=env, stdout=f,
                                        stderr=subprocess.STDOUT, timeout=1200).returncode
        except subprocess.TimeoutExpired:
            status = "timeout"
        except OSError as exc:
            status = type(exc).__name__
        stage = {"stage": name, "exit": status, "seconds": round(time.monotonic() - stamp, 3),
                 "sha256": sha256(out.read_bytes()).hexdigest() if out.exists() else None}
        result["stages"].append(stage)
        print(now(), "end", name, status, stage["seconds"], flush=True)
        if status != 0 and name == "build":
            break
    result["finished"] = now()
    result["elapsed"] = round(time.monotonic() - elapsed, 3)
    result["inputs_unchanged"] = source_manifest() == before
    result["failed"] = [s["stage"] for s in result["stages"] if s["exit"] != 0]
    (dest / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    return 1 if result["failed"] or not result["inputs_unchanged"] else 0


if __name__ == "__main__":
    sys.exit(run())
