"""End-to-end field capacity trials. Run under a built tree. Timings are local."""
from pathlib import Path
import os,sys,json,random,subprocess, tempfile, time, argparse
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from core.document import blank, encoded, validate
from core.storage import Store

def data(n,k):
    d=blank('Island circuits')
    rnd=random.Random(112900)
    keys=[f'r{i:05d}' for i in range(n)]
    d['generation']=1
    d['heads']=dict.fromkeys(keys,1)
    for i,key in enumerate(keys):
        targets=list(range(n)) if n==k else [(i+1)%n]
        if n!=k:
            while len(targets)<k:
                x=(i+rnd.randrange(1,min(n,50)))%n if rnd.random()<.93 else rnd.randrange(n)
                if x not in targets:targets.append(x)
        links=[dict(to=keys[j],type='in',version=1,propagate=False) for j in targets]
        d['revisions'].append(dict(id=key,version=1,title='Channel '+str(i),role=('Seed','Active','Catalyst')[i%3],
              kind='Line',author='QA',created='2026-12-26T03:00:00Z',body='',facts={},components=[],rules=dict(use=[],avoid=[]),
              links=links,parent=None,payload=None))
    return validate(d)

def measure(browser,n,k,folder,shots):
    t=time.monotonic()
    db=folder/('cloud%d.json'%n)
    d=data(n,k)
    Store(db).init(d)
    print(json.dumps(dict(records=n,edges=n*k,bytes=db.stat().st_size,setup=round(time.monotonic()-t,2))),flush=True)
    before=db.read_bytes()
    srv=subprocess.Popen([ROOT/'lattice','--db',db,'serve','--port','0'],stdout=subprocess.PIPE,text=True)
    p=browser.new_page(viewport=dict(width=1480,height=950),reduced_motion='reduce')
    p.set_default_timeout(80000)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    try:
        url=srv.stdout.readline().split()[-1]
        t=time.monotonic()
        p.goto(url)
        expect(p.locator('#boot')).to_be_hidden(timeout=90000)
        launch=time.monotonic()-t
        if p.locator('#fullField').get_attribute('aria-pressed')!='true':
            p.locator('#fullField').click()
        p.wait_for_function('n=>document.getElementById("fieldReadout").textContent.startsWith(n+" / "+n+" ")',arg=n)
        load=time.monotonic()-t-launch
        assert 'Sampled' in p.locator('#fieldReadout').inner_text() or n*k<=2100
        if shots:p.screenshot(path=str(shots/f'field-{n}.png'))
        initial=p.locator('.phead h2').inner_text()
        c=p.locator('#canvas')
        c.focus()
        times=p.evaluate("""()=>{
          const t=[],el=document.querySelector('#canvas')
          for(let i=0;i<24;i++){
            const start=performance.now()
            el.dispatchEvent(new KeyboardEvent('keydown',{bubbles:true,key:'ArrowRight',shiftKey:true}))
            t.push(+(performance.now()-start).toFixed(2))
          }
          return t
        }""")
        p.locator('#orientation').click()
        p.locator('#peel').evaluate("s=>{s.value='50';s.dispatchEvent(new Event('input'))}")
        cut=int(p.locator('#layerCount').inner_text().split()[0])
        assert 0<cut<n
        p.locator('#resetOrbit').click()
        p.locator('#orientation').click()
        assert p.locator('.phead h2').inner_text()==initial
        c.press('=')
        expect(p.locator('#scale')).to_have_text('125%')
        c.press('0')
        expect(p.locator('#scale')).to_have_text('100%')
        assert before==db.read_bytes()
        print(json.dumps(dict(initial_s=round(launch,2),field_s=round(load,2),synchronous_turn_ms=times,cut=cut,errors=errors)),flush=True)
        assert not errors
    finally:
        p.close()
        srv.terminate()
        srv.wait(timeout=8)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--shots',type=Path)
    parser.add_argument('--large',action='store_true')
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as td,sync_playwright() as api:
        browser=api.chromium.launch(executable_path=os.getenv('LATTICE_CHROMIUM'),args=['--no-sandbox','--disable-gpu','--disable-dev-shm-usage'])
        print(browser.version,flush=True)
        cases=[(16,16),(1024,4)]
        if args.large:cases.extend([(25000,3),(1000,200)])
        for n,k in cases:measure(browser,n,k,Path(td),args.shots)
