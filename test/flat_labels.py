"""Run python3 -B test/flat_labels.py -v after make all."""
import json
import unittest

from playwright.sync_api import expect
import browser


class FlatLabels(browser.Browser):
    def flat(self, n):
        self.start(width=1480, height=950)
        self.click('[data-projection="2d"]')
        expect(self.find('.vertex:not([data-xyz])')).to_have_count(n)
        expect(self.find('.vertex.selected text')).to_be_visible()

    def disjoint(self, minimum=1):
        boxes = self.find('.vertex text:visible').evaluate_all("""labels=>labels.map(el=>{
            const b=el.getBoundingClientRect()
            return [el.parentElement.dataset.node,b.left,b.top,b.right,b.bottom]
        })""")
        self.assertGreaterEqual(len(boxes), minimum)
        self.assertIn(self.find('.vertex.selected').get_attribute('data-node'), [row[0] for row in boxes])
        overlaps = [(k,j) for i,(k,l,t,r,b) in enumerate(boxes) for j,x,y,u,v in boxes[:i]
                    if x < r and l < u and y < b and t < v]
        self.assertEqual(len(overlaps), 0, f"{len(overlaps)} collisions, first four {overlaps[:4]}")
        return len(boxes)

    def test_strata_at_multiple_scales(self):
        self.cli('init','--sample','strata')
        self.flat(40)
        self.disjoint(4)
        self.find('#canvas').focus()
        for key in ['-'] * 5 + ['0'] + ['='] * 3:
            self.p.keyboard.press(key)
            self.disjoint()
        self.assertEqual(self.find('.vertex[aria-label]').count(),40)

    def fixture(self, positions):
        self.cli('init')
        records = [dict(op='create', id=f'p{i}', title=f'Measurement {i}',
                        components=[dict(type='lattice/placement/v1', featured=False, xyz=xyz)])
                   for i,xyz in enumerate(positions)]
        self.cli('apply', '-', data=json.dumps(dict(expected=0, changes=records)).encode())
        self.flat(len(positions))

    def labels(self, setting):
        self.act('settings')
        self.field('labels').select_option(setting)
        self.submit()

    def test_stack_retains_focus_and_explicit_label_modes(self):
        self.fixture([[0, 0, i/10] for i in range(10)])
        self.disjoint()
        for key in ('p8','p5'):
            self.find('[data-node='+key+']').press('Enter')
            expect(self.find('.vertex.selected')).to_have_attribute('data-node', key)
            self.disjoint()
        self.labels('all')
        expect(self.find('.vertex text:visible')).to_have_count(10)
        self.labels('none')
        expect(self.find('.vertex text:visible')).to_have_count(1)
        self.disjoint()
        self.labels('auto')
        self.disjoint()

    def test_release_replans_labels_after_drag(self):
        self.fixture([[-.55,0,0],[.55,0,0],[.55,0,.4]])
        self.disjoint(3)
        def center(k):
            box=self.find(f'[data-node={k}] .core').bounding_box()
            return box['x']+box['width']/2,box['y']+box['height']/2
        self.p.mouse.move(*center('p0'))
        self.p.mouse.down()
        self.p.mouse.move(*center('p2'),steps=8)
        self.p.mouse.up()
        self.assertLessEqual(self.disjoint(),2)

    def test_sparse_view_retains_names(self):
        self.flat(17)
        self.disjoint(12)

    def test_zoom_reveals_hidden_names_without_moving_nodes(self):
        self.fixture([[-.1,0,0],[0,0,0],[.1,0,0]])
        points = self.find('.vertex')
        positions = 'els=>els.map(el=>el.getAttribute("transform"))'
        fixed = points.evaluate_all(positions)
        diameters = lambda: self.find('.vertex .outline').evaluate_all(
            'els=>els.map(el=>el.getBoundingClientRect().width)')
        fitted = diameters()
        self.assertEqual(self.disjoint(),2)
        self.find('#canvas').focus()
        for _ in range(6):
            self.p.keyboard.press('=')
            self.disjoint()
        self.disjoint(3)
        for old,new in zip(fitted, diameters(), strict=True):
            self.assertAlmostEqual(old, new, delta=.2)
        self.find('[data-node=p2] .core').click()
        self.panel('Measurement 2', 1)
        self.find('#canvas').focus()
        self.p.keyboard.press('0')
        self.assertEqual(self.disjoint(),2)
        self.assertEqual(points.evaluate_all(positions),fixed)

    def test_flat_arrows_keep_their_extent_across_zoom(self):
        self.cli('init')
        rows = [dict(op='create', id=f'p{i}', title=f'Anchor {i}',
                     components=[dict(type='lattice/placement/v1', featured=False, xyz=[x,0,0])],
                     links=[dict(to='p0')] if i else []) for i,x in enumerate((-.15,.15))]
        self.cli('apply','-', data=json.dumps(dict(expected=0, changes=rows)).encode())
        self.flat(2)
        arrow = self.find('.thread .arrow')
        def extent():
            return arrow.evaluate("""el=>{
                const b=el.getBBox(), m=el.getScreenCTM()
                return b.height*Math.hypot(m.c,m.d)
            }""")
        start = extent()
        self.find('#canvas').focus()
        for _ in range(6):
            self.p.keyboard.press('=')
        self.assertAlmostEqual(extent(),start,delta=.2)
        expect(self.find('.thread .fiber')).to_have_css('vector-effect','non-scaling-stroke')
        self.click('[data-projection="3d"]')
        expect(self.find('.vertex[data-xyz]')).to_have_count(2)
        expect(self.find('.thread .fiber')).to_have_css('vector-effect','none')


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(FlatLabels(name) for name in FlatLabels.__dict__ if name.startswith('test_'))


if __name__=='__main__':
    unittest.main()
