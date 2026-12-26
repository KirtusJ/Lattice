"""Nine Knocks across authoring steps, saved decisions and world eras."""
import csv
from pathlib import Path
from types import SimpleNamespace
import unittest

from core.document import encoded
from core.handoff import check_packet
from core.query import contrast, packet
from core.render import volume
from core.sample import sample
from core.temporal import slice_graph
from core.workspace import View, apply
from taylor.nine_knocks import build
from test.test_volume import gaps, project, thickness

ROOT = Path(__file__).resolve().parents[1]


class NineKnocks(unittest.TestCase):
    def setUp(self):
        self.doc = sample("nine-knocks")
        with (ROOT / "taylor/nine-knocks.csv").open(encoding="utf-8", newline="") as f:
            self.rows = list(csv.DictReader(f))

    def test_replay_and_live_fidelity(self):
        self.assertEqual(encoded(build()) + b"\n", (ROOT / "samples/nine-knocks.json").read_bytes())
        live = View(self.doc)
        self.assertEqual((len(live.keys), len(live.links)), (14, 27))
        self.assertCountEqual(live.keys, [r["id"] for r in self.rows])
        self.assertFalse(live.unsettled)
        for row in self.rows:
            r = live.get(row["id"])
            self.assertEqual((r["title"], r["body"]), (row["title"], row["detail"]))
            self.assertEqual(r["components"], [{"type": "lattice/time/v1",
                                               "start": int(row["start"]), "end": int(row["end"])}])
            self.assertEqual([e["to"] for e in r["links"]], row["inputs"].split())
            for e in r["links"]:
                self.assertNotEqual(e["type"], "depends")
                self.assertEqual(e["version"], live.heads[e["to"]])

    def test_world_eras_include_endpoints_and_only_active_links(self):
        # Eras 4 and 5 both show nine records. Compare identities and edges as
        # well as counts. Era 5 is the only chance to see the one-tick square.
        before = encoded(self.doc)
        counts = [(0, 0, 0), (5, 6, 0), (8, 12, 0), (10, 16, 0),
                  (9, 12, 5), (9, 14, 5), (0, 0, 0)]
        for tick, expected in enumerate(counts):
            with self.subTest(tick=tick):
                g = slice_graph(self.doc, tick=tick)
                self.assertEqual((len(g["nodes"]), len(g["edges"]), g["omitted"]), expected)
                active = {r["id"]: r["inputs"].split() for r in self.rows
                          if int(r["start"]) <= tick <= int(r["end"])}
                self.assertCountEqual([n["id"] for n in g["nodes"]], active.keys())
                self.assertCountEqual([(e["source"], e["to"]) for e in g["edges"]],
                                      [(k, t) for k in active for t in active[k] if t in active])
                for node in g["nodes"]:
                    self.assertEqual(node["outside"], sum(t not in active for t in active[node["id"]]))
                    self.assertFalse(node["spanError"] or node["risk"])
        self.assertEqual(encoded(self.doc), before)

    def test_steps_cannot_reconstruct_the_rollback(self):
        self.assertEqual(len(self.doc["revisions"]), 18)
        early = slice_graph(self.doc, step=2)
        self.assertEqual({n["id"]: n["span"] for n in early["nodes"]},
                         {"pilots": [1, 5], "vote": [5, 5]})
        self.assertEqual(slice_graph(self.doc, step=3)["event"]["id"], "kilns")
        for key in ("dives", "vote"):
            self.assertEqual(contrast(View(self.doc), key, 2, 3)["commonAncestor"], 1)
        self.assertEqual([len(slice_graph(self.doc, step=s)["edges"]) for s in (14, 16, 17, 18)],
                         [24, 26, 27, 27])
        step = slice_graph(self.doc, step=17)
        lock = slice_graph(self.doc, lock="Disputed lights")
        for g, version, unsettled in ((step, 3, None), (lock, 2, True)):
            lamps = next(n for n in g["nodes"] if n["id"] == "dives")
            self.assertEqual((lamps["version"], lamps["unsettled"]), (version, unsettled))

    def test_vote_packets_preserve_the_disputed_instruction(self):
        cases = [
            # Baseline, vote, selected dives, exact packet warnings, forwarded guidance.
            ("Pilots only", 1, 1, [], []),
            ("A lamp per raft", 2, 2, [], [("dives", 2, 1)]),
            ("Sunken doors", 2, 3, [dict(id="dives", version=2, head=3, noCanon=False)], [("dives", 2, 1)]),
            ("Disputed lights", 2, 2, [dict(id="dives", version=2, head=2, noCanon=True)], [("dives", 2, 1)]),
            (None, 3, 3, [], [("dives", 3, 1), ("council", 1, 2)]),
        ]
        self.assertEqual([x["name"] for x in self.doc["locks"]], [c[0] for c in cases[:-1]])
        for lock, vote, dives, warnings, guidance in cases:
            with self.subTest(lock=lock):
                view = View(self.doc, lock)
                self.assertEqual((view.heads["vote"], view.heads["dives"]), (vote, dives))
                p = packet(view, "vote")
                self.assertTrue(check_packet(p, against=self.doc)["ok"])
                self.assertEqual(p["warnings"], warnings)
                self.assertEqual([(r["id"], r["version"], r["depth"]) for r in p["guidance"]], guidance)
                if vote == 2:
                    self.assertIn("cut every red cord", p["guidance"][0]["rules"]["use"][0])
                if vote == 3:
                    self.assertIn("Leave the red cords tied", p["guidance"][0]["rules"]["use"][0])
                    self.assertCountEqual([r["id"] for r in p["inputs"]], set(view.keys) - {"vote"})
                    self.assertEqual([r["id"] for r in view.trace("quay", guidance=True)], ["knocks"])

    def test_aligned_pins_can_still_count_the_wrong_lamps(self):
        # Recreate Sunken doors and change just the citation. The warning
        # clears, yet the raft ballot conflicts with the new memorial rule.
        draft, _ = apply(self.doc, [dict(op="select", id="vote", version=2)],
                         self.doc["generation"])
        self.assertEqual(draft["heads"], View(self.doc, "Sunken doors").heads)
        fixed, _ = apply(draft, [dict(op="repair", id="vote")], draft["generation"])
        p = packet(View(fixed), "vote")
        self.assertTrue(check_packet(p, against=fixed)["ok"])
        self.assertFalse(p["warnings"])
        self.assertIn("cut its red cord", p["output"]["body"])
        self.assertIn("Leave the red cords tied", p["guidance"][0]["rules"]["use"][0])
        self.assertNotEqual(p["output"]["body"], View(self.doc).get("vote")["body"])

    def test_volume_of_each_city_scene(self):
        # Use the same initial-pose criteria as the other bundled examples.
        scenes = ([dict(step=i) for i in range(4, 19)]
                  + [dict(tick=t) for t in range(1, 6)]
                  + [dict(lock=lock["name"]) for lock in self.doc["locks"]])
        for scene in scenes:
            with self.subTest(scene=scene):
                g = slice_graph(self.doc, **scene)
                ids = [n["id"] for n in g["nodes"]]
                points = volume(SimpleNamespace(pos=set(ids), links=g["edges"]), ids)
                self.assertGreater(thickness(points), .1)
                self.assertGreater(gaps(points), .20)
                self.assertGreater(gaps(list(map(project, points))), .20)
