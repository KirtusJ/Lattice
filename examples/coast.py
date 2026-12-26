"""Rebuild the fictional Coast workspace from Taylor's six questions."""
import csv
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.document import blank, encoded
from core.workspace import apply


def coast():
    steps = []

    def add(key, title, path, body, *sources, role="Seed"):
        components = [] if path is None else [{"type": "lattice/section/v1", "path": path}]
        steps.append(dict(op="create", id=key, title=title, role=role, components=components,
                          body=body, links=[dict(to=src, type="uses") for src in sources]))

    add("method", "Counting rule", [], "Compare the same plots across visits. This workspace is fictional.")
    add("notebook", "First dive", [], "A missed visit leaves a gap. It never counts as zero.", "method")
    add("tide", "Tide window", [], "The field team could only enter the cove once.", "notebook")
    add("rain", "Unsorted note", None, "This card has no section metadata.")
    add("loose", "Unsure which beach", [None], "This section exists but has no name yet.")
    with (ROOT / "taylor/layers.csv").open(encoding="utf-8", newline="") as f:
        questions = list(csv.DictReader(f))
    paths = []
    path = []
    for row in questions:
        path = path[:int(row["depth"])] + [row["section"]]
        paths.append(path)
    names = ["Canopy recovery", "Bay survey", "Young kelp", "Recruit density", "Winter survival", "Meteor watch"]
    for i in reversed(range(len(questions))):
        sources = [] if i == 5 else ["method" if i == 4 else f"survey-{i+1}"]
        add(f"survey-{i}", names[i], paths[i], questions[i]["question"], *sources, role="Active")
    for site in ("Jetty", "North reef", "Cypress Point"):
        for visit in range(1, 5):
            key = site.lower().replace(" ", "-")
            source = f"{key}-{visit-1}" if visit > 1 else "method"
            add(f"{key}-{visit}", f"Visit {visit}", paths[1]+[site],
                f"{site} · Compare the field sheet to the previous visit.", source)
    add("summary", "Can we compare visits?", [], "Trace the missing visit through the coast survey.",
        "notebook", "tide", "survey-0", role="Catalyst")
    steps.append(dict(op="lock", name="First survey"))
    initial = apply(blank("Coast · Field notebook"), steps, 0, lambda: "2026-12-26T00:00:00Z")[0]
    steps = [dict(op="revise", id="method", base=1,
                  body="Only count plots with a recorded visit. A missed visit is unknown."),
             dict(op="lock", name="Rule corrected")]
    return apply(initial, steps, 1, lambda: "2026-12-26T00:01:00Z")[0]


if __name__ == "__main__":
    sys.stdout.buffer.write(encoded(coast()))
