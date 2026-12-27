"""Exercise the real browser against a disposable CLI workspace in a built tree.

Run with python3 -B audit/volume/field-review/transitions.py -v from the root.
Set LATTICE_CHROMIUM if using a local Chromium executable.
"""
from itertools import product
import json
from pathlib import Path
import sys
import unittest

from playwright.sync_api import expect

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "test"), str(ROOT)]
import browser
from test_volume import project
from test_field import scene
from core.field import field


class Transitions(browser.Browser):
    """Each case gets a private server, DB, browser context and fresh settings."""

    def launch(self, **kwargs):
        self.start(**kwargs)
        initial = self.raw("export")
        self.addCleanup(lambda: self.assertEqual(self.raw("export"), initial))

    def enable_field(self, n=17):
        self.click("#fullField")
        expect(self.find("#fieldReadout")).to_be_visible()
        expect(self.find("#fieldReadout")).to_contain_text(f"{n} / {n} points")

    def frame_ready(self):
        expect(self.find("#reelBody")).to_have_attribute("aria-busy", "false")

    def open_time(self):
        self.click("#exploreTime")
        self.frame_ready()

    def zoom_on_selection(self):
        self.click("#locate")
        self.find("#canvas").focus()
        for _ in range(10):
            self.p.keyboard.press("+")
        self.assertGreater(self.percent(), 1200)

    def percent(self):
        return int(self.find("#scale").inner_text().removesuffix("%"))

    def settle(self):
        # Let layout and ResizeObserver reactions finish before reading geometry.
        self.p.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")

    def test_flat_projection_while_listed(self):
        self.launch()
        self.enable_field()
        self.go("records")
        self.find('.row[data-id="pack"]').wait_for()
        self.act("settings")
        self.field("projection").select_option("2d")
        self.submit()
        self.click('.row[data-id="pack"]')
        self.panel("Field pack", 1)
        self.click('.row[data-id="crew"]')
        self.panel("Crew note", 1)
        self.go("mesh")
        expect(self.find(".vertex.selected")).to_have_attribute("data-node", "crew")
        expect(self.find(".vertex[data-xyz]")).to_have_count(0)

    def test_revisions_keep_chosen_record(self):
        self.launch()
        self.open_time()
        self.click("[data-axis=step]")
        self.frame_ready()
        expect(self.find("#frameName")).to_have_text("Tide gauge · v2")
        # Change only the renderer in the same frame, in both directions.
        for key in ["pack", "crew"]:
            with self.subTest(key=key):
                self.find("#reelList").select_option(key)
                expect(self.find("#frameText [data-open]")).to_have_attribute("data-open", key)
                self.click("#fullField")
                self.frame_ready()
                self.assertEqual(self.find("#reelList").input_value(), key)
                expect(self.find("#frameText [data-open]")).to_have_attribute("data-open", key)
                expect(self.find("#frameName")).to_have_text("Tide gauge · v2")
        self.click("#leaveTime")
        self.panel("Camera", 1)

    def test_time_does_not_borrow_live_zoom(self):
        self.launch()
        self.enable_field()
        self.zoom_on_selection()
        self.open_time()
        self.assertIn("17 / 17 points", self.find("#fieldReadout").inner_text())

    def test_time_renderer_switch(self):
        self.launch()
        self.open_time()
        expect(self.find(".vertex")).to_have_count(17)
        self.enable_field()
        self.frame_ready()
        self.zoom_on_selection()
        self.click("#fullField")
        self.frame_ready()
        expect(self.find(".vertex")).to_have_count(17)
        before = self.percent()
        self.act("plus")
        self.assertGreaterEqual(self.percent(), before)

    def test_return_restores_field_and_zoom(self):
        self.launch()
        self.enable_field()
        self.zoom_on_selection()
        before = self.percent()
        self.open_time()
        self.click("#fullField")
        self.frame_ready()
        expect(self.find(".vertex")).to_have_count(17)
        self.click("#leaveTime")
        expect(self.find("#timeRoom")).to_be_hidden()
        expect(self.find("#scale")).to_have_text(f"{before}%")
        self.act("plus")
        self.assertGreaterEqual(self.percent(), before)
        expect(self.find("#fullField")).to_have_attribute("aria-pressed", "true")

    def test_resize_after_locate(self):
        self.launch()
        self.enable_field()
        self.zoom_on_selection()
        self.click("#locate")
        readout = self.find("#fieldReadout")
        self.assertFalse(readout.inner_text().startswith("0 /"))
        self.act("close")
        self.settle()
        self.assertFalse(readout.inner_text().startswith("0 /"), readout.inner_text())

    def test_culled_field_point(self):
        self.cli("init")
        self.cli("create", "one", "A single record")
        self.launch()
        self.enable_field(1)
        self.act("close")
        self.settle()
        self.click("#locate")
        box = self.find("#canvas").bounding_box()
        x = box["x"] + box["width"] / 2
        y = box["y"] + (box["height"] - 55) / 2
        mouse = self.p.mouse
        mouse.move(x, y)
        expect(self.find("#hint")).to_be_visible()
        self.p.keyboard.down("Shift")
        mouse.down()
        mouse.move(box["x"] - 2, y, steps=8)
        mouse.up()
        self.p.keyboard.up("Shift")
        expect(self.find("#fieldReadout")).to_contain_text("0 / 1 points")
        mouse.move(box["x"] + 2, y)
        hint = self.find("#hint").is_visible()
        mouse.click(box["x"] + 2, y)
        self.settle()
        self.assertEqual((hint, self.find("#aside").is_visible()), (False, False))

    def projected(self, xyz):
        # Use the native XYZ reply and independent camera in test_volume.
        # The default fitted pose has no banner with Field enabled.
        box = self.find("#canvas").evaluate("""el=>{
          let b=el.getBoundingClientRect()
          return [b.x,b.y,el.clientWidth,el.clientHeight]
        }""")
        x, y, width, height = box
        rows = [project(p) for p in product((-1, 1), repeat=3)]
        xs, ys = zip(*rows)
        radius = min((width - 18) / (max(xs) - min(xs)),
                     (height - 32 - 18) / (max(ys) - min(ys)))
        u, v = project(xyz)
        return (x + width/2 + radius*(u - (max(xs)+min(xs))/2),
                y + (height-32)/2 + radius*(v - (max(ys)+min(ys))/2))

    def tree(self, mobile=False):
        self.cli("init")
        roles = ["Seed", "Active", "Catalyst"]
        changes = [dict(op="create", id=f"r{i:03d}", title=f"Channel {i:03d}",
                        role=roles[i % 3],
                        links=[dict(to=f"r{(i-1)//2:03d}")] if i else [])
                   for i in range(75)]
        self.cli("apply", "-", data=json.dumps(dict(expected=0, changes=changes)).encode())
        self.launch(**(dict(width=390, height=844, touch=True) if mobile else {}))
        expect(self.find(".vertex")).to_have_count(40)
        with self.p.expect_response(lambda r: r.url.endswith("/api") and
                                    r.request.post_data_json.get("action") == "field") as event:
            self.enable_field(75)
        xyz = dict(event.value.json())
        self.assertEqual(set(xyz), {c["id"] for c in changes})
        return xyz

    def test_full_filtered_depth_and_plane(self):
        xyz = self.tree()
        for key in ["r059", "r061"]:
            self.p.mouse.move(*self.projected(xyz[key]))
            expect(self.find("#hint")).to_contain_text("Channel " + key[1:])
        self.p.mouse.click(*self.projected(xyz["r061"]))
        self.panel("Channel 061", 1)
        self.click("[data-filter=Active]")
        expect(self.find("#fieldReadout")).to_contain_text("50 / 50 points")
        expect(self.find("#locate")).to_be_disabled()
        self.settle()
        self.p.mouse.move(*self.projected(xyz["r059"]))
        expect(self.find("#hint")).to_contain_text("Channel 059")
        self.p.mouse.click(*self.projected(xyz["r059"]))
        self.panel("Channel 059", 1)
        self.click("#orientation")
        self.find("#peel").press("End")
        expect(self.find("#fieldReadout")).to_contain_text("0 / 50 points")
        self.click("#orientation")
        self.p.mouse.move(*self.projected(xyz["r059"]))
        expect(self.find("#hint")).to_be_hidden()
        self.click("#locate")
        expect(self.find("#peel")).to_have_value("0")
        expect(self.find("#scale")).to_have_text("200%")
        self.click('[data-projection="2d"]')
        expect(self.find(".vertex.selected")).to_have_attribute("data-node", "r059")
        expect(self.find("#fieldReadout")).to_be_hidden()
        self.click('[data-projection="3d"]')
        expect(self.find("#fieldReadout")).to_contain_text("50 / 50 points")
        self.click("[data-filter=Active]")
        expect(self.find("#fieldReadout")).to_contain_text("75 / 75 points")
        self.panel("Channel 059", 1)

    def test_selected_caption_beyond_candidate_limit(self):
        # Isolates have no highlighted neighbors to put them in the label queue.
        keys = [f"r{i:04d}" for i in range(2201)]
        self.cli("init")
        for gen, at in enumerate(range(0, len(keys), 1000)):
            changes = [dict(op="create", id=k, title=f"Study {k}") for k in keys[at:at+1000]]
            self.cli("apply", "-", data=json.dumps(dict(expected=gen, changes=changes)).encode())
        xyz = dict(zip(keys, field(scene(keys, [])), strict=True))
        self.launch()
        if self.find("#fullField").get_attribute("aria-pressed") != "true":
            self.click("#fullField")
        expect(self.find("#fieldReadout")).to_contain_text("2201 / 2201 points")
        pixels = {}
        for key in ("r0000", "r1999", "r2000", "r2200"):
            x, y = self.projected(xyz[key])
            self.p.mouse.move(x, y)
            expect(self.find("#hint")).to_contain_text("Study " + key)
            self.p.mouse.click(x, y)
            self.panel("Study " + key, 1)
            # Check the selected 4.5 px sphere at 1x, then observe actual
            # text at any legal anchor. Suppress ONLY its ink for a negative
            # control. An opaque backdrop alone must not satisfy the test.
            result = self.find("#spaceDust").evaluate("""(el,[mx,my,text])=>{
              const b=el.getBoundingClientRect(),c=el.getContext('2d')
              const x=Math.floor(mx-b.x),y=Math.floor(my-b.y)
              const read=(u,v,w,h)=>c.getImageData(u,v,w,h).data
              const opaque=data=>data.filter((a,i)=>i%4===3&&a===255).length
              const core=opaque(read(x-1,y-1,3,3)),area=opaque(read(x-5,y-5,11,11))
              const labels=[],fill=c.fillText
              let mute=false
              c.fillText=function(t,u,v,...args){
                const p=new DOMPoint(u,v).matrixTransform(this.getTransform())
                if(!mute)labels.push({t,x:p.x,y:p.y-4,w:this.measureText(t).width/2+5,h:10})
                if(!(mute&&t===text))return fill.call(this,t,u,v,...args)
              }
              const paint=()=>document.getElementById('peel').dispatchEvent(new Event('input'))
              try{
                paint()
                const chosen=labels.filter(p=>p.t===text)
                if(chosen.length!==1)throw Error('missing or duplicate caption '+text)
                const title=chosen[0],u=Math.round(title.x)-30,v=Math.round(title.y)-6
                const {width:W,height:H}=el
                const obstacles=[...labels,{x:220,y:40,w:220,h:40},
                  {x:W-44,y:44,w:44,h:44},{x:W/2,y:H-29,w:W/2,h:29}]
                const overlaps=obstacles.filter(p=>p!==title&&
                  Math.abs(p.x-title.x)<p.w+title.w&&Math.abs(p.y-title.y)<p.h+title.h)
                const shown=read(u,v,60,12)
                mute=true;paint()
                const blank=read(u,v,60,12)
                mute=false;labels.length=0;paint()
                const restored=read(u,v,60,12)
                const changed=arr=>arr.filter((n,i)=>i%4!==3&&Math.abs(n-shown[i])>10).length
                return {center:opaque(read(x,y,1,1)),core,area,overlap:overlaps.length,caption:opaque(shown),
                        ink:changed(blank),restored:changed(restored)}
              }finally{c.fillText=fill}
            }""", [x, y, "Study " + key])
            pixels[key] = result
            # Frontmost neighbors can occlude the first selection's rim.
            self.assertEqual(result["center"], 1, pixels)
            self.assertGreaterEqual(result["core"], 7, pixels)
            self.assertTrue(47 <= result["area"] <= 57, pixels)
            self.assertEqual(result["overlap"], 0, pixels)
            self.assertEqual(result["caption"], 720, pixels)
            self.assertGreater(result["ink"], 300, pixels)
            self.assertEqual(result["restored"], 0, pixels)
        print("Selected captions", pixels)

    def test_mobile_full_and_filtered_taps(self):
        xyz = self.tree(mobile=True)
        self.p.touchscreen.tap(*self.projected(xyz["r061"]))
        self.panel("Channel 061", 1)
        self.find('[data-a="close"]').tap()
        self.find('[data-a="menu"]').tap()
        self.find('[data-filter="Active"]').tap()
        self.find('[data-a="menu"]').tap()
        expect(self.find("#fieldReadout")).to_contain_text("50 / 50 points")
        self.settle()
        self.p.touchscreen.tap(*self.projected(xyz["r059"]))
        self.panel("Channel 059", 1)


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(Transitions(name) for name in Transitions.__dict__
                              if name.startswith("test_"))


if __name__ == "__main__":
    unittest.main()
