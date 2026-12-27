import subprocess
import tempfile
import unittest
import sys
from pathlib import Path

from core.document import Fault, encoded, loads
from core.handoff import check_packet
from core.query import packet
from core.sample import SAMPLES, sample
from core.workspace import View, apply
from taylor.glassfin import build

ROOT = Path(__file__).resolve().parents[1]


def risks(v):
    return {n["id"]: n["risk"] for n in v.graph()["nodes"] if n["risk"]}


class Examples(unittest.TestCase):
    def test_selected_revision_cannot_establish_latest(self):
        initial = sample("observatory")
        # Advance once on each history. One does extra work before choosing v2.
        choose = {"op": "select", "id": "cal", "version": 2}
        alternative = {"op": "revise", "id": "cal", "payload": {"offsetCm": 10}}
        a = apply(initial, [choose], 1)[0]
        b = apply(initial, [alternative, choose], 1)[0]
        self.assertEqual([max(r["version"] for r in d["revisions"] if r["id"] == "cal")
                          for d in (a, b)], [2, 3])
        p = packet(View(a), "paper")
        self.assertEqual(p["warnings"], [{"id": "cal", "version": 1, "head": 2, "noCanon": True}])
        self.assertEqual([r["version"] for r in p["inputs"] if r["id"] == "cal"], [1])
        self.assertEqual(encoded(p), encoded(packet(View(b), "paper")))
        for d in (a, b):
            self.assertTrue(check_packet(p, against=d)["ok"])

    def test_fixed_samples_open_in_both_stores(self):
        with tempfile.TemporaryDirectory() as folder:
            for key, fixture in SAMPLES.items():
                original = loads((ROOT / "samples" / fixture).read_bytes())
                self.assertEqual(sample(key), original)
                for ext in ("json", "sqlite"):
                    args = [sys.executable, ROOT / "lattice", "--db", Path(folder) / f"{key}.{ext}"]
                    subprocess.check_output(args + ["init", "--sample", key])
                    self.assertEqual(loads(subprocess.check_output(args + ["export"])), original)
        for value in (True, 1, None, {}, "missing"):
            with self.assertRaises(Fault):
                sample(value)

    def test_calibration_is_disputed(self):
        d = sample("observatory")
        self.assertEqual(d, build())
        v = View(d)
        self.assertEqual(v.unsettled, {"cal"})
        self.assertEqual(risks(v), {"level": 1, "paper": 2})
        self.assertEqual(v.get("paper")["role"], "Catalyst")
        self.assertFalse(risks(View(d, "Third bell")))
        self.assertEqual({(r["id"], r["version"]) for r in v.trace("paper")}, {(k, 1) for k in v.keys})
        self.assertEqual(v.trace("paper", guidance=True), [])
        self.assertEqual(v.get("gauge")["payload"]["printedCm"] - v.get("cal", 1)["payload"]["offsetCm"],
                         sum(v.get("frame")["payload"]["ticksCm"]) / 2)
        with self.assertRaisesRegex(Fault, "Choose canon"):
            apply(d, [{"op": "repair", "id": "level"}], d["generation"])
        choose = {"op": "canon", "id": "cal", "chosen": True}
        v1 = View(apply(d, [{"op": "select", "id": "cal", "version": 1}, choose], d["generation"])[0])
        self.assertFalse(risks(v1))
        v2 = View(apply(d, [choose, {"op": "repair", "id": "level"}], d["generation"])[0])
        self.assertEqual(risks(v2), {"paper": 1})
        self.assertEqual(v2.get("level")["payload"], v.get("level")["payload"])
        self.assertEqual(v2.get("paper"), v.get("paper"))
        self.assertEqual(v2.trace("paper"), v.trace("paper"))
        self.assertEqual(v.get("cal")["payload"]["offsetCm"], 8)
