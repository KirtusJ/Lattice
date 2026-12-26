"""One diagnostic launch on a built checkout. Keep all 240 measured turns."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from audit.volume.limits import data
from core.storage import Store


def trial(browser, url):
    events = {}
    done = []
    errors = []
    page = browser.new_page(viewport={"width": 1480, "height": 950}, reduced_motion="reduce")
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.add_init_script("localStorage.setItem('lattice.v1.settings',JSON.stringify({detail:'auto',refresh:false}))")
    page.goto(url)
    expect(page.locator("#boot")).to_be_hidden(timeout=80000)
    trace = browser.new_browser_cdp_session()

    def collect(packet):
        for event in packet["value"]:
            key = event.get("name", "")
            if key.startswith("field-tail/"):
                assert key not in events
                events[key] = (event["ts"], event["tts"], event["tid"])

    trace.on("Tracing.dataCollected", collect)
    trace.on("Tracing.tracingComplete", lambda _: done.append(True))
    trace.send("Tracing.start", dict(categories="blink.user_timing", transferMode="ReportEvents"))
    periods = page.evaluate("""async()=>{
        const frame=()=>new Promise(requestAnimationFrame)
        const key=k=>canvas.dispatchEvent(new KeyboardEvent('keydown',
          {key:k,shiftKey:k==='ArrowRight',bubbles:true}))
        const periods={}
        for(const view of ['fit','close']){
          key('0')
          if(view==='close')for(let i=0;i<10;i++)key('=')
          let last=await frame()
          for(let i=0;i<120;i++){
            const id='field-tail/'+view+'/'+i
            performance.mark(id+'/a')
            key('ArrowRight')
            performance.mark(id+'/b')
            const next=await frame()
            periods[id]=next-last
            last=next
          }
        }
        key('0')
        await frame()
        return periods
    }""")
    trace.send("Tracing.end")
    for _ in range(100):
        if done:
            break
        page.wait_for_timeout(100)
    assert done and len(events) == 480 and not errors, (done, len(events), errors)
    assert page.locator("#fieldReadout").inner_text().startswith("25000 / 25000 ")
    results = {}
    for view in ("fit", "close"):
        rows = []
        for i in range(120):
            name = f"field-tail/{view}/{i}"
            a, ta, tid = events[name + "/a"]
            b, tb, other = events[name + "/b"]
            assert tid == other and b >= a and tb >= ta
            rows.append([(b - a) / 1000, (tb - ta) / 1000, round(periods[name], 3)])
        results[view] = rows
    return dict(chromium=browser.version, columns=["elapsedMs", "threadMs", "callbackIntervalMs"], **results)


if __name__ == "__main__":
    with TemporaryDirectory() as temp, sync_playwright() as pw:
        db = Path(temp) / "turns.json"
        Store(db).init(data(25000, 3))
        before = db.read_bytes()
        b = pw.chromium.launch(executable_path=os.getenv("LATTICE_CHROMIUM"),
                               args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"])
        with subprocess.Popen([ROOT / "lattice", "--db", db, "serve", "--port", "0"],
                              stdout=subprocess.PIPE, text=True) as server:
            try:
                result = trial(b, server.stdout.readline().split()[-1])
            finally:
                server.terminate()
        b.close()
        assert db.read_bytes() == before
        print(json.dumps(result, separators=(",", ":")))
