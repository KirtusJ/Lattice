"""Repeat the visible first-use investigation with the supplied historical workspace."""
import sys
import unittest
from pathlib import Path
from playwright.sync_api import expect

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "test"))
import browser


class Notebook(browser.Browser):
    def test_investigation(self):
        self.cli("import", str(source))
        self.start()
        saved = self.raw("export")
        self.act("search")
        self.find("#term").fill("README.command-line")
        self.click("#results [data-do=pick][data-index='0']")
        self.panel("Command line", 1)
        self.act("more")
        self.menu("handoff")
        expect(self.find("#citeCount")).to_contain_text("50 of 50")
        self.find("#findCitation").fill("Choose a time view")
        expect(self.find("#citeCount")).to_contain_text("0 of 50")
        expect(self.find(".citations .citation")).to_have_count(0)
        self.find("#findCitation").fill("docs.integration v1")
        expect(self.find(".citations .citation")).to_have_count(1)
        expect(self.find(".citations")).to_contain_text("Selected v2")
        self.find("#findCitation").fill("")
        expect(self.find("#citeCount")).to_contain_text("50 of 50")
        self.dismiss()
        self.go("locks")
        self.click("[data-diff='0']")
        self.find("#compareWith").select_option("1")
        expect(self.find("#comparisonCounts")).to_contain_text("60 new · 0 removed · 20 version changes")
        self.find("#compareWith").select_option("0")
        expect(self.find("#comparisonCounts")).to_contain_text("0 changed selections")
        self.dismiss()
        self.assertEqual(saved, self.raw("export"))


if __name__ == "__main__":
    source = Path(sys.argv.pop(1)).resolve()
    unittest.main(defaultTest="Notebook.test_investigation")
