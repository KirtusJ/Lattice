"""Exercise published Atlas controls and observe real canvas calls in both engines."""

from pathlib import Path
import os
import sys
import unittest

from playwright.sync_api import expect
from browser import Browser, ROOT

sys.path.insert(0, str(ROOT))
from core.atlas import offline, project  # noqa: E402
from test.test_atlas import model, place, pin  # noqa: E402


SKY = ROOT / "examples/Local-Group.json"
# Black box observations. No private camera state or renderer hooks.
PAINT = """() => {
    const c=CanvasRenderingContext2D.prototype
    const names=[], dots=[], strokes=[]
    window.trace={names,dots,strokes}
    for(const [method,handler] of Object.entries({
        fillRect(){names.length=0;dots.length=0;strokes.length=0},
        fillText(t,x,y){if(t.length>1)names.push([t,x,y,this.measureText(t).width,this.globalAlpha])},
        arc(x,y,r){dots.push([x,y,r])},
        createRadialGradient(...a){strokes.push(a)}
    })){
        const old=c[method]
        c[method]=function(...a){
            if(a.some(v=>typeof v==='number'&&!Number.isFinite(v)))throw Error(method+' non-finite')
            handler.call(this,...a)
            return old.apply(this,a)
        }
    }
}"""


class Reader(Browser):
    def settle(self):
        self.p.evaluate('''async () => {await document.fonts.ready
            for(let i=0;i<3;i++)await new Promise(requestAnimationFrame)}''')
        self.assertTrue(self.find("#error").is_hidden())
        self.assertNotIn("NaN", self.find("body").inner_text())

    def take(self, name):
        if where := os.getenv("ATLAS_CAPTURE"):
            self.p.mouse.move(2, 3)
            self.settle()
            self.p.screenshot(path=str(Path(where)/(name+".png")))

    def standalone(self, doc=None, lock=None, width=1480, height=950, motion="reduce"):
        path = self.folder / "metric.html"
        if doc is None:
            self.cli("atlas", "--output", path, db=SKY)
        else:
            path.write_bytes(offline(project(doc, lock)))
        page = self.browser.new_page(viewport=dict(width=width, height=height), reduced_motion=motion)
        self.addCleanup(page.context.close)
        self.p, self.find = page, page.locator
        page.set_default_timeout(5000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: errors.append(r.url) if r.url.startswith("http") else None)
        page.on("console", lambda m: errors.append(m.text) if m.type=="error" else None)
        self.addCleanup(self.assertEqual, errors, [])
        page.add_init_script("("+PAINT+")()")
        page.goto(path.as_uri())
        self.settle()

    def choose(self, key, measuring=False):
        if measuring:
            self.click("#compare")
        else:
            self.p.keyboard.press("/")
        self.find("#query").fill(key)
        self.find("#query").press("Enter")
        expect(self.find("#box")).to_be_hidden()
        self.settle()

    def test_open_sky_example(self):
        self.start()
        original = self.raw("export")
        for name, driver, amount in [("virgo", "sqlite", 1458), ("local-group", "document", 106)]:
            self.click("header [data-a=workspace]")
            self.menu("samples")
            self.field("sample").select_option(name)
            self.field("driver").select_option(driver)
            with self.p.expect_navigation():
                self.click("#modal .primary")
            self.ready()
            self.act("atlas")
            expect(self.find("#meta")).to_contain_text(f"{amount} placed")
            expect(self.find("#title")).to_have_text("Milky Way")
            if name == "virgo":
                self.choose("pgc_41361", True)
                expect(self.find("#distance")).to_have_text("16,519 kpc")
                self.click("#two")
                self.find("#plane").select_option("yz")
                expect(self.find("#projected")).to_contain_text("15,989 kpc")
            self.click("#back")
            self.ready()
        self.assertEqual(self.raw("export"), original)

    def test_from_server(self):
        self.cli("import", SKY)
        self.start()
        self.act("atlas")
        expect(self.find("#title")).to_have_text("Milky Way")
        self.choose("m_031", True)
        expect(self.find("#distance")).to_have_text("780.22 kpc")
        self.click("#back")
        self.ready()
        expect(self.find('nav [data-a="atlas"]')).to_be_visible()

    def test_printed_sky(self):
        self.standalone()
        p = self.p
        expect(self.find("#title")).to_have_text("Milky Way")
        self.take("atlas")
        self.assertEqual(p.evaluate("trace.strokes.length"), 106)
        self.assertIn("Andromeda", p.evaluate("trace.names.map(n=>n[0])"))
        self.assertIn("Milky Way", p.evaluate("trace.names.map(n=>n[0])"))
        self.click("#near")
        self.take("vicinity")
        self.click("#closeup")
        self.settle()
        self.take("milky-way")
        expect(self.find("#radius")).to_have_text("5.75 kpc")
        self.assertGreater(max(p.evaluate("trace.dots.map(d=>d[2])")), 150)
        self.click("#overview")
        self.settle()
        x, y = p.evaluate("trace.names.find(n=>n[0]==='Andromeda').slice(1,3)")
        box = self.find("#map").bounding_box()
        p.mouse.click(box["x"]+x+4, box["y"]+y)
        expect(self.find("#identity")).to_have_text("m_031 · v1")
        self.click("#details > summary")
        expect(self.find("#facts")).to_contain_text("m_031")
        self.click("#details > summary")
        self.choose("mw")
        self.choose("m_031", True)
        self.click("#theme")
        self.take("ruler")
        for mode in ["plus", "two", "framePair", "three", "minus", "closeup", "near", "overview"]:
            self.click("#"+mode)
            self.settle()
            expect(self.find("#distance")).to_have_text("780.22 kpc")
        self.click("#next")
        self.choose("m_031")
        expect(self.find("#identity")).to_contain_text("m_031")
        self.click("#clear")
        self.click("#overview")
        self.click("#two")
        self.settle()
        self.assertEqual(p.evaluate("trace.strokes.length"), 0)
        self.choose("mw")
        self.click("#overview")
        for w,h in [(390,844),(820,390),(1024,640),(1440,900)]:
            p.set_viewport_size(dict(width=w, height=h))
            self.settle()
            self.assertFalse(p.evaluate("document.body.scrollWidth>innerWidth+1"))
            self.assertIn("106 / 106", self.find("#status").inner_text())

    def test_dense_pair(self):
        self.standalone()
        self.choose("M31")
        expect(self.find("#title")).to_have_text("Andromeda")
        self.choose("M32", True)
        expect(self.find("#distance")).to_have_text("6.4842 kpc")
        self.click("#two")
        self.settle()
        self.take("overlap")
        self.assertIn("M 32",self.p.evaluate("trace.names.map(n=>n[0])"))
        self.click("#swap")
        expect(self.find("#identity")).to_contain_text("m_032")
        expect(self.find("#body")).to_contain_text("47 kpc")
        expect(self.find("#distance")).to_have_text("6.4842 kpc")
        self.click("#swap")
        expect(self.find("#identity")).to_contain_text("m_031")
        self.click("#clear")
        self.choose("M 32")
        self.click("#three")
        self.click("#closeup")
        self.choose("Milky Way")
        self.assertLess(max(self.p.evaluate("trace.dots.map(d=>d[2])")),300)
        self.choose("NGC147")
        expect(self.find("#identity")).to_contain_text("ngc_0147")

    def test_search_and_depth(self):
        point = lambda z: place(0,0,z, space="coordinates",unit="u", radius=.1)
        d = model(pin("A", point(0)), pin("B", point(100)),
                  dict(op="canon",id="B",chosen=False),dict(op="lock",name="Selected heads"))
        self.standalone(d, "Selected heads")
        self.assertIn("Lock",self.find("#category").inner_text())
        self.click("#two")
        self.choose("B",True)
        expect(self.find("#target")).to_contain_text("B · v1")
        expect(self.find("#secondWarning")).to_contain_text("No canon")
        expect(self.find("#distance")).to_have_text("100 u")
        self.click("#three")
        self.click("#framePair")
        self.settle()
        self.assertIn("2 / 2",self.find("#status").inner_text())
        self.click("#two")
        self.settle()
        self.find("#map").focus()
        self.p.keyboard.press("Shift+ArrowRight")
        self.p.keyboard.press("0")
        self.settle()
        expect(self.find("#distance")).to_have_text("100 u")

    def test_scale_during_camera_changes(self):
        self.standalone(model(pin("A",place(0,0,0,radius=.01)),pin("B",place(0,0,100,radius=.01))))
        self.find("#map").focus()
        for _ in range(4):
            self.p.keyboard.press("ArrowDown")
        self.settle()
        read = lambda: self.p.evaluate("trace.dots[0][2]")
        radius = read()
        actual = self.find("#actual").inner_text()
        self.p.set_viewport_size(dict(width=1481,height=950))
        self.settle()
        self.assertEqual(self.find("#actual").inner_text(), actual)
        self.assertEqual(read(), radius)
        self.click("#two")
        self.settle()
        self.assertNotEqual(self.find("#zoom").inner_text(),"0×")
        self.click("#minus")
        self.settle()
        self.assertLessEqual(read(),radius)
        self.assertNotEqual(self.find("#actual").inner_text(),actual)

    def test_near_pair_and_distant_outlier(self):
        self.standalone(model(pin("A",place(0,0,0,radius=.01)),pin("B",place(1,0,0,radius=.01)),
                              pin("C",place(1e6,0,0))))
        self.click("#two")
        self.choose("B",True)
        xs=self.p.evaluate("trace.dots.map(d=>d[0])")
        self.assertGreater(max(xs)-min(xs),600)
        self.assertEqual(self.find("#distance").inner_text(),"1 m")
        self.assertIn("2 / 3",self.find("#status").inner_text())
        self.p.set_viewport_size(dict(width=360,height=840))
        self.settle()
        self.assertIn("2 / 3", self.find("#status").inner_text())

    def test_identity_and_text(self):
        ids=[''.join(c.upper() if i&(1<<j) else c for j,c in enumerate("testing")) for i in range(128)]
        rows=[pin(k,place(i,0,0,unit='mm',radius=None),title="</script><h1>") for i,k in enumerate(ids)]
        self.standalone(model(*rows), width=360, height=800)
        self.click("#next")
        self.choose("testing")
        expect(self.find("#title")).to_have_text("</script><h1>")
        expect(self.find("#identity")).to_have_text("testing · v1")
        self.assertEqual(self.find("h1").count(), 1)
        expect(self.p.get_by_role("button", name="Find a record")).to_be_visible()
        self.assertIn("mm",self.find("#category").inner_text())
        self.click("#markers")
        self.click("#overview")
        self.settle()
        self.assertIn("128 / 128",self.find("#status").inner_text())
        self.assertTrue(self.find("#closeup").is_disabled())

    def test_micro_motion(self):
        self.standalone(motion="no-preference")
        self.p.wait_for_timeout(250)
        # Small reversible movements must not toggle the entire name layer.
        self.find("#map").focus()
        events = self.p.evaluate("""async () => {
          const shots=[]
          for(let i=0;i<50;i++){
            const r=map.getBoundingClientRect()
            map.dispatchEvent(new WheelEvent('wheel',{deltaY:i%2?.08:-.08,clientX:r.x+r.width/2,clientY:r.y+r.height/2}))
            await new Promise(requestAnimationFrame)
            shots.push(trace.names.map(n=>n.slice(0,4)))
          }
          return shots
        }""")
        first = {n[0] for n in events[0]}
        self.assertIn("Milky Way", first)
        changes = sum(len(first.symmetric_difference(n[0] for n in rows)) for rows in events)
        print("Wheel reversals",len(events),"initial titles",len(first),"set differences",changes,flush=True)
        self.assertEqual(changes,0)
        for frame in events:
            for i,(_,x,y,w) in enumerate(frame):
                for _,u,v,h in frame[:i]:
                    self.assertTrue(abs(y-v)>=20 or x>=u+h or u>=x+w, frame)
        self.click("#closeup")
        self.p.wait_for_timeout(600)
        self.settle()
        self.assertIn("Milky Way",self.p.evaluate("trace.names.map(n=>n[0])"))


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(Reader(k) for k in Reader.__dict__ if k.startswith('test_'))


if __name__ == "__main__":
    unittest.main()
