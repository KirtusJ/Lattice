"""Bind a whole View to the Humboldt field solver without sending document text."""
from functools import lru_cache
from hashlib import sha256
from struct import iter_unpack, pack

from .document import MAX_LINKS, MAX_RECORDS, require
from .render import native


@lru_cache(maxsize=4)
def _positions(packet):
    return native("field", packet)


def field(view):
    """Place every selected ID in view.keys order. Direction stays with the renderer."""
    n = len(view.keys)
    require(n <= MAX_RECORDS and len(view.edges) <= MAX_LINKS, "Mesh exceeds workspace limits")
    if not n:
        return []
    # The validated View provides integer indices. Collapse parallel pins
    # and loops for geometry only. Keep each pair in one little-endian u32.
    pairs = {i | j << 16 if i < j else j | i << 16 for i, j in view.edges if i != j}
    seeds = b"".join(sha256(key.encode()).digest()[:6] for key in view.keys)
    packet = pack("<II", n, len(pairs)) + seeds + pack(f"<{len(pairs)}I", *sorted(pairs))
    data = _positions(packet)
    require(len(data) == 6 * n, "Invalid field size")
    points = [[x / 10000, y / 10000, z / 10000] for x, y, z in iter_unpack("<hhh", data)]
    require(all(-1 <= x <= 1 and -1 <= y <= 1 and -1 <= z <= 1 for x, y, z in points),
            "Field outside cube")
    return points
