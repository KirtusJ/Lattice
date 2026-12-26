"""Read-only validation of portable output packets, with an optional source comparison."""
from __future__ import annotations

from backend import mesh
from .document import (MAX_BYTES, MAX_LINKS, MAX_RECORDS, Fault, blank, check_snapshot, digest, encoded, fields,
                       json_value, label, number, require, slug)
from .query import BOUNDARY, packet
from .workspace import View

MAX_PACKET = 4 * MAX_BYTES


def crosscheck(n, edges):
    # The second program receives only normalized integers, never record text.
    from .render import native
    message = f"{n} {len(edges)}\n" + "".join(f"{a} {b}\n" for a, b in edges)
    distances = mesh.propagate(n, edges, 0)
    replay = native("depth", message.encode("ascii"))
    if replay != "".join(f"{x}\n" for x in distances).encode("ascii"):
        raise RuntimeError("Canary and Humboldt disagree on distances")
    # Check the local conditions behind proofs/packet/Packet.lean:certify
    # even when the two traversals happen to return the same table.
    if len(distances) != n or distances[0] != 0 or any(d < -1 or d == 0 for d in distances[1:]):
        raise RuntimeError("Invalid distance origin")
    witnessed = {0}
    for a, b in edges:
        if distances[a] < 0:
            continue
        if not 0 <= distances[b] <= distances[a] + 1:
            raise RuntimeError("Invalid distance along edge")
        if distances[b] == distances[a] + 1:
            witnessed.add(b)
    if any(i not in witnessed and d != -1 for i, d in enumerate(distances)):
        raise RuntimeError("Distance lacks a predecessor")
    return distances


def check_warnings(obj, pairs, pos, edges):
    """Treat the absence of a warning as an assertion that the given pin is selected."""
    status = {}
    last = -1
    require(type(obj["warnings"]) is list, "Expected warnings")
    for item in obj["warnings"]:
        fields(item, "id version head noCanon")
        key = slug(item["id"])
        version = number(item["version"], "version")
        index = pos.get((key, version), -1)
        require(index > last, "Uncited, repeated or out-of-order warning", "warnings")
        last = index
        head, undecided = item["head"], item["noCanon"]
        require(type(undecided) is bool, "Invalid canon state")
        if head is None:
            require(obj["lock"] is not None and not undecided and key != pairs[0][0],
                    "Missing selection outside a baseline")
        else:
            number(head, "head")
        require(undecided or head != version, "Unwarranted warning", "warnings")
        status[(key, version)] = (head, undecided)
    heads, minimum = {}, {}
    for k, v in pairs:
        state = status.get((k, v), (v, False))
        require(heads.setdefault(k, state) == state, "Contradictory selections", "warnings")
        minimum[k] = max(minimum.get(k, 0), v, state[0] or 0)
    require(sum(minimum.values()) <= MAX_RECORDS,
            "Version numbers require more than 25,000 workspace revisions")
    for i, j in edges:
        key, ver = pairs[i]
        if heads[key][0] == ver:
            require(heads[pairs[j][0]][0] is not None,
                    "Baseline omits a selected record's direct input", "warnings")


def check_packet(obj, against=None, expected=None):
    receipt, _, _ = inspect_packet(obj, against, expected)
    return receipt


def inspect_packet(obj, against=None, expected=None):
    """Return the checked receipt, distances and indexed links to the reader."""
    json_value(obj)
    fields(obj, "format workspace generation lock output inputs warnings guidance boundary sha256")
    require(obj["format"] == "lattice/packet/v1" and obj["boundary"] == BOUNDARY, "Unsupported packet")
    label(obj["workspace"], "workspace")
    number(obj["generation"], "generation", 0)
    if obj["lock"] is not None:
        label(obj["lock"], "lock")
    size = len(encoded(obj))
    require(size <= MAX_PACKET, "Packet exceeds 64 MiB")
    receipt = digest({k: v for k, v in obj.items() if k != "sha256"})
    require(receipt == obj["sha256"], "Packet checksum mismatch", "sha256", "damaged")
    if expected is not None:
        require(receipt == expected, "Packet differs from receipt", "sha256", "conflict")
    require(type(obj["inputs"]) is list and len(obj["inputs"]) < MAX_RECORDS, "Invalid input list")
    # Output sits at depth one on the wire and depth two in a source document.
    json_value(obj["output"], depth=2)
    records = [obj["output"], *obj["inputs"]]
    targets, pairs = [], []
    for i, r in enumerate(records):
        path = "/output/" if not i else f"/inputs/{i-1}/"
        pairs.append(check_snapshot(r, path, targets))
        require(len(targets) <= MAX_LINKS, "Too many packet links")
    pos = {pair: i for i, pair in enumerate(pairs)}
    require(len(pos) == len(pairs), "Repeated snapshot")
    # The source must at least hold the cited revisions and a head per ID.
    lower = blank(obj["workspace"])
    lower.update(revisions=records, generation=obj["generation"], heads={key: 1 for key, _ in pairs})
    require(len(encoded(lower)) <= MAX_BYTES, "Citations alone exceed the workspace limit")
    for key, version, path in targets:
        require((key, version) in pos, "Missing cited snapshot", path)
    edges, forward = [], []
    for i, r in enumerate(records):
        for e in r["links"]:
            edge = (i, pos[e["to"], e["version"]])
            edges.append(edge)
            if e["propagate"]:
                forward.append(edge)
    hops = crosscheck(len(records), edges)
    require(-1 not in hops, "Unrelated input in packet", "inputs")
    require(list(zip(hops, pairs)) == sorted(zip(hops, pairs)), "Inputs out of order", "inputs")
    check_warnings(obj, pairs, pos, edges)

    # Apply every direct protocol at any vertex reachable via forwarding.
    distance = crosscheck(len(records), forward) if forward != edges else hops
    reach = {i: d for i, d in enumerate(distance) if d >= 0 and records[i]["kind"] == "Protocol"}
    for i, j in edges:
        if distance[i] >= 0 and records[j]["kind"] == "Protocol":
            reach[j] = min(reach.get(j, len(records)), distance[i] + 1)
    guidance = [{"depth": d, **{k: records[i][k] for k in ("id", "version", "title", "rules")}}
                for i, d in sorted(reach.items(), key=lambda p: (p[1], pairs[p[0]]))]
    require(encoded(guidance) == encoded(obj["guidance"]), "Inconsistent guidance", "guidance")
    k, v = pairs[0]
    if against is not None:
        same = packet(View(against, obj["lock"]), k, v, MAX_PACKET)
        if encoded(same) != encoded(obj):
            mismatch = next(field for field in ("generation", "workspace", "lock", "output", "inputs",
                             "guidance", "warnings", "boundary", "format", "sha256")
                            if encoded(same[field]) != encoded(obj[field]))
            raise Fault("Packet differs from current workspace projection", "conflict", mismatch)
    return {"ok": True, "workspace": obj["workspace"], "generation": obj["generation"], "lock": obj["lock"],
            "id": k, "version": v, "inputs": len(records)-1, "maxDepth": max(hops), "links": len(edges),
            "warnings": len(obj["warnings"]), "protocols": len(reach), "bytes": size, "sha256": receipt,
            "checked": "source projection + internal consistency" if against is not None else "internal consistency",
            "receiptMatched": expected is not None}, hops, edges
