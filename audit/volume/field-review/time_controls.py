"""Check frame comparisons and keyboard navigation on either side of 300 IDs."""
from pathlib import Path
import json
import sys
import unittest

from playwright.sync_api import expect

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "test"))
import browser


class TimeControls(browser.Browser):
    def ready_frame(self):
        expect(self.find("#reelBody")).to_have_attribute("aria-busy", "false")

    def open_time(self, changes=None, **kwargs):
        if changes:
            self.cli("init")
            self.cli("apply", "-", data=json.dumps(dict(expected=0, changes=changes)).encode())
        self.start(**kwargs)
        initial = self.raw("export")
        self.addCleanup(lambda: self.assertEqual(self.raw("export"), initial))
        self.click("#exploreTime")
        self.ready_frame()

    def test_compare_during_axis_change(self):
        self.open_time()
        expect(self.find("#frameName")).to_have_text("Tide gauge · v2")
        button = self.find("#rememberFrame")
        expect(button).to_be_enabled()
        # Hold one genuine API request across the next attempted comparison.
        with self.delay(lambda p: p.get("request", {}).get("lock") == "First survey"):
            self.click("[data-axis=lock]")
            expect(self.find("#reelBody")).to_have_attribute("aria-busy", "true")
            if button.is_enabled():
                button.click()
        self.ready_frame()
        expect(self.find("#frameName")).to_have_text("First survey")
        self.assertEqual(button.get_attribute("aria-pressed"), "false",
                         self.find("#deltaBody").text_content())
        expect(self.find("#deltaNotes")).to_be_hidden()
        # Compare within the baseline axis. Only the gauge changed.
        button.click()
        self.click("#later")
        self.ready_frame()
        expect(self.find("#deltaTitle")).to_have_text("+0 entered · −0 left · 1 changed")
        self.click("#deltaTitle")
        expect(self.find("#deltaBody")).to_contain_text("From First survey")
        expect(self.find("#deltaBody [data-record]")).to_have_attribute("data-record", "gauge")

    def test_comparison_across_renderers(self):
        # Independently vary a pin's target version, propagation, and membership.
        changes = [
            dict(op="create", id="a", title="Signal"),
            dict(op="create", id="b", title="Answer", links=[
                dict(to="a", type="uses"), dict(to="a", type="checks"),
                dict(to="a", type="quotes")]),
            dict(op="create", id="c", title="Decision"),
            dict(op="lock", name="Before"),
            dict(op="revise", id="a", title="Correction"),
            dict(op="revise", id="b", links=[dict(to="a", type="uses"),
                 dict(to="a", type="checks", version=1, propagate=True)]),
            dict(op="canon", id="c", chosen=False),
            dict(op="create", id="d", title="New case", links=[dict(to="b")]),
        ]
        self.open_time(changes)
        self.click("[data-axis=lock]")
        self.ready_frame()
        self.click("#rememberFrame")
        self.click("#later")
        self.ready_frame()
        self.click("#deltaTitle")
        expect(self.find("#deltaTitle")).to_have_text("+1 entered · −0 left · 3 changed")
        expect(self.find("#deltaBody")).to_contain_text("Visible pins +3 / −3")
        self.click('#deltaBody [data-record="c"]')
        expect(self.find("#frameDetail")).to_contain_text("No canon")
        self.click("#fullField")
        self.ready_frame()
        expect(self.find("#reelList")).to_have_value("c")
        expect(self.find("#fieldReadout")).to_contain_text("4 / 4 points")
        expect(self.find("#deltaTitle")).to_have_text("+1 entered · −0 left · 3 changed")
        self.click("#rememberFrame")
        self.click("#rememberFrame")
        self.click("#earlier")
        self.ready_frame()
        expect(self.find("#deltaTitle")).to_have_text("+0 entered · −1 left · 3 changed")
        self.click("#deltaTitle")
        expect(self.find("#deltaBody .timePin:disabled")).to_contain_text("New case")
        self.click("[data-axis=step]")
        self.ready_frame()
        expect(self.find("#deltaNotes")).to_be_hidden()

    def records(self, count, **kwargs):
        self.open_time([dict(op="create", id=f"r{i:03d}", title=f"Sample {i:03d}",
                             links=[dict(to=f"r{(i-1)//2:03d}")] if i else [])
                        for i in range(count)], **kwargs)
        expect(self.find("#fullField")).to_have_attribute("aria-pressed", "true")

    def traverse(self, start):
        picker = self.find("#reelList")
        picker.select_option(f"r{start:03d}")
        expected = list(range(start + 1, start + 25)) + list(range(start + 23, start + 13, -1))
        actual = []
        for key in ["ArrowDown"] * 24 + ["ArrowUp"] * 10:
            picker.press(key)
            actual.append(picker.input_value())
        self.assertEqual(actual, [f"r{i:03d}" for i in expected])
        expect(self.find("#frameText [data-open]")).to_have_attribute("data-open", actual[-1])

    def test_keyboard_at_cap(self):
        self.records(300)
        expect(self.find("#reelFind")).to_be_hidden()
        self.traverse(0)

    def test_long_keyboard_and_filtered_keyboard(self):
        self.records(340)
        search = self.find("#reelFind")
        expect(search).to_be_visible()
        with self.subTest(filter="all"):
            self.traverse(0)
        with self.subTest(filter="r3"):
            search.fill("r3")
            self.traverse(300)
        search.fill("Sample 339")
        self.find("#reelList").select_option("r339")
        search.fill("")
        expect(self.find("#reelList")).to_have_value("r339")
        expect(self.find("#frameText [data-open]")).to_have_attribute("data-open", "r339")

    def test_absent_match_preserves_frame(self):
        self.records(340)
        self.find("#reelFind").fill("absent")
        picker = self.find("#reelList")
        self.assertIn("No matches", picker.locator("option:checked").inner_text())
        expect(picker).to_have_value("r339")
        expect(self.find("#frameText [data-open]")).to_have_attribute("data-open", "r339")
        self.find("#reelFind").fill("r003")
        picker.select_option("r003")
        expect(self.find("#frameText [data-open]")).to_have_attribute("data-open", "r003")

    def test_mobile_change_scope(self):
        self.records(340, width=390, height=844, touch=True)
        self.find("#reelFind").fill("r115")
        self.find("#reelList").select_option("r115")
        self.find("#rememberFrame").tap()
        self.find("#fullField").tap()
        self.ready_frame()
        expect(self.find(".vertex.selected")).to_have_attribute("data-node", "r115")
        self.find("#locate").tap()
        expect(self.find("#scale")).to_have_text("160%")
        self.find("#earlier").tap()
        self.ready_frame()
        expect(self.find("#deltaTitle")).to_have_text("+0 entered · −1 left · 0 changed")
        expect(self.find("#reelList")).to_have_value("r338")
        expect(self.find(".vertex.selected")).to_have_attribute("data-node", "r338")
        self.find("#fullField").tap()
        self.ready_frame()
        expect(self.find("#fieldReadout")).to_contain_text("339 / 339 points")
        self.find("#leaveTime").tap()
        expect(self.find("#fieldReadout")).to_contain_text("340 / 340 points")


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(TimeControls(name) for name in TimeControls.__dict__
                              if name.startswith("test_"))


if __name__ == "__main__":
    unittest.main()
