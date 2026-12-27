"""Reproduce Taylor's port register, the moving fleet and the Moonwake discrepancy."""
from collections import Counter
import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from core.document import encoded
from core.handoff import check_packet
from core.query import packet, query
from core.sample import sample
from core.temporal import slice_graph
from core.workspace import View, apply


ROOT = Path(__file__).resolve().parents[1]
TALLY = "landing-15-lantern-reach"
BASELINE = "Before recount"


def targets(record):
    return {link["type"]: link["to"] for link in record["links"]}


class Archipelago(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = sample("archipelago")
        cls.live = View(cls.doc)

    def test_new_sqlite_and_json_match_byte_for_byte(self):
        expected = encoded(self.doc)
        with tempfile.TemporaryDirectory() as folder:
            for ext in ("sqlite", "json"):
                args = [sys.executable, ROOT / "lattice", "--db", f"islands.{ext}"]
                subprocess.check_output([*args, "init", "--sample", "archipelago"], cwd=folder)
                self.assertEqual(subprocess.check_output([*args, "export"], cwd=folder), expected)

    def test_register_and_all_672_crossings(self):
        v = View(self.doc, BASELINE)
        rows = [v.get(k) for k in v.keys]
        with (ROOT / "taylor/ports.csv").open(encoding="utf-8", newline="") as source:
            table = list(csv.DictReader(source))
        self.assertEqual(len(table), 24)
        ports = {r["id"] for r in rows if r["kind"] == "Port"}
        self.assertCountEqual([(v.get(k)["title"], v.get(k)["facts"]["Cargo"], v.get(k)["body"]) for k in ports],
                              [(p["port"], p["cargo"], p["custom"]) for p in table])
        self.assertEqual(Counter(r["kind"] for r in rows),
                         dict(Port=24, Vessel=24, Order=672, Shipment=672, Landing=672, Plan=2, Protocol=1, Event=1))
        self.assertFalse(any(e["type"] == "depends" or e["drift"] for e in v.links))
        fleet = {r["id"]: targets(r)["registered at"] for r in rows if r["kind"] == "Vessel"}
        landings = {targets(r)["counts"]: r for r in rows if r["kind"] == "Landing"}
        self.assertEqual(len(landings), 672)
        orders = set()
        for day in range(2, 30):
            arrivals = {}
            for r in rows:
                if r["kind"] != "Shipment" or r["components"][0]["start"] != day:
                    continue
                route = targets(r)
                ship = route["carried by"]
                self.assertEqual(fleet[ship], route["loads at"])
                order, landing = v.get(route["fills"]), landings[r["id"]]
                orders.add(order["id"])
                arrivals[ship] = targets(landing)["unloaded at"]
                self.assertEqual(targets(order), {"ordered by": arrivals[ship], "sourced from": fleet[ship]})
                self.assertNotEqual(fleet[ship], arrivals[ship])
                self.assertEqual(r["facts"]["Cargo"], v.get(fleet[ship])["facts"]["Cargo"])
                for record, start in ((order, day-1), (r, day), (landing, day+1)):
                    self.assertEqual(record["facts"], order["facts"])
                    self.assertEqual(record["components"], [dict(type="lattice/time/v1", start=start, end=day+1)])
            self.assertCountEqual(arrivals.values(), ports)
            fleet = arrivals
        self.assertEqual(len(orders), 672)

    def test_day_boundaries_and_the_one_pin_outside(self):
        active = {t: set() for t in range(32)}
        for k in self.live.keys:
            span, = self.live.get(k)["components"]
            self.assertEqual(set(span), {"type", "start", "end"})
            self.assertEqual(span["type"], "lattice/time/v1")
            self.assertTrue(1 <= span["start"] <= span["end"] <= 30)
            for t in range(span["start"], span["end"] + 1):
                active[t].add(k)
        for t, ids in active.items():
            g = slice_graph(self.doc, tick=t)
            self.assertEqual({n["id"] for n in g["nodes"]}, ids)
            self.assertEqual(g["edges"], [e for e in self.live.links if e["source"] in ids and e["to"] in ids])
            self.assertEqual(g["omitted"], int(t == 15))
            self.assertEqual({n["id"]: n["risk"] for n in g["nodes"] if n["risk"]},
                             {"lamp-plan": 1, "moonwake": 2} if t == 15 else {})
            if t == 15:
                self.assertEqual((len(ids), len(g["edges"])), (196, 366))
                self.assertEqual([n["id"] for n in g["nodes"] if n["outside"]], ["flag-plan"])
                self.assertNotIn("landing-14-lantern-reach", ids)
        self.assertIn("landing-14-lantern-reach", active[14])

    def test_recount_and_exact_handoffs(self):
        self.assertEqual((len(self.live.keys), len(self.live.links)), (2068, 4735))
        self.assertEqual(query(self.doc, dict(query="diff", before=BASELINE)),
                         [dict(id=TALLY, before=1, after=2, wasUnsettled=False, unsettled=False)])
        prior = slice_graph(self.doc, step=2068)
        self.assertTrue(prior["event"]["id"].startswith("landing-30-"))
        self.assertFalse(any(n["risk"] for n in prior["nodes"]))
        later = slice_graph(self.doc, step=2069)
        self.assertEqual(later["event"]["id"], TALLY)
        # A step exposes revision order, with canon unknown even at the final step.
        for shown, current in zip(later["edges"], self.live.links, strict=True):
            self.assertEqual(shown, dict(current, noCanon=None))
        warning = dict(id=TALLY, version=1, head=2, noCanon=False)
        for v, root, warnings in [(View(self.doc, BASELINE), "moonwake", []),
                                  (self.live, "moonwake", [warning]), (self.live, "flag-plan", [])]:
            p = packet(v, root)
            self.assertTrue(check_packet(p, against=self.doc)["ok"])
            self.assertEqual(p["warnings"], warnings)
            if root == "moonwake":
                self.assertEqual([(g["id"], g["depth"]) for g in p["guidance"]], [("race-code", 2)])
                self.assertIn("Use only the two lots reserved for Moonwake.", p["guidance"][0]["rules"]["use"])
                self.assertEqual([r for r in p["inputs"] if r["id"] == TALLY], [self.live.get(TALLY, 1)])
                self.assertIn("landing-14-lantern-reach", [r["id"] for r in p["inputs"]])

    def test_realignment_cannot_light_the_other_six_skiffs(self):
        change = dict(op="reconcile", ids=["lamp-plan", "moonwake"])
        draft, _ = apply(self.doc, [change], self.doc["generation"])
        p = packet(View(draft), "moonwake")
        self.assertEqual(check_packet(p, against=draft)["warnings"], 0)
        counts = {r["id"]: r["facts"] for r in p["inputs"]}
        available = counts[TALLY]["Crates"] * counts[TALLY]["Units per crate"]
        self.assertEqual((counts["lamp-plan"]["Tapers"], available), (24, 18))
        self.assertEqual(p["output"]["facts"]["Skiffs"] - available, 6)
