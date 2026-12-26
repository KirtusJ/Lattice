"""Rapid direction changes and a world-time interval with a long empty gap."""
from pathlib import Path
import json,sys,unittest
sys.path.insert(0,str(Path('test').resolve()))
import browser
from playwright.sync_api import expect
class Seek(browser.Browser):
 def test_seek(self):
  self.cli('init')
  rows=[dict(op='create',id='g'+str(i),title='G'+str(i),components=[dict(type='lattice/time/v1',start=s,end=e)]) for i,(s,e) in enumerate([(-1000,-1000),(-10,0),(0,0),(1000,1000)])]
  self.cli('apply','-',data=json.dumps(dict(expected=0,changes=rows)).encode())
  saved=self.raw('export')
  self.start(1480,950)
  self.click('#exploreTime')
  expect(self.find('#reelBody')).to_have_attribute('aria-busy','false')
  for target,k in enumerate([-1000,-999,-10,0,1,1000]):
   self.find('#frame').evaluate("""(el,t)=>{
     for(let i=0;i<60;i++){el.value=(i+t+1)%6;el.dispatchEvent(new Event('input'))}
   }""",target)
   expect(self.find('#reelBody')).to_have_attribute('aria-busy','false')
   label='World tick '+str(k)
   expect(self.find('#frameName')).to_have_text(label)
   expect(self.find('#frame')).to_have_attribute('aria-valuetext',label)
   expected=sum(r['components'][0]['start']<=k<=r['components'][0]['end'] for r in rows)
   print(k,expected,self.find('#frameCount').text_content())
   expect(self.find('#frameCount')).to_contain_text(str(expected)+' records')
  self.assertEqual(saved,self.raw('export'))
def load_tests(loader,tests,pattern):return unittest.TestSuite([Seek('test_seek')])
if __name__=='__main__':unittest.main()
