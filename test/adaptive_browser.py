"""Browser regression checks for the position editor and adaptive Field."""
import json
import unittest

from playwright.sync_api import expect
import browser


class Adaptive(browser.Browser):
    def test_saved_xyz(self):
        self.cli('init')
        self.start()
        self.click('header [data-a=create]')
        self.field('id').fill('trial')
        self.field('title').fill('Trial')
        self.click('.positionPanel summary')
        self.field('coord0').fill('-0.8')
        self.submit(error=True)
        self.field('coord1').fill('0')
        self.field('coord2').fill('1')
        self.field('featured').check()
        self.click('#timeBounds')
        self.field('tick0').fill('0')
        self.field('tick1').fill('3')
        self.submit()
        self.panel('Trial',1)
        expect(self.find('[data-node=trial]')).to_have_attribute('data-xyz','-0.8,0,1')
        r=self.cli('show','trial')
        self.assertIn(dict(type='lattice/placement/v1',xyz=[-.8,0,1],featured=True),r['components'])
        self.assertIn(dict(type='lattice/time/v1',start=0,end=3),r['components'])
        before=self.raw('export')
        self.act('settings')
        self.field('meaning0').fill('Phase <one>')
        self.submit()
        expect(self.find('#axisLegend')).to_contain_text('Phase <one>')
        self.p.reload();self.ready()
        self.click('#fullField')
        expect(self.find('#fieldReadout')).to_contain_text('1 / 1')
        expect(self.find('#axisLegend')).to_contain_text('Phase <one>')
        self.click('[data-projection="2d"]')
        expect(self.find('[data-node=trial]')).to_be_visible()
        self.click('[data-projection="3d"]')
        self.click('#fullField')
        self.act('settings')
        self.field('placements').uncheck()
        self.submit()
        expect(self.find('#axisLegend')).to_contain_text('Automatic')
        self.assertEqual(self.raw('export'),before)
        self.act('settings')
        self.field('placements').check()
        self.submit()
        self.act('edit')
        self.menu('clearPoint')
        self.field('featured').uncheck()
        self.submit()
        self.panel('Trial',2)
        self.assertEqual(self.cli('show','trial')['components'],[dict(type='lattice/time/v1',start=0,end=3)])
        self.click('#exploreTime')
        expect(self.find('#reelBody')).to_have_attribute('aria-busy','false')
        self.click('[data-axis=step]')
        self.find('#frame').evaluate("s=>{s.value=1;s.dispatchEvent(new Event('input'))}")
        expect(self.find('[data-node=trial]')).to_have_attribute('data-xyz','-0.8,0,1')

    def test_group_quiet_and_reversible(self):
        self.cli('init','--sample','archipelago')
        self.start()
        before=self.raw('export')
        info=self.find('#fieldReadout')
        expect(info).to_contain_text('groups')
        def count(name):
            return int(info.get_attribute('data-'+name))
        self.assertLess(count('drawn'),2068)
        self.assertEqual(count('culled'),0)
        self.act('settings')
        self.field('detail').select_option('off')
        self.submit()
        expect(info).to_have_attribute('data-groups','0')
        self.assertEqual(count('resident'),2068)
        self.act('settings')
        self.field('detail').select_option('auto')
        self.submit()
        expect(info).to_contain_text('groups')
        self.click('#locate')
        expect(info).not_to_contain_text('2068 / 2068')
        self.assertGreater(count('culled'),0)
        self.click('#scale')
        expect(info).to_contain_text('2068 / 2068')
        self.assertEqual(self.raw('export'),before)

    def test_coincident_groups(self):
        self.cli('init')
        # Ninety-nine overlapping records and a remote landmark. The default
        # selection must not be the center of the coincident group.
        changes=[dict(op='create',id='a',title='First',components=[dict(type='lattice/placement/v1',xyz=[1,1,1],featured=True)])]
        for i in range(99):
            changes.append(dict(op='create',id='n'+str(i),title='Center '+str(i),
                                components=[dict(type='lattice/placement/v1',xyz=[0,0,0],featured=False)]))
        self.cli('apply','-',data=json.dumps(dict(expected=0,changes=changes)).encode())
        self.start()
        self.act('settings')
        self.field('detail').select_option('always')
        self.submit()
        self.click('#fullField')
        info=self.find('#fieldReadout')
        expect(info).to_have_attribute('data-groups','1')
        expect(info).to_have_attribute('data-resident','1')
        x,y=self.find('#world').evaluate("e=>{const m=e.getScreenCTM();return [m.e,m.f]}")
        self.p.mouse.move(x,y)
        expect(self.find('#hint')).to_contain_text('99 records')
        self.p.mouse.click(x,y)
        expect(self.find('#scale')).to_have_text('240%')
        self.panel('First',1)
        self.click('#scale')
        expect(info).to_contain_text('100 / 100')


def load_tests(loader,tests,pattern):
    return unittest.TestSuite(Adaptive(n) for n in Adaptive.__dict__ if n.startswith('test_'))

if __name__=='__main__':
    unittest.main()
