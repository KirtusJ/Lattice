"""Optional spatial intent carried by a revision. Absence requests automatic placement."""
from .document import require

PLACE_TAG = "lattice/placement/v1"


def valid(pos):
    """No bool-as-coordinate, clamping, non-finite or unrecognized values."""
    if type(pos) is not dict or set(pos) != {"xyz", "featured"} or type(pos["featured"]) is not bool:
        return False
    point = pos["xyz"]
    if point is None:
        return pos["featured"]
    return (type(point) is list and len(point) == 3 and
            all(type(x) in (int, float) and -1 <= x <= 1 for x in point))


def placement(record):
    """Return (settings, malformed). Never repair imported data during display."""
    found = None
    for item in record["components"]:
        if item.get("type") != PLACE_TAG:
            continue
        values = {k: v for k, v in item.items() if k != "type"}
        if found is not None or not valid(values):
            return None, True
        found = values
    return found, False


def update(record, pos):
    """Operate on the editor's fresh parsed array, preserving every other value."""
    items = record.get("components")
    require(type(items) is list and all(type(x) is dict for x in items), "Missing placement components")
    require(not placement(record)[1], "Repair the placement component before editing its position.")
    require(pos is None or valid(pos), "Supply X, Y and Z within the unit cube or clear all three.")
    i = next((i for i, c in enumerate(items) if c.get("type") == PLACE_TAG), len(items))
    items[i:i+1] = [] if pos is None else [{"type": PLACE_TAG, **pos}]


def index(doc):
    """Index the same ID at different revisions separately, including historical frames."""
    rows = {}
    for r in doc["revisions"]:
        pos, bad = placement(r)
        if pos or bad:
            rows[f"{r['id']}@{r['version']}"] = pos
    return rows
