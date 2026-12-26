"""Probe paint vs pick ordering for two points projecting to one center."""
from pathlib import Path
import json,sys,unittest
sys.path.insert(0,str(Path('test').resolve()))
import browser
from playwright.sync_api import expect
class Depth(browser.Browser):
 def test_depth(self):
  self.cli('init')
  changes=[]
  for name,role,point in [('anchor','Active',[-.8,.5,0]),('near','Seed',[0,0,.9]),('far','Catalyst',[0,0,-.9])]:
   changes.append(dict(op='create',id=name,title=name,role=role,components=[dict(type='lattice/placement/v1',xyz=point,featured=False)]))
  self.cli('apply','-',data=json.dumps(dict(expected=0,changes=changes)).encode())
  self.start(1480,950)
  self.click('#fullField')
  expect(self.find('#fieldReadout')).to_be_visible()
  out=self.p.evaluate("""async()=>{
    const {Field}=await import('/field.js')
    const old=Field.prototype.paint
    let f
    Field.prototype.paint=function(...a){f=this;return old.apply(this,a)}
    peel.dispatchEvent(new Event('input'))
    const m=f.app.mesh
    m.app.key='anchor'
    m.orbit.yaw=m.orbit.pitch=0
    const ctx=spaceDust.getContext('2d'),log=[]
    const orig=ctx.fill.bind(ctx)
    ctx.fill=(...a)=>{log.push([ctx.fillStyle,ctx.globalAlpha]);orig(...a)}
    m.orbit.paint()
    ctx.fill=orig
    const q=new DOMPoint(0,0).matrixTransform(world.getScreenCTM())
    return {picked:m.pick({clientX:q.x,clientY:q.y})?.id,points:f.visible.map(n=>[n.id,n.x,n.y,n.d,n.node.role]),log:log.slice(-12),center:Array.from(ctx.getImageData(Math.round(m.x),Math.round(m.y),1,1).data),roles:['seed','active','catalyst'].map(k=>getComputedStyle(document.documentElement).getPropertyValue('--'+k))}
  }""")
  print(json.dumps(out))
def load_tests(loader,tests,pattern):return unittest.TestSuite([Depth('test_depth')])
if __name__=='__main__':unittest.main()
