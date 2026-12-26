"""Generate the thirty-day Archipelago ledger from Taylor's port table."""
import csv
from datetime import datetime, timedelta
from pathlib import Path

from .document import blank
from .temporal import TIME_TAG
from .workspace import apply


# One vessel starts at each port, in the order of the port register.
FLEET = (
    "Wild Plum", "Riddle", "Sand Martin", "Little Bear",
    "High Water", "Buttonwood", "Firefly", "Half Moon",
    "Kingfisher", "Quiet Hour", "North Star", "Kettle",
    "Windfall", "Cloudburst", "Red Ribbon", "Hot Pepper",
    "Lucky Six", "Marigold", "Thunder", "Silver Spoon",
    "Snow Finch", "Bumblebee", "Chalk Line", "Night Jar",
)


def key(name):
    return name.lower().replace(" ", "-")


def pin(target, relation, forward=False):
    return dict(to=target, type=relation, propagate=forward)


def create(record, title, kind, role, start, end, body, links=(), *, author="Harbor office", **fields):
    return dict(op="create", id=record, title=title, kind=kind, role=role, body=body,
                author=author, links=list(links),
                components=[dict(type=TIME_TAG, start=start, end=end)], **fields)


def traffic(ports):
    for port, ship in zip(ports, FLEET, strict=True):
        home = key(port["port"])
        yield create(home, port["port"], "Port", "Catalyst", 1, 30, port["custom"],
                     facts={"Cargo": port["cargo"]}, author="Taylor")
        yield create("ship-" + key(ship), ship, "Vessel", "Active", 1, 30,
                     f"The {ship} starts the month at {port['port']}.",
                     [pin(home, "registered at")])

    # Six circuits of four islands. On every sixth sailing the entire fleet
    # crosses seven ports back in the register. Both schedules are permutations.
    fleet = FLEET
    for day in range(2, 30):
        arriving = [None] * len(ports)
        for i, ship in enumerate(fleet):
            if day % 6 == 1:
                j = (i - 7) % len(ports)
            else:
                j = i - 1 if i % 4 else i + 3
            arriving[j] = ship
            source, buyer = ports[i]["port"], ports[j]["port"]
            cargo = ports[i]["cargo"]
            order = f"order-{day-1:02}-{key(buyer)}"
            shipment = f"shipment-{day:02}-{key(source)}"
            landing = f"landing-{day+1:02}-{key(buyer)}"
            # The two regatta orders each supply four crates of six.
            festival = buyer == "Lantern Reach" and day in (13, 14)
            crates = 4 if festival else 2 + (day * 5 + i * 3) % 11
            lot = {"Cargo": cargo, "Crates": crates}
            if festival:
                lot["Units per crate"] = 6

            yield create(order, f"Day {day-1} · {buyer} orders {cargo}", "Order", "Seed", day-1, day+1,
                         f"Reserve {crates} crates of {cargo} at {source} for delivery on day {day+1}.",
                         [pin(key(buyer), "ordered by"), pin(key(source), "sourced from")], facts=lot.copy())
            yield create(shipment, f"Day {day} · {ship} to {buyer}", "Shipment", "Active", day, day+1,
                         f"The {ship} sails from {source} at dusk. Its manifest lists {crates} crates of {cargo}.",
                         [pin(order, "fills"), pin("ship-" + key(ship), "carried by"),
                          pin(key(source), "loads at")], facts=lot.copy())
            yield create(landing, f"Day {day+1} · {cargo} at {buyer}", "Landing", "Active", day+1, day+1,
                         f"At dawn the clerk counts {crates} crates of {cargo} from the {ship}.",
                         [pin(shipment, "counts"), pin(key(buyer), "unloaded at")], facts=lot.copy())
        fleet = arriving


def regatta():
    yield create("race-code", "The bell at dusk", "Protocol", "Catalyst", 13, 15,
                 "A pennant tells the judges which crew passed. A light tells them where the boat is.",
                 [pin("lantern-reach", "applies at")],
                 rules={"use": ["Issue one pennant and one beeswax taper to each skiff.",
                                "Use only the two lots reserved for Moonwake."],
                        "avoid": ["Unlit boats on the starting line."]})
    yield create("flag-plan", "Colors for the crews", "Plan", "Active", 14, 15,
                 "Sew a number on each silk pennant from Kite Sound. Four crates of six cover all 24 crews.",
                 [pin("landing-14-lantern-reach", "draws pennants from")], facts={"Pennants": 24})
    yield create("lamp-plan", "Lights for the skiffs", "Plan", "Active", 15, 15,
                 "Fit the glass lamps with tapers from Wick Atoll. Four crates of six will light all 24 boats.",
                 [pin("landing-15-lantern-reach", "draws tapers from"), pin("race-code", "follows")],
                 facts={"Tapers": 24})
    yield create("moonwake", "Moonwake regatta", "Event", "Catalyst", 15, 15,
                 "At dusk, 24 skiffs will race around the glassworks at Lantern Reach. "
                 "Can every boat take its place when the bell rings?",
                 [pin("lantern-reach", "held at"), pin("lamp-plan", "lit by", True),
                  pin("flag-plan", "identified by")], facts={"Skiffs": 24})


def build():
    with (Path(__file__).resolve().parents[1] / "taylor/ports.csv").open(encoding="utf-8", newline="") as f:
        ports = list(csv.DictReader(f))
    # Enter records by first active day. A correction to day 15 arrives after
    # the entire month has been entered, keeping edit history distinct from time.
    steps = sorted([*traffic(ports), *regatta()], key=lambda op: op["components"][0]["start"])
    steps.append(dict(op="lock", name="Before recount"))
    steps.append(dict(op="revise", id="landing-15-lantern-reach", author="Lantern Reach clerk",
                      body="The fourth crate held brass molds. Only three crates contained tapers. "
                           "At six per crate, the crews have 18 lights.",
                      facts={"Cargo": "beeswax tapers", "Crates": 3, "Units per crate": 6}))
    start = datetime(2026, 12, 26, 10)
    clock = ((start + timedelta(seconds=i)).isoformat() + "Z" for i in range(len(steps)))
    doc = blank("Archipelago")
    for i in range(0, len(steps), 1000):
        doc, _ = apply(doc, steps[i:i+1000], doc["generation"], clock.__next__)
    return doc
