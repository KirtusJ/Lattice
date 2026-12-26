"""Compare the built inspector against direct traversal of raw generated pins.

Run from the built checkout with python3 -B audit/volume/replay_integrity.py.
No browser, application server, or third-party modules are needed.
"""
from collections import Counter, deque
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core.document import blank, validate
from core.render import panel
from core.workspace import View


def generate(seed):
    rng = random.Random(seed)
    ids = list("abcdefgh")
    stamp = "2026-12-26T00:00:00Z"

    def selections():
        return dict(heads={k: rng.randint(1, 3) for k in ids},
                    unsettled=[k for k in ids if rng.randrange(8) == 0])

    live, archived = selections(), selections()
    rows = []
    for v in [1, 2, 3]:
        for key in ids:
            links = []
            for i in range(rng.randrange(4)):
                to = rng.choice(ids)
                pin = rng.choice([live["heads"][to], archived["heads"][to], rng.randint(1, 3)])
                links.append(dict(to=to, version=pin, type="f" + str(i),
                                  propagate=bool(rng.randrange(2))))
            rows.append(dict(id=key, version=v, title=f"record-{key}-{v}",
                             role=rng.choice(["Active", "Catalyst", "Seed"]),
                             kind="Note", created=stamp, parent=v - 1 or None,
                             links=links, rules=dict(use=[], avoid=[]), body="",
                             author="Reviewer", components=[], facts={}, payload=None))
    return dict(format="lattice/v1", name="Mesh", generation=1, revisions=rows,
                locks=[dict(name="Prior", created=stamp, **archived)], **live)


def nearest(rows, state, root):
    """Find *all* source versions at the first depth where a pin needs review."""
    todo = deque([(root, 0)])
    seen = {root}
    sources = {}
    nearest_depth = None
    while todo:
        src, depth = todo.popleft()
        if nearest_depth is not None and depth > nearest_depth:
            break
        for edge in rows[src]["links"]:
            key, v = edge["to"], edge["version"]
            if key in state["unsettled"] or v != state["heads"][key]:
                nearest_depth = depth
                sources.setdefault(src, []).append((key, v))
            if (key, v) not in seen:
                todo.append(((key, v), depth + 1))
                seen.add((key, v))
    return sources


def chain():
    # A fixed-size workload makes traversal counts reproducible even when
    # other processes share the machine and wall times vary.
    class Counted(View):
        scans = 0

        def trace(self, key, version=None, guidance=False):
            if not guidance:
                self.scans += 1
            return super().trace(key, version, guidance)

    doc = blank("Long chain")
    for i in range(24999):
        links = [dict(to=str(i - 1), version=1, propagate=False, type="depends")] if i else []
        doc["revisions"].append(dict(id=str(i), title="Node", role="Seed", kind="Note",
                                     body="", version=1, parent=None, created="2026-12-26T00:00:00Z",
                                     author="Tester", components=[], facts={}, payload=None,
                                     rules=dict(use=[], avoid=[]), links=links))
        doc["heads"][str(i)] = 1
    doc["revisions"].append(dict(doc["revisions"][-1], version=2, parent=1))
    doc["heads"]["24998"] = 2
    for unsettled in [[], ["0"]]:
        doc["unsettled"] = unsettled
        view = Counted(validate(doc))
        html = panel(view, view.graph(), "24998", 1)
        if (("class='alert" in html) != bool(unsettled) or view.scans != len(unsettled)
                or (unsettled and "data-id='1' data-version='1'" not in html)):
            raise AssertionError((unsettled, view.scans, html[:1024]))
        print("25,000 revisions", "unsettled", unsettled, "extra traces", view.scans)


def main():
    count = Counter()
    for seed in range(3721, 3753):
        raw = generate(seed)
        rows = {(r["id"], r["version"]): r for r in raw["revisions"]}
        for lock, state in [(None, raw), ("Prior", raw["locks"][0])]:
            view = View(validate(raw), lock)
            graph = view.graph()
            for root in rows:
                historical = state["heads"][root[0]] != root[1]
                expected = nearest(rows, state, root)
                kind = "direct" if root in expected else "indirect" if expected else "clean"
                html = panel(view, graph, *root)
                shown = "direct" if "Input needs review" in html else (
                    "indirect" if "Indirect change" in html else "clean")
                if shown != kind:
                    raise AssertionError((seed, lock, root, shown, kind))
                if historical and kind == "indirect":
                    match = re.search(r"class='textbtn' data-id='([^']+)' data-version='(\d+)'", html)
                    if match is None or (match[1], int(match[2])) not in expected:
                        raise AssertionError((seed, lock, root, "bad upstream route", expected))
                count[("history" if historical else "selected", kind)] += 1
    for k in sorted(count):
        print(*k, count[k])
    print("checks", sum(count.values()))


if __name__ == "__main__":
    if sys.argv[1:] == ["--chain"]:
        chain()
    else:
        main()
