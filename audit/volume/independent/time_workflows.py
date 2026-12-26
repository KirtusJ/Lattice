"""Replay from a built Lattice checkout. The target is the current directory.

Run LATTICE_CHROMIUM=/path/to/chromium python3 -B /path/to/time_workflows.py -v
Set TIME_STORE=json to repeat with the document driver. No example files used.
"""
from contextlib import contextmanager
from importlib.metadata import version
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

from playwright.sync_api import expect, sync_playwright


def span(first, last):
    return {"type": "lattice/time/v1", "start": first, "end": last}


def scenario():
    """Tied labels, parallel pins, a fork, rollback, a bad interval and a long gap."""
    return [
        dict(op="create", id="a", title="Common", body="A one", payload={"size": 1.0},
             components=[{"x": 1.0}, span(-1, 0), {"tiny": 1e-31}]),
        dict(op="create", id="b", title="Common", body="B one", role="Catalyst",
             links=[dict(to="a", type="reads"), dict(to="a", type="checks")]),
        dict(op="create", id="c", title="Witness", body="C one", role="Active",
             links=[dict(to="b")]),
        dict(op="create", id="d", title="Inverted", body="D one", components=[span(3, 2)]),
        dict(op="lock", name="Declared"),
        dict(op="revise", id="a", title="Choice", role="Active", body="A two",
             components=[span(3, 3)]),
        dict(op="canon", id="a", chosen=False),
        dict(op="lock", name="Suspended"),
        dict(op="revise", id="a", base=1, title="Fork", role="Catalyst", body="A three",
             components=[span(-7, 8)]),
        dict(op="select", id="a", version=1),
        dict(op="canon", id="a", chosen=True),
        dict(op="create", id="e", title="After", body="E one",
             components=[span(10**9, 10**9)]),
    ]


class TimeWorkflows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        api = sync_playwright().start()
        cls.addClassCleanup(api.stop)
        cls.browser = api.chromium.launch(executable_path=os.getenv("LATTICE_CHROMIUM"),
                                          args=["--disable-gpu", "--disable-dev-shm-usage"])
        cls.addClassCleanup(cls.browser.close)
        cls.store = os.getenv("TIME_STORE", "sqlite")
        if cls.store not in {"sqlite", "json"}:
            raise ValueError("TIME_STORE must be sqlite or json")
        print("Playwright", version("playwright"), "Chromium", cls.browser.version,
              "store", cls.store, file=sys.stderr, flush=True)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / ("study." + self.store)

    def cli(self, *args, data=None):
        return subprocess.check_output(
            [Path.cwd() / "lattice", "--db", self.db, *args],
            input=None if data is None else json.dumps(data).encode(), timeout=25)

    def start(self, changes=None, *, future=False, mobile=False):
        self.cli("init", "Study")
        if changes is None:
            changes = scenario()
        if changes:
            self.cli("apply", "-", data={"expected": 0, "changes": changes})
        if future:
            doc = json.loads(self.cli("export"))
            a, b, c, *rest = doc["revisions"]
            b["links"][1]["version"] = 2
            doc["revisions"] = [b, c, a, *rest]
            for record in doc["revisions"]:
                record["created"] = "2026-10-05T12:00:00Z"
            self.db = self.db.with_name("reordered." + self.store)
            self.cli("import", "-", data=doc)
        self.before = self.cli("export")
        server = subprocess.Popen([Path.cwd() / "lattice", "--db", self.db, "serve", "--port", "0"],
                                  stdout=subprocess.PIPE, text=True)

        def stop():
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()
            server.stdout.close()

        self.addCleanup(stop)
        url = server.stdout.readline().split()[-1]
        self.assertRegex(url, r"^http://127\.0\.0\.1:\d+/$")
        size = (360, 740) if mobile else (1440, 900)
        page = self.browser.new_page(viewport=dict(zip(("width", "height"), size)),
                                     is_mobile=mobile, has_touch=mobile, reduced_motion="reduce")
        self.addCleanup(page.context.close)
        page.set_default_timeout(6500)
        # Keep a periodic refresh from masking a failed explicit user action.
        page.add_init_script("localStorage.setItem('lattice.v1.settings', JSON.stringify({refresh:false}))")
        self.p, self.el, self.click = page, page.locator, page.click
        self.errors = []
        page.on("pageerror", lambda exc: self.errors.append(str(exc)))
        page.on("response", lambda r: self.errors.append(r.status) if r.status >= 500 else None)
        self.addCleanup(self.assertEqual, self.errors, [])
        page.goto(url)
        expect(self.el("#boot")).to_be_hidden()

    @contextmanager
    def delayed(self, match):
        """Hold one genuine server response while another browser action completes."""
        held = []

        def matches(request):
            return request.url.endswith("/api") and match(request.post_data_json)

        def route_request(route):
            if not held and matches(route.request):
                held.append((route, route.fetch()))
            else:
                route.continue_()

        self.p.route("**/api", route_request)
        try:
            yield
        finally:
            deadline = time.monotonic() + 3
            while not held and time.monotonic() < deadline:
                self.p.wait_for_timeout(20)
            self.assertEqual(len(held), 1, "No matching API call")
            route, response = held[0]
            self.assertTrue(response.ok)
            with self.p.expect_response(lambda r: matches(r.request)) as result:
                route.fulfill(response=response)
            self.assertEqual(result.value.body(), response.body())
            self.p.unroute("**/api", route_request)
            # Allow the browser to process the JSON and render the next paint.
            self.p.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")

    def open_time(self, frame="World tick -1"):
        self.click("#exploreTime")
        expect(self.el("#frameName")).to_have_text(frame)

    def choose(self, key, body):
        self.el("#reelList").select_option(key)
        expect(self.el("#frameText p").first).to_have_text(body)
        expect(self.el(".vertex.selected")).to_have_attribute("data-node", key)
        expect(self.el("#frameText [data-open]")).to_have_attribute("data-open", key)

    def axis(self, name):
        self.click(f'[data-axis="{name}"]')
        expect(self.el(f'[data-axis="{name}"]')).to_have_attribute("aria-pressed", "true")

    def seek(self, number, name):
        self.el("#frame").press("Home")
        for _ in range(number):
            self.el("#frame").press("ArrowRight")
        expect(self.el("#frameName")).to_have_text(name)
        expect(self.el("#reelBody")).to_have_attribute("aria-busy", "false")

    def tick(self, n):
        self.el("#worldTick").fill(str(n))
        self.el("#worldTick").press("Enter")
        expect(self.el("#frameName")).to_have_text(f"World tick {n}")

    def geometry(self):
        return self.el(".vertex").evaluate_all(
            "els => Object.fromEntries(els.map(e => [e.dataset.node, e.dataset.xyz]))")

    def test_world_ranges_and_risk(self):
        self.start()
        self.open_time()
        expect(self.el("#frameCount")).to_have_text("4 records · 3 links")
        expect(self.el("#frameInfo")).to_contain_text("invalid")
        self.assertEqual(set(self.geometry()), set("abcd"))
        initial = self.geometry()
        self.choose("d", "D one")
        expect(self.el(".frameFacts")).to_contain_text("Invalid")
        self.choose("b", "B one")
        expect(self.el(".timePin:enabled")).to_have_count(2)
        expect(self.el(".thread")).to_have_count(2)  # Parallel pins share a stroke.
        self.click("#later")
        expect(self.el("#frameName")).to_have_text("World tick 0")
        self.assertEqual(self.geometry(), initial)
        self.click("#later")
        expect(self.el("#frameName")).to_have_text("World tick 1")
        expect(self.el("#frameCount")).to_have_text("3 records · 1 links · 2 outside")
        expect(self.el(".timePin:disabled")).to_have_count(2)
        expect(self.el(".frameWarn")).to_have_count(0)
        expect(self.el(".thread")).to_have_count(1)
        self.assertEqual(self.geometry(), {k: initial[k] for k in "bcd"})
        self.click("#later")
        expect(self.el("#frameName")).to_have_text("World tick 1000000000")
        self.assertEqual(set(self.geometry()), set("bcde"))
        for t in [-10**9, 44, 999_999_999]:
            self.tick(t)
            self.assertEqual(set(self.geometry()), set("bcd"))
        self.tick(-1)
        self.assertEqual(self.geometry(), initial)
        self.click("#leaveTime")
        expect(self.el(".vertex")).to_have_count(5)
        self.assertEqual(self.cli("export"), self.before)

    def test_fork_saved_canon_rollback_and_exact_open(self):
        self.start()
        self.open_time()
        a = self.geometry()["a"]
        self.axis("step")
        self.seek(6, "Fork · v3")
        expect(self.el("#frameText")).to_contain_text("from v1")
        expect(self.el("#frameInfo")).to_contain_text("canon")
        expect(self.el("#frameText p").first).to_have_text("A three")
        expect(self.el("#frameDetail .frameMeta")).to_contain_text("Catalyst")
        self.assertEqual(self.geometry()["a"], a)
        self.choose("b", "B one")
        expect(self.el(".frameWarn")).to_have_text("Check inputs")
        expect(self.el(".timePin").first).to_contain_text("shows v3")
        self.choose("c", "C one")
        expect(self.el(".frameWarn")).to_have_text("Upstream change")
        self.axis("lock")
        expect(self.el("#frameName")).to_have_text("Declared")
        self.choose("a", "A one")
        self.click("#later")
        expect(self.el("#frameName")).to_have_text("Suspended")
        expect(self.el("#frameText p").first).to_have_text("A two")
        expect(self.el(".frameFacts")).to_contain_text("No canon")
        expect(self.el(".thread.stale")).to_have_count(1)
        self.click("#later")
        expect(self.el("#frameName")).to_have_text("Live selection")
        expect(self.el("#frameText p").first).to_have_text("A one")
        expect(self.el(".frameFacts")).not_to_contain_text("No canon")
        expect(self.el(".thread.stale")).to_have_count(0)
        self.assertEqual(self.geometry()["a"], a)
        self.axis("step")
        self.seek(6, "Fork · v3")
        self.click("#frameText [data-open]")
        expect(self.el(".phead h2")).to_have_text("Fork")
        expect(self.el(".phead .mono")).to_have_text("v3")
        expect(self.el(".vertex.selected")).to_have_attribute("aria-label", "Common, Seed, version 1")
        self.assertEqual(self.cli("export"), self.before)

    def test_future_pin_does_not_borrow_visible_older_version(self):
        self.start(future=True)
        self.open_time()
        self.axis("step")
        self.seek(0, "Before the first revision")
        expect(self.el(".vertex")).to_have_count(0)
        expect(self.el("#reelStatus")).to_be_visible()
        self.click("#later")
        expect(self.el("#frameName")).to_have_text("Common · v1")
        self.choose("b", "B one")
        expect(self.el(".timePin:disabled")).to_have_count(2)
        expect(self.el(".frameWarn")).to_have_text("Check inputs")
        self.click("#later")
        expect(self.el("#frameName")).to_have_text("Witness · v1")
        expect(self.el(".frameWarn")).to_have_text("Upstream change")
        self.click("#later")
        expect(self.el("#frameText p").first).to_have_text("A one")
        self.choose("b", "B one")
        expect(self.el(".timePin:enabled")).to_have_text("a · v1reads")
        expect(self.el(".timePin:disabled")).to_contain_text("checks · outside frame")
        expect(self.el("#frameCount")).to_have_text("3 records · 2 links · 1 outside")
        self.seek(5, "Choice · v2")
        self.choose("b", "B one")
        expect(self.el(".timePin:enabled")).to_have_count(2)
        expect(self.el(".thread.stale")).to_have_count(1)
        self.assertEqual(self.cli("export"), self.before)

    def test_late_slice_and_late_detail_cannot_replace_newer_frame(self):
        self.start()
        self.open_time()
        expect(self.el("#frameText p").first).to_have_text("A one")
        with self.delayed(lambda x: x.get("request", {}).get("tick") == 0):
            self.click("#later")
            self.axis("step")
            expect(self.el("#frameText p").first).to_have_text("E one")
        expect(self.el("#frameName")).to_have_text("After · v1")
        with self.delayed(lambda x: x["action"] == "timeDetail" and x["id"] == "a" and x["version"] == 3):
            self.click("#earlier")
            expect(self.el("#frameName")).to_have_text("Fork · v3")
            self.click("#earlier")
            expect(self.el("#frameText p").first).to_have_text("A two")
        expect(self.el("#frameText p").first).to_have_text("A two")
        expect(self.el("#frameText [data-open]")).to_have_attribute("data-rev", "2")
        self.assertEqual(self.cli("export"), self.before)

    def test_camera_dock(self):
        self.start()
        self.click("#cameraTools [data-a=plus]")
        expect(self.el("#scale")).to_have_text("125%")
        self.open_time()
        expect(self.el("#scale")).to_have_text("100%")
        self.click("#cameraTools [data-a=plus]")
        self.assertEqual(self.el("#scale").inner_text(), "125%")
        self.click("#cameraTools [data-a=minus]")
        self.assertEqual(self.el("#scale").inner_text(), "100%")
        self.click("#cameraTools [data-a=plus]")
        self.click("#cameraTools .ib[data-a=fit]")
        self.assertEqual(self.el("#scale").inner_text(), "100%")
        self.click("#leaveTime")
        expect(self.el("#scale")).to_have_text("125%")

    def first_revision(self):
        self.start()
        self.open_time()
        self.axis("step")
        self.seek(1, "Common · v1")
        expect(self.el("#frameText p").first).to_have_text("A one")
        expect(self.el(".vertex")).to_have_count(1)

    def external_change(self, seek_again):
        self.first_revision()
        self.cli("revise", "a", "--title", "Current", "--body", "A four")
        if seek_again:
            self.click("#later")
            expect(self.el("#frameName")).to_contain_text("Unavailable")
        self.click("#leaveTime")
        expect(self.el("#timeRoom")).to_be_hidden()
        expect(self.el("#local")).to_contain_text("g2", timeout=3000)
        expect(self.el(".vertex")).to_have_count(5)
        expect(self.el(".vertex.selected")).to_have_attribute("aria-label", "Current, Seed, version 4")
        expect(self.el(".phead h2")).to_have_text("Current")

    def test_back_recovers_after_generation_conflict(self):
        self.external_change(True)

    def test_back_sees_external_change_even_without_seek(self):
        self.external_change(False)

    def test_recenter_never_leaves_previous_open_action_active(self):
        self.start([dict(op="create", id=f"d{i:02}", title=f"Plot {i:02}", body=f"Card {i:02}")
                    for i in range(45)])
        self.open_time("Plot 44 · v1")
        expect(self.el("#frameText p").first).to_have_text("Card 44")
        expect(self.el(".vertex")).to_have_count(40)
        with self.delayed(lambda x: x["action"] == "volume" and "d43" in x["ids"]):
            self.el("#reelList").select_option("d43")
            expect(self.el("#reelList")).to_have_value("d43")
            stale = self.el('#frameText [data-open="d44"]:visible:enabled')
            if stale.count():
                stale.click()
                expect(self.el("#panel")).to_contain_text("Card 44")
                self.fail("Picker d43 opened the previous card d44 during recenter")
        expect(self.el("#frameText p").first).to_have_text("Card 43")
        expect(self.el("#frameText [data-open]")).to_have_attribute("data-open", "d43")

    def test_historical_open_never_presents_wrong_version(self):
        self.start()
        self.open_time()
        self.axis("step")
        self.seek(6, "Fork · v3")
        expect(self.el("#frameText p").first).to_have_text("A three")
        with self.delayed(lambda x: x["action"] == "volume"):
            self.click("#frameText [data-open]")
            # Distinguish a loading placeholder from an actionable wrong version.
            self.p.wait_for_function("""() => document.querySelector('#panel .phead')
                || document.querySelector('#timeRoom[open] [role=status]:not([hidden])')""")
            wrong = self.el("#panel .phead .mono:visible")
            if wrong.count():
                self.assertEqual(wrong.inner_text(), "v3")
        expect(self.el(".phead .mono")).to_have_text("v3")

    def test_delayed_live_layout_cannot_overwrite_newer_choice(self):
        self.newer_choice("volume")

    def test_delayed_live_state_cannot_overwrite_newer_choice(self):
        self.newer_choice("state")

    def newer_choice(self, action):
        self.start()
        self.open_time()
        self.axis("step")
        self.seek(6, "Fork · v3")
        expect(self.el("#frameText p").first).to_have_text("A three")
        with self.delayed(lambda x: x["action"] == action):
            self.click("#frameText [data-open]")
            expect(self.el("#timeRoom")).to_be_hidden()
            if action == "volume":
                expect(self.el("#panel .phead")).to_be_visible()
            self.click('[data-page="records"]')
            self.click('.row[data-id="b"]')
            expect(self.el("#panel")).to_contain_text("B one")
        expect(self.el("#panel[aria-busy=false]")).to_be_visible()
        self.assertIn("B one", self.el("#panel").inner_text())


    def test_reenter_while_switching_from_saved_selection_to_live(self):
        self.start()
        self.click('[data-page="locks"]')
        self.click('[data-lock="1"]')
        expect(self.el('[data-a="live"]')).to_be_visible()
        expect(self.el(".phead h2")).to_have_text("Choice")
        expect(self.el(".vertex")).to_have_count(4)
        with self.delayed(lambda x: x["action"] == "state"):
            self.click('[data-a="live"]')
            self.open_time()
        self.click("#leaveTime")
        expect(self.el('[data-a="live"]')).to_have_count(0)
        expect(self.el(".vertex")).to_have_count(5, timeout=3000)
        expect(self.el(".vertex.selected")).to_have_attribute("aria-label", "Common, Seed, version 1")
        expect(self.el("#panel")).to_have_attribute("aria-busy", "false")
        expect(self.el(".phead h2")).to_have_text("Common")
        self.assertEqual(self.cli("export"), self.before)

    def test_reenter_while_opening_exact_version_never_strands_inspector(self):
        self.start()
        self.open_time()
        self.axis("step")
        self.seek(6, "Fork · v3")
        expect(self.el("#frameText p").first).to_have_text("A three")
        with self.delayed(lambda x: x["action"] == "state"):
            self.click("#frameText [data-open]")
            self.open_time()
        self.click("#leaveTime")
        expect(self.el(".vertex")).to_have_count(5)
        expect(self.el("#panel")).to_have_attribute("aria-busy", "false", timeout=3000)
        expect(self.el(".phead h2")).to_be_visible()
        self.assertEqual(self.cli("export"), self.before)

    def test_edit_clear_and_reject_invalid_span_without_changing_other_data(self):
        self.start()

        def write(a, b, reject=False):
            self.click('#panel [data-a="edit"]')
            expect(self.el("#modal")).to_be_visible()
            expect(self.el('[name="tick0"]')).to_be_visible()
            self.el('[name="tick0"]').fill(a)
            self.el('[name="tick1"]').fill(b)
            self.click("#modal .primary")
            if reject:
                expect(self.el("#error")).to_be_visible()
                self.p.keyboard.press("Escape")
            expect(self.el("#modal")).to_be_hidden()

        write("6", "1", reject=True)
        write("", "2", reject=True)
        self.assertEqual(self.cli("export"), self.before)
        write("-1000000000", "1000000000")
        expect(self.el("#local")).to_contain_text("g2")
        doc = json.loads(self.cli("export"))
        self.assertEqual(doc["revisions"][:-1], json.loads(self.before)["revisions"])
        current = doc["revisions"][-1]
        self.assertEqual(current["parent"], 1)
        self.assertEqual(current["components"], [{"x": 1.0}, span(-10**9, 10**9), {"tiny": 1e-31}])
        self.assertIs(type(current["components"][0]["x"]), float)
        self.assertIs(type(current["payload"]["size"]), float)
        self.open_time("World tick -1000000000")
        expect(self.el("#frameText p").first).to_have_text("A one")
        self.tick(10**9)
        expect(self.el("#frameText [data-open]")).to_have_attribute("data-rev", "4")
        self.click("#leaveTime")
        expect(self.el(".vertex")).to_have_count(5)
        write("", "")
        expect(self.el("#local")).to_contain_text("g3")
        doc2 = json.loads(self.cli("export"))
        self.assertEqual(doc2["revisions"][:-1], doc["revisions"])
        self.assertEqual(doc2["revisions"][-1]["components"], [{"x": 1.0}, {"tiny": 1e-31}])

    def test_animation_stops_on_manual_seek_and_exit(self):
        self.start()
        self.open_time()
        self.click("#playTime")
        expect(self.el("#frameName")).to_have_text("World tick 0")
        expect(self.el("#frameName")).to_have_text("World tick 1", timeout=4500)
        self.click("#earlier")
        expect(self.el("#playTime")).to_have_attribute("aria-label", "Play")
        expect(self.el("#frameName")).to_have_text("World tick 0")
        self.p.wait_for_timeout(1650)  # one nominal 1.25 s playback interval plus margin
        self.assertEqual(self.el("#frameName").inner_text(), "World tick 0")
        self.click("#playTime")
        expect(self.el("#frameName")).to_have_text("World tick 1")
        self.p.keyboard.press("Escape")
        expect(self.el("#timeRoom")).to_be_hidden()
        expect(self.el(".vertex")).to_have_count(5)
        self.p.wait_for_timeout(1650)
        self.assertEqual(self.el(".vertex").count(), 5)
        self.assertEqual(self.cli("export"), self.before)

    def test_saved_selection_roundtrip_and_live_reference(self):
        self.start()
        self.click('[data-page="locks"]')
        self.click('[data-lock="1"]')
        expect(self.el(".phead h2")).to_have_text("Choice")
        self.open_time("Suspended")
        expect(self.el(".frameFacts")).to_contain_text("No canon")
        self.axis("tick")
        expect(self.el("#frameName")).to_have_text("World tick -1")
        expect(self.el("#frameText p").first).to_have_text("A one")
        self.tick(10**9)
        self.choose("e", "E one")
        self.click("#leaveTime")
        expect(self.el(".vertex")).to_have_count(4)
        expect(self.el("[data-a=live]")).to_contain_text("Suspended")
        expect(self.el(".phead h2")).to_have_text("Choice")
        expect(self.el(".phead .mono")).to_have_text("v2")
        self.assertEqual(self.cli("export"), self.before)

    def test_field_follows_frame_and_returns_to_bounded_graph(self):
        self.start()
        if not self.el("#fullField").count():
            self.skipTest("This build predates the Field control.")
        self.open_time()
        self.click("#fullField")
        expect(self.el("#fieldReadout")).to_contain_text("4 / 4")
        self.tick(1)
        expect(self.el("#fieldReadout")).to_contain_text("3 / 3")
        self.el("#reelList").select_option("b")
        expect(self.el("#frameText p").first).to_have_text("B one")
        expect(self.el(".timePin:disabled")).to_have_count(2)
        self.axis("step")
        self.seek(0, "Before the first revision")
        expect(self.el("#fieldReadout")).to_contain_text("0 / 0")
        self.seek(6, "Fork · v3")
        expect(self.el("#fieldReadout")).to_contain_text("4 / 4")
        self.click("#fullField")
        expect(self.el("#fieldReadout")).to_be_hidden()
        expect(self.el(".vertex")).to_have_count(4)
        expect(self.el(".vertex.selected")).to_have_attribute("data-node", "a")
        expect(self.el("#frameText p").first).to_have_text("A three")
        self.assertEqual(self.cli("export"), self.before)

    def test_mobile_pan_survives_same_viewport_seek(self):
        self.start(mobile=True)
        self.open_time()
        expect(self.el("#frameText p").first).to_have_text("A one")
        self.p.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")

        def camera():
            return self.p.evaluate("""() => {
                const world = document.getElementById('world')
                const canvas = document.getElementById('canvas')
                return [canvas.clientWidth, canvas.clientHeight, world.getAttribute('transform')]
            }""")

        def pan():
            size = self.el("#canvas").bounding_box()
            x, y = size["x"] + 30, size["y"] + size["height"] / 2
            self.p.keyboard.down("Shift")
            self.p.mouse.move(x, y)
            self.p.mouse.down()
            self.p.mouse.move(x + 90, y, steps=5)
            self.p.mouse.up()
            self.p.keyboard.up("Shift")

        start = camera()
        pan()
        moved = camera()
        self.assertNotEqual(start[2], moved[2])
        with self.delayed(lambda x: x.get("request", {}).get("tick") == 0):
            self.click("#later")
            expect(self.el("#reelBody")).to_have_attribute("aria-busy", "true")
            self.p.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
        expect(self.el("#frameText p").first).to_have_text("A one")
        expect(self.el("#frameName")).to_have_text("World tick 0")
        self.p.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
        self.assertEqual(camera(), moved)


if __name__ == "__main__":
    unittest.main()
