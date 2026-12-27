"""A text projection for offline review. Returned notes never supply operations."""
import re
from .document import digest, encoded, label, require, slug
from .query import packet
from .workspace import RevisionView

LIMIT = 2 << 20


def sheet(doc, key, lock=None):
    view = RevisionView(doc, lock)
    data = packet(view, key, budget=64 << 20)
    rows = [data["output"], *data["inputs"]]
    pos = {(r["id"], r["version"]): i for i, r in enumerate(rows)}
    lines = ["LATTICE/1", digest(doc), str(len(rows))]
    for row in rows:
        k, v = row["id"], row["version"]
        head = view.heads.get(k)
        status = ("unsettled" if k in view.unsettled else "absent" if head is None
                  else "aligned" if v == head else f"changed@{head}")
        lines.extend([f"{k}@{v}", status, row["role"], encoded(row["title"]).decode(),
                      encoded(row["body"]).decode(), str(len(row["links"]))])
        lines.extend(str(pos[e["to"], e["version"]]) for e in row["links"])
    result = ("\n".join(lines) + "\n").encode()
    require(len(result) <= LIMIT, "Choose a smaller review. Limit is 2 MiB.", code="too_large")
    return result


def draft(doc, raw, new_id, title):
    """Construct one proposed append, checking the same snapshot again at apply."""
    try:
        fields = raw.decode("utf-8").replace("\r\n", "\n").removesuffix("\n").split("\n")
    except UnicodeDecodeError:
        fields = []
    require(len(fields) == 4 and fields[0] == "LATTICE-NOTE/1", "Invalid review note")
    _, snapshot, target, text = fields
    require(snapshot == digest(doc), "Review snapshot changed", "snapshot", "conflict")
    key, _, version = target.partition("@")
    require(re.fullmatch("[1-9][0-9]{0,4}", version), "Invalid revision")
    RevisionView(doc).get(slug(key), int(version))
    require(0 < len(text.encode()) <= 1024 and text.strip() and
            not re.search(r"[\x00-\x1f\x7f]", text), "Expected one printable note")
    require(new_id not in doc["heads"], "Choose an unused ID", "id", "conflict")
    change = dict(op="create", id=slug(new_id), title=label(title, "title"), body=text,
                  role="Active", links=[dict(to=key, version=int(version))])
    return dict(expected=doc["generation"], snapshot=snapshot, changes=[change])
