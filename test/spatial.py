"""Regression checks for workbench camera, markers, labels and interaction."""
import json
from pathlib import Path
import unittest

from playwright.sync_api import expect

import browser


class Spatial(browser.Browser):
    def test_browser_modifiers(self):
        self.start()
        self.find('#canvas').focus()
        for key in ('ctrlKey', 'metaKey'):
            actual = self.find('#canvas').evaluate("""(el,modifier)=>{
              const room={bubbles:true,cancelable:true,[modifier]:true}
              const pass=[
                new WheelEvent("wheel",{...room,deltaY:-120}),
                ...["=", "+", "-", "0", "ArrowRight"].map(key=>new KeyboardEvent("keydown",{...room,key}))
              ]
              return pass.map(e=>[el.dispatchEvent(e),document.querySelector('#scale').textContent])
            }""", key)
            self.assertEqual(actual, [[True, '100%']] * 6)
        self.find('#canvas').press('=')
        expect(self.find('#scale')).to_have_text('125%')

    def test_keyboard_target(self):
        self.db = self.folder / 'coast.json'
        self.db.write_bytes((Path(__file__).resolve().parents[1]/'examples/Coast.json').read_bytes())
        self.start()
        self.p.goto(self.p.url.rstrip('/')+'/regions')
        self.find('#items button').filter(has_text="Can we compare visits?").click()
        expect(self.find('#read')).to_be_visible()
        self.p.mouse.move(1, 1)
        self.find('#graph').focus()
        for target in ('Unnamed section', 'Desert sky', 'Pacific coast'):
            self.p.keyboard.press('ArrowRight')
            expect(self.find('#items button.hot .name')).to_have_text(target)
            expect(self.find('#hint')).to_contain_text(target)
            expect(self.find('#caption')).to_have_text('Can we compare visits?')
        self.p.keyboard.press('Enter')
        expect(self.find('#title')).to_have_text('Pacific coast')

    def test_visual_depth(self):
        self.cli('init')
        rows = []
        for name, role, point in [('anchor', 'Active', [-.8, .5, 0]),
                                  ('near', 'Seed', [0, 0, .9]),
                                  ('far', 'Catalyst', [0, 0, -.9])]:
            rows.append(dict(op='create', id=name, role=role, title=name,
                             components=[dict(type='lattice/placement/v1', xyz=point, featured=False)]))
        self.cli('apply', '-', data=json.dumps(dict(expected=0, changes=rows)).encode())
        before = self.raw('export')
        self.start(1480, 950)
        self.p.evaluate("""async()=>{
          const {Orbit}=await import('/orbit.js')
          const previous=Orbit.prototype.paint
          Orbit.prototype.paint=function(...args){
            window.probeOrbit=this
            return previous.apply(this,args)
          }
          peel.dispatchEvent(new Event('input'))
        }""")
        svg = self.p.evaluate("""()=>{
          const m=probeOrbit.mesh
          m.app.key='anchor'
          const observe=angle=>{
            probeOrbit.yaw=angle
            probeOrbit.pitch=0
            probeOrbit.paint()
            const node=vertices.querySelector('[data-node=near]')
            const center=(new DOMPoint(0,0)).matrixTransform(world.getScreenCTM())
            return {
              roles:Array.from(m.disks.children,n=>n.getAttribute('fill')),
              order:Array.from(vertices.children,n=>n.dataset.node),
              light:document.getElementById('sphere-Seed').getAttribute('fx'),
              pick:m.pick({clientX:center.x,clientY:center.y}).id,
              focused:node===document.activeElement
            }
          }
          vertices.querySelector('[data-node=near]').focus()
          return [observe(0),observe(Math.PI)]
        }""")
        self.assertEqual([s['pick'] for s in svg], ['near', 'far'])
        self.assertTrue(all(s['focused'] for s in svg))
        self.assertEqual(svg[0]['order'], svg[1]['order'])
        self.assertNotEqual(svg[0]['light'], svg[1]['light'])
        self.assertEqual([s['roles'][-1] for s in svg], ['url(#sphere-Seed)', 'url(#sphere-Catalyst)'])
        self.click('#fullField')
        expect(self.find('#fieldReadout')).to_contain_text('3 / 3')
        frame = self.p.evaluate("""()=>{
          const m=probeOrbit.mesh,c=spaceDust.getContext('2d')
          m.app.key='anchor'
          const observe=(angle,shade)=>{
            document.documentElement.style.setProperty('--catalyst',shade)
            probeOrbit.yaw=angle
            probeOrbit.pitch=0
            probeOrbit.paint()
            const center=(new DOMPoint(0,0)).matrixTransform(world.getScreenCTM())
            const sample=dx=>Array.from(c.getImageData(Math.round(m.x)+dx,Math.round(m.y),1,1).data)
            return {pick:m.pick({clientX:center.x,clientY:center.y}).id,
                    center:sample(0),left:sample(-2),right:sample(2)}
          }
          const rows=[observe(0,'#eece40'),observe(0,'#6812a7'),
                      observe(Math.PI,'#eece40'),observe(Math.PI,'#6812a7')]
          document.documentElement.style.removeProperty('--catalyst')
          return rows
        }""")
        self.assertEqual([r['pick'] for r in frame], ['near', 'near', 'far', 'far'])
        self.assertEqual(frame[0]['center'], frame[1]['center'])
        self.assertNotEqual(frame[2]['center'], frame[3]['center'])
        self.assertNotEqual(frame[0]['left'], frame[0]['right'])
        self.assertEqual(before, self.raw('export'))

    def test_zoom_boundary(self):
        self.cli('init', '--sample', 'strata')
        self.start(1480, 950)
        expect(self.find('#fieldReadout')).to_be_visible()
        result = self.p.evaluate("""async()=>{
          await document.fonts.ready
          const {Field}=await import('/field.js')
          const old=Field.prototype.paint
          let f
          Field.prototype.paint=function(...args){f=this;return old.apply(this,args)}
          peel.dispatchEvent(new Event('input'))
          const m=f.app.mesh,ctx=spaceDust.getContext('2d'),stroke=ctx.strokeText
          f.app.settings.excerpts=false
          let log
          ctx.strokeText=function(text,x,y,...a){
            log.set(text,[x,y])
            stroke.call(this,text,x,y,...a)
          }
          const shot=k=>{
            m.scale=k
            log=new Map()
            m.orbit.paint()
            return {labels:log,marks:f.visible.length}
          }
          const changes=(a,b)=>{
            let lost=0,jumps=0
            for(const [s,[x,y]] of a.labels){
              const v=b.labels.get(s)
              if(!v)lost++
              else if(Math.hypot(x-v[0],y-v[1])>10)jumps++
            }
            return [a.labels.size,b.labels.size,lost+(b.labels.size-a.labels.size+lost),
                    jumps,b.marks-a.marks]
          }
          const rows=[]
          for(const k of [1.8,3]){
            const low=shot(k-1e-6)
            const high=shot(k+1e-6)
            rows.push(changes(low,high),changes(high,shot(k-1e-6)))
          }
          ctx.strokeText=stroke
          return rows
        }""")
        print("thresholds", result)
        for before, after, changed, jumps, mark_delta in result:
            self.assertGreaterEqual(min(before, after), 3)
            self.assertLessEqual(changed, 1)
            self.assertEqual(jumps, 0)
            self.assertEqual(mark_delta, 0)

    def test_count_grammar(self):
        self.cli('init')
        rows = [dict(op='create', id='g0', title='First'),
                dict(op='create', id='g1', title='Second', links=[dict(to='g0')])]
        self.cli('apply', '-', data=json.dumps(dict(expected=0, changes=rows)).encode())
        self.start()
        self.click('#exploreTime')
        self.click('[data-axis=step]')
        expect(self.find('#frameCount')).to_have_text('2 records · 1 link')
        self.click('#earlier')
        expect(self.find('#frameCount')).to_have_text('1 record · 0 links')
        self.click('#earlier')
        expect(self.find('#frameCount')).to_have_text('0 records · 0 links')


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(Spatial(name) for name in loader.getTestCaseNames(Spatial)
                              if name in Spatial.__dict__)


if __name__ == '__main__':
    unittest.main()
