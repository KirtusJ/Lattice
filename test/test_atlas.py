"""Synthetic controls. No assumptions about the contents of the sky sample."""
import math
import unittest

from core.atlas import project, offline, TAG
from core.document import blank, Fault, encoded
from core.workspace import apply


def place(x, y, z, **changes):
    base = dict(type=TAG, space="physical", unit="m", frame="East · north · height",
                xyz=[x, y, z], radius=.5, measure="Radius of model", priority=20, source="Bench")
    return {**base, **changes}


def pin(key, *components, **opts):
    return {"op": "create", "id": key, "title": "Point", "components": list(components), **opts}


def model(*rows):
    return apply(blank("Trial"), list(rows), 0)[0]


class Metric(unittest.TestCase):
    def test_common_frame_and_pins(self):
        doc = model(pin("A", place(1, 2, 3)), pin("B", place(4, 6, 15), links=[dict(to="A")]),
                    pin("nomarker"), dict(op="lock", name="Set"),
                    dict(op="revise", id="A", components=[place(4, 6, 15, radius=None)]),
                    dict(op="canon", id="A", chosen=False))
        original = encoded(doc)
        old = project(doc, "Set")
        a, b = old["points"]
        self.assertEqual(math.dist(a["xyz"], b["xyz"]), 13)
        self.assertEqual((a["version"], a["unsettled"], b["risk"]), (1, False, 0))
        current = project(doc)
        self.assertEqual(current["omitted"], 1)
        a, b = current["points"]
        self.assertEqual(math.dist(a["xyz"], b["xyz"]), 0)
        self.assertEqual((a["version"], a["radius"], a["unsettled"], b["risk"]), (2, None, True, 1))
        b["xyz"].clear()
        self.assertEqual(encoded(doc), original)
        self.assertEqual(old["snapshot"], current["snapshot"])

    def test_units_are_labels_not_conversion_instructions(self):
        ref = pin("r", place(0, 0, 0))
        changes = [dict(unit="cm"), dict(frame="Local"), dict(space="coordinates", unit="u"),
                   dict(radius=0), dict(priority=False), dict(priority=101), dict(xyz=[0, False, 1]),
                   dict(radius=1e-310), dict(xyz=[1e-309, 0, 0]), dict(xyz=[1.00001e12, 0, 0]),
                   dict(xyz=[1, 2]), dict(unit="u"), dict(space="coordinate"), dict(size=2),
                   dict(measure=" "), dict(source=""), dict(priority=1.2)]
        for patch in changes:
            with self.subTest(change=patch), self.assertRaises(Fault):
                project(model(ref, pin("suspect", place(0, 0, 0, **patch))))
        for row in [pin("dup", place(0, 0, 0), place(0, 0, 0)), pin("absent")]:
            with self.assertRaises(Fault):
                project(model(row))
        valid = place(-1e-12, 1e12, 0, unit="u", space="coordinates", radius=1e-12)
        self.assertEqual(project(model(pin("v", valid)))["points"][0]["xyz"], valid["xyz"])

    def test_available_tracks_selected_lock_and_store(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from core.atlas import available
        from core.web import Workspace
        from core.storage import Store
        d = model(pin("a"), dict(op="lock", name="No metric"),
                  dict(op="revise",id="a", components=[place(1,2,3)]))
        with TemporaryDirectory() as tmp, patch("core.atlas.available", wraps=available) as calls:
            store=Store(Path(tmp)/"case.sqlite")
            store.init(d)
            ws=Workspace(store)
            request=dict(action="state",compact=True)
            for _ in range(3):
                self.assertTrue(ws.handle(request)["metric"])
                self.assertNotIn("metric",ws.handle(dict(request,lock="No metric")))
            self.assertEqual(calls.call_count,2)
            store.commit([dict(op="revise",id="a", components=[])],1)
            self.assertNotIn("metric",ws.handle(request))
            self.assertEqual(calls.call_count,3)

    def test_document_text_is_data(self):
        title = "</script><img src=x> & Café"
        doc = model(pin("A", place(0, 0, 0), title=title, body=title * 200, facts=dict(secret="absent"),
                        payload="private"))
        data = project(doc)
        point = data["points"][0]
        self.assertEqual(len(point["body"]), 800)
        self.assertTrue(point["clipped"])
        self.assertEqual(point["info"], {})
        self.assertNotIn("payload", point)
        before = offline(data)
        self.assertEqual(before, offline(project(doc)))
        self.assertIn(b"Copyright (c) 2026 Kirtus Justus", before)
        self.assertNotIn(title.encode(), before)
        self.assertEqual(before.count(b"</script>"), 1)
        self.assertIn(b"script-src 'sha256-", before)

    def test_bound_and_priority(self):
        d = blank("Grid")
        for i in range(0, 4096, 900):
            rows = [pin("p"+str(k), place(k % 16, k // 16 % 16, k // 256, priority=k//41))
                    for k in range(i, min(i+900, 4096))]
            d = apply(d, rows, d["generation"])[0]
        points = project(d)["points"]
        self.assertEqual(len(points), 4096)
        self.assertEqual(points[0]["priority"], 99)
        self.assertEqual(points[-1]["priority"], 0)
        self.assertEqual(len({tuple(p["xyz"]) for p in points}), 4096)
        d = apply(d, [pin("oneMore", place(0, 0, 0))], d["generation"])[0]
        with self.assertRaisesRegex(Fault, "4,096"):
            project(d)
