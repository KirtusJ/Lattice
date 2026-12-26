"""Exercise actual temporal UI at capacity. Run in a built checkout.

The content fingerprint is independent of JSON object key ordering. Copy this
file under audit/adaptive on older trees for an identical driving sequence.
Set LATTICE_STREAM_CONTROL=1 to omit new-cache assertions on old controls.
Use --evict for a separate five-frame pressure test against four fitting slots.
"""
from hashlib import sha256
from pathlib import Path
import gc
import json
import os
import subprocess
import sys
import tempfile
import time

from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from audit.volume.limits import data
from core.document import validate, encoded
from core.storage import Store
from core.temporal import slice_graph

# No workspace session, credentials, raw user records or arbitrary code enter
# this fixture. Mutation of the observed workspace invalidates the run.
def circuits(n,k,evict):
    d=data(n,k)
    d["unsettled"]=["r00000"]
    for i,r in enumerate(d["revisions"]):
        x,y=(1,20) if i%16==0 else (2+i%4,16+i%5)
        if evict:
            x,y=1,min(20,i+1)
        r["components"]=[dict(type="lattice/time/v1",start=x,end=y)]
    return validate(d)


def signature(d):
    rows=[[n[k] for k in ("id","version","title","kind","role","created","span",
                           "spanError","unsettled","incoming","outgoing","outside","risk")]
          for n in d["nodes"]]
    links=[[e[k] for k in ("source","to","type","version","propagate","head","noCanon","drift")]
           for e in d["edges"]]
    return sha256(encoded([rows,links,d["omitted"]])).hexdigest()


PROFILE="""async()=>{
    window.profile={}
    window.ticks=[]
    const fetchBefore=window.fetch
    window.fetch=function(url,opts){
        if(url==='/api'){
            const p=JSON.parse(opts.body)
            if(p.action==='query'&&p.request?.tick!=null)ticks.push(p.request.tick)
        }
        return fetchBefore.call(this,url,opts)
    }
    for(const [module,name,methods] of [
        ['time','TimeRoom',['seek','plot','list','inspect']],
        ['field','Field',['show','paint']],
        ['mesh','Mesh',['show']],
        ['orbit','Orbit',['paint','backdrop']]
    ]){
        const proto=(await import('/'+module+'.js'))[name].prototype
        for(const key of methods){
            const original=proto[key]
            proto[key]=function(...args){
                if(name==='TimeRoom')window.view=this
                const t=performance.now()
                const value=original.apply(this,args)
                profile[name+'.'+key]=+(performance.now()-t).toFixed(2)
                return value
            }
        }
    }
    window.digestFrame=async()=>{
        const d=view.result
        const nodes=d.nodes.map(n=>[n.id,n.version,n.title,n.kind,n.role,n.created,n.span,
            n.spanError,n.unsettled,n.incoming,n.outgoing,n.outside,n.risk])
        const edges=d.edges.map(e=>[e.source,e.to,e.type,e.version,e.propagate,e.head,e.noCanon,e.drift])
        const data=new TextEncoder().encode(JSON.stringify([nodes,edges,d.omitted]))
        const result=await crypto.subtle.digest('SHA-256',data)
        return [...new Uint8Array(result)].map(x=>x.toString(16).padStart(2,'0')).join('')
    }
}"""

SEEK="""async tick=>{
    const frame=document.querySelector('#frame'),body=document.querySelector('#reelBody')
    const settle=()=>new Promise(resolve=>requestAnimationFrame(resolve))
    await settle()
    profile={}
    ticks.length=0
    performance.clearResourceTimings()
    const start=performance.now()
    const ready=new Promise((resolve,reject)=>{
        const timeout=setTimeout(()=>reject(Error('Frame not ready')),45000)
        const obs=new MutationObserver(()=>{
            if(body.getAttribute('aria-busy')!=='false')return
            clearTimeout(timeout)
            obs.disconnect()
            resolve()
        })
        obs.observe(body,{attributes:true,attributeFilter:['aria-busy']})
    })
    frame.value=tick-1
    frame.dispatchEvent(new Event('input'))
    await ready
    const ms=+(performance.now()-start).toFixed(2)
    const spans={...profile}
    await settle()
    const next=+(performance.now()-start).toFixed(2)
    const d=view.result
    if(d.tick!==tick||document.querySelector('#frameName').textContent!=='World tick '+tick)
        throw Error('Wrong instant')
    const bytes=performance.getEntriesByType('resource').filter(e=>e.name.endsWith('/api'))
      .map(e=>e.decodedBodySize)
    return {tick,ms,next,spans,bytes,n:d.nodes.length,m:d.edges.length,
        reads:[...ticks],held:view.stream?.units,packed:view.stream?.packedBytes,
        entries:view.stream?.frames.size,signature:await digestFrame()}
}"""


def trial(b,db,n,k,evict=False):
    d=circuits(n,k,evict)
    Store(db).init(d)
    receipt=sha256(db.read_bytes()).hexdigest()
    check=range(1,7) if evict else (1,7,16,17,18)
    truth={t:signature(slice_graph(d,tick=t)) for t in check}
    if not evict:
        for tick in (8,12,15):truth[tick]=truth[7]
    del d
    gc.collect()
    with subprocess.Popen([ROOT/"lattice","--db",db,"serve","--port","0"],
                          stdout=subprocess.PIPE,text=True) as server:
        p=b.new_page(viewport={"width":1480,"height":950},reduced_motion="reduce")
        errors=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.on("response",lambda r:errors.append(r.status) if r.status>=400 else None)
        p.set_default_timeout(90000)
        try:
            p.goto(server.stdout.readline().split()[-1])
            expect(p.locator("#boot")).to_be_hidden(timeout=90000)
            p.evaluate(PROFILE)
            p.evaluate("performance.clearResourceTimings()")
            start=time.monotonic()
            p.click("#exploreTime")
            expect(p.locator("#frameName")).to_have_text("World tick 1",timeout=90000)
            ms=round(1000*(time.monotonic()-start),2)
            assert p.evaluate("digestFrame()")==truth[1]
            print(json.dumps(dict(records=n,links=k*n,open_ms=ms,api_bytes=p.evaluate(
                "performance.getEntriesByType('resource').filter(e=>e.name.endsWith('/api')).map(e=>e.decodedBodySize)"))),flush=True)
            seen=set()
            if evict:
                p.click("#toggleDetails")
                steps=(2,3,4,5,2,6,3,2)
            else:
                steps=(7,8,12,15,16,17,18,17,18,7,1)
            for tick in steps:
                row=p.evaluate(SEEK,tick)
                assert row.pop("signature")==truth[tick],row
                print(json.dumps(row),flush=True)
                if os.getenv("LATTICE_STREAM_CONTROL")!="1":
                    assert row["held"]<=24000 and row["entries"]<=40,row
                    if tick in (8,12,15,16):
                        assert "Field.show" not in row["spans"] and "Mesh.show" not in row["spans"],row
                    if evict:
                        # The second visit to 2 should protect it and evict 3.
                        assert row["reads"]==([] if tick==2 and tick in seen else [tick]),row
                        assert 0<row["packed"]<=2*1024*1024 and row["entries"]<=4,row
                    elif tick in seen or 7<=tick<=16:
                        assert tick not in row["reads"],row
                    assert row["packed"]<=2*1024*1024,row
                seen.add(tick)
            p.click("#leaveTime")
            expect(p.locator("#exploreTime")).to_be_visible(timeout=90000)
            assert not errors,errors
            assert sha256(db.read_bytes()).hexdigest()==receipt
            print("PASS",n,k*n,flush=True)
        finally:
            p.close()
            server.terminate()


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as td,sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.getenv("LATTICE_CHROMIUM"),
            args=["--no-sandbox","--disable-gpu","--disable-dev-shm-usage"])
        print("Chromium",b.version,flush=True)
        if "--evict" in sys.argv[1:]:
            trial(b,Path(td)/"pressure.json",25000,1,True)
        for n,k in [(1024,4),(25000,3),(1000,200)]:
            if len(sys.argv)>1 and str(n) not in sys.argv[1:]:continue
            trial(b,Path(td)/f"{n}.json",n,k)
        b.close()
