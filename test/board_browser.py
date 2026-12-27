"""Optional live board checks. Run python3 test/board_browser.py -v after make all."""
import json
import os
from pathlib import Path
import unittest

from playwright.sync_api import expect
import browser


class Board(browser.Browser):
    def launch(self, **opts):
        self.start(welcome=True, **opts)
        expect(self.find("#name")).to_have_text("First Light")
        expect(self.find("#board")).to_be_visible()

    def capture(self, name):
        folder = os.environ.get("LATTICE_BOARD_CAPTURES")
        if folder:
            self.click("#heading")
            self.p.mouse.move(0, 0)
            expect(self.find("#toast")).to_be_empty()
            self.p.evaluate("document.fonts.ready")
            self.p.screenshot(path=Path(folder) / (name + ".png"))

    def card(self, key, lane=None):
        el = self.find(f'[data-card="{key}"]')
        expect(el).to_have_count(1)
        if lane is not None:
            expect(self.find(f'[data-lane="{lane}"] [data-card="{key}"]')).to_be_visible()
        return el

    def move(self, key, destination):
        button = self.card(key).locator("[data-move]")
        button.focus()
        self.p.keyboard.press("Enter")
        expect(self.field("status")).to_be_focused()
        self.field("status").select_option(destination)
        self.find("#modal .primary").press("Enter")
        expect(self.find("#modal")).to_be_hidden()
        expect(self.card(key).locator(".workTitle")).to_be_focused()

    def lock_board(self, name):
        self.act("lock")
        self.field("name").fill(name)
        self.submit()
        expect(self.find("#boardBaseline")).to_contain_text(name)
        expect(self.find("#board [data-a=lock]")).to_be_focused()

    def open_board(self, index):
        self.find("#boardBaseline").select_option(str(index))
        expect(self.find("#boardBaseline")).to_have_value(str(index))
        expect(self.find("#boardBaseline")).to_be_focused()
        if index == "":
            expect(self.find("[data-a=live]")).to_have_count(0)
        else:
            expect(self.find("[data-a=live]")).to_be_visible()
            expect(self.find("#board [data-move]")).to_have_count(0)
            expect(self.find("[data-a=addWork]")).to_be_hidden()

    def test_taylor_moves_and_baselines(self):
        self.launch()
        expect(self.find("[data-card]")).to_have_count(7)
        self.card("send", 0)
        expect(self.card("proof", 2)).to_contain_text("1 Disagree")
        expect(self.find("#count-review")).to_have_text("2")
        self.capture("opening")
        self.card("proof").locator(".workTitle").click()
        self.panel("Check the invitation", 1)
        expect(self.find("#panel")).to_contain_text("Disagree")
        self.capture("inspect")
        self.act("close")
        self.move("send", "Done")
        self.card("send", 3)
        self.lock_board("B1")
        self.move("send", "In review")
        self.card("send", 2)
        self.lock_board("B2")
        self.p.reload()
        self.ready()
        self.card("send", 2)
        self.open_board(1)
        expect(self.card("send", 3)).to_contain_text("Live · In review · v3")
        self.p.set_viewport_size(dict(width=1440, height=1040))
        self.capture("earlier")
        self.p.set_viewport_size(dict(width=1440, height=900))
        self.click("#board [data-diff]")
        expect(self.find("#modal")).to_contain_text("1 version change")
        self.dismiss()
        self.open_board(2)
        self.card("send", 2)
        self.open_board(0)
        expect(self.card("proof")).not_to_contain_text("Disagree")
        expect(self.card("send", 0)).not_to_contain_text("Upstream change")
        self.open_board("")
        self.move("proof", "Done")
        proof = self.card("proof", 3)
        expect(proof).not_to_contain_text("Disagree")
        expect(proof).to_contain_text("Pinned v1 · selected v2")
        expect(self.card("send", 2)).to_contain_text("Pinned v1 · selected v2")
        self.go("review")
        expect(self.find('.row[data-id="timing"]')).to_have_count(0)
        self.act("historyQueue")
        expect(self.find('.row[data-id="timing"]')).to_have_count(1)
        for key in ("send", "proof"):
            current, original = self.cli("show", key), self.cli("show", key, "--version", "1")
            for field in ("links", "role", "components", "payload", "title", "body"):
                self.assertEqual(current[field], original[field])
        self.assertEqual(self.cli("show", "timing")["links"][0]["version"], 1)
        self.assertEqual(self.cli("show", "room")["version"], 2)

    def test_add_and_pin(self):
        self.db = self.folder / "work.json"
        self.launch()
        self.click("[data-add='1']")
        self.field("title").fill("Notify <screen> & print team")
        self.field("owner").fill("Ada Lovelace")
        self.field("body").fill("Check the booking")
        self.find("#boardFind").fill("Gallery booking")
        self.find("#boardFind").press("Enter")
        expect(self.field("input")).to_be_focused()
        self.submit(error=True)
        expect(self.find("#error")).to_contain_text("Choose an input or clear")
        self.assertEqual(self.cli("summary")["generation"], 1)
        self.field("input").select_option("room")
        expect(self.find("#error")).to_be_empty()
        expect(self.find("#boardMatches")).to_contain_text("Will pin Gallery booking · room v2")
        self.submit()
        item = self.find("[data-lane='1'] article").filter(has_text="Notify <screen>")
        expect(item).to_be_visible()
        expect(item.locator("screen")).to_have_count(0)
        key = item.get_attribute("data-card")
        r = self.cli("show", key)
        self.assertEqual(r["facts"], {"owner": "Ada Lovelace", "status": "In progress"})
        self.assertEqual(r["links"], [dict(to="room", version=2, type="uses", propagate=False)])
        self.move(key, "Done")
        self.card(key, 3).locator(".workInput").click()
        self.panel("Gallery booking", 2)
        self.act("close")
        expect(self.card(key).locator(".workInput")).to_be_focused()
        self.card("proof").locator(".workInput").press("Enter")
        self.panel("Gallery booking", 1)
        expect(self.find("#panel")).to_contain_text("Friday at 6 pm")
        self.act("openSelected")
        self.panel("Gallery booking", 2)
        expect(self.find("#panel")).to_contain_text("7 pm")

    def test_search_without_match(self):
        self.launch()
        self.act("addWork")
        self.field("title").fill("Unlinked")
        self.find("#boardFind").fill("No such gallery")
        self.find("#boardFind").press("Enter")
        expect(self.field("input")).to_be_focused()
        expect(self.find("#boardMatches")).to_contain_text("No matching records")
        self.submit(error=True)
        self.find("#boardFind").fill("")
        expect(self.find("#error")).to_be_empty()
        self.submit()
        expect(self.card("work-1")).to_contain_text("Unlinked")
        self.assertEqual(self.cli("show", "work-1")["links"], [])

    def test_replacement_after_read(self):
        self.db = self.folder / "live.json"
        self.launch()
        replacement = self.folder / "replacement.json"
        other = self.cli("export")
        other["name"] = "New project"
        self.cli("import", "-", db=replacement, data=json.dumps(other).encode())
        expected = self.raw("export", db=replacement)
        self.click('[data-move="proof"]')
        with self.delay(lambda d: d["action"] == "apply"):
            with self.p.expect_request(lambda r: r.url.endswith("/api") and r.post_data_json["action"] == "apply"):
                self.click("#modal .primary")
            expect(self.field("status")).to_be_disabled()
            replacement.replace(self.db)
        expect(self.find("#error")).to_be_visible()
        expect(self.field("status")).to_be_enabled()
        self.assertEqual(self.raw("export"), expected)

    def test_citation_change_is_visible(self):
        self.launch()
        self.card("proof").locator(".workTitle").click()
        self.act("repair")
        expect(self.find("#modal .pinDiff")).to_contain_text("7 pm")
        self.submit()
        self.panel("Check the invitation", 2)
        expect(self.card("proof", 2)).to_contain_text("Citations changed")
        expect(self.card("proof")).not_to_contain_text("Disagree")
        expect(self.card("proof").locator(".workInput")).to_have_attribute("data-version", "2")
        self.assertEqual(self.cli("show", "proof")["body"], self.cli("show", "proof", "--version", "1")["body"])
        self.move("proof", "Done")
        expect(self.card("proof", 3)).to_contain_text("Citations changed")
        self.panel("Check the invitation", 3)
        expect(self.find("#panel")).to_contain_text("Citations changed")
        self.act("edit")
        self.field("body").fill("The proof now says Friday at 7 pm.")
        self.submit()
        self.panel("Check the invitation", 4)
        expect(self.card("proof", 3)).not_to_contain_text("Citations changed")

    def test_stale_move_rejected(self):
        self.launch()
        self.click('[data-move="proof"]')
        self.cli("canon", "proof", "no")
        self.submit(error=True)
        self.assertEqual(self.cli("show", "proof")["version"], 1)
        self.dismiss()
        self.p.reload()
        self.ready()
        expect(self.card("proof")).to_contain_text("No canon")
        expect(self.card("proof").locator("[data-move]")).to_have_count(0)
        expect(self.card("proof")).not_to_contain_text("Disagree")
        self.card("proof").locator(".workTitle").click()
        self.act("more")
        self.menu("canon")
        expect(self.card("proof")).to_contain_text("1 Disagree")
        self.move("proof", "Done")
        self.card("proof", 3)
        self.cli("select", "proof", "1")
        self.p.reload()
        self.ready()
        expect(self.card("proof", 2)).to_contain_text("1 Disagree")

    def test_drag_confirm_and_cancel(self):
        self.launch()
        before = self.cli("summary")
        self.card("proof").drag_to(self.find('[data-lane="3"]'))
        expect(self.field("status")).to_have_value("Done")
        self.dismiss()
        self.card("proof", 2)
        self.assertEqual(self.cli("summary"), before)
        self.card("proof").drag_to(self.find('[data-lane="1"]'))
        expect(self.field("status")).to_have_value("In progress")
        self.submit()
        self.card("proof", 1)

    def test_mobile_and_light(self):
        self.launch(width=390, height=844, touch=True)
        self.act("settings")
        self.field("theme").select_option("light")
        self.submit()
        expect(self.find("html")).to_have_attribute("data-theme", "light")
        self.capture("portrait")
        self.p.set_viewport_size(dict(width=1440, height=900))
        self.capture("light")
        self.p.set_viewport_size(dict(width=390, height=844))
        self.card("proof").locator(".workTitle").tap()
        self.panel("Check the invitation", 1)
        self.act("close")
        self.card("proof").locator("[data-move]").tap()
        self.field("status").select_option("Done")
        self.submit()
        self.card("proof", 3)
        for width in (320, 390, 540, 800, 1024, 1240, 1440):
            self.p.set_viewport_size(dict(width=width, height=844))
            for selector in ("#board", "header", ".stage-head", ".lanes"):
                self.assertLessEqual(self.find(selector).evaluate("b => b.scrollWidth - b.clientWidth"),
                                     1, (selector, width))

    def test_empty_board(self):
        self.cli("init")
        self.start(width=360, height=640, touch=True)
        expect(self.find("#board")).to_contain_text("Start with one task")
        self.go("mesh")
        expect(self.find("#empty")).to_be_visible()
        self.go("board")
        self.act("addWork")
        self.field("title").fill("First task")
        self.submit()
        expect(self.find("[data-card]")).to_contain_text("First task")
        self.go("mesh")
        expect(self.find("#map")).to_be_visible()

    def test_crowded_and_unknown_status(self):
        self.cli("init")
        batch = [dict(op="create", id=f"task{i:03d}", kind="Work item", title="Z"*160,
                      facts=dict(status="To do", owner="N"*80)) for i in range(101)]
        batch.append(dict(op="create", id="unknown", title="Legacy", kind="Work item",
                          facts=dict(status=["Done"], extra=[1.0, -0.0, {"status": "inside"}])))
        self.cli("apply", "-", data=json.dumps(dict(expected=0, changes=batch)).encode())
        self.start()
        expect(self.find('[data-lane="0"] article')).to_have_count(20)
        self.find("#findWork").fill("TaSk100")
        expect(self.find("[data-card]")).to_have_count(1)
        self.card("task100", 0)
        self.find("#findWork").fill("")
        self.card("unknown", 4)
        self.move("unknown", "In progress")
        self.card("unknown", 1)
        self.assertIn(b'-0.0', self.raw("show", "unknown"))
        self.assertEqual(json.dumps(self.cli("show", "unknown")["facts"]["extra"]),
                         '[1.0, -0.0, {"status": "inside"}]')
        for _ in range(5):
            self.click("[data-step='1']")
        self.card("task100", 0)
        self.move("task100", "Done")
        self.card("task100", 3)
        self.move("task100", "To do")
        self.card("task100", 0)


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(Board(k) for k in Board.__dict__ if k.startswith("test_"))


if __name__ == "__main__":
    unittest.main()
