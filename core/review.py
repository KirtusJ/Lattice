"""Human judgments use ordinary records, distinct from graph diagnostics.

An assessment can refer to only one exact subject. A mechanical pin update
must never move the original judgment to a different version.
"""
from .document import encoded

TAG = "lattice/review/v1"
OUTCOMES = ("Reviewed", "Revisit", "Disagree")


def repinned(view, record):
    """Same decision content and link identities but different version pins."""
    if not record["parent"] or not record["links"]:
        return False
    base = view.index[record["id"], record["parent"]]
    if len(base["links"]) != len(record["links"]):
        return False
    def signature(r):
        return {(e["to"], e["type"], e["propagate"]): e["version"] for e in r["links"]}
    a, b = signature(base), signature(record)
    if a == b or a.keys() != b.keys():
        return False
    return all(encoded(base[k]) == encoded(record[k])
               for k in ("body", "title", "kind", "role", "facts", "rules", "payload", "components"))


def assessment(record):
    if record["kind"] != "Assessment" or not record["body"].strip():
        return None
    items = [o for o in record["components"] if o.get("type") == TAG]
    if len(items) != 1 or len(record["links"]) != 1:
        return None
    item, link = items[0], record["links"][0]
    if (set(item) != {"type", "subject", "version", "outcome"} or
            type(item["version"]) is not int or item["outcome"] not in OUTCOMES or
            link != dict(to=item["subject"], version=item["version"], type="reviews", propagate=False)):
        return None
    return item


def notes(view, r):
    """Find selected assessments at the displayed revision, including dissent."""
    matching = []
    for e in view.links:
        if e["to"] != r["id"] or e["version"] != r["version"] or e["type"] != "reviews":
            continue
        source = view.get(e["source"])
        item = assessment(source)
        if item:
            matching.append((source, item["outcome"]))
    return matching
