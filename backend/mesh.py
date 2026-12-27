"""Lattice ↔ Canary bridge. Public functions accept plain Python integers and arrays.

Every query owns its buffers. Validate before conversion to fixed-width integers,
check native results before publication, and drop all scratch data on failure.
"""
from __future__ import annotations

import ctypes as c
from functools import cache
from pathlib import Path
import platform

MAX_VERTICES = 1_000_000
MAX_ROWS = 4_000_000
_U32_MAX = 2**32 - 1
_U, _S, _I = c.c_uint32, c.c_size_t, c.c_int32
_P = c.POINTER(_U)


@cache
def _library():
    system = platform.system()
    if (system not in ("Windows", "Linux") or platform.machine().lower() not in ("amd64", "x86_64")
            or c.sizeof(_S) != 8):
        raise RuntimeError("Use 64-bit x86 Python on Windows or Linux")
    windows = system == "Windows"
    path = Path(__file__).resolve().parent / "build" / ("lattice.dll" if windows else "liblattice.so")
    try:
        lib = c.CDLL(str(path))
        for name, result, args in (
            ("canary_links", _I, [_P, _P, _S, _P, _S, _P]),
            ("canary_reach", _S, [_P, _S, _P, _S, _P, _P]),
            ("lattice_finish", _I, [_P, _S, _P, _S, _P, _P]),
            ("lattice_cycles", _I, [_P, _S, _P, _S, _P, _P]),
            ("lattice_degrees", None, [_P, _P, _S, _P, _P, _P]),
            ("lattice_pins", _I, [_P, _S, _P]),
            ("lattice_path", _S, [_P, _S, _P, _S, _P, _P]),
        ):
            fn = getattr(lib, "win_" + name if windows else name)
            if windows:
                setattr(lib, name, fn)
            fn.argtypes = args
            fn.restype = result
        return lib
    except (OSError, AttributeError) as exc:
        raise RuntimeError("Canary graph engine unavailable. Run make -C backend on Linux or python ports/windows.py on Windows") from exc


def _rows(rows):
    if type(rows) not in (list, tuple) or len(rows) > MAX_ROWS:
        raise ValueError(f"Expected an array of at most {MAX_ROWS} rows")
    return tuple(rows)


def _columns(count, edges, root):
    if type(count) is not int or not 1 <= count <= MAX_VERTICES:
        raise ValueError(f"Expected 1 to {MAX_VERTICES} vertices")
    if type(root) is not int or not 0 <= root < count:
        raise ValueError("Root index outside graph")
    rows = _rows(edges)
    src, dst = (_U * len(rows))(), (_U * len(rows))()
    for index, pair in enumerate(rows):
        if type(pair) not in (list, tuple) or len(pair) != 2:
            raise ValueError(f"Edge {index} must be a pair")
        a, b = pair
        if type(a) is not int or type(b) is not int or not (0 <= a < count and 0 <= b < count):
            raise ValueError(f"Invalid edge endpoint at row {index}")
        src[index], dst[index] = a, b
    return src, dst


def _index(count, src, dst):
    first, to = (_U * (count + 1))(), (_U * len(src))()
    if _library().canary_links(src, dst, len(src), first, count, to) != 1:
        raise RuntimeError("Canary rejected graph indices")
    return first, count, to, len(src)


def _native_distances(csr, root):
    size = csr[1]
    distance, queue = (_U * size)(), (_U * size)()
    c.memset(distance, 255, c.sizeof(distance))
    distance[root] = 0
    reached = _library().canary_reach(*csr, distance, queue)
    if not 1 <= reached <= size or distance[root] != 0:
        raise RuntimeError("Inconsistent native reachability result")
    return distance


def _reach(csr, root):
    distance = _native_distances(csr, root)
    return [-1 if d == _U32_MAX else d for d in distance[:]]


def analyze(count: int, edges: list[tuple[int, int]], root: int) -> dict:
    """Analyze a directed multigraph of consumer → dependency edges.

    Distances are minimum hop counts from root. Impact follows reverse edges.
    Orphans have zero incidents. A self-loop is a cycle and counts both ways.
    """
    src, dst = _columns(count, edges, root)
    forward = _index(count, src, dst)
    reverse = _index(count, dst, src)
    lib = _library()
    vector = _U * count
    order = vector()
    if lib.lattice_finish(*forward, vector(), order) != 1:
        raise RuntimeError("Native traversal failed to finish")
    work = (_U * (2 * count))()
    if lib.lattice_cycles(*reverse, order, work) != 1:
        raise RuntimeError("Native component search failed")
    incoming, outgoing, orphan = vector(), vector(), vector()
    lib.lattice_degrees(forward[0], reverse[0], count, incoming, outgoing, orphan)
    return {
        "cycles": [i for i, v in enumerate(work[:count]) if v == 2],
        "orphans": [i for i, v in enumerate(orphan[:]) if v],
        "dependencies": _reach(forward, root),
        "impact": _reach(reverse, root),
        "incoming": incoming[:],
        "outgoing": outgoing[:],
    }


def propagate(count: int, edges: list[tuple[int, int]], root: int) -> list[int]:
    """Return shortest hops over only the traversable links supplied by the caller."""
    src, dst = _columns(count, edges, root)
    return _reach(_index(count, src, dst), root)


def pins(rows: list[tuple[int, int, int]]) -> list[int]:
    """Map (pinned, current, role) to 0 aligned, 1 drift or 2 Catalyst drift.

    Revision IDs are unsigned 32-bit values. Role indices are Seed 0, Active 1,
    Catalyst 2. The caller supplies the role, including when examining old pins.
    """
    rows = _rows(rows)
    n = len(rows)
    packed, flags = (_U * (3 * n))(), (_U * n)()
    for index, row in enumerate(rows):
        if type(row) not in (list, tuple) or len(row) != 3:
            raise ValueError(f"Pin {index} must be a triple")
        a, b, role = row
        if (type(a) is not int or type(b) is not int or type(role) is not int or
                not (0 <= a <= _U32_MAX and 0 <= b <= _U32_MAX and 0 <= role <= 2)):
            raise ValueError(f"Invalid revision or role at row {index}")
        packed[3*index], packed[3*index+1], packed[3*index+2] = a, b, role
    if _library().lattice_pins(packed, n, flags) != 1:
        raise RuntimeError("Native pin validation failed")
    return flags[:]


def path(count: int, edges: list[tuple[int, int]], root: int, target: int) -> list[int]:
    """Return the lexicographically first shortest directed witness, or [].

    Both endpoints are included. Reverse the edges to explain impact. Supply
    only eligible edges to explain propagation through a filtered graph.
    """
    src, dst = _columns(count, edges, root)
    if type(target) is not int or not 0 <= target < count:
        raise ValueError("Target index outside graph")
    forward = _index(count, src, dst)
    distance = _native_distances(_index(count, dst, src), target)
    route = (_U * count)()
    route[0] = root
    length = _library().lattice_path(*forward, distance, route)
    if length == 0 and distance[root] == _U32_MAX:
        return []
    if (not 1 <= length <= count or length != distance[root] + 1 or
            route[0] != root or route[length - 1] != target):
        raise RuntimeError("Inconsistent native path witness")
    return route[:length]
