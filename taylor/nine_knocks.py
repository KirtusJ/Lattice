"""Build Nine Knocks from Taylor's table and two competing drafts of the ending."""
import argparse
import csv
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.document import blank, encoded
from core.workspace import apply


# Host annotations. Keep Taylor's sentences intact in the selected bodies.
# Key the relation labels by target so reordering inputs cannot exchange them.
NOTES = {
    "kilns": ("Workshop", "Active",
              {"Firing test": "Tap a shard with a shell. A good batch rings."}, {}),
    "pilots": ("Trade", "Catalyst",
               {"Landmark": "A row of cobbles worn smooth down the middle."}, {}),
    "jars": ("Instrument", "Active",
             {"Pitch": "The narrowest neck sings first."},
             {"kilns": "fired at", "pilots": "placed by"}),
    "knocks": ("Protocol", "Catalyst",
               {"Signal": "Three sets of three, soft enough to hear the reply."},
               {"pilots": "takes watch from", "jars": "starts on"}),
    "weir": ("Structure", "Active",
             {"Hinge": "A row of eel bones threaded on copper wire."},
             {"kilns": "takes tiles from", "knocks": "closes on"}),
    "guild": ("Guild", "Active",
              {"Seal": "Two reed tips bent into the shape of a boat."},
              {"pilots": "shares boats with", "weir": "harvests at"}),
    "loom": ("Machine", "Active",
             {"Measure": "One high tide leaves a stripe across the cloth."},
             {"guild": "worked by", "weir": "driven by"}),
    "toll": ("Levy", "Active",
             {"Receipt": "The collector knots a blue thread around the oar."},
             {"jars": "paid in", "guild": "levied by"}),
    "rafts": ("Vessel", "Active",
              {"Home address": "A brass number on the door doubles as a bow plate."},
              {"loom": "woven on", "knocks": "launches by"}),
    "quay": ("Harbor", "Active",
             {"Moorings": "Each floating street keeps the order of its old house numbers."},
             {"toll": "holds jars from", "rafts": "shelters"}),
    "council": ("Protocol", "Catalyst",
                {"Roll call": "The ferryman reads the names of streets that lie underwater."},
                {"guild": "convened by", "quay": "draws seats from"}),
    "dives": ("Protocol", "Catalyst",
              {"Door lights": "A red cord ties each lamp to the hinge of a lost house."},
              {"pilots": "guided by", "jars": "follows echoes of", "quay": "descends from"}),
    "square": ("Design", "Seed",
               {"Prototype": "Pull the corner ropes and the meeting place rolls up like a sail."},
               {"rafts": "spans", "loom": "woven on", "council": "hosts"}),
    "vote": ("Ritual", "Catalyst",
             {"Ballot": "One free lamp per street. The inlet that catches the most lamps wins.",
              "After the count": "The pilots tow the whole city there at dawn."},
             {"dives": "excludes lamps of", "square": "assembles on", "pilots": "entrusts count to"}),
}

GUIDANCE = {
    "knocks": {"use": ["Pass the signal door to door from the waterline uphill."],
               "avoid": ["Never count an echo from the tiled gates as a knock."]},
    "council": {"use": ["Give each moored street one voice, however many doors it has."],
                "avoid": ["Never strike a street from the roll for an unpaid toll."]},
    "dives": {"use": ["Leave the red cords tied to the sunken doors."],
              "avoid": ["Never count a tethered lamp as a ballot."]},
}

# Ballots inherit council rules through the square. The square uses the rafts
# as a floor but does not forward their old launch signal.
FORWARD = {("quay", "rafts"), ("vote", "square")}


def during(start, end):
    return [{"type": "lattice/time/v1", "start": start, "end": end}]


def build():
    originals = {}
    with (ROOT / "taylor/nine-knocks.csv").open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            key = row["id"]
            kind, role, facts, relations = NOTES[key]
            links = [dict(to=t, type=relations[t], propagate=(key, t) in FORWARD)
                     for t in row["inputs"].split()]
            originals[key] = dict(id=key, title=row["title"], body=row["detail"], author="Taylor",
                                  kind=kind, role=role, facts=facts, links=links,
                                  components=during(int(row["start"]), int(row["end"])))
            if key in GUIDANCE:
                originals[key]["rules"] = GUIDANCE[key]

    # The author sketches the ending before finding the city's origins.
    steps = [
        dict(op="create", **originals["pilots"]),
        dict(op="create", id="vote", title=originals["vote"]["title"], kind="Ritual",
             role="Seed", author="Pilot's draft", components=during(5, 5),
             body="Only the pilots vote. Each sets a rushlight on the water over the drowned road. "
                  "The boats follow the brightest stream of lights.",
             links=[dict(to="pilots", type="decided by")]),
    ]
    for key, record in originals.items():
        if key in ("pilots", "vote"):
            continue
        if key == "dives":
            record = dict(id=key, title=record["title"], kind="Ritual", role="Seed",
                          author="Pilot's draft", components=during(5, 5),
                          body="On voting night the divers carry lamps below the quay. "
                               "The pilots look down through the planks for the line of the old road.",
                          links=[dict(to="pilots", type="lights a path for"),
                                 dict(to="quay", type="descends from")])
        steps.append(dict(op="create", **record))

    steps.extend([
        dict(op="lock", name="Pilots only"),
        # An alternate ending gives every raft a vote by cutting its lamp free.
        dict(op="revise", id="dives", author="Quay draft", kind="Protocol", role="Active",
             body="A diver knots one lamp below each raft. At dusk the pilots ring a handbell.",
             links=[dict(to="pilots", type="takes signal from"), dict(to="quay", type="descends from")],
             rules={"use": ["At the bell, cut every red cord and send the lamps adrift."],
                    "avoid": ["Never launch a second lamp from the same raft."]}),
        dict(op="revise", id="vote", author="Quay draft", role="Active",
             body="Each raft votes with the lamp tied beneath it. At the bell, cut its red cord. "
                  "The pilots tally the lights as they leave the quay and call the winning harbor.",
             links=[dict(to="dives", type="releases lights from"),
                    dict(to="quay", type="held at"), dict(to="pilots", type="counted by")]),
        dict(op="lock", name="A lamp per raft"),
        # Fork both stories from the early sketches. Preserve the incompatible
        # vote at v2 long enough to show drift, then a rollback without canon.
        dict(op="revise", base=1, **originals["dives"]),
        dict(op="lock", name="Sunken doors"),
        dict(op="select", id="dives", version=2),
        dict(op="canon", id="dives", chosen=False),
        dict(op="lock", name="Disputed lights"),
        dict(op="select", id="dives", version=3),
        dict(op="canon", id="dives", chosen=True),
        dict(op="revise", base=1, **originals["vote"]),
    ])
    ticks = iter(f"2026-12-26T09:{i:02d}:00Z" for i in range(60))
    return apply(blank("Nine Knocks"), steps, 0, ticks.__next__)[0]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    target = ROOT / "samples/nine-knocks.json"
    data = encoded(build()) + b"\n"
    if args.check:
        if data != target.read_bytes():
            raise SystemExit("Nine Knocks differs from the table and drafts")
        print("Nine Knocks matches")
    else:
        target.write_bytes(data)
