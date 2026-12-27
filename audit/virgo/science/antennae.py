"""Cross-check the interpretation of the Antennae pair against the saved workspace."""
from csv import DictReader
import json
from math import asin, cos, degrees, dist, hypot, isclose, radians, sin, sqrt
from pathlib import Path

data = Path(__file__).resolve().parents[3] / "examples"
with (data / "virgo/groups.csv").open(encoding="utf-8", newline="") as stream:
    rows = {r["pgc"]:r for r in DictReader(stream)}
workspace = json.loads((data / "Virgo.json").read_bytes())
current = {r["id"]:r for r in workspace["revisions"] if r["version"] == workspace["heads"][r["id"]]}
a,b = rows["37967"], rows["37969"]
assert (a["objname"],b["objname"]) == ("NGC4038","NGC4039")
positions = []
for r in (a,b):
    item = current["pgc_"+r["pgc"]]
    assert item["facts"]["distance_error_fraction"] == float(r["ed"])
    positions.append(next(c["xyz"] for c in item["components"] if c["type"]=="lattice/metric/v1"))
ra1,dec1,ra2,dec2 = [radians(float(r[k])) for r in (a,b) for k in ("ra","dec")]
h = sin((dec1-dec2)/2)**2 + cos(dec1)*cos(dec2)*sin((ra1-ra2)/2)**2
angle = degrees(2*asin(sqrt(h)))*3600
d1,d2 = [float(r["dcf2"])*1000 for r in (a,b)]
nominal = hypot(d1-d2, 2*sqrt(d1*d2*h))
assert isclose(dist(*positions), nominal, abs_tol=1e-6, rel_tol=0)
assert a["mDist"] == b["mDist"] == "21.60"
same_depth = 2*float(a["mDist"])*1000*sqrt(h)
print(f"Separation on sky {angle:.3f} arcsec, nominal {nominal:.3f} kpc, common-distance trial {same_depth:.3f} kpc")
assert 66 < angle < 67 and 1470 < nominal < 1471 and 6.9 < same_depth < 7.1
