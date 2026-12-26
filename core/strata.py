"""A synthetic cave survey with persistent, revision-specific positions."""
import csv
from datetime import datetime, timedelta
from pathlib import Path

from .document import blank
from .placement import PLACE_TAG
from .temporal import TIME_TAG
from .workspace import apply


# Integer centimetres throughout the traverse. Using tabulated headings also
# keeps the saved sample independent of platform trigonometric approximations.
QUADRANT = ((1000, 0), (924, 383), (707, 707), (383, 924))
ROUTES = "abcdefgh"
SHIFTS = len(ROUTES) * 3


def heading(i):
    x, y = QUADRANT[i % 4]
    for _ in range((i // 4) % 4):
        x, y = -y, x
    return x, y


def position(point, shift, featured=False):
    east, south, depth = point
    xyz = [east / 8000, south / 8000, (depth - 4500) / 4500]
    return dict(facts={"East (cm)": east, "South (cm)": south, "Depth (cm)": depth},
                components=[dict(type=TIME_TAG, start=shift, end=SHIFTS),
                            dict(type=PLACE_TAG, xyz=xyz, featured=featured)])


def pin(key, relation):
    return dict(to=key, type=relation)


def traverse(site, number, arm, origin):
    """One spoke with two side trails. Adjacent spokes have matching profiles."""
    key = site["id"]
    azimuth = number * 5 + 2 * arm
    shift = number // 4 * len(ROUTES) + arm + 1
    route = ROUTES[arm].upper()
    prefix = f"{key}-{ROUTES[arm]}-"
    points = {0: origin}
    # The two side trails leave the main spoke at marks 4 and 7. A second
    # reference at the same mark on the preceding spoke closes each profile.
    for start, stop, fork, turn in ((1, 10, 0, 0), (11, 17, 4, -3), (18, 24, 7, 3)):
        for i in range(start, stop + 1):
            pred = fork if i == start else i - 1
            x, y, z = points[pred]
            phase = 31 * arm + 41 * number + 17 * i
            length = (165 if not turn else 113) + phase % 31
            bend = (number + arm + i // 3) % 3 - 1
            hx, hy = heading(azimuth + turn + bend)
            drop = ((number * 3 + arm * 7 + turn) % 11 - 5) * 13
            points[i] = (x + hx * length // 1000, y + hy * length // 1000, z + drop + phase % 43 - 21)
            links = [pin(prefix + str(pred) if pred else key, "measured from")]
            if arm:
                links.append(pin(f"{key}-{ROUTES[arm - 1]}-{i}", "cross section"))
            side = {-3: "left spur", 0: "main traverse", 3: "right spur"}[turn]
            yield dict(op="create", id=prefix + str(i), title=f"{site['name']} {route}{i:02}",
                       kind="Mark", role="Seed" if turn else "Active", author="Survey team", links=links,
                       body=f"Depth {points[i][2] / 100:.2f} m · shift {shift}. "
                            f"{site['name']}, {side} {route}, mark {i}.",
                       **position(points[i], shift))


def build():
    with (Path(__file__).resolve().parents[1] / "taylor/strata.csv").open(encoding="utf-8", newline="") as f:
        table = list(csv.DictReader(f))

    rows = []
    stations = {}
    for i, site in enumerate(table):
        key = site["id"]
        origin = tuple(int(site[field]) * 100 for field in ("east", "south", "depth"))
        stations[key] = origin
        links = []
        if i >= 4:
            links.append(pin(table[i - 4]["id"], "below"))
        if i % 4:
            links.append(pin(table[i - 1]["id"], "tied to"))
        if i % 4 == 3:
            links.append(pin(table[i - 3]["id"], "closes loop at"))
        rows.append(dict(op="create", id=key, title=site["name"], kind="Station", role="Catalyst",
                         author="Taylor", links=links, **position(origin, 1, True),
                         body=f"Control point {site['depth']} m below the datum. Landmark · {site['feature']}. "
                              "Each of eight traverses has two provisional spurs."))
    for i, site in enumerate(table):
        for arm in range(len(ROUTES)):
            rows.extend(traverse(site, i, arm, stations[site["id"]]))

    x, y, z = stations["cu"]
    rows.append(dict(op="create", id="arch-tip", title="Quartz crown", kind="Observation",
                     role="Active", author="Survey team", links=[pin("cu", "above")],
                     body="The first sheet gives 10.6 m for the underside of the arch, directly above Crown Rim.",
                     **position((x, y, 1060), 1)))
    rows.append(dict(op="create", id="arch-card", title="Quartz arch exhibit", kind="Caption",
                     role="Catalyst", author="Exhibit team", **position((x - 800, y + 1100, z + 200), 8),
                     body="The plaque reads “4.4 m above Crown Rim.” Does that still hold? Compare floor minus "
                          "crown depth in Survey draft and Depth correction. These coordinates locate the fictional plaque.",
                     links=[pin("cu", "floor"), pin("arch-tip", "underside")]))
    rows.sort(key=lambda r: r["components"][0]["start"])
    rows.extend([
        dict(op="lock", name="Survey draft"),
        dict(op="revise", id="arch-tip", author="Survey team",
             body="Corrected depth 11.4 m. Add the 40 cm offset to the raw reading of 11 m. "
                  "The first sheet subtracted it. Crown Rim is unchanged.",
             **position((x, y, 1140), 1)),
        dict(op="lock", name="Depth correction"),
    ])
    # The world axis is a survey shift, independent of the synthetic entry clock.
    start = datetime(2026, 12, 26, 10)
    clock = ((start + timedelta(seconds=i)).isoformat() + "Z" for i in range(len(rows)))
    doc = blank("Strata")
    for i in range(0, len(rows), 1000):
        doc, _ = apply(doc, rows[i:i + 1000], doc["generation"], clock.__next__)
    return doc
