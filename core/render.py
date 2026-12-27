"""Bind the document model to the native Humboldt renderer and geometry solver."""
import json
import os
from pathlib import Path
import struct
import subprocess
from functools import lru_cache

from .document import ROLES, encoded, number, require
from .query import versions
from .review import notes, repinned, assessment, TAG

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
HUMBOLDT = BUILD / ("humboldt.exe" if os.name == "nt" else "humboldt")


def native(program, data):
    try:
        p = subprocess.run([HUMBOLDT, "run", BUILD / (program + ".hb"), "-"],
                           input=data, capture_output=True, timeout=8, cwd=ROOT)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Humboldt timed out") from exc
    if p.returncode:
        raise RuntimeError("Humboldt stopped: " + p.stderr.decode("utf-8", "replace")[:180])
    return p.stdout


def render(*parts, program="view"):
    out = bytearray()
    for item in parts:
        b = str(item).encode()
        out.extend(struct.pack("<I", len(b)))
        out.extend(b)
    return native(program, bytes(out)).decode()


@lru_cache(maxsize=48)
def positions(data):
    return tuple(tuple(map(int, line.split())) for line in native("layout", data).splitlines())


def layout(view, ids, width, height, hub=None, trail=False):
    require(type(ids) is list and 1 <= len(ids) <= 180 and
            all(type(k) is str and k in view.pos for k in ids) and len(set(ids)) == len(ids), "Invalid visible records")
    w, h = number(width, "width", 400), number(height, "height", 400)
    require(max(w, h) <= 3200, "Layout dimensions exceed 3200")
    pos = {k: i for i, k in enumerate(ids)}
    require(hub is None or type(hub) is str and hub in pos, "Invalid center")
    require(type(trail) is bool, "Invalid path display")
    pairs = set()
    for e in view.links:
        if hub is not None and hub not in (e["source"], e["to"]):
            continue
        if e["source"] in pos and e["to"] in pos:
            i, j = pos[e["source"]], pos[e["to"]]
            if not trail or abs(i-j) == 1:
                pairs.add((i, j))
    # The UI limits the visible set to fit the geometry budget. No edge
    # disappears silently when using the lower-level binding.
    require(len(pairs) <= 2000, "Too many links. Focus the mesh or reduce its size.")
    packet = f"{len(ids)} {w} {h} -1\n" + "".join(f"{i} {j}\n" for i, j in sorted(pairs))
    pts = positions(packet.encode())
    require(len(pts) == len(ids) and all(len(x) == 2 for x in pts), "Invalid layout response")
    return [list(point) for point in pts]


def render_rows(view, graph, ids):
    require(type(ids) is list and len(ids) <= 100 and all(type(k) is str and k in view.pos for k in ids),
            "Invalid record list")
    args = ["rows", len(ids)]
    for key in ids:
        n = graph["nodes"][view.pos[key]]
        args.extend((key, n["title"], n["kind"], ROLES.index(n["role"]), n["version"],
                     n["risk"], n["incoming"] + n["outgoing"]))
    return render(*args)


def short(v, limit=500):
    text = v if type(v) is str else json.dumps(v, ensure_ascii=False)
    return text if len(text) <= limit else text[:limit] + "…"


def panel(view, graph, key, version=None, tab=0, pages=None):
    require(type(tab) is int and tab in range(3), "Unknown inspector tab")
    pages = {} if pages is None else pages
    require(type(pages) is dict and pages.keys() <= {"history", "facts", "inputs", "uses", "elsewhere", "rules"},
            "Unknown inspector section")

    for page in pages.values():
        number(page, "page", 0)

    def window(name, rows):
        offset = min(pages.get(name, 0) * 25, max(0, (len(rows) - 1) // 25 * 25))
        section = rows[offset:offset+25]
        parts.extend((len(rows), offset, len(section)))
        return section
    r = view.get(key, version)
    v = r["version"]
    node = graph["nodes"][view.pos[key]]
    current = v == view.heads[key]
    editable = 0 if view.lock is not None else (1 if current else 2)

    def stale(e):
        return e["to"] in view.unsettled or view.heads.get(e["to"]) != e["version"]

    def describe(e):
        k, version = e["to"], e["version"]
        t = view.index[k, version]["title"]
        if k not in view.heads:
            return f"{t} v{version} is outside this baseline."
        if k in view.unsettled:
            return t + " has no chosen canon."
        return f"{t} is pinned at v{version}. Selected version is v{view.heads[k]}."

    warnings = [e for e in r["links"] if stale(e)]
    risk = node["risk"] if current else int(bool(warnings))
    upstream = None
    # Before the first mismatched pin, every exact target is selected.
    # If all direct pins match and none of their subgraphs has a warning,
    # another traversal of the full history cannot find one.
    if (not current and tab == 0 and not warnings and
            any(graph["nodes"][view.pos[e["to"]]]["risk"] for e in r["links"])):
        # The selected branch may have completely different dependencies.
        # Follow exact pins in depth order, checking edges even on re-entry
        # to this old revision. The old root alone is not an input change.
        for entry in view.trace(key, v):
            if not entry["depth"]:
                continue
            source = view.index[entry["id"], entry["version"]]
            changed = next((e for e in source["links"] if stale(e)), None)
            if changed:
                risk = entry["depth"] + 1
                upstream = (describe(changed), source["id"], source["version"], source["title"])
                break
    parts = ["panel", r["title"], r["kind"], ROLES.index(r["role"]), v, risk,
             int(key not in view.unsettled), editable, tab, view.heads[key]]
    if tab == 1:
        history = versions(view, key)
        for row in window("history", history[::-1]):
            prev = "from v" + str(row["parent"]) if row["parent"] else "Original"
            title = f"{row['title']} · " if row["title"] != r["title"] else ""
            parts.extend([row["version"], int(row["selected"]), f"{title}{row['role']} · {prev}",
                          f"{row['created'][:10]} · {row['author']}"])
    elif tab == 2:
        compact = encoded(r)
        parts.append(short(compact.decode() if len(compact) > 60_000 else
                           json.dumps(r, indent=2, ensure_ascii=False), 60000))
    else:
        parts.append(short(r["body"], 4000))
        if warnings:
            text = describe(warnings[0])
            if len(warnings) > 1:
                text += f" And {len(warnings)-1} more."
            parts.append(text)
        elif upstream:
            parts.extend(upstream)
        decisions = notes(view, r)
        detached = any(o.get("type") == TAG for o in r["components"]) and not assessment(view, r)
        parts.extend((int(repinned(view, r)), int(detached), len(decisions), min(5, len(decisions))))
        for source, outcome, author in decisions[:5]:
            parts.extend((source["id"], source["version"], author, outcome,
                          int(source["id"] in view.unsettled)))
        facts = list(r["facts"].items())
        for k, x in window("facts", facts):
            parts.extend([short(k, 120), short(x, 300)])
        for e in window("inputs", r["links"]):
            target = view.index[e["to"], e["version"]]
            parts.extend([e["to"], target["title"], ROLES.index(target["role"]), e["type"],
                          e["version"], int(stale(e))])
        back = [e for e in view.links if e["to"] == key]
        for section in ("uses", "elsewhere"):
            matching = [e for e in back if (e["version"] == v) == (section == "uses")]
            for e in window(section, matching):
                src = view.get(e["source"])
                title = e["type"] if section == "uses" else f'{e["type"]} · cites v{e["version"]}'
                parts.extend([src["id"], src["title"], ROLES.index(src["role"]),
                              title, src["version"], int(e["drift"] or e["noCanon"])])
        rules = []
        for item in view.trace(key, v, True):
            for kind in ("use", "avoid"):
                title = item["title"] + " · v" + str(item["version"]) + " · " + kind.title()
                rules.extend((title, short(t, 800)) for t in item["rules"][kind])
        for item in window("rules", rules):
            parts.extend(item)
        parts.append(f"{r['author']} · {r['created'][:10]} · {key}")
    return render(*parts)


@lru_cache(maxsize=64)
def _volume_positions(data):
    rows = native("volume", data).splitlines()
    return tuple(tuple(map(int, row.split())) for row in rows)


def volume(view, ids, hub=None, trail=False):
    """Return native world-space points in request order, each axis in [-1, 1]."""
    import hashlib
    require(type(ids) is list and 1 <= len(ids) <= 180 and
            all(type(k) is str and k in view.pos for k in ids) and len(set(ids)) == len(ids), "Invalid visible records")
    require(hub is None or type(hub) is str and hub in ids, "Invalid center")
    require(type(trail) is bool, "Invalid path display")
    # Invariance to row order matters when a scrub changes only revision,
    # role, status or labels. Path adjacency still uses the original order.
    path = {k: i for i, k in enumerate(ids)}
    index = {k: i for i, k in enumerate(sorted(ids))}
    pairs = set()
    for e in view.links:
        a, b = e["source"], e["to"]
        if a not in index or b not in index or a == b:
            continue
        if hub is not None and hub not in (a, b):
            continue
        if trail and abs(path[a] - path[b]) != 1:
            continue
        pairs.add(tuple(sorted((index[a], index[b]))))
        require(len(pairs) <= 2000, "Too many links. Focus the mesh or reduce its size.")
    # Geometry receives no titles, IDs, editable values or clock readings.
    parts = [str(len(ids))]
    for key in index:
        seed = struct.unpack(">3H", hashlib.sha256(key.encode()).digest()[:6])
        parts.append(" ".join(str(v * 10000 // 65536) for v in seed))
    parts.extend(f"{i} {j}" for i, j in sorted(pairs))
    pts = _volume_positions(("\n".join(parts) + "\n").encode("ascii"))
    require(len(pts) == len(ids) and all(len(pt) == 3 and
            all(-1000 <= n <= 1000 for n in pt) for pt in pts), "Invalid volume response")
    return [[v / 1000 for v in pts[index[k]]] for k in ids]
