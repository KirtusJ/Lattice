"""Check the *ordered* screenshot occurrences in the public guides. No writes."""
from collections import defaultdict
from functools import lru_cache
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
# The only raw image allowed is the reviewed, theme-dependent masthead.
BANNER = """<picture>
  <source media="(prefers-color-scheme: dark)" srcset="brand/night.png">
  <source media="(prefers-color-scheme: light)" srcset="brand/day.png">
  <img width="100%" src="brand/day.png" alt="Lattice. Keep the work and its reasons together. A warm reference connects three planes of changing evidence.">
</picture>"""


def guides(root):
    pages = ["README.md", *sorted(p.relative_to(root).as_posix()
                                  for p in (root / "docs").rglob("*.md"))]
    if (root / "audit/workbench/README.md").is_file():
        pages.append("audit/workbench/README.md")
    return pages


def check_raw(page, node):
    """Never infer visibility inside arbitrary HTML, CSS or scripts."""
    if isinstance(node, list):
        for item in node:
            check_raw(page, item)
    elif isinstance(node, dict):
        if node.get("t") in {"RawBlock", "RawInline"}:
            kind, raw = node["c"]
            # GFM comments may not contain '--', begin with '>' or '->',
            # or end in a hyphen. Reject mixed HTML and malformed comments.
            if kind != "html" or not re.fullmatch(
                    r"<!--(?!>|->)(?:(?!--).)*-->\s*", raw.strip(), re.S):
                raise ValueError(f"{page}: unsupported raw markup {raw[:80]!r}")
        for item in node.values():
            check_raw(page, item)


def screenshot(page, src):
    url = urlsplit(src)
    if (not src or url.scheme or url.netloc or src.startswith("/") or
            re.search(r"[?#\\\x00-\x20]|%2f|%5c", src, re.I)):
        raise ValueError(f"{page}: unsupported image URL {src!r}")
    decoded = unquote(src, errors="strict")
    if ("//" in decoded or posixpath.basename(decoded) in {"", ".", ".."}):
        raise ValueError(f"{page}: ambiguous image path {src!r}")
    path = posixpath.normpath(posixpath.join(posixpath.dirname(page), decoded))
    if PurePosixPath(path).parent != PurePosixPath("docs/screens"):
        raise ValueError(f"{page}: image outside docs/screens {src!r}")
    return path


class Page(HTMLParser):
    def __init__(self, name):
        super().__init__()
        self.name = name
        self.images = []
        self.links = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if "id" in values:
            self.ids.add(values["id"])
        if tag == "a" and "href" in values:
            self.links.append(values["href"])
        if tag in {"embed", "audio", "video", "object", "iframe", "source", "picture"}:
            raise ValueError(f"{self.name}: unsupported image or media ({tag})")
        if tag == "img":
            alt = values.get("alt", "")
            if not alt.strip() or "\n" in alt:
                raise ValueError(f"{self.name}: missing or multiline image description")
            path = screenshot(self.name, values.get("src", ""))
            self.images.append(dict(page=self.name, path=path, alt=alt))


@lru_cache(maxsize=64)
def render(name, source, banner=False):
    """Parse GFM, check raw nodes, then read actual emitted img and a elements."""
    page = Page(name)
    ast = json.loads(subprocess.check_output(
        ["pandoc", "--sandbox", "--fail-if-warnings", "-f", "gfm", "-t", "json"],
        input=source, timeout=20))
    if banner:
        first = ast["blocks"].pop(0) if ast["blocks"] else {}
        if (first.get("t") != "RawBlock" or first["c"][0] != "html" or
                first["c"][1].strip() != BANNER):
            raise ValueError(f"{name}: missing or modified theme banner")
        page.links.extend(["brand/night.png", "brand/day.png"])
    check_raw(name, ast)
    html = subprocess.check_output(
        ["pandoc", "--fail-if-warnings", "-f", "json", "-t", "html", "--wrap=none", "--no-highlight"],
        input=json.dumps(ast).encode(), timeout=20)
    page.feed(html.decode())
    page.close()
    return page


def read(root, name):
    return render(name, (root / name).read_bytes(), name == "README.md")


def occurrences(root):
    return [dict(row) for name in guides(root) for row in read(root, name).images]


def captions(rows):
    by_image = defaultdict(list)
    for row in rows:
        by_image[PurePosixPath(row["path"]).name].append(row["page"] + " · " + row["alt"])
    return dict(sorted(by_image.items()))


def require(root, expected_rows):
    root = root.resolve()
    rows = occurrences(root)
    if len(rows) != len(expected_rows):
        raise ValueError(f"Screenshot count: expected {len(expected_rows)}, rendered {len(rows)}")
    for index, (actual, expected) in enumerate(zip(rows, expected_rows), 1):
        if actual != expected:
            raise ValueError(f"Screenshot {index}: expected {expected!r}, rendered {actual!r}")
    folder = root / "docs/screens"
    files = list(folder.iterdir())
    if (not rows or folder.resolve() != folder
            or any(f.is_symlink() or not f.is_file() for f in files)
            or {f.name for f in files} != set(captions(rows))):
        raise ValueError("Rendered screenshots and docs/screens differ")
    return rows


def check_links(root, names):
    root = root.resolve()
    local, anchors, external = 0, 0, set()
    for name in names:
        page = read(root, name)
        for dest in page.links:
            url = urlsplit(dest)
            if url.scheme in {"https", "http", "mailto"}:
                external.add(dest)
                continue
            base = root / name
            target = (base.parent / unquote(url.path) if url.path else base).resolve()
            if url.scheme or url.netloc or not target.is_relative_to(root) or not target.exists():
                raise ValueError(f"{name}: invalid local target {dest!r}")
            local += 1
            if url.fragment:
                other = target.relative_to(root).as_posix()
                if target.suffix != ".md" or unquote(url.fragment) not in read(root, other).ids:
                    raise ValueError(f"{name}: unknown fragment {dest!r}")
                anchors += 1
    print(len(names), "guides,", local, "local links and banner assets,", anchors,
          "anchors,", len(external), "external URLs skipped")


def current(root=ROOT):
    rows = require(root, json.loads((HERE / "expected.json").read_bytes()))
    check_links(root, guides(root))
    print(len(rows), "rendered captions for", len(captions(rows)), "screenshot files")


def redirect(root, *, replay=True, ledger=False):
    """Route old read-only commands without applying old receipts to a new build."""
    version = subprocess.check_output([root / "lattice", "--version"], cwd=root,
                                      text=True, timeout=20).strip().split()[-1]
    if version == "workbench":
        if not replay:
            raise SystemExit("Use a historical checkout for historical writers.")
        current(root)
        if ledger:
            subprocess.run([sys.executable, "-B", "audit/workbench/catalogue.py"], cwd=root, check=True)
        raise SystemExit(0)
    if version == "1.0.0-alpha.5":
        return
    note = "For the alpha.5 ledger replay use commit 66209d162ecd09458e5706e6e7d16e1e1da49858."
    if version != "1.0.0-alpha.6" or not replay:
        raise SystemExit(note)
    print(note, "Checking the alpha.6 rendered guide here.", flush=True)
    current(root)
    if ledger:
        sys.stdout.flush()
        subprocess.run([sys.executable, "-B", "audit/virgo/ledger/catalogue.py"], cwd=root, check=True)
    raise SystemExit(0)


if __name__ == "__main__":
    current()
