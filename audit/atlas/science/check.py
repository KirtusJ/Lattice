"""Compare the actual atlas projection with independent spherical calculations.

Run from a built checkout. No astronomy packages or network required.
"""
from collections import Counter
from copy import deepcopy
import csv
from decimal import Decimal
from itertools import combinations
import json
from math import asin, atan2, cos, degrees, dist, hypot, radians, sin, sqrt
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from core.atlas import project
from core.document import encoded, loads, validate
from core.handoff import check_packet
from core.query import packet
from core.workspace import View

BASE = ROOT / "examples/local_group"
INPUT = ROOT / "examples/Local-Group.json"
ANCHORS = ("mw", "m_031", "m_033")
GROUPS = ("dwarf_mw", "dwarf_m31", "dwarf_local_field")
# Independent conversion using hours, minutes and seconds for the Galactic centre.
CENTRE = (15 * (17 + 45/60 + 40/3600), -(29 + 28/3600))
TOL = 2e-8   # kpc, accounts for both ends rounded at 1e-8 kpc


def catalogue():
    with (BASE / "lvdb.csv").open(encoding="utf-8", newline="") as src:
        candidates = list(csv.DictReader(src))
    assert len(candidates) == len({r["key"] for r in candidates}) == 171
    assert Counter(r["table"] for r in candidates) == dict(
        anchor=3, dwarf_mw=65, dwarf_m31=40, dwarf_local_field=63
    )
    keep = {}
    crossing = []
    absent = []
    for row in candidates:
        key = row["key"]
        if key in ANCHORS:
            assert row["table"] == "anchor"
        elif (row["confirmed_dwarf"], row["confirmed_real"]) != ("1", "1"):
            continue
        elif row["table"] == GROUPS[-1]:
            d = Decimal(row["distance"])
            if not row["distance_em"] or not row["distance_ep"]:
                absent.append(key)
            elif d - Decimal(row["distance_em"]) <= 1000 < d + Decimal(row["distance_ep"]):
                crossing.append(key)
            if d > 1000:
                continue
        else:
            assert row["table"] in GROUPS[:2]
        keep[key] = row
    assert Counter(v["table"] for v in keep.values()) == dict(
        anchor=3, dwarf_mw=51, dwarf_m31=39, dwarf_local_field=13
    )
    assert crossing == ["aquarius_1"] and absent == ["agc_749235"]
    return keep


def distance(row, side=0):
    if row["key"] == "mw":
        assert side == 0
        return 8178 / 1000
    # From the definition of distance modulus in parsecs. Use decimal
    # exponentiation and the supplied modulus, independently of table d.
    mu = Decimal(row["distance_modulus"])
    if side != 0:
        mu += side * Decimal(row["distance_modulus_" + ("em" if side < 0 else "ep")])
    return float(10 * (Decimal(10) ** (mu / 5)) / 1000)


def spherical(row):
    return radians(float(row["ra"])), radians(float(row["dec"])), distance(row)


def chord(a, b):
    """3D law of cosines with haversine form to avoid near-zero cancellation."""
    ra, dec, r = a
    ra2, dec2, r2 = b
    h = sin((dec-dec2)/2)**2 + cos(dec)*cos(dec2)*sin((ra-ra2)/2)**2
    return sqrt((r-r2)**2 + 4*r*r2*h)


def direction(xyz):
    # Undo the origin shift using colatitude and the independent Galactic direction.
    x, y, z = xyz
    a, colat = radians(CENTRE[0]), radians(90 - CENTRE[1])
    x += 8.178 * sin(colat)*cos(a)
    y += 8.178 * sin(colat)*sin(a)
    z += 8.178 * cos(colat)
    length = hypot(x, y, z)
    return degrees(atan2(y, x)) % 360, degrees(asin(z/length)), length


def verify(points, src):
    assert set(points) == set(src)
    raw = {k: spherical(row) for k, row in src.items()}
    angular = radial = width = 0
    missing = []
    assert points["mw"]["xyz"] == [0, 0, 0]
    for key, row in src.items():
        item = points[key]
        info = item["info"]
        assert info["list"] == row["table"] and info["lvdb_key"] == key
        assert item["version"] == 1 and item["kind"] == "Galaxy" and not item["clipped"]
        assert len(item["body"]) <= 550 and len(item["source"]) <= 160
        assert info["ra_deg"] == float(row["ra"]) and info["dec_deg"] == float(row["dec"])
        ra, dec, depth = direction(item["xyz"])
        angular = max(angular, abs(ra-info["ra_deg"]), abs(dec-info["dec_deg"]))
        assert angular < 1e-7, ("axes", key)
        d = raw[key][2]
        radial = max(radial, abs(depth-d), abs(d-info["distance_kpc"]))
        if key != "mw":
            for sign, side in [(-1, "minus"), (1, "plus")]:
                error = abs(d-distance(row, sign))
                width = max(width, abs(error - info[f"distance_{side}_kpc"]))
            assert info["distance_ref"] == row["ref_distance"]
        else:
            assert (info["distance_stat_kpc"], info["distance_sys_kpc"]) == (0.013, 0.022)
        assert max(radial, width) < TOL, ("distance", key)
        if key in ANCHORS:
            size, err, label = {
                "mw": (5.75, 0.38, "Half-light radius"),
                "m_031": (5.3, 0.5, "Disk scale length"),
                "m_033": (1.8, 0.1, "Disk scale length"),
            }[key]
            assert item["measure"] == label and item["radius"] == size, ("anchor", key)
            assert info["radius_minus_kpc"] == info["radius_plus_kpc"] == err
        else:
            assert item["measure"] == "LVDB half-light / Plummer radius"
            assert info["size_ref"] == row["ref_structure"]
            assert abs(item["radius"] * 1000 - float(row["rhalf_physical"])) < 1e-7, ("unit", key)
            for side, suffix in [("minus", "em"), ("plus", "ep")]:
                value = row["rhalf_physical_" + suffix]
                sigma = info.get("radius_" + side + "_kpc")
                if value:
                    assert abs(1000*sigma-float(value)) < 1e-7
                else:
                    assert sigma is None, ("absent", key)
                    missing.append(key)
            near = min(ANCHORS, key=lambda k: chord(raw[key], raw[k]))
            assert points[near]["title"] in item["body"]
            assert f"at {chord(raw[key], raw[near]):.1f} kpc" in item["body"]
    assert Counter(missing) == {"ic_0010": 2, "ngc_0147": 2, "ngc_0185": 2}

    # Compare *all* pairs, not just the anchor examples. Then move the
    # origin to M33 and change units to parsecs for positions and radii.
    origin = points["m_033"]["xyz"]
    pc = {k: [1000*(x-c) for x, c in zip(p["xyz"], origin, strict=True)] for k, p in points.items()}
    maximum = 0
    results = {}
    for a, b in combinations(sorted(raw), 2):
        truth = chord(raw[a], raw[b])
        d = dist(points[a]["xyz"], points[b]["xyz"])
        changed = dist(pc[a], pc[b])
        maximum = max(maximum, abs(d-truth), abs(changed/1000-truth))
        assert maximum < TOL, ("pair", a, b)
        size = points[a]["radius"]
        assert abs((changed / (1000*size)) / (d / size) - 1) < 1e-12
        results[(a, b)] = d
    return {
        "pairs": len(results), "maxPairErrorKpc": maximum,
        "maxAngularErrorDeg": angular, "maxRadialErrorKpc": radial,
        "maxDistanceWidthErrorKpc": width,
        "samplePairsKpc": {f"{k}/{j}": round(results[tuple(sorted((k, j)))], 8)
                            for k, j in [("mw", "m_031"), ("mw", "m_033"), ("m_031", "m_033"),
                                         ("lmc", "smc"), ("m_031", "m_032")]},
    }


def sensitivity(points, src):
    # Move one dwarf at a time to either published distance-modulus
    # endpoint. Hold both angles and all three anchors at nominal values.
    def alternative(k, side):
        a, b, _ = spherical(src[k])
        return a, b, distance(src[k], side)

    sky = {k: spherical(row) for k, row in src.items()}
    changed = {}
    for k in sorted(src.keys() - set(ANCHORS)):
        nearest = []
        for side in [-1, 0, 1]:
            point = alternative(k, side)
            nearest.append(min(ANCHORS, key=lambda a: chord(point, sky[a])))
        if len(set(nearest)) > 1:
            changed[k] = nearest
            side = "lower" if nearest[0] != nearest[1] else "upper"
            winner = nearest[0] if side == "lower" else nearest[2]
            assert (f'{side} quoted distance instead makes {points[winner]["title"]} closest'
                    in points[k]["body"])
    assert set(changed) == {"andromeda_13", "andromeda_14", "lgs_3"}
    alternate = chord(alternative("m_031", +1), alternative("m_032", -1))
    assert f"{alternate:.0f} kpc" in points["m_032"]["body"]
    return {"nearestAtLowNominalHigh": changed, "fartherM31NearerM32Kpc": round(alternate, 5)}


def controls(points, src):
    # A reflection preserves every pairwise separation. The independent
    # inverse direction check must detect it anyway.
    bad = deepcopy(points)
    for p in bad.values():
        p["xyz"][0] *= -1
    for a, b in combinations(points, 2):
        assert dist(points[a]["xyz"], points[b]["xyz"]) == dist(bad[a]["xyz"], bad[b]["xyz"])
    cases = {"axes": bad}
    for name in ["unit", "anchor", "absent", "distance"]:
        cases[name] = deepcopy(points)
    cases["unit"]["smc"]["radius"] *= 1000
    cases["anchor"]["m_031"]["measure"] = "Half-light radius"
    cases["absent"]["ic_0010"]["info"]["radius_minus_kpc"] = 0
    cases["distance"]["mw"]["info"]["distance_kpc"] = 0
    for name, data in cases.items():
        try:
            verify(data, src)
        except AssertionError as error:
            assert error.args[0][0] == name, error
        else:
            raise AssertionError("undetected mutation " + name)
    return list(cases)


def run():
    if not __debug__:
        raise SystemExit("Assertions required")
    src = catalogue()
    wire = INPUT.read_bytes()
    assert subprocess.check_output([sys.executable, "-B", BASE / "build.py"]) == wire
    doc = validate(loads(wire))
    assert set(doc["heads"]) == set(src)
    assert len(doc["revisions"]) == len(doc["heads"]) == 106
    assert all(not r["links"] and r["role"] == "Seed" for r in doc["revisions"])
    view = View(doc)
    mesh = project(doc)
    assert not mesh["omitted"] and mesh["space"] == "physical" and mesh["unit"] == "kpc"
    assert mesh["frame"] == "Milky Way · ICRS axes"
    assert len(mesh["points"]) == 106
    assert project(doc, doc["locks"][0]["name"])["points"] == mesh["points"]
    shuffled = deepcopy(doc)
    shuffled["revisions"].reverse()
    assert project(validate(shuffled))["points"] == mesh["points"]
    assert [p["id"] for p in mesh["points"][:5]] == [*ANCHORS, "lmc", "smc"]
    rank = sorted(mesh["points"][5:], key=lambda p: (-p["radius"], p["id"]))
    assert all(90 > p["priority"] >= q["priority"] for p, q in zip(rank, rank[1:]))
    points = {p["id"]: p for p in mesh["points"]}
    results = verify(points, src)
    results.update(sensitivity(points, src))
    results["rejected"] = controls(points, src)
    for key in points:
        receipt = check_packet(packet(view, key), against=doc)
        assert receipt["inputs"] == receipt["links"] == 0
    assert encoded(doc) == wire
    results["checkedPackets"] = len(points)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    run()
