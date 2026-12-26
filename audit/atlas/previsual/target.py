"""Run from built checkout to inspect focus cues after opening a record."""
from pathlib import Path
import json,sys,unittest
sys.path.insert(0,str(Path('test').resolve()))
import browser
from playwright.sync_api import expect
class Cues(browser.Browser):
 def test_target(self):
  self.db=self.folder/'coast.json'
  self.db.write_bytes(Path('examples/Coast.json').read_bytes())
  self.start(1480,950)
  self.p.goto(self.p.url.split('?')[0].split('#')[0].rstrip('/')+'/regions')
  self.find('#items button').first.wait_for()
  self.find('#items button').filter(has_text='Can we compare visits?').click()
  expect(self.find('#read')).to_be_visible()
  self.p.mouse.move(1,1)
  self.find('#graph').focus()
  def snapshot():
   return self.p.evaluate("""async()=>{
    await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)))
    const el=document.getElementById('graph')
    const hash=await crypto.subtle.digest('SHA-256',el.getContext('2d').getImageData(0,0,el.width,el.height).data)
    return {focus:document.activeElement.id,hint:document.getElementById('hint').textContent,hot:document.querySelector('.hot .name')?.textContent||'',pixelDigest:Array.from(new Uint8Array(hash)).map(x=>x.toString(16).padStart(2,'0')).join('')}
   }""")
  print('start',json.dumps(snapshot()))
  for idx in range(3):
   self.p.keyboard.press('ArrowRight')
   print('arrow',idx,json.dumps(snapshot()))
  self.p.keyboard.press('Enter')
  expect(self.find('#depth')).to_have_text('Level 1')
  print('entered',self.find('#title').text_content())
def load_tests(loader,tests,pattern):return unittest.TestSuite([Cues('test_target')])
if __name__=='__main__':unittest.main()
