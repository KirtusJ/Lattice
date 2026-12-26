"""Temporal read projections over an already validated lattice/v1 workspace.

Neither revision order nor a world's clock reconstructs edits to canon.
Projection is read-only. Omitted pins stay in the stored snapshots.
"""
from backend import mesh

from .document import ROLES, require
from .workspace import at


TIME_TAG = "lattice/time/v1"
TICK_MAX = 1_000_000_000


def _tick(x):
    return type(x) is int and -TICK_MAX <= x <= TICK_MAX


def span(record):
    """Return a fresh inclusive [start, end] or None, and a malformed-tag flag."""
    interval = None
    for item in record["components"]:
        if item.get("type") != TIME_TAG:
            continue
        a, b = item.get("start"), item.get("end")
        if (interval is not None or set(item) != {"type", "start", "end"}
                or not _tick(a) or not _tick(b) or a > b):
            return None, True
        interval = [a, b]
    return interval, False


def slice_graph(doc, *, step=None, tick=None, lock=None):
    """Show live, a saved selection, a revision prefix, or active world records."""
    require(sum(x is not None for x in (step, tick, lock)) <= 1,
            "Choose at most one of step, tick or lock")
    revisions = doc["revisions"]
    event = None
    if step is not None:
        require(type(step) is int and 0 <= step <= len(revisions),
                f"Expected a step between 0 and {len(revisions)}", "step")
        mode = "step"
        # Import order can include references to revisions beyond the prefix.
        # Never fill those from the live index or carry live canon into this view.
        chosen = {r["id"]: r for r in revisions[:step]}
        if step:
            event = {k: revisions[step - 1][k] for k in ("id", "version", "title", "created", "parent")}
        unsettled = set()
    else:
        if tick is not None:
            require(_tick(tick), f"Expected an integer tick from {-TICK_MAX} to {TICK_MAX}", "tick")
        mode = "tick" if tick is not None else "lock" if lock is not None else "live"
        state = at(doc, lock)
        chosen = {r["id"]: r for r in revisions if state["heads"].get(r["id"]) == r["version"]}
        unsettled = set(state["unsettled"])

    nodes, pos = [], {}
    for key in sorted(chosen):
        r = chosen[key]
        interval, malformed = span(r)
        if tick is not None and interval is not None and not interval[0] <= tick <= interval[1]:
            continue
        pos[key] = len(nodes)
        nodes.append({**{k: r[k] for k in ("id", "version", "title", "kind", "role", "created")},
                      "span": interval, "spanError": malformed,
                      "unsettled": None if step is not None else key in unsettled,
                      "incoming": 0, "outgoing": 0, "outside": 0})

    edges, pins, reverse = [], [], []
    direct = set()
    omitted = 0
    for i, node in enumerate(nodes):
        key = node["id"]
        role = ROLES.index(node["role"])
        for link in chosen[key]["links"]:
            j = pos.get(link["to"])
            # Per-ID versions are consecutive. A larger pin cannot exist yet.
            if j is None or (step is not None and link["version"] > nodes[j]["version"]):
                node["outside"] += 1
                omitted += 1
                if step is not None:
                    direct.add(i)
                continue
            dest = nodes[j]
            node["outgoing"] += 1
            dest["incoming"] += 1
            edges.append(dict(link, source=key, head=dest["version"], noCanon=dest["unsettled"]))
            pins.append((link["version"], dest["version"], role))
            reverse.append((j, i))

    for edge, drift in zip(edges, mesh.pins(pins), strict=True):
        edge["drift"] = drift
        if drift or edge["noCanon"]:
            direct.add(pos[edge["source"]])
    # Reverse traversal only crosses visible edges. A hidden record's status
    # cannot turn a visible tick into an apparent full-workspace diagnosis.
    n = len(nodes)
    reverse.extend((n, i) for i in direct)
    distances = mesh.propagate(n + 1, reverse, n) if direct else [0] * n
    for i, node in enumerate(nodes):
        node["risk"] = max(0, distances[i])
    return {"generation": doc["generation"], "mode": mode, "step": step, "tick": tick,
            "lock": lock, "event": event, "nodes": nodes, "edges": edges, "omitted": omitted}


def compact_browser_slice(frame):
    """Consume one fresh slice for the browser's optional indexed wire format.

    Endpoint order is the native projection order. The target node already
    supplies its exact head and its canon status (including null on a prefix).
    Reuse the transient edge list to avoid two full edge arrays at capacity.
    Neither the input document nor a cached view is passed here.
    """
    index = {node["id"]: i for i, node in enumerate(frame["nodes"])}
    pins = frame.pop("edges")
    for i, e in enumerate(pins):
        pins[i] = [index[e["source"]], index[e["to"]], e["type"], e["version"],
                   e["propagate"], e["drift"]]
    frame["pinRows"] = pins
    return frame


def indexed_world(view, tick):
    """Project an induced live subgraph against its opening, in live row order.

    For every visible pin its role, pinned version, selected version and canon
    state are unchanged, so its Canary pin verdict is already in view.links.
    Exposure, degrees and omitted counts must be recomputed. Keep the original
    ordinals and leave hidden rows isolated from the reverse traversal.
    """
    require(view.lock is None, "World time requires live selections")
    require(_tick(tick), f"Expected an integer tick from {-TICK_MAX} to {TICK_MAX}", "tick")
    count = len(view.keys)
    active = [None] * count
    for i, key in enumerate(view.keys):
        interval, _ = span(view.get(key))
        if interval is None or interval[0] <= tick <= interval[1]:
            # Original row, incoming, outgoing, outside, exposure.
            active[i] = [i, 0, 0, 0, 0]
    direct, reverse = set(), []
    for (i, j), edge in zip(view.edges, view.links, strict=True):
        source = active[i]
        if source is None:
            continue
        target = active[j]
        if target is None:
            source[3] += 1
            continue
        source[2] += 1
        target[1] += 1
        reverse.append((j, i))
        if edge["drift"] or edge["noCanon"]:
            direct.add(i)
    rows = [r for r in active if r is not None]
    if direct:
        reverse.extend((count, i) for i in sorted(direct))
        distances = mesh.propagate(count + 1, reverse, count)
        for row in rows:
            row[4] = max(0, distances[row[0]])
    return {"generation": view.doc["generation"], "tick": tick, "activeRows": rows}
