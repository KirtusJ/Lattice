"""Check retained job outputs and writer/read totals without executing any logged command."""
import csv
import hashlib
import json
import re
import statistics
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RED = {
    "baseline": {"native/proofs": 2, "native/scaleGrid": 1},
    "interim": {"chromium/tour": 1, "firefox/tour": 1},
    "wjoint": {"native/judgments": 1, "native/stressmenu": 1,
               "chromium/volume_time": 1, "firefox/volume_time": 1,
               "chromium/volume_picking": 1},
    "product7": {},
}


def jobs(run, root=HERE):
    with (root / (run + ".tsv")).open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    cases = {r["suite"] + "/" + r["case"]: r for r in rows}
    counts = Counter(r["suite"] for r in rows)
    assert len(cases) == len(rows)
    size, browsers = (30, 25) if run in ("baseline", "interim") else (34, 31)
    assert counts == dict(native=size, chromium=browsers, firefox=browsers), counts
    assert {k: int(v["status"]) for k, v in cases.items() if v["status"] != "0"} == RED[run]
    for suite in counts:
        expected = [r for r in rows if r["suite"] == suite and
                    (run == "product7" or r["status"] != "0")]
        if not expected:
            continue
        data = (root / f"{run}-{suite}.txt").read_bytes()
        parts = re.split(rb"(?m)^### ([\w-]+)\n", data)
        assert not parts[0] and len(parts) == 1 + 2 * len(expected)
        for i, r in enumerate(expected):
            name, content = parts[1 + i * 2:3 + i * 2]
            assert name.decode() == r["case"]
            if i + 1 < len(expected):
                assert content.endswith(b"\n")
                content = content[:-1]
            assert hashlib.sha256(content).hexdigest() == r["logSHA256"], name
    print(run, len(rows), "jobs,", len(RED[run]), "recorded failures")
    return set(cases)


def race(name, total):
    history = [json.loads(x) for x in (HERE / name).read_text(encoding="utf-8").splitlines()]
    assert [x["rounds"] for x in history] == [*range(60, total + 1, 60), total]
    assert history[-1]["seconds"] >= 2 * total
    previous = Counter()
    for row in history:
        stats, n = Counter(row["stats"]), row["rounds"]
        assert stats >= previous and stats["oldRootRefused"] == n
        previous = stats
        for driver in ("sqlite", "document"):
            def pair(operation):
                return tuple(stats[f"{driver}/{operation}/{code}"] for code in (200, 409))
            assert pair("http") == pair("disk")[::-1]
            assert sum(pair("http")) == n // 2
            assert sum(pair("read")) == 2 * n
    print(name, total, "writer pairs and", total * 4, "concurrent reads")


def times():
    with (HERE / "paired.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 20
    by = {(int(r["trial"]), r["build"]): r for r in rows}
    for key in ("readMs", "diagnosticsMs", "renameMs"):
        a, b = [[float(by[i, build][key]) for i in range(10)]
                for build in ("previous", "workbench")]
        print(key, "previous, workbench, paired difference",
              *(round(statistics.median(s), 3) for s in (a, b, [y-x for x, y in zip(a, b)])))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    before, interim, joint, final = map(jobs, RED)
    assert before == interim and before < joint == final
    race("first-race.ndjson", 360)
    race("host-race.ndjson", 840)
    times()
