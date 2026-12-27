"""Single-user loopback UI. The browser never supplies a host filesystem path."""
from __future__ import annotations
from collections import OrderedDict
import csv
import json
import re
import shlex
import secrets
import signal
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from functools import cached_property, lru_cache
from pathlib import Path
from typing import NamedTuple
from weakref import WeakValueDictionary
import webbrowser

from .document import MAX_BYTES, VERSION, Fault, blank, digest, encoded, fields, loads, number, require, validate
from .query import overview, query
from . import placement
from .workspace import View
from .storage import Store, validate_snapshot
from .temporal import TIME_TAG, span, compact_browser_slice
from .render import ROOT, native, render, render_rows, panel, layout, volume
from .sample import sample
from .cli import read_command

ASSETS = ROOT / "frontend" / "assets"
MIME = {"css": "text/css", "js": "text/javascript", "svg": "image/svg+xml", "woff2": "font/woff2"}
FILES = {"board.css", "board.js", "atlas.css", "plane.js", "places.js", "atlas.js", "regions.js", "regions.css", "app.css", "app.js", "mesh.js", "editor.css", "volume.css", "orbit.js", "captions.js", "time.js", "delta.js", "field.js", "detail.js", "actions.js", "mark.svg", "icons.svg", "inter.woff2", "plex.woff2"}
# Retain at most four immutable field replies per workspace. Across the
# library's four resident workspaces the payload budget is at most 12 MiB.
FIELD_REPLY_BUDGET = 3 * 1024 * 1024
ID = re.compile(r"[0-9a-f]{16}\Z")


def templates():
    with (ROOT / "taylor/protocols.csv").open(newline="", encoding="utf-8") as f:
        data = list(csv.DictReader(f))
    for row in data:
        if row["id"] == "handoff":
            row["avoid"] = "Passing on an unresolved warning without naming who will act and what they should do next."
    return data


def fingerprint(path):
    s = path.lstat()
    return s.st_ino, s.st_mtime_ns, s.st_ctime_ns, s.st_size


def forwarders(view, record):
    """Selected revisions with an entirely opted-in path to this exact input.

    Such a path carries every immediate protocol of this input. Shortest
    distances are in the reverse version graph, including historical pins.
    """
    from backend import mesh
    keys = list(view.index)
    pos = {key: i for i, key in enumerate(keys)}
    edges = [(pos[e["to"], e["version"]], i)
             for i, r in enumerate(view.index.values()) for e in r["links"] if e["propagate"]]
    start = pos[record["id"], record["version"]]
    dist = mesh.propagate(len(keys), edges, start)
    reached = sorted((dist[pos[k,v]], k, v) for k,v in view.heads.items() if dist[pos[k,v]] > 0)
    return {"count": len(reached), "examples": [
        {"id": k, "version": v, "title": view.index[k,v]["title"], "depth": d}
        for d, k, v in reached[:10]]}


class BrowserView(View):
    """The availability bit belongs to this selection in this snapshot."""
    @cached_property
    def metric(self):
        from .atlas import available
        return available(self)


class Workspace:
    """A cache of one coherent read, invalidated by external CLI commits."""
    def __init__(self, store):
        self.store = store
        self.stamp = None
        self.sql_key = None
        self.doc = None
        self.views = {}
        self.regions = None
        self._field_replies = OrderedDict()
        self.mutex = threading.RLock()

    def current(self):
        stamp = fingerprint(self.store.path)
        if self.store.document:
            if self.stamp == stamp:
                return self.doc
            doc = self.store.read()
        else:
            # WAL commits and same-tick writes can leave the main file stamp
            # unchanged. File replacement still forces a full validation.
            previous = self.sql_key if self.stamp == stamp else None
            self.sql_key, doc = self.store.sqlite_snapshot(previous)
            if doc is None:
                return self.doc
        # A replaced file may reuse the same generation. Bind browser
        # projections to validated contents, without re-hashing every poll.
        self.snapshot = digest(doc) if self.store.document else self.sql_key[1]
        self.doc = doc
        self.views.clear()
        self.regions = None
        self._field_replies.clear()
        self.stamp = stamp
        return self.doc

    def view(self, lock):
        require(lock is None or type(lock) is str, "Invalid lock")
        if lock not in self.views:
            if len(self.views) >= 4:
                self.views.clear()
            v = BrowserView(self.doc, lock)
            self.views[lock] = v, v.graph()
        return self.views[lock]

    def _field(self, view, wire):
        """Called under the mutex after checking document, lock and generation."""
        from .field import field
        replies = self._field_replies
        if wire and view.lock in replies:
            replies.move_to_end(view.lock)
            return replies[view.lock]

        points = list(zip(view.keys, field(view), strict=True))
        if not wire:
            # Direct callers can mutate this list without touching HTTP bytes.
            return points
        data = encoded(points)
        if len(data) <= FIELD_REPLY_BUDGET:
            while len(replies) >= 4 or sum(map(len, replies.values())) + len(data) > FIELD_REPLY_BUDGET:
                replies.popitem(last=False)
            replies[view.lock] = data
        return data

    def _region(self, view, graph, key):
        # A single cached selection per workspace. The mutex covers
        # construction, replacement and projection of the frame.
        from .regions import Regions
        if self.regions is None or self.regions[0] is not view:
            self.regions = (view, Regions(view, self.snapshot, graph))
        return self.regions[1].frame(key)

    def _apply(self, p):
        require(p.get("lock") is None, "A baseline is read-only")
        changes = p.get("changes")
        if "jsonFields" in p:
            raw = p["jsonFields"]
            require(type(raw) is dict and set(raw) <= {"payload", "components", "facts"}
                    and type(changes) is list and len(changes) == 1 and type(changes[0]) is dict
                    and changes[0].get("op") in ("create", "revise"), "Invalid editor fields")
            # A validation fault must leave the caller's draft reusable.
            changes = [changes[0].copy()]
            if isinstance(changes[0].get("components"), list):
                changes[0]["components"] = changes[0]["components"].copy()
            for field, text in raw.items():
                require(type(text) is str and field not in changes[0], "Duplicate editor field", field)
                try:
                    changes[0][field] = loads(text)
                except Fault as exc:
                    raise Fault(f"{field.title()} · {exc}", field=exc.field) from None
            if "placement" in p:
                placement.update(changes[0], p["placement"])
            if "worldSpan" in p:
                record = changes[0]
                items = record.get("components")
                require(type(items) is list and all(type(x) is dict for x in items),
                        "World time needs a component list")
                _, invalid = span(record)
                require(not invalid, "Repair the time component before editing its range.")
                bounds = p["worldSpan"]
                require(type(bounds) is list and len(bounds) in (0, 2), "Invalid world time")
                # Preserve all other objects, original numbers and order.
                index = next((i for i, item in enumerate(items)
                              if item.get("type") == TIME_TAG), len(items))
                items[index:index+1] = ([{"type": TIME_TAG, "start": bounds[0],
                                        "end": bounds[1]}] if bounds else [])
                require(not span(record)[1], "Invalid world time. Enter whole ticks in order.")
        else:
            require("placement" not in p, "Missing component data for placement")
            require("worldSpan" not in p, "Missing component data for world time")
        if "snapshot" in p:
            validate_snapshot(p["snapshot"])
        result = self.store.commit(changes, p.get("expected"), snapshot=p.get("snapshot"))
        self.stamp = None
        self.regions = None
        self._field_replies.clear()
        return result

    def _query(self, p, doc):
        if "expected" in p:
            require(number(p["expected"], "expected", 0) == doc["generation"],
                    "Workspace updated. Refresh before querying this view.", code="conflict")
        if p["action"] == "comparison":
            result = query(doc, {"query":"compare", "id":p.get("id"),
                                 "version":p.get("version"), "to":p.get("to")})
            for change in result["changes"].values():
                for side, value in change.items():
                    compact = encoded(value)
                    change[side] = (compact.decode() if len(compact) > 65_536 else
                                    json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False))
            return result
        if p.get("indexed", False) is not False:
            # Only against the exact live opening, after both read
            # guards above. All other selectors use ordinary queries.
            from .temporal import indexed_world
            req = p.get("request")
            require(p["indexed"] is True and p.get("compact") is True
                    and "snapshot" in p and "expected" in p and p.get("lock") is None
                    and type(req) is dict and set(req) == {"query", "tick"}
                    and req["query"] == "slice", "Expected a snapshot-bound world slice")
            return {**indexed_world(self.view(None)[0], req["tick"]), "snapshot": self.snapshot}
        result = query(doc, p.get("request"))
        if p.get("compact") is True and p["request"]["query"] == "slice":
            return compact_browser_slice(result)
        return result

    def _editor(self, p, v):
        r = v.get(p.get("id"), p.get("version"))
        def formatted(field):
            value = r[field]
            compact = encoded(value)
            if len(compact) > 64 * 1024:
                return compact.decode()
            return json.dumps(value, indent=2, ensure_ascii=False)
        extra: dict = {}
        if r["kind"] == "Work item":
            # Preserve numbers such as 1.0 and -0.0 across status edits.
            extra["_workFacts"] = encoded({k: x for k, x in r["facts"].items() if k != "status"}).decode()
        require(type(p.get("forwarding", False)) is bool, "Expected a boolean", "forwarding")
        if p.get("forwarding") is True:
            extra["_forwarders"] = forwarders(v, r)
            extra["_linkKinds"] = [v.index[e["to"], e["version"]]["kind"] for e in r["links"]]
        return {**r, **extra, "_time": span(r), "_placement": placement.placement(r),
                "_text": {k: formatted(k) for k in ("facts", "components", "payload")},
                "_linkTitles": [v.index[e["to"], e["version"]]["title"] for e in r["links"]],
                "_generation": v.doc["generation"]}

    def handle(self, p, *, field_wire=False):
        with self.mutex:
            op = p.get("action")
            if op == "apply":
                return self._apply(p)
            if op == "verify":
                return self.store.verify()
            doc = self.current()
            if "snapshot" in p:
                require(p["snapshot"] == self.snapshot,
                        "Workspace changed. Refresh before reading this view.", code="conflict")
            if op == "generation":
                if p.get("withSnapshot") is True:
                    return {"generation": doc["generation"], "snapshot": self.snapshot}
                return {"generation": doc["generation"]}
            if op == "export":
                return doc
            if op == "command":
                return query(doc, read_command(p.get("text")))
            if op in ("query", "comparison"):
                return self._query(p, doc)
            if op == "atlas":
                from .atlas import project
                fields(p, "action snapshot", optional="space lock")
                return project(doc, p.get("lock"))
            if op == "region":
                fields(p, "action", optional="space lock snapshot key")
                key = p.get("key", "root")
                require(type(key) is str and 1 <= len(key) <= 64, "Invalid region key", "key")
                require(key == "root" or "snapshot" in p, "Supply the root snapshot", "snapshot")
                v, default = self.view(p.get("lock"))
                return self._region(v, default, key)
            v, default = self.view(p.get("lock"))
            if op == "captions":
                # Ordered, exact revisions only. The caller must bind its
                # viewport to the same document even after a file replacement.
                require("snapshot" in p and number(p.get("expected"), "expected", 0) == doc["generation"],
                        "Workspace changed. Refresh before reading captions.", code="conflict")
                keys = p.get("keys")
                require(type(keys) is list and 1 <= len(keys) <= 8, "Expected one to eight captions")
                rows = []
                for key in keys:
                    require(type(key) is list and len(key) == 2, "Expected record ID and version")
                    body = v.get(key[0], number(key[1], "version"))["body"]
                    rows.append(body if len(body) <= 96 else body[:95] + "…")
                return rows
            if op == "editor":
                return self._editor(p, v)
            if op == "timeDetail":
                from .review import TAG, assessment
                require(number(p.get("expected"), "expected", 0) == doc["generation"],
                        "Workspace changed. Close time and refresh.", code="conflict")
                if "regionExcerpt" in p:
                    fields(p, "action expected snapshot key id version regionExcerpt", optional="space lock")
                    require(p["regionExcerpt"] is True, "Expected a bound excerpt")
                    version = number(p["version"], "version", 1)
                    frame = self._region(v, default, p["key"])
                    require(any(n["id"] == p["id"] and n["version"] == version for n in frame["nodes"]),
                            "Record outside this section frame", "id")
                r = v.get(p.get("id"), p.get("version"))
                detail = {"body": r["body"][:800], "long": len(r["body"]) > 800,
                          "links": r["links"][:100], "count": len(r["links"]), "parent": r["parent"]}
                # Only this revision's binding survives across frames. Selected
                # judgments on a subject depend on the frame's own selection.
                if any(o.get("type") == TAG for o in r["components"]) and not assessment(v, r):
                    detail["reviewInvalid"] = True
                if "regionExcerpt" in p:
                    del detail["links"], detail["parent"]
                return detail
            if op == "timeIndex":
                require(number(p.get("expected"), "expected", 0) == doc["generation"],
                        "Workspace changed. Close time and refresh.", code="conflict")
                return {"spans": [span(v.get(k)) for k in v.keys],
                        "edits": [[r["id"], r["version"], r["role"]] for r in doc["revisions"]]}
            if op == "state":
                if p.get("compact") is True:
                    # A lossless projection for the live canvas only. Server queries,
                    # time slices and exports continue to carry exact typed citations.
                    default = {**default}
                    from .board import cards
                    default["cards"] = cards(v)
                    default["placements"] = placement.index(doc)
                    if v.metric:
                        default["metric"] = True
                    # A workspace title cannot confer survey units. Recognize
                    # only the 12 original immutable station revisions.
                    if (doc["name"] == "Strata" and len(doc["revisions"]) >= 12 and
                            digest(doc["revisions"][:12]) ==
                            "1f261a228b6131c56e8aa9b28366c75a95083c29d7aa574824f14c788ee9b37d"):
                        default["survey"] = True
                    rows = default.pop("edges")
                    default["displayEdges"] = [
                        (i, j, e["drift"] | (4 if e["noCanon"] else 0))
                        for (i, j), e in zip(v.edges, rows, strict=True)]
                return {**overview(doc), **default, "driver": self.store.driver, "version": VERSION,
                        "preferenceKey": digest(str(self.store.path)), "snapshot": self.snapshot,
                        "lock": p.get("lock"), "templates": templates(),
                        "cli": "./lattice --db " + shlex.quote(str(self.store.path))}
            if op == "field":
                require(number(p.get("expected"), "expected", 0) == doc["generation"],
                        "Refresh the field.", code="conflict")
                return self._field(v, field_wire)
            if op == "volume":
                require(number(p.get("expected"), "expected", 0) == doc["generation"],
                        "Refresh to see the changed mesh.", code="conflict")
                return volume(v, p.get("ids"), p.get("hub"), p.get("trail", False))
            if op == "layout":
                return layout(v, p.get("ids"), p.get("width"), p.get("height"), p.get("hub"), p.get("trail", False))
            if op == "rows":
                return {"html": render_rows(v, default, p.get("ids"))}
            if op == "panel":
                key, version = p.get("id"), p.get("version")
                record = v.get(key, version)
                return {"html": panel(v, default, key, version, p.get("tab", 0), p.get("pages")),
                        "version": record["version"], "generation": doc["generation"],
                        "snapshot": self.snapshot}
            raise Fault("Unknown action")


class MenuEntry(NamedTuple):
    stamp: tuple[int, int, int, int]
    sql_key: tuple[int, str] | None
    name: str
    records: int


class Library:
    def __init__(self, store):
        self.primary = store
        self.folder = store.path.with_name(store.path.name + ".workspaces")
        self._cached = lru_cache(maxsize=4)(self._open)
        self._gate = threading.Lock()
        self._listing = threading.Lock()
        self._metadata: dict[Path, MenuEntry] = {}
        # Peek at resident workspaces without promoting or retaining them.
        self._resident: WeakValueDictionary[Path, Workspace] = WeakValueDictionary()

    def get(self, key):
        # lru_cache alone permits simultaneous misses to publish distinct
        # Workspace objects, bypassing cold index coalescing.
        path = self._path(key)
        with self._gate:
            return self._cached(path)

    def _open(self, path):
        ws = Workspace(self.primary if path == self.primary.path else Store(path))
        self._resident[path] = ws
        return ws

    def _path(self, key):
        # Resolve the same preferred driver for both the menu and requests.
        if key == "main":
            return self.primary.path
        require(type(key) is str and ID.fullmatch(key), "Invalid workspace key")
        require(not self.folder.is_symlink(), "Use a local data directory directly")
        for suffix in (".sqlite", ".json"):
            path = self.folder / (key + suffix)
            if not path.is_symlink() and path.is_file():
                return path
        raise Fault("Unknown workspace", "missing")

    def _description(self, store):
        with self._gate:
            ws = self._resident.get(store.path)
        if ws is not None:
            with ws.mutex:
                doc = ws.current()
                return MenuEntry(ws.stamp, ws.sql_key, doc["name"], len(doc["heads"]))
        # Validate a new opening once. Keep only its menu text and stamps,
        # never another graph, region index, or reference to the document.
        stamp = fingerprint(store.path)
        cached = self._metadata.get(store.path)
        if cached and cached.stamp != stamp:
            cached = None
        if store.document:
            if cached:
                return cached
            sql_key, doc = None, store.read()
        else:
            # An uncheckpointed WAL commit can leave the file stamp unchanged.
            sql_key, doc = store.sqlite_snapshot(cached.sql_key if cached else None)
            if doc is None:
                return cached
        return MenuEntry(stamp, sql_key, doc["name"], len(doc["heads"]))

    def list(self):
        # Coalesce cold scans without blocking normal requests on _gate.
        with self._listing:
            keys = ["main"]
            require(not self.folder.is_symlink(), "Use a local data directory directly")
            if self.folder.exists():
                keys += sorted({p.stem for p in self.folder.iterdir() if ID.fullmatch(p.stem)
                                and p.suffix in (".sqlite", ".json") and not p.is_symlink() and p.is_file()})
            items = []
            metadata = {}
            for key in keys:
                try:
                    store = self.primary if key == "main" else Store(self._path(key))
                    entry = self._description(store)
                    metadata[store.path] = entry
                    items.append({"key": key, "name": entry.name, "records": entry.records,
                                  "driver": store.driver, "path": str(store.path)})
                except (Fault, sqlite3.Error, OSError):
                    items.append({"key": key, "name": "Unreadable workspace", "disabled": True})
            self._metadata = metadata
            return items

    def create(self, doc, driver):
        require(driver in ("sqlite", "document"), "Unknown storage driver")
        require(not self.folder.is_symlink(), "Use a local data directory directly")
        key = secrets.token_hex(8)
        path = self.folder / (key + (".json" if driver == "document" else ".sqlite"))
        Store(path).init(doc)
        return {"key": key}

    def task(self, p, *, field_wire=False):
        require(type(p) is dict and type(p.get("space", "main")) is str, "Invalid request")
        op = p.get("action")
        if op == "spaces":
            return self.list()
        if op == "new":
            doc = sample(p["sample"]) if "sample" in p else blank(p.get("name"))
            return self.create(doc, p.get("driver"))
        return self.get(p.get("space", "main")).handle(p, field_wire=field_wire)


class Local(ThreadingHTTPServer):
    # Drain accepted work before the CLI returns. Never interrupt a writer
    # between durable staging and publication during an ordinary stop.
    daemon_threads = False
    block_on_close = True

    def __init__(self, store, port, *, workers=12, regions_only=False):
        require(type(workers) is int and 1 <= workers <= 12, "Workers must be between 1 and 12")
        self.regions_only = regions_only
        self.workers = threading.BoundedSemaphore(workers)
        self.readers = threading.BoundedSemaphore(2)
        self.library = Library(store)
        self.token = secrets.token_urlsafe(32)
        self._shell_gate = threading.Lock()
        self._regions_page = None
        self._atlas_page = None
        if regions_only:
            # Validate exactly the opening we intend to serve. Prime the
            # bounded root before advertising readiness. Each actual request
            # still rechecks the source under the workspace mutex.
            self.library.task({"action": "region"})
            self.regions_page()
        else:
            shell = render("shell").replace("</body>", native("time", b"").decode() + "</body>")
            self.page = self._session(shell)
        super().__init__(("127.0.0.1", port), Handler)
        self.host = f"127.0.0.1:{self.server_port}"

    def _session(self, shell):
        mode = "regions-only" if self.regions_only else "workbench"
        metadata = (f'<meta name="lattice-session" content="{self.token}">'
                    f'<meta name="lattice-mode" content="{mode}">')
        # The no-store policy also affects external SVG use elements.
        # Embed the trusted, fixed symbol sheet once and namespace its
        # IDs. No workspace strings or dynamic HTML enter this block.
        icons = (ASSETS / "icons.svg").read_text(encoding="utf-8")
        icons = icons.replace('<symbol id="', '<symbol id="region-glyph-')
        shell = shell.replace('<body>', '<body><div hidden aria-hidden="true">' + icons + '</div>', 1)
        return shell.replace("<head>", "<head>" + metadata, 1).encode()

    def regions_page(self):
        with self._shell_gate:
            if self._regions_page is None:
                shell = native("regions", b"").decode()
                self._regions_page = self._session(shell)
            return self._regions_page

    def process_request(self, request, client_address):
        # Bound threads before creation. Leave the accept loop free to stop.
        if not self.workers.acquire(timeout=.10):
            try:
                request.sendall(b"HTTP/1.0 503 Service Unavailable\r\nConnection: close\r\n"
                                b"Content-Type: application/json\r\nContent-Length: 2\r\n\r\n{}")
            except OSError:
                pass
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.workers.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.workers.release()


class Handler(BaseHTTPRequestHandler):
    server: Local
    server_version = "Lattice"
    sys_version = ""
    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def reply(self, data, kind="application/json", status=200):
        self.send_response(status)
        self.send_header("Content-Type", kind + ("; charset=utf-8" if kind.startswith("text/") else ""))
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                         "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'; connect-src 'self'")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        if self.headers.get_all("Host") != [self.server.host]:
            return self.reply(b"{}", status=403)
        path = self.path.partition("?")[0]
        if self.server.regions_only:
            if path == "/":
                path = "/regions"
            if path not in ("/regions", "/regions.js", "/regions.css", "/captions.js",
                            "/icons.svg", "/mark.svg", "/inter.woff2", "/plex.woff2"):
                return self.reply(b"{}", status=404)
        if path == "/":
            return self.reply(self.server.page, "text/html")
        if path == "/atlas":
            try:
                with self.server._shell_gate:
                    if self.server._atlas_page is None:
                        self.server._atlas_page = self.server._session(native("atlas", b"").decode())
                    page = self.server._atlas_page
                return self.reply(page, "text/html")
            except (OSError, RuntimeError, UnicodeError):
                return self.reply(b'{"message":"Rebuild the Atlas shell with make ui."}', status=500)
        if path == "/regions":
            try:
                return self.reply(self.server.regions_page(), "text/html")
            except (OSError, RuntimeError, UnicodeError):
                return self.reply(b'{"message":"Rebuild the Regions shell with make ui."}', status=500)
        if path.startswith("/") and path[1:] in FILES:
            return self.reply((ASSETS / path[1:]).read_bytes(), MIME[path.split(".")[-1]])
        return self.reply(b"{}", status=404)

    def read_json(self, size, limit):
        data = self.rfile.read(size)
        require(len(data) == size, "Incomplete request body")
        return loads(data, limit)

    def do_POST(self):
        s = self.server
        token = self.headers.get("X-Lattice", "")
        if (self.headers.get_all("Host") != [s.host] or self.headers.get_all("Origin") != ["http://" + s.host]
            or len(self.headers.get_all("X-Lattice", [])) != 1 or not token.isascii()
            or not secrets.compare_digest(token, s.token) or len(self.headers.get_all("Content-Type", [])) != 1
            or self.headers.get_content_type() != "application/json"
            or self.path not in ("/api", "/import/sqlite", "/import/document", "/report", "/check-packet")):
            return self.reply(b'{"message":"Session expired. Reload this tab."}', status=403)
        restricted = getattr(s, "regions_only", False)
        if restricted and self.path != "/api":
            return self.reply(b'{"message":"Regions only"}', status=403)
        try:
            lengths = self.headers.get_all("Content-Length", [])
            require(len(lengths) == 1 and "Transfer-Encoding" not in self.headers, "Invalid request framing")
            raw = lengths[0]
            from .handoff import check_packet, MAX_PACKET
            limit = MAX_PACKET if self.path in ("/report", "/check-packet") else MAX_BYTES
            if restricted:
                limit = 8192
            require(raw.isascii() and raw.isdigit() and len(raw) <= 9 and int(raw) <= limit, "Invalid or oversized body")
            if self.path in ("/report", "/check-packet"):
                if not s.readers.acquire(blocking=False):
                    return self.reply(b'{"message":"Two packet requests are in progress. Try again."}', status=503)
                try:
                    body = self.read_json(int(raw), limit)
                    if self.path == "/report":
                        from .report import report
                        return self.reply(report(body), "application/octet-stream")
                    return self.reply(encoded(check_packet(body)))
                finally:
                    s.readers.release()
            body = self.read_json(int(raw), limit)
            if restricted:
                allowed = (type(body) is dict and body.get("space", "main") == "main"
                           and (body.get("action") == "region" or
                                (body.get("action") == "timeDetail" and body.get("regionExcerpt") is True)))
                if not allowed:
                    return self.reply(b'{"message":"Regions only"}', status=403)
            if self.path.startswith("/import/"):
                data = s.library.create(validate(body), self.path.rsplit("/", 1)[-1])
            elif type(body) is dict and body.get("action") == "field":
                return self.reply(s.library.task(body, field_wire=True))
            else:
                data = s.library.task(body)
            # Serialize once on the host so 1.0 and -0.0 survive copying
            # a packet out of the integrated console.
            if self.path == "/api" and body.get("action") == "command":
                compact = encoded(data)
                self.reply(compact if len(compact) > 65_536 else
                           json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True,
                                      allow_nan=False).encode())
            else:
                self.reply(encoded(data))
        except Fault as exc:
            self.reply(encoded(exc.detail()), status=409 if exc.code == "conflict" else 400)
        except (sqlite3.Error, OSError, RuntimeError, TimeoutError) as exc:
            self.reply(encoded({"message": f"{exc}. Reload and verify before retrying."}), status=500)
        except Exception:
            # A failure can occur after publication. Never imply rollback.
            self.reply(b'{"message":"Request failed. Reload and verify before retrying."}', status=500)


def serve(store, port, auto_open, *, workers=12, regions_only=False, announce=False):
    require(0 <= port <= 65535, "Invalid port")
    require(1 <= workers <= 12, "Workers must be between 1 and 12")
    if regions_only:
        require(store.path.is_file(), "Choose an existing workspace", "path", "missing")
    elif not store.path.exists():
        store.init(sample("first-light"))
    stopping = False

    def stop(signum, frame):
        # A signal can arrive while the accept loop owns the semaphore.
        # Avoid raising or acquiring locks from the handler.
        nonlocal stopping
        stopping = True

    previous = {}
    try:
        if threading.current_thread() is threading.main_thread():
            for sig in (signal.SIGINT, signal.SIGTERM):
                previous[sig] = signal.signal(sig, stop)
        with Local(store, port, workers=workers, regions_only=regions_only) as server:
            mode = "regions-only" if regions_only else "workbench"
            url = "http://" + server.host + ("/regions" if regions_only else "/")
            if announce:
                print(json.dumps(dict(version=VERSION, url=url, mode=mode, workers=workers)), flush=True)
            else:
                print(f"Lattice   {url}\n{store.path}\n{mode} · {workers} workers · Ctrl+C to stop", flush=True)
            if auto_open:
                webbrowser.open(url)
            server.timeout = .2
            while not stopping:
                server.handle_request()
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)
