"""Replacing a workspace between opening and saving a draft must yield a conflict.

Run python3 -B test/restored_browser.py -v after make all.
"""
import json
import unittest

from playwright.sync_api import expect
import browser


class Restored(browser.Browser):
    def test_same_id_json(self):
        self.witness("json", same_id=True)

    def test_same_id_sqlite(self):
        self.witness("sqlite", same_id=True)

    def test_different_id_json(self):
        self.witness("json", same_id=False)

    def test_different_id_sqlite(self):
        self.witness("sqlite", same_id=False)

    def witness(self, driver, same_id):
        self.db = self.folder / ("live." + driver)
        replacement = self.folder / ("restore." + driver)
        for path, title, key in [(self.db, "Old finding", "item"),
                                 (replacement, "Restored finding", "item" if same_id else "other")]:
            self.cli("init", db=path)
            changes = [dict(op="create", id=key, title=title, body=title)]
            self.cli("apply", "-", db=path, data=json.dumps(dict(expected=0, changes=changes)).encode())
        before = self.raw("export", db=replacement)
        self.assertEqual(json.loads(before)["generation"], 1)
        self.assertNotEqual(self.raw("export"), before)
        self.start()
        self.panel("Old finding", 1)
        self.act("edit")
        self.field("title").fill("Draft on old file")

        def saving(response):
            return response.url.endswith("/api") and response.request.post_data_json.get("action") == "apply"

        with self.p.expect_response(saving) as result:
            if same_id:
                # The browser has sent its request. Hold it short of the server.
                with self.delay(lambda data: data["action"] == "apply"):
                    self.click("#modal .primary")
                    expect(self.field("title")).to_be_disabled()
                    replacement.replace(self.db)
            else:
                # A distinct ID should yield a conflict before looking up the old ID.
                replacement.replace(self.db)
                self.click("#modal .primary")
        self.assertEqual(result.value.status, 409)
        self.assertEqual(self.raw("export"), before)
        expect(self.find("#error")).to_be_visible()
        expect(self.field("title")).to_be_editable()
        expect(self.field("title")).to_have_value("Draft on old file")
        expect(self.find("#modal .primary")).to_be_enabled()


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(Restored(name) for name in Restored.__dict__ if name.startswith("test_"))


if __name__ == "__main__":
    unittest.main()
