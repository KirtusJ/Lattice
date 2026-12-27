"""Build the regional sample offline, reusing the Local Group recipe verbatim."""
from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
from math import cos, radians, sin
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from core.document import blank, encoded
from core.workspace import apply
from examples.local_group import build as local


TABLE_HASH = "0d5d3a55880a9088ea7798009edc5b8034852c9dac8f1aa4bdba540c5712a5c5"
TITLE = "Virgo Supercluster region"
NESTS = {
    41220: "Virgo Cluster", 13418: "Fornax Cluster", 28630: "M81 group",
    46957: "Centaurus A group", 48082: "M83 group", 50063: "M101 group",
    39600: "M106 group", 32256: "M105 group", 43495: "M94 group",
    13826: "IC 342 group", 34695: "M66 group", 42407: "M104 group",
    2789: "NGC 253 group",
}
# Selected NGC aliases for readers. Match the entire designation, including suffixes.
MESSIER = {
    3031: 81, 3034: 82, 3351: 95, 3368: 96, 3379: 105, 3556: 108, 3623: 65,
    3627: 66, 4192: 98, 4254: 99, 4258: 106, 4303: 61, 4321: 100, 4374: 84,
    4382: 85, 4406: 86, 4472: 49, 4486: 87, 4501: 88, 4548: 91, 4552: 89,
    4579: 58, 4594: 104, 4621: 59, 4649: 60, 4736: 94, 4826: 64, 5055: 63,
    5236: 83, 5457: 101,
}
ALIASES = {f"NGC{ngc}": f"M{m}" for ngc, m in MESSIER.items()}
ALIASES["NGC5128"] = "Centaurus A"
# Priority controls label order only. M87 is the navigation target for the
# Virgo Cluster. M49 supplies the nest number in the source catalogue.
STOPS = (28630, 46957, 13418, 48082, 50063, 39600, 32256, 43495,
         13826, 34695, 42407, 2789)
PRIORITY = {key: 96 - i for i, key in enumerate(STOPS)}
PRIORITY[41361] = 99


def selected():
    data = (HERE / "groups.csv").read_bytes()
    if sha256(data).hexdigest() != TABLE_HASH:
        raise ValueError("GalaxyGroups projection changed. Recheck the extraction.")
    rows = list(csv.DictReader(StringIO(data.decode("ascii"))))
    if (len({int(r["pgc"]) for r in rows}) != 1352 or
            Counter(r["flag"] for r in rows) != {"0": 460, "1": 892} or
            sum(r["nest"] == "41220" for r in rows) != 161):
        raise ValueError("Unexpected regional selection")
    return rows


def local_steps():
    for revision in local.build()["revisions"]:
        step = {k: revision[k] for k in ("id", "title", "kind", "role", "author",
                                         "body", "facts", "components")}
        facts = step["facts"]
        facts["lvdb_table"] = facts["list"]
        facts["list"] = "Local Group"
        metric, section = step["components"]
        section["path"].insert(0, "Local Group")
        if step["id"] != "mw":
            metric["priority"] -= 1
        yield dict(op="create", **step)


def designation(pgc, name):
    if name.startswith("PGC"):
        return f"PGC {pgc}"
    label = re.sub(r"^(NGC|IC|UGC)0*(?=\d)", r"\1 ", name)
    return f"{ALIASES[name]} ({label})" if name in ALIASES else label


def entry(row, origin):
    pgc, nest, flag = (int(row[k]) for k in ("pgc", "nest", "flag"))
    group = NESTS.get(nest, f"Nest {nest}") if flag else None
    ra, dec = float(row["ra"]), float(row["dec"])
    alpha, delta = radians(ra), radians(dec)
    # dcf2 is in Mpc to two decimal places. Preserve it as an integer kpc
    # distance here and keep the unrounded Sun-to-Galactic-centre offset.
    distance = round(1000 * float(row["dcf2"]))
    sky = (cos(delta)*cos(alpha), cos(delta)*sin(alpha), sin(delta))
    xyz = [round(distance*u - offset, 8) for u, offset in zip(sky, origin, strict=True)]
    ed, name = float(row["ed"]), row["objname"]
    facts = dict(
        pgc=pgc, objname=name, flag=flag, nest=nest, ra_deg=ra, dec_deg=dec,
        coordinate_src=row["coordinate_src"], dcf2_mpc=float(row["dcf2"]),
        distance_kpc=distance, distance_error_fraction=ed,
        modulus_mag=float(row["DM"]), modulus_error_mag=float(row["eDM"]),
        distance_ref=f"GalaxyGroups 19e98da · all.iter.2.v40.group L{row['line']} · dcf2",
    )
    if group:
        facts["list"] = group
        membership = f"{group} · nest {nest}." if nest in NESTS else f"{group}."
    else:
        membership = "No group assigned in this catalogue."
    body = (f"PGC {pgc} · {membership} The nominal distance from the Sun is "
            f"{row['dcf2']} Mpc (dcf2). The catalogue gives a fractional distance "
            f"error of {ed:.0%} (ed).")
    if pgc == 41361:
        body += (" M87 marks the Virgo Cluster in this regional sample. "
                 "The Local Group is a separate destination. Distance errors "
                 "can make the cluster appear stretched along our line of sight.")
    elif pgc == 41220:
        body += " M49 supplies the catalogue number of this nest. Compare its distance with M87."
    elif name.startswith("PGC") and int(name[3:]) != pgc:
        body += f" The source name {name} conflicts with the numeric PGC key. Check identity before reuse."
    priority = PRIORITY.get(pgc, 80 if name in ALIASES else 55 if flag and pgc == nest else 10)
    metric = dict(type="lattice/metric/v1", space="physical", unit="kpc",
                  frame=local.FRAME, xyz=xyz, radius=None, measure="No galaxy size in sample",
                  source="Kourkchi & Tully · GalaxyGroups v40", priority=priority)
    path = [group or "Ungrouped"]
    if group and nest not in NESTS:
        path.insert(0, "Other nests")
    section = dict(type="lattice/section/v1", path=path)
    return dict(op="create", id=f"pgc_{pgc}", title=designation(pgc, name), kind="Galaxy",
                author="Lattice", role="Seed", facts=facts, body=body, components=[metric, section])


def build():
    origin = local.from_sun(local.selected()["mw"])
    steps = list(local_steps())
    steps.extend(entry(row, origin) for row in selected())
    steps.append(dict(op="lock", name="Virgo · regional sample"))
    doc = blank(TITLE)
    # The ordinary workspace API takes at most 1,000 changes in one batch.
    for i in range(0, len(steps), 1000):
        doc, _ = apply(doc, steps[i:i+1000], doc["generation"], lambda: "2026-12-27T00:00:00Z")
    return doc


if __name__ == "__main__":
    sys.stdout.buffer.write(encoded(build()))
