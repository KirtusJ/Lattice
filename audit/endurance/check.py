"""Describe completed endurance runs. No imports from Lattice. Reject incomplete logs."""
from argparse import ArgumentParser
from collections import Counter
from datetime import datetime
from itertools import combinations
import json
from math import ceil
from pathlib import Path
import re
from statistics import median


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def analyze(rows):
    start, *steps, end = rows
    n = start["cycles"]
    require(start["kind"] == "start" and end["kind"] == "finish" and n >= 1, "missing boundaries")
    require(len(steps) == 2*n and end["observations"] == [n, n], "wrong count")
    stamps = [datetime.fromisoformat(r["utc"]) for r in rows]
    require(stamps == sorted(stamps), "time reversal")
    require(end["seconds"] + 0.1 >= (n - 1)*start["interval"], "short run")
    require(len(end["verified"]) == 2, "missing verifier")
    values = {}
    for offset, driver in enumerate(("sqlite", "json")):
        check = end["verified"][offset]
        require(check["driver"] == ("sqlite" if offset == 0 else "document") and check["ok"]
                and check["records"] == 17 and check["revisions"] == 18 + n
                and check["generation"] == 1+n and check["locks"] == 1+n//8,
                "verification mismatch")
        items = steps[offset::2]
        for i, row in enumerate(items, 1):
            require((row["kind"], row["driver"], row["i"], row["generation"]) ==
                    ("step", driver, i, i+1), "disordered generation")
            require(row["ms"] >= 0 and row["mcp_kib"] > 0 and row["bytes"] > 0, "measurement")
            require(re.fullmatch("[0-9a-f]{12}", row["packet"]), "packet prefix")
        ms = sorted(r["ms"] for r in items)
        rss = [r["mcp_kib"] for r in items]
        values[driver] = {"median_ms": median(ms), "p95_ms": ms[ceil(.95*n)-1], "max_ms": ms[-1],
                          "rss_kib_first": rss[0], "rss_kib_final": rss[-1], "rss_kib_max": max(rss),
                          "final_bytes": items[-1]["bytes"]}
    tags = [r["packet"] for r in steps]
    require(tags[::2] == tags[1::2], "document and SQL disagree on packet prefix")
    counts = Counter(("cli", "mcp", "http")[i % 3] for i in range(1,n+1))
    summary = {"started":start["utc"], "finished":end["utc"], "cycles":n, "seconds":end["seconds"],
               "generation":1+n, "writes_per_store":dict(counts), "lock_reads_per_store":n//4,
               "periodic_checks_per_store":n//10, "drivers":values}
    return summary, tags[::2]


def controls(rows):
    for field, bad in (("packet", "000000000000"), ("i", 5), ("generation", 0)):
        altered = [dict(r) for r in rows]
        altered[1][field] = bad
        try:
            analyze(altered)
        except ValueError:
            continue
        raise AssertionError(f"missed altered {field}")
    try:
        analyze(rows[:-1])
    except ValueError:
        return
    raise AssertionError("accepted unfinished run")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path, nargs="+")
    args = parser.parse_args()
    runs, tags, paired = {}, {}, {}
    for path in args.log:
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        require(path.stem not in runs, "log names must differ")
        runs[path.stem], tags[path.stem] = analyze(rows)
        controls(rows)
    for a, b in combinations(tags, 2):
        n = min(len(tags[a]), len(tags[b]))
        require(tags[a][:n] == tags[b][:n], f"packet disagreement in {a}, {b}")
        paired[a+" / "+b] = n
    print(json.dumps({"runs":runs, "matched_prefix_pairs":paired}, indent=2))
