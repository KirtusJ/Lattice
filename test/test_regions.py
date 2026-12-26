"""Public-frame checks. Intentionally avoid the index's internal tree."""
from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path
import unittest
from unittest.mock import patch

from core.document import Fault, blank, digest, encoded
from core.placement import PLACE_TAG
from core.regions import Regions, SECTION_TAG
from core.workspace import View, apply


def put(key, path=None, **extra):
    parts = [] if path is None else [dict(type=SECTION_TAG, path=path)]
    return dict(op="create", id=key, title="Leaf " + key, components=parts, **extra)


def make(changes):
    doc = blank("Probe")
    if changes:
        doc, _ = apply(doc, changes, 0, lambda: "2026-12-26T00:00:00Z")
    return doc


def check(test, doc, frames, lock=None):
    """Traverse exported objects, using revision links directly as the pair oracle."""
    state = doc if lock is None else next(l for l in doc["locks"] if l["name"] == lock)
    heads = state["heads"]
    selected = {r["id"]: r for r in doc["revisions"] if heads.get(r["id"]) == r["version"]}
    snapshot = digest(doc)
    queue = [("root", [], len(heads))]
    visited, records = {}, set()
    while queue:
        key, trail, count = queue.pop()
        test.assertNotIn(key, visited)
        f = frames.frame(key)
        visited[key] = encoded(f)
        test.assertEqual(set(f), set(("snapshot generation name key title kind parent trail "
                                     "count groups nodes edges omitted").split()))
        test.assertEqual(f["snapshot"], snapshot)
        test.assertEqual(f["generation"], doc["generation"])
        test.assertEqual(f["key"], key)
        test.assertEqual(f["name"], doc["name"])
        test.assertEqual(f["trail"], trail)
        test.assertEqual(f["parent"], trail[-1]["key"] if trail else None)
        test.assertEqual(f["count"], count)
        nodes, groups = f["nodes"], f["groups"]
        test.assertEqual(count, len(nodes) + sum(g["count"] for g in groups))
        test.assertLessEqual(len(nodes) + len(groups), 16)
        xy = set()
        for item in nodes + groups:
            x, y, z = item["xyz"]
            test.assertTrue(max(abs(x), abs(y), abs(z)) <= 1)
            test.assertNotIn((x, y), xy)
            xy.add((x, y))
        for group in groups:
            test.assertEqual(set(group), {"key", "title", "kind", "count", "xyz"})
            test.assertTrue(0 < group["count"] <= count)
            child = frames.frame(group["key"])
            test.assertEqual((child["title"], child["kind"]), (group["title"], group["kind"]))
            queue.append((group["key"], trail + [dict(key=key, title=f["title"])], group["count"]))
        ids = {r["id"]: i for i, r in enumerate(nodes)}
        expected = set()
        pins = 0
        for i, node in enumerate(nodes):
            test.assertEqual(set(node), set("id version title role risk unsettled xyz".split()))
            k = node["id"]
            test.assertNotIn(k, records)
            records.add(k)
            record = selected[k]
            for attr in ("version", "title", "role"):
                test.assertEqual(node[attr], record[attr])
            test.assertEqual(node["unsettled"], k in state["unsettled"])
            for link in record["links"]:
                pins += 1
                if link["to"] in ids:
                    expected.add((i, ids[link["to"]]))
        test.assertEqual(f["edges"], sorted(map(list, expected)))
        test.assertEqual(f["omitted"], pins - len(expected))
    test.assertEqual(records, set(heads))
    for k, data in reversed(visited.items()):
        test.assertEqual(encoded(frames.frame(k)), data)
    return visited


class Index(unittest.TestCase):
    def run_index(self, doc, lock=None):
        tree = Regions(View(doc, lock), digest(doc))
        check(self, doc, tree, lock)
        return tree

    def test_empty_and_bound(self):
        for size in (0, 1, 2, 6, 7, 10, 11, 15, 16, 17, 256, 257):
            doc = make([put("n" + str(i)) for i in range(size)])
            root = self.run_index(doc).frame()
            self.assertEqual(root["title"], "No sections")
            self.assertEqual(len(root["nodes"]), size if size <= 16 else 0)

    def test_path_semantics(self):
        changes = [put("top", []), put("absent"), put("unnamed", [None]),
                   put("named", ["Unnamed section"]), put("next", [None, "Branch"])]
        for i, bad in enumerate(([""], [" leading"], ["trailing "], ["a\u202eb"], ["a\nb"],
                                 [1], [False], [{}], "X", ["z"] * 257, ["z" * 49])):
            changes.append(put("bad" + str(i), bad))
        dup = put("dup", [])
        dup["components"] *= 2
        future = put("future", [])
        future["components"][0]["other"] = True
        root = self.run_index(make(changes + [dup, future])).frame()
        self.assertEqual([r["id"] for r in root["nodes"]], ["top"])
        groups = {g["kind"]: g for g in root["groups"]}
        self.assertEqual({k: g["count"] for k, g in groups.items()},
                         dict(unnamed=2, authored=1, unsectioned=1, invalid=13))
        self.assertEqual(groups["unnamed"]["title"], "Unnamed section")

    def test_no_hidden_targets(self):
        doc = make([put("HIDDEN", ["Survey", "RESTRICTED"]),
                    put("visible", [], links=[dict(to="HIDDEN")])])
        tree = self.run_index(doc)
        data = encoded(tree.frame())
        self.assertNotIn(b"HIDDEN", data)
        self.assertNotIn(b"RESTRICTED", data)
        self.assertIn(b"Survey", data)
        self.assertEqual(tree.frame()["omitted"], 1)

    def test_pins_and_locks(self):
        doc = make([put("a", ["Old"]), put("b", [], links=[dict(to="a"), dict(to="b"),
                                                            dict(to="a", type="second")]),
                    dict(op="lock", name="Then"),
                    dict(op="revise", id="a", components=[dict(type=SECTION_TAG, path=[])]),
                    dict(op="canon", id="b", chosen=False), put("c", ["New"])])
        past = self.run_index(doc, "Then")
        live = self.run_index(doc)
        self.assertEqual(live.frame()["omitted"], 1)
        self.assertEqual(past.frame()["omitted"], 2)
        self.assertEqual(next(n["risk"] for n in live.frame()["nodes"] if n["id"] == "b"), 1)
        old = past.frame()["groups"][0]["key"]
        for bad in (old, None, [], {}, 1, True, "", "X" * 65):
            with self.assertRaises(Fault):
                live.frame(bad)
        self.assertEqual(past.frame(old)["nodes"][0]["version"], 1)

    def test_partition_version(self):
        doc = make([put("a", ["Survey"])])
        key = self.run_index(doc).frame()["groups"][0]["key"]
        with patch("core.regions.PARTITION", "different grouping"):
            changed = self.run_index(doc)
            with self.assertRaises(Fault):
                changed.frame(key)

    def test_keep_authored_outlines_when_they_fit(self):
        for count in (9, 11, 15):
            changes = [put(f"n{i}", [f"Region {i}"]) for i in range(count)]
            changes += [put(f"top{i}", []) for i in range(16 - count)]
            f = self.run_index(make(changes)).frame()
            self.assertEqual([g["kind"] for g in f["groups"]], ["authored"] * count)

    def test_dense_ends(self):
        changes = [put("ridge" + str(i), ["step"] * i) for i in range(257)]
        changes += [put("top" + str(i), ["group" + str(i)]) for i in range(290)]
        changes += [put("deep" + str(i), ["step"] * 256) for i in range(370)]
        tree = self.run_index(make(changes))
        self.assertGreaterEqual(max(len(tree.frame(k)["trail"]) for k in
                                    check(self, make(changes), tree)), 256)
        self.assertTrue(any(g["kind"] == "page" for g in tree.frame()["groups"]))

    def test_fold_empty_corridor(self):
        tree = self.run_index(make([put("a", ["layer"] * 256)]))
        self.assertIn(" › ", tree.frame()["groups"][0]["title"])

    def test_equal_coordinates_preserve_interleaved_pairs(self):
        changes = []
        for i in range(32):
            edges = [dict(to=f"n{i - 16:02}")] if i >= 16 else []
            change = put(f"n{i:02}", links=edges)
            change["components"] = [dict(type=PLACE_TAG, xyz=[0, 0, 0], featured=False)]
            changes.append(change)
        tree = self.run_index(make(changes))
        pairs = sum(len(tree.frame(g["key"])["edges"]) for g in tree.frame()["groups"])
        self.assertEqual(pairs, 16)

    def test_coincident_and_featured(self):
        changes = [put("n" + str(i)) for i in range(400)]
        for i, change in enumerate(changes):
            change["components"] = [dict(type=PLACE_TAG, xyz=[0, 0, 0], featured=i == 3)]
        doc = make(changes)
        tree = self.run_index(doc)
        root = tree.frame()
        self.assertEqual(tree.frame(root["groups"][0]["key"])["groups"][0]["title"], "Set 01.01")
        self.assertEqual([v["id"] for v in root["nodes"]], ["n3"])
        self.assertTrue(all(g["title"].startswith("Set") for g in root["groups"]))

    def test_fresh_concurrent_reads(self):
        doc = make([put("n" + str(i), [str(i % 33)]) for i in range(171)])
        tree = Regions(View(doc), digest(doc))
        answers = check(self, doc, tree)

        def visit(key):
            f = tree.frame(key)
            self.assertEqual(encoded(f), answers[key])
            for item in f["nodes"] + f["groups"]:
                item["xyz"][0] += 20
                item["title"] = "mutated"
            f["trail"].clear()
            f["groups"].clear()
            f["nodes"].clear()

        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(visit, list(answers) * 10))
        self.assertEqual(check(self, doc, tree), answers)

    def test_fault_controls(self):
        doc = make([put("a", []), put("b", ["Closed"], links=[dict(to="a")])])
        tree = Regions(View(doc), digest(doc))
        original = tree.frame
        faults = [
            lambda f: f.update(count=3),
            lambda f: f["groups"][0].update(sample="b"),
            lambda f: f.update(edges=[[0, 0]]),
            lambda f: f.update(omitted=7),
            lambda f: f["nodes"][0].update(version=5),
            lambda f: f["groups"][0].update(xyz=f["nodes"][0]["xyz"]),
            lambda f: f["nodes"].append(f["nodes"][0]),
        ]
        for mutate in faults:
            def corrupt(key, mutate=mutate):
                f = original(key)
                if key == "root":
                    mutate(f)
                return f
            with patch.object(tree, "frame", corrupt), self.assertRaises(AssertionError):
                check(self, doc, tree)

    def test_distinct_route_descriptions(self):
        if __package__:
            from .regions_routes import shape
        else:
            from regions_routes import shape
        paths = [[None, "Unnamed section"], ["Unnamed section", None],
                 ["A › B", "C"], ["A", "B › C"], ['"A"', 'Q"'], ["A", "B"]]
        expected = {"case-"+str(i): tuple(path+["R"]*7) for i, path in enumerate(paths)}
        doc = make([put(k, list(v)) for k, v in expected.items()])
        self.assertEqual(shape(doc)[0], expected)

    def test_taylor(self):
        source = Path(__file__).resolve().parents[1] / "taylor/layers.csv"
        with source.open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        stack, changes = [], []
        for i, row in enumerate(rows):
            stack = stack[:int(row["depth"])] + [row["section"]]
            links = [dict(to=f"q{i-1}")] if len(stack) > 1 else []
            changes.append(dict(put(f"q{i}", stack, links=links), title=row["question"]))
        tree = self.run_index(make(changes))
        frame = tree.frame()
        self.assertEqual(sorted(g["count"] for g in frame["groups"]), [1, 5])
        for i in (0, 1, 2, 3, 4):
            self.assertNotIn(rows[i]["question"].encode(), encoded(frame))
            group = next(g for g in frame["groups"] if g["title"] == rows[i]["section"])
            frame = tree.frame(group["key"])
            self.assertEqual(frame["nodes"][0]["title"], rows[i]["question"])
            self.assertEqual(frame["edges"], [])
