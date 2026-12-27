"""Check the shape and comparability of saved runs and reproduce the summary."""
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
BASE, FINAL = "b723838", "cceb6cb"
CASES = {"dense": (1000,200000), "wide": (25000,0), "array": (1,0)}
JOBS = {"show":3, "compare":3, "trace":3, "graph":1, "openingDigest":3, "loadAndShow":1, "rename":1}


def read(name):
    return [json.loads(r) for r in (HERE/name).read_text(encoding="utf-8").splitlines()]


def summarize():
    if not __debug__:
        raise SystemExit("Enable assertions for evidence checks")
    runs = read("scale.ndjson")
    assert len(runs) == len(CASES)*4
    refs = {}
    for case, size in CASES.items():
        rows = [r for r in runs if r["case"] == case]
        assert {(r["checkout"],r["iteration"]) for r in rows} == {
            (checkout, i) for checkout in [BASE,FINAL] for i in [1,2]}
        assert all((r["records"],r["edges"]) == size for r in rows)
        assert len({r["source"] for r in rows}) == 1
        assert all([j["job"] for j in r["runs"]] == list(JOBS) for r in rows)
        for key, times in JOBS.items():
            values = {BASE:[], FINAL:[]}
            results = set()
            for r in rows:
                job = next(j for j in r["runs"] if j["job"] == key)
                assert len(job["processMs"]) == len(job["elapsedMs"]) == times
                assert min(job["processMs"] + job["elapsedMs"]) >= 0
                results.add(job["result"])
                values[r["checkout"]].extend(job["processMs"])
            assert len(results) == 1
            if key == "graph":
                refs[case] = rows[0]["source"], results.pop()
            print(case, key, "CPU ms", *(f"{median(series):.3f}" for series in values.values()))
    pairs = read("paired_graph.ndjson")
    assert [row["case"] for row in pairs] == ["dense", "wide"]
    for row in pairs:
        case = row["case"]
        assert refs[case] == (row["source"], row["graph"])
        assert [(s["pair"], s["label"]) for s in row["samples"]] == [
            (i, label) for i in range(1,13) for label in (("old","new") if i%2 else ("new","old"))]
        values = {name:[(s["viewCpuUs"]+s["graphCpuUs"])/1000 for s in row["samples"] if s["label"] == name]
                  for name in ("old", "new")}
        delta = [b-a for a,b in zip(values["old"],values["new"],strict=True)]
        print(case, "pair delta CPU ms", f"{median(delta):.3f}", "increased", sum(x>0 for x in delta), "of 12")


if __name__ == "__main__":
    summarize()
