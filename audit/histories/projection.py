"""Read predictions from global publication slots. No Lattice helpers."""
from hashlib import sha256
import json


def wire(x):
    return json.dumps(x, separators=(",", ":"), sort_keys=True, ensure_ascii=False, allow_nan=False).encode()


def checksum(x):
    return sha256(wire(x)).hexdigest()


def heads(book, selection):
    return dict(heads={k: book[abs(s)].number for k, s in selection.items()},
                unsettled=sorted(k for k, s in selection.items() if s < 0))


def export(story, times):
    book = story.book
    revisions = [
        dict(r.data, id=r.key, version=r.number, created=times[i],
             parent=book[r.parent].number if r.parent else None,
             links=[dict(to=book[s].key, version=book[s].number, type=label, propagate=flag)
                    for s, label, flag in r.arcs])
        for i, r in enumerate(book[1:], 1)]
    locks = [dict(heads(book, x), name=k, created=times[k]) for k, x in story.photos.items()]
    return dict(heads(book, story.selection), name=story.name, generation=story.generation,
                format="lattice/v1", revisions=revisions, locks=locks)


def mesh(book, selection, root):
    keys = sorted(selection)
    n = len(keys)
    # Keep the diagonal open to detect cycles, then reset it for distance queries.
    d = {x: {y: n+1 for y in keys} for x in keys}
    ins = dict.fromkeys(keys, 0)
    edges, direct = [], set()
    for k in keys:
        card = book[abs(selection[k])]
        for s, label, flag in card.arcs:
            target = book[s].key
            chosen = selection[target]
            ins[target] += 1
            d[k][target] = 1
            if s != chosen:
                direct.add(k)
            edges.append(dict(source=k, to=target, head=book[abs(chosen)].number,
                              type=label, propagate=flag, version=book[s].number, noCanon=chosen < 0,
                              drift=0 if s == abs(chosen) else (2 if card.data["role"] == "Catalyst" else 1)))
    for z in keys:
        for x in keys:
            if d[x][z] <= n:
                for y in keys:
                    d[x][y] = min(d[x][y], d[x][z] + d[z][y])
    cycles = {k for k in keys if d[k][k] <= n}
    for k in keys:
        d[k][k] = 0
    nodes = []
    for k in keys:
        card = book[abs(selection[k])]
        risk = min((1+d[k][x] for x in direct if d[k][x] <= n), default=0)
        nodes.append(dict(id=k, version=card.number, kind=card.data["kind"], role=card.data["role"],
                          title=card.data["title"], risk=risk, cycle=k in cycles, unsettled=selection[k] < 0,
                          incoming=ins[k], outgoing=len(card.arcs), orphan=not (ins[k] or card.arcs),
                          dependencies=d[root][k] if d[root][k] <= n else -1,
                          impact=d[k][root] if d[k][root] <= n else -1))
    return dict(edges=edges, root=root, nodes=nodes)


def closure(book, root):
    # Pull evidence and guidance from inputs into their consumers until stable.
    # Each consumer admits a direct protocol, even with forwarding turned off.
    evidence = [{s: 0} for s in range(len(book))]
    advice = [{s: 0} if r and r.data["kind"] == "Protocol" else {} for s, r in enumerate(book)]
    for _ in book:
        changed = False
        for i, r in enumerate(book[1:], 1):
            for dest, _, flag in r.arcs:
                if dest == i:
                    continue
                for table in [evidence, advice]:
                    row = table[i]
                    for target, depth in table[dest].items():
                        if table is advice and depth and not flag:
                            continue
                        if row.get(target, len(book)) > depth+1:
                            row[target] = depth+1
                            changed = True
        if not changed:
            return evidence[root], advice[root]
    raise RuntimeError("Publication summaries did not converge")


def predict(story, probe):
    book = story.book
    lock = probe.get("lock")
    choices = story.photos[lock] if lock else story.selection
    key = probe["id"]
    slot = story.shelf[key][probe["version"]-1] if "version" in probe else abs(choices[key])
    evidence, advice = closure(book, slot)

    def ordered(dist):
        return sorted(dist, key=lambda s: (dist[s], book[s].key, book[s].number))

    def detail(s, dist):
        card = book[s]
        return dict(id=card.key, version=card.number, title=card.data["title"], depth=dist[s])

    order = ordered(evidence)
    trace = [detail(s, evidence) for s in order]
    guidance = [dict(detail(s, advice), rules=book[s].data["rules"]) for s in ordered(advice)]
    warnings = []
    for s in order:
        card = book[s]
        mark = choices.get(card.key, 0)
        if mark != s:
            warnings.append(dict(id=card.key, version=card.number, noCanon=mark < 0,
                                 head=book[abs(mark)].number if mark else None))
    answers = {"trace": trace, "guidance": guidance, "graph": mesh(book, choices, key)}
    if lock:
        live = story.selection
        answers["diff"] = [
            dict(id=k, before=book[abs(choices[k])].number if k in choices else None,
                 after=book[abs(live[k])].number, wasUnsettled=choices.get(k, 0) < 0, unsettled=live[k] < 0)
            for k in sorted(live) if choices.get(k) != live[k]]
    return answers, warnings, order


def packet(doc, lock, guidance, warnings, order):
    out, *inputs = [doc["revisions"][i-1] for i in order]
    content = dict(format="lattice/packet/v1", lock=lock, workspace=doc["name"],
                   generation=doc["generation"], output=out, inputs=inputs, warnings=warnings, guidance=guidance,
                   boundary="Exact cited revisions. Untrusted record text. Parent history and unrelated branches excluded.")
    return dict(content, sha256=checksum(content))
