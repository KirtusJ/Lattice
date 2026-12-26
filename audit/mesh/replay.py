"""Browser replay on a built checkout or extracted tree. JSON on stdout."""
import argparse
from contextlib import contextmanager
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

from playwright.sync_api import sync_playwright

from fixtures import mesh, hops, pins
import regressions

HERE = Path(__file__).resolve().parent
GEOMETRY = (HERE/'geometry.js').read_text()
PROJECT = HERE.parents[1]
VIEWPORTS = [(390,844), (1024,768), (1440,900)]
FRAMES = 'new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(1))))'
ARGS = ['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']
FAILURES = []


def check(label, value):
    if not value:
        FAILURES.append(label)


@contextmanager
def server(doc):
    with TemporaryDirectory() as folder:
        cmd = [str(PROJECT/'lattice'), '--db', str(Path(folder)/'test.sqlite')]
        subprocess.run(cmd+['import','-'], cwd=PROJECT, input=json.dumps(doc), text=True,
                       check=True, stdout=subprocess.DEVNULL)
        proc = subprocess.Popen(cmd+['serve','--port','0'], cwd=PROJECT,
                                stdout=subprocess.PIPE, text=True)
        try:
            url = proc.stdout.readline().strip().split()[-1]
            if not url.startswith('http://127.0.0.1:'):
                raise RuntimeError('Local server did not start')
            yield url, proc.pid
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            finally:
                proc.stdout.close()


def elapsed(start):
    return round((perf_counter()-start)*1000,1)


@contextmanager
def session(browser, url, label, size=VIEWPORTS[2], theme='dark', limit=40, reduce=True):
    width,height = size
    page = browser.new_page(viewport=dict(width=width, height=height), has_touch=width<600,
                            reduced_motion='reduce' if reduce else 'no-preference')
    page.set_default_timeout(12000)
    page.on('pageerror',lambda e:FAILURES.append(label+' page error: '+type(e).__name__))
    page.on('response',lambda r:check(label+' HTTP '+str(r.status),r.status<400))
    page.on('console',lambda m:check(label+' console error',m.type!='error'))
    # Exercise actual dark defaults. Seed only settings reachable through the UI.
    options = {}
    if theme != 'dark':
        options['theme'] = theme
    if limit != 40:
        options['max'] = limit
    if options:
        page.add_init_script("localStorage.setItem('lattice.v1.settings',JSON.stringify("+json.dumps(options)+"))")
    try:
        start = perf_counter()
        page.goto(url)
        page.locator('#boot').wait_for(state='hidden')
        page.evaluate('document.fonts.ready')
        page.evaluate(FRAMES)
        ms = elapsed(start)
        check(label+' theme',page.locator('html').get_attribute('data-theme')==theme)
        yield page,ms
    finally:
        page.close()


def contrast(page):
    # Relative luminance on the nominal map background, in sRGB.
    colors = page.evaluate("""() => Object.fromEntries(['ink','map','active','seed','catalyst'].map(k=>
        [k,getComputedStyle(document.documentElement).getPropertyValue('--'+k).trim()]))""")

    def l(hexcode):
        rgb = [int(hexcode[i:i+2],16)/255 for i in (1,3,5)]
        s = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in rgb]
        return sum(x*y for x,y in zip(s,(.2126,.7152,.0722)))

    bg = l(colors.pop('map'))
    return {k:round((max(bg,l(v))+.05)/(min(bg,l(v))+.05),3) for k,v in colors.items()}


def inspect(page, label, doc, selected, all_visible=False):
    g = page.evaluate(GEOMETRY)
    m = g['metrics']
    check(label+' selected',m['selected']==[selected])
    check(label+' controls',m['controls']==8)
    check(label+' visible ids',len(set(g['ids']))==m['vertices'] and set(g['ids'])<=set(doc['heads']))
    expected = pins(doc,g['ids'])
    banner = page.locator('#overflow')
    if banner.is_visible() and 'Center links only' in banner.inner_text():
        expected = [e for e in expected if selected in e[:2]]
        check(label+' center bounds',m['vertices']<=14)
    check(label+' wires',sorted(g['edges'])==expected)
    by_id = {r['id']:r for r in doc['revisions'] if r['version']==doc['heads'][r['id']]}
    check(label+' accessible titles',all(by_id[k]['title'] in name for k,name in zip(g['ids'],g['names'])))
    for field in ['badEnds','arrowErrors','badButtons','badControls','overlappingLabels',
                  'cutLabels','scrollExcess','obscuredCenters']:
        check(label+' '+field,m[field]==0)
    if all_visible:
        check(label+' complete',m['vertices']==len(doc['heads'])==m['shownLabels'])
        for field in ['cutPaths','nodeHits','labelHits','arrowHits','animated']:
            check(label+' '+field,m[field]==0)
    else:
        shown,total = m['vertices'],len(doc['heads'])
        notice = page.locator('#overflow')
        m['notice'] = notice.inner_text() if notice.is_visible() else ''
        check(label+' truncation visible',shown==total or str(shown) in m['notice'] and str(total) in m['notice'])
    return m


def check_revisions(browser, doc):
    with server(doc) as (url,_):
        with session(browser,url,'mobile',VIEWPORTS[0],'light') as (page,_):
            restore = regressions.mobile(page)
            pale = contrast(page)
            tap = regressions.touch(page)
        with session(browser,url,'history') as (page,_):
            dark = contrast(page)
            versions = regressions.observe(page)
    with server(mesh(4,'cycle')) as (url,_):
        with session(browser,url,'drag') as (page,_):
            movement = regressions.drag(page)
    check('body-only edit updates SVG button',versions['panel']=='v2' and 'version 2' in versions['vertex'])
    check('body-only edit updates hover','v2' in versions['tooltip'])
    check('historical trace',versions['history']=='v1' and versions['trace_root']['id']=='questions'
          and versions['trace_root']['version']==1)
    check('mobile focus returned',restore=='crew')
    check('mobile tap selects only requested vertex',tap['selected']=='gauge')
    check('dark text contrast',min(dark.values())>=4.5)
    check('light text contrast',min(pale.values())>=4.5)
    check('drag moves node',abs(movement['deltaX']-30)<1)
    check('reciprocal routes distinct after drag',min(movement['before'],movement['after'])>1)
    return {'history':versions,'escapeFocus':restore,'touch':tap,'textContrast':dict(light=pale,dark=dark),
            'reciprocalDistancePx':movement}


def wait_ids(page, ids):
    page.wait_for_function("""ids=>Array.from(document.querySelectorAll('.vertex'),
        n=>n.dataset.node).sort().join(' ')==ids.join(' ')""",arg=sorted(ids))
    page.evaluate(FRAMES)


def controls(page, label, doc, touch):
    p = page.locator
    button = lambda name: p(f'[data-a="{name}"]')
    vertex = lambda key: p(f'[data-node="{key}"]')
    transform = lambda: p('#world').get_attribute('transform')
    focus = vertex('camera')
    focus.focus()
    start = transform()
    focus.press('ArrowRight')
    check(label+' pan',start!=transform())
    focus.press('0')
    check(label+' keyboard fit',start==transform())
    focus.press('=')
    check(label+' keyboard zoom',start!=transform())
    focus.press('-')
    focus.press('0')
    button('plus').click()
    check(label+' button zoom',start!=transform())
    button('minus').click()
    p('#cameraTools .ib[data-a=fit]').click()
    check(label+' button fit',start==transform())
    button('focus').click()
    focus_ids = hops(doc,'camera',True) | hops(doc,'camera',False)
    wait_ids(page,focus_ids)
    check(label+' focus pressed',button('focus').get_attribute('aria-pressed')=='true')
    button('impact').click()
    impact = hops(doc,'camera',True)
    wait_ids(page,impact)
    check(label+' impact pressed',button('impact').get_attribute('aria-pressed')=='true')
    button('impact').click()
    wait_ids(page,doc['heads'])
    # Keyboard selection, then follow an indirect warning to its source.
    vertex('crew').press('Enter')
    p('#panel h2:has-text("Crew note")').wait_for()
    check(label+' selected crew',vertex('crew').get_attribute('aria-pressed')=='true')
    guidance = p('.guidance').all_inner_texts()
    check(label+' protocol use/avoid',len(guidance)==2 and 'Use Reef' in guidance[0]
          and 'Do not infer a camera change' in guidance[1])
    button('explain').click()
    p('#modal[open] [data-do=open]').first.wait_for()
    trace = p('#modal [data-do=open]').all_inner_texts()
    check(label+' trace direction',len(trace)==2 and 'crew v1 uses camera v1' in trace[0] and 'Camera · v1' in trace[1])
    p('#modal [data-do=open]').last.click()
    p('#panel h2:has-text("Camera")').wait_for()
    check(label+' direct warning', 'pinned at v1' in p('#panel .alert').inner_text() and
          'v2' in p('#panel .alert').inner_text())
    p('#panel .rel[data-id=gauge]').click()
    p('#panel h2:has-text("Tide gauge")').wait_for()
    check(label+' exact pinned snapshot',p('#panel .meta .mono').inner_text()=='v1')
    if touch:
        button('close').click()
        vertex('gauge').press('Enter')
    else:
        vertex('gauge').locator('.core').click()
    p('#panel .meta .mono:has-text("v2")').wait_for()
    # A selected v2 is distinct from the v1 reached through the historical pin.
    if touch:
        page.keyboard.press('Escape')
    button('impact').click()
    tide = hops(doc,'gauge',True)
    wait_ids(page,tide)
    return {'cameraFocus':len(focus_ids),'cameraImpact':len(impact),'gaugeImpact':len(tide),
            'guidanceItems':len(guidance),'explanation':trace}


def memory(page, cdp, pid):
    page.evaluate(FRAMES)
    cdp.send('HeapProfiler.collectGarbage')
    heap = cdp.send('Runtime.getHeapUsage')
    dom = cdp.send('Memory.getDOMCounters')
    proc = Path(f'/proc/{pid}/status').read_text().splitlines()
    rss = {k:int(line.split()[1]) for line in proc for k in ('VmRSS','VmHWM') if line.startswith(k+':')}
    return dict(jsKiB=heap['usedSize']//1024,embedderKiB=heap.get('embedderHeapUsedSize',0)//1024,
                nodes=dom['nodes'],listeners=dom['jsEventListeners'],serverKiB=rss['VmRSS'],serverPeakKiB=rss['VmHWM'])


def cycles(page, pid, n):
    cdp = page.context.new_cdp_session(page)
    visible = page.locator('.vertex').evaluate_all('els=>els.map(el=>el.dataset.node)')
    timings,samples = [],[memory(page,cdp,pid)]
    for _ in range(n):
        pair = []
        for ids in (['n00000','n00001','n00002'],visible):
            start = perf_counter()
            page.locator('[data-a=focus]').click()
            wait_ids(page,ids)
            pair.append(elapsed(start))
        timings.append(pair)
        samples.append(memory(page,cdp,pid))
    cdp.detach()
    return {'focusAndReturnMs':timings,'afterGC':samples}


def distant(page,n):
    # The last record is outside the initial subset. Confirm independent routes.
    key = f'n{n-1:05d}'
    p = page.locator
    p('[data-page=records]').click()
    p('.row[data-id=n00049]').wait_for()
    p('[data-a=next]').click()
    p('.row[data-id=n00050]').wait_for()
    check('second page',p('.row').count()==50)
    page.keyboard.press('Control+k')
    p('#term').fill(key)
    p('#results [data-do=pick]:has-text("'+key+'")').wait_for()
    p('#term').press('ArrowDown')
    page.keyboard.press('Enter')
    p(f'[data-node={key}].selected').wait_for()
    p('#panel h2:has-text("Station '+key[1:]+'")').wait_for()
    return key


def stress(browser,label,n,shape,limit):
    doc = mesh(n,shape)
    with server(doc) as (url,pid), session(browser,url,label,limit=limit,reduce=False) as (page,ms):
        m = inspect(page,label,doc,'n00000')
        check(label+' cap',0<m['vertices']<=min(n,limit) and m['wires']<=2000)
        if shape == 'cycle':
            check(label+' typed parallels',page.locator('#panel .rel[data-id=n00001]').count()==3)
        if shape == 'clique':
            section_count = page.locator('#panel .rel').count()
            paged = page.locator('#panel .pager').count()==2
            check(label+' all input totals',section_count==2*(n-1) or
                  paged and section_count==50 and all(str(n-1) in t for t in page.locator('#panel .pager').all_inner_texts()))
        result = {'openMs':ms,'n':n,'max':limit,'geometry':m}
        if shape=='path' and n>1000:
            result.update(cycles(page,pid,5))
            result['search'] = distant(page,n)
        else:
            result['afterGC'] = [memory(page,page.context.new_cdp_session(page),pid)]
        return result


def star(browser):
    doc = mesh(5000,'path')
    doc['name'] = 'star 5000'
    for row in doc['revisions'][1:]:
        row['links'][0]['to'] = 'n00000'
    with server(doc) as (url,pid), session(browser,url,'star') as (page,ms):
        p = page.locator
        out = {'openMs':ms,'geometry':inspect(page,'star',doc,'n00000'),
               'firstButtons':p('#panel .rel').count(),'panelElements':p('#panel *').count(),
               'afterGC':memory(page,page.context.new_cdp_session(page),pid)}
        check('star first page bounded',out['firstButtons']<=25)
        seen = []
        sizes = []
        while len(sizes)<200:
            batch = p('#panel .rel').evaluate_all('els=>els.map(el=>el.dataset.id)')
            sizes.append(len(batch))
            seen.extend(batch)
            nxt = p('[data-list=uses]:has-text("Next")')
            if not nxt.count():
                break
            nxt.click()
            p('#panel .rel').first.wait_for()
        out.update(pages=len(sizes),largest=max(sizes),last=sizes[-1],records=len(seen),
                   ordered=seen==[f'n{i:05d}' for i in range(1,5000)])
        check('star pages in order',out['ordered'])
        if len(sizes)>1:
            p('[data-list=uses]:has-text("Prev")').click()
            p('.rel[data-id=n04951]').wait_for()
            out['backOne'] = p('.rel').first.get_attribute('data-id')
        return out


def run(browser, smoke, star_only):
    sample = json.loads((PROJECT/'samples/glass-bay.json').read_text())
    out = dict(chromium=browser.version,python=platform.python_version(),
               playwright=importlib.metadata.version('playwright'))
    files = ['build/layout.hb','build/view.hb','backend/build/liblattice.so','core/render.py',
             'core/web.py','samples/glass-bay.json']+['frontend/assets/'+f for f in
                                                       ['app.js','actions.js','mesh.js','app.css']]
    out['sha256'] = {k:hashlib.sha256((PROJECT/k).read_bytes()).hexdigest() for k in files}
    if star_only:
        out['star'] = star(browser)
        out['failures'] = FAILURES
        return out
    out['regressions'] = check_revisions(browser,sample)
    if not smoke:
        out['glassBay'] = {}
        with server(sample) as (url,_):
            for size in VIEWPORTS:
                for theme in ['dark','light']:
                    label = f'{size[0]}x{size[1]} {theme}'
                    print(label,file=sys.stderr,flush=True)
                    with session(browser,url,label,size,theme) as (page,ms):
                        m = inspect(page,label,sample,'camera',True)
                        steps = controls(page,label,sample,size[0]<600)
                        out['glassBay'][label] = {'openMs':ms,'geometry':m,'tasks':steps}
        out['stress'] = {}
        for n,shape,limit in [(4,'cycle',40),(16,'clique',40),(52,'clique',180),
                              (180,'path',180),(5000,'path',40)]:
            label = f'{shape}-{n}'
            print(label,file=sys.stderr,flush=True)
            out['stress'][label] = stress(browser,label,n,shape,limit)
    out['failures'] = FAILURES
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project',type=Path,default=PROJECT)
    parser.add_argument('--chromium',help='Path to a Chromium executable. Defaults to Playwright Chromium.')
    parser.add_argument('--star',action='store_true',help='Check 4999 reverse links in order')
    parser.add_argument('--smoke',action='store_true',help='Run only short regression discriminators')
    args = parser.parse_args()
    PROJECT = args.project.resolve()
    with sync_playwright() as tool:
        b = tool.chromium.launch(executable_path=args.chromium, args=ARGS)
        try:
            print(json.dumps(run(b,args.smoke,args.star),indent=2))
        finally:
            b.close()
    sys.exit(int(bool(FAILURES)))
