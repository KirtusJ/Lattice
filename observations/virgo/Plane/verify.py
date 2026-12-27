"""From Lattice/ run python3 -B ../Delivery/Plane/verify.py with Playwright installed."""
import json
from math import dist, isclose
from pathlib import Path
import os
import subprocess
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright

source = Path(__file__).resolve().parent
trials = [('In plane', 'In-plane.html', 60), ('Raised corner','Raised.html',61)]
with TemporaryDirectory() as folder:
    for ext in ('sqlite','json'):
        command = ['./lattice','--db',Path(folder)/('calibration.'+ext)]
        subprocess.check_output(command+['import',source/'Gauge.json'])
        result = json.loads(subprocess.check_output(command+['verify']))
        assert result['ok'] and result['locks']==2 and result['revisions']==5
        for label,file,z in trials:
            path = Path(folder)/(ext+file)
            call = command+['atlas','--lock',label]
            data = json.loads(subprocess.check_output(call))
            assert {r['id']:r['xyz'] for r in data['points']}==dict(datum=[0,0,0],
                east=[36,48,0],corner=[16,63,z],north=[-20,15,60])
            subprocess.check_output(call+['--output',path])
            assert (source/file).read_bytes()==path.read_bytes()
        print(ext,'both files reproduced')
with sync_playwright() as p:
    for engine in ('chromium','firefox'):
        b=getattr(p,engine).launch(executable_path=os.getenv('LATTICE_CHROMIUM') if engine=='chromium' else None)
        for label,file,z in trials:
            page=b.new_page(viewport=dict(width=1360,height=820),reduced_motion='reduce')
            faults=[]
            page.on('pageerror',lambda e:faults.append(str(e)))
            page.on('request',lambda req:faults.append(req.url) if req.url.startswith('http') else None)
            page.goto((source/file).as_uri())
            page.click('#two')
            page.click('#compare')
            page.fill('#query','corner')
            page.press('#query','Enter')
            page.wait_for_selector('#projected:has-text("Depth")')
            page.wait_for_timeout(150)
            distance=page.locator('#distance').get_attribute('title')
            assert isclose(float(distance.split()[0]),dist([0,0,0],[16,63,z]),rel_tol=1e-13)
            options=page.locator('#plane option').evaluate_all("els=>els.map(e=>e.value)")
            reading=' '.join(page.locator('#projected').inner_text().split())
            print(engine,label,options,reading,distance,flush=True)
            assert reading == f'X–Y 65 mm · Depth {z} mm'
            assert set(options)==({'xy','xz','yz','uv'} if z==60 else {'xy','xz','yz'})
            if z==60:
                page.select_option('#plane','uv')
                page.wait_for_selector('#projected:has-text("U–V")')
                uv=' '.join(page.locator('#projected').inner_text().split())
                assert uv=='U–V '+page.locator('#distance').inner_text()+' · Depth 0 mm',uv
                print(engine,uv)
            assert not faults
            page.close()
        b.close()
