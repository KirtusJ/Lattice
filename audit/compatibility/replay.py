"""Run the Lattice browser and reader checks with Playwright Firefox.

Point LATTICE_ROOT at a built archive for a historical replay.
Set RAW_HARNESS=1 to run the original routing and offline navigation checks.
"""
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys
from threading import Event, Thread
import unittest

from playwright.sync_api import expect, sync_playwright

ROOT = Path(os.environ.get("LATTICE_ROOT", Path(__file__).resolve().parents[2])).resolve()
RAW = os.getenv("RAW_HARNESS") == "1"
sys.path[:0] = [str(ROOT), str(ROOT / "test"), str(ROOT / "audit/mesh")]
import browser
from audit.mesh import replay as mesh
from audit.reader import replay as reader
from core import web


class LaunchFirefox:
    @classmethod
    def setUpClass(cls):
        web = sync_playwright().start()
        cls.addClassCleanup(web.stop)
        engine = web.firefox.launch()
        cls.addClassCleanup(engine.close)
        print("Python", sys.version.split()[0], "Playwright", version("playwright"),
              "Firefox", engine.version, file=sys.stderr, flush=True)

        class PageFactory:
            """Keep has_touch and the viewport. Use Firefox's default permissions."""
            @staticmethod
            def new_page(*, permissions=None, is_mobile=False, **options):
                return engine.new_page(**options)

        cls.browser = PageFactory()

    def light(self, page):
        page.locator('header [data-a="settings"]').click()
        page.locator('#modal [name="theme"]').select_option("light")
        page.locator("#modal .primary").click()
        expect(page.locator("#modal")).to_be_hidden()
        expect(page.locator("html")).to_have_attribute("data-theme", "light")


class Firefox(LaunchFirefox, browser.Browser):
    def start(self, *args, **kwargs):
        super().start(*args, **kwargs)
        expect(self.find("html")).to_have_attribute("data-theme", "dark")
        if self._testMethodName.endswith("_light"):
            self.light(self.p)
        # Preserve the page route and every assertion in the original test.
        # Firefox can miss the download event when the last route disappears
        # between receipt of the response and delivery of the blob.
        if self._testMethodName in ("test_delayed_download", "test_delayed_export_preserves_editor") and not RAW:
            self.p.context.route("**/api", lambda route: route.continue_())

    def test_server_delayed_download(self):
        """Hold a completed packet on the server, with zero browser routing."""
        self.cli("init", "--sample", "glass-bay")
        held, release = Event(), Event()
        server = web.Local(web.Store(self.db), 0)
        self.addCleanup(server.server_close)
        task = server.library.task

        def gated(payload):
            result = task(payload)
            if payload.get("request", {}).get("query") == "packet":
                held.set()
                if not release.wait(15):
                    raise RuntimeError("Packet gate expired")
            return result

        server.library.task = gated
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(worker.join, 5)
        self.addCleanup(server.shutdown)
        page = self.browser.new_page(viewport={"width": 1366, "height": 768})
        self.addCleanup(page.context.close)
        self.addCleanup(release.set)
        self.p, self.find = page, page.locator
        page.set_default_timeout(7000)
        page.goto("http://" + server.host + "/")
        self.ready()
        self.click('[data-tab="2"]')
        with page.expect_download() as download:
            self.click(".details [data-a=packet]")
            self.assertTrue(held.wait(4))
            self.click("#pinned [data-id=gauge]")
            self.panel("Tide gauge", 2)
            release.set()
        self.assertEqual(download.value.suggested_filename, "camera-v1.packet.json")
        self.assertEqual(download.value.path().read_bytes() + b"\n", self.raw("packet", "camera"))

    def test_exchange_both_drivers_light(self):
        super().test_exchange_both_drivers()
        expect(self.find("html")).to_have_attribute("data-theme", "light")

    def test_baseline_compare_and_fork_light(self):
        super().test_baseline_compare_and_fork()

    def test_inspect_path_light(self):
        super().test_inspect_path()

    def test_keyboard_origins(self):
        self.start(1366, 768)
        for action, selector, title, v, target in [
            ("pin", "#pinned [data-id=gauge]", "Tide gauge", 2, "#pinned [data-id=gauge]"),
            ("version", "[data-v='1']", "Tide gauge", 1, "#panel [data-tab='0']"),
            ("row", ".row[data-id=camera]", "Camera", 1, ".row[data-id=camera]"),
            ("citation", "#panel .rel[data-id=gauge]", "Tide gauge", 1, "#panel [data-tab='0']"),
        ]:
            with self.subTest(action=action):
                if action == "version":
                    self.find('[data-tab="1"]').press("Enter")
                if action == "row":
                    self.find('[data-page="records"]').press("Enter")
                self.find(selector).press("Enter")
                self.panel(title, v)
                expect(self.find(target)).to_be_focused(timeout=1500)

    def test_keyboard_route(self):
        self.start(1366, 768)
        self.find('#pinned [data-id=gauge]').press("Enter")
        self.panel("Tide gauge", 2)
        self.find("[data-a=more]").press("Enter")
        self.find("[data-do=path]").press("Enter")
        self.field("target").select_option("pack")
        self.field("reverse").check()
        self.find("#modal .primary").press("Enter")
        self.find("[data-do=follow]").press("Enter")
        expect(self.find(".vertex")).to_have_count(4)
        # The first stop is the live gauge. Each Enter goes forward until
        # the end, then follows the other direction back to the source.
        for i, (title, direction) in enumerate([
            ("Tide gauge", "nextStep"), ("Camera", "nextStep"),
            ("Crew note", "nextStep"), ("Field pack", "priorStep"),
            ("Crew note", "priorStep"), ("Camera", "priorStep"),
            ("Tide gauge", "nextStep")
        ]):
            if i:
                self.p.keyboard.press("Enter")
            self.panel(title, 2 if title == "Tide gauge" else 1)
            expect(self.find(f"[data-a={direction}]")).to_be_focused(timeout=1500)
        self.p.keyboard.press("Escape")
        expect(self.find(".vertex")).to_have_count(17)

    def check_mesh(self, sizes):
        doc = json.loads((ROOT / "samples/glass-bay.json").read_text())
        for width, height in sizes:
            for theme in ("dark", "light"):
                label = f"{width}x{height} {theme}"
                mesh.FAILURES.clear()
                with self.subTest(view=label), mesh.server(doc) as (url, _), \
                        mesh.session(self.browser, url, label, (width, height)) as (page, _):
                    if theme == "light":
                        self.light(page)
                        page.evaluate(mesh.FRAMES)
                    metrics = mesh.inspect(page, label, doc, "camera", True)
                    steps = mesh.controls(page, label, doc, width < 600)
                    print(label, "minimum label px", metrics["minLabelPx"],
                          "label contacts", metrics["labelHits"],
                          "gauge impact", steps["gaugeImpact"], file=sys.stderr, flush=True)
                    self.assertEqual(mesh.FAILURES, [])

    def test_desktop_mesh(self):
        self.check_mesh([(1024, 768), (1280, 720), (1366, 768), (1440, 900)])

    def test_portrait_mesh(self):
        self.check_mesh([(390, 844)])

    def test_mesh_interactions(self):
        doc = json.loads((ROOT / "samples/glass-bay.json").read_text())
        mesh.FAILURES.clear()
        mesh.check_revisions(self.browser, doc)
        self.assertEqual(mesh.FAILURES, [])


class FirefoxReader(LaunchFirefox, reader.Reader):
    def open_app(self, *args, **kwargs):
        page = super().open_app(*args, **kwargs)
        if self._testMethodName.endswith("_light"):
            self.light(page)
        return page

    def test_browser_exchange_light(self):
        super().test_browser_exchange()

    def test_offline_document(self):
        if RAW:
            return super().test_offline_document()
        # Same fixture, content and interactions as the reader suite.
        # Firefox does not emit a Playwright request for the file navigation.
        for locked, theme in [(True, "light"), (False, "dark")]:
            with self.subTest(locked=locked, theme=theme):
                packet = reader.expected_cycle(reader.cycle(), locked)
                src = self.html(reader.wire(packet), theme + ".html")
                p = self.browser.new_page(java_script_enabled=False, offline=True, color_scheme=theme,
                                          viewport=dict(width=320, height=568))
                self.addCleanup(p.context.close)
                requests = []
                p.on("request", lambda req: requests.append(req.url))
                p.goto(src.as_uri())
                self.assertEqual(p.url, src.as_uri())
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
                self.assertEqual(p.url, src.as_uri() + "#r5")
                p.emulate_media(media="print")
                expect(p.locator("article pre:visible")).to_have_count(6)
                expect(p.locator("nav")).to_be_hidden()
                self.assertIn(requests, [[], [src.as_uri()]])
                self.assertEqual(p.evaluate("performance.getEntriesByType('resource').length"), 0)


if __name__ == "__main__":
    unittest.main()
