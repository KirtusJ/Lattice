"""Check sampling disclosures at the two browser limits on filtered inputs."""
import json
from pathlib import Path
import sys
import unittest

from playwright.sync_api import expect

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "test"))
import browser


class Sampling(browser.Browser):
    def launch(self, changes):
        self.cli("init")
        self.cli("apply", "-", data=json.dumps(dict(expected=0, changes=changes)).encode())
        initial = self.raw("export")
        self.addCleanup(lambda: self.assertEqual(self.raw("export"), initial))
        self.start()
        if self.find("#fullField").get_attribute("aria-pressed") != "true":
            self.click("#fullField")
        self.find("#fieldReadout").wait_for()

    def check(self, visible, links):
        text = "link" if links == 1 else "links"
        expect(self.find("#counts")).to_have_text(f"{visible} records · {links} {text}")
        expect(self.find("#fieldReadout")).to_contain_text(f"{visible} / {visible} points")
        return self.find("#fieldReadout").inner_text().split(" · ")[1]

    def test_filtered_star(self):
        # The reference layout still contains the full star after filtering.
        self.launch([dict(op="create", id="hub", title="Center", role="Seed")] + [
            dict(op="create", id=f"u{i:03d}", title=f"Record {i:03d}",
                 role="Seed" if i == 0 else "Active", links=[dict(to="hub")])
            for i in range(422)])
        self.panel("Center", 1)
        full = self.check(423, 422)
        self.click("[data-filter=Active]")
        hub = self.check(2, 1)
        self.click('.rel[data-id="u000"]')
        self.panel("Record 000", 1)
        leaf = self.check(2, 1)
        self.click('.rel[data-id="hub"]')
        self.panel("Center", 1)
        again = self.check(2, 1)
        self.assertEqual((full, hub, leaf, again),
                         ("Sampled links", "All links", "All links", "All links"))

    def test_exact_incident_limit_with_loop(self):
        # A self-citation is one edge in the rendered queue.
        self.launch([dict(op="create", id="hub", title="Center",
                          links=[dict(to="hub")])] + [
            dict(op="create", id=f"u{i:03d}", title=f"Record {i:03d}",
                 links=[dict(to="hub")]) for i in range(419)])
        self.panel("Center", 1)
        self.assertEqual(self.check(420, 420), "All links")

    def test_background_link_limit(self):
        # 70 x 30 pins plus one extra. No record approaches the 420-link cap.
        sources = [dict(op="create", id=f"r{i:03d}", title=f"Source {i:03d}", role="Seed")
                   for i in range(30)]
        uses = [dict(op="create", id=f"u{i:03d}", title=f"Case {i:03d}", role="Seed",
                     links=[dict(to=s["id"]) for s in sources]) for i in range(70)]
        last = dict(op="create", id="u070", title="Extra", role="Active", links=[dict(to="r000")])
        self.launch(sources + uses + [last])
        self.assertEqual(self.check(101, 2101), "Sampled links")
        self.click("[data-filter=Active]")
        self.assertEqual(self.check(100, 2100), "All links")


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(Sampling(name) for name in Sampling.__dict__
                              if name.startswith("test_"))


if __name__ == "__main__":
    unittest.main()
