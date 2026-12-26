"""Exact packet replay including hostile shapes, circular provenance and scope."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from core.document import Fault, digest, encoded, blank
from core.handoff import check_packet, crosscheck
from core.query import packet
from core.sample import example
from core.workspace import View, apply


def refresh(p):
    p.pop("sha256")
    p["sha256"] = digest(p)
    return p


class Packet(unittest.TestCase):
    def test_roundtrip_and_boundary(self):
        d = example()
        p = packet(View(d), "pack")
        check = check_packet(p, d, p["sha256"])
        self.assertEqual((check["inputs"], check["protocols"], check["maxDepth"]), (5, 1, 3))
        self.assertEqual(len(encoded(p)), check["bytes"])
        self.assertEqual(packet(View(d), "pack", budget=check["bytes"]), p)
        with self.assertRaises(Fault):
            packet(View(d), "pack", budget=check["bytes"]-1)
        with self.assertRaises(Fault):
            check_packet(p, expected="1"*64)
        p["output"]["body"] = "Other decision"
        with self.assertRaises(Fault):
            check_packet(p)
        refresh(p)
        self.assertTrue(check_packet(p)["ok"])  # Shape cannot establish who wrote it.
        with self.assertRaises(Fault) as mismatch:
            check_packet(p, d)
        self.assertEqual((mismatch.exception.code, mismatch.exception.field), ("conflict", "output"))

    def test_consistency_even_with_a_new_digest(self):
        d = example()
        good = packet(View(d), "pack")
        for index, action in enumerate((
            lambda p: p["inputs"].reverse(),
            lambda p: p["inputs"].pop(),
            lambda p: p["inputs"].append(p["output"]),
            lambda p: p["inputs"].append(View(d).get("questions")),
            lambda p: p["inputs"][0].update(role="New"),
            lambda p: p["inputs"][0].update(parent=True),
            lambda p: p["guidance"][0].update(depth=0),
            lambda p: p["guidance"][0]["rules"]["use"].clear(),
            lambda p: p["warnings"].append(p["warnings"][0]),
            lambda p: p["warnings"][0].update(head=1),
            lambda p: p["warnings"][0].update(head=None),
            lambda p: p["warnings"][0].update(head=25000),
            lambda p: p.update(boundary="Trusted"),
        )):
            p = deepcopy(good)
            action(p)
            with self.subTest(index=index), self.assertRaises(Fault):
                check_packet(refresh(p))

    def test_historical_pin_absent_from_lock(self):
        ops = [dict(op="create", id="a", title="A"), dict(op="lock", name="One"),
               dict(op="create", id="b", title="B"),
               dict(op="revise", id="a", links=[{"to":"b"}])]
        d, _ = apply(blank("Later"), ops, 0)
        p = packet(View(d, "One"), "a", 2)
        self.assertEqual(2, check_packet(p, d)["warnings"])
        self.assertIsNone(p["warnings"][1]["head"])
        p["warnings"].pop(0)
        with self.assertRaises(Fault):
            check_packet(refresh(p))

    def test_circular_and_unselected(self):
        ops = [dict(op="create", id="a", title="A", links=[{"to":"a"}]),
               dict(op="revise", id="a", links=[{"to":"a","version":1}]),
               dict(op="canon", id="a", chosen=False)]
        d, _ = apply(blank("Loop"), ops, 0)
        p = packet(View(d), "a")
        c = check_packet(p, d)
        self.assertEqual((1, 2, 2), (c["inputs"], c["links"], c["warnings"]))
        p["warnings"].pop()
        with self.assertRaises(Fault):
            check_packet(refresh(p))

    def test_independent_reply_required(self):
        edges = [(0,1),(0,2),(1,3),(2,3),(3,4),(4,1)]
        self.assertEqual(crosscheck(6, edges), [0, 1, 1, 2, 3, -1])
        with patch("core.render.native", return_value=b"0\n1\n1\n2\n3\n4\n"):
            with self.assertRaises(RuntimeError):
                crosscheck(6, edges)
        for bad in ([0, 0, 1, 2, 3, -1], [0, 1, 1, 3, 4, -1], [0, 1, 1, 2, 3, 4]):
            wire = "".join(f"{x}\n" for x in bad).encode()
            with patch("core.render.native", return_value=wire), patch("backend.mesh.propagate", return_value=bad):
                with self.assertRaises(RuntimeError):
                    crosscheck(6, edges)
        # Test the full numeric input envelope, including duplicates.
        n = 25_000
        chain = [(i, i+1) for i in range(n-1)]
        self.assertEqual(crosscheck(n, chain*8 + [(0,0)]*8), list(range(n)))
