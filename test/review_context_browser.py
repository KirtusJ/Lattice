"""Visible checks for the two review queues and a separate incoming judgment read."""
import json
import sys
import unittest

from playwright.sync_api import expect
from browser import Browser, ROOT

sys.path.insert(0, str(ROOT))
from core.document import encoded
from test.test_review_context import create, scenario, write


class ReviewBrowser(Browser):
    def open_output(self):
        self.go("records")
        self.click('.row[data-id="out"]')
        self.panel("out", 1)
        self.click('[data-tab="2"]')
        self.act("handoff")

    def test_live_and_historical_queues(self):
        self.cli("import", "-", data=encoded(scenario()))
        self.start()
        self.go("review")
        expect(self.find('[data-a="historyQueue"]')).to_contain_text("Historical · 1")
        expect(self.find('.row[data-id="new"]')).to_contain_text("Disagree")
        expect(self.find('.row[data-id="root"]')).to_contain_text("Revisit")
        expect(self.find('.row[data-id="middle"]')).to_be_visible()
        expect(self.find('.row[data-id="old"]')).to_have_count(0)
        self.act("reconcile")
        expect(self.find("#modal label.check").filter(has_text="middle · v1")).to_be_visible()
        expect(self.find("#modal label.check").filter(has_text="old · v1")).to_have_count(0)
        self.dismiss()
        self.act("historyQueue")
        expect(self.find('.row')).to_have_count(1)
        expect(self.find('.row[data-id="old"]')).to_contain_text("Past")
        self.act("liveQueue")
        expect(self.find('.row[data-id="new"]')).to_be_visible()
        self.cli("canon", "data", "no")
        self.p.reload()
        self.ready()
        self.go("review")
        expect(self.find('[data-a="historyQueue"]')).to_contain_text("Historical · 0")
        expect(self.find('.row[data-id="old"]')).to_contain_text("Pending")
        self.act("reconcile")
        for key in ("old", "new"):
            expect(self.find("#modal label.check").filter(has_text=f"{key} · v1")).to_have_count(0)
        self.dismiss()

    def test_detached_is_open_and_not_a_verdict(self):
        self.cli("import", "-", data=encoded(write(scenario(), dict(op="repair", id="old"))))
        self.start()
        self.go("review")
        expect(self.find('.row[data-id="old"]')).to_contain_text("Invalid")
        self.open_output()
        expect(self.find(".context-summary")).to_contain_text("1 incoming judgment · 0 Disagree")
        self.click(".context-summary")
        expect(self.find("[data-judgment]")).to_contain_text("Changed reason")

    def test_topology_does_not_absorb_warnings(self):
        doc = write(scenario(), create("single"), create("loop", links=[dict(to="loop")]),
                    create("both", links=[dict(to="both"), dict(to="data", version=1)]))
        self.cli("import", "-", data=encoded(doc))
        self.start()
        self.go("review")
        expect(self.find('.row[data-id="both"]')).to_be_visible()
        for key in ("single", "loop"):
            expect(self.find(f'.row[data-id="{key}"]')).to_have_count(0)
        self.act("shapeQueue")
        for key in ("single", "loop", "both"):
            expect(self.find(f'.row[data-id="{key}"]')).to_be_visible()
        expect(self.find('.row[data-id="old"]')).to_have_count(0)

    def test_handoff_and_baseline(self):
        self.cli("import", "-", data=encoded(scenario()))
        self.start()
        self.open_output()
        expect(self.find(".context-summary")).to_contain_text("2 incoming judgments · 1 Disagree")
        self.click(".context-summary")
        details = self.find("details[data-context]")
        expect(details.locator("[data-judgment]")).to_have_count(2)
        expect(details).to_contain_text("Δ <b>check units</b>")
        expect(details.locator("b")).to_have_count(0)
        expect(details).to_contain_text("Changed reason")
        self.assertEqual(json.loads(self.download("[data-do=save]")), self.cli("packet", "out"))
        self.dismiss()
        self.go("locks")
        self.click('[data-lock="0"]')
        expect(self.find('[data-a="live"]')).to_be_visible()
        self.open_output()
        expect(self.find(".context-summary")).to_contain_text("0 incoming judgments")
        expect(self.find("[data-judgment]")).to_have_count(0)

    def test_context_over_budget_is_not_zero(self):
        doc = write(scenario(), dict(op="revise", id="root", body="µ" * 33000))
        self.cli("import", "-", data=encoded(doc))
        self.start()
        self.open_output()
        expect(self.find('#modal [role=status]').filter(has_text="Incoming judgments unavailable")).to_be_visible()
        expect(self.find(".context-summary")).to_have_count(0)
        self.assertEqual(json.loads(self.download("[data-do=save]")), self.cli("packet", "out"))

    def test_imported_packet_never_queries_local_judgments(self):
        self.cli("import", "-", data=encoded(scenario()))
        packet = self.folder / "packet.json"
        packet.write_bytes(self.raw("packet", "out"))
        self.start()
        reads = []
        self.p.on("request", lambda r: reads.append(r.post_data_json.get("request", {}).get("query"))
                  if r.url.endswith("/api") and r.method == "POST" else None)
        self.click("header [data-a=workspace]")
        self.menu("check")
        self.field("file").set_input_files(packet)
        self.click("#modal .primary")
        expect(self.find("#modal .receipt")).to_be_visible()
        expect(self.find("#modal [data-judgment]")).to_have_count(0)
        self.assertNotIn("review-context", reads)


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(ReviewBrowser(k) for k in ReviewBrowser.__dict__ if k.startswith("test_"))


if __name__ == "__main__":
    unittest.main()
