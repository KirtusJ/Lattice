"""Observe both ruler centres in the documented Y–Z example under resize.

From a built checkout, use --grid after the file name for 510 sizes.
    python3 audit/virgo/reader/fit.py chrome [path-or-url]
    python3 audit/virgo/reader/fit.py firefox [path-or-url]
"""
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

VIEWPORTS = [
    (320,568),(360,640),(375,667),(375,700),(390,844),(412,915),
    (430,932),(800,600),(780,390),(720,360),(667,375),(568,320),
    (644,380),(1024,600),(1280,720),(1024,768),(768,1024),(1280,1024),
]
OBSERVE = """() => {
  const prototype = CanvasRenderingContext2D.prototype, lineTo = prototype.lineTo
  window.endpoints = []
  prototype.lineTo = function(x, y) {
    if (this.canvas.id === 'map' && this.getLineDash().join(',') === '6,5') {
      window.endpoints.push([x,y])
      window.endpoints = window.endpoints.slice(-2)
    }
    return lineTo.apply(this, arguments)
  }
}"""
READ = """async () => {
  for(let i=0; i<4; i++) await new Promise(requestAnimationFrame)
  const rr = document.getElementById('map').getBoundingClientRect()
  const hits = window.endpoints.map(([xx, yy]) => {
    const x = rr.left + xx, y = rr.top + yy
    const target = document.elementFromPoint(x, y)?.closest('button, canvas, .float')?.id
    const occluders = ['scale','stops','views','tools','heading','zoom'].filter(id => {
      const r = document.getElementById(id).getBoundingClientRect()
      return x >= r.left && x <= r.right && y >= r.top && y <= r.bottom
    })
    return [Math.round(x), Math.round(y), target, ...occluders]
  })
  return [Math.round(rr.width), Math.round(rr.height), hits]
}"""


def check(browser, url):
    page = browser.new_page(reduced_motion='reduce')
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(url)
    page.wait_for_selector('#title:has-text("Milky Way")')
    page.evaluate(OBSERVE)
    pair = ('pgc_41361','mw') if '--m87' in sys.argv else ('pgc_39718','pgc_41729')
    for button, query in zip(('find','compare'),pair):
        page.click('#' + button)
        page.fill('#query', query)
        page.press('#query', 'Enter')
    assert all(key+' · v1' in page.locator('#target').inner_text() for key in pair)
    page.click('#two')
    page.select_option('#plane', 'yz')
    page.wait_for_selector('#projected:has-text("Y–Z")')
    page.evaluate('document.fonts.ready')
    hidden, intercept, affected = 0, 0, 0
    for w, h in VIEWPORTS:
        page.set_viewport_size({'width': w, 'height': h})
        page.wait_for_function("([w,h]) => innerWidth === w && innerHeight === h", arg=[w,h])
        metrics = page.evaluate(READ)
        hits = metrics[2]
        assert len(hits) == 2 and hits[0][0] != hits[1][0], metrics
        covered = sum(len(row) > 3 for row in hits)
        blocked = sum(row[2] != 'map' for row in hits)
        hidden += covered
        intercept += blocked
        affected += int(bool(covered or blocked))
        if covered or blocked or '--grid' not in sys.argv:
            print(w, h, metrics, flush=True)
    print(f'{len(VIEWPORTS)} viewports, {affected} affected, {hidden} covered centres, '
          f'{intercept} pointer interceptions, {len(errors)} page errors', flush=True)
    assert not errors, errors
    return bool(affected)


if __name__ == '__main__':
    if '--grid' in sys.argv:
        from viewports import widths, heights
        VIEWPORTS = [(w,h) for w in widths for h in heights]
    target = sys.argv[2] if len(sys.argv) > 2 else 'docs/example/Virgo.html'
    if '://' not in target:
        target = Path(target).resolve().as_uri()
    with sync_playwright() as pw:
        browser = (pw.chromium.launch(executable_path=os.getenv('LATTICE_CHROMIUM'))
                   if sys.argv[1] in ('chrome', 'chromium') else pw.firefox.launch())
        sys.exit(check(browser, target))
