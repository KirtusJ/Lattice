"""Optional end-to-end suite. Build with make all, then run python3 test/browser.py -v.

Use Playwright's Chromium or provide a trusted executable via LATTICE_CHROMIUM.
Set LATTICE_MSI_ROOT to exercise an extracted Windows package with its private Python.
Each test serves a private disposable workspace on a fresh loopback port.
"""
from contextlib import contextmanager
from importlib.metadata import version
import json
import os
import sys
from pathlib import Path
import re
import shlex
import subprocess
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
if os.environ.get("LATTICE_MSI_ROOT"):
    ROOT = Path(os.environ["LATTICE_MSI_ROOT"]).resolve()
    PYTHON = ROOT / "python/python.exe"
BIN = ROOT / "lattice"


class Browser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        api = sync_playwright().start()
        cls.addClassCleanup(api.stop)
        cls.firefox = os.getenv("LATTICE_ENGINE") == "firefox"
        if cls.firefox:
            cls.browser = api.firefox.launch()
        else:
            cls.browser = api.chromium.launch(
                executable_path=os.environ.get("LATTICE_CHROMIUM"),
                args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"])
        cls.addClassCleanup(cls.browser.close)
        print("Playwright", version("playwright"), "Firefox" if cls.firefox else "Chromium", cls.browser.version, file=sys.stderr, flush=True)

    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.folder = Path(scratch.name)
        self.db = self.folder / "glass.sqlite"

    def raw(self, *args, db=None, data=None):
        return subprocess.check_output([PYTHON, BIN, "--db", db or self.db, *args], input=data,
                                       cwd=ROOT, timeout=20)

    def cli(self, *args, **kwargs):
        return json.loads(self.raw(*args, **kwargs))

    def start(self, width=1440, height=900, touch=False, *, welcome=False):
        # These scenarios target Glass Bay independent of the welcome project.
        if not welcome and not self.db.exists():
            self.cli("init", "--sample", "glass-bay")
        srv = subprocess.Popen([PYTHON, BIN, "--db", self.db, "serve", "--port", "0"],
                               cwd=ROOT, stdout=subprocess.PIPE, text=True)

        def stop():
            srv.terminate()
            try:
                srv.wait(timeout=5)
            except subprocess.TimeoutExpired:
                srv.kill()
                srv.wait()
            srv.stdout.close()

        self.addCleanup(stop)
        url = srv.stdout.readline().split()[-1]
        self.assertRegex(url, r"^http://127\.0\.0\.1:\d+/$")
        opts = {} if self.firefox else dict(is_mobile=touch, permissions=["clipboard-read", "clipboard-write"])
        p = self.browser.new_page(viewport={"width": width, "height": height},
                                  has_touch=touch, reduced_motion="reduce", **opts)
        self.addCleanup(p.context.close)
        self.p, self.find = p, p.locator
        p.set_default_timeout(6000)
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on("response", lambda r: errors.append(r.status) if r.status >= 500 else None)
        p.on("console", lambda m: errors.append(m.text) if m.type == "error"
             and not m.text.startswith("Failed to load resource:") else None)
        self.addCleanup(self.assertEqual, errors, [])
        p.goto(url)
        self.ready()

    def ready(self):
        expect(self.find("#boot")).to_be_hidden()
        expect(self.find("#local")).to_contain_text("Local")

    def click(self, selector):
        self.find(selector).click()

    def act(self, action):
        self.click(f'[data-a="{action}"]:visible')

    def menu(self, item):
        self.click(f'#modal [data-do="{item}"]')

    def go(self, page):
        if self.find('[data-a="menu"]').is_visible():
            self.act("menu")
        self.click(f'[data-page="{page}"]')

    def field(self, name):
        return self.find(f'#modal [name="{name}"]')

    def submit(self, error=False):
        self.click("#modal .primary")
        if error:
            expect(self.find("#error")).to_be_visible()
        else:
            expect(self.find("#modal")).to_be_hidden()

    def dismiss(self):
        self.p.keyboard.press("Escape")
        if self.find("#draftPrompt[open]").count():
            self.click("#draftPrompt [data-do=discard]")
        expect(self.find("#modal")).to_be_hidden()

    def panel(self, title, revision):
        expect(self.find(".phead h2")).to_have_text(title)
        expect(self.find(".phead .mono")).to_have_text(f"v{revision}")

    def history(self, rev):
        self.click('[data-tab="1"]')
        self.click(f'[data-v="{rev}"]')

    def new(self, title, key="", body=""):
        self.click("header [data-a=create]")
        for k, v in (("id", key), ("title", title), ("body", body)):
            self.field(k).fill(v)
        self.submit()
        self.panel(title, 1)

    def download(self, selector):
        with self.p.expect_download() as event:
            self.click(selector)
        return event.value.path().read_bytes()

    @contextmanager
    def delay(self, match):
        """Hold exactly one genuine request. Never synthesize an API response."""
        pending = []
        blocking = True

        def choose(request):
            return request.url.endswith("/api") and match(request.post_data_json)

        def hold(route):
            if blocking and choose(route.request):
                pending.append(route)
            else:
                route.continue_()

        self.p.route("**/api", hold)
        try:
            yield
        finally:
            blocking = False
            if pending:
                with self.p.expect_response(lambda r: choose(r.request)):
                    for route in pending:
                        route.continue_()
            # Firefox can still be streaming the response after headers arrive.
            self.addCleanup(self.p.unroute, "**/api", hold)
            self.assertEqual(len(pending), 1)

    def test_direct_rules_and_forwarded_prefix(self):
        self.cli("init")
        def make(key, kind, links):
            self.cli("create", key, key.title(), "--kind", kind, "--data", json.dumps({"links": links}))
        def pin(key, forward):
            return dict(to=key, propagate=forward)
        make("rule", "Protocol", [])
        make("evidence", "Note", [pin("rule", False)])
        make("middle", "Note", [pin("evidence", True)])
        make("conclusion", "Note", [pin("middle", True)])
        make("blocked", "Note", [pin("middle", False)])
        self.assertEqual([(r["id"], r["depth"]) for r in self.cli("guidance", "conclusion")], [("rule",3)])
        self.assertEqual(self.cli("guidance", "blocked"), [])
        self.assertIn("rule", [r["id"] for r in self.cli("packet", "blocked")["inputs"]])
        self.start()
        self.act("search")
        self.find("#term").fill("Evidence")
        self.click("#results [data-index='0']")
        self.panel("Evidence",1)
        self.act("link")
        expect(self.find("#forwarders li")).to_have_count(2)
        expect(self.find("#forwarders")).to_contain_text("Conclusion")
        expect(self.find("#forwarders")).not_to_contain_text("Blocked")
        expect(self.find(".directRule")).to_contain_text("on or off")
        expect(self.field("forward0")).not_to_be_checked()
        self.field("forward0").check()
        self.submit()
        self.panel("Evidence",2)
        self.act("link")
        expect(self.find(".forwardHint")).to_contain_text("No selected record")
        self.dismiss()
        self.assertEqual(self.cli("guidance","conclusion")[0]["depth"],3)

    def test_decision_and_successive_repairs(self):
        self.start()
        self.panel("Camera", 1)
        old = self.cli("show", "camera")
        expect(self.find("#panel .alert")).to_contain_text("v1. Selected version is v2")
        expect(self.find(".guidance")).to_have_count(2)
        self.click('.rel[data-id="gauge"]')
        self.panel("Tide gauge", 1)
        expect(self.find(".body")).to_contain_text("82 cm")
        self.click('#pinned [data-id="gauge"]')
        self.panel("Tide gauge", 2)
        expect(self.find(".body")).to_contain_text("103 cm")
        self.click('#pinned [data-id="camera"]')
        self.act("repair")
        self.menu("revise")
        expect(self.field("update0")).to_be_checked()
        body = "Use Dune at 103 cm. Keep the macro lens."
        facts, payload = {"Station": "Dune", "Lens": "Macro"}, {"camera": "dune", "heightCm": 103}
        self.field("body").fill(body)
        self.click('#modal summary:text-is("Facts, components and payload")')
        self.field("facts").fill(json.dumps(facts))
        self.field("payload").fill(json.dumps(payload))
        self.submit()
        self.panel("Camera", 2)
        expect(self.find("#panel .alert")).to_have_count(0)
        revised = self.cli("show", "camera")
        expected = dict(old, body=body, facts=facts, payload=payload, author="Local", parent=1,
                        version=2, created=revised["created"],
                        links=[dict(old["links"][0], version=2), old["links"][1]])
        self.assertEqual(revised, expected)
        self.assertEqual(self.cli("show", "camera", "--version", "1"), old)
        self.go("review")
        expect(self.find(".row")).to_have_count(3)
        for key, name in (("shots", "Shot list"), ("crew", "Crew note")):
            self.click(f'.row[data-id="{key}"]')
            self.panel(name, 1)
            before = self.cli("show", key)
            self.act("repair")
            self.submit()
            self.panel(name, 2)
            after = self.cli("show", key)
            self.assertEqual(after["links"], [dict(before["links"][0], version=2)])
            self.assertEqual(after["body"], before["body"])
            self.assertEqual(self.cli("show", "pack")["version"], 1)
        self.click('.row[data-id="pack"]')
        self.act("repair")
        self.field("crew").uncheck()
        self.submit()
        self.panel("Field pack", 2)
        expect(self.find("#panel .alert")).to_contain_text("Crew note")
        self.assertEqual([(e["to"], e["version"]) for e in self.cli("show", "pack")["links"]],
                         [("shots", 2), ("crew", 1)])

    def test_history_actions_fork_and_reversal(self):
        self.start()
        self.click('.rel[data-id="rule"]')
        self.panel("Photo rule", 1)
        self.act("edit")
        self.field("use").fill("Check station metadata before switching cameras.")
        self.submit()
        self.panel("Photo rule", 2)
        self.click('#pinned [data-id="camera"]')
        self.act("repair")
        self.submit()
        self.panel("Camera", 2)
        self.assertNotEqual(self.cli("guidance", "camera"), self.cli("guidance", "camera", "--version", "1"))
        self.history(1)
        self.panel("Camera", 1)
        for item, command in (("trace", "trace"), ("guide", "guidance")):
            self.act("more")
            expect(self.find("[data-do=canon]")).to_have_count(0)
            self.menu(item)
            self.assertEqual(json.loads(self.find("#modal pre").inner_text()),
                             self.cli(command, "camera", "--version", "1"))
            self.dismiss()
        self.act("more")
        self.menu("command")
        expect(self.find("#modal")).to_be_hidden()
        self.assertEqual(self.p.evaluate("navigator.clipboard.readText()"),
                         "./lattice --db "+shlex.quote(str(self.db))+" show camera --version 1")
        self.click('[data-tab="2"]')
        raw = self.download(".details [data-a=packet]")
        self.assertEqual(raw + b"\n", self.raw("packet", "camera", "--version", "1"))
        self.act("edit")
        expect(self.find("#mtitle")).to_contain_text("Fork from v1")
        self.field("body").fill("Alternative plan based on the original reading")
        self.submit()
        self.panel("Camera", 3)
        fork = self.cli("show", "camera")
        self.assertEqual((fork["parent"], fork["links"][0]["version"]), (1, 1))
        self.history(2)
        self.panel("Camera", 2)
        self.click('[data-tab="1"]')
        self.act("select")
        self.submit()
        self.assertEqual(self.cli("show", "camera")["version"], 2)
        self.click('#pinned [data-id="gauge"]')
        self.panel("Tide gauge", 2)
        self.history(1)
        self.panel("Tide gauge", 1)
        self.click('[data-tab="1"]')
        self.act("select")
        self.submit()
        self.click('#pinned [data-id="camera"]')
        self.panel("Camera", 2)
        expect(self.find("#panel .alert")).to_contain_text("v2. Selected version is v1")
        self.assertEqual(self.cli("show", "camera", "--version", "3"), fork)

    def test_baseline_and_canon(self):
        self.start()
        self.click('#pinned [data-id="gauge"]')
        self.panel("Tide gauge", 2)
        self.act("more")
        self.menu("canon")
        expect(self.find(".phead")).to_contain_text("No current canon")
        self.go("locks")
        self.act("lock")
        name = "Review <A> & B"
        self.field("name").fill(name)
        self.submit()
        expect(self.find('[data-lock="1"]')).to_be_visible()
        self.click('#pinned [data-id="camera"]')
        self.act("repair")
        expect(self.field("gauge")).to_be_disabled()
        self.submit(error=True)
        self.dismiss()
        self.click('#pinned [data-id="gauge"]')
        self.panel("Tide gauge", 2)
        self.act("more")
        self.menu("canon")
        expect(self.find(".phead .warn")).to_have_count(0)
        self.click('[data-diff="1"]')
        diff = json.loads(self.find("#modal pre").inner_text())
        self.assertEqual(diff, [{"id": "gauge", "before": 2, "after": 2,
                                 "wasUnsettled": True, "unsettled": False}])
        self.dismiss()
        before = self.raw("export")
        self.click('[data-lock="1"]')
        expect(self.find("[data-a=live]")).to_contain_text(name)
        expect(self.find(".phead")).to_contain_text("No current canon")
        expect(self.find("header [data-a=create]")).to_be_disabled()
        expect(self.find("#panel [data-a=edit]")).to_have_count(0)
        self.p.keyboard.press("n")
        expect(self.find("#modal")).to_be_hidden()
        self.assertEqual(self.download(".panelbar [data-a=packet]") + b"\n",
                         self.raw("packet", "gauge", "--lock", name))
        self.act("live")
        expect(self.find("[data-a=live]")).to_have_count(0)
        expect(self.find("header [data-a=create]")).to_be_enabled()
        self.assertEqual(self.raw("export"), before)

    def test_open_example_without_replacing_active(self):
        self.start()
        original = self.raw("export")
        for sample, driver, suffix, name, selected, count in (
                ("observatory", "document", ".json", "Glassfin Observatory", "paper", 8),
                ("review", "sqlite", ".sqlite", "Browser review", "action", 6)):
            self.click("header [data-a=workspace]")
            self.menu("samples")
            self.field("sample").select_option(sample)
            self.field("driver").select_option(driver)
            with self.p.expect_navigation():
                self.click("#modal .primary")
            self.ready()
            expect(self.find("#name")).to_have_text(name)
            expect(self.find(".vertex")).to_have_count(count)
            key = parse_qs(urlsplit(self.p.url).query)["space"][0]
            path = self.folder / (self.db.name + ".workspaces") / (key + suffix)
            current = self.cli("show", selected, db=path)
            expect(self.find("#panel")).to_contain_text(current["title"])
            self.assertEqual(self.raw("export"), original)

    def test_exchange_both_drivers(self):
        self.start()
        self.cli("revise", "gauge", "--data", '{"payload":{"n":1.0,"units":"µm"}}')
        self.p.reload()
        self.ready()
        original = self.raw("export")
        for driver, suffix in (("document", ".json"), ("sqlite", ".sqlite")):
            self.click("header [data-a=workspace]")
            data = self.download("[data-do=export]")
            self.assertEqual(data, original)
            copy = self.folder / ("from-web" + suffix)
            self.assertTrue(self.cli("import", "-", data=data, db=copy)["ok"])
            self.assertEqual(self.raw("export", db=copy), original)
            self.click("header [data-a=workspace]")
            self.menu("import")
            self.field("driver").select_option(driver)
            upload = self.field("file")
            upload.set_input_files(dict(name="packet.json", mimeType="application/json",
                                        buffer=self.raw("packet", "camera")))
            self.submit(error=True)
            self.assertEqual(self.raw("export"), original)
            upload.set_input_files(dict(name="mesh.json", mimeType="application/json",
                                        buffer=self.raw("export", db=copy)))
            with self.p.expect_navigation():
                self.click("#modal .primary")
            self.ready()
            key = parse_qs(urlsplit(self.p.url).query)["space"][0]
            self.assertRegex(key, "^[0-9a-f]{16}$")
            imported = self.folder / (self.db.name + ".workspaces") / (key + suffix)
            self.assertEqual(self.raw("export", db=imported), original)
            self.click("header [data-a=workspace]")
            self.menu("verify")
            self.assertEqual(json.loads(self.find("#modal pre").inner_text()),
                             self.cli("verify", db=imported))
            self.dismiss()
        self.click("header [data-a=workspace]")
        self.assertEqual(self.download("[data-do=export]"), original)
        self.click("header [data-a=workspace]")
        self.menu("rename")
        self.field("name").fill("Imported trial")
        self.submit()
        expect(self.find("#name")).to_have_text("Imported trial")
        self.assertEqual(self.cli("summary", db=imported)["name"], "Imported trial")
        self.assertEqual(self.raw("export"), original)

    def test_integrated_cli_and_concurrent_writer(self):
        self.start()
        self.p.keyboard.press("`")
        expect(self.find("#prompt")).to_be_focused()
        before = self.raw("export")
        for text in ("show gauge --lock 'First survey'", "impact gauge", "why gauge pack --reverse",
                     "packet camera", "search 'CalibratION'", "diff 'First survey'"):
            self.field("cmd").fill(text)
            with self.p.expect_response(lambda r: r.url.endswith("/api") and
                                        r.request.post_data_json["action"] == "command"):
                self.click("#modal .primary")
            expect(self.find("#answer")).to_be_visible()
            self.assertEqual(json.loads(self.find("#answer").inner_text()), self.cli(*shlex.split(text)))
        self.field("cmd").fill("rename should-fail")
        self.submit(error=True)
        expect(self.find("#answer")).to_be_hidden()
        self.assertEqual(self.raw("export"), before)
        self.dismiss()
        self.act("edit")
        draft = "Unsaved field plan"
        self.field("body").fill(draft)
        self.cli("revise", "camera", "--body", "CLI edit")
        expected = self.raw("export")
        self.submit(error=True)
        expect(self.find("#error")).to_contain_text("workspace changed")
        expect(self.field("body")).to_have_value(draft)
        self.assertEqual(self.raw("export"), expected)
        self.dismiss()
        expect(self.find("#panel .body")).to_have_text("CLI edit", timeout=12000)
        self.panel("Camera", 2)

    def test_graph_navigation(self):
        self.start()
        p = self.p
        expect(self.find(".vertex")).to_have_count(17)
        expect(self.find(".thread")).to_have_count(23)
        expect(self.find(".thread.stale")).to_have_count(2)
        p.keyboard.press("Control+k")
        expect(self.find("#term")).to_be_focused()
        self.find("#term").fill("calibration")
        expect(self.find("#matches")).to_contain_text("1 match")
        p.keyboard.press("ArrowDown")
        expect(self.find("#results button")).to_be_focused()
        p.keyboard.press("Enter")
        self.panel("Tide gauge", 2)
        self.act("impact")
        expect(self.find(".vertex")).to_have_count(6)
        self.assertEqual(set(self.find(".vertex").evaluate_all("v=>v.map(e=>e.dataset.node)")),
                         {"gauge", "camera", "station", "crew", "shots", "map"})
        self.act("clear")
        expect(self.find(".vertex")).to_have_count(17)
        v = self.find('[data-node="pack"]')
        v.focus()
        initial = self.find("#world").get_attribute("transform")
        p.keyboard.press("ArrowRight")
        self.assertNotEqual(initial, self.find("#world").get_attribute("transform"))
        p.keyboard.press("=")
        p.keyboard.press("0")
        self.assertEqual(initial, self.find("#world").get_attribute("transform"))
        p.keyboard.press("Enter")
        self.panel("Field pack", 1)
        self.act("explain")
        expect(self.find("#mtitle")).to_have_text("Dependency path")
        expect(self.find("[data-do=open]")).to_have_count(3)
        self.click('[data-do="open"][data-index="2"]')
        self.panel("Camera", 1)
        self.act("focus")
        expect(self.find(".vertex")).to_have_count(8)
        self.go("protocols")
        expect(self.find(".row")).to_have_count(2)
        self.go("records")
        expect(self.find(".row")).to_have_count(17)
        self.act("filters")
        self.field("filter").select_option("direct")
        self.submit()
        expect(self.find(".row")).to_have_count(2)
        self.assertEqual(set(self.find(".row").evaluate_all("v=>v.map(e=>e.dataset.id)")),
                         {"camera", "station"})

    def test_settings_and_pins(self):
        self.start()
        expect(self.find("html")).to_have_attribute("data-theme", "dark")
        self.act("settings")
        for name, val in (("theme", "light"), ("density", "compact"), ("max", "12"),
                          ("labels", "none"), ("depth", "1")):
            self.field(name).select_option(val)
        self.field("author").fill("Survey team")
        self.field("motion").uncheck()
        self.submit()
        expect(self.find(".vertex")).to_have_count(12)
        expect(self.find("#overflow")).to_contain_text("12 of 17")
        expect(self.find(".vertex text:visible")).to_have_count(1)
        self.act("pin")
        self.p.reload()
        self.ready()
        expect(self.find("html")).to_have_attribute("data-theme", "light")
        expect(self.find("html")).to_have_attribute("data-motion", "off")
        expect(self.find("body")).to_have_class(re.compile("compact"))
        expect(self.find('#pinned [data-id=camera]')).to_have_count(0)
        self.act("impact")
        expect(self.find(".vertex")).to_have_count(3)
        self.act("edit")
        expect(self.field("author")).to_have_value("Survey team")
        self.dismiss()
        self.act("settings")
        self.menu("reset")
        self.submit()
        expect(self.find("html")).to_have_attribute("data-theme", "dark")
        expect(self.find(".vertex")).to_have_count(6)

    def test_unchanged_content_and_svg_revision(self):
        self.start()
        body = "\nInspect boundary A.\nCompare <α> & “β”."
        self.new("Trial", "trial", body)
        self.act("edit")
        expect(self.field("body")).to_have_value(body)
        self.submit()
        self.panel("Trial", 2)
        self.assertEqual(self.cli("show", "trial")["body"], body)
        v = self.find('[data-node="trial"]')
        expect(v).to_have_attribute("aria-label", re.compile("version 2"))
        v.locator(".core").hover()
        expect(self.find("#hint")).to_contain_text("Trial · v2")

    def test_json_boundaries(self):
        self.start()
        before = self.raw("export")
        self.act("edit")
        self.click('#modal summary:text-is("Facts, components and payload")')
        for k, bad in (("payload", "1e400"), ("payload", "1e-400"), ("payload", "9007199254740992"),
                       ("facts", '{"a":0,"a":2}'), ("components", '[{"a":1,"a":2}]')):
            self.field(k).fill(bad)
            self.submit(error=True)
            self.assertEqual(self.raw("export"), before)
            self.field(k).fill(json.dumps(self.cli("show", "camera")[k]))
        self.field("payload").fill('{"units":"µm","value":1.0,"n":9007199254740991}')
        self.submit()
        self.panel("Camera", 2)
        payload = self.cli("show", "camera")["payload"]
        self.assertEqual(payload, {"units": "µm", "value": 1.0, "n": 9007199254740991})
        self.assertIs(type(payload["value"]), float)

    def test_delayed_inspector(self):
        self.start()
        self.panel("Camera", 1)
        with self.delay(lambda d: d["action"] == "panel" and d["id"] == "gauge"):
            self.click('#pinned [data-id="gauge"]')
            actionable = self.find("#panel button").evaluate_all("""bs => bs.filter(b =>
              b.getClientRects().length && !b.matches(':disabled') && !b.closest('[inert],[hidden]'))
              .map(b => b.innerText || b.title)""")
        self.panel("Tide gauge", 2)
        self.assertEqual(actionable, [], "Old inspector controls were still active during record change")

    def test_duplicate_preserves_filtered_view(self):
        self.start()
        self.go("records")
        self.act("filters")
        self.field("kind").select_option("Observation")
        self.submit()
        expect(self.find(".row")).to_have_count(4)
        before = self.raw("export")
        self.act("create")
        self.field("title").fill("Camera")
        self.field("id").fill("camera")
        self.submit(error=True)
        expect(self.find("#error")).to_contain_text("already exists")
        self.dismiss()
        self.click('.row[data-id="gauge"]')
        self.panel("Tide gauge", 2)
        expect(self.find("#heading")).to_have_text("All records")
        expect(self.find(".row")).to_have_count(4)
        self.assertEqual(self.find('#nav [aria-current="page"]').get_attribute("data-page"), "records")
        self.assertEqual(self.raw("export"), before)

    def test_self_pin_successor(self):
        self.start()
        self.new("Loop", "loop")
        self.act("link")
        self.find("#dest").select_option("loop")
        self.find("#link-v").select_option("1")
        self.submit()
        self.panel("Loop", 2)
        self.assertEqual(self.cli("show", "loop")["links"][0]["version"], 1)
        self.act("repair")
        self.menu("revise")
        self.field("body").fill("New circular anchor")
        self.field("update0").check()
        self.submit()
        self.panel("Loop", 3)
        r = self.cli("show", "loop")
        self.assertEqual(r["links"][0]["version"], r["version"])
        self.assertEqual(self.cli("show", "loop", "--version", "2")["links"][0]["version"], 1)
        expect(self.find("#panel .alert")).to_have_count(0)

    def test_group_repair(self):
        self.start()
        self.go("review")
        self.act("reconcile")
        for label in ("Camera", "Crew note", "Shot list", "Field pack"):
            self.find("#modal label").filter(has_text=label).locator("input").check()
        self.submit()
        expect(self.find("#local .mono")).to_have_text("g2")
        self.assertEqual(self.cli("show", "camera")["links"][0]["version"], 2)
        self.assertEqual([e["version"] for e in self.cli("show", "pack")["links"]], [2, 2])
        self.assertEqual(self.cli("show", "pack", "--version", "1")["links"][0]["version"], 1)
        self.assertEqual(self.cli("show", "handoff")["version"], 1)
        self.assertIn("handoff", [e["source"] for e in self.cli("diagnostics")["direct"]])

    def test_template_and_guidance(self):
        self.start()
        self.go("protocols")
        self.act("templates")
        expect(self.find("[data-do=template]")).to_have_count(6)
        self.click('[data-do=template][data-index="5"]')
        key = self.field("id").input_value()
        title = self.field("title").input_value()
        rule = "Preserve markup as data <em>review</em> & record units"
        self.field("use").fill(rule)
        self.submit()
        self.panel(title, 1)
        self.assertEqual(self.cli("show", key)["role"], "Seed")
        self.assertEqual(self.cli("show", "handoff")["title"], "Night handoff")
        self.new("Review memo", "memo")
        self.act("link")
        self.find("#dest").select_option(key)
        self.field("type").fill("follows")
        self.submit()
        self.panel("Review memo", 2)
        expect(self.find(".guidance").first).to_contain_text(rule)
        expect(self.find(".guidance em")).to_have_count(0)
        self.new("Summary", "summary")
        self.act("link")
        self.find("#dest").select_option("memo")
        self.submit()
        self.panel("Summary", 2)
        expect(self.find(".guidance")).to_have_count(0)
        self.act("link")
        self.field("forward0").check()
        self.submit()
        self.panel("Summary", 3)
        expect(self.find(".guidance").first).to_contain_text(rule)
        self.act("link")
        self.field("remove0").check()
        self.submit()
        self.panel("Summary", 4)
        self.assertEqual(self.cli("guidance", "summary"), [])
        self.assertEqual(self.cli("guidance", "summary", "--version", "3")[0]["id"], key)

    def test_small_portrait(self):
        self.start(320, 568, touch=True)
        self.find('[data-node="camera"] .core').tap()
        self.panel("Camera", 1)
        self.find('[data-a="repair"]').tap()
        self.menu("revise")
        self.field("update0").check()
        self.field("body").fill("Dune for the corrected height")
        self.submit()
        self.panel("Camera", 2)
        self.find('[data-a="close"]').tap()
        expect(self.find("#aside")).to_be_hidden()
        self.go("records")
        self.find('.row[data-id="gauge"]').tap()
        self.panel("Tide gauge", 2)
        self.act("close")
        self.go("locks")
        self.act("lock")
        self.field("name").fill("Boundary-" + "a" * 150)
        self.submit()
        self.click('[data-lock="1"]')
        expect(self.find("[data-a=live]")).to_be_visible()
        if self.find("#aside").is_visible():
            self.act("close")
        for sel in ("header", "#stage", "#context", "#map"):
            self.assertLessEqual(self.find(sel).evaluate("e => e.scrollWidth-e.clientWidth"), 1, sel)
        self.act("live")
        expect(self.find("[data-a=live]")).to_have_count(0)

    def test_short_landscape(self):
        self.start(568, 320, touch=True)
        self.new("Sample trial and numerical evidence for the long view of seafloor deposits "
                 "on an unobserved coastline", "long")
        # Playwright's click can scroll overflow:hidden. Check actual touch reachability first.
        probe = self.find(".panelbar [data-a=edit]").evaluate("""b => {
            const p = document.querySelector('#panel'), r = b.getBoundingClientRect()
            return [Math.ceil(r.bottom), innerHeight, getComputedStyle(p).overflowY]
        }""")
        bottom, height, overflow = probe
        self.assertTrue(bottom <= height or overflow in ("auto", "scroll"), probe)
        self.find(".panelbar [data-a=edit]").tap()
        expect(self.find("#mtitle")).to_have_text("Revise record")
        self.dismiss()

    def test_delayed_download(self):
        self.start()
        self.click('[data-tab="2"]')
        with self.p.expect_download() as event:
            with self.delay(lambda d: d.get("request", {}).get("query") == "packet"):
                self.click(".details [data-a=packet]")
                self.click('#pinned [data-id="gauge"]')
                self.panel("Tide gauge", 2)
        self.assertEqual(event.value.path().read_bytes() + b"\n", self.raw("packet", "camera"))
        self.assertEqual(event.value.suggested_filename, "camera-v1.packet.json")

    def test_export_generation_after_external_rename(self):
        self.start()
        self.click("header [data-a=workspace]")
        expect(self.find('#mtitle')).to_have_text("Workspace data")
        self.cli("rename", "High Tide survey")
        downloads = []
        self.p.on("download", lambda d: downloads.append(d))
        self.menu("export")
        expect(self.find("#error")).to_contain_text("Workspace changed")
        self.menu("reload")
        expect(self.find("#local")).to_contain_text("g2")
        self.assertEqual(downloads, [])
        self.click("header [data-a=workspace]")
        with self.p.expect_download() as download:
            self.menu('export')
        file = download.value
        data = file.path().read_bytes()
        self.assertEqual(data, self.raw("export"))
        self.assertEqual(file.suggested_filename, f"lattice-g{json.loads(data)['generation']}.json")

    def test_delayed_export_preserves_editor(self):
        self.start()
        self.click("header [data-a=workspace]")
        expect(self.find('#mtitle')).to_have_text("Workspace data")
        with self.p.expect_download() as download:
            with self.delay(lambda d: d["action"] == "export"):
                self.menu('export')
                self.dismiss()
                self.act("create")
                self.field("title").fill("Unsaved observation")
        self.assertEqual(download.value.path().read_bytes(), self.raw("export"))
        expect(self.find('#modal')).to_be_visible(timeout=1000)
        expect(self.field("title")).to_have_value("Unsaved observation")

    def test_delayed_apply_preserves_editor(self):
        self.start()
        self.act("edit")
        self.field("body").fill("First revision")
        with self.delay(lambda d: d["action"] == "apply"):
            self.click("#modal .primary")
            self.dismiss()
            self.act("create")
            self.field("title").fill("Unsaved next observation")
        self.assertEqual(self.cli("show", "camera")["body"], "First revision")
        expect(self.find('#modal')).to_be_visible(timeout=1000)
        expect(self.field("title")).to_have_value("Unsaved next observation")
        self.submit(error=True)
        expect(self.field("title")).to_have_value("Unsaved next observation")

    def test_delayed_example_preserves_editor(self):
        self.start()
        url = self.p.url
        self.click("header [data-a=workspace]")
        self.menu("samples")
        with self.delay(lambda d: d["action"] == "new"):
            self.click("#modal .primary")
            self.dismiss()
            self.act("create")
            self.field("title").fill("Unsaved observation")
        expect(self.find("#toast")).to_contain_text("Workspace data", timeout=2000)
        self.assertEqual(self.p.url, url)
        expect(self.field("title")).to_have_value("Unsaved observation")

    def test_refresh_preserves_cited_revision(self):
        self.start()
        self.click('.rel[data-id="gauge"]')
        self.panel("Tide gauge", 1)
        self.cli("create", "misc", "Unrelated note")
        expect(self.find("#local")).to_contain_text("g2", timeout=9000)
        self.panel("Tide gauge", 1)
        self.act("more")
        payload = json.loads(self.download('[data-do=packet]'))
        self.assertEqual(payload["output"]["version"], 1)
        self.assertEqual(payload["output"]["payload"]["cm"], 82)

    def test_manual_refresh_keeps_snapshot_and_tab(self):
        self.start()
        self.click('.rel[data-id="gauge"]')
        self.panel("Tide gauge", 1)
        self.click('[data-tab="2"]')
        self.click("header [data-a=workspace]")
        self.menu("reload")
        expect(self.find("#panel[aria-busy=false]")).to_be_visible()
        self.panel("Tide gauge", 1)
        expect(self.find('[data-tab="2"]')).to_have_attribute("aria-pressed", "true")
        expect(self.find(".phead")).to_contain_text("Mesh uses v2")
        self.click('[data-tab="0"]')
        self.act("more")
        self.menu("path")
        self.field("target").select_option("camera")
        self.field("reverse").check()
        self.click("#modal .primary")
        expect(self.find("#modal")).to_contain_text("Inspecting gauge v1")
        self.dismiss()
        self.act("openSelected")
        self.panel("Tide gauge", 2)

    def test_live_path_is_not_a_citation_chain(self):
        self.cli("init", "--sample", "tide")
        self.cli("revise", "rule", "--data", '{"title":"New rule"}')
        self.cli("repair", "camera")
        self.start()
        self.click("#pinned [data-id=pack]")
        self.act("more")
        self.menu("path")
        self.field("target").select_option("rule")
        self.click("#modal .primary")
        expect(self.find("#modal")).to_contain_text("camera v1 → selected v2", timeout=1500)
        expect(self.find("#modal")).to_contain_text("camera v2 follows rule v2")
        self.menu("exact")
        chain = json.loads(self.find("#modal pre").inner_text())
        self.assertEqual({r["id"]: r["version"] for r in chain}["rule"], 1)

    def test_historical_shortcut(self):
        self.start()
        self.click('.rel[data-id="gauge"]')
        self.panel("Tide gauge", 1)
        self.act("pin")
        self.click('#pinned [data-id="camera"]')
        self.panel("Camera", 1)
        exact = '#pinned [data-id="gauge"][data-version="1"]'
        expect(self.find(exact)).to_contain_text("v1", timeout=1200)
        self.click(exact)
        self.panel("Tide gauge", 1)
        expect(self.find(".body")).to_contain_text("82 cm")
        self.p.reload()
        self.ready()
        self.click(exact)
        self.panel("Tide gauge", 1)
        self.act("pin")
        expect(self.find(exact)).to_have_count(0)
        self.click('#pinned [data-id="gauge"]')
        self.panel("Tide gauge", 2)

    def test_delayed_workspace_preserves_draft(self):
        self.start()
        with self.delay(lambda d: d["action"] == "spaces"):
            self.click("header [data-a=workspace]")
            self.act("create")
            self.field("title").fill("Uncommitted operator input")
        # Let response parsing and DOM work finish before reading the dialog.
        self.p.evaluate("new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
        self.assertEqual(self.find("#mtitle").inner_text(), "New record")
        expect(self.field("title")).to_have_value("Uncommitted operator input")

    def test_bounded_mesh_and_list(self):
        self.cli("init", "--sample", "glass-bay")
        ids = [f"point{i:02d}" for i in range(68)]
        ops = [dict(op="create", id=k, title="Dense point " + k[-2:]) for k in ids]
        for k in ids:
            links = [dict(to=other, version=2 if other < k else 1) for other in ids if other != k]
            ops.append(dict(op="revise", id=k, links=links))
        self.cli("apply", "-", data=json.dumps(dict(expected=1, changes=ops)).encode())
        self.start()
        expect(self.find(".vertex")).to_have_count(5)
        expect(self.find("#overflow")).to_contain_text("Center links only")
        self.act("settings")
        self.field("max").select_option("180")
        self.submit()
        expect(self.find("#overflow")).to_contain_text("5 of 85")
        self.act("search")
        self.find("#term").fill("Dense point 67")
        expect(self.find("#matches")).to_contain_text("1 match")
        self.p.keyboard.press("Enter")
        self.panel("Dense point 67", 2)
        expect(self.find(".vertex")).to_have_count(14)
        expect(self.find(".thread")).to_have_count(26)
        expect(self.find("#overflow")).to_contain_text("14 of 85")
        expect(self.find(".vertex.selected")).to_have_attribute("data-node", ids[-1])
        # All 67 inputs are cited at v2, and every other current head
        # cites v1 of the selected point. Page the two sections separately.
        for group in ("inputs", "elsewhere"):
            pager = self.find(f'[data-anchor="{group}"]')
            targets = []
            for page, text in enumerate(("1–25 / 67", "26–50 / 67", "51–67 / 67")):
                if page:
                    pager.get_by_text("Next").click()
                expect(pager).to_contain_text(text)
                entries = self.find(f'.rel[data-relation="{group}"]')
                targets += entries.evaluate_all("v=>v.map(e=>e.dataset.id)")
                if group == "elsewhere":
                    self.assertTrue(all("cites v1" in t for t in entries.all_inner_texts()))
            self.assertEqual(targets, ids[:-1])
        expect(self.find('.rel[data-relation="uses"]')).to_have_count(0)
        self.go("records")
        expect(self.find(".row")).to_have_count(50)
        displayed = self.find(".row").evaluate_all("v=>v.map(e=>e.dataset.id)")
        self.act("next")
        expect(self.find(".row")).to_have_count(35)
        displayed += self.find(".row").evaluate_all("v=>v.map(e=>e.dataset.id)")
        self.assertEqual(displayed, sorted(self.cli("export")["heads"]))

    def test_float_sibling(self):
        self.cli("init", "--sample", "glass-bay")
        self.cli("create", "meter", "Thermometer", "--data", '{"payload":{"offset":1.0,"t":2}}')
        self.start()
        self.click('[data-node="meter"] .core')
        self.panel("Thermometer", 1)
        self.act("edit")
        self.click('#modal summary:text-is("Facts, components and payload")')
        field = self.field("payload")
        field.fill(field.input_value().replace('"t": 2', '"t": 3'))
        self.submit()
        self.panel("Thermometer", 2)
        payload = self.cli("show", "meter")["payload"]
        self.assertEqual(payload, {"offset": 1.0, "t": 3})
        self.assertIs(type(payload["offset"]), float)

    def test_inspect_path(self):
        self.start()
        self.click('#pinned [data-id="pack"]')
        self.act("explain")
        self.menu("follow")
        expect(self.find(".vertex")).to_have_count(3)
        expect(self.find(".thread")).to_have_count(2)
        self.panel("Field pack", 1)
        self.act("nextStep")
        self.panel("Crew note", 1)
        self.act("nextStep")
        self.panel("Camera", 1)
        expect(self.find('[data-a=nextStep]')).to_be_disabled()
        self.act("priorStep")
        self.panel("Crew note", 1)
        self.p.keyboard.press("Escape")
        expect(self.find(".vertex")).to_have_count(17)
        self.click('#pinned [data-id="gauge"]')
        self.act("more")
        self.menu("path")
        self.field("target").select_option("pack")
        self.field("reverse").check()
        self.click("#modal .primary")
        self.menu("follow")
        expect(self.find("#context")).to_contain_text("against arrows")
        expect(self.find(".vertex")).to_have_count(4)
        self.act("nextStep")
        self.panel("Camera", 1)

    def test_baseline_compare_and_fork(self):
        self.cli("init", "--sample", "glass-bay")
        self.cli("revise", "gauge", "--base", "1", "--data", '{"payload":{"cm":82.0}}')
        self.start()
        self.go("locks")
        self.click('[data-diff="0"]')
        self.menu("pair")
        expect(self.find("#mtitle")).to_have_text("Compare revisions")
        expect(self.find("#delta pre").last).to_contain_text("82.0")
        expect(self.find("#delta h3")).to_have_count(2)
        self.field("from").select_option("2")
        self.menu("update")
        expect(self.find("#modal p").first).to_contain_text("Common ancestor v1")
        expect(self.find("#delta")).to_contain_text("103 cm")
        self.dismiss()
        self.click('#pinned [data-id="gauge"]')
        self.history(2)
        self.click('[data-tab="1"]')
        self.act("compare")
        expect(self.field("from")).to_have_value("2")
        expect(self.field("to")).to_have_value("3")


if __name__ == "__main__":
    unittest.main()
