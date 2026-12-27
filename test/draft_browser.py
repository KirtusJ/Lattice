"""Repeated Escape should keep a draft. Discard must be deliberate."""
import unittest

from playwright.sync_api import expect
import browser
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.document import blank
from core.storage import Store
from core.workspace import apply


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

    def test_conflict_during_escape(self):
        self.start(welcome=True)
        self.click("[data-add='1']")
        self.field("title").fill("Do not lose")
        with self.delay(lambda r: r.get("action") == "apply"):
            self.click("#modal .primary")
            expect(self.find("#modal .primary")).to_be_disabled()
            self.cli("create", "concurrent", "New note")
            self.p.keyboard.press("Escape")
            expect(self.find("#draftPrompt")).to_contain_text("cannot cancel")
        expect(self.find("#draftPrompt")).to_have_count(0)
        expect(self.find("#error")).to_contain_text("Copy your edits")
        expect(self.field("title")).to_have_value("Do not lose")

    def test_exact_beyond_cap(self):
        steps = [dict(op="create", id=f"src-{i}", title="Target") for i in range(70)]
        steps.append(dict(op="create", id="target", title="Target"))
        Store(self.db).init(apply(blank("Probe"), steps, 0)[0])
        self.start()
        self.go("board")
        self.click("[data-add='1']")
        self.field("findInput").fill("target")
        expect(self.find("#boardInput option").nth(1)).to_have_attribute("value", "target")
        expect(self.field("input")).to_have_value("")

    def test_clear_point_is_dirty(self):
        step = dict(op="create", id="work", title="Work", kind="Work item",
                    components=[dict(type="lattice/placement/v1", xyz=[1, 0, 1], featured=False)])
        Store(self.db).init(apply(blank("Probe"), [step], 0)[0])
        self.start()
        self.click("[data-card=work] .workTitle")
        self.act("edit")
        self.click("[data-do=clearPoint]")
        self.p.keyboard.press("Escape")
        expect(self.find("#draftPrompt")).to_be_visible()
        self.click("#draftPrompt [data-do=keep]")
        expect(self.field("coord0")).to_have_value("")

    def test_parallel_self_citations(self):
        steps = [dict(op="create", id="loop", title="Loop", kind="Work item"),
                 dict(op="revise", id="loop", links=[dict(to="loop", type="older", version=1),
                                                     dict(to="loop", type="current")])]
        Store(self.db).init(apply(blank("Probe"), steps, 0)[0])
        self.start()
        self.click("[data-card=loop] .workTitle")
        self.act("repair")
        expect(self.find("#modal")).to_contain_text("(current)")
        self.menu("revise")
        expect(self.find("#modal input[name^=update]:checked")).to_have_count(2)
        self.field("body").fill("Checked both relations")
        self.submit()
        self.panel("Loop", 3)
        self.assertEqual([e["version"] for e in self.cli("show", "loop")["links"]], [3, 3])

    def restore_fixture(self):
        self.db = self.folder / "local.json"
        self.backup = self.folder / "backup.json"
        create = dict(op="create", id="task", title="Early", kind="Work item")
        former = apply(blank("Restore"), [create], 0)[0]
        later = apply(former, [dict(op="revise", id="task", title="Later")], 1)[0]
        Store(self.backup).init(former)
        Store(self.db).init(later)
        self.start()
        self.click("[data-card=task] .workTitle")
        self.panel("Later", 2)

    def test_stale_shortcut(self):
        self.restore_fixture()
        self.act("pin")
        self.backup.replace(self.db)
        self.p.reload()
        self.ready()
        self.click("#pinned [data-id=task]")
        expect(self.find("#panel")).to_contain_text("Saved revision unavailable")
        expect(self.find("#panel")).to_have_attribute("aria-busy", "false")
        self.click("#panel [data-id=task]")
        self.panel("Early", 1)

    def test_restore_open_record(self):
        self.restore_fixture()
        self.backup.replace(self.db)
        expect(self.find("[data-card=task]")).to_contain_text("Early", timeout=12000)
        self.panel("Early", 1)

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
