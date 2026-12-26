"""Exhaustive small witness checks without a graph search algorithm."""
from itertools import permutations, product
from pathlib import Path
import random
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend import mesh


def brute(n, edges, root, target):
    if root == target:
        return [root]
    available = sorted(set(range(n)) - {root, target})
    links = set(edges)
    # A shortest nonempty route between distinct vertices cannot revisit one.
    for k in range(len(available) + 1):
        for middle in permutations(available, k):
            candidate = [root, *middle, target]
            if all(pair in links for pair in zip(candidate, candidate[1:])):
                return candidate
    return []


class PathTests(unittest.TestCase):
    def test_exhaustive_witnesses_through_three(self):
        cases = 0
        for n in range(1, 4):
            pairs = list(product(range(n), repeat=2))
            for mask in range(1 << len(pairs)):
                edges = [pair for j, pair in enumerate(pairs) if mask & (1 << j)]
                for root, target in pairs:
                    args = (n, edges, root, target)
                    self.assertEqual(mesh.path(*args), brute(*args), (n, mask, root, target))
                    cases += 1
        self.assertEqual(cases, 4674)

    def test_tie_break_direction_and_filter(self):
        edges = [(0, 2), (2, 3), (0, 1), (1, 4), (4, 5), (3, 5), (3, 0)]
        self.assertEqual(mesh.path(6, edges, 0, 5), [0, 1, 4, 5])
        self.assertEqual(mesh.path(6, edges + edges, 0, 5), [0, 1, 4, 5])
        self.assertEqual(mesh.path(6, edges[::-1], 0, 5), [0, 1, 4, 5])
        self.assertEqual(mesh.path(6, edges, 5, 0), [])
        self.assertEqual(mesh.path(6, [(b, a) for a, b in edges], 5, 0), [5, 3, 2, 0])
        self.assertEqual(mesh.path(6, edges[:3] + edges[4:], 0, 5), [0, 2, 3, 5])
        self.assertEqual(mesh.path(6, edges + [(0, 5)], 0, 5), [0, 5])

    def test_seeded_multigraphs(self):
        rng = random.Random(7332)
        for _ in range(500):
            n = rng.randrange(1, 9)
            edges = [(rng.randrange(n), rng.randrange(n)) for _ in range(rng.randrange(5*n))]
            args = (n, edges, rng.randrange(n), rng.randrange(n))
            self.assertEqual(mesh.path(*args), brute(*args), args)

    def test_invalid_endpoints_before_native(self):
        with patch.object(mesh, "_library", side_effect=AssertionError("Native call")):
            for x in (-1, 2, False, 1.0, None, 2**40, "0"):
                for root, target in ((x, 0), (0, x)):
                    with self.assertRaises(ValueError):
                        mesh.path(2, [], root, target)
            with self.assertRaises(ValueError):
                mesh.path(0, [], 0, 0)
            with self.assertRaises(ValueError):
                mesh.path(2, [(1, 2)], 0, 1)

    def test_reject_inconsistent_results(self):
        real = mesh._library()
        for bad in (0, 1, 2, 3):
            with patch.object(real, "lattice_path", return_value=bad):
                with self.assertRaises(RuntimeError):
                    mesh.path(2, [(0, 1)], 0, 1)
        self.assertEqual(mesh.path(2, [(0, 1)], 0, 1), [0, 1])


if __name__ == "__main__":
    unittest.main()
