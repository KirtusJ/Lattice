"""Check fresh ruler centres over zoomed and projected pairs in the offline reader."""
import os
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

from fit import VIEWPORTS, OBSERVE, READ

CHANGE = """view => {
    window.endpoints = []
    if (view === '3d') document.querySelector('#three').click()
    else {
        const plane = document.querySelector('#plane')
        plane.value = view
        if (plane.value !== view) throw Error('Missing chart ' + view)
        plane.dispatchEvent(new Event('change'))
    }
    if (document.querySelector('#two').getAttribute('aria-pressed') !== String(view !== '3d'))
        throw Error('Unexpected plane state')
}"""


def check(browser):
    page = browser.new_page(reduced_motion="reduce")
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(Path('docs/example/Virgo.html').resolve().as_uri())
    page.wait_for_selector('#title:has-text("Milky Way")')
    page.evaluate(OBSERVE)
    page.evaluate("document.fonts.ready")
    cases = [('pgc_41361','mw'), ('mw','m_031'), ('m_031','m_032'),
             ('pgc_39718','pgc_41729'), ('pgc_37967','pgc_37969')]
    conflicts = 0
    for pair in cases:
        if page.is_visible('#clear'):
            page.click('#clear')
        for button, key in zip(('find','compare'), pair):
            page.click('#'+button)
            page.fill('#query',key)
            page.press('#query','Enter')
        target = page.locator('#target').inner_text()
        assert all(key+' · v1' in target for key in pair), target
        checked = 0
        for w,h in VIEWPORTS:
            page.set_viewport_size(dict(width=w,height=h))
            page.wait_for_function('([w,h]) => innerWidth === w && innerHeight === h',arg=[w,h])
            for view in ('3d','xy','yz','xz'):
                page.evaluate(CHANGE, view)
                hits = page.evaluate(READ)[2]
                assert len(hits)==2 and hits[0][:2]!=hits[1][:2], (w,h,view,hits)
                checked += 2
                if any(len(row)>3 or row[2]!='map' for row in hits):
                    print('Obstruction',w,h,view,hits,flush=True)
                    conflicts += 1
        print(pair,checked,'fresh ruler endpoints',flush=True)
    print(len(errors),'page errors,', conflicts,'obstructed cases',flush=True)
    assert not errors and not conflicts, errors


if __name__=='__main__':
    with sync_playwright() as pw:
        engine = sys.argv[1]
        binary = os.getenv('LATTICE_CHROMIUM') if engine=='chromium' else None
        launched = getattr(pw, engine).launch(executable_path=binary)
        print(engine, launched.version, flush=True)
        check(launched)
        launched.close()
