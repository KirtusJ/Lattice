"""Reproduce issue #1 on the previous checkout and check the repaired build.
Run from a built Lattice tree. Use --observe to record known failures.
"""
import re, os, sys, io, json
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
from PIL import Image

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from core.atlas import project, offline
from core.workspace import apply
from core.document import blank

def luminance(rgb):
    def linear(c):
        c /= 255
        return c / 12.92 if c <= .04045 else ((c+.055)/1.055)**2.4
    return sum(linear(c)*k for c,k in zip(rgb, (.2126,.7152,.0722)))+.05

def inspect_scale(p):
    # Sample the composited surface behind the stroke, leaving the backing
    # and geometry intact. Resolve the intended ink from the computed border.
    rule=p.locator('#rule')
    box=rule.bounding_box()
    ink=rule.evaluate("e=>getComputedStyle(e).borderBottomColor")
    a=luminance(tuple(map(int, re.findall(r'[0-9]+',ink)[:3])))
    rule.evaluate("e=>{e.style.borderColor='transparent';e.style.visibility='hidden'}")
    pixels=Image.open(io.BytesIO(p.screenshot())).convert('RGB')
    rule.evaluate("e=>{e.style.borderColor='';e.style.visibility=''}")
    y=round(box['y']+box['height'])-1
    left,right=round(box['x']),round(box['x']+box['width'])
    assert 0<=left<right<=pixels.width and 0<=y<pixels.height
    ratios=[]
    for x in range(left+3,right-3):
        if abs(x-(left+right)/2)<3: continue
        b=luminance(pixels.getpixel((x,y)))
        ratios.append(max(a/b,b/a))
    return [round(min(ratios),3),round(max(ratios),3)]

def ready(p):
    p.evaluate("""async()=>{await document.fonts.ready;for(let i=0;i<3;i++)await new Promise(requestAnimationFrame)}""")

def enter(p,key,button='#compare'):
    p.locator(button).click()
    p.fill('#query',key)
    p.press('#query','Enter')
    ready(p)
    return p.locator('#box').is_visible()

def trial(browser,path,bench):
    p=browser.new_page(viewport={'width':1280,'height':720},reduced_motion='reduce')
    errors=[]
    p.set_default_timeout(4000)
    p.on('pageerror',lambda err:errors.append(str(err)))
    p.on('request',lambda r:errors.append(r.url) if r.url.startswith('http') else None)
    p.goto(path.as_uri())
    ready(p)
    print('reader',p.locator('#edition').text_content(),flush=True)
    for theme in ['dark','light']:
        if theme=='light':p.click('#theme')
        p.click('#closeup')
        p.focus('#map')
        readings=[]
        for i in range(10):
            ready(p)
            readings.append(inspect_scale(p))
            p.keyboard.press('=')
        print('contrast',theme,readings,flush=True)
        if min(r[0] for r in readings)<3:errors.append('contrast '+theme)
    p.click('#overview')
    for w,h in [(844,240),(844,260),(844,390),(400,350),(390,844),(320,480),(520,320),(781,601),(820,600),(1024,640),(1280,720)]:
        p.set_viewport_size({'width':w,'height':h})
        ready(p)
        tests=p.evaluate("""()=>Object.fromEntries([...document.querySelectorAll('#scene button')].map(b=>{
          const r=b.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2
          return [b.id,[document.elementFromPoint(x,y)?.closest('button')?.id||'none',x,y]]
        }))""")
        wrong=[k+'->'+v[0] for k,v in tests.items() if v[0]!=k]
        for target in ['two','three']:
            before=p.locator('#zoom').inner_text()
            p.mouse.click(*tests[target][1:])
            ready(p)
            after=p.locator('#zoom').inner_text()
            if p.locator('#'+target).get_attribute('aria-pressed')!='true' or before!=after:
                wrong.append(target+' '+before+' to '+after)
        print('viewport',w,h,wrong,flush=True)
        if wrong:errors.append([w,h,wrong])
        p.locator('#three').evaluate("e=>e.click()")
        p.locator('#overview').evaluate("e=>e.click()")
    assert not enter(p,'M31','#find')
    for key in ['Andromeda','Androm','m_031']:
        blocked=enter(p,key)
        print(key,'requires choice' if blocked else p.locator('#target').inner_text(),flush=True)
        if not blocked:errors.append('accepted '+key)
        else:p.click('#dismiss')
    assert not enter(p,'M32')
    assert p.locator('#distance').inner_text()=='6.4842 kpc'
    p.goto(bench.as_uri())
    ready(p)
    blocked=enter(p,'A1')
    print('A1','requires choice' if blocked else p.locator('#target').inner_text(),flush=True)
    if not blocked:errors.append('accepted A1')
    else:p.click('#dismiss')
    assert not enter(p,'A10')
    assert p.locator('#distance').inner_text()=='13 mm'
    print('outstanding',errors,flush=True)
    p.close()
    return errors

if __name__=='__main__':
    engine=sys.argv[1]
    with sync_playwright() as pw, TemporaryDirectory() as tmp:
        browser=pw.firefox.launch() if engine=='firefox' else pw.chromium.launch(
            executable_path=os.getenv('LATTICE_CHROMIUM'),args=['--disable-gpu','--no-sandbox','--disable-dev-shm-usage'])
        node=Path(tmp)/'bench.html'
        batch=json.loads((ROOT/'schemas/examples/bench.json').read_bytes())
        for r,key in zip(batch['changes'],['A1','A10']):r['id']=key
        node.write_bytes(offline(project(apply(blank('Bench'),batch['changes'],0)[0])))
        print(engine,browser.version,flush=True)
        path=Path(tmp)/'local.html'
        path.write_bytes(offline(project(json.loads((ROOT/'examples/Local-Group.json').read_bytes()))))
        if '--compare' in sys.argv:
            assert path.read_bytes()==(ROOT/'docs/example/Local-Group.html').read_bytes()
        issues=trial(browser,path,node)
        browser.close()
        if '--observe' not in sys.argv:assert not issues, issues
