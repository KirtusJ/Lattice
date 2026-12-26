"""Replacement frames for an immutable selected-head View.

Coordinates here are local diagram positions. Authored points can guide
membership, but measured space belongs to Field, never to this diagram.
"""
from collections import deque
from dataclasses import dataclass
from functools import lru_cache
from math import cos, pi, sin
import json
import unicodedata

from .document import Fault, digest, require, slug
from .placement import placement

SECTION_TAG = "lattice/section/v1"
# Bump before changing group membership, frame order or key assignment.
PARTITION = "regions/3"
FANOUT = 16
DEPTH = 256
_INVALID = object()


def _label(name):
    return (name.strip() == name and
            all(unicodedata.category(c) not in ("Cc", "Cf", "Zl", "Zp") for c in name))


def section(record, *, valid_name=_label):
    """Distinguish absent, explicitly at root, unnamed and invalid metadata."""
    found = None
    for c in record["components"]:
        if c.get("type") != SECTION_TAG:
            continue
        path = c.get("path")
        if found is not None or len(c) != 2 or type(path) is not list or len(path) > DEPTH:
            return _INVALID
        try:
            names = set(path)
        except TypeError:  # An object or array is never a segment.
            return _INVALID
        if any(name is not None and
               not (type(name) is str and 1 <= len(name) <= 48 and valid_name(name))
               for name in names):
            return _INVALID
        found = path
    return found


@lru_cache(maxsize=FANOUT)
def _layout(n):
    """An inner hub and outer arc, with no coincidence in the default XY view."""
    if n == 1:
        return ((0, 0, 0),)
    inside = 0 if n <= 6 else (1 if n <= 10 else n - 9)
    points = []
    for m, r, phase in ((inside, .36 if inside > 1 else 0, 0), (n - inside, .80, .5)):
        for j in range(m):
            t = (j + phase) * 2 * pi / m
            points.append(tuple(round(v, 6) for v in (r * sin(t), -r * cos(t), .3 * sin(3*t))))
    return tuple(points)


def _chunks(items, n):
    """Balanced contiguous slices with count fixed up front."""
    for i in range(n):
        yield items[i * len(items) // n:(i + 1) * len(items) // n]


def _order(view):
    """One deterministic locality order, ignoring direction for packing only."""
    if not view.edges:
        return [0] * len(view.keys), {i: i for i in range(len(view.keys))}
    neighbors = [set() for _ in view.keys]
    for a, b in view.edges:
        if a != b:
            neighbors[a].add(b)
            neighbors[b].add(a)
    degree = [len(row) for row in neighbors]
    order = {}
    for root in sorted(range(len(degree)), key=lambda i: -degree[i]):
        stack = [root]
        while stack:
            i = stack.pop()
            if i in order:
                continue
            order[i] = len(order)
            # Follow short branches before jumping through another hub.
            stack.extend(sorted((j for j in neighbors[i] if j not in order),
                                key=lambda j: (degree[j], j), reverse=True))
    return degree, order


def _areas(ids, points, order, n):
    """Split at medians on the longest axis, breaking all ties deterministically."""
    if n == 1:
        yield ids
        return
    def extent(axis):
        values = [points[i][axis] for i in ids]
        return max(values) - min(values)
    axis = max(range(3), key=extent)
    ids.sort(key=lambda i: (points[i][axis], points[i], order[i]))
    left = n // 2
    stop = left * len(ids) // n
    yield from _areas(ids[:stop], points, order, left)
    yield from _areas(ids[stop:], points, order, n - left)


@dataclass(slots=True)
class _Cell:
    key: str
    title: str
    kind: str
    count: int
    parent: str | None = None
    numbering: str = ""
    children: list | tuple = ()
    records: list | tuple = ()


def _routes(paths):
    """Coalesce records with the same path before walking its segments."""
    representatives, members = {}, {}
    for i, path in enumerate(paths):
        value = tuple(path) if isinstance(path, list) else path
        route = representatives.setdefault(value, i)
        if route != i:
            members.setdefault(route, [route]).append(i)
    return list(representatives.values()), members


def _segment(name):
    # A folded route must differ from a single authored name containing
    # the same separator, or a literal name that resembles a missing label.
    if name is None:
        return "Unnamed section"
    if "›" in name or '"' in name or name in ("Unnamed section", "No section", "Invalid section"):
        return json.dumps(name, ensure_ascii=False)
    return name


def _prefix(paths, ids, at):
    """Fold long empty corridors only. Never skip records or sibling choices."""
    first = paths[ids[0]]
    stop = at + 1
    title = _segment(first[at])
    kind = "authored" if first[at] else "unnamed"
    if len(first) - at > 8:
        while stop < len(first):
            name = first[stop]
            extra = " › " + _segment(name)
            if len(title) + len(extra) > 160 or any(
                    len(paths[i]) <= stop or paths[i][stop] != name for i in ids):
                break
            title += extra
            if name is None:
                kind = "unnamed"
            stop += 1
    return title, kind, stop


class Regions:
    """Read-only, bounded fanout index. Callers validate and bind the snapshot."""
    def __init__(self, view, snapshot, graph=None):
        self.snapshot = snapshot
        self.name = view.doc["name"]
        self.generation = view.doc["generation"]
        self._prefix = digest([PARTITION, snapshot, view.lock])[:24]
        self._cells = {}
        self._nodes = (view.graph() if graph is None else graph)["nodes"]
        self._pairs = set(view.edges)
        rows = [view.get(k) for k in view.keys]
        # A deep survey can repeat the same segment millions of times.
        # Cache only during this build, never across documents or revisions.
        valid_name = lru_cache(maxsize=2048)(_label)
        paths = [section(r, valid_name=valid_name) for r in rows]
        valid_name.cache_clear()
        positions = [placement(r)[0] or {} for r in rows]
        points = [p.get("xyz") for p in positions]
        degree, order = _order(view)

        def priority(i):
            node = self._nodes[i]
            return (not positions[i].get("featured"), not (node["risk"] or node["unsettled"]),
                    -degree[i], i)

        authored = any(path is not None for path in paths)
        root = self._cell("Sections" if authored else "No sections", "root", len(rows))
        # With a path cursor, entries are route representatives. Once the
        # cursor is gone, entries are individual records for automatic splits.
        entries, members = _routes(paths) if authored else (list(range(len(rows))), {})
        queue = deque([(root, entries, 0 if authored else None)])
        while queue:
            cell, ids, at = queue.popleft()
            children = []
            direct = ids
            if at is not None:
                direct, absent, invalid, buckets = [], [], [], {}
                for i in ids:
                    path = paths[i]
                    if path is None:
                        absent.extend(members.get(i, (i,)))
                    elif path is _INVALID:
                        invalid.extend(members.get(i, (i,)))
                    elif len(path) == at:
                        direct.extend(members.get(i, (i,)))
                    else:
                        buckets.setdefault(path[at], []).append(i)
                for name in sorted(buckets, key=lambda x: x or ""):
                    subset = buckets[name]
                    title, kind, stop = _prefix(paths, subset, at)
                    if len(subset) == 1 and len(paths[subset[0]]) == stop:
                        records = members.get(subset[0], subset)
                        if len(records) <= FANOUT:
                            child = self._cell(title, kind, len(records))
                            child.records = sorted(records, key=priority) if len(records) > 1 else records
                            children.append(child)
                            continue
                    count = sum(len(members.get(i, (i,))) for i in subset)
                    child = self._cell(title, kind, count)
                    children.append(child)
                    queue.append((child, subset, stop))
                for subset, title, kind in ((absent, "No section", "unsectioned"),
                                            (invalid, "Invalid section", "invalid")):
                    if subset:
                        child = self._cell(title, kind, len(subset))
                        children.append(child)
                        queue.append((child, subset, None))
                if len(children) + len(direct) > FANOUT:
                    children = self._pages(children, FANOUT // 2 if direct else FANOUT)

            free = FANOUT - len(children)
            direct.sort(key=priority)
            if len(direct) <= free:
                cell.records = direct
            else:
                # Keep landmarks and warnings on top when they exist. Never
                # promote a leaf past an authored section or page boundary.
                keep = 0
                for i in direct[:4]:
                    if all(priority(i)[:2]):
                        break
                    keep += 1
                cell.records = direct[:keep]
                rest = direct[keep:]
                n = min(free - keep, max(2, (len(rest) + FANOUT - 1) // FANOUT))
                spatial = (all(points[i] is not None for i in rest)
                           and any(points[i] != points[rest[0]] for i in rest))
                if spatial:
                    groups = _areas(rest, points, order, n)
                else:
                    rest.sort(key=order.get)
                    groups = _chunks(rest, n)
                for j, subset in enumerate(groups, 1):
                    number = cell.numbering + f"{j:02}"
                    title = ("Area " if spatial else "Set ") + number
                    child = self._cell(title, "derived", len(subset))
                    child.numbering = number + "."
                    children.append(child)
                    queue.append((child, subset, None))
            self._attach(cell, children)

    def _cell(self, title, kind, count):
        key = f"{self._prefix}.{len(self._cells)}" if self._cells else "root"
        cell = _Cell(key, title, kind, count)
        self._cells[key] = cell
        return cell

    @staticmethod
    def _attach(cell, children):
        cell.children = [child.key for child in children]
        for child in children:
            child.parent = cell.key

    def _pages(self, groups, free):
        while len(groups) > free:
            pages = []
            for j, chunk in enumerate(_chunks(groups, max(2, (len(groups) + FANOUT - 1) // FANOUT)), 1):
                page = self._cell(f"Page {j:02}", "page", sum(c.count for c in chunk))
                self._attach(page, chunk)
                pages.append(page)
            groups = pages
        return groups

    def locate(self, record):
        """Exact-ID CLI lookup. Avoid a persistent reverse index on the server."""
        slug(record)
        for cell in self._cells.values():
            if any(self._nodes[i]["id"] == record for i in cell.records):
                return self.frame(cell.key)
        raise Fault("No selected record with that ID", "missing", "id")

    def frame(self, key="root"):
        require(type(key) is str and 1 <= len(key) <= 64, "Invalid region key", "key")
        require(key in self._cells, "Unknown region for this selection", "key", "missing")
        cell = self._cells[key]
        trail, parent = [], cell.parent
        while parent is not None:
            ancestor = self._cells[parent]
            trail.append(dict(key=parent, title=ancestor.title))
            parent = ancestor.parent
        ids = cell.records
        xyz = iter(_layout(len(ids) + len(cell.children)))
        nodes, groups = [], []
        for i in ids:
            row = self._nodes[i]
            node = {k: row[k] for k in ("id", "version", "title", "role", "risk", "unsettled")}
            nodes.append(dict(node, xyz=list(next(xyz))))
        for child in cell.children:
            group = self._cells[child]
            groups.append(dict(key=child, title=group.title, kind=group.kind, count=group.count,
                               xyz=list(next(xyz))))
        edges = [[a, b] for a, i in enumerate(ids) for b, j in enumerate(ids) if (i, j) in self._pairs]
        return dict(snapshot=self.snapshot, generation=self.generation, name=self.name,
                    key=key, title=cell.title, kind=cell.kind, parent=cell.parent,
                    trail=trail[::-1], count=cell.count, groups=groups, nodes=nodes,
                    edges=edges, omitted=sum(self._nodes[i]["outgoing"] for i in ids) - len(edges))
