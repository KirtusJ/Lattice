"""Challenge names and path membership independently of packing order."""
import json
from pathlib import Path
from random import Random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.document import digest, validate
from core.regions import Regions
from core.workspace import View
if __package__:
    from .test_regions import check, make, put
else:
    from test_regions import check, make, put


def decode(title):
    """Test oracle only. Consumers should retain the actual path metadata."""
    parts = []
    while title:
        if title.startswith('"'):
            segment, end = json.JSONDecoder().raw_decode(title)
            title = title[end:]
        else:
            segment = title.partition(" › ")[0]
            title = title[len(segment):]
            if segment == "Unnamed section":
                segment = None
        parts.append(segment)
        if title and not title.startswith(" › "):
            raise ValueError(title)
        title = title[3:]
    return tuple(parts)


def shape(doc):
    tree = Regions(View(doc), digest(doc))
    frames = check(unittest.TestCase(), doc, tree)
    paths, contents = {}, []
    pending = [("root", ())]
    while pending:
        key, prefix = pending.pop()
        f = json.loads(frames[key])
        contents.append((key.split(".")[-1], f["title"], f["kind"],
                         f["nodes"], f["edges"], f["omitted"]))
        for node in f["nodes"]:
            paths[node["id"]] = prefix
        for group in f["groups"]:
            kind = group["kind"]
            if kind in ("authored", "unnamed"):
                suffix = decode(group["title"])
            elif kind in ("unsectioned", "invalid"):
                suffix = (kind,)
            else:
                suffix = ()
            pending.append((group["key"], prefix + suffix))
    return paths, contents


def run(seed):
    rng = Random(seed)
    expected, changes = {}, []
    for i in range(192):
        choice = rng.randrange(8)
        key = f"node-{i}"
        if i == 0 or choice == 0:
            path = []
        elif choice == 1:
            path = None
        elif choice == 2:
            path = [False]
        elif choice == 3:
            path = [None] * rng.randrange(1, 257)
        elif choice == 4:
            path = ["radial"] * 256
        elif choice == 5:
            path = [f"bin-{i}"]
        else:
            path = [rng.choice(["a", "b", None, "c"]) for _ in range(rng.randrange(1, 30))]
        expected[key] = (("unsectioned",) if path is None else
                         ("invalid",) if path == [False] else tuple(path))
        chosen = rng.sample(range(i + 1), min(i + 1, rng.randrange(9)))
        change = put(key, path, links=[dict(to=f"node-{j}") for j in chosen])
        if rng.random() < .3:
            change["components"].append(dict(type="lattice/placement/v1",
                                             xyz=[0, 0, 0], featured=True))
        changes.append(change)
    doc = make(changes)
    doc["unsettled"] = sorted(rng.sample(list(expected), 3))
    before = digest(doc)
    actual, result = shape(validate(doc))
    if before != digest(doc) or expected != actual:
        raise ValueError(f"Path or input changed at seed {seed}")
    # These histories have one revision per ID. Permute the input rows and
    # link order, preserving directed pairs, identity, selection and sections.
    rng.shuffle(doc["revisions"])
    for r in doc["revisions"]:
        rng.shuffle(r["links"])
    if (actual, result) != shape(validate(doc)):
        raise ValueError(f"Packing depends on insertion order at seed {seed}")
    return len(result)


if __name__ == "__main__":
    seeds = range(4000, 4048)
    total = sum(map(run, seeds))
    print(f"{len(seeds)} paired sets, {192 * len(seeds)} records, {total} paired frames")
