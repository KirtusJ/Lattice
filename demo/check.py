"""Compare a built tour to the fixtures and exercise it in an offline browser."""
import base64
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.placement import index as positions
from core.field import field
from core.render import volume
from core.sample import sample
from core.temporal import slice_graph
from core.workspace import View


def verify_data(book, name):
    doc = sample(name)
    view = View(doc)
    assert book['meta']['name'] == doc['name']
    assert book['meta']['placements'] == positions(doc)
    assert book['field'] == [[k, list(point)] for k, point in zip(view.keys, field(view), strict=True)]
    for r in doc['revisions']:
        key = r['id']+'@'+str(r['version'])
        assert book['detail'][key] == dict(body=r['body'][:800], long=len(r['body']) > 800,
                                         links=r['links'][:100], count=len(r['links']), parent=r['parent'])
    assert len(book['detail']) == len(doc['revisions'])
    if 'local' in book:
        ids = list(view.keys)
        assert book['local'] == dict(zip(ids, volume(view, ids), strict=True))
    assert book['live'] == slice_graph(doc)
    for snapshot in doc['locks']:
        key = snapshot['name']
        assert book['lock'][key] == slice_graph(doc, lock=key)
    for tick in range(1, book['days']+1):
        assert book['tick'][str(tick)] == slice_graph(doc, tick=tick)
    if 'step' in book:
        assert len(book['step']) == len(doc['revisions'])+1
        for i, frame in enumerate(book['step']):
            assert frame == slice_graph(doc, step=i)
    print(name, len(book['field']), "positions,", len(book['detail']), "details checked")


def ready(page):
    expect(page.locator('#reelBody')).to_have_attribute('aria-busy', 'false')


def check_script_policy(browser, html):
    """A single extra space must invalidate the saved executable script."""
    with TemporaryDirectory() as root:
        path = Path(root) / "changed.html"
        path.write_text(html.replace("<script>", "<script> ", 1), encoding="utf-8")
        page = browser.new_page(offline=True)
        page.add_init_script("""document.addEventListener('securitypolicyviolation', e=>{
            if(e.blockedURI==='inline'&&e.effectiveDirective.startsWith('script-src'))
                document.documentElement.dataset.scriptBlocked='yes'
        })""")
        page.goto(path.as_uri())
        expect(page.locator("html")).to_have_attribute("data-script-blocked", "yes")
        expect(page.locator("#sample")).to_have_count(0)
        page.close()
        print("Changed script blocked by browser policy")


def run(path):
    html = path.read_text(encoding='utf-8')
    assert "<title>Lattice · Interactive tour</title>" in html
    body, = re.findall(r"<script>(.*?)</script>", html, re.S)
    token = base64.b64encode(sha256(body.encode()).digest()).decode()
    policies = re.findall(r"script-src ([^;]+);", html.partition("</head>")[0])
    assert policies == [f"'sha256-{token}'"]
    raw = re.search(r'id="fixture">([^<]+)', html)[1]
    books = json.loads(gzip.decompress(base64.b64decode(raw)))
    for book, name in zip(books, ('nine-knocks', 'archipelago', 'strata'), strict=True):
        verify_data(book, name)
    requests, errors = [], []
    with sync_playwright() as pw:
        engine = os.environ.get("TOUR_ENGINE", "chromium")
        options = {"executable_path": os.getenv("LATTICE_CHROMIUM")} if engine == 'chromium' else {}
        browser = getattr(pw, engine).launch(**options)
        print(engine, browser.version)
        check_script_policy(browser, html)
        page = browser.new_page(offline=True, reduced_motion='reduce', viewport={'width':1440,'height':900})
        page.on('request', lambda r: requests.append(r.url) if not r.url.startswith(('file:', 'data:')) else None)
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(path.as_uri())
        ready(page)
        total = 0
        for i, book in enumerate(books):
            if i:
                page.select_option('#sample', str(i))
                ready(page)
                assert not page.is_visible('[data-axis=step]')
                assert not page.is_visible('#fullField')
            for axis in (['step'] if 'step' in book else []) + ['lock', 'tick']:
                page.click('[data-axis='+axis+']')
                ready(page)
                if axis == 'step':
                    frames = book['step']
                elif axis == 'lock':
                    frames = [book['lock'][b['name']] for b in book['meta']['locks']]+[book['live']]
                else:
                    frames = [book['tick'][str(j)] for j in range(1, book['days']+1)]
                for j, frame in enumerate(frames):
                    page.locator('#frame').press('ArrowRight' if j else 'Home')
                    ready(page)
                    assert page.input_value('#frame') == str(j)
                    n, m, o = len(frame['nodes']), len(frame['edges']), frame['omitted']
                    expected = (f"{n} record{'' if n == 1 else 's'} · {m} link{'' if m == 1 else 's'}"
                                + (f' · {o} outside' if o else ''))
                    expect(page.locator('#frameCount')).to_have_text(expected)
                    if n:
                        key = page.input_value('#reelList')
                        node = next(r for r in frame['nodes'] if r['id'] == key)
                        detail = book['detail'][key+'@'+str(node['version'])]
                        expect(page.locator('#frameText p')).to_have_text(detail['body'])
                        expect(page.locator('#frameText .timePin')).to_have_count(len(detail['links']))
                        if i:
                            expect(page.locator('#fieldReadout')).to_contain_text(f'{n} / {n} points')
                        else:
                            expect(page.locator('.vertex')).to_have_count(n)
                    else:
                        expect(page.locator('#frameDetail')).to_contain_text('Empty mesh')
                    total += 1
                assert page.is_disabled('#later')
        page.click('#origin')
        ready(page)
        assert page.input_value('#frame') == '0'
        page.click('#later')
        page.click('#rememberFrame')
        page.click('#later')
        expect(page.locator('#deltaTitle')).to_contain_text('+1 entered')
        page.click('#lightMode')
        assert page.get_attribute('html', 'data-theme') == 'light'
        for w, h in [(320,568),(390,844),(812,375),(1280,760)]:
            page.set_viewport_size({'width':w,'height':h})
            page.click('#leaveTime')
            assert page.locator('#demoHelp').evaluate('e=>e.scrollTop') == 0
            page.click('#continue')
            page.click('#toggleDetails')
            assert not page.is_visible('#timePanel')
            page.click('#toggleDetails')
            assert page.is_visible('#timePanel')
            assert page.locator('#timeRoom').evaluate('e=>e.scrollWidth<=e.clientWidth+1'), (w,h)
        browser.close()
    assert total == 88 and not requests and not errors, (total, requests, errors)
    print("Verified", total, "offline frames, four sizes, theme, comparison and inspector")


if __name__ == '__main__':
    run(Path(sys.argv[1]).resolve())
