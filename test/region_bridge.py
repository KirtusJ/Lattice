"""Optional interactive transition checks between the workbench and Regions."""
from pathlib import Path
import re
import unittest
from urllib.parse import urlsplit, parse_qs

from playwright.sync_api import expect
import browser


class Bridge(browser.Browser):
    def test_handoff(self):
        self.cli("import", Path(__file__).resolve().parents[1] / "examples/Coast.json")
        self.start()
        page = self.p
        root = page.url
        self.act("regions")
        expect(self.find("#title")).to_contain_text("Coast")
        self.find("#items button").filter(has_text="Pacific coast").click()
        self.find("#items button").filter(has_text="Canopy recovery").click()
        link = self.find("#live")
        expect(link).to_be_visible()
        query = parse_qs(urlsplit(link.get_attribute("href")).query)
        self.assertEqual(query["record"], ["survey-0"])
        self.assertRegex(query["snapshot"][0], r"^[0-9a-f]{64}$")
        stale = root.rstrip("/") + link.get_attribute("href")
        link.click()
        expect(self.find("#panel")).to_contain_text("Canopy recovery")
        expect(page).to_have_url(re.compile(r"/\?space=main$"))
        # Confirm replacement against the same generation, not just an append.
        other = self.folder / "replacement.sqlite"
        self.cli("import", Path(__file__).resolve().parents[1] / "examples/Coast.json", db=other)
        import json
        # Use the CLI to install a different canonical export with the same IDs.
        source = self.cli("export", db=other)
        source["name"] = "Second coast"
        path = self.folder / "second.json"
        path.write_text(json.dumps(source), encoding="utf-8")
        replacement = self.folder / "second.sqlite"
        self.cli("import", path, db=replacement)
        replacement.replace(self.db)
        page.goto(stale)
        expect(self.find("#boot")).to_contain_text("Workspace changed")
        expect(self.find("#panel")).to_be_empty()
        self.find("#boot a").click(timeout=2000)
        self.ready()
        expect(self.find("#name")).to_contain_text("Second coast")

    def test_missing_record(self):
        self.cli("import", Path(__file__).resolve().parents[1] / "examples/Coast.json")
        self.start()
        snapshot = self.cli("regions")["snapshot"]
        self.p.goto(self.p.url+"?space=main&record=absent&snapshot="+snapshot)
        expect(self.find("#boot")).to_contain_text("Record unavailable", timeout=2000)
        expect(self.find("#boot a")).to_be_visible()
        expect(self.find("#panel")).to_be_empty()


def load_tests(loader, tests, pattern):
    return unittest.TestSuite([Bridge("test_handoff"), Bridge("test_missing_record")])


if __name__ == "__main__":
    unittest.main()
