"""On a built checkout run python3 /path/to/field.py -v. Optional LATTICE_CHROMIUM."""
import sys,json,unittest
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'test'))
import browser
from playwright.sync_api import expect
class Critic(browser.Browser):
    def test_near(self):
        self.cli('init')
        pts=[[0,0,0],[.001,0,0],[-.001,0,0],[0,.001,0],[0,-.001,0]]
        data=[dict(op='create',id='p'+str(i),title='Center' if not i else 'Quiet'+str(i),links=[] if not i else [{'to':'p0'}],
             components=[dict(type='lattice/placement/v1',xyz=point,featured=False)]) for i,point in enumerate(pts)]
        self.cli('apply','-',data=json.dumps(dict(expected=0,changes=data)).encode())
        self.start()
        self.act('settings')
        self.field('detail').select_option('always')
        self.submit()
        self.p.evaluate("""()=>{
            const c=spaceDust.getContext('2d')
            window.ops=[]
            for (const k of ['clearRect','beginPath','moveTo','lineTo','arc','fill','stroke','drawImage','fillText','fillRect']){
              const real=c[k]
              c[k]=function(...a){
                if (k==='clearRect')window.ops=[]
                window.ops.push([k,...(k==='drawImage'?a.slice(1):a),this.fillStyle,this.globalAlpha])
                return real.apply(this,a)
              }
            }
        }""")
        self.click('#fullField')
        info=self.find('#fieldReadout')
        expect(info).to_have_attribute('data-groups','1')
        expect(info).to_have_attribute('data-resident','1')
        ops=self.p.evaluate("window.ops")
        at=next(i for i,r in enumerate(ops) if r[0]=='drawImage')
        print('Field',info.text_content(),ops[at],ops[at+6:at+8])
        self.assertFalse(any('Quiet' in str(r) or (r[0]=='fillRect' and r[3]<5) for r in ops))
        diff=self.p.evaluate('''async()=>{
            const c=spaceDust.getContext('2d'), real=c.drawImage
            const snapshot=()=>c.getImageData(0,0,spaceDust.width,spaceDust.height).data
            const redraw=async()=>{document.getElementById('scale').click();await new Promise(requestAnimationFrame);return snapshot()}
            await document.fonts.ready
            const before=await redraw()
            let hits=0
            c.drawImage=()=>{hits++}
            const after=await redraw()
            c.drawImage=real
            await redraw()
            return [hits,after.reduce((s,v,i)=>s+(v!==before[i]),0)]
        }''')
        self.assertEqual(diff[0],1)
        print('Omitted tiles for comparison, changed RGBA channels',diff)
        x,y=self.find('#world').evaluate("e=>{const m=e.getScreenCTM();return [m.e,m.f]}")
        self.p.mouse.move(x,y)
        print('Center hover',self.find('#hint').text_content())
        self.p.keyboard.down('Shift');self.p.mouse.click(x,y);self.p.keyboard.up('Shift')
        expect(self.find('#nearCount')).to_contain_text('4 in group')
        self.assertEqual(sorted(self.find('#nearRows strong').all_text_contents()),['Quiet1','Quiet2','Quiet3','Quiet4'])
        print('Exact group retrieved via Shift-click',self.find('#nearRows strong').all_text_contents())
def load_tests(loader,tests,pattern):
    return unittest.TestSuite(Critic(name) for name in Critic.__dict__ if name.startswith("test_"))
if __name__=='__main__': unittest.main()
