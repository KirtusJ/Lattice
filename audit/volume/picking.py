"""Run inside built repo using LATTICE_CHROMIUM. Geometric picking survey only."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import subprocess
from playwright.sync_api import sync_playwright, expect

PROBE = """() => {
 const canvas=document.querySelector('#canvas').getBoundingClientRect()
 const vertices=[...document.querySelectorAll('.vertex')].filter(e=>e.style.display!=='none')
 const hits=vertices.map(e=>{
  const {x,y,width,height}=e.querySelector('.core').getBoundingClientRect()
  const a=x+width/2, b=y+height/2, target=document.elementFromPoint(a,b)
  target?.dispatchEvent(new PointerEvent('pointermove',{pointerType:'mouse',clientX:a,clientY:b,bubbles:true}))
  const resolved=document.querySelector('.vertex.picked')?.dataset.node
  const hint=document.getElementById('hint')
  const correct=!hint.hidden&&hint.innerText.startsWith(e.getAttribute('aria-label').split(',')[0]+' · ')
  return {id:e.dataset.node, resolved,correct,got:target?.closest('.vertex')?.dataset?.node||null,
    clipped:a<canvas.left||b<canvas.top||a>canvas.right||b>canvas.bottom}
 })
 return {n:vertices.length,
   raw:hits.filter(r=>r.got!==r.id).length, misses:hits.filter(r=>r.resolved!==r.id||!r.correct).length,
   clipped:hits.filter(r=>r.clipped).length}
}"""

def measure(browser,tmp,name,n):
    db=Path(tmp)/f'{name}.sqlite'
    args=['./lattice','--db',db]
    subprocess.check_output(args+['init']+(['--sample',name] if name=='glass-bay' else []))
    if name!='glass-bay':
        rows=[]
        for i in range(n):
            rows.append(dict(op='create',id=f'r{i:03d}',title=f"Record {i:03d}",
                             links=[dict(to=f'r{(i-1)//2:03d}')] if i else []))
        subprocess.check_output(args+['apply','-'],input=json.dumps(dict(expected=0,changes=rows)).encode())
    srv=subprocess.Popen(args+['serve','--port','0'],stdout=subprocess.PIPE,text=True)
    try:
        url=srv.stdout.readline().split()[-1]
        for w,h in [(1440,900),(1024,768),(390,844),(735,360)]:
            page=browser.new_page(viewport=dict(width=w,height=h),reduced_motion='reduce')
            page.add_init_script("localStorage.setItem('lattice.v1.settings',JSON.stringify({max:180,motion:false}))")
            page.set_default_timeout(6000)
            page.goto(url)
            expect(page.locator('.vertex[data-xyz]')).to_have_count(n)
            page.evaluate('document.fonts.ready')
            page.wait_for_timeout(150)
            page.locator('#canvas').focus()
            groups=[]
            for k in range(5):
                if k:page.keyboard.press('Shift+ArrowRight')
                p=page.evaluate(PROBE)
                groups.append(p)
            print(name,w,h,'observations',sum(g['n'] for g in groups),
                  'raw displaced',sum(g['raw'] for g in groups),
                  'resolved misses',sum(g['misses'] for g in groups),
                  'offscreen',sum(g['clipped'] for g in groups),flush=True)
            page.close()
            if any(g['n']!=n or g['misses'] or g['clipped'] for g in groups):
                raise AssertionError('A visible vertex center failed its hover check')
    finally:
        srv.terminate();srv.wait();srv.stdout.close()

if __name__=='__main__':
    with TemporaryDirectory() as tmp, sync_playwright() as api:
        b=api.chromium.launch(executable_path=os.environ.get('LATTICE_CHROMIUM'),
                              args=['--no-sandbox','--disable-gpu','--disable-dev-shm-usage'])
        try:
            for name,n in [('glass-bay',17),('tree40',40),('tree180',180)]:
                measure(b,tmp,name,n)
        finally:
            b.close()
