"""Replay the desktop half of the interchange and compare both builds to the receipts."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def check(data, key):
    actual = sha256(data).hexdigest()
    if actual != expected[key]:
        raise SystemExit(f"Unexpected bytes for {key}: {actual}")
    print(actual, key)


def replay(folder):
    def run(db, *args):
        return subprocess.check_output([sys.executable, ROOT / "lattice", "--db", folder / db, *args])

    run("send.sqlite", "init", "--sample", "observatory")
    original = run("send.sqlite", "export")
    check(original, "outbound.json")
    (folder / "outbound.json").write_bytes(original)
    run("transfer.sqlite", "import", folder / "outbound.json")
    run("transfer.sqlite", "bird-pack", "paper", folder / "sheet.txt")
    sheet = (folder / "sheet.txt").read_bytes()
    check(sheet, "review.txt")
    if sheet != (ROOT / "ports/tailorbird/review.txt").read_bytes():
        raise SystemExit("Bundled sheet differs")
    run("transfer.sqlite", "rename", "Linux return")
    result = run("transfer.sqlite", "export")
    check(result, "return.json")
    before = json.loads(original)
    before["generation"] += 1
    before["name"] = "Linux return"
    if before != json.loads(result):
        raise SystemExit("Unexpected workspace change")
    (folder / "return.json").write_bytes(result)
    target = "Linux return 记录.sqlite"
    run(target, "import", folder / "return.json")
    run(target, "verify")
    if result != run(target, "export"):
        raise SystemExit("Return changed on import")


if __name__ == "__main__":
    expected = {name: digest for digest, name in
                (line.split() for line in (HERE / "interchange.sha256").read_text("ascii").splitlines())}
    native = "lattice.dll" if os.name == "nt" else "liblattice.so"
    subprocess.run([sys.executable, ROOT / "backend/qa/identity.py", ROOT / "backend/build" / native],
                   check=True)
    for name in expected:
        if name.endswith(".hb"):
            check((ROOT / "build" / name).read_bytes(), name)
    with tempfile.TemporaryDirectory() as directory:
        replay(Path(directory))
    print("Desktop replay passed")
