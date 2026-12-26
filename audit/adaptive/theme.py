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

    def test_forced_palette(self):
        self.start()
        for scheme in ['dark','light']:
            with self.subTest(forced=scheme):
                self.p.emulate_media(forced_colors='active',color_scheme=scheme)
                if not self.p.evaluate("matchMedia('(forced-colors: active)').matches"):
                    self.skipTest('No emulated forced colors')
                expect(self.find('.vertex')).to_have_count(17)
                self.shot('forced-'+scheme)
                state=self.p.evaluate("""()=>{
                    const el=document.createElement('span')
                    document.body.append(el)
                    const color=v=>{el.style.color=v;return getComputedStyle(el).color}
                    const bg=color('Canvas'),fg=color('CanvasText')
                    el.remove()
                    const label=getComputedStyle(document.querySelector('.vertex text'))
                    const choices=Array.from(document.querySelectorAll('#projection button'))
                    const marked=choices.filter(e=>getComputedStyle(e).textDecorationLine.includes('underline'))
                    return {bg,fg,fill:label.fill,stroke:label.stroke,active:marked.map(e=>e.getAttribute('aria-pressed'))}
                }""")
                self.assertEqual(state['active'],['true'])
                self.assertEqual((state['fill'],state['stroke']),(state['fg'],state['bg']))

    def test_coordinate_controls(self):
        self.start()
        expect(self.find('.vertex')).to_have_count(17)
        before=self.find('.vertex').first.element_handle()
        self.act('settings')
        for i,axis in enumerate("XYZ"):
            self.field('meaning'+str(i)).fill(axis*32)
        self.submit()
        before.wait_for_element_state('hidden')
        self.act('edit')
        self.click('.positionPanel summary')
        self.menu('usePoint')
        for i,axis in enumerate("XYZ"):
            self.assertNotEqual(self.field('coord'+str(i)).input_value(),'')
            expect(self.find('.positionPanel')).to_contain_text(axis*32)
        for w,h in [(1100,820),(476,660),(375,680),(320,568),(640,360)]:
            with self.subTest(width=w,height=h):
                self.p.set_viewport_size(dict(width=w,height=h))
                self.field('coord1').evaluate("e=>e.scrollIntoView({block:'center'})")
                self.shot('xyz-'+str(w))
                bad=self.p.evaluate("""()=>{
                    const panel=document.querySelector('.positionPanel')
                    const items=[document.querySelector('#modal'),panel,...panel.querySelectorAll('label,button')]
                    return items.filter(e=>e.clientWidth+1<e.scrollWidth||e.clientHeight+1<e.scrollHeight&&e.matches('button'))
                                .map(e=>e.outerHTML.slice(0,120))
                }""")
                self.assertEqual(bad,[])
                for name in ['coord0','coord1','coord2','featured']:
                    field=self.field(name)
                    field.scroll_into_view_if_needed()
                    self.assertTrue(field.evaluate("""e=>{
                        const r=e.getBoundingClientRect()
                        return e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))
                    }"""),name)
        self.menu('clearPoint')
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
