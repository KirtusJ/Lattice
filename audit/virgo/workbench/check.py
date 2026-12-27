"""Run python3 -B audit/virgo/workbench/check.py -v after make all."""
from collections import Counter
import json
from pathlib import Path
import sys
import unittest

from playwright.sync_api import expect

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'test'))
import browser

SETTLE = '()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r())))'
FLAT = '.vertex:not([data-xyz])'
VOLUME = '.vertex[data-xyz]'
# Use the actual centers on the page, independent of the layout response,
# transforms, normalized units, depth and browser-assigned event targets.
CENTERS = """els=>els.map(el=>{
    const b=el.querySelector('.core').getBoundingClientRect()
    const x=b.x+b.width/2,y=b.y+b.height/2
    return [el.dataset.node,x,y,document.elementFromPoint(x,y)?.closest('.vertex')?.dataset.node]
})"""


class Workbench(browser.Browser):
    def flat(self, n):
        self.click('[data-projection="2d"]')
        expect(self.find(FLAT)).to_have_count(n)
        controls = '#spaceDust, #orientation, #locate, #fullField, #fieldReadout, .spheres'
        expect(self.find(f':is({controls}):visible')).to_have_count(0)

    def test_blank_plane(self):
        self.cli('init')
        self.start()
        self.flat(0)
        for w, h in [(320, 320), (740, 290), (1440, 900)]:
            self.p.set_viewport_size(dict(width=w, height=h))
            self.p.evaluate(SETTLE)
            for control in ('[data-projection="3d"]', '[data-projection="2d"]', '#empty button'):
                self.assertTrue(self.find(control).evaluate("""el=>{
                    const b=el.getBoundingClientRect()
                    return el.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2))
                }"""), (w, h, control))
        self.click('[data-projection="3d"]')
        expect(self.find('#spaceDust')).to_be_visible()

    def test_dense_to_local_and_empty(self):
        self.cli('init')
        ids = [f'n{i:02d}' for i in range(24)]
        changes = [dict(op='create', id=key, title=key, role='Seed' if i < 6 else 'Active',
                        links=[dict(to=target) for target in ids[:i]]) for i, key in enumerate(ids)]
        self.cli('apply', '-', data=json.dumps(dict(expected=0, changes=changes)).encode())
        before = self.raw('export')
        self.start()
        self.flat(14)
        expect(self.find('#overflow')).to_contain_text('Center links only')
        expect(self.find('.thread')).to_have_count(13)
        self.click('[data-filter=Active]')
        expect(self.find(FLAT)).to_have_count(6)
        expect(self.find('.thread')).to_have_count(15)
        self.click('[data-filter=Seed]')
        expect(self.find('#empty')).to_be_visible()
        self.assertEqual(self.find('.vertex').count(), 0)
        self.act('edit')
        expect(self.find('#modal .positionPanel summary')).to_be_visible()
        expect(self.find('[data-do=usePoint]')).to_have_count(0)
        self.dismiss()
        self.click('[data-projection="3d"]')
        self.flat(0)
        self.click('#empty [data-a=clear]')
        expect(self.find(FLAT)).to_have_count(14)
        self.click('[data-projection="3d"]')
        expect(self.find(VOLUME)).to_have_count(14)
        self.click('#fullField')
        expect(self.find('#fieldReadout')).to_contain_text('24 / 24')
        self.flat(14)
        expect(self.find('.thread')).to_have_count(13)
        self.assertEqual(self.raw('export'), before)

    def centers(self):
        self.p.evaluate(SETTLE)
        return self.find(FLAT).evaluate_all(CENTERS)

    def test_pending_layout(self):
        self.cli('init', '--sample', 'glass-bay')
        self.start()
        before = self.raw('export')
        leftovers = []
        for mode, action in [('2d', 'layout'), ('3d', 'volume')]:
            with self.delay(lambda m: m['action'] == action):
                self.click(f'[data-projection="{mode}"]')
                self.p.evaluate(SETTLE)
                leftovers.append([self.find(sel).count() for sel in (FLAT, VOLUME, '.spheres circle')])
                self.find('#canvas').press('ArrowRight')
            expect(self.find(FLAT if mode == '2d' else VOLUME)).to_have_count(17)
        print('pending [flat, spatial, disks] entering 2D then 3D', leftovers, flush=True)
        self.assertEqual(self.raw('export'), before)
        self.assertEqual(leftovers, [[0, 0, 0], [0, 0, 0]])

    def test_strata(self):
        self.cli('init', '--sample', 'strata')
        self.start()
        before = self.raw('export')
        self.flat(40)
        points = self.centers()
        # Exclude centers within one CSS pixel. Exact depth-only pairs
        # appear in this survey, and engines round SVG bounds differently.
        distinct = [r for r in points if all((r[1] - x)**2 + (r[2] - y)**2 > 1
                     for key, x, y, _ in points if key != r[0])]
        occluded = sum(node != hit for node, _, _, hit in distinct)
        self.assertGreater(occluded, 0)
        self.assertEqual(len(distinct), 22)
        mistakes = Counter()
        for node, x, y, _ in distinct:
            self.p.mouse.move(x, y)
            title = self.find(f'[data-node="{node}"]').get_attribute('aria-label').split(',')[0]
            if not self.find('#hint').text_content().startswith(title + ' · v'):
                mistakes['hint'] += 1
            self.p.mouse.click(x, y)
            if self.find('.selected.vertex').get_attribute('data-node') != node:
                mistakes['click'] += 1
            if self.p.evaluate('document.activeElement.dataset.node') != node:
                mistakes['focus'] += 1
        print('Strata', len(distinct), 'unique centers,', occluded, 'under other targets,',
              dict(mistakes), 'errors', flush=True)
        self.assertEqual(self.raw('export'), before)
        self.assertFalse(mistakes)

    def test_field_reload(self):
        self.cli('import', browser.ROOT / 'examples/Virgo.json')
        self.start()
        before = self.raw('export')
        expect(self.find('#fieldReadout')).to_contain_text('1458 / 1458')
        self.flat(40)
        self.p.reload()
        self.ready()
        expect(self.find(FLAT)).to_have_count(40)
        # This page has a saved flat preference and no cached Field.
        with self.delay(lambda m: m['action'] == 'field'):
            self.click('[data-projection="3d"]')
            self.find('#canvas').press('Shift+ArrowDown')
            leftover = self.find(FLAT).count()
        expect(self.find('#fieldReadout')).to_contain_text('1458 / 1458')
        self.flat(40)
        self.assertEqual(self.raw('export'), before)
        print('Virgo, 1458 records, pending Field retained', leftover, 'flat marks', flush=True)
        self.assertEqual(leftover, 0)

    def test_time_return_with_late_resize(self):
        self.cli('init', '--sample', 'glass-bay')
        self.start()
        self.p.add_init_script("""(() => {
            window.ResizeObserver=class extends ResizeObserver {
                constructor(callback){
                    super((entries,observer)=>{
                        if(window.holdSize&&entries.some(row=>row.target.id==='canvas')){
                            window.releaseSize=()=>callback(entries,observer)
                        }else callback(entries,observer)
                    })
                }
            }
        })()""")
        self.p.reload()
        self.ready()
        self.flat(17)
        self.find('#canvas').press('=')
        self.p.keyboard.press('ArrowDown')
        self.p.evaluate(SETTLE)
        transform = self.find('#world').get_attribute('transform')
        self.click('#exploreTime')
        expect(self.find('#reelBody')).to_have_attribute('aria-busy', 'false')
        expect(self.find('#timeRoom #spaceDust')).to_be_visible()
        self.p.evaluate(SETTLE)
        self.p.evaluate('window.holdSize=true')
        self.click('#leaveTime')
        expect(self.find(FLAT)).to_have_count(17)
        expect(self.find('#spaceDust')).to_be_hidden()
        expect(self.find('#world')).to_have_attribute('transform', transform)
        self.p.wait_for_function('!!window.releaseSize')
        self.p.evaluate('()=>{window.holdSize=false;window.releaseSize()}')
        self.p.evaluate(SETTLE)
        self.assertEqual(self.find('#world').get_attribute('transform'), transform)
        self.p.set_viewport_size(dict(width=980, height=600))
        self.p.evaluate(SETTLE)
        self.assertNotEqual(self.find('#world').get_attribute('transform'), transform)

    def test_filter_and_late_reply(self):
        self.cli('init', '--sample', 'nine-knocks')
        self.start()
        before = self.raw('export')
        self.flat(14)
        self.click('[data-filter=Seed]')
        expect(self.find(FLAT)).to_have_count(13)
        self.assertFalse(self.find(FLAT + '.Seed').count())
        self.click('[data-filter=Seed]')
        expect(self.find(FLAT)).to_have_count(14)
        initial = self.centers()
        with self.delay(lambda m: m['action'] == 'volume'):
            self.click('[data-projection="3d"]')
            self.flat(14)
        self.assertEqual(self.centers(), initial)
        expect(self.find('#spaceDust')).to_be_hidden()
        self.assertEqual(self.raw('export'), before)

    def test_regions(self):
        self.cli('init', '--sample', 'strata')
        self.start()
        self.flat(40)
        with self.p.expect_response(lambda r: r.url.endswith('/api')
                                    and r.request.post_data_json['action'] == 'region') as response:
            self.act('regions')
        frame = response.value.json()
        self.assertEqual(frame['count'], 2318)
        self.assertTrue(any(g['xyz'][2] for g in frame['groups']))
        expect(self.find('#d2')).to_have_attribute('aria-pressed', 'true')
        # Observe straight grid strokes and hexagon centers on the real
        # canvas. Check the projected centers independently against the API.
        self.p.evaluate("""()=>{
            const c=document.getElementById('graph').getContext('2d')
            let path=[]
            function observe(key,fn){
                const native=c[key]
                c[key]=function(...args){fn(...args);return native.apply(this,args)}
            }
            observe('clearRect',()=>{window.ink={skew:0,grid:0,groups:[]}})
            observe('beginPath',()=>path=[])
            observe('lineTo',(x,y)=>path.push([x,y]))
            observe('stroke',()=>{
                if(path.length!==2)return
                ink.grid++
                if(path[0][0]!==path[1][0]&&path[0][1]!==path[1][1])ink.skew++
            })
            observe('closePath',()=>{
                if(path.length===6){
                    const m=c.getTransform()
                    ink.groups.push([m.e/m.a,m.f/m.d])
                }
            })
        }""")
        self.click('#d3')
        self.click('#right')
        self.p.evaluate(SETTLE)
        self.assertGreater(self.p.evaluate('ink.skew'), 0)
        self.click('#d2')
        graph = self.find('#graph')
        for width, height in [(1440, 900), (390, 640)]:
            self.p.set_viewport_size(dict(width=width, height=height))
            self.p.evaluate(SETTLE)
            ink = self.p.evaluate('ink')
            self.assertEqual(ink['skew'], 0)
            self.assertGreater(ink['grid'], 0)
            w, h = graph.evaluate('g=>[g.clientWidth,g.clientHeight]')
            unit = .47 * min(w, h)
            for group in frame['groups']:
                u, v, _ = group['xyz']
                x, y = w/2 + u*unit, h/2 + v*unit
                self.assertTrue(any(abs(a-x) < .1 and abs(b-y) < .1 for a, b in ink['groups']))
            print('Regions', width, height, len(frame['groups']), 'XY centers,',
                  ink['grid'], 'grid lines,', ink['skew'], 'diagonal', flush=True)
        box = graph.bounding_box()
        self.p.mouse.click(box['x'] + x, box['y'] + y)
        expect(self.find('#depth')).to_have_text('Level 1')
        expect(self.find('#title')).to_have_text(group['title'])
        self.click('#up')
        expect(self.find('#depth')).to_have_text('Level 0')
        expect(self.find('#turn')).to_be_hidden()

    def fixture(self, touch=False):
        self.cli('init')
        xyz = [[0, 0, -.7], [.04, 0, .2], [.55, 0, .3], [.55, 0, -.3]]
        changes = [dict(op='create', id=f'p{i}', title=f'Anchor {i}',
                        components=[dict(type='lattice/placement/v1', xyz=row, featured=False)])
                   for i, row in enumerate(xyz)]
        self.cli('apply', '-', data=json.dumps(dict(expected=0, changes=changes)).encode())
        self.start(touch=touch)
        self.flat(len(changes))

    def test_stack(self):
        self.fixture()
        before = self.raw('export')
        _, x, y, _ = self.centers()[2]
        self.p.mouse.move(x, y)
        hint = self.find('#hint').text_content()
        self.p.mouse.click(x, y)
        first = self.find('.vertex.selected').get_attribute('data-node')
        self.p.keyboard.down('Shift')
        self.p.mouse.move(x + 1, y)
        self.p.mouse.click(x, y)
        self.p.keyboard.up('Shift')
        second = self.find('.vertex.selected').get_attribute('data-node')
        self.assertEqual({first, second}, {'p2', 'p3'})
        self.assertIn('Shift', hint)
        self.find(f'[data-node="{first}"]').press('Enter')
        expect(self.find('.vertex.selected')).to_have_attribute('data-node', first)
        self.p.mouse.click(x, y)
        expect(self.find('.vertex.selected')).to_have_attribute('data-node', first)
        self.assertEqual(self.raw('export'), before)

    def test_touch_and_keyboard(self):
        self.fixture(touch=True)
        self.find('[data-node="p1"]').press('Enter')
        self.panel('Anchor 1', 1)
        key, x, y, hit = self.centers()[0]
        self.assertNotEqual(key, hit)
        self.p.touchscreen.tap(x, y)
        self.panel('Anchor 0', 1)
        self.find('[data-node="p0"]').focus()
        self.p.keyboard.press('Tab')
        self.p.keyboard.press('Enter')
        self.panel('Anchor 1', 1)

    def test_drag_preserves_z(self):
        self.fixture()
        self.find('[data-node="p1"]').press('Enter')
        self.panel('Anchor 1', 1)
        self.find('#canvas').press('=')
        self.p.keyboard.press('ArrowLeft')
        old = self.centers()
        key, x, y, hit = old[0]
        self.assertNotEqual(key, hit)
        self.p.mouse.move(x, y)
        self.p.mouse.down()
        self.p.mouse.move(x - 45, y - 30, steps=5)
        self.p.mouse.up()
        moved = self.centers()
        self.assertAlmostEqual(moved[0][1], x - 45, delta=1)
        self.assertAlmostEqual(moved[1][1], old[1][1], delta=1)
        self.p.mouse.click(*moved[0][1:3])
        self.panel('Anchor 0', 1)
        self.act('edit')
        self.menu('usePoint')
        self.submit()
        self.panel('Anchor 0', 2)
        x1, y1, z = self.cli('show', 'p0')['components'][0]['xyz']
        self.assertLess(x1, 0)
        self.assertLess(y1, 0)
        self.assertEqual(z, -.7)
        self.assertEqual(self.cli('show', 'p1')['components'][0]['xyz'], [.04, 0, .2])


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(Workbench(n) for n in Workbench.__dict__ if n.startswith('test_'))


if __name__ == '__main__':
    unittest.main()
