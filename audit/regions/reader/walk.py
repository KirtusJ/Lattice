"""Run python3 /path/to/walk.py -v in a built checkout with Playwright Chromium.
Uses the checkout's browser launch and CLI adapter, then checks real frames and pointer events.
"""
from pathlib import Path
import sys,unittest,json
sys.path.insert(0,str(Path.cwd()/'test'))
import regions_browser as rb
from playwright.sync_api import expect
OBS="""()=>{
  const c=graph.getContext('2d')
  let sides=0
  const add=kind=>{
    const m=c.getTransform()
    window.ops[kind].push([m.e/m.a,m.f/m.d])
  }
  for (const k of ['beginPath','clearRect','lineTo','closePath','arc','quadraticCurveTo','fillText']){
    const original=c[k]
    c[k]=function(...a){
      if(k==='clearRect')window.ops={groups:[],leaves:[],links:0,text:[]}
      if(k==='beginPath')sides=0
      if(k==='lineTo')sides++
      if(k==='closePath'&&sides===6)add('groups')
      if(k==='arc'&&a[0]===0&&a[1]===0)add('leaves')
      if(k==='quadraticCurveTo')window.ops.links++
      if(k==='fillText')window.ops.text.push(String(a[0]))
      return original.apply(this,a)
    }
  }
}"""
class Walk(rb.Levels):
    def test_walk(self):
        changes=[]
        for i in range(60):
            path=[f'Hub{i}'] if i<18 else ['Cluster'] if i<51 else ['Chain']*(i-51)
            row=rb.record(f'id{i:03}',path,title=f'Leaf{i:03}',
               links=[dict(to=f'id{j:03}') for j in range(i) if 18<=i<51])
            row['components'].append(dict(type='lattice/placement/v1',xyz=[0,0,0],featured=False))
            changes.append(row)
        self.setup_data(changes)
        before=self.raw('export')
        root=self.begin()
        p=self.p
        p.evaluate(OBS)
        self.click('#fit')
        stats=dict(frames=0,hits=0,links=0,returns=0)
        def click(selector):
            with p.expect_response('**/api') as res: selector.click()
            f=res.value.json()
            expect(self.find('#depth')).to_have_text('Level '+str(len(f['trail'])))
            return f
        def walk(frame):
            stats['frames']+=1
            self.assertEqual(frame['snapshot'],root['snapshot'])
            nodes=frame['nodes']
            items=frame['groups']+nodes
            ids={n['id'] for n in nodes}
            self.assertEqual(len(ids),len(nodes))
            self.assertFalse(seen&ids)
            seen.update(ids)
            links=sum(1 for r in changes if r['id'] in ids for e in r['links'] if e['to'] in ids)
            self.assertEqual(links,len(frame['edges']))
            self.assertEqual(self.find('#items .name').all_text_contents(),[x['title'] for x in items])
            p.mouse.move(2,2)
            self.observe()
            ops=p.evaluate('window.ops')
            self.assertEqual(len(ops['leaves']),len(nodes)*2)
            self.assertEqual(ops['links'],links)
            stats['links']+=ops['links']
            alltext=json.dumps(frame)+self.find("body").text_content()+json.dumps(ops['text'])
            for r in changes:
                if r['id'] not in ids:
                    self.assertNotIn(r['title'],alltext)
                    self.assertNotIn(r['id'],alltext)
            box=self.find('#graph').bounding_box()
            centers=set(map(tuple,ops['groups']+ops['leaves']))
            self.assertEqual(len(centers),len(items))
            hits=set()
            for x,y in centers:
                p.mouse.move(box['x']+x,box['y']+y)
                self.observe()
                hits.add(self.find('#hint').text_content().split(' · ')[0])
            self.assertEqual(hits,{item['title'] for item in items})
            stats['hits']+=len(hits)
            for i,g in enumerate(frame['groups']):
                child=click(self.find('#items button').nth(i))
                self.assertEqual(child['key'],g['key'])
                walk(child)
                self.assertEqual(click(self.find('#up')),frame)
                stats['returns']+=1
        for mode,width,height in [('d3',1440,900),('d2',320,600)]:
            p.set_viewport_size(dict(width=width,height=height))
            self.click('#'+mode)
            seen=set()
            walk(root)
            self.assertEqual(seen,{r['id'] for r in changes})
            self.click('#theme')
        self.assertEqual(before,self.raw('export'))
        print(stats)
def load_tests(loader,tests,pattern):return unittest.TestSuite([Walk('test_walk')])
if __name__=='__main__': unittest.main()
