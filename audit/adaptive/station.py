"""Taylor's ±8 m challenge. Run in a built checkout with Playwright."""
import json
from pathlib import Path
import sys
import unittest

from playwright.sync_api import expect
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'test'))
import browser


class Station(browser.Browser):
    def test_earlier_coordinate(self):
        self.cli('init')
        self.start()
        self.click('header [data-a=create]')
        self.field('id').fill('station')
        self.field('title').fill('Station')
        self.click('.positionPanel summary')
        for k, value in enumerate(['-0.1','0','0']):
            self.field('coord'+str(k)).fill(value)
        self.submit()
        self.panel('Station',1)
        self.act('edit')
        self.field('coord0').fill('0.1')
        self.submit()
        self.panel('Station',2)
        before=self.raw('export')
        steps=json.loads(before)['revisions']
        self.assertEqual([80*r['components'][0]['xyz'][0] for r in steps],[-8,8])
        self.click('#exploreTime')
        expect(self.find('#reelBody')).to_have_attribute('aria-busy','false')
        self.click('[data-axis=step]')
        for field in [False,True]:
            if field:
                self.click('#fullField')
                expect(self.find('#fieldReadout')).to_contain_text('1 / 1')
            for revision,x in [(1,'-0.1'),(2,'0.1'),(1,'-0.1')]:
                self.find('#frame').evaluate(" (s,i)=>{s.value=i;s.dispatchEvent(new Event('input'))}",revision)
                expect(self.find('#reelBody')).to_have_attribute('aria-busy','false')
                expect(self.find('#frameName')).to_contain_text('v'+str(revision))
                expect(self.find('#axisLegend')).to_contain_text('X '+x+' ·')
                if not field:
                    expect(self.find('[data-node=station]')).to_have_attribute('data-xyz',x+',0,0')
        self.click('#leaveTime')
        self.panel('Station',2)
        self.assertEqual(self.raw('export'),before)


def load_tests(loader, tests, pattern):
    return unittest.TestSuite([Station('test_earlier_coordinate')])


if __name__=='__main__':
    unittest.main()
