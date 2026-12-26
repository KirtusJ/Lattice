"""Measure painted label/marker intersections on a small, tightly projected graph."""
import json
from math import sin,cos
import unittest
from playwright.sync_api import expect
import browser

# Use the browser's own font metrics, not the label planner or em estimates.
OBSERVE = """field=>{
  const canvas=document.querySelector('#canvas')
  const bounds=canvas.getBoundingClientRect()
  const ctx=spaceDust.getContext('2d')
  const point=(x,y,m)=>[m.a*x+m.c*y+m.e,m.d*y+m.b*x+m.f]
  const rows=[],spots=[]
  if(field){
    const old=ctx.fillText,dpr=Math.min(devicePixelRatio,2)
    ctx.fillText=function(s,x,y,...args){
      const m=this.getTransform(),t=this.measureText(s),[a,b]=point(x,y,m)
      rows.push([a/dpr-t.actualBoundingBoxLeft,b/dpr-t.actualBoundingBoxAscent,
         a/dpr+t.actualBoundingBoxRight,b/dpr+t.actualBoundingBoxDescent,s])
      return old.call(this,s,x,y,...args)
    }
    const arc=ctx.arc;let arcs=0
    ctx.arc=function(x,y,r,...args){
      const m=this.getTransform(),[u,v]=point(x,y,m)
      // The first eight arcs are rotating cube corners, each of radius 2.1 times perspective magnification.
      if(++arcs>8)spots.push([u/dpr,v/dpr,r])
      return arc.call(this,x,y,r,...args)
    }
    peel.dispatchEvent(new Event('input'))
    ctx.fillText=old;ctx.arc=arc; if(spots.length<18)throw Error("missing markers")
  }else{
    for(const el of document.querySelectorAll('.vertex text')){
      const b=el.getBoundingClientRect()
      if(b.width)rows.push([b.left-bounds.left,b.top-bounds.top,b.right-bounds.left,b.bottom-bounds.top,el.textContent])
    }
    for(const el of document.querySelectorAll('.vertex .outline')){
      const b=el.getBoundingClientRect()
      if(b.width)spots.push([b.left+b.width/2-bounds.left,b.top+b.height/2-bounds.top,b.width/2])
    }
  }
  let pairs=0,markers=0
  for(const [i,[l,t,r,b]] of rows.entries()){
    for(const [x,y,u,v] of rows.slice(i+1))if(x<r&&y<b&&l<u&&t<v)pairs++
    for(const [x,y,s] of spots){
      if(Math.hypot(Math.max(l-x,x-r,0),Math.max(t-y,y-b,0))<s-.01)markers++
    }
  }
  return [rows.length,pairs,markers,rows.map(r=>r[4])]
}"""


class Screen(browser.Browser):
    def test_tight_layout(self):
        self.cli('init')
        changes=[]
        for i in range(18):
            point=[round(cos(2.4*i)*.47,4),round(sin(1.9*i)*.62,4),round(sin(i*3.7)*.56,4)]
            changes.append(dict(op='create',id=f'a{i:02}',title=f'Finding {i:02} · clock offset',
                     components=[dict(type='lattice/placement/v1',xyz=point,featured=i==17)],
                     links=[dict(to='a00')] if i else []))
        self.cli('apply','-',data=json.dumps(dict(expected=0,changes=changes)).encode())
        before=self.raw('export')
        self.start()
        self.p.evaluate('document.fonts.ready')
        for field in [False,True]:
            if field:
                self.click('#fullField')
                expect(self.find('#fieldReadout')).to_contain_text('18 / 18')
            for _ in range(10):
                self.find('#canvas').press('-')
            expect(self.find('#scale')).to_have_text('16%')
            for scale in ['minimum','fitted']:
                with self.subTest(field=field,scale=scale):
                    if scale=='fitted':
                        self.click('#scale')
                    results=[]
                    for _ in range(16):
                        data=self.p.evaluate(OBSERVE,field)
                        results.append(data)
                        self.find('#canvas').press('Shift+ArrowLeft')
                    print('Canvas' if field else 'SVG',scale,
                          'labels, adjacent caption pairs, marker intersections',
                          [sum(d[i] for d in results) for i in range(3)],flush=True)
                    for n,pairs,markers,titles in results:
                        self.assertIn('Finding 00', ' '.join(titles))
                        if scale=='minimum':self.assertLess(n,9)
                        self.assertEqual((pairs,markers),(0,0),titles)
        self.assertEqual(before,self.raw('export'))


def load_tests(loader,tests,pattern):
    return unittest.TestSuite([Screen('test_tight_layout')])


if __name__=='__main__':
    unittest.main()
