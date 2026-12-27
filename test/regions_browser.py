"""Optional full-server QA for Regions. Run python3 test/regions_browser.py -v.

Use LATTICE_ENGINE=firefox for a second browser. LATTICE_SCREEN_DIR writes
screens to an existing private directory. No application globals are exposed.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect

import browser

# Observe actual text, polygons, and circles drawn since the latest clear.
# This counts visible shape instructions independently of the response JSON.
OBSERVE = """()=>{
 const c=document.getElementById('graph').getContext('2d')
 const observations={texts:[],circles:[],shapes:[]}
 let vertices=0
 const hook=(name,f)=>{
   const draw=c[name]
   c[name]=function(...args){f(...args);return draw.apply(c,args)}
 }
 hook('clearRect',()=>{for(const k in observations)observations[k].length=0})
 hook('beginPath',()=>vertices=0)
 hook('lineTo',()=>vertices++)
 hook('closePath',()=>{
   if(vertices===6)observations.shapes.push([c.getTransform().e,c.getTransform().f])
 })
 hook('arc',(x,y,r)=>observations.circles.push([x,y,r]))
 hook('fillText',(s,x,y)=>{
   const m=c.getTransform(),t=c.measureText(s)
   const u=x+m.e/m.a,v=y+m.f/m.d
   observations.texts.push([String(s),u,v,u-t.actualBoundingBoxLeft,v-t.actualBoundingBoxAscent,
      u+t.actualBoundingBoxRight,v+t.actualBoundingBoxDescent])
 })
 window.observations=observations
}"""
SETTLE = """()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(window.observations))))"""

# Pause a genuine response after reading it. A cancelled fetch alone cannot
# dispose of a result once the browser has supplied its parsed body.
HOLD = """()=>{
 const json=Response.prototype.json
 Response.prototype.json=async function(...args){
   const result=await json.apply(this,args)
   if(window.holdNext){
     window.holdNext=false
     await new Promise(r=>window.release=r)
   }
   return result
 }
}"""


def record(key, path=None, **kw):
    if path is not None:
        kw["components"] = [dict(type="lattice/section/v1", path=path)]
    return dict(op="create", id=key, title=kw.pop("title", key.title()), **kw)


class Levels(browser.Browser):
    def setup_data(self, changes):
        self.cli("init", "Navigation")
        if changes:
            self.cli("apply", "-", data=json.dumps(dict(expected=0, changes=changes)).encode())

    def begin(self, restricted=True, width=1440, height=900):
        command = [sys.executable, browser.BIN, "--db", self.db, "serve", "--port", "0"]
        if restricted:
            command.append("--regions-only")
        srv = subprocess.Popen(command, stdout=subprocess.PIPE, text=True, cwd=browser.ROOT)

        def stop():
            srv.terminate()
            try:
                srv.wait(timeout=5)
            except subprocess.TimeoutExpired:
                srv.kill()
                srv.wait()
            srv.stdout.close()

        self.addCleanup(stop)
        path = srv.stdout.readline().split()[-1]
        self.assertRegex(path, r"^http://127\.0\.0\.1:\d+/(regions)?$")
        self.url = path if path.endswith("/regions") else path + "regions"
        p = self.browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce",
                                  has_touch=True)
        self.addCleanup(p.context.close)
        self.p, self.find = p, p.locator
        p.set_default_timeout(8000)
        errors = []
        self.requests = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on("request", lambda r: self.requests.append(r.post_data_json) if r.url.endswith("/api") else None)
        self.addCleanup(self.assertEqual, errors, [])
        with p.expect_response("**/api") as response:
            p.goto(self.url)
        root = response.value.json()
        expect(self.find("#depth")).to_have_text("Level 0")
        p.evaluate("document.fonts.ready")
        p.evaluate(OBSERVE)
        self.click("#fit")
        self.observe()
        return root

    def test_warning_scope(self):
        self.setup_data([record("method", ["Closed"]),
                         record("direct", [], links=[dict(to="method")]),
                         record("indirect", [], links=[dict(to="direct")]),
                         dict(op="revise", id="method", base=1, body="Corrected")])
        self.begin()
        direct = self.find("#items button").filter(has_text="Review")
        expect(direct.locator(".end use")).to_have_attribute("href", "#region-glyph-circle-alert")
        direct.click()
        expect(self.find("#exposure")).to_contain_text("direct input")
        self.click("#close")
        expect(self.find("#exposure")).to_be_empty()
        indirect = self.find("#items button").filter(has_text="Indirect")
        expect(indirect.locator(".end use")).to_have_attribute("href", "#region-glyph-route")
        indirect.click()
        expect(self.find("#exposure")).to_contain_text("1 link away")
        self.click("#help")
        expect(self.find("#guide")).to_contain_text("entire selection")

    def test_shared_icons(self):
        self.setup_data([record("example", ["Survey"])])
        self.begin()
        for _ in range(4):
            self.find("#items button").first.click()
            expect(self.find("#depth")).to_have_text("Level 1")
            self.click("#up")
            expect(self.find("#depth")).to_have_text("Level 0")
        self.observe()
        self.assertEqual(self.p.evaluate("""()=>performance.getEntriesByType('resource')
            .filter(e=>new URL(e.name).pathname==='/icons.svg').length"""), 0)
        self.assertEqual(self.p.evaluate("""()=>Array.from(document.querySelectorAll('use'))
            .filter(e=>!document.getElementById(e.getAttribute('href').slice(1))).length"""), 0)
        self.assertGreater(self.find('#items button use').first.evaluate("u=>u.getBBox().width"), 1)

    def test_keyboard_survives_row_replacement(self):
        self.setup_data([record("discover", ["Coast", "Bay"])])
        self.begin()
        self.find("#items button").first.press("Enter")
        expect(self.find("#depth")).to_have_text("Level 1")
        expect(self.find("#graph")).to_be_focused()
        self.p.keyboard.press("ArrowRight")
        self.p.keyboard.press("Enter")
        expect(self.find("#depth")).to_have_text("Level 2")
        self.p.keyboard.press("Backspace")
        expect(self.find("#depth")).to_have_text("Level 1")
        expect(self.find("#graph")).to_be_focused()

    def test_folded_and_literal_routes(self):
        names = list("ABCDEFGHI")
        self.setup_data([record("nested", names), record("literal", [" › ".join(names)]),
                         record("top", [], body="Long excerpt " * 100)])
        self.begin(width=320, height=600)
        rows = self.find("#items button")
        self.assertNotEqual(rows.nth(0).get_attribute("title"), rows.nth(1).get_attribute("title"))
        headings = []
        for index in (0, 1):
            rows.nth(index).click()
            expect(self.find("#depth")).to_have_text("Level 1")
            headings.append(self.find("#title").get_attribute("title"))
            self.click("#up")
            expect(self.find("#depth")).to_have_text("Level 0")
        self.assertNotEqual(*headings)

    def test_reader_leaves_a_focusable_row(self):
        self.setup_data([record("r"+str(i), [], body="Long excerpt " * 100) for i in range(6)])
        self.begin(width=320, height=600)
        self.find("#items button").first.click()
        expect(self.find("#read")).to_be_visible()
        for width, height in [(320,600), (390,640), (740,667), (1440,900)]:
            self.p.set_viewport_size(dict(width=width, height=height))
            self.observe()
            self.find("#close").focus()
            self.p.keyboard.press("Tab")
            # Firefox focuses the scrollable list before its first row.
            if self.p.evaluate("document.activeElement===document.getElementById('items')"):
                self.p.keyboard.press("Tab")
            row = self.find("#items button:focus")
            expect(row).to_have_count(1)
            self.assertTrue(row.evaluate("""button=>{
              const b=button.getBoundingClientRect(), box=button.parentElement.getBoundingClientRect()
              return b.top>=box.top-1 && b.bottom<=box.bottom+1
            }"""), (width, height))

    def observe(self):
        return self.p.evaluate(SETTLE)

    def shot(self, name):
        if directory := os.getenv("LATTICE_SCREEN_DIR"):
            self.observe()
            self.p.screenshot(path=str(Path(directory) / (name + ".png")))

    def test_disclosure(self):
        secret = "Private measurement"
        mark = "<img src=x onerror=alert(1)>"
        self.setup_data([
            record("submerged", ["Study"], title=secret),
            record("notebook", [], body=mark, links=[{"to": "submerged"}]),
            record("no-name", [None]),
            record("missing"),
            record("literal", [mark]),
            record("invalid", [42]),
        ])
        before = self.raw("export")
        root = self.begin()
        self.assertEqual([q["action"] for q in self.requests], ["region"])
        self.assertNotIn("submerged", json.dumps(root))
        self.assertNotIn(secret, json.dumps(root))
        self.assertEqual((root["edges"], root["omitted"]), ([], 1))
        self.assertEqual({o["kind"] for o in root["groups"]}, {"authored", "unnamed", "unsectioned", "invalid"})
        expect(self.find("#editor")).to_be_hidden()
        expect(self.find(".restricted")).to_have_text("Read only")
        expect(self.find("#items img")).to_have_count(0)
        expect(self.find("#items button")).to_have_count(6)
        observed = self.observe()
        self.assertEqual(len(set(map(tuple, observed["shapes"]))), 5)
        self.assertEqual(len(observed["circles"]), 2)  # one record + outline
        self.assertNotIn(secret, json.dumps(observed))
        with self.p.expect_response("**/api") as reply:
            self.find("#items button").filter(has_text="Notebook").click()
        self.assertEqual(reply.value.json(), dict(body=mark, count=1, long=False))
        expect(self.find("#excerpt")).to_have_text(mark)
        expect(self.find("#excerpt img")).to_have_count(0)
        expect(self.find("#live")).to_be_hidden()
        self.find("#items button").filter(has_text="Study").click()
        expect(self.find("#depth")).to_have_text("Level 1")
        expect(self.find("#items")).to_contain_text(secret)
        expect(self.find("#excerpt")).to_be_empty()
        self.assertIn(secret, json.dumps(self.observe()))
        self.click("#up")
        expect(self.find("#depth")).to_have_text("Level 0")
        self.assertNotIn(secret, self.find("body").text_content())
        self.assertNotIn(secret, json.dumps(self.observe()))
        self.assertEqual(self.raw("export"), before)
        self.assertTrue(all(q["snapshot"] == root["snapshot"] for q in self.requests[1:]))

    def test_wheel_touch_keys(self):
        self.setup_data([record("one", ["Line"]), record("two", ["Line", "Point"])])
        self.begin()
        p = self.p
        canvas = self.find("#graph")
        box = canvas.bounding_box()
        _, u, v, *_ = next(row for row in self.observe()["texts"] if row[0] == "2")
        x = box["x"] + u
        y = box["y"] + v
        p.mouse.move(x, y)
        p.mouse.wheel(0, -200)
        expect(self.find("#title")).to_have_text("Line")
        self.assertEqual(len(self.requests), 2)
        p.wait_for_timeout(250)
        p.mouse.wheel(0, 200)
        expect(self.find("#depth")).to_have_text("Level 0")
        canvas.press("ArrowRight")
        canvas.press("+")
        canvas.press("+")
        expect(self.find("#title")).to_have_text("Line")
        canvas.press("Backspace")
        expect(self.find("#depth")).to_have_text("Level 0")
        expect(self.find("#zoom")).to_have_text("125%")
        self.click("#fit")
        p.touchscreen.tap(x, y)
        expect(self.find("#depth")).to_have_text("Level 1")
        canvas.press("ArrowRight")
        canvas.press("Enter")
        expect(self.find("#title")).to_have_text("Point")
        self.click("#link")
        address = self.find("#address").input_value()
        args = parse_qs(urlsplit(address).query)
        self.assertEqual(set(args), {"key", "space", "snapshot"})
        self.assertEqual(args["snapshot"], [self.requests[-1]["snapshot"]])
        p.goto(address)
        expect(self.find("#title")).to_have_text("Point")
        expect(self.find("#trail button")).to_have_count(3)
        self.find("#trail button").first.click()
        expect(self.find("#depth")).to_have_text("Level 0")

    def test_race(self):
        self.setup_data([record("a", ["A"]), record("b", ["B"]), record("c", [], body="Older result")])
        self.begin()
        p = self.p
        p.evaluate(HOLD)
        for i in (0, 2):
            p.evaluate("()=>{window.holdNext=true;window.release=null}")
            self.find("#items button").nth(i).click()
            for _ in range(100):
                if p.evaluate("window.release!==null"):
                    break
                p.wait_for_timeout(20)
            else:
                self.fail("Did not pause the response")
            self.find("#items button").nth(1).click()
            expect(self.find("#title")).to_have_text("B")
            p.evaluate("window.release()")
            self.observe()
            expect(self.find("#title")).to_have_text("B")
            expect(self.find("#read")).to_be_hidden()
            self.click("#up")
            expect(self.find("#depth")).to_have_text("Level 0")
        self.cli("create", "new", "Replacement")
        with p.expect_response("**/api") as response:
            self.find("#items button").first.click()
        self.assertEqual(response.value.status, 409)
        expect(self.find("#error")).to_contain_text("Workspace changed")
        expect(self.find("#items")).to_be_empty()
        self.assertTrue(all(not items for items in self.observe().values()))
        self.click("#reset")
        expect(self.find("#total")).to_have_text("4 total")

    def test_live_link(self):
        self.setup_data([record("visible", [], body="Read this")])
        result = self.begin(restricted=False)
        self.find("#items button").click()
        expect(self.find("#live")).to_be_visible()
        target = self.find("#live").get_attribute("href")
        self.assertEqual(parse_qs(urlsplit(target).query),
                         dict(space=["main"], record=["visible"], snapshot=[result["snapshot"]]))
        self.click("#live")
        self.ready()
        self.panel("Visible", 1)


    def test_deep_path(self):
        layers = [f"Layer {i + 1:03}" for i in range(256)]
        self.setup_data([record(f"anchor{i}", layers[:i]) for i in range(256)] +
                        [record(f"bottom{i}", layers) for i in range(16)])
        self.begin()
        samples = self.p.evaluate("""async()=>{
          const rows=[]
          for(let i=1;i<=256;i++){
            const t=performance.now()
            await new Promise((resolve,reject)=>{
              const depth=document.getElementById('depth')
              const changes=new MutationObserver(()=>{
                changes.disconnect()
                if(depth.textContent!=='Level '+i)reject(Error('Unexpected level '+i))
                else resolve()
              })
              changes.observe(depth,{childList:true})
              const button=document.querySelector('#items button')
              if(!button.textContent.includes('Layer '+String(i).padStart(3,'0')))reject(Error('Unexpected title'))
              button.click()
              setTimeout(()=>{changes.disconnect();reject(Error('No response at '+i))},5000)
            })
            const labels=document.querySelectorAll('#items .name')
            if(i===256?labels.length!==16:labels.length!==2||labels[1].textContent!=='Anchor'+i)
              throw Error('Unrelated items on level '+i)
            rows.push(performance.now()-t)
          }
          return rows
        }""")
        self.assertEqual(len(self.requests), 257)
        samples.sort()
        print("256 transitions, ms to DOM update (median, p95, max)",
              *(round(samples[i], 2) for i in (127, 243, -1)), flush=True)
        self.assertEqual(len({q["key"] for q in self.requests}), 257)
        self.assertEqual(len({q.get("snapshot") for q in self.requests[1:]}), 1)
        expect(self.find("#trail button")).to_have_count(3)
        self.shot("deep")
        self.click("#depth")
        expect(self.find("#ancestors option")).to_have_count(256)
        self.find("#ancestors").select_option(index=124)
        self.find("#ancestors").press("Enter")
        expect(self.find("#depth")).to_have_text("Level 124")
        expect(self.find("#items")).to_contain_text("Anchor124")
        self.find("#trail button").first.click()
        expect(self.find("#depth")).to_have_text("Level 0")
        self.assertNotIn("Bottom", self.find("body").text_content())
        self.assertNotIn("Bottom", json.dumps(self.observe()))

    def check_text(self, observations, width, height):
        rows = observations["texts"]
        for i, entry in enumerate(rows):
            label, _, _, x, y, u, v = entry
            self.assertTrue(0 <= x <= u <= width and 0 <= y <= v <= height, (label, entry, width, height))
            for other, _, _, a, b, c, d in rows[i+1:]:
                self.assertFalse(x < c and y < d and a < u and b < v, (label, other, entry))

    def test_screen(self):
        self.cli("init", "--sample", "strata")
        frame = self.begin()
        self.assertEqual(frame["count"], 2318)
        self.assertLessEqual(len(frame["nodes"]) + len(frame["groups"]), 16)
        self.shot("regions-strata")
        checked = 0
        for level in ["root", "middle", "leaf"]:
            for width, height in [(320, 600), (740, 960), (760, 580), (1440, 900)]:
                self.p.set_viewport_size(dict(width=width, height=height))
                self.assertTrue(self.p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                for mode in ("#d2", "#d3"):
                    self.click(mode)
                    for theme in ["dark", "light"]:
                        self.assertEqual(self.find("html").get_attribute("data-theme"), theme)
                        for step in range(6 if mode == "#d3" else 1):
                            if step:
                                self.click("#right")
                            rows = self.observe()
                            area = self.find("#graph").bounding_box()
                            self.check_text(rows, area["width"], area["height"])
                            self.assertLessEqual(len(rows["texts"]), 32)
                            if width == 1440 and not step:
                                self.assertGreater(len(rows["texts"]), 6)
                            checked += 1
                        self.click("#fit")
                        self.click("#theme")
            if level != "leaf":
                self.find("#items button").first.click()
                expect(self.find("#depth")).to_have_text("Level 1" if level == "root" else "Level 2")
        self.shot("regions-leaf")
        print(checked, "painted text frames", flush=True)

    def test_empty(self):
        self.setup_data([])
        root = self.begin()
        self.assertEqual(root["count"], 0)
        expect(self.find("#empty")).to_be_visible()
        expect(self.find("#up")).to_be_disabled()
        expect(self.find("#items")).to_be_empty()
        self.assertTrue(all(not items for items in self.observe().values()))
        self.click("#help")
        expect(self.find("#guide")).to_be_visible()
        self.p.keyboard.press("Escape")
        expect(self.find("#guide")).to_be_hidden()

    def test_adversarial_ink(self):
        # Valid label values can paint hundreds of pixels beyond their advance
        # or leave a visually empty row. Neither may conceal the stable ID.
        titles = ["x" + "\u0323" * 159, "\u200b", "\u202efed", "same", "same",
                  "A" + "\u0301" * 159, "🙂" * 160, "W" * 160]
        self.setup_data([record(f"item{i}", title=name) for i, name in enumerate(titles)])
        before = self.raw("export")
        self.begin()
        observed = self.observe()
        extents = [round(row[-1] - row[-3]) for row in observed["texts"]]
        self.assertTrue(extents and max(extents) <= 20, extents)
        for i in range(len(titles)):
            row = self.find("#items button").nth(i)
            expect(row).to_contain_text(f"item{i}")
        self.assertNotIn("\u202e", self.find("#items").text_content())
        self.find("#items button").nth(1).click()
        expect(self.find("#caption")).to_contain_text("item1")
        self.assertEqual(self.raw("export"), before)

def load_tests(loader, tests, pattern):
    return unittest.TestSuite(Levels(name) for name in Levels.__dict__ if name.startswith("test_"))


if __name__ == "__main__":
    unittest.main()
