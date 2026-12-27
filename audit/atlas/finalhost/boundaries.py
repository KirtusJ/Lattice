"""Compare Atlas, exchange, stdio and loopback over disposable JSON and SQL stores.

Run from a built Lattice checkout. No user database is opened.
"""
from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from hashlib import sha256
from html.parser import HTMLParser
from http.client import HTTPConnection
import json
from pathlib import Path
from shlex import quote
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

sys.path.insert(0, str(Path.cwd()))
from core.document import blank
from core.storage import Store
from core.web import Local
from core.workspace import apply

LOCK = "February + 20% 😌 (a/b?c=d#z) & b"
BODY = "Ø🌑" * 400
HISTORY = ("packet", "trace", "guidance", "show", "versions")


def canon(obj):
    return json.dumps(obj, separators=(",", ":"), sort_keys=True, ensure_ascii=False).encode()


def sha(doc):
    return sha256(canon(doc)).hexdigest()


def metric(x):
    return dict(type="lattice/metric/v1", space="physical", unit="m", frame="World · 4",
                xyz=[x, -0.0, 2.0], radius=None, priority=31, measure="N/A", source="BENCH PUBLIC")


def model(title, other="OMIT_NEW"):
    changes = [
        dict(op="create", id="side", title="OMIT_SIDE", body="OMIT_SIDE_BODY"),
        dict(op="create", id="x", title=title, body=BODY + "OMIT_AFTER", author="OMIT_AUTHOR",
             facts=dict(private="OMIT_SECRET", ra_deg="OMIT_LONG" * 25, dec_deg=dict(nested="OMIT_NESTED"),
                        distance_kpc=1.25, distance_ref="KEEP_DIST", size_ref=True, list="KEEP_LIST"),
             payload=dict(text="OMIT_PAYLOAD"), components=[metric(1), dict(type="OMIT_OTHER")],
             links=[dict(to="side", type="OMIT_LINK")]),
        dict(op="lock", name=LOCK),
        dict(op="revise", id="x", body="Now", title="OMIT_LIVE", components=[metric(2)]),
        dict(op="canon", id="side", chosen=False),
        dict(op="create", id="added", title=other, components=[metric(3)]),
        dict(op="rename", name="CURRENT_NAME")
    ]
    return apply(blank("Previous"), changes, 0, clock=lambda: "2026-12-24T00:00:00Z")[0]


@contextmanager
def host(store, restricted=False):
    with Local(store, 0, regions_only=restricted) as srv:
        worker = Thread(target=srv.serve_forever, args=(.03,))
        worker.start()

        def request(data=None, path="/api", status=200):
            c = HTTPConnection(srv.host, timeout=15)
            try:
                method = "GET" if data is None else "POST"
                headers = {"Content-Type": "application/json", "Origin": "http://" + srv.host,
                           "X-Lattice": srv.token}
                c.request(method, path, None if data is None else canon(data), headers=headers)
                response = c.getresponse()
                raw = response.read()
                assert response.status == status, (response.status, path, raw[:200])
                return raw
            finally:
                c.close()

        try:
            yield srv, request
        finally:
            srv.shutdown()
            worker.join(5)
            assert not worker.is_alive()


class Embedded(HTMLParser):
    def __init__(self):
        super().__init__()
        self.resources = []
        self.data = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("name") == "atlas-packet":
            self.data.append(b64decode(a["content"], validate=True))
        if "href" in a or "src" in a:
            self.resources.append((tag, a))


def message(identifier, method, **params):
    row = dict(jsonrpc="2.0", method=method, params=params)
    if identifier is not None:
        row["id"] = identifier
    return canon(row) + b"\n"


def compare_mcp(cli):
    reference = {q: cli(q, "x", "--lock", LOCK).rstrip(b"\n") for q in HISTORY}
    packet = json.loads(reference["packet"])
    assert packet["output"]["payload"]["text"] == "OMIT_PAYLOAD"
    assert packet["inputs"][0]["id"] == "side" and not packet["warnings"]
    cli("check-packet", "-", "--against", data=reference["packet"])
    for version in ("2025-06-18", "2025-11-25"):
        data = message(0, "initialize", protocolVersion=version,
                       clientInfo=dict(name="Trial", version="1"), capabilities={})
        data += message(None, "notifications/initialized")
        for i, q in enumerate(HISTORY, 1):
            data += message(i, "tools/call", name="lattice_" + q, arguments=dict(id="x", lock=LOCK))
        output = cli("mcp", data=data).rstrip(b"\n").split(b"\n")
        assert json.loads(output[0])["result"]["protocolVersion"] == version
        for answer, q in zip(output[1:], HISTORY, strict=True):
            result = json.loads(answer)["result"]
            assert not result["isError"]
            payload = result["structuredContent"]
            assert payload["generation"] == 1 and canon(payload["value"]) == reference[q]
            assert result["content"][0]["text"].encode() == canon(payload)
    return reference["packet"]


def check_html(cli, stored, digest, dest):
    locked = cli("atlas", "--lock", LOCK).rstrip(b"\n")
    live = cli("atlas").rstrip(b"\n")
    assert b"READ_LOCK_ONLY" not in live and b"OMIT_" not in locked
    parsed = json.loads(locked)
    assert parsed["name"] == "CURRENT_NAME" and parsed["snapshot"] == digest
    assert parsed["omitted"] == 1 and parsed["lock"] == LOCK
    point, = parsed["points"]
    assert point["title"] == "READ_LOCK_ONLY" and point["body"] == BODY and point["clipped"]
    assert point["info"] == dict(list="KEEP_LIST", distance_kpc=1.25, distance_ref="KEEP_DIST")
    assert (point["version"], point["risk"]) == (1, 0) and b"[1,-0.0,2.0]" in locked
    points = {r["id"]: r for r in json.loads(live)["points"]}
    assert points["x"]["risk"] == 1 and points["x"]["version"] == 2 and len(points) == 2
    receipt = json.loads(cli("atlas", "--lock", LOCK, "--output", dest))
    assert receipt["points"] == 1 and receipt["snapshot"] == digest
    html = dest.read_bytes()
    reader = Embedded()
    reader.feed(html.decode())
    reader.close()
    assert reader.data == [locked] and not reader.resources
    assert b"OMIT_" not in html and str(stored).encode() not in html
    assert b"lattice-session" not in html.split(b"<script>")[0]
    for path in [Path("LICENSE"), *Path("frontend/assets").glob("LICENSE-*")]:
        assert path.read_text(encoding="utf8").encode() in html
    assert json.loads(cli("atlas", "--output", dest, status=3))["code"] == "conflict"
    assert dest.read_bytes() == html
    assert json.loads(cli("atlas", "--lock", "none", status=2))["code"] == "missing"
    return locked, live


def trial(folder, ext):
    stored = folder / ("Ocean · " + ext + "." + ext)
    doc = model("READ_LOCK_ONLY")
    store = Store(stored)
    store.init(doc)
    digest = sha(doc)

    def cli(*args, data=None, status=0):
        result = subprocess.run(["./lattice", "--db", stored, *args], input=data,
                                capture_output=True, timeout=30)
        assert result.returncode == status, (args, result.returncode, result.stderr[:180])
        return result.stdout if not status else result.stderr

    def replace(doc):
        # All connections closed. Inject a new file between requests.
        swap = folder / ("Other." + ext)
        Store(swap).init(doc)
        swap.replace(stored)

    locked, live = check_html(cli, stored, digest, folder / ("Portable " + ext + " 🌑.html"))
    print(ext, "Atlas v1 / risk 0 vs live v2 / risk 1, 800 Unicode characters, 3 named facts,",
          "excluded markers absent, notices present, overwrite refused")
    packet = compare_mcp(cli)
    print(ext, "2 MCP protocols × 5 locked queries matched CLI. Packet retained full payload and pinned input.")
    get = dict(action="atlas", snapshot=digest)
    with host(store, True) as (_, request):
        for path in ("/atlas", "/atlas.css", "/atlas.js"):
            request(None, path, 404)
        request(get, status=403)
    with host(store) as (_, request):
        assert request(get) == live and request(get | dict(lock=LOCK)) == locked
        new = json.loads(request(model("OtherOpening"), "/import/document"))["key"]
        request(get | dict(space=new), status=409)
        for extra in (dict(lock=0), dict(lock={}), dict(lock="unknown"), dict(lock=False), dict(extra=True)):
            request(get | extra, status=400)
        request(get | dict(snapshot=None), status=409)
        request(dict(action="atlas"), status=400)

        def alternate(i):
            if i % 3 == 1:
                return request(get) == live
            if i % 3 == 2:
                return request(get | dict(lock=LOCK)) == locked
            raw = request(dict(action="command", text="packet x --lock " + quote(LOCK)))
            return canon(json.loads(raw)) == packet

        with ThreadPoolExecutor(max_workers=4) as pool:
            assert all(pool.map(alternate, range(30)))
        assert cli("export") == canon(doc)
        reads = [
            dict(action="atlas"), dict(action="region"), dict(action="timeIndex", expected=1),
            dict(action="panel", id="x"), dict(action="captions", expected=1, keys=[["x", 2]]),
            dict(action="editor", id="x"), dict(action="field", expected=1),
            dict(action="volume", expected=1, ids=["x", "side"]),
            dict(action="export"), dict(action="query", request=dict(query="show", id="x")),
        ]
        for read in reads:
            request(read | dict(snapshot=digest))
        changed = model("OTHER")
        replace(changed)
        for read in reads:
            request(read | dict(snapshot=digest), status=409)
            request(read | dict(snapshot=sha(changed)))
        request(dict(action="apply", snapshot=digest, expected=1,
                     changes=[dict(op="rename", name="UNINTENDED")]), status=409)
        fresh = request(get | dict(snapshot=sha(changed), lock=LOCK))
        assert fresh == cli("atlas", "--lock", LOCK).rstrip(b"\n")
        assert cli("export") == canon(changed)
        assert json.loads(cli("check-packet", "-", "--against", data=packet, status=3))["code"] == "conflict"
        print(ext, "Restricted assets withheld, 30 mixed reads matched, separate workspace refused,",
              "11 stale actions and changed packet refused after replacement.")
        changed = model("READ_LOCK_ONLY", other="Unrelated difference")
        replace(changed)
        request(get | dict(lock=LOCK), status=409)
        assert cli("packet", "x", "--lock", LOCK).rstrip(b"\n") == packet
        assert json.loads(cli("check-packet", "-", "--against", data=packet))["ok"]
        edit = dict(expected=1, changes=[dict(op="revise", id="x", body="Replace")])
        request(edit | dict(action="apply", snapshot=digest), status=409)
        assert json.loads(cli("apply", "-", data=canon(edit)))["generation"] == 2
        cli("check-packet", "-", "--against", data=packet, status=3)
        print(ext, "Unrelated replacement at g1. Snapshot guards refused. Matching packet and",
              "generation-only apply accepted. At g2 the previous packet failed.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    with TemporaryDirectory() as root:
        for extension in ("json", "sqlite"):
            trial(Path(root), extension)
