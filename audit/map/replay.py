"""Replay against a built archive with LATTICE_ROOT=/absolute/path python3 -B map-audit/replay.py -v."""

from contextlib import contextmanager
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from playwright.sync_api import expect, sync_playwright


ROOT = Path(os.environ.get("LATTICE_ROOT", Path(__file__).resolve().parents[2])).resolve()
MAP = "figure.exact-map"
BOUNDARY = "Exact cited revisions. Untrusted record text. Parent history and unrelated branches excluded."


def wire(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def row(key, v=1, title=None):
    return dict(id=key, version=v, parent=v-1 or None, kind="Observation", role="Active",
                title=title or key.title(), author="Alex", created="2026-12-20T00:00:00Z",
                facts={}, components=[], body="", payload=None, links=[], rules=dict(use=[], avoid=[]))


def cite(source, target, relation="uses", forward=False):
    source["links"].append(dict(to=target["id"], version=target["version"],
                                type=relation, propagate=forward))


def packet(rows, warnings=(), guidance=()):
    obj = dict(format="lattice/packet/v1", generation=8, workspace="Harbour", lock=None,
               output=rows[0], inputs=rows[1:], warnings=list(warnings), guidance=list(guidance),
               boundary=BOUNDARY)
    return dict(obj, sha256=sha256(wire(obj)).hexdigest())


def chart():
    # Order of citations differs from packet order. Two inputs have identical
    # titles and IDs. A shared datum has both forwarding and blocked citations.
    title = 'Level "A" & <B> 🌊'
    root = row("chart", title='Chart"><img src=x><script>0</script>')
    old, new = row("tide", 1, title), row("tide", 12, title)
    wind, datum, site = row("wind", title="W"*160), row("datum"), row("site")
    datum.update(kind="Protocol", rules=dict(use=["Keep units"], avoid=[]))
    cite(root, new, "compares", True)
    cite(root, old, "archive")
    cite(root, old, "reads <gauge>", True)
    cite(root, wind)
    cite(old, datum)
    cite(old, site)
    cite(new, datum, forward=True)
    cite(wind, site)
    warning = dict(id="tide", version=1, head=12, noCanon=False)
    guide = dict(depth=2, id="datum", version=1, title="Datum", rules=datum["rules"])
    return packet([root, old, new, wind, datum, site], [warning], [guide])


def layers(*widths, pairs=None, control=None):
    rows, extras, previous = [row("p00")], [], [0]
    for width in widths:
        level = range(len(rows), len(rows) + width)
        for i, index in enumerate(level):
            rows.append(row(f"p{index:02}"))
            parent = previous[i % len(previous)]
            cite(rows[parent], rows[index])
            extras.extend((a, index) for a in previous if a != parent)
        previous = level
    if pairs:
        # One spanning tree plus extra joins and one extra type on an existing
        # pair. Exactly 60 pairs therefore means 61 table rows.
        for a, b in extras[:pairs - len(rows) + 1]:
            cite(rows[a], rows[b])
        cite(rows[0], rows[1], "also compares", True)
    if control == "cycle":
        cite(rows[-1], rows[0])
    if control == "side":
        cite(rows[1], rows[2])
    return packet(rows)


# Use physical endpoints in viewport coordinates. Metadata alone could describe
# a correct graph while the lines connect different versions on screen.
GEOMETRY = """figure => {
    const boxes = new Map([...figure.querySelectorAll('a')].map(a =>
        [a.hash.slice(2), a.getBoundingClientRect()]));
    for (const [i, a] of boxes) for (const [j, b] of boxes)
        if (i !== j && a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom)
            return 'overlap ' + i + ' and ' + j;
    for (const path of figure.querySelectorAll('svg path[data-from]')) {
        const {from, to} = path.dataset, length = path.getTotalLength();
        if (!(length > 0 && path.checkVisibility({opacityProperty:true, visibilityProperty:true})))
            return 'invisible path ' + from + ' to ' + to;
        for (const [id, s] of [[from, 0], [to, length]]) {
            const p = path.getPointAtLength(s).matrixTransform(path.getScreenCTM());
            const gap = box => Math.hypot(Math.max(0, box.left-p.x, p.x-box.right),
                                          Math.max(0, box.top-p.y, p.y-box.bottom));
            const distance = gap(boxes.get(id));
            if (distance > 18 || [...boxes].some(([k, b]) => k !== id && gap(b) <= distance))
                return 'wrong endpoint ' + id + ' for ' + from + ' to ' + to + ' (gap ' + distance + ')';
        }
    }
    return null;
}"""


class ExactMap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch(executable_path=os.getenv("LATTICE_CHROMIUM", "/tmp/chromium"),
                                        args=["--disable-gpu", "--disable-dev-shm-usage"])
        cls.addClassCleanup(cls.browser.close)
        print("Python", sys.version.split()[0], "Playwright", version("playwright"),
              "Chromium", cls.browser.version, file=sys.stderr)

    @contextmanager
    def reader(self, obj, theme="light", width=320):
        with TemporaryDirectory() as directory:
            dest = Path(directory) / "evidence.html"
            cmd = [ROOT / "lattice", "--db", dest.with_suffix(".sqlite"), "report", "-", dest]
            result = subprocess.run(cmd, input=wire(obj), capture_output=True, timeout=30, cwd=ROOT,
                                    env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["bytes"], dest.stat().st_size)
            page = self.browser.new_page(java_script_enabled=False, color_scheme=theme, offline=True,
                                         viewport=dict(width=width, height=760))
            try:
                page.set_default_timeout(2000)
                requests = []
                page.on("request", lambda req: requests.append(req.url))
                page.goto(dest.as_uri())
                self.assertEqual(page.locator("script, iframe, link, embed, object, img, [src]").count(), 0)
                self.assertTrue(page.evaluate("""() => [...document.querySelectorAll('*')].every(el =>
                    [...el.attributes].every(a => !/^on/i.test(a.name) &&
                        (!a.name.endsWith('href') || a.value.startsWith('#'))))"""))
                self.assertEqual(page.evaluate("getComputedStyle(document.documentElement).colorScheme"), theme)
                self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), width)
                self.assertEqual(page.locator("footer code").text_content(), obj["sha256"])
                self.verify_tables(page, obj)
                yield page
                self.assertEqual(requests, [dest.as_uri()])
            finally:
                page.context.close()

    def verify_tables(self, page, obj):
        rows = [obj["output"], *obj["inputs"]]
        indexes = {(r["id"], r["version"]): i for i, r in enumerate(rows)}
        expected = []
        for i, r in enumerate(rows):
            links = [[e["type"], f'{e["to"]} · v{e["version"]}', "Yes" if e["propagate"] else "No",
                      "#r" + str(indexes[e["to"], e["version"]])] for e in r["links"]]
            expected.append([f"r{i}", r["title"], f'{r["id"]} · v{r["version"]}', links])
        actual = page.locator("article").evaluate_all("""articles => articles.map(a => [
            a.id, a.querySelector('h3').textContent, a.querySelector('.by code').textContent,
            [...a.querySelectorAll('tbody tr')].map(tr => [
                ...[...tr.cells].map(cell => cell.textContent), tr.querySelector('a').hash])])""")
        self.assertEqual(actual, expected)

    def verify_map(self, page, obj, pairs):
        fig = page.locator(MAP)
        self.assertEqual(fig.count(), 1, "Expected one exact map")
        self.assertTrue(fig.is_visible())
        self.assertEqual(page.evaluate("""() => [...document.querySelectorAll('*')].filter(el =>
            el.scrollWidth > el.clientWidth + 1 && ['auto','scroll'].includes(getComputedStyle(el).overflowX)
        ).map(el => !!el.closest('figure.exact-map'))"""), [True])
        links = fig.locator("a")
        rows = [obj["output"], *obj["inputs"]]
        self.assertEqual(links.count(), len(rows))
        for i, r in enumerate(rows):
            a = fig.locator(f'a[href="#r{i}"]')
            self.assertTrue(a.is_visible())
            label = rf'\bv{r["version"]}\b'
            self.assertRegex(a.inner_text(), label)
            identity = re.compile(rf'(?=.*\b{re.escape(r["id"])}\b)(?=.*{label})')
            expect(a).to_have_accessible_name(identity, timeout=500)
        paths = fig.locator("svg path[data-from], svg path[data-to]")
        actual = paths.evaluate_all("ps => ps.map(p => [p.dataset.from, p.dataset.to])")
        self.assertCountEqual(actual, [[str(a), str(b)] for a, b in pairs])
        self.assertIsNone(fig.evaluate(GEOMETRY))

    def test_revisions(self):
        obj = chart()
        pairs = [(0, 1), (0, 2), (0, 3), (1, 4), (1, 5), (2, 4), (3, 5)]
        for theme in ("dark", "light"):
            with self.subTest(theme=theme), self.reader(obj, theme) as page:
                self.verify_map(page, obj, pairs)
                self.assertEqual(page.locator("aside a").get_attribute("href"), "#r1")
                self.assertEqual(page.locator("section a").get_attribute("href"), "#r4")
                page.set_viewport_size(dict(width=1440, height=900))
                self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), 1440)
                self.assertIsNone(page.locator(MAP).evaluate(GEOMETRY))
                # Mask one route at a time. Crop at its midpoint so that changes
                # in antialiasing near adjacent circles cannot count as ink.
                for a, b in pairs:
                    path = f'{MAP} path[data-from="{a}"][data-to="{b}"]'
                    clip = page.locator(path).evaluate("""p => {
                        p.scrollIntoView({block:'center', inline:'center'});
                        const m = p.getPointAtLength(p.getTotalLength()/2).matrixTransform(p.getScreenCTM());
                        return {x:Math.round(m.x)-14,y:Math.round(m.y)-14,width:28,height:28};
                    }""")
                    before = page.screenshot(clip=clip)
                    masked = page.screenshot(clip=clip, style=path + "{visibility:hidden !important}")
                    self.assertTrue(before != masked, f"Route {a} to {b} paints no distinct pixels")
                    self.assertTrue(before == page.screenshot(clip=clip), "Unstable paint comparison")
                # Falsification control. Swap the curves to v1 and v12 in memory
                # while retaining both correct metadata pairs and table rows.
                page.locator(MAP).evaluate("""f => {
                    const [a, b] = [1, 2].map(i => f.querySelector('path[data-to="' + i + '"]'));
                    const saved = a.getAttribute('d');
                    a.setAttribute('d', b.getAttribute('d'));
                    b.setAttribute('d', saved);
                }""")
                self.assertRegex(page.locator(MAP).evaluate(GEOMETRY) or "", "wrong endpoint")

    def test_limits(self):
        for count in (60, 61):
            obj = layers(5, 5, 5, 5, 5, pairs=count)
            with self.subTest(pairs=count), self.reader(obj) as page:
                self.assertEqual(page.locator("article tbody tr").count(), count + 1)
                if count == 61:
                    self.fallback(page)
                    continue
                pairs = {(i, int(e["to"][1:])) for i, row in enumerate([obj["output"], *obj["inputs"]])
                         for e in row["links"]}
                self.assertEqual(len(pairs), count)
                self.verify_map(page, obj, pairs)
                self.keyboard(page, 26)

    def test_minimum(self):
        a, b = row("report"), row("x"*64, 24999, "X"*160)
        cite(a, b)
        obj = packet([a, b])
        with self.reader(obj) as page:
            self.verify_map(page, obj, [(0, 1)])

    def fallback(self, page):
        self.assertEqual(page.locator(MAP + ", svg path[data-from]").count(), 0)
        self.assertTrue(re.search(r"(?i)\bmap\b", page.locator("main").inner_text()), "No map notice")

    def test_fallbacks(self):
        cases = dict(singleton=layers(), cycle=layers(2, 1, control="cycle"),
                     side=layers(2, 1, control="side"), wide=layers(6), deep=layers(1, 1, 1, 1, 1, 1))
        for name, obj in cases.items():
            with self.subTest(shape=name), self.reader(obj) as page:
                self.fallback(page)

    def test_navigation(self):
        for width in (320, 390, 568):
            with self.subTest(width=width), self.reader(chart(), "dark", width) as page:
                self.keyboard(page, 6)

    def keyboard(self, page, n):
        self.assertEqual(page.locator(MAP + " a").count(), n)
        seen = []
        for _ in range(page.locator("a, summary, [tabindex]").count() + 1):
            page.keyboard.press("Tab")
            focus = page.locator(MAP + " a:focus-visible")
            if not focus.count():
                continue
            anchor = focus.get_attribute("href")
            seen.append(anchor)
            self.assertTrue(focus.evaluate("""a => {
                const r = a.getBoundingClientRect(), style = getComputedStyle(a);
                const fig = a.closest('figure').getBoundingClientRect();
                return parseFloat(style.outlineWidth) > 0 && r.left >= fig.left-1 && r.right <= fig.right+1 &&
                       r.top >= -1 && r.bottom <= innerHeight+1 &&
                       a.contains(document.elementFromPoint(r.x+r.width/2, r.y+r.height/2));
            }"""), f"{anchor} did not scroll into view with a visible focus ring")
            if len(seen) == n:
                break
        self.assertCountEqual(seen, [f"#r{i}" for i in range(n)])
        page.keyboard.press("Enter")
        self.assertEqual(page.locator("article:target").get_attribute("id"), seen[-1][1:])


if __name__ == "__main__":
    unittest.main()
