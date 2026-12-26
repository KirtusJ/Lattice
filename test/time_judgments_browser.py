"""Run with python3 -B test/time_judgments_browser.py -v after make all."""
from pathlib import Path
import unittest

import browser
from playwright.sync_api import expect


class TimeJudgments(browser.Browser):
    def test_branch_warning_in_time(self):
        self.cli("init")
        self.cli("apply", "-", data=Path(__file__).with_name("time_judgments.json").read_bytes())
        saved = self.raw("export")
        self.start()
        self.click("#exploreTime")

        def check(version, invalid):
            expect(self.find("#reelBody")).to_have_attribute("aria-busy", "false")
            self.find("#reelList").select_option("check")
            expect(self.find("#frameText [data-open=check]")).to_have_attribute("data-rev", str(version))
            expect(self.find("#frameText .frameWarn")).to_have_count(int(invalid))
            if invalid:
                expect(self.find("#frameText .frameWarn:visible")).to_contain_text("Review binding is invalid")

        check(4, False)
        self.click("#later")
        check(4, False)
        expect(self.find("#frameText .timePin")).to_be_disabled()  # Subject outside this tick.
        self.click("[data-axis=step]")
        check(5, True)
        self.find("#frame").press("Home")
        expect(self.find("#frameName")).to_have_text("Before the first revision")
        self.click("#later")
        expect(self.find("#frameText p")).to_have_text("Poppy")
        expect(self.find("#frameDetail")).not_to_contain_text("Reviewed")
        self.click("[data-axis=lock]")
        check(1, False)
        self.click("#later")
        check(3, True)  # The pin matches again but the parent was detached.
        expect(self.find("#frameText p")).to_have_text("Matches <Poppy>.")
        self.click("#frameText [data-open=check]")
        self.panel("Reviewed · Swatch v1", 3)
        expect(self.find("#panel .pinNotice").first).to_contain_text("Review binding is invalid")
        self.assertEqual(self.raw("export"), saved)


if __name__ == "__main__":
    unittest.main(defaultTest="TimeJudgments.test_branch_warning_in_time")
