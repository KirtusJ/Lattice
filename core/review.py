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
    def rest(r):
        return {k: v for k, v in r["facts"].items() if k != "status"}

    # Look through status-only moves on this branch. A move creates a
    # revision but cannot resolve a discrepancy in the decision text.
    while (record["kind"] == "Work item" and base["kind"] == "Work item"
           and record["links"] == base["links"]
           and record["facts"].get("status") != base["facts"].get("status")):
        if encoded(rest(record)) != encoded(rest(base)) or any(
                encoded(record[k]) != encoded(base[k])
                for k in ("title", "body", "role", "rules", "payload", "components")):
            return False
        if not base["parent"]:
            return False
        record = base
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


def _binding(record):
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


def assessment(view, record):
    """A repair cannot confer a judgment or revive one after a detached edit.

    Walk only this fork's parents. Every ancestor must already have the same
    valid subject binding and the subject must predate the first assessment.
    """
    item = _binding(record)
    if item is None or record["id"] == item["subject"]:
        return None
    subject = item["subject"], item["version"]
    # Attribute the latest change to the decision or reason. A mechanical
    # group update may create a successor authored by another operator.
    author = record["author"]
    same_reason = True
    while record["parent"] is not None:
        child = record
        record = view.index[record["id"], record["parent"]]
        prior = _binding(record)
        if prior is None or (prior["subject"], prior["version"]) != subject:
            return None
        same_reason = same_reason and record["body"] == child["body"] and prior["outcome"] == item["outcome"]
        if same_reason:
            author = record["author"]
    if not hasattr(view, "_review_order"):
        view._review_order = {key:i for i, key in enumerate(view.index)}
    if view._review_order[subject] >= view._review_order[record["id"], record["version"]]:
        return None
    return {**item, "author": author}


def review_flags(view, record):
    """Classify a selected assessment without changing any pin verdicts."""
    flags = {"historicalReview": False}
    if not any(c.get("type") == TAG for c in record["components"]):
        return flags
    item = assessment(view, record)
    if item is None:
        flags["reviewInvalid"] = True
        return flags
    subject = item["subject"]
    flags["reviewOutcome"] = item["outcome"]
    if record["id"] in view.unsettled or subject in view.unsettled:
        flags["reviewPending"] = True
    else:
        # A rollback can make a higher version historical, too.
        flags["historicalReview"] = view.heads[subject] != item["version"]
    return flags


def judgments(view, subjects):
    """Join selected assessments to exact (ID, version) pairs once per selection."""
    for key in sorted(view.heads):
        record = view.get(key)
        item = assessment(view, record)
        if item is None or (item["subject"], item["version"]) not in subjects:
            continue
        subject = item["subject"]
        yield {"id": key, "version": record["version"], "noCanon": key in view.unsettled,
               "subject": subject, "subjectVersion": item["version"],
               "subjectHead": view.heads[subject], "subjectNoCanon": subject in view.unsettled,
               "outcome": item["outcome"], "author": item["author"], "reason": record["body"]}


def notes(view, r):
    """Find selected assessments at the displayed revision, including dissent."""
    matching = []
    for e in view.links:
        if e["to"] != r["id"] or e["version"] != r["version"] or e["type"] != "reviews":
            continue
        source = view.get(e["source"])
        item = assessment(view, source)
        if item:
            matching.append((source, item["outcome"], item["author"]))
    return matching
