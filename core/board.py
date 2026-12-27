"""Bounded previews of the selected work records. No separate board store."""

STATUSES = ("To do", "In progress", "In review", "Done")


def preview(value, limit):
    if not isinstance(value, str):
        return ""
    return value if len(value) <= limit else value[:limit-1] + "…"


def status(record):
    label = record["facts"].get("status")
    return label if label in STATUSES else None


def cards(view):
    """One card per selected Work item. Unknown status stays unclassified.

    Prefer the first directly changed pin over an aligned one. A pin's title
    comes from its own revision, including across rollbacks and baselines.
    """
    items = []
    for key in view.keys:
        record = view.get(key)
        if record["kind"] != "Work item":
            continue
        row = {"id": key, "status": status(record), "excerpt": preview(record["body"], 150),
               "owner": preview(record["facts"].get("owner"), 80)}
        links = record["links"]
        if links:
            pin = next((e for e in links if e["to"] in view.unsettled or
                        view.heads[e["to"]] != e["version"]), links[0])
            target = view.index[pin["to"], pin["version"]]
            row["pin"] = {k: target[k] for k in ("id", "title", "version")}
        if view.lock is not None:
            latest = view.index[key, view.doc["heads"][key]]
            row["live"] = {"version": latest["version"],
                           "status": status(latest) if latest["kind"] == "Work item" else "Off board",
                           "unsettled": key in view.doc["unsettled"]}
        items.append(row)
    return items
