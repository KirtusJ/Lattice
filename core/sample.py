"""Bundled Lattice examples and the six-record Glass Bay acceptance case."""
from pathlib import Path
from .document import blank, loads, require, validate
from .workspace import apply


SAMPLES = {"glass-bay":"glass-bay.json", "tide":"tide.json",
           "review":"review/browser.json", "observatory":"observatory.json",
           "nine-knocks":"nine-knocks.json"}
SKIES = {"local-group":"Local-Group.json", "virgo":"Virgo.json"}
SAMPLE_NAMES = ("first-light", *SAMPLES, *SKIES, "archipelago", "strata")


def sample(name):
    require(type(name) is str and name in SAMPLE_NAMES, "Unknown example", "sample")
    if name == "first-light":
        from .first_light import sample as first_light
        return first_light()
    if name in SKIES:
        return validate(loads((Path(__file__).resolve().parents[1]/"examples"/SKIES[name]).read_bytes()))
    if name == "strata":
        from .strata import build
        return build()
    if name == "archipelago":
        from .archipelago import build
        return build()
    if name in ("glass-bay", "tide"):
        return example(name == "tide")
    return validate(loads((Path(__file__).resolve().parents[1]/"samples"/SAMPLES[name]).read_bytes()))


def example(small=False):
    steps = []

    def add(key, title, kind, role, body, links=(), **data):
        steps.append({"op": "create", "id": key, "title": title, "kind": kind, "role": role, "body": body,
                      "author": "Glass Bay", "links": [dict(to=k, type=t, propagate=p) for k, t, p in links], **data})

    add("gauge", "Tide gauge", "Observation", "Active",
        "The gauge at Pier 3 read 82 cm. Keep the raw reading alongside any correction.",
        facts={"Station": "GB-03", "Height": "82 cm"}, payload={"cm": 82, "simulated": True})
    add("rule", "Photo rule", "Protocol", "Catalyst",
        "Photograph the same stretch of the shore from one of two fixed cameras.",
        rules={"use": ["Use Reef below 90 cm. Switch to Dune at 90 cm or above."],
               "avoid": ["Do not infer a camera change from a warning alone."]}, facts={"Switch": "90 cm"})
    add("camera", "Camera", "Decision", "Catalyst",
        "Use the Reef camera for the morning survey. The gauge reading was below the 90 cm cutoff.",
        [("gauge", "cites", False), ("rule", "follows", True)],
        facts={"Station": "Reef", "Lens": "Macro"}, payload={"camera": "reef", "heightCm": 82},
        components=[{"name": "Capture", "format": "RAW", "intervalSeconds": 30}])
    add("shots", "Shot list", "Plan", "Active",
        "Take a close-up at each of eight tide pools. Start at the eastern marker.",
        [("camera", "uses", True)], facts={"Frames": 8})
    add("crew", "Crew note", "Note", "Active",
        "Pack the macro lens and spare battery. Confirm the camera choice before leaving.",
        [("camera", "uses", True)])
    add("pack", "Field pack", "Plan", "Catalyst",
        "A single reference for the survey crew. Check both branches before changing the plan.",
        [("shots", "includes", True), ("crew", "includes", True)], payload={"kit": ["Reef", "Macro"]})
    if not small:
        add("station", "Pier marker", "Observation", "Active",
            "The brass marker and the camera share a surveyed datum.", [("gauge", "calibrates", False)])
        add("naming", "File naming", "Protocol", "Catalyst",
            "Keep a station code on each source frame.",
            rules={"use": ["Keep the original station code in derivatives."],
                   "avoid": ["Do not overwrite the source frame."]})
        add("map", "Shore map", "Source", "Catalyst",
            "Eight photographed pools between the pier and the dune transect.",
            [("station", "locates", False)])
        add("east", "East transect", "Observation", "Active",
            "Pool 6 shows a fresh band of kelp.", [("map", "locates", False), ("shots", "uses", False)])
        add("kelp", "Kelp cover", "Hypothesis", "Seed",
            "Test whether shade from the canopy changes the visible edge of the pool.",
            [("east", "suggested by", False)])
        add("sheets", "Contact sheet", "Source", "Active",
            "Pair the lowest and highest tide views at each marker.",
            [("naming", "follows", True), ("shots", "uses", True)])
        add("archive", "Frame archive", "Collection", "Catalyst",
            "Originals and contact sheets from the pilot survey.",
            [("sheets", "contains", True), ("naming", "follows", False)])
        add("colour", "Colour check", "Observation", "Seed",
            "Compare white balance against a reference tile.", [("archive", "samples", False)])
        add("handoff", "Night handoff", "Note", "Active",
            "Pass the annotated contact sheet to the next shift.",
            [("pack", "cites", True), ("sheets", "cites", False)])
        add("report", "Bay report", "Publication", "Active",
            "Summarize the morning field survey, with the data release separately reviewable.",
            [("pack", "uses", True), ("archive", "cites", True), ("east", "cites", False)])
        add("questions", "Open questions", "Note", "Seed",
            "Could the field report distinguish actual changes in cover from different viewing angles?",
            [("report", "reviews", False), ("kelp", "explores", False)])
    steps.extend([{"op": "lock", "name": "First survey"},
                  {"op": "revise", "id": "gauge", "body": "Calibration corrected the simulated reading to 103 cm. Check the camera choice before using the shot list.",
                   "author": "Glass Bay", "facts": {"Station": "GB-03", "Height": "103 cm"},
                   "payload": {"cm": 103, "simulated": True, "reason": "calibration"}}])
    ticks = iter(f"2026-12-26T07:{i:02d}:00Z" for i in range(60))
    return apply(blank("Glass Bay"), steps, 0, ticks.__next__)[0]
