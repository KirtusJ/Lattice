"""Real pointer checks for a perspective mesh. Run from the repository root."""
import json
import unittest
import browser
from playwright.sync_api import expect


class Picking(browser.Browser):
    def crowded(self, touch=False):
        self.cli('init')
        changes = [dict(op='create', id=f'r{i:03d}', title=f'Record {i:03d}',
                        links=[dict(to=f'r{(i-1)//2:03d}')] if i else []) for i in range(40)]
        self.cli('apply', '-', data=json.dumps(dict(expected=0,changes=changes)).encode())
        self.start(width=735, height=360, touch=touch)
        expect(self.find('.vertex[data-xyz]')).to_have_count(40)
        # Require an actual SVG-order counterexample before exercising the fix.
        hit = self.p.evaluate("""() => {
          for (const el of document.querySelectorAll('.vertex:not(.selected)')) {
            const box=el.querySelector('.core').getBoundingClientRect()
            const x=box.x+box.width/2, y=box.y+box.height/2
            const other=document.elementFromPoint(x,y)?.closest('.vertex')
            if(other&&other!==el)return [el.dataset.node,x,y]
          }
        }""")
        self.assertIsNotNone(hit)
        return hit

    def test_overlap_mouse(self):
        key,x,y=self.crowded()
        title='Record '+key[1:]
        self.p.mouse.move(x,y)
        expect(self.find('#hint')).to_contain_text(title+' · v1')
        expect(self.find('.picked')).to_have_attribute('data-node',key)
        self.p.mouse.click(x,y)
        self.panel(title,1)

    def test_overlap_touch(self):
        key,x,y=self.crowded(touch=True)
        self.p.touchscreen.tap(x,y)
        self.panel('Record '+key[1:],1)

    def center(self,key):
        box=self.find(f'.vertex[data-node="{key}"] .core').bounding_box()
        return box['x']+box['width']/2,box['y']+box['height']/2

    def test_peel_orbit_and_reset(self):
        self.start()
        expect(self.find('.vertex[data-xyz]')).to_have_count(17)
        canvas=self.find('#canvas')
        before=self.center('camera')
        canvas.focus()
        self.p.keyboard.press('Shift+ArrowRight')
        self.assertNotEqual(self.center('camera'),before)
        self.p.keyboard.press('0')
        expect(self.find('#scale')).to_have_text('100%')
        for a,b in zip(before,self.center('camera')):
            self.assertAlmostEqual(a,b,places=2)
        self.p.mouse.move(*before)
        expect(self.find('#hint')).to_contain_text('Camera · v1')
        hidden_position=self.center('pack')
        self.click('#orientation')
        self.find('#peel').press('End')
        expect(self.find('.vertex:visible')).to_have_count(0)
        self.p.mouse.move(*hidden_position)
        expect(self.find('#hint')).to_be_hidden()
        self.p.mouse.click(*hidden_position)
        self.panel('Camera',1)
        self.click('#scale')
        expect(self.find('.vertex:visible')).to_have_count(17)
        self.p.mouse.click(*self.center('pack'))
        self.panel('Field pack',1)

    def test_pan_turn_and_flat_switch(self):
        self.start()
        expect(self.find('.vertex[data-xyz]')).to_have_count(17)
        self.find('#canvas').focus()
        for _ in range(4):
            self.p.keyboard.press('Shift+ArrowRight')
        self.p.keyboard.press('ArrowLeft')
        self.p.keyboard.press('=')
        self.p.mouse.move(*self.center('colour'))
        expect(self.find('#hint')).to_contain_text('Colour check · v1')
        self.p.mouse.click(*self.center('colour'))
        self.panel('Colour check',1)
        self.click('[data-projection="2d"]')
        expect(self.find('.vertex[data-xyz]')).to_have_count(0)
        self.find('[data-node=pack] .core').click()
        self.panel('Field pack',1)
        self.click('[data-projection="3d"]')
        expect(self.find('.vertex[data-xyz]')).to_have_count(17)
        self.p.mouse.click(*self.center('camera'))
        self.panel('Camera',1)

    def test_late_same_size_observation(self):
        self.start()
        # Capture the actual observer callback. A duplicate delivery with
        # unchanged size can arrive after pointermove on reparenting.
        self.p.add_init_script("""{
            const Native = window.ResizeObserver
            window.ResizeObserver = class extends Native {
                constructor(callback){super(callback);this.deliver=callback}
                observe(node,...opts){
                    if(node.id==='canvas')window.reobserve=()=>this.deliver([],this)
                    return super.observe(node,...opts)
                }
            }
        }""")
        self.p.reload()
        self.ready()
        self.click('#exploreTime')
        expect(self.find('#reelBody')).to_have_attribute('aria-busy','false')
        self.p.evaluate('() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))')
        self.p.mouse.move(*self.center('pack'))
        hint = self.find('#timeRoom #hint')
        expect(hint).to_contain_text('Field pack · v1')
        self.p.evaluate('() => window.reobserve()')
        self.assertIn('Field pack · v1', hint.inner_text())

    def test_time_and_workspace_use_distinct_selection(self):
        self.start()
        self.panel('Camera',1)
        self.click('#exploreTime')
        expect(self.find('#reelBody')).to_have_attribute('aria-busy','false')
        self.p.mouse.move(*self.center('pack'))
        expect(self.find('#timeRoom #hint')).to_contain_text('Field pack · v1')
        self.p.mouse.click(*self.center('pack'))
        expect(self.find('#reelList')).to_have_value('pack')
        expect(self.find('#frameDetail h2')).to_have_text('Field pack')
        self.click('#leaveTime')
        expect(self.find('#timeRoom')).to_be_hidden()
        self.panel('Camera',1)
        expect(self.find('.vertex.selected')).to_have_attribute('data-node','camera')


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(Picking(name) for name in Picking.__dict__ if name.startswith('test_'))


if __name__ == '__main__':
    unittest.main()
