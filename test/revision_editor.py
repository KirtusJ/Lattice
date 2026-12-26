"""Browser regressions for protocol boundaries, pending drafts and crossed baselines.

Run after make all with python3 -B test/revision_editor.py -v.
Set LATTICE_CHROMIUM to a compatible browser or use Playwright's installation.
"""
import json
import unittest

from playwright.sync_api import expect

import browser


class RevisionEditor(browser.Browser):
    def start_with(self, *operations, width=1440, height=900):
        self.cli("init")
        data = json.dumps(dict(expected=0, changes=operations)).encode()
        self.cli("apply", "-", data=data)
        self.start(width=width, height=height)

    def check_guidance(self, expected):
        self.assertEqual(self.cli("show", "rules")["rules"], expected)
        raw = self.raw("packet", "rules")
        self.assertTrue(self.cli("check-packet", "-", "--against", data=raw)["ok"])
        self.assertEqual(json.loads(raw)["guidance"][0]["rules"], expected)

    def test_edited_sibling_preserves_rules(self):
        use = ["For internal proofs only:\nInclude the editor’s notes.", "Log the date."]
        avoid = ["\r\n  no public copies  \r", "Public files\n\n  without review.  "]
        source = dict(use=use, avoid=avoid)
        self.start_with(dict(op="create", id="rules", kind="Protocol", title="Guidance",
                             rules=source, body="\nExact\r\nbody", payload=[1.0, -0.0, 9007199254740991]))
        self.act("edit")
        self.field("title").fill("Guidance amended")
        self.submit()
        self.panel("Guidance amended", 2)
        self.check_guidance(source)
        self.act("edit")
        self.assertEqual(self.field("use").input_value(), use[0])
        self.click('[data-add-rule="use"]')
        added = "  Retain colours.\nInclude the key.  "
        self.field("use-3").fill(added)
        self.field("avoid-2").fill("No independent extracts.")
        self.submit()
        self.panel("Guidance amended", 3)
        self.check_guidance(dict(use=use + [added], avoid=[avoid[0], "No independent extracts."]))
        self.assertEqual(self.cli("show", "rules", "--version", "2")["rules"], source)
        current = self.cli("show", "rules")
        self.assertEqual(current["body"], "\nExact\r\nbody")
        self.assertEqual(json.dumps(current["payload"]), "[1.0, -0.0, 9007199254740991]")

    def test_remove_renumbers_without_mutating_records(self):
        original = ["line\r\nbreak", "line\nbreak", "leave\rintact"]
        self.start_with(dict(op="create", id="rules", title="Rules", kind="Protocol",
                             rules=dict(use=original, avoid=["A\nB"])))
        self.act("edit")
        self.field("use").fill("")
        self.submit(error=True)
        expect(self.find("#error")).to_contain_text("Remove")
        self.click('[aria-label="Remove Use 1"]')
        self.click('[aria-label="Remove Avoid 1"]')
        self.assertEqual(self.field("use").input_value(), "line\nbreak")
        self.click('[data-add-rule="avoid"]')
        self.field("avoid").fill("<a>\n𝄞")
        self.submit()
        self.panel("Rules", 2)
        self.check_guidance(dict(use=original[1:], avoid=["<a>\n𝄞"]))

    def test_large_rule_array(self):
        use = ["Keep\r\n  item %d." % i for i in range(101)]
        self.start_with(dict(op="create", id="rules", title="Large", kind="Protocol",
                             rules=dict(use=use, avoid=[])))
        self.act("edit")
        self.assertEqual(json.loads(self.field("use").input_value()), use)
        self.field("use").fill("[] extra text")
        self.submit(error=True)
        expect(self.field("use")).to_be_editable()
        self.field("use").fill(json.dumps(use + ["A\nB"]))
        self.submit()
        self.panel("Large", 2)
        self.check_guidance(dict(use=use + ["A\nB"], avoid=[]))

    def test_new_protocol_on_narrow_screen(self):
        self.start_with(dict(op="create", id="seed", title="Seed"), width=375, height=650)
        self.click("header [data-a=create]")
        self.field("title").fill("Rules")
        self.field("kind").fill("Protocol")
        self.field("use").fill("One\nprecondition")
        self.click('[data-add-rule="use"]')
        expect(self.field("use-2")).to_be_focused()
        self.field("use-2").fill("Two")
        self.assertTrue(self.find("#modal").evaluate("box=>box.scrollWidth<=box.clientWidth+1"))
        self.submit()
        self.panel("Rules", 1)
        self.check_guidance(dict(use=["One\nprecondition", "Two"], avoid=[]))

    def test_kind_conversion_requires_rule_discard(self):
        rules = dict(use=["Condition", "Action"], avoid=[])
        self.start_with(dict(op="create", id="rules", title="Rules", kind="Protocol", rules=rules))
        self.act("edit")
        self.field("kind").fill("Protocool")
        expect(self.field("discardRules")).to_be_visible()
        self.submit(error=True)
        self.check_guidance(rules)
        self.field("discardRules").check()
        self.field("kind").fill("Protocol")
        expect(self.field("use-2")).to_have_value("Action")
        self.field("kind").fill("Note")
        expect(self.field("discardRules")).not_to_be_checked()
        self.field("discardRules").check()
        self.submit()
        self.panel("Rules", 2)
        current = self.cli("show", "rules")
        self.assertEqual(current["kind"], "Note")
        self.assertEqual(current["rules"], dict(use=[], avoid=[]))
        self.assertEqual(self.cli("show", "rules", "--version", "1")["rules"], rules)

    def test_pending_save_freezes_whole_form(self):
        self.start_with(dict(op="create", id="a", title="Draft", kind="Protocol"))
        self.act("edit")
        self.field("body").fill("Submitted")
        self.field("use").fill("If approved\nPublish together")
        with self.delay(lambda d: d["action"] == "apply"):
            self.field("title").press("Enter")
            expect(self.find("#modal .primary")).to_be_disabled()
            for k in ("title", "author", "role", "kind", "body", "payload", "use", "avoid"):
                expect(self.field(k)).to_be_disabled()
            expect(self.find('[data-add-rule="use"]')).to_be_disabled()
            expect(self.find('[aria-label="Remove Use 1"]')).to_be_disabled()
            expect(self.find('.foot [data-do="cancel"]')).to_be_enabled()
            expect(self.field("body")).to_have_value("Submitted")
        self.panel("Draft", 2)
        self.act("edit")
        expect(self.field("body")).to_be_editable()
        self.field("body").fill("Submitted plus changes")
        self.submit()
        self.panel("Draft", 3)
        self.assertEqual(self.cli("show", "a")["body"], "Submitted plus changes")

    def test_failed_apply_preserves_draft_for_retry(self):
        self.start_with(dict(op="create", id="a", title="Draft"))
        self.act("edit")
        self.field("body").fill("Still mine")
        self.click('#modal summary:text-is("Facts, components and payload")')
        self.field("payload").fill("[")
        self.submit(error=True)
        expect(self.field("body")).to_be_editable()
        expect(self.field("body")).to_have_value("Still mine")
        expect(self.field("payload")).to_have_value("[")
        self.field("payload").fill("[]")
        self.submit()
        self.panel("Draft", 2)
        self.assertEqual(self.cli("show", "a")["body"], "Still mine")

    def test_conflicting_save_restores_draft(self):
        self.start_with(dict(op="create", id="a", title="Draft"))
        self.act("edit")
        self.field("body").fill("Never committed")
        with self.delay(lambda d: d["action"] == "apply"):
            self.click("#modal .primary")
            expect(self.field("body")).to_be_disabled()
            self.cli("revise", "a", "--data", '{"body":"Peer edit"}')
        expect(self.find("#error")).to_be_visible()
        expect(self.field("body")).to_be_editable()
        expect(self.field("body")).to_have_value("Never committed")
        expect(self.find("#modal .primary")).to_be_enabled()
        self.assertEqual(self.cli("show", "a")["body"], "Peer edit")

    def test_unrelated_view_cannot_label_a_diff(self):
        self.start_with(dict(op="create", id="a", title="Winter"),
                        dict(op="lock", name="B1"),
                        dict(op="revise", id="a", title="Spring"),
                        dict(op="lock", name="B2"),
                        dict(op="revise", id="a", title="Summer"),
                        dict(op="create", id="new", title="Elsewhere"),
                        dict(op="revise", id="new", title="Renamed"),
                        dict(op="lock", name="B3"),
                        dict(op="select", id="new", version=1))
        self.go("locks")
        self.click('[data-lock="0"]')
        self.panel("Winter", 1)
        self.go("locks")
        self.click('[data-diff="1"]')
        rows = self.find("#modal .diff-list")
        expect(rows).to_contain_text("v2 → v3")
        expect(rows).to_contain_text("Absent → v1")
        self.assertNotIn("Winter", rows.inner_text())
        self.assertEqual(json.loads(self.find("#modal pre").inner_text()), self.cli("diff", "B2"))
        self.menu("pair")
        for name, value, title in (("from", "2", "Spring"), ("to", "3", "Summer")):
            expect(self.field(name)).to_have_value(value)
            expect(self.field(name).locator("option:checked")).to_contain_text(title)
        self.dismiss()
        self.click('[data-diff="2"]')
        expect(rows).to_contain_text("v2 → v1")
        self.menu("pair")
        expect(self.field("from").locator("option:checked")).to_contain_text("Renamed")
        expect(self.field("to").locator("option:checked")).to_contain_text("Elsewhere")


def load_tests(loader, tests, pattern):
    # Reuse browser setup without silently rerunning its whole qualification suite.
    return unittest.TestSuite(RevisionEditor(name) for name in RevisionEditor.__dict__ if name.startswith("test_"))


if __name__ == "__main__":
    unittest.main()
