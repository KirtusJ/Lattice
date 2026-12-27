"""Turn four current Virgo markers into an instance of the Lean obstruction."""
from argparse import ArgumentParser
from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]


def centres():
    doc = json.loads((ROOT / 'examples/Virgo.json').read_bytes())
    points = {}
    for record in doc['revisions']:
        key = record['id']
        if record['version'] != doc['heads'][key]:
            continue
        metric, = (c for c in record['components'] if c['type'] == 'lattice/metric/v1')
        assert key not in points and metric['unit'] == 'kpc'
        points[key] = tuple(map(Fraction, metric['xyz']))
    assert len(points) == 1458
    return points


def exact_counts(points):
    # The denominators are powers of two. Compare squared lengths as
    # integers and minimize the ratio by cross multiplication.
    unit = max(x.denominator for p in points.values() for x in p)
    grid = {k: [x.numerator * (unit // x.denominator) for x in p] for k, p in points.items()}
    half = [0, 0, 0]
    least = [(1, 1, None)] * 3
    for (i, p), (j, q) in combinations(grid.items(), 2):
        squares = [(x-y)**2 for x, y in zip(p, q)]
        full = sum(squares)
        assert full > 0
        for k, loss in enumerate(squares):
            seen = full-loss
            half[k] += 4*seen <= full
            top, bottom, _ = least[k]
            if seen*bottom < full*top:
                least[k] = (seen, full, sorted([i,j]))
    for k, label in enumerate(['YZ', 'XZ', 'XY']):
        print(label, 'at most half', half[k], 'minimum pair', *least[k][2])
    assert half == [276712, 55689, 140020]
    assert [pair for _, _, pair in least] == [
        ['pgc_39718', 'pgc_41729'], ['pgc_18315', 'pgc_18431'], ['pgc_69253', 'pgc_69270']]


def certificate(points):
    ref = points['mw']
    vectors = [[x-y for x, y in zip(points[k], ref)] for k in ('pgc_41361', 'm_031', 'm_033')]
    a, b, c = vectors
    triple = sum(a[i]*(b[j]*c[k]-b[k]*c[j]) for i, j, k in [(0, 1, 2), (1, 2, 0), (2, 0, 1)])
    assert triple
    unit = max(x.denominator for v in vectors for x in v)
    print('Gram determinant in kpc^6', triple**2)
    print('Integer grid steps per kpc', unit, flush=True)
    program = (ROOT / 'proofs/Plane.lean').read_text(encoding='utf-8')
    program += '\nopen Lattice.Plane\nnamespace Lattice.Virgo\n'
    for name, v in zip('abc', vectors, strict=True):
        scaled = [x*unit for x in v]
        assert all(x.denominator == 1 for x in scaled)
        coords = ', '.join(str(x.numerator) for x in scaled)
        program += f'def {name} : Vec := ⟨{coords}⟩\n'
    program += '''
theorem obstruction (u v w : Vec) (hu : u.z = 0) (hv : v.z = 0) (hw : w.z = 0) :
    ¬ sameLengths a b c u v w :=
  noFlatFit a b c u v w (by decide +kernel) hu hv hw

#print axioms obstruction
end Lattice.Virgo
'''
    duplicate = program.replace(f'def c : Vec := ⟨{coords}⟩', 'def c : Vec := a')
    assert duplicate != program
    return program, duplicate


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions on')
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--lean', default='lean')
    parser.add_argument('--negative', action='store_true', help='also try replacing Triangulum by M87')
    args = parser.parse_args()
    data = centres()
    exact_counts(data)
    source, duplicate = certificate(data)
    options = [args.lean, '-j2', '-DwarningAsError=true', '--stdin']
    result = subprocess.run(options, input=source, encoding='utf-8', stdout=subprocess.PIPE)
    print(result.stdout, end='')
    result.check_returncode()
    assert "'Lattice.Virgo.obstruction' depends on axioms: [propext, Quot.sound]" in result.stdout
    if args.negative:
        bad = subprocess.run(options, input=duplicate, encoding='utf-8', stdout=subprocess.PIPE)
        assert bad.returncode == 1 and bad.stdout.count('error:') == 1, bad.stdout
        assert "tactic 'decide' proved" in bad.stdout and 'dot (cross a b) c ≠ 0\nis false' in bad.stdout
        print('Lean rejected a second copy of M87 in place of Triangulum.')
