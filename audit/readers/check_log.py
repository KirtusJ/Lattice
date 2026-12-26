#!/usr/bin/env python3
"""Check a completed paired replay log on stdin with no application imports."""
import json
import re
import sys
from statistics import median


def check(condition, message):
    if not condition:
        raise SystemExit(message)


rows = [json.loads(line) for line in sys.stdin]
check(len(rows) > 2, "incomplete log")
first, last = rows[0], rows[-1]
check(first["event"] == "start" and last["event"] == "pass", "missing start or pass")
check(all(x["event"] in ("sample", "controls") for x in rows[1:-1]), "unexpected event")
stores, n = first["stores"], first["cycles"]
check(last["downloads"] == 2*(n+1)*len(stores), "download count")
check(len(rows) == 2+(n+2)*len(stores), "row count")
check(last["sample_span_s"] >= n*first["interval_s"] - 0.002, "short span")
history = {}
for store in stores:
    control = [x for x in rows if x["event"] == "controls" and x["store"] == store]
    check(len(control) == 1 and control[0]["rejected"] ==
          ["added byte", "wrong revision", "stale generation"], "missing controls")
    samples = [x for x in rows if x["event"] == "sample" and x["store"] == store]
    check([x["cycle"] for x in samples] == list(range(n+1)), "missing or repeated cycle")
    history[store] = samples
    same, forks, staff = 0, 0, 0
    refresh, downloads, lag = [], [], []
    for i, row in enumerate(samples):
        k = i % 8
        phase = ["restore-v2", "unrelated", "choose-v1", "canon-on", "intervene",
                 "choose-v2", "fork-v1", "canon-off"][k] if i else "setup"
        forks += k == 6
        staff += k in (1, 4)
        head = 1 if k in (2, 3, 4) else 2+forks if k in (6, 7) else 2
        offset = {1:6, 2:8}.get(head, 106+8*(forks-1))
        same += head == 1
        check(row["generation"] == i+1 and row["phase"] == phase, "generation or phase")
        check(row["canon"] == (3 <= k <= 6) and row["head"] == head, "canon or head")
        a, b = row["cited"], row["following"]
        check((a["version"], a["offset_cm"]) == (1, 6), "lost citation")
        check((b["version"], b["offset_cm"]) == (head, offset), "lost selection")
        check((a["sha256"] == b["sha256"]) == (head == 1), "paired digest")
        check((a["engine"], b["engine"]) == (("chromium", "firefox") if store == "sqlite"
                                              else ("firefox", "chromium")), "engine pairing")
        for r in (a, b):
            check(re.fullmatch("[0-9a-f]{64}", r["sha256"]) and r["bytes"] > 0, "digest or size")
            refresh.append(r["refresh_ms"])
            downloads.append(r["download_ms"])
        lag.append(round(row["started_s"] - i*first["interval_s"], 3))
    check(max(refresh) <= 1000*first["refresh_limit_s"], "refresh bound")
    check(max(downloads) <= 1000*first["download_limit_s"], "download bound")
    check(min(lag) >= -0.002, "early sample")
    check(dict(store=store, samples=n+1, generation=n+1, forks=forks, identical_pairs=same,
               distinct_pairs=n+1-same, max_refresh_ms=max(refresh), max_download_ms=max(downloads),
               revisions=9+forks+staff) in last["summaries"], "summary mismatch")
    print(json.dumps(dict(store=store, samples=len(samples), median_refresh_ms=median(refresh),
                          max_refresh_ms=max(refresh), median_download_ms=median(downloads),
                          max_download_ms=max(downloads), max_start_lag_s=max(lag))))
if len(stores) == 2:
    for a, b in zip(history["sqlite"], history["json"]):
        check(a["cited"]["sha256"] == b["cited"]["sha256"], "cross-store citation")
        if a["head"] in (1, 2):
            check(a["following"]["sha256"] == b["following"]["sha256"], "cross-store selection")
print(json.dumps(dict(result="consistent", cycles_per_store=n, span_s=last["sample_span_s"],
                      total_downloads=last["downloads"])))
