"""Replacing a workspace between opening and saving a draft must yield a conflict.

Run python3 -B test/restored_browser.py -v after make all.
"""
import json
import unittest

from playwright.sync_api import expect
import browser


class Restored(browser.Browser):
    def test_handoff_field(self):
        self.capture_on_restore('field')

    def test_handoff_volume(self):
        self.capture_on_restore('volume')

    def test_handoff_flat(self):
        self.capture_on_restore('layout')

    def capture_on_restore(self, action):
        self.db = self.folder / 'start.json'
        replacement = self.folder / 'replacement.json'
        for db,title,x in [(self.db,'West',-1),(replacement,'East',1)]:
            self.cli('init',db=db)
            place=dict(type='lattice/placement/v1',xyz=[x,0,0],featured=False)
            item=dict(op='create',id='mark',title=title,components=[place])
            self.cli('apply','-',db=db,data=json.dumps(dict(expected=0,changes=[item])).encode())
        before = self.raw('export',db=replacement)
        self.start()
        self.panel('West',1)
        if action=='field':
            self.click('#fullField')
            expect(self.find('#fieldReadout')).to_contain_text('1 / 1')
        elif action=='layout':
            self.click('[data-projection="2d"]')
            expect(self.find('[data-node=mark]:not([data-xyz])')).to_be_visible()
        self.click('header [data-a=workspace]')
        expect(self.find('#mtitle')).to_have_text('Workspace data')
        self.p.evaluate('''async()=>{
            const {Mesh}=await import('/mesh.js')
            const detach=Mesh.prototype.detach
            Mesh.prototype.detach=function(){
                const {ctx,canvas}=this.orbit
                // Leave a known pixel on the opposite side of a panned field.
                ctx.save()
                ctx.resetTransform()
                ctx.fillRect(0,0,3,3)
                ctx.restore()
                ctx.translate(30000,30000)
                detach.call(this)
                window.afterDetach=ctx.getImageData(0,0,canvas.width,canvas.height).data.some(n=>n!==0)
            }
        }''')
        replacement.replace(self.db)
        with self.delay(lambda d:d['action']==action):
            self.menu('reload')
            self.panel('East',1)
            self.act('edit')
            expect(self.field('coord0')).to_have_value('1')
            old=self.find('[data-do=usePoint]').count()
            if old:
                self.menu('usePoint')
                copied=self.field('coord0').input_value()
            self.dismiss()
        self.assertFalse(old, 'Offered old point X='+copied if old else '')
        self.assertIs(self.p.evaluate('window.afterDetach'),False)
        if action=='field':
            expect(self.find('#fieldReadout')).to_be_visible()
        else:
            expect(self.find('[data-node=mark]')).to_be_visible()
        self.act('edit')
        self.menu('usePoint')
        expect(self.field('coord0')).to_have_value('1')
        self.assertEqual(self.raw('export'),before)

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
