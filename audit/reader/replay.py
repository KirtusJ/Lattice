"""Read a Lattice packet via the command line, loopback app and offline HTML.

Run from a built checkout. LATTICE_ROOT can point at an older built archive.
All product interactions go through the public CLI, browser or generated reader.
"""
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from playwright.sync_api import expect, sync_playwright


ROOT = Path(os.getenv("LATTICE_ROOT", Path(__file__).resolve().parents[2])).resolve()
LIMIT = 2 * 1024 * 1024
STAMP = "2026-12-26T10:15:30.200Z"
LONG = "X" * 160
BASE = "Y" * 160
BOUNDARY = "Exact cited revisions. Untrusted record text. Parent history and unrelated branches excluded."


def wire(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def pin(key, forward=False, v=1, rel="uses"):
    return dict(to=key, version=v, type=rel, propagate=forward)


def snapshot(key, v=1, **fields):
    r = dict(id=key, version=v, parent=v-1 or None, title=key.title(), created=STAMP,
             kind="Observation", role="Active", author="Lee", body="", facts={},
             components=[], payload=None, links=[], rules=dict(use=[], avoid=[]))
    return {**r, **fields}


def workspace(records):
    return dict(format="lattice/v1", name="Margin study", generation=57, revisions=records,
                heads={r["id"]: r["version"] for r in records}, unsettled=[], locks=[])


def cycle():
    # A direct shortcut blocks forwarding. A longer path reaches the same
    # revision, then reaches Indirect on its final, non-forwarding edge.
    measures = [1, 1.0, -0.0, 5e-324, 9007199254740991, None, True]
    rules = dict(use=["Keep lines\nseparate", "Cite <units> & scale"], avoid=["Cite <units> & scale"])
    w = workspace([
        snapshot("camera", links=[pin("relay", True)]),
        snapshot("relay", links=[pin("camera", True, 2), pin("indirect")]),
        snapshot("relay", 2),
        snapshot("hidden", kind="Protocol", rules=dict(use=["Blocked rule"], avoid=[])),
        snapshot("direct", kind="Protocol", rules=rules, links=[pin("hidden", True)]),
        snapshot("direct", 2, kind="Protocol"),
        snapshot("indirect", kind="Protocol", rules=dict(use=[], avoid=["No rounding"])),
        snapshot("camera", 2, role="Catalyst", title="Tide <notes> & \"local\" " + "M"*130,
                 body="\nA <line> & 'marks' 🌊\n" + "m"*7000, author="López & Li",
                 facts={"scale μm": measures}, components=[{"field": "east"}, {"field": "west"}],
                 payload={"readings": measures, "label": "<b>float</b>"},
                 links=[pin("camera", True), pin("relay"), pin("direct", rel="Cites <rule>"),
                        pin("camera", False, 2, "reference")]),
        snapshot("unrelated", body="EXCLUDED RECORD")
    ])
    w["name"] = LONG
    w["unsettled"] = ["direct", "indirect"]
    w["locks"] = [dict(name=BASE, created=STAMP, heads={"camera": 1, "relay": 2}, unsettled=[])]
    return w


def expected_cycle(doc, locked):
    # These are the *expected* five inputs in order, independent of Lattice.
    cam1, relay1, _, hidden, direct, _, indirect, root, _ = doc["revisions"]
    inputs = [cam1, direct, relay1, hidden, indirect]
    if locked:
        warnings = [(root, 1, False), (direct, None, False), (relay1, 2, False),
                    (hidden, None, False), (indirect, None, False)]
    else:
        warnings = [(cam1, 2, False), (direct, 2, True), (relay1, 2, False), (indirect, 1, True)]
    guidance = [dict(depth=depth, **{k: row[k] for k in ("id", "title", "version", "rules")})
                for depth, row in [(1, direct), (3, indirect)]]
    p = dict(format="lattice/packet/v1", workspace=LONG, generation=57, lock=BASE if locked else None,
             output=root, inputs=inputs, guidance=guidance, boundary=BOUNDARY,
             warnings=[dict(id=r["id"], version=r["version"], head=h, noCanon=u)
                       for r, h, u in warnings])
    return dict(p, sha256=sha256(wire(p)).hexdigest())


def chain(n):
    return workspace([snapshot(f"r{i}", links=[pin(f"r{(i+1)%n}")]) for i in range(n)])


def many_links(n):
    return workspace([snapshot("r0", links=[pin("r0", rel=f"measure {i}") for i in range(n)])])


class Reader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch(executable_path=os.getenv("LATTICE_CHROMIUM"),
                                        args=["--disable-gpu", "--disable-dev-shm-usage"])
        cls.addClassCleanup(cls.browser.close)
        print("Python", sys.version.split()[0], "Playwright", version("playwright"),
              "Chromium", cls.browser.version, file=sys.stderr)

    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.folder = Path(scratch.name)
        self.db = self.folder / "source.sqlite"

    def cli(self, *args, data=None, status=0):
        p = subprocess.run([ROOT / "lattice", "--db", self.db, *args], input=data, cwd=ROOT,
                           capture_output=True, timeout=30)
        self.assertEqual(p.returncode, status, (args, p.stderr[:400], p.stdout[:160]))
        self.assertEqual(p.stdout if status else p.stderr, b"")
        return p.stderr if status else p.stdout

    def install(self, doc):
        self.cli("import", "-", data=wire(doc))
        self.assertEqual(self.cli("export"), wire(doc))

    def packet(self, key="r0", *opts):
        raw = self.cli("packet", key, "--budget", "67108864", *opts)
        self.assertTrue(raw.endswith(b"\n"))
        return raw[:-1]

    def html(self, packet, name="read.html"):
        dest = self.folder / name
        result = json.loads(self.cli("report", "-", dest, data=packet))
        self.assertEqual(result["bytes"], dest.stat().st_size)
        return dest

    def open_app(self, width=1440, height=900):
        cmd = [ROOT / "lattice", "--db", self.db, "serve", "--port", "0"]
        srv = subprocess.Popen(cmd, cwd=ROOT, text=True, stdout=subprocess.PIPE)

        def stop():
            srv.terminate()
            try:
                srv.wait(5)
            except subprocess.TimeoutExpired:
                srv.kill()
                srv.wait()
            srv.stdout.close()

        self.addCleanup(stop)
        url = srv.stdout.readline().split()[-1]
        self.assertRegex(url, r"^http://127\.0\.0\.1:\d+/$")
        p = self.browser.new_page(viewport=dict(width=width, height=height), reduced_motion="reduce",
                                  permissions=["clipboard-write", "clipboard-read"])
        errors = []
        self.addCleanup(self.assertEqual, errors, [])
        self.addCleanup(p.context.close)
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on("response", lambda r: errors.append(r.status) if r.status >= 500 else None)
        p.set_default_timeout(7000)
        p.goto(url)
        expect(p.locator("#boot")).to_be_hidden()
        if width <= 800:
            p.keyboard.press("i")
        expect(p.locator(".tabs")).to_be_visible()
        return p

    def download(self, p, action, name):
        with p.expect_download() as event:
            p.locator(f'#modal [data-do={action}]').click()
        self.assertEqual(event.value.suggested_filename, name)
        return event.value.path().read_bytes()

    def upload(self, p, data, error=False):
        p.locator("header [data-a=workspace]").click()
        p.locator("#modal [data-do=check]").click()
        p.locator("#modal input[name=file]").set_input_files(
            dict(name="evidence.json", mimeType="application/json", buffer=data))
        p.locator("#modal .primary").click()
        if error:
            expect(p.locator("#error")).to_be_visible()
        else:
            expect(p.locator("pre.receipt")).to_be_visible()

    def test_cli_identity(self):
        for suffix in (".json", ".sqlite"):
            doc = cycle()
            self.db = self.folder / ("work" + suffix)
            self.install(doc)
            for locked in (True, False):
                with self.subTest(store=suffix, locked=locked):
                    want = expected_cycle(doc, locked)
                    opts = ["--version", "2"] + (["--lock", BASE] if locked else [])
                    raw = self.packet("camera", *opts)
                    self.assertEqual(raw, wire(want))
                    checked = json.loads(self.cli("check-packet", "-", "--sha256", want["sha256"],
                                                  "--against", data=raw))
                    self.assertTrue(checked["ok"] and checked["receiptMatched"])
                    self.assertEqual([checked[k] for k in ["inputs", "links", "maxDepth", "protocols", "bytes"]],
                                     [5, 8, 2, 2, len(raw)])
                    bad = json.loads(self.cli("packet", "camera", *opts, "--budget", str(len(raw)-1),
                                              status=2))
                    self.assertEqual(bad["code"], "too_large")
                    self.assertIn(str(len(raw)), bad["message"])
                    dest = self.html(raw, f"{suffix[1:]}-{locked}.html")
                    saved = dest.read_bytes()
                    self.cli("report", "-", dest, data=raw, status=3)
                    self.assertEqual(dest.read_bytes(), saved)
                    damaged = raw.replace(b"No rounding", b"Round to one")
                    absent = self.folder / "invalid.html"
                    self.cli("report", "-", absent, data=damaged, status=2)
                    self.assertFalse(absent.exists())
                    self.assertEqual(self.cli("export"), wire(doc))

    def test_tab_focus(self):
        p = self.open_app(320, 568)
        for tab in ("Versions", "Payload", "Details"):
            with self.subTest(tab=tab):
                control = p.get_by_role("button", name=tab, exact=True)
                control.focus()
                p.keyboard.press("Enter")
                expect(control).to_have_attribute("aria-pressed", "true")
                expect(control).to_be_focused(timeout=1000)

    def test_modal_focus(self):
        p = self.open_app(320, 568)
        more = p.get_by_role("button", name="More actions")
        more.focus()
        p.keyboard.press("Enter")
        p.locator("#modal [data-do=handoff]").focus()
        p.keyboard.press("Enter")
        dialog = p.get_by_role("dialog", name="Evidence handoff")
        expect(dialog).to_be_visible()
        expect(dialog.get_by_role("button", name="Close")).to_be_focused(timeout=1000)
        p.keyboard.press("Escape")
        expect(more).to_be_focused()

    def test_narrow_handoff(self):
        self.install(cycle())
        p = self.open_app(320, 568)
        p.locator('[data-tab="2"]').click()
        p.locator("[data-a=handoff]").click()
        dialog = p.get_by_role("dialog", name="Evidence handoff")
        expect(dialog).to_be_visible()
        for width, height in [(320, 568), (568, 320), (1440, 900)]:
            with self.subTest(width=width):
                p.set_viewport_size(dict(width=width, height=height))
                for item in (dialog, dialog.locator(".citations"), dialog.locator("pre.receipt")):
                    actual, visible = item.evaluate("e => [e.scrollWidth, e.clientWidth]")
                    self.assertLessEqual(actual, visible + 1)
        p.keyboard.press("Escape")
        expect(p.locator("[data-a=handoff]")).to_be_focused()

    def test_browser_exchange(self):
        doc = cycle()
        self.install(doc)
        p = self.open_app()
        for locked in (False, True):
            if locked:
                p.locator('[data-page="locks"]').click()
                p.locator('[data-lock="0"]').click()
                expect(p.locator(".phead .mono")).to_have_text("v1")
                p.locator('[data-tab="1"]').click()
                p.locator('[data-v="2"]').click()
                expect(p.locator(".phead .mono")).to_have_text("v2")
            p.locator('[data-tab="2"]').click()
            p.locator("[data-a=handoff]").click()
            expect(p.locator("#mtitle")).to_have_text("Evidence handoff")
            packet = expected_cycle(doc, locked)
            raw = wire(packet)
            expect(p.locator(".citation")).to_have_count(6)
            self.assertEqual(p.locator(".handoff-metrics strong").all_text_contents(),
                             ["5", "2", "2", "5" if locked else "4"])
            notices = p.locator(".citation .warn").all_text_contents()
            self.assertEqual(notices, ["Selected v1", "Outside baseline", "Selected v2",
                                       "Outside baseline", "Outside baseline"] if locked else
                             ["Selected v2", "No canon · selected v2", "Selected v2", "No canon · selected v1"])
            expect(p.locator("pre.receipt")).to_have_text(packet["sha256"])
            p.locator("[data-do=receipt]").click()
            expect(p.locator("#toast")).to_contain_text("Receipt copied")
            self.assertEqual(p.evaluate("navigator.clipboard.readText()"), packet["sha256"])
            self.assertEqual(self.download(p, "save", "camera-v2.packet.json"), raw)
            html = self.html(raw, f"html-{locked}.html").read_bytes()
            self.assertEqual(self.download(p, "html", "camera-v2.html"), html)
            p.keyboard.press("Escape")
            self.upload(p, json.dumps(packet, indent=1).encode())
            expect(p.locator("#modal [data-do=save]")).to_have_count(0)
            self.assertEqual(self.download(p, "html", "camera-v2.html"), html)
            p.keyboard.press("Escape")
            self.upload(p, raw.replace(b"No rounding", b"Round to one"), error=True)
            expect(p.locator("#error")).to_contain_text("checksum mismatch")
            expect(p.locator("#modal [data-do=html]")).to_have_count(0)
            p.keyboard.press("Escape")
            self.assertEqual(self.cli("export"), wire(doc))

    def test_reader_limits(self):
        # The ring keeps the last citation 499 hops from the origin even
        # though the last vertex cites the first. Each axis changes alone.
        self.install(workspace([snapshot("r0", body="μ")]))
        seed = self.packet()
        web_start = self.cli("export")
        p = self.open_app()

        def sized(delta):
            filler = "x" * (LIMIT - len(seed) + delta)
            return workspace([snapshot("r0", body="μ" + filler)])

        for axis, make in (("rows", lambda d: chain(500+d)),
                           ("links", lambda d: many_links(5000+d)),
                           ("bytes", sized)):
            for delta in (0, 1):
                with self.subTest(axis=axis, delta=delta):
                    stem = axis + str(delta)
                    self.db = self.folder / (stem + ".json")
                    self.install(make(delta))
                    raw = self.packet()
                    checked = json.loads(self.cli("check-packet", "-", "--against", data=raw))
                    self.assertEqual(checked["bytes"], len(raw))
                    if axis == "rows":
                        self.assertEqual(checked["maxDepth"], 499+delta)
                    if axis == "links":
                        self.assertEqual(checked["links"], 5000+delta)
                    if axis == "bytes":
                        self.assertEqual(len(raw), LIMIT+delta)

                    src = self.folder / (stem + ".packet.json")
                    src.write_bytes(raw+b"\n")
                    dest = self.folder / (stem + ".html")
                    result = json.loads(self.cli("report", src, dest, status=2 if delta else 0))
                    self.assertEqual(src.read_bytes(), raw+b"\n")
                    self.upload(p, src.read_bytes())
                    expect(p.locator("pre.receipt")).to_have_text(checked["sha256"])
                    if axis == "rows":
                        expect(p.locator("#modal .citations .citation")).to_have_count(80)
                        expect(p.locator("#modal")).to_contain_text("First 80 shown")
                    if delta:
                        self.assertEqual(result["code"], "too_large")
                        self.assertFalse(dest.exists())
                        expect(p.locator("#modal [data-do=html]")).to_have_count(0)
                        expect(p.locator("#modal")).to_contain_text("500 revisions")
                    else:
                        data = dest.read_bytes()
                        self.assertEqual(result["bytes"], len(data))
                        self.assertEqual(data.count(b"<article "), 1+checked["inputs"])
                        self.assertEqual(data.count(b"<tr><td>"), checked["links"])
                        self.assertEqual(self.download(p, "html", "r0-v1.html"), data)
                    p.keyboard.press("Escape")
        self.db = self.folder / "source.sqlite"
        self.assertEqual(self.cli("export"), web_start)

    def test_offline_document(self):
        # No loopback service. Start from an independently specified packet.
        for locked, theme in [(True, "light"), (False, "dark")]:
            with self.subTest(locked=locked, theme=theme):
                packet = expected_cycle(cycle(), locked)
                src = self.html(wire(packet), theme + ".html")
                p = self.browser.new_page(java_script_enabled=False, offline=True, color_scheme=theme,
                                          viewport=dict(width=320, height=568))
                self.addCleanup(p.context.close)
                requests = []
                p.on("request", lambda req: requests.append(req.url))
                p.goto(src.as_uri())
                self.verify_page(p, packet)
                self.assertEqual(p.evaluate("getComputedStyle(document.documentElement).colorScheme"), theme)
                for width in (320, 568, 1440):
                    p.set_viewport_size(dict(width=width, height=568))
                    self.assertEqual(p.evaluate("document.documentElement.scrollWidth"), width)
                p.keyboard.press("Tab")
                expect(p.get_by_role("link", name="Output", exact=True)).to_be_focused()
                p.keyboard.press("Enter")
                expect(p.locator("#r0:target")).to_have_count(1)
                first = p.locator("#r0 summary")
                first.focus()
                p.keyboard.press("Enter")
                expect(p.locator("#r0 pre")).to_be_hidden()
                p.keyboard.press("Space")
                expect(p.locator("#r0 pre")).to_be_visible()
                p.locator("aside a").last.click()
                self.assertEqual(p.url.split("#")[-1], "r5")
                p.emulate_media(media="print")
                expect(p.locator("article pre:visible")).to_have_count(6)
                expect(p.locator("nav")).to_be_hidden()
                self.assertEqual(requests, [src.as_uri()])

    def verify_page(self, p, packet):
        rows = [packet["output"], *packet["inputs"]]
        p.set_default_timeout(3000)
        urls = {(r["id"], r["version"]): f"#r{i}" for i, r in enumerate(rows)}
        self.assertEqual(p.locator("script, link, iframe, img").count(), 0)
        self.assertTrue(p.locator("a").evaluate_all("""links => links.every(a =>
            a.getAttribute('href').startsWith('#') && document.querySelectorAll(a.hash).length === 1)"""))
        self.assertNotIn("EXCLUDED RECORD", p.locator("body").text_content())
        self.assertEqual(p.locator("h1").text_content(), rows[0]["title"])
        self.assertEqual(p.locator("footer code").text_content(), packet["sha256"])
        self.assertIn(f'{len(wire(packet))} UTF-8 bytes', p.locator("footer").text_content())
        origin = LONG + " · g57" + (" · Baseline " + BASE if packet["lock"] else "")
        self.assertEqual(p.locator(".origin").text_content(), origin)
        self.assertEqual(p.locator(".metrics strong").all_text_contents(),
                         ["5", "2", "2", str(len(packet["warnings"]))])
        self.assertEqual(p.get_by_role("article").count(), len(rows))
        self.assertEqual(p.get_by_role("table", name="Pinned inputs").count(), 4)
        self.assertEqual(p.get_by_role("columnheader").count(), 12)

        warnings = {}
        for i, w in enumerate(packet["warnings"]):
            dest = urls[w["id"], w["version"]]
            notice = ("Outside baseline" if w["head"] is None else
                      ("No canon · selected v" if w["noCanon"] else "Selected v") + str(w["head"]))
            warnings[dest] = notice
            li = p.locator("aside li").nth(i)
            self.assertEqual(li.locator("a").get_attribute("href"), dest)
            self.assertTrue(li.text_content().endswith(notice))
        self.assertEqual(p.locator("aside li").count(), len(warnings))

        for i, row in enumerate(rows):
            anchor = f"#r{i}"
            article = p.locator(anchor)
            self.assertEqual(article.locator(".strip span").text_content(),
                             warnings.get(anchor, "Matches selection"))
            self.assertEqual(article.locator("h3").text_content(), row["title"])
            info = f'{row["id"]} · v{row["version"]} · {row["kind"]} · {row["role"]}'
            if row["parent"]:
                info += f' · from v{row["parent"]}'
            self.assertEqual(article.locator(".by").all_text_contents(),
                             [info, f'{row["author"]} · {STAMP} · Top'])
            self.assertEqual("".join(article.locator(".text").all_text_contents()), row["body"])
            value = json.loads(article.locator("pre").text_content())
            self.assertEqual(wire(value), wire({k: row[k] for k in ("facts", "components", "payload", "rules")}))
            links = article.locator("tbody tr")
            self.assertEqual(links.count(), len(row["links"]))
            for j, e in enumerate(row["links"]):
                tr = links.nth(j)
                self.assertEqual(tr.locator("td").all_text_contents(), [
                    e["type"], f'{e["to"]} · v{e["version"]}', "Yes" if e["propagate"] else "No"])
                self.assertEqual(tr.locator("a").get_attribute("href"), urls[e["to"], e["version"]])

        self.assertEqual(p.locator("section").count(), len(packet["guidance"]))
        for i, rule in enumerate(packet["guidance"]):
            section = p.locator("section").nth(i)
            self.assertEqual(section.locator("a").get_attribute("href"), urls[rule["id"], rule["version"]])
            self.assertEqual(section.locator("span").text_content(), f'Depth {rule["depth"]}')
            sides = [k for k in ("use", "avoid") if rule["rules"][k]]
            self.assertEqual(section.locator("h4").all_text_contents(), [k.title() for k in sides])
            for j, side in enumerate(sides):
                self.assertEqual(section.locator("ul").nth(j).locator("li").all_text_contents(), rule["rules"][side])


if __name__ == "__main__":
    unittest.main()
