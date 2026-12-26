"""Exercise the actual local server through the time slider.

Run python3 -B test/stream.py -v. For a comparison set LATTICE_STREAM_CONTROL=1
on a frozen pre-cache checkout, copying this file into its test directory.
Timings from the page end at the ready DOM, not a presented pixel.
"""
import json
import os
import unittest

from playwright.sync_api import expect

import browser


CONTROL = os.environ.get("LATTICE_STREAM_CONTROL") == "1"


class Stream(browser.Browser):
    def begin(self, sample="archipelago"):
        if os.getenv("TIME_STORE") == "json":
            self.db = self.db.with_suffix(".json")
        self.cli("init", "--sample", sample)
        self.before = self.raw("export")
        self.start()
        self.p.evaluate("""() => {
            window.requests = []
            const old = window.fetch
            window.fetch = function(url, options) {
                if(url === '/api') {
                    const p=JSON.parse(options.body)
                    requests.push([p.action,p.request])
                }
                return old.call(this,url,options)
            }
        }""")
        self.click("#exploreTime")
        expect(self.find("#reelBody")).to_have_attribute("aria-busy","false")
        expect(self.find("#frameText [data-open]")).to_be_visible()

    def seek(self, ticks):
        # Measure a continuous sweep without Playwright sleeps between stops.
        return self.p.evaluate("""async ticks => {
            const marks=[], frame=document.getElementById('frame')
            for(const tick of ticks) {
                const start=performance.now(), index=requests.length
                const ready=new Promise(resolve=>{
                    const watch=new MutationObserver(()=>{
                        if(reelBody.getAttribute('aria-busy')==='false' &&
                           frameName.textContent==='World tick '+tick) {
                            watch.disconnect()
                            resolve()
                        }
                    })
                    watch.observe(document.getElementById('reelBody'),
                                  {attributes:true, attributeFilter:['aria-busy']})
                    setTimeout(()=>{watch.disconnect();resolve()},5000)
                })
                frame.value=tick-1
                frame.dispatchEvent(new Event('input'))
                await ready
                const elapsed=performance.now()-start
                if(frameName.textContent!=='World tick '+tick)throw Error('Wrong tick '+tick)
                marks.push({tick,ms:+elapsed.toFixed(2),label:frameCount.textContent,
                    reads:requests.slice(index).filter(([a,p])=>a==='query'&&p?.tick===tick).length})
            }
            return marks
        }""", ticks)

    def test_sweep(self):
        self.begin()
        first = self.seek([1,2,3,4,5,6,7,8])
        back = self.seek([7,6,5,4,3,2,1])
        print(json.dumps(dict(first=first, back=back)),flush=True)
        self.assertEqual([r["label"] for r in first[:-1]][::-1],[r["label"] for r in back])
        for row in first:
            doc=self.cli("slice","--tick",str(row["tick"]))
            self.assertEqual(row["label"], f"{len(doc['nodes'])} records · {len(doc['edges'])} links" +
                             (f" · {doc['omitted']} outside" if doc["omitted"] else ""))
        self.assertEqual(self.before,self.raw("export"))
        if not CONTROL:
            self.assertFalse(any(r["reads"] for r in back))

    def test_burst(self):
        self.begin("nine-knocks")
        self.p.evaluate("""() => {
            window.requests.length=0
            const frame=document.getElementById('frame')
            for(let i=0;i<100;i++) {
                frame.value=i%5
                frame.dispatchEvent(new Event('input'))
            }
        }""")
        expect(self.find("#frameName")).to_have_text("World tick 5")
        expect(self.find("#frameText [data-open]")).to_be_visible()
        read=self.p.evaluate("() => requests.filter(([a,p])=>a==='query'&&p?.tick!=null)")
        print("Burst of 100", read, flush=True)
        self.assertLessEqual(len(read),1)
        self.assertEqual(self.before,self.raw("export"))


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(Stream(name) for name in Stream.__dict__ if name.startswith("test_"))


if __name__=="__main__":
    unittest.main()
