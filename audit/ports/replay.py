"""Record test names and input identities. No paths to workspaces or session data."""
from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import json
import platform
import sqlite3
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from test.test_ports import PortTests


STDIO = (
    "lattice", "core/cli.py", "core/document.py", "core/mcp_stdio.py", "core/query.py",
    "core/sample.py", "core/schema.sql", "core/storage.py", "core/workspace.py",
    "backend/mesh.py", "backend/build/liblattice.so", "test/test_ports.py", "audit/ports/replay.py",
)
WEB = (
    "core/web.py", "core/render.py", "taylor/protocols.csv", "frontend/view.txt", "build/view.hb",
    "build/humboldt", "audit/ports/loopback.py", "test/sdk_client.py",
)


def identities(paths):
    return {p: sha256((ROOT / p).read_bytes()).hexdigest() for p in paths}


def run(case):
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(case)
    methods = [test.id() for test in suite]
    result = unittest.TestResult()
    suite.run(result)
    return {"selected": methods, "ran": result.testsRun,
            "failed_assertions": [str(t) for t, _ in result.failures],
            "errors": [str(t) for t, _ in result.errors],
            "skips": [str(t) for t, _ in result.skipped],
            "ok": result.wasSuccessful() and not result.skipped and result.testsRun == len(methods)}


def main():
    parser = ArgumentParser()
    parser.add_argument("--stdio-only", action="store_true", help="Replay the pre-HTTP baseline")
    args = parser.parse_args()
    files = STDIO if args.stdio_only else STDIO + WEB
    report = {"started_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
              "system": platform.system(), "architecture": platform.machine(),
              "sha256": identities(files)}
    report["stdio"] = run(PortTests)
    ok = report["stdio"]["ok"]
    if not args.stdio_only:
        from loopback import Crossover
        report["loopback"] = run(Crossover)
        sdk = subprocess.run([sys.executable, "test/sdk_client.py"], cwd=ROOT,
                             timeout=60, capture_output=True, text=True)
        report["sdk"] = {"status": sdk.returncode, "checks": sdk.stdout.splitlines()}
        ok = ok and report["loopback"]["ok"] and sdk.returncode == 0
    report["inputs_unchanged"] = report["sha256"] == identities(files)
    print(json.dumps(report, indent=2))
    return 0 if ok and report["inputs_unchanged"] else 1


if __name__ == "__main__":
    sys.exit(main())
