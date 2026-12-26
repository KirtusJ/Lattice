"""Check event cancellation and graph scale independently of OS defaults."""
from pathlib import Path
import json,sys,unittest
sys.path.insert(0,str(Path('test').resolve()))
import browser
from playwright.sync_api import expect
SCRIPT="""el=>{
 const scale=()=>document.querySelector('#scale,#zoom')?.textContent
 const result={}
 function perform(name,ev){
  const before=scale()
  el.dispatchEvent(ev)
  result[name]={prevented:ev.defaultPrevented,before,after:scale()}
 }
 for(let mod of ['ctrlKey','metaKey','plain']){
  const common={bubbles:true,cancelable:true,[mod]:true}
  perform(mod+' wheel',new WheelEvent('wheel',{...common,deltaY:-120}))
  perform(mod+' =',new KeyboardEvent('keydown',{...common,key:'='}))
  perform(mod+' 0',new KeyboardEvent('keydown',{...common,key:'0'}))
 }
 return result
}"""
class Input(browser.Browser):
 def test_modifiers(self):
  self.cli('init','--sample','strata')
  original=self.raw('export')
  self.start(1480,950)
  expect(self.find('#fieldReadout')).to_be_visible()
  print('mesh',json.dumps(self.find('#canvas').evaluate(SCRIPT)))
  self.click('#exploreTime')
  expect(self.find('#frame')).to_be_enabled()
  print('time',json.dumps(self.find('#frame').evaluate(SCRIPT)))
  print('time-canvas',json.dumps(self.find('#canvas').evaluate(SCRIPT)))
  self.p.goto(self.p.url.split('?')[0].split('#')[0].rstrip('/')+'/regions')
  self.find('#items button').first.wait_for()
  print('regions',json.dumps(self.find('#graph').evaluate(SCRIPT)))
  self.assertEqual(original,self.raw('export'))
def load_tests(loader,tests,pattern):return unittest.TestSuite([Input('test_modifiers')])
if __name__=='__main__':unittest.main()
