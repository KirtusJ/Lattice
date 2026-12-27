"""Repeat the ruler workload in independent Chromium instances, at most three."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
GRID = ["audit/virgo/reader/fit.py","chromium","docs/example/Virgo.html","--grid"]
PAIRS = ["audit/virgo/reader/pairs.py","chromium"]


def run(command):
    start = time.monotonic()
    try:
        result = subprocess.run([sys.executable,"-B",*command],cwd=HERE.parents[2],
                                capture_output=True,text=True,timeout=180)
    except subprocess.TimeoutExpired:
        return dict(command=command,status="timeout")
    data = dict(command=command,status=result.returncode,seconds=round(time.monotonic()-start,2),
                output=result.stdout.strip().splitlines()[-8:])
    if result.returncode:
        data["failure"] = result.stderr.strip().splitlines()[-1]
    return data


if __name__ == "__main__":
    bad = 0
    for commands in ([GRID,PAIRS],[GRID,GRID,PAIRS]):
        with ThreadPoolExecutor(len(commands)) as pool:
            rows = list(pool.map(run,commands))
        print(json.dumps(rows),flush=True)
        bad += sum(row['status']!=0 for row in rows)
    raise SystemExit(bad)
