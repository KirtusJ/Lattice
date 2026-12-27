"""Check whether exact ID settles ties among labels as well as initial selection."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json, tempfile, subprocess, os
with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as d:
    db=Path(d)/'ties.json'
    output=Path(d)/'ties.html'
    cli=['./lattice','--db',str(db)]
    def call(*args,batch=None):
        return json.loads(subprocess.check_output([*cli,*args],input=batch))
    call('init','Ties')
    changes=[]
    for i in range(20):
        key='test%02d'%i
        metric=dict(type='lattice/metric/v1',unit='mm',space='physical',xyz=[0,0,0] if not i else [20,0,0],radius=.02*(i+1),priority=45,frame="Lab",source="Test",measure="Radius")
        changes.append(dict(op='create',id=key,title=key,components=[metric]))
    call("apply","-",batch=json.dumps({"expected":0,"changes":changes}).encode())
    call('atlas','--output',str(output))
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('LATTICE_CHROMIUM'))
        page=browser.new_page(offline=True,viewport={'width':1480,'height':950},reduced_motion='reduce')
        page.add_init_script("""(()=>{const c=CanvasRenderingContext2D.prototype, before=c.fillText, blank=c.fillRect; window.seen=[];
            c.fillRect=function(...a){window.seen=[];return blank.apply(this,a)};
            c.fillText=function(...a){if(a[0].startsWith('test'))window.seen.push(a[0]);return before.apply(this,a)}
        })()""")
        page.goto(output.as_uri())
        page.locator('#two').click()
        page.evaluate('async()=>{await document.fonts.ready; for(let i=0;i<4;i++) await new Promise(requestAnimationFrame)}')
        print('Equal priority 45. Sorted IDs', [row["id"] for row in changes])
        print('Initial selection',page.locator('#title').inner_text())
        print('Visible names',page.evaluate('window.seen'))
        browser.close()
