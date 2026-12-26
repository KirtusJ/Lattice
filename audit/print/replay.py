"""Check the direct and forwarded guidance for two revisions of the same printing task."""
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
import json
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def check(value, name):
    if not value:
        raise ValueError(name)


def run(db, *args):
    return subprocess.check_output([ROOT / "lattice", "--db", db, *args], timeout=20)


def untimed(doc):
    obj = deepcopy(doc)
    for record in obj["revisions"] + obj["locks"]:
        del record["created"]
    return obj


def test(tmp, ext):
    db = tmp / ("imported." + ext)
    new = tmp / ("rebuilt." + ext)
    saved = HERE / "night-ferry.json"
    run(db, "import", saved)
    check(run(db, "export") == saved.read_bytes(), "import changed contents")
    run(new, "init", "Night ferry")
    run(new, "apply", HERE / "changes.json")
    check(untimed(json.loads(run(new, "export"))) == untimed(json.loads(saved.read_bytes())),
          "batch did not reproduce the workspace apart from creation times")
    first = None
    for name, lock, expected in [
            ("first", ["--lock", "First proof"], [("desk", 1)]),
            ("next", [], [("desk", 1), ("studio", 2)])]:
        file = HERE / (name + ".packet.json")
        packet = run(db, "packet", "proof", *lock)
        check(packet == file.read_bytes(), "packet changed " + name)
        data = json.loads(packet)
        check(not data["warnings"], "unexpected revision warning")
        check([(g["id"], g["depth"]) for g in data["guidance"]] == expected, "wrong guidance")
        check([x["id"] for x in data["inputs"]] == ["desk", "etching", "studio"], "missing input")
        checked = json.loads(run(db, "check-packet", file, "--against", "--sha256", data["sha256"]))
        check(checked["ok"] and checked["receiptMatched"], "failed source comparison")
        html = tmp / (name + "." + ext + ".html")
        run(db, "report", file, html)
        check(html.read_bytes() == (HERE / (name + ".html")).read_bytes(), "reader changed")
        if first is None:
            first = data
        else:
            check(first["inputs"] == data["inputs"], "cited revision changed")
            old = deepcopy(first["output"])
            before = next(l for l in old["links"] if l["to"] == "etching")
            check(not before["propagate"], "initial opt-in")
            before["propagate"] = True
            for k in ("version", "parent", "created"):
                old[k] = data["output"][k]
            check(old == data["output"], "additional editorial change")
        print(ext, name, "source, packet, reader and forwarding matched")


if __name__ == "__main__":
    with TemporaryDirectory() as root:
        for store in ("sqlite", "json"):
            test(Path(root), store)
