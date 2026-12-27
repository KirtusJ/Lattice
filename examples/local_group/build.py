"""Emit the canonical Local Group example on stdout, from lvdb.csv only."""
from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from core.document import blank, encoded
from core.workspace import apply


TABLE_HASH = "f5609cca3998184f1719989939186a75c2a272ab57427a3b633cd0e95596d407"
EDITION = "LVDB v1.0.2"
FRAME = "Milky Way · ICRS axes"
LISTS = {
    "dwarf_mw": "Milky Way list",
    "dwarf_m31": "Andromeda list",
    "dwarf_local_field": "Local field · up to 1,000 kpc from Sun",
}
NAMES = {
    "mw": "Milky Way", "m_031": "Andromeda", "m_033": "Triangulum",
    "lmc": "Large Magellanic Cloud (LMC)", "smc": "Small Magellanic Cloud (SMC)",
}
PRIORITY = {"mw": 100, "m_031": 99, "m_033": 98, "lmc": 95, "smc": 94}
# Centre distance and structural size are independent measurements. These
# quoted sizes use the cited papers' distance assumptions, without rescaling.
SIZES = {
    "mw": ("Half-light radius", 5.75, 0.38, "Lian et al. 2024", "2406.05604"),
    "m_031": ("Disk scale length", 5.3, 0.5, "Courteau et al. 2011", "1106.3564"),
    "m_033": ("Disk scale length", 1.8, 0.1, "Williams et al. 2009", "0902.3460"),
}
GC = 8.178


def selected():
    data = (HERE / "lvdb.csv").read_bytes()
    if sha256(data).hexdigest() != TABLE_HASH:
        raise ValueError("LVDB projection changed. Recheck provenance before building.")
    rows = list(csv.DictReader(StringIO(data.decode("utf-8"))))
    keep = {}
    for row in rows:
        if row["table"] != "anchor":
            if row["confirmed_real"] != "1" or row["confirmed_dwarf"] != "1":
                continue
            if row["table"] == "dwarf_local_field" and float(row["distance"]) > 1000:
                continue
        key = row["key"]
        if key in keep:
            raise ValueError(f"Duplicate catalogue key {key}")
        keep[key] = row
    if Counter(r["table"] for r in keep.values()) != dict(
        anchor=3, dwarf_mw=51, dwarf_m31=39, dwarf_local_field=13
    ):
        raise ValueError("Unexpected selection")
    return keep


def distance(row):
    """Heliocentric kpc and two positive error widths where available."""
    if row["key"] == "mw":
        return GC, None, None
    if row["table"] != "anchor":
        return tuple(float(row[k]) for k in ("distance", "distance_em", "distance_ep"))

    def kpc(modulus):
        return 10 ** ((modulus - 10) / 5)

    mu = float(row["distance_modulus"])
    d = kpc(mu)
    return (d, d - kpc(mu - float(row["distance_modulus_em"])),
            kpc(mu + float(row["distance_modulus_ep"])) - d)


def from_sun(row):
    ra = math.radians(float(row["ra"]))
    dec = math.radians(float(row["dec"]))
    d = distance(row)[0]
    planar = d * math.cos(dec)
    return (planar * math.cos(ra), planar * math.sin(ra), d * math.sin(dec))


def radius(row):
    key = row["key"]
    if key in SIZES:
        measure, size, error, ref, paper = SIZES[key]
        return measure, size, error, error, ref, "arXiv:" + paper

    def parsec(field):
        return round(float(row[field]) / 1000, 10) if row[field] else None

    return ("LVDB half-light / Plummer radius", parsec("rhalf_physical"),
            parsec("rhalf_physical_em"), parsec("rhalf_physical_ep"),
            "Pace 2024", row["ref_structure"])


def describe(row, d, r, missing, anchors):
    key = row["key"]
    if key == "mw":
        return ("The Galactic centre anchors this map. The Sun lies 8.178 kpc away "
                "(GRAVITY Collaboration, 2019). Lian et al. (2024) estimate a half-light "
                "radius of 5.75 ± 0.38 kpc. Half the light lies inside that radius. "
                "The map stops at the scale of galaxies.")
    if key == "m_031":
        return (f"Andromeda (M31) is about {d:.0f} kpc from the Sun. Courteau et al. "
                "(2011) report a disk scale length of 5.3 ± 0.5 kpc at an assumed 785 kpc. "
                "The uncertainty reflects the spread among fits. This length describes "
                "the decline of disk light and leaves the outer extent open.")
    if key == "m_033":
        return (f"Triangulum (M33) is about {d:.0f} kpc from the Sun. Williams et al. "
                "(2009) reconstructed its inner stellar disk. Their 0.6 billion year "
                "lookback fit gives a scale length of 1.8 ± 0.1 kpc assuming a distance "
                "of 800 kpc. Other ages give different lengths.")
    extra = {
        "lmc": "Compare its distance to the Galactic centre with that of the Small Magellanic Cloud.",
        "smc": "Compare its separation from the Large Magellanic Cloud with their separation in projection.",
        "andromeda_18": "The 1,000 kpc selection limit applies only to the field list.",
        "triangulum_2": "This is Triangulum II. The spiral Triangulum has the separate ID m_033.",
        "m_032": "Moving M31 to its upper distance estimate and M 32 to its lower one "
                 "changes their separation to about 47 kpc.",
        "andromeda_13": "Using the upper quoted distance instead makes Triangulum closest.",
        "andromeda_14": "Using the lower quoted distance instead makes Andromeda closest.",
        "lgs_3": "Using the lower quoted distance instead makes Andromeda closest.",
        "aquarius_1": "The upper distance bound crosses the field selection limit of 1,000 kpc.",
    }.get(key, "")
    if missing:
        extra = "The catalogue gives no uncertainty for this radius."
    label = NAMES.get(key, row["name"])
    if key in ("lmc", "smc"):
        label = "The " + label
    scale = f"{r:.2f} kpc" if r >= 1 else f"{r * 1000:.3g} pc"
    nearest, separation = min(
        ((k, math.dist(from_sun(row), v)) for k, v in anchors.items()),
        key=lambda pair: pair[1]
    )
    anchor = "the Milky Way" if nearest == "mw" else NAMES[nearest]
    return (f"{label} lies about {d:.1f} kpc from the Sun. "
            f"Of the three anchors, {anchor} is closest in this reconstruction "
            f"at {separation:.1f} kpc. LVDB gives a half-light or Plummer radius "
            f"of {scale}. {extra}").rstrip()


def entry(row, anchors, priority):
    origin = anchors["mw"]
    key = row["key"]
    d, em, ep = distance(row)
    values = [round(x - x0, 8) for x, x0 in zip(from_sun(row), origin, strict=True)]
    measure, size, rm, rp, ref, size_ref = radius(row)
    component = dict(type="lattice/metric/v1", space="physical", unit="kpc",
                     frame=FRAME, xyz=values, radius=size, measure=measure,
                     source=f"{EDITION} · {ref}", priority=priority)
    path = [] if key in SIZES else [LISTS[row["table"]]]
    facts = dict(
        ra_deg=float(row["ra"]), dec_deg=float(row["dec"]),
        distance_kpc=round(d, 8), distance_minus_kpc=None if em is None else round(em, 8),
        distance_plus_kpc=None if ep is None else round(ep, 8),
        radius_kpc=size, radius_minus_kpc=rm, radius_plus_kpc=rp,
        list=row["table"], lvdb_key=key, catalogue=EDITION,
        distance_ref=row["ref_distance"] or "GRAVITY Collaboration 2019 · arXiv:1904.05721",
        size_ref=size_ref, radius_measure=measure,
    )
    if key == "mw":
        facts.update(distance_stat_kpc=0.013, distance_sys_kpc=0.022)
    else:
        facts.update(modulus_mag=float(row["distance_modulus"]),
                     modulus_minus_mag=float(row["distance_modulus_em"]),
                     modulus_plus_mag=float(row["distance_modulus_ep"]))
    if key in ("m_031", "m_033"):
        facts["size_assumed_distance_kpc"] = 785 if key == "m_031" else 800
    elif key not in SIZES:
        facts["rhalf_arcmin"] = float(row["rhalf"])
    return dict(op="create", id=key, title=NAMES.get(key, row["name"]), kind="Galaxy",
                author="Lattice", role="Seed", facts=facts, body=describe(row, d, size, rm is None, anchors),
                components=[component, dict(type="lattice/section/v1", path=path)])


def build():
    rows = selected()
    anchors = {key: from_sun(rows[key]) for key in SIZES}
    # Priority directs the camera's labels. It conveys no estimate of mass or confidence.
    ranks = sorted(rows.keys() - PRIORITY.keys(), key=lambda k: (-radius(rows[k])[1], k))
    priorities = {k: 89 - i * 88 // (len(ranks) - 1) for i, k in enumerate(ranks)}
    priorities.update(PRIORITY)
    steps = [entry(rows[k], anchors, priorities[k]) for k in [*PRIORITY, *ranks]]
    steps.append(dict(op="lock", name="Local Group · catalogue selection"))
    return apply(blank("Local Group"), steps, 0, lambda: "2026-12-26T00:00:00Z")[0]


if __name__ == "__main__":
    sys.stdout.buffer.write(encoded(build()))
