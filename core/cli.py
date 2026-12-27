"""Terminal interface, embedded read-only command line, and host entry point."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import shlex
import sqlite3
import sys
from .document import MAX_BYTES, VERSION, Fault, blank, digest, encoded, loads, number, require, validate
from .workspace import View
from .storage import Store, publish
from .query import READS, query
from .sample import sample, SAMPLE_NAMES


def default_path():
    root = os.getenv("XDG_DATA_HOME") or (os.getenv("LOCALAPPDATA") if os.name == "nt" else None)
    root = root or Path.home() / ".local/share"
    return os.environ.get("LATTICE_DB") or str(Path(root) / "lattice" / "workspace.sqlite")


class Parser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        kwargs["allow_abbrev"] = False
        super().__init__(*args, **kwargs)

    def error(self, message):
        raise Fault(message, "usage")


def reads(parent, help_enabled=True):
    for name, (mandatory, extra, desc) in READS.items():
        p = parent.add_parser(name, help=desc, description=desc, add_help=help_enabled, allow_abbrev=False)
        for k in mandatory.split():
            p.add_argument(k, type=int if k == "version" else str)
        flags = p.add_mutually_exclusive_group() if name == "slice" else p
        for k in extra.split():
            if k == "reverse":
                flags.add_argument("--reverse", action="store_true", default=argparse.SUPPRESS)
            else:
                numeric = k in ("version", "offset", "budget", "limit", "to", "step", "tick")
                flags.add_argument("--" + k, type=int if numeric else str, default=argparse.SUPPRESS)


def read_command(text):
    """No shell, file access, write operations or environment expansion."""
    require(type(text) is str and 1 <= len(text) <= 2048, "Type a read command")
    try:
        args = shlex.split(text)
    except ValueError as exc:
        raise Fault(str(exc), "usage") from None
    require(args and args[0] in READS, "Read commands: " + ", ".join(READS), code="usage")
    p = Parser(prog="lattice", add_help=False, allow_abbrev=False)
    reads(p.add_subparsers(dest="query", required=True), False)
    return vars(p.parse_args(args))


def parser():
    p = Parser(prog="lattice", description="Local dependency mesh · " + VERSION, allow_abbrev=False)
    p.add_argument("--db", default=default_path(), help="SQLite or .json path. Defaults to LATTICE_DB, then XDG data or local app data.")
    p.add_argument("--pretty", action="store_true", help="Indent JSON output")
    p.add_argument("--version", action="version", version=VERSION)
    sub = p.add_subparsers(dest="command", required=True, metavar="command")
    reads(sub)
    init = sub.add_parser("init", help="Create a new workspace. Existing files are protected.")
    init.add_argument("name", nargs="?", default="Untitled")
    init.add_argument("--sample", choices=SAMPLE_NAMES)
    for name, desc in [("import", "Import a full workspace into a fresh database"),
                       ("validate", "Check an exchange file without installing it"),
                       ("apply", "Commit an atomic JSON change set with expected, changes and optional snapshot")]:
        cmd = sub.add_parser(name, help=desc)
        cmd.add_argument("file", help="Path or - for standard input")
    bird = sub.add_parser("bird-pack", help="Send an output and its exact inputs to Tailorbird OS")
    bird.add_argument("id")
    bird.add_argument("output")
    bird.add_argument("--lock")
    note = sub.add_parser("bird-note", help="Validate a returned note and draft a batch without applying it")
    note.add_argument("file")
    note.add_argument("id", help="New host record ID")
    note.add_argument("title")
    note.add_argument("output")
    ex = sub.add_parser("export", help="Emit canonical JSON or create a new file")
    ex.add_argument("file", nargs="?", default="-")
    sub.add_parser("verify", help="Check the open workspace and SQL projections")
    checks = sub.add_parser("check-packet", help="Check an output and all its pinned inputs without installing them")
    checks.add_argument("file", help="Path or - for standard input")
    checks.add_argument("--against", action="store_true", help="Also require the current database to reproduce the packet")
    checks.add_argument("--sha256", help="Require a known packet receipt")
    report = sub.add_parser("report", help="Render one packet as a self-contained HTML reader")
    report.add_argument("file", help="Packet path or - for standard input")
    report.add_argument("output", help="New HTML file")
    sub.add_parser("shell", help="Open an interactive read-only Lattice prompt")
    for name, desc in [("create","Create a record"),("revise","Append a revision, optionally from a prior version"),
                       ("link","Pin a dependency"),("unlink","Remove a link in a new revision"),
                       ("repair","Update citations without rewriting content"),("reconcile","Roll an explicit group forward together"),
                       ("select","Choose a head version"),("canon","Choose or withdraw canon"),
                       ("lock","Save a named set of heads"),("rename","Change the workspace name")]:
        cmd = sub.add_parser(name, help=desc, description=desc)
        cmd.add_argument("--expected", type=int, help="Require this generation. Default is the generation read on command entry.")
        if name in ("lock","rename"):
            cmd.add_argument("name")
        elif name == "reconcile":
            cmd.add_argument("ids", nargs="+")
        else:
            cmd.add_argument("id")
        if name in ("create","revise"):
            cmd.add_argument("title" if name == "create" else "--title")
            for k in ("kind","role","author","body"):
                cmd.add_argument("--" + k)
            cmd.add_argument("--data", help="JSON object of record fields, or @FILE")
            if name == "revise":
                cmd.add_argument("--base", type=int)
        if name in ("link","unlink"):
            cmd.add_argument("target")
            cmd.add_argument("--type", default="depends")
            if name == "link":
                cmd.add_argument("--version", type=int)
                cmd.add_argument("--propagate", action="store_true")
        if name == "canon":
            cmd.add_argument("choice", choices=["yes","no"])
        if name == "select":
            cmd.add_argument("version", type=int)
        if name == "repair":
            cmd.add_argument("targets", nargs="*")
    mcp = sub.add_parser("mcp", help="Run the local MCP stdio server")
    mcp.add_argument("--allow-write", action="store_true", help="Enable the generation-checked apply tool")
    atlas = sub.add_parser("atlas", help="Read a metric atlas or save an offline HTML snapshot")
    atlas.add_argument("--lock", help="Named baseline")
    atlas.add_argument("--output", metavar="FILE", help="Create HTML with selected coordinates and excerpts")
    regions = sub.add_parser("regions", help="Read one section frame. Start at the root.",
                             description="Read one section frame. Edges index this frame’s nodes only.",
                             epilog="Omitted counts outgoing pins from displayed records without a distinct "
                                    "local edge, including parallel pins. Risk uses the full selection. "
                                    "0 means no detected input exposure, "
                                    "1 a direct warning, 2+ an indirect warning at distance risk minus one. "
                                    "Use show ID for direct pins and trace ID for cited revisions.")
    route = regions.add_mutually_exclusive_group()
    route.add_argument("key", nargs="?", help="Opaque child key from a frame")
    route.add_argument("--locate", metavar="ID", help="Open the frame containing one exact record ID")
    regions.add_argument("--snapshot", help="Root snapshot, required below the root")
    regions.add_argument("--lock", help="Named baseline, identical across the walk")
    web = sub.add_parser("serve", help="Start the loopback web interface for this database")
    web.add_argument("--port", type=int, default=7331)
    web.add_argument("--workers", type=int, default=12, help="Maximum concurrent requests (1–12)")
    web.add_argument("--regions-only", action="store_true",
                     help="Expose only section frames and their excerpts for this existing workspace")
    web.add_argument("--announce", action="store_true", help="Print a single JSON startup line")
    web.add_argument("--open", action="store_true", help="Launch the system browser")
    return p


def from_file(name, limit=MAX_BYTES):
    if name == "-":
        return loads(sys.stdin.buffer.read(limit + 1), limit)
    with open(name, "rb") as f:
        return loads(f.read(limit + 1), limit)


def execute(store, cmd, a):
    if cmd == "atlas":
        from .atlas import project, offline
        data = project(store.read(), a["lock"])
        if a["output"] is None:
            return data
        publish(a["output"], offline(data))
        return {"path": a["output"], "snapshot": data["snapshot"], "lock": a["lock"],
                "points": len(data["points"]), "omitted": data["omitted"]}
    if cmd == "regions":
        from .web import Workspace
        if a["locate"] is not None:
            from .regions import Regions
            doc = store.read()
            snapshot = digest(doc)
            require(a["snapshot"] is None or snapshot == a["snapshot"],
                    "Workspace changed. Refresh before locating a record.", code="conflict")
            return Regions(View(doc, a["lock"]), snapshot).locate(a["locate"])
        request = {"action": "region", "key": "root" if a["key"] is None else a["key"], "lock": a["lock"]}
        if a["snapshot"] is not None:
            request["snapshot"] = a["snapshot"]
        return Workspace(store).handle(request)
    if cmd == "report":
        from .handoff import MAX_PACKET
        from .report import report
        data = report(from_file(a["file"], MAX_PACKET))
        publish(a["output"], data)
        return {"path": a["output"], "bytes": len(data)}
    if cmd == "check-packet":
        from .handoff import MAX_PACKET, check_packet
        return check_packet(from_file(a["file"], MAX_PACKET), store.read() if a["against"] else None,
                            a["sha256"])
    if cmd in ("init", "import", "validate"):
        if cmd == "init":
            d = sample(a["sample"]) if a["sample"] else blank(a["name"])
        else:
            d = validate(from_file(a["file"]))
        if cmd == "validate":
            return {"ok": True, **query(d, {"query": "summary"})}
        store.init(d)
        return store.verify()
    if cmd == "verify":
        return store.verify()
    if cmd == "apply":
        from .storage import commit_batch
        return commit_batch(store, from_file(a["file"]))
    doc = store.read()
    if cmd in ("bird-pack", "bird-note"):
        from .bird import draft, sheet
        if cmd == "bird-pack":
            data = sheet(doc, a["id"], a["lock"])
        else:
            with open(a["file"], "rb") as f:
                raw = f.read(2049)
            require(len(raw) <= 2048, "Review note exceeds 2048 bytes")
            data = encoded(draft(doc, raw, a["id"], a["title"]))
        publish(a["output"], data)
        return {"path": a["output"], "bytes": len(data), "snapshot": digest(doc)}
    if cmd == "export":
        if a["file"] == "-":
            return doc
        publish(a["file"], encoded(doc))
        return {"path": a["file"], "generation": doc["generation"]}
    if cmd in READS:
        return query(doc, dict(query=cmd, **a))
    expected = a.pop("expected")
    a = {k: v for k, v in a.items() if v is not None}
    if cmd == "canon":
        a["chosen"] = a.pop("choice") == "yes"
    if cmd == "repair" and not a["targets"]:
        del a["targets"]
    if "data" in a:
        raw = a.pop("data")
        data = from_file(raw[1:]) if raw.startswith("@") else loads(raw)
        require(type(data) is dict and not ({"id", "op", "base"} & set(data)), "Expected editable fields")
        require(not set(data) & set(a), "Field supplied twice")
        a.update(data)
    if cmd in ("link", "unlink"):
        # We build a replacement list from this read. An anticipated generation
        # could otherwise arrive before commit and allow a stale replacement.
        if expected is not None:
            require(number(expected, "expected", 0) == doc["generation"],
                    "The workspace changed. Reload before editing.", "expected", "conflict")
        links = View(doc).get(a["id"])["links"]
        edge = {"to": a["target"], "type": a["type"]}
        if cmd == "link":
            edge["propagate"] = a["propagate"]
            if "version" in a:
                edge["version"] = a["version"]
            updated = links + [edge]
        else:
            updated = [e for e in links if e["to"] != edge["to"] or e["type"] != edge["type"]]
            require(len(updated) < len(links), "Link not found", code="missing")
        cmd, a = "revise", {"id": a["id"], "links": updated}
    # A restored workspace can share the generation read above. Check the
    # exact opening under the writer lock, including for derived link lists.
    return store.commit([dict(op=cmd, **a)], doc["generation"] if expected is None else expected,
                        snapshot=digest(doc))


def main():
    try:
        opts = vars(parser().parse_args())
        store = Store(opts.pop("db"))
        pretty = opts.pop("pretty")
        cmd = opts.pop("command")
        if cmd == "mcp":
            from .mcp_stdio import serve
            serve(store, opts["allow_write"])
            return 0
        if cmd == "serve":
            from .web import serve
            serve(store, opts["port"], opts["open"], workers=opts["workers"],
                  regions_only=opts["regions_only"], announce=opts["announce"])
            return 0
        if cmd == "shell":
            print("Read-only · " + "  ".join(READS), file=sys.stderr)
            while True:
                try:
                    print("lattice › ", file=sys.stderr, end="", flush=True)
                    # Decode one line at a time. A bad byte must not consume
                    # the valid command following it in the same input buffer.
                    source = getattr(sys.stdin, "buffer", None)
                    try:
                        raw = (source.readline().decode("utf-8") if source is not None
                               else sys.stdin.readline())
                    except UnicodeDecodeError:
                        raise Fault("Shell commands must use UTF-8", "usage") from None
                    if not raw:
                        return 0
                    line = raw.strip()
                    if not line:
                        continue
                    if line in ("quit", "exit"):
                        return 0
                    print(json.dumps(query(store.read(), read_command(line)), ensure_ascii=False, indent=2))
                except Fault as exc:
                    print(str(exc), file=sys.stderr)
        result = execute(store, cmd, opts)
        if cmd == "export" and opts["file"] == "-":
            sys.stdout.buffer.write(encoded(result))
        elif pretty:
            print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
        else:
            sys.stdout.buffer.write(encoded(result) + b"\n")
        return 0
    except Fault as exc:
        print(json.dumps(exc.detail()), file=sys.stderr)
        return 3 if exc.code == "conflict" else 2
    except (OSError, sqlite3.Error, RuntimeError) as exc:
        print(json.dumps({"code": "io", "message": str(exc) + ". Reopen and verify before retrying any write."}), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
