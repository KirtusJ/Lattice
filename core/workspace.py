"""Pure workspace transitions. A batch either validates in full or publishes nothing."""
from __future__ import annotations

from copy import deepcopy
from . import document
from .review import review_flags
from .document import (Fault, MUTABLE, ROLES, fields, require, label, slug, now,
                       number, validate, digest)
from backend import mesh


def snapshots(doc):
    return {(r["id"], r["version"]): r for r in doc["revisions"]}


def at(doc, lock=None):
    if lock is None:
        return doc
    label(lock, "lock")
    for state in doc["locks"]:
        if state["name"] == lock:
            return state
    raise Fault("No such lock", "missing", "lock")


def get_version(state, key, version=None):
    slug(key)
    require(key in state["heads"], "Unknown record", "id", "missing")
    return state["heads"][key] if version is None else number(version, "version")


def lookup(index, key, v):
    require((key, v) in index, "Unknown snapshot", "version", "missing")
    return index[key, v]


def fix_links(links, heads):
    require(type(links) is list, "Expected a list of links", "links")
    result = []
    for j, link in enumerate(links):
        p = f"links/{j}"
        fields(link, "to", p, "version type propagate")
        key = slug(link["to"], p + "/to")
        require(key in heads, "Unknown dependency", p + "/to", "missing")
        result.append({"to": key, "version": heads[key], "propagate": False, "type": "depends", **link})
    return result


def _entry_bytes(entry):
    try:
        return len(document.encoded(entry))
    except (TypeError, ValueError, RecursionError):
        # A direct Python caller can supply non-JSON data. Leave its diagnosis
        # to validate() in the usual order, without leaking encoder exceptions.
        return 0


def _array_bytes(rows):
    # Two brackets and one comma between adjacent entries.
    return 2 + max(0, len(rows) - 1) + sum(_entry_bytes(row) for row in rows)


def apply(doc, changes, expected, clock=now):
    """Apply operations privately. The caller must hold its store's write lock."""
    require(number(expected, "expected", 0) == doc["generation"],
            "The workspace changed. Reload before editing.", "expected", "conflict")
    require(type(changes) is list and 1 <= len(changes) <= 1000,
            "Expected 1–1,000 changes", "changes")
    draft = deepcopy(doc)
    remaining = None

    def append_history(rows, entry):
        # Only these two arrays cannot shrink. Count the existing entries once,
        # on first append, and leave the complete document check to validate().
        nonlocal remaining
        if remaining is None:
            remaining = document.MAX_BYTES - _array_bytes(draft["revisions"]) - _array_bytes(draft["locks"])
        remaining -= _entry_bytes(entry) + (1 if rows else 0)
        require(remaining >= 0, "Document exceeds 16 MiB")
        rows.append(entry)

    heads = draft["heads"]
    index = snapshots(draft)
    counters = {}
    for key, version in index:
        counters[key] = version
    changes = deepcopy(changes)
    receipts = []
    for op in changes:
        require(type(op) is dict and type(op.get("op")) is str, "Expected operation", "op")
        for field in ("base", "targets"):
            require(field not in op or op[field] is not None, "Omit unused fields instead of passing null", field)
        name = op["op"]
        if name == "lock":
            fields(op, "op name")
            tag = label(op["name"], "name")
            require(not any(x["name"] == tag for x in draft["locks"]), "Lock already exists", "name", "conflict")
            append_history(draft["locks"], {"name": tag, "created": clock(), "heads": heads.copy(),
                                            "unsettled": draft["unsettled"].copy()})
            receipts.append({"op": name, "name": tag, "records": len(heads)})
            continue
        if name == "rename":
            fields(op, "op name")
            draft["name"] = label(op["name"], "name")
            receipts.append(op)
            continue
        if name == "reconcile":
            fields(op, "op ids", optional="author")
            ids = op["ids"]
            require(type(ids) is list and 1 <= len(ids) <= 1000, "Select 1–1,000 records", "ids")
            for key in ids:
                get_version(draft, key)
            require(len(set(ids)) == len(ids), "Repeated record", "ids")
            future = {k: counters[k] + 1 for k in ids}
            group = [index[k, heads[k]] for k in ids]
            require(any(e["version"] != heads[e["to"]] for r in group for e in r["links"]),
                    "All selected pins match", "ids", "conflict")
            for r in group:
                key = r["id"]
                links = []
                for e in r["links"]:
                    dest = e["to"]
                    require(dest not in draft["unsettled"], "Choose canon before reconciling", dest, "conflict")
                    links.append(dict(e, version=future.get(dest, heads[dest])))
                current = dict(r, links=links, parent=r["version"], version=future[key],
                               created=clock(), author=op.get("author", "Local"))
                counters[key] = heads[key] = future[key]
                index[key, future[key]] = current
                append_history(draft["revisions"], current)
            receipts.append({"op": name, "versions": future})
            continue
        key = slug(op.get("id"))
        if name == "create":
            fields(op, "op id title", optional=MUTABLE)
            require(key not in heads, "Record already exists", "id", "conflict")
            parent = None
            current = {"kind": "Note", "role": "Seed", "body": "", "author": "Local",
                       "facts": {}, "components": [], "links": [], "payload": None,
                       "rules": {"use": [], "avoid": []}}
            current.update({k: v for k, v in op.items() if k in MUTABLE.split()})
        elif name in ("revise", "repair"):
            fields(op, "op id", optional="base " + MUTABLE if name == "revise" else "targets author")
            parent = get_version(draft, key, op.get("base"))
            current = lookup(index, key, parent).copy()
            current["author"] = op.get("author", "Local")
            if name == "revise":
                require(any(k in op for k in MUTABLE.split()), "No revision fields supplied")
                current.update({k: v for k, v in op.items() if k in MUTABLE.split()})
            else:
                targets = op.get("targets")
                if targets is not None:
                    require(type(targets) is list and targets and all(type(t) is str for t in targets),
                            "Select at least one dependency", "targets")
                    targets = set(targets)
                    require(targets <= {x["to"] for x in current["links"]}, "Unknown repair target", "targets")
                links = []
                mismatch = False
                for link in current["links"]:
                    dest = link["to"]
                    if targets is None or dest in targets:
                        require(dest not in draft["unsettled"], "Choose canon before repairing this pin", dest, "conflict")
                        mismatch |= link["version"] != heads[dest]
                        link = dict(link, version=counters[key] + 1 if dest == key else heads[dest])
                    links.append(link)
                require(mismatch, "No selected pins need repair", "targets", "conflict")
                current["links"] = links
        elif name == "select":
            fields(op, "op id version")
            v = number(op["version"], "version")
            lookup(index, key, v)
            heads[key] = v
            receipts.append(op)
            continue
        elif name == "canon":
            fields(op, "op id chosen")
            get_version(draft, key)
            flag = op["chosen"]
            require(type(flag) is bool, "Expected true or false", "chosen")
            missing = set(draft["unsettled"])
            if flag:
                missing.discard(key)
            else:
                missing.add(key)
            draft["unsettled"] = sorted(missing)
            receipts.append(op)
            continue
        else:
            raise Fault("Unknown change", field="op")
        v = counters.get(key, 0) + 1
        counters[key] = heads[key] = v
        current.update(id=key, version=v, parent=parent, created=clock())
        current["links"] = fix_links(current["links"], heads)
        # Atomic batches still have an order. A later operation may not supply
        # a missing input retroactively, especially across a lock boundary.
        for link in current["links"]:
            target = (link["to"], number(link["version"], "links/version"))
            require(target == (key, v) or target in index,
                    "Pin refers to a snapshot that does not yet exist", "links/version", "missing")
        index[key, v] = current
        append_history(draft["revisions"], current)
        receipts.append({"op": name, "id": key, "version": v, "parent": parent})
    draft["generation"] += 1
    validate(draft)
    return draft, {"generation": draft["generation"], "sha256": digest(draft), "changes": receipts}


def compare(doc, earlier, later=None):
    a, b = at(doc, earlier), at(doc, later)
    before, after = a["heads"], b["heads"]
    lost, new = set(a["unsettled"]), set(b["unsettled"])
    return [{"id": k, "before": before.get(k), "after": after.get(k),
             "wasUnsettled": k in lost, "unsettled": k in new}
            for k in sorted(set(before) | set(after))
            if before.get(k) != after.get(k) or (k in lost) != (k in new)]


class RevisionView:
    """Read exact revisions without materializing every selected edge.

    The document and records returned by get() are borrowed, read-only values.
    Use core.query.query for editable results.
    """
    def __init__(self, doc, lock=None):
        self.doc, self.lock = doc, lock
        self.state = at(doc, lock)
        self.heads = self.state["heads"]
        self.unsettled = set(self.state["unsettled"])
        self.index = snapshots(doc)

    def get(self, key, version=None):
        return lookup(self.index, key, get_version(self.state, key, version))

    def trace(self, key, version=None, guidance=False):
        """Traverse exact pins. The first direct protocol always applies.

        Forwarding from any record to deeper records is allowed only on opt-in
        edges. An immediate Protocol target supplies its own rules whether or
        not forwarding continues beyond that edge.
        """
        start = (key, get_version(self.state, key, version))
        lookup(self.index, *start)
        keys = list(self.index)
        pos = {k: i for i, k in enumerate(keys)}
        edges = []
        for i, r in enumerate(self.index.values()):
            for e in r["links"]:
                if not guidance or e["propagate"]:
                    edges.append((i, pos[e["to"], e["version"]]))
        distances = mesh.propagate(len(keys), edges, pos[start])
        out = {}
        for i, pair in enumerate(keys):
            depth = distances[i]
            if depth < 0:
                continue
            if not guidance:
                out[pair] = depth
                continue
            r = self.index[pair]
            if r["kind"] == "Protocol":
                out[pair] = min(depth, out.get(pair, depth))
            for e in r["links"]:
                target = e["to"], e["version"]
                if self.index[target]["kind"] == "Protocol":
                    out[target] = min(out.get(target, depth + 1), depth + 1)
        results = []
        for (k, v), depth in sorted(out.items(), key=lambda p: (p[1], p[0])):
            r = self.index[k, v]
            item = {"id": k, "version": v, "depth": depth, "title": r["title"]}
            if guidance:
                item["rules"] = {k: lines.copy() for k, lines in r["rules"].items()}
            results.append(item)
        return results


class View(RevisionView):
    """Read-only graph projection. graph() also borrows the projected links."""
    def __init__(self, doc, lock=None):
        super().__init__(doc, lock)
        self.keys = sorted(self.heads)
        self.pos = {k: i for i, k in enumerate(self.keys)}
        self.links, self.edges, rows = [], [], []
        for i, k in enumerate(self.keys):
            r = self.get(k)
            for link in r["links"]:
                dest = link["to"]
                self.edges.append((i, self.pos[dest]))
                rows.append((link["version"], self.heads[dest], ROLES.index(r["role"])))
                self.links.append(dict(link, source=k, head=self.heads[dest], noCanon=dest in self.unsettled))
        for link, status in zip(self.links, mesh.pins(rows), strict=True):
            link["drift"] = status

    def graph(self, root=None):
        if not self.keys:
            require(root is None, "Empty workspace", "id", "missing")
            return {"nodes": [], "edges": [], "root": None}
        if root is None:
            root = self.keys[0]
        self.get(root)
        n = len(self.keys)
        a = mesh.analyze(n, self.edges, self.pos[root])
        cycle, orphan = set(a["cycles"]), set(a["orphans"])
        direct = {e["source"] for e in self.links if e["drift"] or e["noCanon"]}
        # A virtual root gives all warnings a common starting point in a single reverse BFS.
        rev = [(b, a) for a, b in self.edges]
        risk = mesh.propagate(n + 1, rev + [(n, self.pos[k]) for k in direct], n)
        nodes = []
        for i, key in enumerate(self.keys):
            r = self.get(key)
            nodes.append({**{k: r[k] for k in ("id", "version", "title", "kind", "role")},
                          **review_flags(self, r),
                          "cycle": i in cycle, "orphan": i in orphan,
                          "unsettled": key in self.unsettled, "risk": max(0, risk[i]),
                          **{k: a[k][i] for k in ("incoming", "outgoing", "impact", "dependencies")}})
        return {"nodes": nodes, "edges": self.links, "root": root}
