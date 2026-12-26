"""Run from built root with python3 /path/to/pop.py -v"""
import json, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path('test').resolve()))
import browser
from playwright.sync_api import expect
SCRIPT="""async()=>{
 await document.fonts.ready
 const {Field}=await import('/field.js')
 const old=Field.prototype.paint
 let f
 Field.prototype.paint=function(...a){f=this;return old.apply(this,a)}
 peel.dispatchEvent(new Event('input'))
 const m=f.app.mesh
 const ctx=spaceDust.getContext('2d')
 let log
 const orig=ctx.strokeText.bind(ctx)
 ctx.strokeText=(t,x,y,...others)=>{log[t]=[x+m.x,y+m.y];orig(t,x,y,...others)}
 m.app.settings.excerpts=false
 const cx=m.x,cy=m.y
 const frames=[]
 const shot=(k,x=0)=>{
  m.x=cx+x;m.y=cy;m.scale=k;log={}
  m.orbit.paint()
  return {log, visible:f.visible.length,groups:f.visible.filter(n=>n.count).length}
 }
 function diff(a,b){
  const gone=Object.keys(a.log).filter(t=>!b.log[t])
  const jumps=Object.keys(a.log).filter(t=>b.log[t]&&Math.hypot(a.log[t][0]-b.log[t][0],a.log[t][1]-b.log[t][1])>10)
  const added=Object.keys(b.log).filter(t=>!a.log[t])
  return {gone,added,jumps,before:Object.keys(a.log).length,after:Object.keys(b.log).length,groupChange:b.groups-a.groups,visibleChange:b.visible-a.visible}
 }
 for(const k of [1,1.8,3]){
  const left=shot(k-1e-6), right=shot(k+1e-6)
  const stationary=diff(right,shot(k+1e-6))
  const pan=[]
  let prev=shot(k)
  for(let i=1;i<=100;i++){
   let next=shot(k,i)
   pan.push(diff(prev,next));prev=next
  }
  frames.push({k,stationary,zoom:diff(left,right),pan:[pan.filter(d=>d.gone.length+d.added.length>0).length,pan.filter(d=>d.jumps.length>0).length,Math.max(...pan.map(d=>d.gone.length+d.added.length)),Math.max(...pan.map(d=>Math.abs(d.visibleChange)))]})
 }
 ctx.strokeText=orig
 return frames
}"""
class Pan(browser.Browser):
 def test_pop(self):
  for name in ('strata','archipelago'):
   self.db=self.folder/(name+'.json')
   self.cli('init','--sample',name)
   self.start(1480,950)
   if not self.find('#fieldReadout').is_visible():self.click('#fullField')
   expect(self.find('#fieldReadout')).to_be_visible()
   print(json.dumps({name:self.p.evaluate(SCRIPT)}))
   self.p.close()
def load_tests(loader,tests,pattern):return unittest.TestSuite([Pan('test_pop')])
if __name__=='__main__':unittest.main()
