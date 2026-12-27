"""Measure hit targets after every resize. The page is the exported file."""
import sys, os
from pathlib import Path
from playwright.sync_api import sync_playwright
from itertools import product

widths = [320,340,359,375,390,400,412,450,480,520,560,600,629,630,640,700,779,
          780,781,800,820,844,900,960,999,1000,1001,1024,1280,1480]
heights = [240,260,280,310,340,350,375,390,440,480,568,600,601,630,700,768,900]
# A centre must operate its intended control. Check horizontal and vertical
# edges against the clipping container too. Small diagnostic surfaces below
# our 320 x 240 CSS-pixel floor belong in a separate exploratory pass.
MEASURE = """async ([w,h]) => {
  await new Promise(requestAnimationFrame)
  const problems=[], scene=document.getElementById('scene').getBoundingClientRect()
  if(innerWidth!==w||innerHeight!==h)throw Error('wrong viewport')
  for (const b of document.querySelectorAll('header button, #scene button')) {
    const r=b.getBoundingClientRect()
    if (!r.width||!r.height)continue
    const target=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)?.closest('button')
    const viewport=b.closest('#scene')?scene:{top:0,bottom:h,right:w,left:0}
    if (target!==b || Math.min(r.width,r.height)<24 || r.x<viewport.left-.5 ||
        r.right>viewport.right+.5 || r.y<viewport.top-.5 || r.bottom>viewport.bottom+.5)
      problems.push(b.id+'->'+(target?.id||'none'))
  }
  const s=document.getElementById('scale').getBoundingClientRect()
  if (s.top<scene.top-.5 || s.bottom>scene.bottom+.5 || s.left<scene.left-.5 ||
      s.right>scene.right+.5 || !s.width)problems.push('scale clipped')
  for(const el of document.querySelectorAll('#tools,#views,#stops')){
    const r=el.getBoundingClientRect()
    if(r.left<s.right && r.right>s.left && r.top<s.bottom && r.bottom>s.top)problems.push('scale under '+el.id)
  }
  return problems
}"""

if __name__ == '__main__':
    with sync_playwright() as pw:
        engine=sys.argv[1]
        b=pw.firefox.launch() if engine=='firefox' else pw.chromium.launch(
            executable_path=os.getenv('LATTICE_CHROMIUM'),
            args=['--no-sandbox','--disable-gpu','--disable-dev-shm-usage'])
        p=b.new_page(reduced_motion='reduce')
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(Path(sys.argv[2]).resolve().as_uri())
        p.evaluate('document.fonts.ready')
        p.locator('#title').wait_for()
        results={}
        for w,h in product(widths,heights):
            p.set_viewport_size(dict(width=w,height=h))
            problems=p.evaluate(MEASURE,[w,h])
            if problems:results.setdefault(str(problems),[]).append((w,h))
        b.close()
        print(engine,b.version,len(widths)*len(heights),'sizes',sum(map(len,results.values())),'adverse')
        for problem,sizes in results.items():print(problem,len(sizes),sizes[:8])
        print('Exceptions',errors)
        assert not (errors or results)
