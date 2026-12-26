"""Measure unmodified live workspaces. Copy this file to the same path on old trees."""
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
import json, os, subprocess, sys, time
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from audit.volume.limits import data
from core.storage import Store

def stats(values):
    return [round(median(values),2),round(sorted(values)[int(.95*len(values))],2),round(max(values),2)]

def trial(browser,db,mode):
    before=db.read_bytes()
    errors=[]
    with subprocess.Popen([ROOT/'lattice','--db',db,'serve','--port','0'],stdout=subprocess.PIPE,text=True) as proc:
        p=browser.new_page(viewport={'width':1480,'height':950},reduced_motion='reduce')
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.set_default_timeout(80000)
        try:
            url=proc.stdout.readline().split()[-1]
            p.add_init_script("localStorage.setItem('lattice.v1.settings', JSON.stringify({detail:'"+mode+"',refresh:false}))")
            t=time.monotonic()
            p.goto(url)
            expect(p.locator('#boot')).to_be_hidden(timeout=80000)
            ready=round(time.monotonic()-t,2)
            info=p.evaluate("""async ()=>{
              const c=document.querySelector('#canvas'),r=document.querySelector('#fieldReadout')
              const frame=()=>new Promise(ok=>requestAnimationFrame(ok))
              const key=k=>c.dispatchEvent(new KeyboardEvent('keydown',{key:k,shiftKey:k==='ArrowRight',bubbles:true}))
              const trial=async()=>{
                let cost=[],period=[]
                const meta=()=>[r.innerText,r.dataset.drawn,r.dataset.resident,r.dataset.groups]
                const start=meta()
                let last=await frame()
                for(let i=0;i<37;i++){
                  const t=performance.now()
                  key('ArrowRight')
                  const dt=performance.now()-t, next=await frame()
                  if(i>4){cost.push(dt);period.push(next-last)}
                  last=next
                }
                await frame()
                return {start,end:meta(),cost,period}
              }
              const wide=await trial()
              key('0')
              for(let i=0;i<10;i++)key('=')
              const zoom=document.querySelector('#scale').innerText
              await frame()
              const close=await trial()
              key('0')
              await frame()
              return {wide,close,zoom,reset:r.innerText,transfer:performance.getEntriesByType('resource').filter(e=>e.name.endsWith('/api')).map(e=>e.decodedBodySize)}
            }""")
            for k in ['wide','close']:
                for j in ['cost','period']:info[k][j]=stats(info[k][j])
            assert not errors,errors
            assert db.read_bytes()==before and info['reset'].startswith(db.stem+' / '+db.stem+' '),info
            print(json.dumps(dict(records=int(db.stem),mode=mode,ready=ready,**info)),flush=True)
        finally:
            p.close()
            proc.terminate()

if __name__=='__main__':
    with TemporaryDirectory() as td,sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.getenv('LATTICE_CHROMIUM'),args=['--no-sandbox','--disable-gpu','--disable-dev-shm-usage'])
        print('Chromium',b.version,flush=True)
        for n,k in [(1024,4),(25000,3),(1000,200)]:
            db=Path(td)/f'{n}.json'
            Store(db).init(data(n,k))
            for mode in sys.argv[1:] or ['auto']:trial(b,db,mode)
        b.close()
