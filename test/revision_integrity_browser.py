"""Optional Chromium check. Run from root with python3 -B test/revision_integrity_browser.py -v."""
import json
import unittest

import browser
from playwright.sync_api import expect


class History(browser.Browser):
    def test_alert_points_to_source(self):
        # Long titles must not overlap the alert or push controls off screen.
        bridge = "Bridge & " + "W" * 151
        changes = [
            dict(op="create", id="rule", kind="Protocol", title="Protocol <A>",
                 rules=dict(use=["Draft only"], avoid=[])),
            dict(op="create", id="bridge", title=bridge, links=[dict(to="rule")]),
            dict(op="create", id="approval", title="Approval",
                 links=[dict(to="bridge", propagate=True)]),
            dict(op="revise", id="rule", rules=dict(use=["Recheck"], avoid=[])),
            dict(op="revise", id="approval", body="Same pins"),
            dict(op="lock", name="Proof"),
            dict(op="revise", id="approval", links=[])
        ]
        self.cli("init")
        self.cli("apply", "-", data=json.dumps(dict(expected=0, changes=changes)).encode())
        self.start()
        for locked in (False, True):
            if locked:
                self.go("locks")
                self.click('[data-lock="0"]')
                expect(self.find('[data-a="live"]')).to_be_visible()
            self.go("records")
            self.click('.row[data-id="approval"]')
            self.panel("Approval", 2 if locked else 3)
            expect(self.find("#panel .alert")).to_have_count(int(locked))
            self.history(1)
            self.panel("Approval", 1)
            self.click('[data-tab="0"]')
            alert = self.find("#panel .alert")
            expect(alert).to_contain_text("Indirect change")
            expect(alert).to_contain_text("Protocol <A> is pinned at v1. Selected version is v2.")
            expect(self.find("#panel .guidance")).to_contain_text("Draft only")
            target = alert.locator("button")
            expect(target).to_have_attribute("data-id", "bridge")
            expect(target).to_have_attribute("data-version", "1")
            self.assertLessEqual(target.evaluate("b => b.scrollHeight - b.clientHeight"), 1)
            self.assertLessEqual(self.find("#panel .details").evaluate(
                "d => d.scrollWidth - d.clientWidth"), 1)
            target.focus()
            self.p.keyboard.press("Enter")
            self.panel(bridge, 1)
            expect(self.find("#panel .alert")).to_contain_text("Input needs review")
            expect(self.find("#panel [data-a=repair]")).to_have_count(int(not locked))
        self.assertEqual(self.cli("summary")["generation"], 1)


if __name__ == "__main__":
    unittest.main(defaultTest="History.test_alert_points_to_source")
