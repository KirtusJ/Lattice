"""Contract and adverse controls for the whole-workspace field."""
from math import dist
import random
from statistics import mean
from struct import pack
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from core.document import Fault
from core.field import field, _positions
from core.render import BUILD
from core.sample import sample
from core.workspace import View
from test.test_volume import thickness


def scene(keys, edges):
    return SimpleNamespace(keys=keys, edges=edges)


class Field(unittest.TestCase):
    def test_empty_single_and_live(self):
        self.assertEqual(field(scene([], [])), [])
        self.assertEqual(field(scene(['one'], [(0, 0)])), [[0., 0., 0.]])
        view = View(sample('glass-bay'))
        points = field(view)
        self.assertEqual(len(points), len(view.keys))
        self.assertEqual(points, field(View(view.doc, 'First survey')))
        points[0][0] = 99
        self.assertLessEqual(field(view)[0][0], 1.)

    def test_order_and_topology(self):
        rng = random.Random(617102)
        ids = [f'k{j}' for j in range(300)]
        rng.shuffle(ids)
        path = [(j, j+1) for j in range(299)]
        p = field(scene(ids, path))
        self.assertGreater(thickness(p), 0)
        self.assertEqual(len(set(map(tuple, p))), len(p))
        for axis in zip(*p):
            self.assertEqual(max(axis), -min(axis))
            self.assertLessEqual(max(axis), 1)
        noise = field(scene(ids, []))
        self.assertLess(mean(dist(p[a], p[b]) for a, b in path),
                        mean(dist(noise[a], noise[b]) for a, b in path))
        perm = ids.copy()
        rng.shuffle(perm)
        row = {k: j for j, k in enumerate(perm)}
        edges = [(row[ids[b]], row[ids[a]]) for a, b in reversed(path)]
        _positions.cache_clear()
        other = field(scene(perm, edges * 2 + [(i, i) for i in range(300)]))
        self.assertEqual([other[row[key]] for key in ids], p)

    def test_full_interface_budget(self):
        # Exercise both geometry caps together, independent of the document byte cap.
        ids = [f'r{i}' for i in range(25000)]
        edges = [(i, (i+j) % 25000) for i in range(25000) for j in range(1, 9)]
        points = field(scene(ids, edges))
        self.assertEqual(len(points), len(ids))
        self.assertGreater(thickness(points), 0)
        self.assertTrue(all(-1 <= v <= 1 for row in points for v in row))
        for bad in (scene(ids + ['other'], []), scene(ids, edges + [(1, 2)])):
            with self.assertRaises(Fault):
                field(bad)

    def test_reject_bad_response(self):
        for bad in (b'', pack('<hhh', 0, 10001, -10001)):
            _positions.cache_clear()
            with patch('core.field.native', return_value=bad), self.assertRaises(Fault):
                field(scene(['one'], []))
        _positions.cache_clear()

    def test_native_contract(self):
        def run(raw):
            return subprocess.run([BUILD/'humboldt', 'run', BUILD/'field.hb', '-'],
                                  input=raw, capture_output=True, timeout=5)
        one = pack('<IIHHH', 1, 0, 0, 1, 65535)
        pair = pack('<II', 2, 1) + bytes(12)
        self.assertEqual(run(one).stdout, bytes(6))
        self.assertEqual(len(run(pair + pack('<HH', 0, 1)).stdout), 12)
        for raw in (b'', bytes(8), one[:-1], one + b'!', pack('<II', 25001, 0) + bytes(6*25001),
                    pack('<II', 2, 200001) + bytes(12) + pack('<HH', 0, 1)*200001,
                    pair + pack('<HH', 0, 2), pair + pack('<HH', 0, 0), pair + pack('<HH', 1, 0)):
            proc = run(raw)
            self.assertNotEqual(proc.returncode, 0)
            self.assertFalse(proc.stdout)
            self.assertTrue(proc.stderr)


if __name__ == '__main__':
    unittest.main()
