"""Extract two pinned documentation snapshots. Run from a clone with both Git objects."""
import argparse
import os
from datetime import datetime, timezone
from pathlib import Path
import posixpath
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from core.document import blank, encoded, validate

COMMITS = ("abe0b7947e25aa411afb83e2fb9f76bb871bfefe",
           "5868bb9a68fc7ce681fab6676e2225c81688956d")
OMIT = {"audit/commission.md", "audit/release.md", "audit/volume/charter.md",
        "audit/volume/guest.md", "audit/volume/incoming.md", "taylor/workflow.md"}
SOURCE = (".py", ".lean", ".rs", ".js", ".sql", ".c", ".hn", ".schema.json")
HUMBOLDT = {"frontend/view.txt", "frontend/layout/field.txt", "frontend/layout/volume.txt"}


def git(*args):
    return subprocess.check_output(
        ["git", "--no-replace-objects", *args], cwd=ROOT,
        env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="")).decode("utf-8")


def headings(lines):
    """ATX headings in the two fixed trees. Ignore examples inside code fences."""
    fenced = False
    for i, line in enumerate(lines):
        if line.startswith("```"):
            fenced = not fenced
        match = re.match(r"^(#{1,3}) (.+)", line)
        if match and not fenced:
            yield i, len(match[1]), match[2]


def anchor(title):
    return re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")


def record(commit, blob, path, lines, start, end, title, kind):
    return dict(title=title, kind=kind, role="Active", author="Lattice documentation index",
                body="".join(lines[start:end]), payload=None, components=[],
                facts=dict(path=path, start=start+1, end=end, commit=commit, blob=blob),
                rules=dict(use=[], avoid=[]), links=[])


def extract(commit):
    blobs = {}
    for row in git("ls-tree", "-r", commit).splitlines():
        meta, path = row.split("\t")
        blobs[path] = meta.split()[-1]
    rows = {}
    for path, blob in blobs.items():
        if not path.endswith(".md") or path in OMIT:
            continue
        lines = git("show", commit + ":" + path).splitlines(keepends=True)
        sections = list(headings(lines))
        stack = []
        for i, (start, level, title) in enumerate(sections):
            end = sections[i+1][0] if i+1 < len(sections) else len(lines)
            key = path, "" if level == 1 else anchor(title)
            if key in rows or level > len(stack) + 1:
                raise ValueError(key)
            del stack[level-1:]
            if stack:
                rows[stack[-1]]["links"].append(("contains", key))
            stack.append(key)
            rows[key] = record(commit, blob, path, lines, start, end, title,
                               "Article" if level == 1 else "Section")

    # Only relative, inline links to included files. Preserve original link text in each excerpt.
    for (path, _), row in list(rows.items()):
        for href in re.findall(r"(?<!!)\[[^\]\n]*\]\(([^)\s]+)\)", row["body"]):
            if ":" in href:
                continue
            name, _, fragment = href.partition("#")
            dest = posixpath.normpath(posixpath.join(posixpath.dirname(path), name)) if name else path
            key = dest, fragment
            if dest.endswith(SOURCE) or dest in HUMBOLDT:
                if key not in rows:
                    lines = git("show", commit + ":" + dest).splitlines(keepends=True)
                    rows[key] = record(commit, blobs[dest], dest, lines, 0, min(5, len(lines)),
                                       dest, "Source excerpt")
            elif not dest.endswith(".md") or dest in OMIT:
                continue
            if key not in rows:
                raise ValueError((path, href))
            edge = "cites", key
            if edge not in row["links"]:
                row["links"].append(edge)
    return rows


def identifier(key):
    path, fragment = key
    name = path.removesuffix(".md").replace("/", ".")
    return (name + ("." + fragment if fragment else ""))[:64]


def build():
    doc = blank("Lattice documentation · abe0b79 to 5868bb9")
    previous = {}
    for commit in COMMITS:
        stamp = datetime.fromtimestamp(int(git("show", "-s", "--format=%ct", commit)),
                                       timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        rows = extract(commit)
        names = {key: identifier(key) for key in rows}
        if len(set(names.values())) != len(rows) or previous.keys() - rows.keys():
            raise ValueError("Check for renamed, missing or ambiguous sections")
        # Snapshot a whole file when it changes. An unchanged file keeps every earlier pin.
        changed = {key for key in rows if previous.get(key) != rows[key]["facts"]["blob"]}
        heads = doc["heads"]
        for key in changed:
            name = names[key]
            heads[name] = heads.get(name, 0) + 1
        for key, row in rows.items():
            if key in changed:
                name = names[key]
                row["links"] = [dict(to=names[target], type=kind, version=heads[names[target]],
                                     propagate=False) for kind, target in row["links"]]
                doc["revisions"].append(dict(row, id=name, version=heads[name],
                                             parent=heads[name]-1 or None, created=stamp))
        doc["locks"].append(dict(name=commit[:7], heads=heads.copy(), created=stamp, unsettled=[]))
        doc["generation"] += 1
        previous = {key: row["facts"]["blob"] for key, row in rows.items()}
    return validate(doc)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New .json file")
    args = parser.parse_args()
    data = encoded(build()) + b"\n"
    with args.output.open("xb") as stream:
        stream.write(data)
