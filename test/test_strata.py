"""Verify synthetic Strata geometry, clock boundaries and the one stale pin."""
from collections import Counter
import csv
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from core.document import encoded
from core.handoff import check_packet
from core.placement import placement
from core.query import packet
from core.sample import sample
from core.temporal import slice_graph
from core.workspace import View, apply, compare


ROOT = Path(__file__).resolve().parents[1]
DRAFT = "Survey draft"
CORRECTED = "Depth correction"


def coordinates(r):
    return tuple(r["facts"][field + " (cm)"] for field in ("East", "South", "Depth"))


class Strata(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = sample("strata")
        cls.live = View(cls.doc)
        with (ROOT / "taylor/strata.csv").open(encoding="utf-8", newline="") as f:
            cls.table = list(csv.DictReader(f))

    def test_repeatable_export_both_drivers(self):
        expected = encoded(self.doc)
        with tempfile.TemporaryDirectory() as d:
            for ext in ("sqlite", "json"):
                base = [sys.executable, ROOT / "lattice", "--db", f"cave.{ext}"]
                subprocess.check_output([*base, "init", "--sample", "strata"], cwd=d)
                self.assertEqual(subprocess.check_output([*base, "export"], cwd=d), expected)

    def test_control_points_and_inverse_map(self):
        self.assertEqual(len(self.table), 12)
        self.assertEqual(len(self.live.keys), 2318)
        for row in self.table:
            r = self.live.get(row["id"])
            self.assertEqual((r["title"], r["kind"]), (row["name"], "Station"))
            self.assertIn(row["feature"], r["body"])
            self.assertEqual(coordinates(r), tuple(100 * int(row[k]) for k in ("east", "south", "depth")))
        positions = set()
        for r in self.doc["revisions"]:
            pos, malformed = placement(r)
            self.assertFalse(malformed)
            self.assertIsNotNone(pos)
            self.assertEqual(pos["featured"], r["kind"] == "Station")
            xyz = tuple(pos["xyz"])
            self.assertNotIn(xyz, positions)
            positions.add(xyz)
            x, y, z = xyz
            for recovered, expected in zip((8000*x, 8000*y, 4500*z + 4500), coordinates(r), strict=True):
                self.assertAlmostEqual(recovered, expected)
        self.assertEqual(len(positions), 2319)
        for axis in zip(*positions):
            self.assertLess(min(axis), -.75)
            self.assertGreater(max(axis), .75)

    def test_predecessors_and_adjacent_profiles(self):
        self.assertEqual(len(self.live.links), 4343)
        for site in self.table:
            key = site["id"]
            previous = None
            for arm in "abcdefgh":
                prefix = f"{key}-{arm}-"
                for i in range(1, 25):
                    r = self.live.get(prefix + str(i))
                    self.assertEqual(r["role"], "Active" if i <= 10 else "Seed")
                    pred = {11: 4, 18: 7}.get(i, i - 1)
                    parent = prefix + str(pred) if pred else key
                    expected = {"measured from": parent}
                    if previous:
                        expected["cross section"] = previous + str(i)
                    self.assertEqual({e["type"]: e["to"] for e in r["links"]}, expected)
                    cm = math.dist(coordinates(r), coordinates(self.live.get(parent)))
                    self.assertTrue(100 < cm < 220, r["id"])
                previous = prefix

    def test_shifts_add_four_complete_traverses(self):
        active = {"arch-tip", *(row["id"] for row in self.table)}
        for shift in range(1, 25):
            level, arm = divmod(shift - 1, 8)
            for station in self.table[4 * level:4 * level + 4]:
                active.update(f"{station['id']}-{'abcdefgh'[arm]}-{i}" for i in range(1, 25))
            if shift == 8:
                active.add("arch-card")
            frame = slice_graph(self.doc, tick=shift)
            self.assertEqual({n["id"] for n in frame["nodes"]}, active)
            self.assertEqual(frame["omitted"], 0)
            risk = {n["id"]: n["risk"] for n in frame["nodes"] if n["risk"]}
            self.assertEqual(risk, {"arch-card": 1} if shift >= 8 else {})
        for shift in (0, 25):
            self.assertEqual(slice_graph(self.doc, tick=shift)["nodes"], [])

    def test_world_and_edit_order_tell_different_stories(self):
        self.assertEqual(compare(self.doc, DRAFT, CORRECTED),
                         [dict(id="arch-tip", before=1, after=2, wasUnsettled=False, unsettled=False)])
        self.assertEqual(compare(self.doc, CORRECTED), [])
        for frame, version in ((slice_graph(self.doc, tick=1), 2), (slice_graph(self.doc, step=2318), 1),
                               (slice_graph(self.doc, step=2319), 2)):
            self.assertEqual(next(n["version"] for n in frame["nodes"] if n["id"] == "arch-tip"), version)
        self.assertEqual(Counter(e["source"] for e in self.live.links if e["drift"]), {"arch-card": 1})
        for lock, height, warnings in ((DRAFT, 440, 0), (CORRECTED, 360, 1), (None, 360, 1)):
            v = View(self.doc, lock)
            floor, crown = coordinates(v.get("cu")), coordinates(v.get("arch-tip"))
            self.assertEqual(floor[:2], crown[:2])
            self.assertEqual(floor[2] - crown[2], height)
            p = packet(v, "arch-card")
            self.assertEqual(check_packet(p, against=self.doc)["warnings"], warnings)
            self.assertEqual({r["id"]: r["version"] for r in p["inputs"]}, {"arch-tip": 1, "cu": 1})
        # A mechanical repair clears the warning and preserves the obsolete label.
        new, _ = apply(self.doc, [dict(op="repair", id="arch-card")], self.doc["generation"])
        p = packet(View(new), "arch-card")
        self.assertEqual(check_packet(p, against=new)["warnings"], 0)
        self.assertIn("4.4 m", p["output"]["body"])
        self.assertEqual(next(coordinates(r)[2] for r in p["inputs"] if r["id"] == "arch-tip"), 1140)
