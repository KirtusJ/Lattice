"""Build an offline tour from the three bundled fixtures. No user workspace is opened."""
import base64
import gzip
from hashlib import sha256
from html import escape
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.document import encoded, require
from core.render import native, render
from core.sample import sample
from core.storage import Store
from core.placement import index as positions
from core.web import ASSETS, Workspace

HERE = Path(__file__).resolve().parent


def capture(name, days, selection, start):
    """Record real application replies. Precompute every frame offered by the tour."""
    with TemporaryDirectory() as d:
        store = Store(Path(d) / "fixture.json")
        store.init(sample(name))
        w = Workspace(store)
        doc = w.current()
        meta = {"name": doc["name"], "survey": name == "strata", "placements": positions(doc), "generation": doc["generation"],
                "locks": [{"name": b["name"], "created": b["created"]} for b in doc["locks"]]}
        def request(action, **args):
            return w.handle({"action": action, "expected": doc["generation"], **args})
        def frame(**params):
            return request("query", request={"query": "slice", **params})

        index = request("timeIndex")
        bundle = dict(meta=meta, key=selection, start=start, days=days, live=frame(),
                      index=index, field=request("field"),
                      tick={t: frame(tick=t) for t in range(1, days + 1)},
                      lock={b["name"]: frame(lock=b["name"]) for b in doc["locks"]},
                      detail={f"{k}@{v}": request("timeDetail", id=k, version=v)
                              for k, v, _ in index["edits"]})
        if len(doc["heads"]) <= 40:
            # TimeRoom takes the same connectivity walk as it does on loopback.
            # Give the walk the full mapping once so each ID keeps its point.
            ids = [n["id"] for n in bundle["live"]["nodes"]]
            bundle["local"] = dict(zip(ids, request("volume", ids=ids, trail=False), strict=True))
            bundle["step"] = [frame(step=i) for i in range(len(doc["revisions"]) + 1)]
        return bundle


def b64(data):
    return base64.b64encode(data).decode("ascii")


def script(module):
    """Scope the browser's original modules without an internet connection or bundler."""
    js = (ASSETS / (module + ".js")).read_text(encoding="utf-8")
    symbol = re.search(r"^export class (\w+)", js, re.M)[1]
    body = re.sub(r"^import \{\w+\} from '[^']+'\n", "", js, flags=re.M)
    return "const %s=(()=>{\n%s\nreturn %s\n})()\n" % (symbol, body.replace("export class", "class"), symbol)


def build():
    captures = [capture("nine-knocks", 5, "jars", 3), capture("archipelago", 30, "moonwake", 15),
                capture("strata", 24, "arch-card", 24)]
    data = b64(gzip.compress(encoded(captures), compresslevel=8, mtime=0))
    styles = "\n".join((ASSETS / f).read_text(encoding="utf-8") for f in ("app.css", "volume.css"))
    for name in ("board", "editor"):
        styles = styles.replace(f"@import url('/{name}.css');", "")
    require("@import" not in styles, "Offline tour styles cannot import external assets")
    for font in ("inter.woff2", "plex.woff2"):
        styles = styles.replace("/"+font, "data:font/woff2;base64,"+b64((ASSETS / font).read_bytes()))
    shell = render("shell")
    mesh = shell[shell.index("<section id='map'"):].split("</section>")[0] + "</section>"
    room = native("time", b"").decode()
    icons = (ASSETS / "icons.svg").read_text(encoding="utf-8").replace('<svg ', '<svg aria-hidden="true" style="display:none" ')
    scripts = "".join(script(m) for m in ("captions", "orbit", "mesh", "detail", "field", "delta", "time"))
    driver = (HERE / "tour.js").read_text(encoding="utf-8")
    # Hash the final script text, including all newlines and inline icon IDs.
    body = f"\n'use strict'\n{scripts}\n{driver}\n".replace("#region-glyph-", "#")
    require("</script" not in body.lower(), "Check embedded tour scripts")
    credits = [ROOT / "LICENSE", *sorted(ASSETS.glob("LICENSE-*"))]
    notices = "\n\n".join(p.read_text(encoding="utf-8") for p in credits)
    parts = {"TITLE": "Lattice", "STYLE": styles, "MESH": mesh, "TIME": room,
             "ICONS": icons, "DATA": data, "CREDITS": escape(notices, quote=False),
             "SCRIPT": body, "HASH": b64(sha256(body.encode()).digest())}
    html = (HERE / "tour.html").read_text(encoding="utf-8")
    # Expand only template placeholders. Never interpret notices as template
    # syntax or rewrite a literal icon path inside a license.
    def substitute(match):
        key = match.group(1)
        value = parts[key]
        return value if key in ("CREDITS", "SCRIPT") else value.replace("#region-glyph-", "#")

    return re.sub(r"{{([A-Z]+)}}", substitute, html)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Run make all then python3 -B demo/build.py NEW_FILE.html")
    content = build()
    with open(sys.argv[1], "x", encoding="utf-8") as output:
        output.write(content)
