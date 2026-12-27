"""Check the emitted standalone inspector on synthetic markers."""
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from core.atlas import offline


def reader(points):
    markers = [
        dict(id=key, title=key, version=1, kind='Target', xyz=pos, radius=None,
             source='Synthetic test', measure='Unknown', priority=80-i, info={},
             body='', clipped=False, unsettled=False, risk=0)
        for i, (key, pos) in enumerate(zip(['alpha', 'bravo', 'charlie', 'delta'], points))
    ]
    return offline(dict(format='lattice/atlas/v1', version='test', snapshot='test',
                        name='Synthetic markers', lock=None, space='physical', unit='kpc',
                        frame='XYZ', omitted=0, points=markers))


def inspect(page, path, key, chart):
    page.goto(path.as_uri())
    page.click('#two')
    page.select_option('#plane', chart)
    page.click('#compare')
    page.fill('#query', key)
    page.press('#query', 'Enter')
    page.locator('#projected').filter(has_text='Depth').wait_for()
    label, gap, readout = (' '.join(page.locator('#'+name).inner_text().split())
                           for name in ('flatNote', 'distance', 'projected'))
    print(label, gap, readout, sep=' | ')
    assert key in page.locator('#target').inner_text()
    return label, gap, readout


def pan_grid(page, path):
    # Record canvas calls in CSS pixels. A large coordinate origin must
    # not absorb a pan smaller than one ulp of that absolute coordinate.
    page.add_init_script("""(() => {
      const ctx = CanvasRenderingContext2D.prototype
      let last
      for (const method of ['fillRect', 'arc', 'lineTo']) {
        const draw = ctx[method]
        ctx[method] = function(...args) {
          const [x,y] = args
          if (method === 'fillRect' && x === 0 && y === 0)
            window.frameProbe = {grid:[[],[]], dots:[]}
          if (method === 'arc') frameProbe.dots.push([x,y])
          if (method === 'lineTo') {
            if (last && x === last[0] && last[1] === 0 && y > 100) frameProbe.grid[0].push(x)
            if (last && y === last[1] && last[0] === 0 && x > 100) frameProbe.grid[1].push(y)
            last = [x,y]
          }
          return draw.apply(this, args)
        }
      }
    })()""")
    page.goto(path.as_uri())
    page.click('#two')

    def observed():
        return page.evaluate('''() => new Promise(resolve => requestAnimationFrame(
          () => requestAnimationFrame(() => resolve(window.frameProbe))))''')

    before = observed()
    assert min(map(len, before['grid'])) > 3
    for axis, key in enumerate(['ArrowRight', 'ArrowDown']):
        dot = before['dots'][0][axis]
        lines = before['grid'][axis]
        start = lines[len(lines)//2]
        page.locator('#map').press(key)
        after = observed()
        shift = after['dots'][0][axis] - dot
        moved = min(after['grid'][axis], key=lambda x: abs(x-start-shift)) - start
        print(key, 'marker', shift, 'grid', moved)
        assert abs(shift-18) < 1e-8 and abs(moved-shift) < 1e-8, (shift, moved)
        before = after


def check(engine, directory):
    options = {}
    if engine.name == 'chromium' and os.environ.get('LATTICE_CHROMIUM'):
        options['executable_path'] = os.environ['LATTICE_CHROMIUM']
    browser = engine.launch(**options)
    print(engine.name, browser.version)
    page = browser.new_page(reduced_motion='reduce')
    page.set_default_timeout(5000)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    try:
        label, gap, reading = inspect(page, directory / 'exact.html', 'charlie', 'uv')
        assert 'All centre distances' in label
        assert gap == '6.1644e+11 kpc'
        assert reading == f'U–V {gap} · Depth 0 kpc', reading
        page.select_option('#plane', 'xy')
        page.locator('#projected').filter(has_text='X–Y').wait_for()
        projection = ' '.join(page.locator('#projected').inner_text().split())
        assert projection == 'X–Y 5.8310e+11 kpc · Depth 2.0000e+11 kpc', projection
        page.click('#three')
        page.locator('#projected').filter(has_text='On screen').wait_for()
        assert re.search(r'Depth [1-9]', page.locator('#projected').inner_text())
        assert page.locator('#distance').inner_text() == gap
        label, _, reading = inspect(page, directory / 'sliver.html', 'delta', 'xy')
        assert 'No flat map' in label
        assert page.locator('#plane option').count() == 3
        assert reading == 'X–Y 1.4142e+11 kpc · Depth 1.0000e-12 kpc', reading
        _, gap, reading = inspect(page, directory / 'end-on.html', 'bravo', 'xy')
        assert gap == '3 kpc' and reading == 'X–Y 0 kpc · Depth 3 kpc'
        pan_grid(page, directory / 'grid.html')
        assert not errors, errors
    finally:
        browser.close()


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions on')
    with TemporaryDirectory() as tmp, sync_playwright() as api:
        directory = Path(tmp)
        for name, points in (
            ('exact', [[0, 0, 0], [1e11, 2e11, 3e11], [3e11, 5e11, 2e11]]),
            ('sliver', [[0, 0, 0], [1e11, 0, 0], [0, 1e11, 0], [1e11, 1e11, 1e-12]]),
            ('end-on', [[0, 0, 0], [0, 0, 3]]),
            ('grid', [[1e12-d, -1e12+d, 0] for d in [2**-11, 2**-12, 0]]),
        ):
            (directory / (name+'.html')).write_bytes(reader(points))
        engines = {'chromium': api.chromium, 'firefox': api.firefox}
        for engine in sys.argv[1:] or ['chromium']:
            check(engines[engine], directory)
