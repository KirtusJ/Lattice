"""Chromium lifetime probe. Inspect settled clients with forced GC between samples.

This is a bounded measurement. It is not a heap proof or a user speed test.
Run from a built checkout with Playwright and LATTICE_CHROMIUM.
"""
from collections import Counter
from contextlib import ExitStack
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright
from regions_stress import fixture

ROOT = Path(__file__).resolve().parents[1]
WALK = """async direction=>{
    const times=[]
    for(let step=1;step<=256;step++){
        const level=direction>0?step:256-step
        const t=performance.now()
        await new Promise((resolve,reject)=>{
            const depth=document.getElementById('depth')
            const observer=new MutationObserver(()=>{
                clearTimeout(timer)
                observer.disconnect()
                if(depth.textContent!=='Level '+level)reject(Error('unexpected depth '+depth.textContent))
                else resolve()
            })
            const timer=setTimeout(()=>{observer.disconnect();reject(Error('stalled at '+level))},12000)
            observer.observe(depth,{childList:true})
            const list=document.querySelectorAll('#items button')
            if(!list.length||list.length>16)throw Error('missing or oversized level')
            const next=direction>0?list[0]:document.getElementById('up')
            next.click()
        })
        const labels=Array.from(document.querySelectorAll('#items .name'),e=>e.textContent)
        if(level<256&&(!labels.includes('R'+level)||labels.length!==2))throw Error(JSON.stringify(labels))
        if(level===256&&labels.length!==16)throw Error('bad fanout')
        times.push(performance.now()-t)
    }
    return times
}"""


def run(rounds):
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
        path = Path(tmp)/'thin.json'
        path.write_bytes(fixture('thin-top'))
        host = stack.enter_context(subprocess.Popen(
            [ROOT/'lattice', '--db', path, 'serve', '--port', '0', '--announce', '--regions-only'],
            stdout=subprocess.PIPE))
        stack.callback(host.terminate)
        url = json.loads(host.stdout.readline())["url"]
        api = stack.enter_context(sync_playwright())
        browser = api.chromium.launch(executable_path=os.getenv('LATTICE_CHROMIUM'),
                                      args=['--disable-gpu', '--disable-dev-shm-usage', '--no-sandbox'])
        stack.callback(browser.close)
        p = browser.new_page(reduced_motion='reduce', viewport={'width': 1200, 'height': 760})
        errors = []
        kinds = Counter()
        assets = Counter()
        p.on('response', lambda r: assets.update([r.url.split('/')[-1].split('#')[0]]) if '/api' not in r.url else None)
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.on('request', lambda r: kinds.update([r.post_data_json.get('action')]) if r.url.endswith('/api') else None)
        p.goto(url)
        p.wait_for_selector('#items button')
        p.evaluate("document.fonts.ready")
        cdp = p.context.new_cdp_session(p)
        cdp.send("Performance.enable")

        def sample(step, times):
            p.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true))))')
            cdp.send('HeapProfiler.collectGarbage')
            metrics = {e['name']: e['value'] for e in cdp.send('Performance.getMetrics')['metrics']}
            dom = cdp.send("Memory.getDOMCounters")
            memory = Path('/proc', str(host.pid), 'status').read_text(encoding='ascii')
            rss = int(memory.split('VmRSS:')[1].split()[0])
            timing = {}
            if times:
                timing = dict(median=round(statistics.median(times), 2),
                              p95=round(sorted(times)[243], 2), maximum=round(max(times), 2))
            observed = p.evaluate("""()=>({rows:document.querySelectorAll('#items button').length,
                trail:document.querySelectorAll('#trail button').length,
                depth:document.getElementById('depth').textContent,
                elements:document.getElementsByTagName('*').length})""")
            print(json.dumps(dict(step=step, **observed, dom=dom, heapBytes=metrics['JSHeapUsedSize'],
                                  hostRSSKiB=rss, timingMs=timing, requests=dict(kinds), assets=dict(assets))), flush=True)
            if errors or observed['trail'] > 3 or observed['rows'] > 16:
                raise AssertionError((observed, errors))

        print(json.dumps(dict(chromium=browser.version, payload=path.stat().st_size, rounds=rounds)), flush=True)
        sample(0, [])
        for i in range(1, rounds+1):
            for direction in (1, -1):
                times = p.evaluate(WALK, direction)
                sample(i*direction, times)
        if kinds != {'region': 1+512*rounds}:
            raise AssertionError(kinds)
        host.terminate()
        if host.wait(5):
            raise RuntimeError('Host did not stop normally')


if __name__ == '__main__':
    run(int(sys.argv[1]) if len(sys.argv)>1 else 4)
