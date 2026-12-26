"""Black-box geometry checks. See audit/volume/layout.md for the interpretation."""
from itertools import combinations
import math
import random
import subprocess
from types import SimpleNamespace
import unittest

from core.document import Fault
from core.render import BUILD, volume, _volume_positions
from core.sample import sample
from core.workspace import View


def fixture(ids, edges):
    return SimpleNamespace(pos={k: i for i, k in enumerate(ids)},
                           links=[dict(source=ids[i], to=ids[j]) for i, j in edges])


def project(p, yaw=-.54, pitch=.32):
    """Independent double-precision camera, before pixel scaling."""
    x, y, z = p
    u = math.cos(yaw)*x + math.sin(yaw)*z
    w = math.cos(yaw)*z - math.sin(yaw)*x
    v = math.cos(pitch)*y - math.sin(pitch)*w
    d = math.sin(pitch)*y + math.cos(pitch)*w
    return (5*u/(5-d), 5*v/(5-d))


def gaps(points):
    return min(math.dist(a, b) for a, b in combinations(points, 2))


def thickness(points):
    """Distance from a plane spanned by three well-separated vertices."""
    def delta(p):
        return tuple(v-u for u, v in zip(origin, p))
    def cross(a, b):
        x, y, z = a
        u, v, w = b
        return (y*w-z*v, z*u-x*w, x*v-y*u)
    origin = points[0]
    directions = list(map(delta, points))
    one = max(directions, key=lambda a: math.hypot(*a))
    normal = max((cross(one, v) for v in directions), key=lambda a: math.hypot(*a))
    length = math.hypot(*normal)
    if not length:
        return 0
    return max(abs(sum(a*b for a,b in zip(v, normal)))/length for v in directions)


class Volume(unittest.TestCase):
    def test_samples_and_selection(self):
        for name in ('glass-bay', 'observatory', 'review', 'tide'):
            with self.subTest(name=name):
                view = View(sample(name))
                p = volume(view, view.keys)
                self.assertGreater(thickness(p), .1)
                self.assertGreater(gaps(list(map(project, p))), .20)
                self.assertGreater(gaps(p), .20)
                self.assertTrue(all(len(r) == 3 and all(-1 <= x <= 1 for x in r) for r in p))
                _volume_positions.cache_clear()
                self.assertEqual(p, volume(view, list(reversed(view.keys)))[::-1])
        doc = sample('glass-bay')
        view = View(doc)
        p = volume(view, view.keys)
        self.assertEqual(p, volume(View(doc, 'First survey'), view.keys))
        p[0][0] = 99
        self.assertLessEqual(volume(view, view.keys)[0][0], 1)

    def test_guard_and_filter(self):
        ids = list('edabc')
        view = fixture(ids, combinations(range(5), 2))
        singleton = volume(view, ['e'])
        self.assertEqual(singleton, [[0., 0., 0.]])
        for bad in ([], ['a','a'], ['z'], [True], [['x']], tuple(ids)):
            with self.assertRaises(Fault):
                volume(view, bad)
        for opts in (dict(hub='other'), dict(hub=[]), dict(trail=1)):
            with self.assertRaises(Fault):
                volume(view, ids, **opts)
        path = fixture(ids, [(i, i+1) for i in range(4)])
        self.assertEqual(volume(view, ids, trail=True), volume(path, ids))
        hub = fixture(ids, [(1, i) for i in range(5)])
        self.assertEqual(volume(view, ids, hub=ids[1]), volume(hub, ids))
        _volume_positions.cache_clear()
        same = fixture(ids, [(i, i) for i in range(5)] + [(i+1, i) for i in range(4)]*2)
        self.assertEqual(volume(same, ids), volume(path, ids))
        self.assertNotEqual(volume(view, ids), volume(path, ids))

    def test_budget(self):
        keys = [f'i{i}' for i in range(181)]
        with self.assertRaises(Fault):
            volume(fixture(keys, []), keys)
        keys.pop()
        edges = random.Random(2026).sample(list(combinations(range(180), 2)), 2001)
        with self.assertRaises(Fault):
            volume(fixture(keys, edges), keys)
        points = volume(fixture(keys, edges[:-1]), keys)
        self.assertEqual(len(points), 180)
        self.assertGreater(thickness(points), .25)
        self.assertGreater(gaps(points), .04)
        self.assertGreater(gaps(list(map(project, points))), .04)

    def test_geometry_rejects_planar_control(self):
        self.assertEqual(thickness([(x, y, x+y) for x in range(5) for y in range(5)]), 0)
        self.assertEqual(gaps(list(map(project, [(0,0,0)]*2))), 0)

    def test_native_malformed(self):
        valid = b'2\n0 9999 56\n10 10 10\n'
        for raw in (b'', b'0\n', b'181\n', b'2\n', valid[:-1], valid.replace(b'56', b'10000'),
                    valid.replace(b'56', b'056'), valid+b'0 -1\n', valid+b'0 2\n', valid+b'0 0\n'*2001,
                    valid+b'0 0\n'*5000, valid+b'1 0', valid+b'1 0\n\n'):
            proc = subprocess.run([BUILD/'humboldt', 'run', BUILD/'volume.hb', '-'], input=raw,
                                  capture_output=True, timeout=5)
            self.assertNotEqual(proc.returncode, 0, raw[:30])
            self.assertFalse(proc.stdout)
            self.assertTrue(proc.stderr)


if __name__ == '__main__':
    unittest.main()
