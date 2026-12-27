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

    def test_strip_overlap(self):
        # Put a coincident projection across the boundary between batches.
        # The far role should affect neither half until the camera reverses.
        from regions_stress import row
        from core.document import blank, encoded

        nodes = [row(i, point=[-.2, .05, .2]) for i in range(2501)]
        nodes[1] = row(1, point=[0, 0, .9])
        nodes[2] = row(2, point=[0, 0, -.9])
        nodes[2]['role'] = 'Catalyst'
        doc = blank('Seam')
        doc.update(revisions=nodes, heads={r['id']: 1 for r in nodes})
        self.db = self.folder / 'seam.json'
        self.db.write_bytes(encoded(doc))
        before = self.db.read_bytes()
        self.start(1920, 1400)
        expect(self.find('#fieldReadout')).to_be_visible()
        result = self.p.evaluate("""async()=>{
          const {Field}=await import('/field.js')
          let f
          const old=Field.prototype.paint
          Field.prototype.paint=function(...args){f=this;return old.apply(this,args)}
          peel.dispatchEvent(new Event('input'))
          const m=f.app.mesh,c=spaceDust.getContext('2d')
          f.app.settings.detail='off'
          f.app.key='n00000'
          const {Captions}=await import('/captions.js')
          const shape=document.createElement('canvas').getContext('2d')
          const oracle=()=>{
            const key=Captions.light(m.orbit)
            const grad=shape.createRadialGradient(16+16*key.x,16+16*key.y,0,16,16,16)
            const tint=getComputedStyle(document.documentElement).getPropertyValue('--seed').trim()
            for(const [t,c] of Captions.ramp(tint))grad.addColorStop(t,c)
            shape.fillStyle=grad
            shape.fillRect(0,0,32,32)
            const expected=shape.getImageData(0,0,32,32).data
            const actual=new Uint8ClampedArray(f.strip.palette.Seed.buffer)
            let peak=0
            for(let i=0;i<32*32;i++){
              if(Math.hypot(i%32-15.5,(i>>5)-15.5)>14)continue
              for(let j=4*i;j<4*i+4;j++)peak=Math.max(peak,Math.abs(actual[j]-expected[j]))
            }
            return peak
          }
          const observe=(angle,shade)=>{
            document.documentElement.style.setProperty('--catalyst',shade)
            m.orbit.yaw=angle
            m.orbit.pitch=0
            m.orbit.paint()
            const center=(new DOMPoint(0,0)).matrixTransform(world.getScreenCTM())
            const x=Math.round(m.x*devicePixelRatio),y=f.strip.image.height
            const sample=v=>Array.from(c.getImageData(x,v,1,1).data)
            return {pick:m.pick({clientX:center.x,clientY:center.y}).id,
                    top:sample(y-1),bottom:sample(y),rows:spaceDust.height,
                    seam:y,total:f.visible.length,pixels:f.strip.owner.length,error:oracle()}
          }
          const reports=[]
          for(const ratio of [1,1.5,2]){
            Object.defineProperty(window,'devicePixelRatio',{configurable:true,value:ratio})
            m.orbit.paint()
            m.y=f.strip.image.height/ratio
            m.x=Math.round(m.x*ratio)/ratio
            reports.push([observe(0,'#eece40'),observe(0,'#6812a7'),
                          observe(Math.PI,'#eece40'),observe(Math.PI,'#6812a7')])
          }
          delete window.devicePixelRatio
          document.documentElement.style.removeProperty('--catalyst')
          peel.value=100
          peel.dispatchEvent(new Event('input'))
          return {reports,count:f.visible.length,released:f.strip===null}
        }""")
        self.assertEqual(result['count'], 0)
        self.assertTrue(result['released'])
        print('Peak shade delta', max(r['error'] for rows in result['reports'] for r in rows))
        for rows in result['reports']:
            self.assertEqual([r['pick'] for r in rows], ['n00001', 'n00001', 'n00002', 'n00002'])
            for r in rows:
                self.assertLess(r['seam'], r['rows'])
                self.assertLessEqual(r['error'], 10)
                self.assertLessEqual(r['pixels'], 1048576)
                self.assertEqual(r['total'], len(nodes))
            for side in ['top', 'bottom']:
                self.assertEqual(rows[0][side], rows[1][side])
                self.assertNotEqual(rows[2][side], rows[3][side])
        self.assertEqual(before, self.db.read_bytes())

    def test_limit_boundary(self):
        # A compressed grid stays within the central patch at the zoom stop.
        # Four records per patch would all reveal together on a hard switch.
        from regions_stress import row
        from core.document import blank, encoded

        rows = []
        for i in range(16):
            for j in range(16):
                for dx in [-1, 1]:
                    for dy in [-1, 1]:
                        rows.append(row(len(rows), point=[
                            (i-7.5)*.0028+dx*.0009, (j-7.5)*.0028+dy*.0009, 0]))
        doc = blank('Limit')
        doc.update(revisions=rows, heads={r['id']: 1 for r in rows})
        self.db = self.folder / 'limit.json'
        self.db.write_bytes(encoded(doc))
        self.start(1480, 950)
        expect(self.find('#fieldReadout')).to_be_visible()
        trace = self.p.evaluate("""async()=>{
          const {Field}=await import('/field.js')
          let f
          const old=Field.prototype.paint
          Field.prototype.paint=function(...args){f=this;return old.apply(this,args)}
          peel.dispatchEvent(new Event('input'))
          const m=f.app.mesh
          m.orbit.yaw=m.orbit.pitch=0
          f.app.settings.detail='always'
          f.app.settings.excerpts=false
          const steps=Array.from({length:36},(_,i)=>12+i)
          return [...steps,47.999999,48,47.999999].map(scale=>{
            m.scale=scale
            m.orbit.paint()
            let groups=0,resident=0,total=0
            for(const p of f.visible){
              if(p.count){groups++;total+=p.count}
              else{resident++;total++}
            }
            const ids=()=>f.visible.filter(p=>!p.count).map(p=>p.id).join(',')
            if(scale===40){
              const old=ids()
              m.x++
              m.orbit.paint()
              if(ids()!==old)throw Error('Pan changed resident set')
              m.x--
            }
            return {scale,resident,groups,total}
          })
        }""")
        singles = [t['resident'] for t in trace]
        print("Zoom limit singles", singles)
        self.assertTrue(all(t['total'] == len(rows) for t in trace))
        self.assertEqual(singles[-2], len(rows))
        # Moving all the reveals to a single earlier threshold also fails.
        self.assertEqual(singles, sorted(singles))
        self.assertGreaterEqual(len(set(singles)), 5)
        self.assertLess(max(b - a for a, b in zip(singles, singles[1:])), len(rows) // 4)
        for k in ('groups', 'resident'):
            self.assertEqual(trace[-2][k], trace[-3][k])
            self.assertEqual(trace[-3][k], trace[-1][k])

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
