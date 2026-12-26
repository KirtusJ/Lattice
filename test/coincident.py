"""A legal full-size graph in one location. Timings are observations only."""
import sys, time, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import browser
from playwright.sync_api import expect
from core.storage import Store
from audit.volume.limits import data
class Perf(browser.Browser):
    def test_collocated(self):
        self.db=self.db.with_suffix('.json')
        n=25000
        d=data(n,1)
        for r in d['revisions']:
            r['links']=[]
            r['components']=[dict(type='lattice/placement/v1',xyz=[0,0,0],featured=False)]
        Store(self.db).init(d)
        before=self.db.read_bytes()
        print('Synthetic positions',n,'bytes',len(before),flush=True)
        start=time.monotonic()
        self.start(width=1480,height=950)
        print('Ready',time.monotonic()-start,flush=True)
        info=self.find('#fieldReadout')
        print('First readout',info.inner_text(),'groups',info.get_attribute('data-groups'),'resident',info.get_attribute('data-resident'),flush=True)
        self.p.evaluate("""async()=>{
         const {Mesh}=await import('/mesh.js')
         const prior=Mesh.prototype.pick
         Mesh.prototype.pick=function(e){window.localMesh=this;return prior.apply(this,[e])}
        }""")
        self.p.mouse.move(600,420)
        stats=self.p.evaluate("""async()=>{
          const frame=()=>new Promise(r=>requestAnimationFrame(r))
          const elapsed={picks:[],turns:[],intervals:[]}
          let last=await frame()
          for(let i=0;i<15;i++){
            let start=performance.now()
            localMesh.pick({clientX:380,clientY:300})
            const picked=performance.now()
            canvas.dispatchEvent(new KeyboardEvent('keydown',{bubbles:true,key:'ArrowLeft',shiftKey:true}))
            const done=performance.now(),next=await frame()
            if(i>=3){elapsed.picks.push(picked-start);elapsed.turns.push(done-picked);elapsed.intervals.push(next-last)}
            last=next
          }
          return elapsed
        }""")
        import statistics
        print('n, median, max',[(k,len(v),statistics.median(v),max(v)) for k,v in stats.items()],flush=True)
        expect(info).to_have_attribute('data-groups','1')
        expect(info).to_have_attribute('data-resident','1')
        self.find('#canvas').press('g')
        expect(self.find('#nearCount')).to_contain_text('1–30 of 25000')
        self.find('#nearQuery').fill(d['revisions'][-1]['id'])
        self.click('#nearRows .option')
        self.panel(d['revisions'][-1]['title'],1)
        print('Last readout',info.inner_text(),flush=True)
        self.assertEqual(self.db.read_bytes(),before)
def load_tests(loader,tests,pattern):return unittest.TestSuite([Perf('test_collocated')])
if __name__=='__main__':unittest.main()
