"""Temporal projection challenge. Run with python3 -B audit/volume/replay_time.py."""
from collections import Counter
import json
from pathlib import Path
import random
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core.document import blank, validate
from core.query import query
from audit.volume.replay_integrity import generate


def tags(doc, seed):
    """Record the intended interval before encoding the component."""
    rng = random.Random(seed ^ 909)
    answers = {}
    for r in doc["revisions"]:
        choice = rng.randrange(6)
        start = rng.randrange(-3, 4)
        end = start + rng.randrange(3)
        tag = dict(type="lattice/time/v1", start=start, end=end)
        if choice == 0:
            r["components"] = [dict(type="other", start=2, end=-1)]
        elif choice == 1:
            r["components"] = [dict(tag, start=False)]
        elif choice == 2:
            r["components"] = [tag.copy(), tag.copy()]
        else:
            r["components"] = [{"note": "tick"}, tag]
        answers[r["id"], r["version"]] = ([start, end] if choice >= 3 else None, choice in (1, 2))
    return answers


def check(doc, expected_spans, selector, count):
    """Compute exact pin membership and all-pairs distances from raw records."""
    answer = query(doc, dict(query="slice", **selector))
    mode = next(iter(selector), "live")
    k = selector.get("step", len(doc["revisions"]))
    index = {(r["id"], r["version"]): r for r in doc["revisions"][:k]}
    state = doc["locks"][0] if mode == "lock" else doc
    if mode == "step":
        heads = {key: max(v for j, v in index if j == key) for key, _ in index}
    else:
        heads = dict(state["heads"])
    if mode == "tick":
        for item in list(heads.items()):
            interval = expected_spans[item][0]
            if interval and selector["tick"] not in range(interval[0], interval[1] + 1):
                del heads[item[0]]
    found = {r["id"]: r for r in answer["nodes"]}
    assert [(r["id"], r["version"]) for r in answer["nodes"]] == sorted(heads.items())
    assert answer["mode"] == mode and answer["generation"] == doc["generation"]
    assert all(answer[key] == selector.get(key) for key in ("step", "tick", "lock"))
    if mode == "step" and k:
        assert all(answer["event"][key] == doc["revisions"][k - 1][key]
                   for key in ("id", "version", "title", "created", "parent"))
    else:
        assert answer["event"] is None

    bad, shown, missing = set(), [], Counter()
    for src, version in sorted(heads.items()):
        row = index[src, version]
        assert (found[src]["span"], found[src]["spanError"]) == expected_spans[src, version]
        assert all(found[src][key] == row[key] for key in ("kind", "role", "created", "title"))
        assert found[src]["unsettled"] is (None if mode == "step" else src in state["unsettled"])
        for pin in row["links"]:
            dst = pin["to"]
            if dst not in heads or (dst, pin["version"]) not in index:
                missing[src] += 1
                if mode == "step":
                    bad.add(src)
                continue
            no_canon = None if mode == "step" else dst in state["unsettled"]
            drift = 0 if pin["version"] == heads[dst] else (2 if row["role"] == "Catalyst" else 1)
            if no_canon or drift:
                bad.add(src)
            shown.append(dict(pin, source=src, head=heads[dst], noCanon=no_canon, drift=drift))
    assert answer["edges"] == shown
    assert answer["omitted"] == sum(missing.values())
    # All-pairs path lengths give a comparator distinct from native reverse BFS.
    paths = {(a, b): 0 if a == b else 100 for a in heads for b in heads}
    for e in shown:
        if e["source"] != e["to"]:
            paths[e["source"], e["to"]] = 1
    for middle in heads:
        for a in heads:
            for b in heads:
                paths[a, b] = min(paths[a, b], paths[a, middle] + paths[middle, b])
    for key, r in found.items():
        assert r["outside"] == missing[key]
        assert r["incoming"] == sum(e["to"] == key for e in shown)
        assert r["outgoing"] == sum(e["source"] == key for e in shown)
        assert r["risk"] == min((1 + paths[key, b] for b in bad if paths[key, b] < 100), default=0)
    count[mode] += 1
    count["nodes"] += len(heads)
    count["edges"] += len(shown)
    count["omitted"] += sum(missing.values())
    count["malformed"] += sum(n["spanError"] for n in found.values())


def matrix():
    count = Counter()
    for seed in range(7600, 7664):
        doc = generate(seed)
        answers = tags(doc, seed)
        validate(doc)
        original = json.dumps(doc)
        for selector in ([{}, dict(lock="Prior")] + [dict(step=k) for k in range(25)]
                         + [dict(tick=t) for t in range(-4, 7)]):
            try:
                check(doc, answers, selector, count)
            except AssertionError as error:
                raise AssertionError((seed, selector)) from error
        assert json.dumps(doc) == original
    print("64 workspaces", dict(count), flush=True)


def capacity(dense):
    doc = blank("Capacity")
    size = 500 if dense else 25000
    for i in range(size):
        links = range(400) if dense else ([i - 1] if i else [])
        row = dict(id=str(i), title=str(i), version=1, parent=None, kind="Note", role="Active",
                   created="2026-12-26T00:00:00Z", author="QA", body="", payload=None, facts={},
                   components=[dict(type="lattice/time/v1", start=0, end=i % 2)],
                   rules=dict(use=[], avoid=[]), links=[
                       dict(to=str(j), version=1, type="d", propagate=False) for j in links])
        doc["revisions"].append(row)
        doc["heads"][str(i)] = 1
    validate(doc)
    cases = [({}, size, 200000 if dense else size - 1, 0),
             (dict(step=200), 200, 40000 if dense else 199, 40000 if dense else 0),
             (dict(tick=1), size // 2, 50000 if dense else 0, 50000 if dense else size // 2),
             (dict(tick=2), 0, 0, 0)]
    for selector, n, edges, outside in cases:
        start = perf_counter()
        result = query(doc, dict(query="slice", **selector))
        elapsed = perf_counter() - start
        assert (len(result["nodes"]), len(result["edges"]), result["omitted"]) == (n, edges, outside)
        assert all(r["risk"] == int(dense and "step" in selector) for r in result["nodes"])
        print("dense" if dense else "chain", selector, n, edges, outside, round(elapsed, 4), flush=True)
        del result


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Re-run with assertions enabled")
    matrix()
    capacity(False)
    capacity(True)
