"""Separate all-pairs oracle and boundary checks for the checked native path."""
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
import random
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend import mesh


def oracle(n, edges, root):
    # Distances for nonempty paths via Floyd–Warshall. A finite diagonal
    # witnesses membership in a cycle, even when it is a single self-loop.
    far = n + 1
    d = [[far] * n for _ in range(n)]
    incoming, outgoing = [0] * n, [0] * n
    for a, b in edges:
        outgoing[a] += 1
        incoming[b] += 1
        d[a][b] = 1
    for k in range(n):
        for i in range(n):
            if d[i][k] != far:
                for j in range(n):
                    d[i][j] = min(d[i][j], d[i][k] + d[k][j])
    cycles = [i for i in range(n) if d[i][i] != far]
    d[root][root] = 0
    return {
        "cycles": cycles,
        "orphans": [i for i in range(n) if incoming[i] + outgoing[i] == 0],
        "dependencies": [-1 if x == far else x for x in d[root]],
        "impact": [-1 if row[root] == far else row[root] for row in d],
        "incoming": incoming,
        "outgoing": outgoing,
    }


def fixtures():
    rng = random.Random(0xC4A4)
    for _ in range(200):
        n = rng.randrange(1, 17)
        edges = [(rng.randrange(n), rng.randrange(n)) for _ in range(rng.randrange(6*n))]
        yield n, edges, rng.randrange(n)


class MeshTests(unittest.TestCase):
    def test_hand_fixture_and_mutants(self):
        # Distinct incoming and outgoing counts. 3 is stranded by a topological
        # peeling algorithm, although it belongs to no directed cycle.
        edges = [(0, 1), (0, 1), (1, 2), (2, 1), (2, 3), (5, 5)]
        expected = {"cycles": [1, 2, 5], "orphans": [4],
                    "dependencies": [-1, 0, 1, 2, -1, -1],
                    "impact": [1, 0, 1, -1, -1, -1],
                    "incoming": [0, 3, 1, 1, 0, 1],
                    "outgoing": [2, 1, 2, 0, 0, 1]}
        self.assertEqual(mesh.analyze(6, edges, 1), expected)
        self.assertEqual(oracle(6, edges, 1), expected)
        for mutant in (edges[:-1], list(dict.fromkeys(edges)), [(b, a) for a, b in edges]):
            self.assertNotEqual(oracle(6, mutant, 1), expected)
            self.assertEqual(mesh.analyze(6, mutant, 1), oracle(6, mutant, 1))

    def test_exhaustive_through_three(self):
        cases = 0
        for n in range(1, 4):
            pairs = list(product(range(n), repeat=2))
            for mask in range(1 << len(pairs)):
                edges = [pair for j, pair in enumerate(pairs) if mask & (1 << j)]
                for root in range(n):
                    self.assertEqual(mesh.analyze(n, edges, root), oracle(n, edges, root),
                                     (n, mask, root))
                    cases += 1
        self.assertEqual(cases, 1570)

    def test_concurrent_multigraphs(self):
        inputs = list(fixtures())
        with ThreadPoolExecutor(8) as pool:
            results = list(pool.map(lambda args: mesh.analyze(*args), inputs))
        for args, result in zip(inputs, results):
            self.assertEqual(result, oracle(*args), args)

    def test_propagation_through_selected_edges(self):
        eligible = [(0, 1), (1, 2), (2, 1), (0, 4)]
        self.assertEqual(mesh.propagate(6, eligible, 0), [0, 1, 2, -1, 1, -1])
        self.assertEqual(mesh.propagate(6, eligible + [(2, 3)], 0), [0, 1, 2, 3, 1, -1])
        self.assertEqual(mesh.propagate(6, eligible, 1), [-1, 0, 1, -1, -1, -1])
        self.assertEqual(mesh.propagate(1, [], 0), [0])

    def test_pins(self):
        values = [0, 1, 2, 2**31, 2**32-1]
        rows = list(product(values, values, range(3)))
        self.assertEqual(mesh.pins(rows),
                         [0 if old == new else (2 if role == 2 else 1)
                          for old, new, role in rows])
        self.assertEqual(mesh.pins([]), [])

    def test_bad_data_rejected_before_native(self):
        # If any invalid input gets through, the mock raises rather than allowing
        # a rejection by the native function to be counted as a host rejection.
        with patch.object(mesh, "_library", side_effect=AssertionError("Native call")):
            for n in (0, -1, None, 2.5, True, mesh.MAX_VERTICES + 1):
                with self.assertRaises(ValueError):
                    mesh.analyze(n, [], 0)
            for x in (-1, 2, False, 1.0, None, 2**40, "0"):
                for edges, root in (([], x), ([(0, x)], 0), ([(x, 0)], 0)):
                    for fn in (mesh.analyze, mesh.propagate):
                        with self.assertRaises(ValueError):
                            fn(2, edges, root)
            for edges in ({}, None, [None], ["01"], [[1]], [[1, 0, 0]], [[1, 0], (2, 0)]):
                with self.assertRaises(ValueError):
                    mesh.analyze(2, edges, 0)
            for rows in (None, [None], [[0, 0]], [[1, 2, 0, 0]], ["012"],
                         [[2**32, 3, 1]], [[3, -1, 0]], [[True, 1, 2]],
                         [[1, 1.0, 0]], [[1, 1, 3]], [[1, 1, True]], [[1, 1, -1]]):
                with self.assertRaises(ValueError):
                    mesh.pins(rows)

    def test_failure_does_not_publish_partial_data(self):
        with patch.object(mesh, "_library") as library:
            library.return_value.canary_links.return_value = 0
            with self.assertRaises(RuntimeError):
                mesh.analyze(1, [], 0)
            library.return_value.lattice_finish.assert_not_called()
            library.return_value.canary_reach.assert_not_called()
        self.assertEqual(mesh.analyze(1, [], 0), oracle(1, [], 0))

    def test_missing_library_has_no_fallback(self):
        mesh._library.cache_clear()
        with patch.object(mesh.c, "CDLL", side_effect=OSError("missing")):
            with self.assertRaisesRegex(RuntimeError, "make -C backend"):
                mesh.analyze(1, [], 0)
        self.assertEqual(mesh.analyze(1, [], 0), oracle(1, [], 0))


if __name__ == "__main__":
    unittest.main()
