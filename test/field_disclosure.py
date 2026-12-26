"""Collapsed Field contents should have no individual paint or hit surface."""
import json
import unittest

from playwright.sync_api import expect
import browser


class Disclosure(browser.Browser):
    def trial(self, variant):
        self.db = self.folder / f"trial{variant}.json"
        self.cli("init")

        def add(key, title, x, y, featured=False):
            return dict(op="create", id=key, title=title, components=[
                dict(type="lattice/placement/v1", xyz=[x, y, 0], featured=featured)])

        changes = [add("a", "Anchor", -.5, -.5, True)]
        prefix = "Withheld" if variant else "Suppressed"
        # Exactly equal center and bounds. Move all interior samples and
        # rename every child. No aggregate, visible record or edge changes.
        for i in range(100):
            radius = 8 if i < 2 else (1 if variant else 6)
            x = .25 + (-1 if i % 2 else 1) * radius / 256
            changes.append(add(f"z{i:02}", f"{prefix} {i:02}", x, .125))
        self.cli("apply", "-", data=json.dumps(dict(expected=0, changes=changes)).encode())
        before = self.db.read_bytes()
        self.start()
        self.act("settings")
        self.field("detail").select_option("always")
        self.submit()
        self.click("#fullField")
        info = self.find("#fieldReadout")
        expect(info).to_have_attribute("data-groups", "1")
        expect(info).to_have_attribute("data-resident", "1")
        self.p.evaluate("""async()=>{
          await document.fonts.ready
          const {Field}=await import('/field.js')
          const old=Field.prototype.paint
          Field.prototype.paint=function(...args){
            window.fieldUnderTest=this
            return old.apply(this,args)
          }
          peel.dispatchEvent(new Event('input'))
        }""")
        outputs = []
        for theme in ["dark", "light"]:
            if theme == "light":
                self.act("settings")
                self.field("theme").select_option("light")
                self.submit()
            for w, h in [(390, 780), (1440, 900)]:
                self.p.set_viewport_size(dict(width=w, height=h))
                self.p.evaluate("""()=>new Promise(resolve=>requestAnimationFrame(()=>
                  requestAnimationFrame(()=>{peel.dispatchEvent(new Event('input'));resolve()})))""")
                expect(info).to_have_attribute("data-resident", "1")
                result = self.p.evaluate("""async()=>{
                  const f=fieldUnderTest,m=f.app.mesh,project=m.orbit.frame()
                  const screen=world.getScreenCTM()
                  const point=(x,y)=>new DOMPoint(x,y).matrixTransform(screen)
                  const hits=[]
                  for(const p of m.points.values()){
                    if(p.id==='a')continue
                    const v=project(p.xyz),s=m.orbit.radius*m.scale
                    const q=point(v.x*s,v.y*s)
                    const hit=m.pick({clientX:q.x,clientY:q.y})
                    if(hit?.id)hits.push(hit.id)
                  }
                  const cell=f.visible.find(p=>p.count)
                  const q=point(cell.x,cell.y)
                  // PNG encoders can produce unequal bytes for equal pixels.
                  const rgba=spaceDust.getContext('2d').getImageData(0,0,spaceDust.width,spaceDust.height)
                  const digest=await crypto.subtle.digest('SHA-256',rgba.data)
                  return [Array.from(new Uint8Array(digest)),hits,q.x,q.y]
                }""")
                pixels, hits, x, y = result
                self.assertEqual(hits, [])
                self.assertEqual(len(pixels), 32)
                outputs.append(bytes(pixels))
        self.p.mouse.move(x, y)
        hint = self.find("#hint")
        expect(hint).to_contain_text("100 records")
        expect(hint).not_to_contain_text(prefix)
        expect(hint).to_contain_text("Unnamed spatial group")
        self.p.keyboard.down("Shift")
        self.p.mouse.click(x, y)
        self.p.keyboard.up("Shift")
        expect(self.find("#nearCount")).to_contain_text("100 in group")
        self.find("#nearQuery").fill(prefix + " 42")
        self.click("#nearRows .option")
        self.panel(prefix + " 42", 1)
        expect(info).to_have_attribute("data-resident", "2")
        expect(info).to_have_attribute("data-groups", "1")
        self.assertEqual(before, self.db.read_bytes())
        return outputs

    def test_shared_center(self):
        self.cli("init")
        changes = [dict(op="create", id=f"a{i:02}", title=f"Sample {i:02}", components=[
            dict(type="lattice/placement/v1", xyz=[0, 0, 0], featured=False)]) for i in range(100)]
        self.cli("apply", "-", data=json.dumps(dict(expected=0, changes=changes)).encode())
        self.start()
        self.act("settings")
        self.field("detail").select_option("always")
        self.submit()
        self.click("#fullField")
        info = self.find("#fieldReadout")
        expect(info).to_have_attribute("data-groups", "1")
        self.p.evaluate("""()=>{
          const {e,f}=world.getScreenCTM()
          for(let i=0;i<8;i++)canvas.dispatchEvent(new WheelEvent('wheel',
            {clientX:e,clientY:f,deltaY:-500,bubbles:true,cancelable:true}))
        }""")
        expect(self.find("#scale")).to_have_text("4800%")
        expect(info).to_have_attribute("data-resident", "1")
        x, y = self.find("#world").evaluate("e=>{const m=e.getScreenCTM();return [m.e,m.f]}")
        self.p.keyboard.down("Shift")
        self.p.mouse.click(x, y)
        self.p.keyboard.up("Shift")
        expect(self.find("#nearCount")).to_contain_text("99 in group")
        self.click("#closeNearby")
        self.p.mouse.click(x + 19, y)
        expect(self.find("#nearCount")).to_contain_text("99 in group")

    def test_visible_group_around_selection(self):
        # The readout and hit surface can both be correct while the selected
        # record's opaque disk obscures every pixel of the aggregate.
        self.cli("init")
        points = [[0, 0, 0], [.001, 0, 0], [-.001, 0, 0], [0, .001, 0], [0, -.001, 0]]
        changes = [dict(op="create", id=f"p{i}", title=f"Point {i}",
                        links=[dict(to="p0")] if i else [],
                        components=[dict(type="lattice/placement/v1", xyz=xyz, featured=False)])
                   for i, xyz in enumerate(points)]
        self.cli("apply", "-", data=json.dumps(dict(expected=0, changes=changes)).encode())
        self.start()
        self.act("settings")
        self.field("detail").select_option("always")
        self.submit()
        self.click("#fullField")
        info = self.find("#fieldReadout")
        expect(info).to_have_attribute("data-groups", "1")
        self.p.evaluate("document.fonts.ready")
        for zoom in [False, True]:
            channels, x, y = self.p.evaluate("""zoom=>{
              const c=spaceDust.getContext('2d'),old=c.drawImage
              if(zoom){
                const {e,f}=world.getScreenCTM()
                for(let i=0;i<8;i++)canvas.dispatchEvent(new WheelEvent('wheel',
                  {clientX:e,clientY:f,deltaY:-500,bubbles:true,cancelable:true}))
              }
              const shot=()=>{
                peel.dispatchEvent(new Event('input'))
                return c.getImageData(0,0,spaceDust.width,spaceDust.height).data
              }
              const full=shot()
              c.drawImage=()=>{}
              const missing=shot()
              c.drawImage=old
              shot()
              const {e,f}=world.getScreenCTM()
              return [full.reduce((n,v,i)=>n+Number(v!==missing[i]),0),e,f]
            }""", zoom)
            self.assertGreater(channels, 0, "Aggregate completely overpainted")
            self.p.mouse.move(x + 24, y)
            expect(self.find("#hint")).to_contain_text("4 records")
        self.p.mouse.click(x + 24, y)
        expect(self.find("#nearCount")).to_contain_text("4 in group")

    def test_caption_ink(self):
        self.cli("init")
        titles = ["x" + "\u0301" * 159, "\u200b", "\u2800",
                  "سلام عليكم", "मुंबई", "เก้า", "José", "中文标题", "👩🏽‍💻", "Свет", "헬로"]
        changes = [dict(op="create", id=f"z{i:02}", title=t) for i, t in enumerate(titles)]
        self.cli("apply", "-", data=json.dumps(dict(expected=0, changes=changes)).encode())
        before = self.raw("export")
        self.start(width=1480, height=950)
        self.p.evaluate("document.fonts.ready")
        svg = self.p.evaluate("""()=>Object.fromEntries(
            [...document.querySelectorAll('.vertex text')].map(el=>[el.parentElement.dataset.node,el.textContent]))""")
        for i, t in enumerate(titles[3:], 3):
            self.assertEqual(svg[f"z{i:02}"], t)
        self.click("#fullField")
        expect(self.find("#fieldReadout")).to_have_attribute("data-resident", str(len(titles)))
        observed = self.p.evaluate("""()=>{
          const ctx=spaceDust.getContext('2d'),old=ctx.fillText,rows=[]
          ctx.fillText=function(s,...args){
            const m=this.measureText(s)
            rows.push([s,m.actualBoundingBoxAscent,m.actualBoundingBoxDescent])
            return old.call(this,s,...args)
          }
          peel.dispatchEvent(new Event('input'))
          ctx.fillText=old
          return rows
        }""")
        self.assertTrue(observed)
        self.assertTrue(all(a<=20 and d<=10 for _, a, d in observed), observed)
        self.assertIn("#z00", [s for s, _, _ in observed])
        for i in range(3):
            self.assertEqual(svg[f"z{i:02}"], f"#z{i:02}")
        self.assertEqual(before, self.raw("export"))

    def test_disclosure(self):
        first = self.trial(0)
        second = self.trial(1)
        self.assertEqual(len(set(first)), 4, "Blank or unchanged camera control")
        self.assertEqual(first, second)


def load_tests(loader, tests, pattern):
    return unittest.TestSuite([Disclosure("test_disclosure"), Disclosure("test_shared_center"),
                               Disclosure("test_caption_ink"), Disclosure("test_visible_group_around_selection")])


if __name__ == "__main__":
    unittest.main()
