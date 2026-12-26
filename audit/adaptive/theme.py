"""Check palette, settings, navigation and small screens in a built checkout.

From the project root: python3 -B audit/adaptive/theme.py [-v] [--shots NEW_FOLDER]
Respects LATTICE_CHROMIUM and LATTICE_ENGINE like test/browser.py. The test
can be supplied by absolute path to repeat it against an older checkout.
"""
from pathlib import Path
from argparse import ArgumentParser
import sys
import unittest

from playwright.sync_api import expect
sys.path.insert(0, str(Path.cwd() / "test"))
from browser import Browser


def luminance(rgb):
    def linear(v):
        c = v / 255
        return c / 12.92 if c <= 0.04045 else ((c + .055) / 1.055) ** 2.4
    return sum(w * linear(c) for c, w in zip(rgb, (.2126, .7152, .0722), strict=True))


def contrast(a, b):
    lo, hi = sorted([luminance(a), luminance(b)])
    return (hi + .05) / (lo + .05)


class Themes(Browser):
    # Only new checks here. Existing regressions run separately.
    def shot(self, name):
        if shots is not None:
            self.p.evaluate('document.fonts.ready')
            self.p.screenshot(path=shots / (name + '.png'), animations='disabled')

    def set_theme(self, theme):
        expect(self.find('.vertex')).to_have_count(17)
        before = self.find('.vertex').first.element_handle()
        self.act('settings')
        self.field('theme').select_option(theme)
        self.submit()
        # A modal closes before its requested layout arrives. Wait for replacement,
        # otherwise Firefox can abort the in-flight response during the reload.
        before.wait_for_element_state('hidden')
        expect(self.find('.vertex')).to_have_count(17)
        expect(self.find('html')).to_have_attribute('data-theme', theme)
        self.p.reload()
        self.ready()
        expect(self.find('html')).to_have_attribute('data-theme', theme)

    def test_colors(self):
        self.start()
        for theme in ['dark', 'light']:
            self.set_theme(theme)
            self.act('settings')
            palette = self.p.evaluate("""() => {
                const names='bg map panel high hi2 ink muted quiet mint mintbg mintink warn warnbg bad seed active catalyst'.split(' ')
                const rgb = s => s.match(/\\d+/g).map(Number)
                const node = document.createElement('span')
                document.body.append(node)
                const read = n => {
                    node.style.color='var(--'+n+')'
                    return rgb(getComputedStyle(node).color)
                }
                const p=Object.fromEntries(names.map(n=>[n,read(n)]))
                node.remove()
                const input = getComputedStyle(document.querySelector('select[name=theme]'))
                return {...p,border:rgb(input.borderTopColor),box:rgb(input.backgroundColor)}
            }""")
            pairs=[]
            def check(name, a, b, minimum=4.5):
                value=contrast(a,b)
                pairs.append((value,name))
                with self.subTest(theme=theme,pair=name):
                    self.assertGreaterEqual(value,minimum)
            for fg in ('ink','muted','quiet','mint','seed','active','catalyst','bad','warn'):
                for bg in ('bg','panel','high','hi2','map'):
                    check(fg+'/'+bg,palette[fg],palette[bg])
            for fg,bg in [('mintink','mint'),('mint','mintbg'),('warn','warnbg'),('muted','warnbg')]:
                check(fg+'/'+bg,palette[fg],palette[bg])
            for role in ['active','seed','catalyst']:
                bg = [a*.11+b*.89 for a,b in zip(palette[role],palette['panel'])]
                check(role+'/badge',palette[role],bg)
            print(theme, len(pairs), 'palette pairs. Lowest contrast', min(pairs), flush=True)
            check('field border',palette['border'],palette['box'],3)
            print(theme,'field border',contrast(palette['border'],palette['box']),flush=True)
            self.dismiss()

    def test_dimensions(self):
        self.start()
        for theme in ['dark','light']:
            self.set_theme(theme)
            for w,h in [(1440,900),(1024,768),(768,1024),(390,844),(320,568),(640,360)]:
                with self.subTest(theme=theme, width=w):
                    self.p.set_viewport_size(dict(width=w,height=h))
                    self.p.reload()
                    self.ready()
                    expect(self.find('.vertex')).to_have_count(17)
                    self.shot(f'{theme}-{w}')
                    self.act('settings')
                    self.shot(f'{theme}-{w}-settings')
                    try:
                        overflow=self.p.evaluate("""()=>['header','#modal','.preferences'].flatMap(s=>{
                          const e=document.querySelector(s)
                          return e&&e.scrollWidth>e.clientWidth+1 ? [[s,e.scrollWidth-e.clientWidth]] : []
                        })""")
                        self.assertEqual(overflow,[])
                        self.field("theme").focus()
                        for _ in range(32):
                            hidden=self.p.evaluate("""()=>{
                               const e=document.activeElement,r=e.getBoundingClientRect()
                               return !e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))
                            }""")
                            self.assertFalse(hidden,self.p.evaluate("document.activeElement.outerHTML.slice(0,120)"))
                            if self.p.evaluate("document.activeElement.matches('.foot .primary')"):
                                break
                            self.p.keyboard.press('Tab')
                        else:
                            self.fail('Save not reached')
                    finally:
                        self.dismiss()
        self.p.set_viewport_size(dict(width=1440,height=900))
        for theme in ['dark','light']:
            self.set_theme(theme)
            self.click('#fullField')
            expect(self.find('#fieldReadout')).to_be_visible()
            self.shot(theme+'-field')
            self.click('#exploreTime')
            expect(self.find('#timeRoom')).to_be_visible()
            expect(self.find('#reelBody')).to_have_attribute('aria-busy','false')
            self.shot(theme+'-time')
            self.click('#leaveTime')
            expect(self.find('#timeRoom')).to_be_hidden()
            # Wait for the confirmed return to live mode before closing this page.
            expect(self.find('#fieldReadout')).to_be_visible()
            self.click('#fullField')
            expect(self.find('.vertex')).to_have_count(17)


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--shots',type=Path)
    parser.add_argument('-v',action='store_true')
    args=parser.parse_args()
    shots=args.shots
    if shots:
        shots.mkdir()
    suite=unittest.TestSuite(Themes(k) for k in Themes.__dict__ if k.startswith('test_'))
    result=unittest.TextTestRunner(verbosity=2 if args.v else 1).run(suite)
    sys.exit(not result.wasSuccessful())
