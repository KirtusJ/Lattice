"""Record full frames submitted during a fixed orbit. Timings describe one browser here."""
import argparse
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

SAMPLE = """async n=>{
  const m=document.querySelector('#map')
  // Use the keyboard to apply an identical sequence in each run.
  m.focus()
  const ticks=[], work=[], seen=[]
  let t=performance.now()
  for(let i=0;i<n;i++){
    m.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}))
    await new Promise(requestAnimationFrame)
    const now=performance.now()
    if(i>=12){
      ticks.push(now-t)
      work.push(window.drawDuration)
      seen.push(window.submitted.includes('Milky Way'))
    }
    t=now
  }
  function stats(a){
    a.sort((a,b)=>a-b)
    return [.5,.95,1].map(q=>Number(a[Math.ceil(q*a.length)-1].toFixed(1)))
  }
  return {n:ticks.length,intervalMs:stats(ticks), drawMs:stats(work),present:seen.filter(Boolean).length}
}"""
TRACE = """(()=>{
 const c=CanvasRenderingContext2D.prototype, draw=c.fillText
 c.fillText=function(s,...rest){if(this.canvas.id==='map')window.submitted.push(s);return draw.call(this,s,...rest)}
 const next=window.requestAnimationFrame
 window.requestAnimationFrame=fn=>next.call(window,t=>{
   if(fn.name!=='draw')return fn(t)
   const now=performance.now()
   window.submitted=[]
   fn(t)
   window.drawDuration=performance.now()-now
 })
})()"""

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('engine',choices=['chromium','firefox'])
    parser.add_argument('html',type=Path,nargs='?',default=Path('docs/example/Virgo.html'))
    args=parser.parse_args()
    with sync_playwright() as driver:
        config={'executable_path':os.environ.get('LATTICE_CHROMIUM'),
                'args':['--no-sandbox','--disable-gpu']} if args.engine=='chromium' else {}
        b=getattr(driver,args.engine).launch(**config)
        print(args.engine,b.version)
        p=b.new_page(viewport={'width':1480,'height':950},reduced_motion='reduce')
        errors=[]
        p.on('pageerror',lambda e:errors.append(e.message))
        p.add_init_script(TRACE)
        p.goto(args.html.resolve().as_uri())
        p.evaluate('document.fonts.ready')
        p.wait_for_timeout(200)
        for mode in ['auto','more','none']:
            p.locator('#density').select_option(mode,force=True)
            result=p.evaluate(SAMPLE,108)
            print(mode,json.dumps(result),flush=True)
            assert result['n']==96
            if mode=='none':
                assert not result['present']
        assert not errors,errors
        b.close()

if __name__=='__main__':
    main()
