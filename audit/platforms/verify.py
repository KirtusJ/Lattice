"""Verify the platform manifest against a complete Git checkout."""
from hashlib import sha256
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
NAME = "audit/platforms/SHA256SUMS"


def verify():
    names = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")[:-1]
    names.remove(NAME)
    lines = (ROOT / NAME).read_text("utf8").splitlines()
    if len(lines) != len(names):
        raise SystemExit("Manifest file count differs")
    for path, line in zip(names, lines):
        digest = sha256((ROOT / path).read_bytes()).hexdigest()
        if line != f"{digest}  {path}":
            raise SystemExit(f"Manifest differs at {path}")
    print(f"Verified {len(lines)} tracked files. The manifest excludes itself.")


if __name__ == "__main__":
    verify()
