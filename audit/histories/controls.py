"""Run the same prefix on disposable source variants, one change at a time."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

# Each replacement applies only to a private copy under a temporary directory.
VARIANTS = [
    ("discard source comparison", "handoff", 'if against is not None:', 'if False:'),
    ("lose SQL forwarding", "storage", 'e["type"], e["propagate"]', 'e["type"], False'),
    ("ignore fork base", "workspace", 'get_version(draft, key, op.get("base"))',
     'get_version(draft, key)'),
    ("select restores canon", "workspace", 'heads[key] = v\n            receipts.append(op)',
     'heads[key] = v\n            draft["unsettled"] = []\n            receipts.append(op)'),
    ("repair all links", "workspace", 'if targets is None or dest in targets:', 'if True:'),
    ("repair self to parent", "workspace", 'counters[key] + 1 if dest == key else heads[dest]', 'heads[dest]'),
    ("group cites prior selections", "workspace", 'future.get(dest, heads[dest])', 'heads[dest]'),
    ("accept stale writer", "workspace", '0) == doc["generation"]', '0) <= doc["generation"]'),
    ("permit future pin", "workspace", 'or target in index,', 'or True,'),
    ("permit duplicate relation", "document", '(dest, rel) not in seen,', 'True,'),
    ("ignore no canon", "workspace", 'noCanon=dest in self.unsettled', 'noCanon=False'),
    ("use live heads at locks", "workspace", 'self.state = at(doc, lock)', 'self.state = doc'),
    ("all links forward", "workspace", 'if not guidance or e["propagate"]:', 'if True:'),
    ("suppress direct protocol", "workspace", 'if self.index[target]["kind"] == "Protocol":',
     'if self.index[target]["kind"] == "Protocol" and e["propagate"]:'),
    ("drop absent selection warning", "query", 'or view.heads.get(k) != v:',
     'or (k in view.heads and view.heads.get(k) != v):'),
    ("reverse packet inputs", "query", '"inputs": inputs,', '"inputs": inputs[::-1],'),
    ("accept short budget", "query", '>= size, f"Complete packet', '>= size-1, f"Complete packet'),
]


def run(root):
    process = subprocess.run([sys.executable, "-B", HERE / "replay.py", "--app", root, "--steps", "0"],
                             capture_output=True, text=True, timeout=60)
    if process.stderr:
        raise RuntimeError(process.stderr)
    events = [json.loads(row) for row in process.stdout.splitlines()]
    return process.returncode, events[0]["app"], events[-1]


def main():
    failures = 0
    with TemporaryDirectory(prefix="history-control-") as tmp:
        root = Path(tmp)
        for item in ("backend", "build"):
            (root / item).symlink_to(ROOT / item, target_is_directory=True)
        shutil.copytree(ROOT / "core", root / "core", ignore=shutil.ignore_patterns("__pycache__"))
        rc, app, result = run(root)
        if rc or result["event"] != "finish":
            raise RuntimeError(result)
        print(json.dumps(dict(control="unchanged", result="pass", app=app, prefix=result["predictions"])))
        for label, module, old, replacement in VARIANTS:
            source = root / "core" / (module + ".py")
            baseline = source.read_text()
            if baseline.count(old) != 1:
                raise RuntimeError(f"Ambiguous replacement in {module} for {label}")
            source.write_text(baseline.replace(old, replacement))
            rc, mutated, outcome = run(root)
            source.write_text(baseline)
            if mutated == app or outcome["event"] not in ("finish", "difference"):
                raise RuntimeError(outcome)
            difference = rc == 1 and outcome["event"] == "difference"
            failures += int(not difference)
            fields = ("batch", "kind", "check", "expected", "observed", "driver")
            print(json.dumps(dict(control=label, result="detected" if difference else "missed", app=mutated,
                                  **{k: outcome[k] for k in fields if k in outcome})), flush=True)
    return int(failures > 0)


if __name__ == "__main__":
    sys.exit(main())
