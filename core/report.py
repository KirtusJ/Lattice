"""Turn one checked packet into a portable, read-only document."""
import json
from .document import encoded, require
from .handoff import inspect_packet
from .render import ROOT, render


def describe(warning):
    if warning is None:
        return "Matches selection"
    head = warning["head"]
    if head is None:
        return "Outside baseline"
    if warning["noCanon"]:
        return f"No canon · selected v{head}"
    return f"Selected v{head}"


def map_fields(entries, hops, edges, notices):
    # One root, at most five more layers with five vertices each.
    # Never remove a backward or lateral edge to make a picture fit.
    pairs = sorted(set(edges))
    if (not pairs or len(entries) > 26 or max(hops) > 5 or len(pairs) > 60
            or max(hops.count(h) for h in range(6)) > 5
            or any(hops[j] != hops[i] + 1 for i, j in pairs)):
        return [0]
    parts = [len(entries), len(pairs), *hops]
    for i, j in pairs:
        parts.extend([i, j])
    for r in entries:
        parts.extend([r["id"], r["version"], r["title"], int((r["id"], r["version"]) in notices)])
    return parts


def report(obj):
    check, hops, edges = inspect_packet(obj)
    entries = [obj["output"], *obj["inputs"]]
    require(len(entries) <= 500 and check["links"] <= 5000 and check["bytes"] <= 2*1024*1024,
            "Reader limit is 500 revisions, 5,000 links and 2 MiB. Use the intact JSON packet.",
            code="too_large")
    pos = {(r["id"], r["version"]): i for i, r in enumerate(entries)}
    notices = {(w["id"], w["version"]): w for w in obj["warnings"]}
    parts = [(ROOT/"frontend/report.css").read_text(encoding="utf-8"), obj["workspace"],
             obj["generation"], obj["lock"] or "", obj["output"]["title"], check["inputs"],
             check["maxDepth"], check["protocols"], check["warnings"], check["bytes"], check["sha256"]]
    for w in obj["warnings"]:
        i = pos[w["id"], w["version"]]
        parts.extend([i, entries[i]["title"], w["version"], describe(w)])
    parts.extend(map_fields(entries, hops, edges, notices))
    policies = []
    for g in obj["guidance"]:
        policies.extend((pos[g["id"], g["version"]], g["depth"], g["title"], g["version"]))
        for side in ("use", "avoid"):
            policies.append(len(g["rules"][side]))
            policies.extend(g["rules"][side])
    for i, r in enumerate(entries):
        warning = notices.get((r["id"], r["version"]))
        values = {k: r[k] for k in ("facts","components","payload","rules")}
        compact = encoded(values)
        extra = (compact.decode() if len(compact) > 65_536 else
                 json.dumps(values, ensure_ascii=False, sort_keys=True, indent=2))
        parts.extend([r["id"], r["version"], r["role"], r["kind"], r["title"], r["body"],
                      r["author"], r["created"], r["parent"] or 0, int(bool(warning)),
                      describe(warning), extra, len(r["links"])])
        for e in r["links"]:
            parts.extend([pos[e["to"], e["version"]], e["to"], e["version"], e["type"], int(e["propagate"])])
        if i == 0:
            parts.extend(policies)
    return render(*parts, program="report").encode()
