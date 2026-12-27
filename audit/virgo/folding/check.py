"""Run from a built checkout. Fresh offline exports, public controls and canvas calls."""
from collections import Counter
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT), str(ROOT/'test')]
from browser import Browser
from core.atlas import offline, project
from test.test_atlas import model, pin, place

# Record disks separately from outlines, text and selection rings. The
# synthetic fixtures and the five M66 members have unknown radii.
TRACE = """() => {
  const c=CanvasRenderingContext2D.prototype
  window.disks=[]
  let arc
  for(const name of ['fillRect','beginPath','arc','fill','drawImage']){
    const call=c[name]
    c[name]=function(...a){
      if(this.canvas.id==='map'){
        if(name==='fillRect')disks.length=0
        if(name==='beginPath')arc=null
        if(name==='arc')arc=a.slice(0,3)
        if(name==='fill'&&arc)disks.push(arc)
        if(name==='drawImage')disks.push([a[1]+a[3]/2,a[2]+a[4]/2,a[3]*7/16])
      }
      return call.apply(this,a)
    }
  }
}"""
XS = dict(zip('ABCDE', [-13.5, -7, 0, 7, 13.5]))


def bench(mode='x', pair=False):
    def row(k, x, y, z, group=None):
        return pin(k, place(x, y, z, radius=None), title='Point '+k,
                   facts={'list': group} if group else {})
    five = [row(k, x if mode=='x' else 0, 0, x if mode=='z' else 0, 'Five')
            for k, x in XS.items()]
    if pair:
        five += [row('P', -6, -32, 0, 'Pair'), row('Q', 6, -32, 0, 'Pair'),
                 row('Free', 0, -32, 0)]
    return model(*five, row('U', 0, -182, 0), row('V', 0, 182, 0))


class Folding(Browser):
    def show(self, doc):
        path = self.folder/'fresh.html'
        path.write_bytes(offline(project(doc)))
        p = self.browser.new_page(viewport=dict(width=1240, height=875), reduced_motion='reduce')
        self.addCleanup(p.context.close)
        errors = []
        self.addCleanup(self.assertEqual, errors, [])
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.on('request', lambda r: errors.append(r.url) if r.url.startswith('http') else None)
        p.set_default_timeout(4000)
        p.add_init_script('('+TRACE+')()')
        p.goto(path.as_uri())
        p.evaluate('() => document.fonts.ready.then(()=>true)')
        p.click('#tune')
        p.check('#fold')
        p.click('#dismiss')
        p.click('#two')
        self.p = p
        self.read()

    def read(self):
        return self.p.evaluate("""async()=>{
          await new Promise(requestAnimationFrame)
          return {id:document.querySelector('#identity').textContent,
            status:document.querySelector('#status').textContent,
            width:document.querySelector('#rule').style.width,
            length:document.querySelector('#scaleText').textContent, disks}
        }""")

    def select(self, key, compare=False):
        self.p.click('#compare' if compare else '#find')
        self.p.fill('#query', key)
        self.p.press('#query', 'Enter')
        self.p.wait_for_selector('#box', state='hidden')
        self.p.focus('#map')

    def test_half_pixel(self):
        self.show(bench())
        # X-Y fit gives (875 - 92 - 183) * .91 / 364 = 1.5 px/m.
        # Five points span 27 m so the first frame lies at 40.5 px.
        before = self.read()
        self.assertEqual(len(before['disks']), 7)
        for _ in range(5):
            self.p.click('#plus')
            self.p.click('#minus')
            self.assertEqual(len(self.read()['disks']), 7)
        self.assertEqual(self.read()['status'], before['status'])

    def test_pan_and_reverse(self):
        self.show(bench())
        self.select('C')
        for off in [0, 1, -4, 8, -10]:
            for _ in range(abs(off)):
                self.p.keyboard.press('ArrowLeft' if off<0 else 'ArrowRight')
            for key, ids in [('-', 'AC'), ('+', 'ABCDE'), ('+', 'ABCDE'), ('-', 'ABCDE')]:
                self.p.keyboard.press(key)
                s = self.read()
                self.assertEqual(s['id'], 'C · v1')
                k = float(s['width'][:-2])/float(s['length'].split()[0])
                (cx, cy), = [(x,y) for x,y,r in s['disks'] if r==5.6]
                # Each expected X position must occur exactly once. An
                # extra copy at another member's position fails this check.
                observed = sorted(round((x-cx)/k, 3) for x,y,r in s['disks'] if abs(y-cy)<.1)
                self.assertEqual(observed, [XS[i] for i in ids])
        self.select('D', compare=True)
        self.p.click('#overview')
        self.p.click('#minus')
        self.assertEqual(len(self.read()['disks']), 5)  # A, C, D and two controls
        self.assertIn('7 m', self.p.inner_text('#distance'))

    def test_visit_survives_pan(self):
        self.show(bench('coincident'))
        self.p.click('#visit')
        self.p.focus('#map')
        for key in ['ArrowLeft', '-', '+', 'ArrowRight']:
            self.p.keyboard.press(key)
            self.assertEqual(len(self.read()['disks']), 7)
        self.p.click('#overview')
        self.assertEqual(len(self.read()['disks']), 3)
        self.p.click('#visit')
        self.select('U')
        self.assertIn('folded group', self.read()['status'])

    def test_unlisted(self):
        self.show(bench())
        self.select('U')
        self.assertIn('No group listed', self.read()['id'])
        self.assertTrue(self.p.locator('#area').is_hidden())

    def test_depth(self):
        self.show(bench('z'))
        # Five projected centres coincide in XY. Z still sets the split.
        self.p.click('#minus')
        self.assertEqual(len(self.read()['disks']), 3)
        self.p.click('#plus')
        s = self.read()
        self.assertEqual(Counter((x,y) for x,y,r in s['disks']).most_common(1)[0][1], 5)
        self.p.uncheck('#markers')
        s = self.read()
        self.assertEqual(s['disks'], [])
        self.assertIn('7 / 7 centres', s['status'])

    def test_spatial_pair(self):
        self.show(bench(pair=True))
        self.select('C')
        self.p.click('#three')
        self.p.focus('#map')
        # 3D uses the same scale because the preceding Find cleared Overview.
        # Keep rotating and panning while crossing the boundary. The two-item
        # Pair and the record between its members must always stay separate.
        for turn in range(5):
            self.p.keyboard.press('Shift+ArrowRight')
            self.p.keyboard.press('ArrowRight')
            for key, total in [('-', 7), ('+', 10)]:
                self.p.keyboard.press(key)
                s = self.read()
                self.assertEqual(s['id'], 'C · v1')
                self.assertEqual(len(s['disks']), total)
                (cx,cy), = [(x,y) for x,y,r in s['disks'] if r==5.6]
                yaw = .53-(turn+1)*math.pi/12
                k = 1.2 if key=='-' else 1.5
                for x in [-6, 0, 6]:
                    u = cx+k*(x*math.cos(yaw)-32*math.sin(yaw))
                    v = cy+k*math.sin(.53)*(x*math.sin(yaw)+32*math.cos(yaw))
                    self.assertEqual(sum(math.hypot(a-u,b-v)<.001 for a,b,r in s['disks']), 1)

    def test_virgo(self):
        doc = json.loads((ROOT/'examples/Virgo.json').read_bytes())
        points = project(doc)['points']
        names = Counter(p['info'].get('list') for p in points)
        self.assertEqual((names.pop(None), len(names), names['M66 group']), (460,354,5))
        members = {p['id']: p['xyz'] for p in points if p['info'].get('list')=='M66 group'}
        self.show(doc)
        self.assertIn('354 lists · 460 records without a list', self.p.text_content('#groupStats'))
        target = 'pgc_34612'
        self.select(target)
        # Use the displayed ruler and focus centre to predict each member
        # position. Neither list membership nor camera state comes from JS.
        x0, y0, _ = members[target]
        states = []
        for key in ('', *'-'*7, *'+'*7):
            if key:
                self.p.keyboard.press(key)
            s = self.read()
            self.assertEqual(s['id'], target+' · v1')
            k = float(s['width'][:-2])/float(s['length'].split()[0].replace(',',''))
            (cx,cy), = [(x,y) for x,y,r in s['disks'] if r==5.6]
            hits = Counter()
            for i,(x,y,z) in members.items():
                for u,v,r in s['disks']:
                    if math.hypot(u-cx-(x-x0)*k, v-cy+(y-y0)*k)<.01:
                        hits[i] += 1
            states.append(hits)
        self.assertEqual(states, states[::-1])
        self.assertEqual(states[0], Counter(members.keys()))
        self.assertEqual(states[7], Counter([target, 'pgc_34695']))
        print("M66 centre matches", [sum(h.values()) for h in states], flush=True)
        self.p.click('#isolate')
        box = self.p.locator('#map').bounding_box()
        picked = []
        for x,y,r in sorted(self.read()['disks']):
            self.p.mouse.click(box['x']+x, box['y']+y)
            picked.append(self.read()['id'].split(' · ')[0])
        self.assertEqual(picked, sorted(members, key=lambda i: members[i][0]))
        print("M66 clicked", picked, flush=True)

    def test_folded_edge(self):
        self.show(bench())
        self.p.focus('#map')
        self.p.keyboard.press('-')
        self.assertIn('3 / 7 individual centres in view · 1 folded group (4 hidden)',
                      self.read()['status'])
        # Place just E in bounds. Its group's first record A is offscreen.
        # Zoom and membership must stay fixed throughout this pan.
        for _ in range(26):
            self.p.keyboard.press('ArrowLeft')
        s = self.read()
        self.assertIn('0 / 7 individual centres in view · 1 folded group (1 hidden)', s['status'])
        self.assertFalse(any(x>=0 for x,y,r in s['disks']))
        self.p.keyboard.press('ArrowLeft')
        self.assertIn('0 / 7 centres in view · Locator minimum on', self.read()['status'])
        self.p.keyboard.press('ArrowRight')
        self.p.click('#tune')
        self.p.uncheck('#fold')
        self.p.click('#dismiss')
        s = self.read()
        self.assertIn('1 / 7 centres in view', s['status'])
        x, = [x for x,y,r in s['disks'] if x>=0]
        self.assertAlmostEqual(x, 2.2)


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(Folding(name) for name in Folding.__dict__ if name.startswith("test_"))


if __name__ == '__main__':
    unittest.main()
