"""Capture unedited browser views from the two public fixtures."""
import os
import sys
from pathlib import Path
import unittest

from playwright.sync_api import expect
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'test'))
import browser


class Screens(browser.Browser):
    def capture(self, name):
        self.p.evaluate('document.fonts.ready')
        self.p.mouse.move(4, 4)
        self.p.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true))))')
        self.p.screenshot(path=str(Path(os.environ['CAPTURE_DIR'])/(name+'.png')))

    def test_coast(self):
        self.cli('import', ROOT / 'examples/Coast.json')
        self.start(width=1480, height=950)
        self.act('regions')
        expect(self.find('#total')).to_contain_text('24')
        self.find('#items button').filter(has_text='Can we compare visits?').click()
        expect(self.find('#read')).to_be_visible()
        self.capture('coast')
        self.click('#close')
        self.click('#theme')
        self.find('#items button').filter(has_text='Pacific coast').click()
        self.find('#items button').filter(has_text='Monterey Bay').click()
        expect(self.find('#title')).to_have_text('Monterey Bay')
        self.click('#d2')
        expect(self.find('#d2')).to_have_attribute('aria-pressed','true')
        self.capture('bay')

    def test_field(self):
        self.cli('init', '--sample', 'strata')
        self.start(width=1480, height=950)
        expect(self.find('#fieldReadout')).to_contain_text('groups')
        self.capture('field')


def load_tests(loader, tests, pattern):
    return unittest.TestSuite([Screens('test_coast'), Screens('test_field')])


if __name__ == '__main__':
    unittest.main()
