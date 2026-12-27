"""Test the distance input before interpreting radial elongation."""
import csv
import json
import math
from pathlib import Path
from statistics import median

root = Path(__file__).resolve().parents[2] / 'examples'
with (root/'virgo/groups.csv').open(encoding='utf-8') as stream:
    data = list(csv.DictReader(stream))
rows = [r for r in data if r['nest'] == '13418']
assert len(rows) == 49
assert {row['nest'] for row in data if row['objname'] == 'NGC1792'} == {'16779'}
records = {r['id']: r for r in json.loads((root/'Virgo.json').read_bytes())['revisions']}
d = [float(row['dcf2']) for row in rows]
print('Members, individual Mpc range and median', len(rows), min(d), max(d), median(d))
print('Group Mpc, median fractional error', {r['mDist'] for r in rows}, median(float(r['ed']) for r in rows))

# Translation to the Galactic centre must cancel between any two members.
def vector(r):
    a, b = map(math.radians, (float(r['ra']), float(r['dec'])))
    dist = float(r['dcf2']) * 1000
    return [dist * math.cos(b) * math.cos(a), dist * math.cos(b) * math.sin(a), dist * math.sin(b)]


def placed(r):
    return records['pgc_' + str(int(r['pgc']))]['components'][0]['xyz']


errors = [abs(math.dist(vector(a), vector(b)) - math.dist(placed(a), placed(b)))
          for i, a in enumerate(rows) for b in rows[:i]]
print('Pair count and max discrepancy in kpc', len(errors), max(errors))
assert max(errors) < 2e-8
