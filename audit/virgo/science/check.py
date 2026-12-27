"""Check the actual Atlas against the two catalogues and challenge its geometry.

Run in a built checkout. An optional path to all.iter.2.v40.group also
checks every extraction decision against the original pipe-delimited file.
"""
from collections import Counter
import csv
from decimal import Decimal
from hashlib import sha256
from itertools import combinations
import json
from math import asin, cos, degrees, dist, log, log10, radians, sin
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from core.atlas import project
from core.document import encoded, loads, validate
from core.regions import Regions
from core.workspace import View
# These existing reference formulas use no code from either example builder.
from audit.atlas.science.check import catalogue, chord, direction, spherical


EXAMPLES = ROOT / "examples"
VIRGO = EXAMPLES / "virgo"
M87 = "pgc_41361"
TOL = 2e-8  # kpc. Both endpoints are rounded per axis at 1e-8 kpc.
# Hipparcos vol. 1, equation 1.5.11. Galactic unit vector -> equatorial.
ROTATION = (
    (-0.0548755604, +0.4941094279, -0.8676661490),
    (-0.8734370902, -0.4448296300, -0.1980763734),
    (-0.4838350155, +0.7469822445, +0.4559837762),
)


def reextract(path, rows):
    # Select separately, by fixed column indices, with integer hundredths of
    # a Mpc. Also check the exact bytes produced by the public extractor.
    assert subprocess.check_output([sys.executable, "-B", VIRGO / "extract.py", path]) == (
        VIRGO / "groups.csv").read_bytes()
    kept, rejected = [], Counter()
    virgo, positive = 0, 0
    with path.open(encoding="ascii") as src:
        reader = csv.reader(src, delimiter="|")
        header = [s.strip() for s in next(reader)]
        for line, values in enumerate(reader, 2):
            flag, d = int(values[1]), int(values[14].strip().replace(".", ""))
            if flag == 1 and int(values[30]) == 41220:
                virgo += 1
                positive += d > 0
            if flag not in (0, 1):
                rejected["otherFlag"] += 1
            elif d == 0:
                rejected["missing"] += 1
            elif d <= 200:
                rejected["near"] += 1
            elif d > 2500:
                rejected["far"] += 1
            else:
                kept.append((line, values))
    assert rejected == dict(otherFlag=1545, missing=11993, near=78, far=1567)
    assert (virgo, positive) == (713, 170)
    for (line, values), row in zip(kept, rows, strict=True):
        assert line == int(row["line"])
        assert all(values[header.index(k)].strip() == v for k, v in row.items() if k != "line")


def inputs(rows):
    result = {k: spherical(r) for k, r in catalogue().items()}
    assert len(rows) == 1352 and len(result) == 106
    for row in rows:
        key = "pgc_" + str(int(row["pgc"]))
        assert key not in result, ("duplicate", key)
        d = Decimal(row["dcf2"])
        assert row["flag"] in ("0", "1") and 2 < d <= 25
        result[key] = (radians(float(row["ra"])), radians(float(row["dec"])), float(d * 1000))
    return result


def direction_error(row, xyz):
    # Reconstruct the equatorial unit vector from the supplied *Galactic*
    # columns, then compare it with the actual rendered point from the Sun.
    l, b = radians(float(row["gl"])), radians(float(row["gb"]))
    g = cos(l)*cos(b), sin(l)*cos(b), sin(b)
    expected = [sum(a*v for a, v in zip(line, g)) for line in ROTATION]
    # direction(xyz) already reverses the translation using sexagesimal
    # Galactic-centre coordinates. Recover the plotted line of sight.
    ra, dec, _ = direction(xyz)
    a, d = radians(ra), radians(dec)
    actual = cos(a)*cos(d), sin(a)*cos(d), sin(d)
    return 3600 * degrees(2*asin(dist(expected, actual)/2))


def check_source(rows, records, points):
    virgo, labels, names = [], {}, []
    error, modulus, fraction = 0., 0., 0.
    assert Counter(r["flag"] for r in rows) == {"0": 460, "1": 892}
    assert sum(Decimal(r["dcf2"]) == 25 for r in rows) == 7
    for row in rows:
        pgc, nest = int(row["pgc"]), int(row["nest"])
        key = f"pgc_{pgc}"
        p, f = points[key], records[key]["facts"]
        d, ed, name = float(row["dcf2"]), float(row["ed"]), row["objname"]
        assert f["objname"] == name and f["pgc"] == pgc and f["nest"] == nest
        assert f["coordinate_src"] == row["coordinate_src"] == "LEDA"
        assert f["flag"] == int(row["flag"])
        assert f["distance_error_fraction"] == ed and f["dcf2_mpc"] == d
        assert f["modulus_mag"] == float(row["DM"]) and f["modulus_error_mag"] == float(row["eDM"])
        assert p["info"]["ra_deg"] == float(row["ra"]) and p["info"]["dec_deg"] == float(row["dec"])
        assert f"L{row['line']} · dcf2" in p["info"]["distance_ref"]
        assert f"PGC {pgc} " in p["body"] and f"{ed:.0%} (ed)" in p["body"]
        assert p["radius"] is None and p["measure"] == "No galaxy size in sample"
        if name.startswith("PGC") and int(name[3:]) != pgc:
            names.append(pgc)
            assert p["title"] == f"PGC {pgc}" and name in p["body"] and "conflicts" in p["body"]
        if row["flag"] == "0":
            assert "list" not in p["info"]
        else:
            label = p["info"]["list"]
            assert labels.setdefault(nest, label) == label
            if nest == 41220:
                virgo.append(d)
        error = max(error, direction_error(row, p["xyz"]))
        modulus = max(modulus, abs(25 + 5*log10(d) - float(row["DM"])))
        fraction = max(fraction, abs(log(10)/5 * float(row["eDM"]) - ed))
    assert len(labels) == len(set(labels.values())) == 353
    assert labels[41220] == "Virgo Cluster" and labels[28630] == "M81 group"
    assert (len(virgo), min(virgo), max(virgo)) == (161, 10.81, 25.0)
    assert names == [44536] and error < 1 and modulus < 0.005 and fraction < 0.005
    return dict(maxGalacticDiscrepancyArcsec=round(error, 6),
                maxModulusDiscrepancyMag=round(modulus, 7),
                maxFractionalErrorDiscrepancy=round(fraction, 7),
                virgoDistancesMpc=[min(virgo), sorted(virgo)[80], max(virgo)],
                distinctVirgoDistances=len(set(virgo)), conflictingNameKeys=names)


def check_position(xyz, reference):
    a, d, r = direction(xyz)
    ra, dec, depth = reference
    angle = max(abs(a-degrees(ra)), abs(d-degrees(dec)))
    delta = abs(r-depth)
    assert angle < 1e-7 and delta < TOL, ("position", angle, delta)
    return angle, delta


def geometry(points, src):
    assert points.keys() == src.keys() and points["mw"]["xyz"] == [0, 0, 0]
    angle, radial, worst = 0., 0., 0.
    for key, position in src.items():
        a, d = check_position(points[key]["xyz"], position)
        assert abs(points[key]["info"]["distance_kpc"] - position[2]) < TOL
        angle, radial = max(angle, a), max(radial, d)
    count = 0
    for a, b in combinations(src, 2):
        observed = dist(points[a]["xyz"], points[b]["xyz"])
        worst = max(worst, abs(chord(src[a], src[b]) - observed))
        assert worst < TOL, ("pair", a, b, worst)
        count += 1
    return dict(pairs=count, maxPairDiscrepancyKpc=round(worst, 12),
                maxInverseAngleDeg=round(angle, 12), maxRadialDiscrepancyKpc=round(radial, 12),
                exampleKpc={f"{a}/{b}": round(chord(src[a], src[b]), 5) for a, b in
                            (("mw", M87), ("mw", "m_031"), (M87, "pgc_41220"),
                             (M87, "pgc_41327"), ("pgc_28630", "pgc_28655"))})


def sensitivity(rows, src):
    # Hold every other distance fixed. One fractional error is a diagnostic
    # perturbation only. No distribution or independence is assumed.
    by_id = {"pgc_" + r["pgc"]: r for r in rows}
    ed = float(by_id[M87]["ed"])
    a, d, r = src[M87]
    nearest = []
    for factor in (1-ed, 1, 1+ed):
        loc = (a, d, r*factor)
        sep, key = min((chord(loc, pos), key) for key, pos in src.items() if key != M87)
        nearest.append([by_id[key]["objname"], round(sep, 3)])
    assert len({k for k, _ in nearest}) == 3
    group = {k: (*src[k][:2], float(row["mDist"]) * 1000) for k, row in by_id.items()}
    limits = [(Decimal(row["dcf2"]), Decimal(row["ed"])) for row in rows]
    return dict(nearestToM87LowNominalHighKpc=nearest,
                changedByMean=sum(abs(src[k][2]-v[2]) > TOL for k, v in group.items()),
                forcedMeanM87ToNGC4486BKpc=round(chord(group[M87], group["pgc_41327"]), 5),
                nearCrossings=sum(d*(1-e) <= 2 for d, e in limits),
                farCrossings=sum(d*(1+e) > 25 for d, e in limits))


def controls(rows, points, src):
    x, y, z = points[M87]["xyz"]
    # A global X reflection preserves every separation. Checking a single
    # off-axis source independently is enough to expose that reflection.
    assert dist((x, y, z), (0, 0, 0)) == dist((-x, y, z), (0, 0, 0))
    a, b, d = src["mw"]
    offset = d*cos(b)*cos(a), d*cos(b)*sin(a), d*sin(b)
    no_shift = [p+o for p, o in zip((x, y, z), offset)]
    mean = [p*15.76/16.52 - o for p, o in zip(no_shift, offset)]
    wrong_scale = [p/1000-o for p, o in zip(no_shift, offset)]
    rejected = []
    for name, bad in (("reflection", (-x, y, z)), ("missingOrigin", no_shift),
                      ("MpcAsKpc", wrong_scale), ("groupMean", mean)):
        try:
            check_position(bad, src[M87])
        except AssertionError as error:
            assert error.args[0][0] == "position"
            rejected.append(name)
        else:
            raise AssertionError(f"Missed {name}")
    try:
        inputs(rows[:-1] + [rows[0]])
    except AssertionError as error:
        assert error.args[0][0] == "duplicate"
        rejected.append("duplicate")
    else:
        raise AssertionError("Missed duplicate")
    return rejected


def check_sections(doc, atlas):
    # The diagram groups small nests under one heading. The Atlas keeps
    # each actual nest independent and never groups all isolated objects.
    regions = Regions(View(doc), atlas["snapshot"])
    sections = {g["title"]: g["count"] for g in regions.frame()["groups"]}
    labels = Counter(p["info"].get("list") for p in atlas["points"])
    assert len(sections) == 16 and labels[None] == 460
    del labels[None]
    nested = [k for k in labels if k.startswith("Nest ")]
    assert len(nested) == 340 and sum(labels[k] for k in nested) == 582
    named = {k: v for k, v in labels.items() if not k.startswith("Nest ")}
    assert sections == {**named, "Other nests": 582, "Ungrouped": 460}
    assert named["Local Group"] == 106
    for key, title in ((M87, "Virgo Cluster"), ("mw", "Local Group"), ("pgc_28630", "M81 group")):
        hit = regions.locate(key)
        assert [*hit["trail"], hit][1]["title"] == title
    return len(named)


def run():
    if not __debug__ or len(sys.argv) > 2:
        raise SystemExit("Run without -O and with at most one upstream filename")
    with (VIRGO / "groups.csv").open(encoding="ascii", newline="") as f:
        rows = list(csv.DictReader(f))
    if len(sys.argv) > 1:
        reextract(Path(sys.argv[1]), rows)
    wire = (EXAMPLES / "Virgo.json").read_bytes()
    assert subprocess.check_output([sys.executable, "-B", VIRGO / "build.py"]) == wire
    doc = validate(loads(wire))
    assert encoded(doc) == wire and len(doc["revisions"]) == len(doc["heads"]) == 1458
    records = {r["id"]: r for r in doc["revisions"]}
    assert all(r["role"] == "Seed" and not r["links"] for r in records.values())
    atlas = project(doc)
    assert atlas["space"] == "physical" and atlas["unit"] == "kpc"
    assert atlas["frame"] == "Milky Way · ICRS axes" and atlas["omitted"] == 0
    assert project(doc, doc["locks"][0]["name"])["points"] == atlas["points"]
    points = {p["id"]: p for p in atlas["points"]}
    assert list(points)[:5] == ["mw", M87, "m_031", "m_033", "pgc_28630"]
    assert [points["pgc_" + k]["title"] for k in ("41361", "41377", "41327")] == [
        "M87 (NGC 4486)", "NGC 4486A", "NGC 4486B"]
    assert all(not p["clipped"] and p["version"] == 1 for p in points.values())
    assert len({p["title"] for p in points.values()}) == 1458
    original = validate(loads((EXAMPLES / "Local-Group.json").read_bytes()))
    baseline = project(original)["points"]
    assert len(baseline) == 106
    for old in baseline:
        p = points[old["id"]]
        assert p["info"]["list"] == "Local Group"
        assert records[p["id"]]["facts"]["lvdb_table"] == old["info"]["list"]
        assert {**p, "priority": old["priority"], "info": {**p["info"], "list": old["info"]["list"]}} == old
    src = inputs(rows)
    result = dict(sha256=sha256(wire).hexdigest(), local=len(baseline), external=len(rows),
                  namedLists=check_sections(doc, atlas), source=check_source(rows, records, points),
                  geometry=geometry(points, src),
                  scenarios=sensitivity(rows, src), rejected=controls(rows, points, src))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    run()
