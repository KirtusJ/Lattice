"""Repeated Escape should keep a draft. Discard must be deliberate."""
import unittest

from playwright.sync_api import expect
import browser


class Draft(browser.Browser):
    def test_discard_and_keep(self):
        self.start(welcome=True)
        self.click("[data-add='1']")
        self.field('title').fill("Proof titles")
        self.p.keyboard.press("Escape")
        expect(self.find("#draftPrompt [data-do=keep]")).to_be_focused()
        self.p.keyboard.press("Escape")
        expect(self.field("title")).to_have_value("Proof titles")
        self.click("#modal .foot [data-do=cancel]")
        self.click("#draftPrompt [data-do=keep]")
        expect(self.field("title")).to_have_value("Proof titles")
        self.click("#modal [aria-label=Close]")
        self.click("#draftPrompt [data-do=discard]")
        expect(self.find("#modal")).to_be_hidden()
        expect(self.find("[data-card]")).to_have_count(7)
        self.click('[data-card=proof] .workTitle')
        self.act("edit")
        self.field("body").fill("Friday at 7 pm")
        self.p.keyboard.press("Escape")
        self.click("#draftPrompt [data-do=keep]")
        expect(self.field("body")).to_have_value("Friday at 7 pm")
        self.submit()
        expect(self.find("#panel")).to_contain_text("Friday at 7 pm")

    def test_baseline_focus(self):
        self.start(welcome=True)
        self.click("#board [data-a=lock]")
        self.field('name').fill("Before sending")
        self.field('name').press("Enter")
        expect(self.find("#modal")).to_be_hidden()
        expect(self.find("#board [data-a=lock]")).to_be_focused()


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(Draft(k) for k in Draft.__dict__ if k.startswith("test_"))


if __name__ == "__main__":
    unittest.main()
