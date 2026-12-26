"""From a built checkout run python3 /path/to/reader.py -v with playwright installed.
Live CLI and browser fixture inherited from test/regions_browser.py. No source patches.
Diagnostics print observed behavior. Assertions are for state checks and claimed invariants.
"""
import sys, unittest, json
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'test'))
import regions_browser as rb
from playwright.sync_api import expect
record=rb.record
class Reader(rb.Levels):
    def test_identity(self):
        segments=list('ABCDEFGHI')
        self.setup_data([record('nested',segments),record('sibling',[' › '.join(segments)]),
                         record('anchored',[],body='long excerpt '*100)])
        root=self.begin(width=320,height=600)
        p=self.p
        labels=self.find('#items button').evaluate_all('bs=>bs.map(b=>b.title)')
        print('Distinct route keys',len({g['key'] for g in root['groups']}),'row labels',labels)
        for i in (0,1):
            self.find('#items button').nth(i).click()
            expect(self.find('#depth')).to_have_text("Level 1")
            print('choice',i,self.find('#title').get_attribute('title'),self.find('#items .sub').inner_text())
            self.click('#up')
            expect(self.find('#depth')).to_have_text("Level 0")
        self.find('#items button').nth(2).click()
        expect(self.find('#read')).to_be_visible()
        for w,h in [(320,600),(390,640),(740,667),(1440,900)]:
            p.set_viewport_size(dict(width=w,height=h))
            self.observe()
            print('size',w,h,'aside header/reader/list/button heights',p.evaluate("""()=>['aside .indexHead','#read','#items','#items button'].map(s=>document.querySelector(s).clientHeight)"""))
        p.set_viewport_size(dict(width=320,height=600))
        self.click('#close')
        self.find('#items button').nth(2).click()
        expect(self.find('#read')).to_be_visible()
        p.keyboard.press('Tab')
        print('tabbed to',p.evaluate('document.activeElement.title'),'can see middle of focus target',p.evaluate('''()=>{
          const e=document.activeElement, b=e.getBoundingClientRect()
          return e.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2))
        }'''))
    def test_keyboard(self):
        self.setup_data([record('child',['Layer','Interior']),record('pole',['Layer'])])
        self.begin()
        p=self.p
        focus=lambda:p.evaluate("document.activeElement.tagName+'#'+document.activeElement.id+' '+document.activeElement.title")
        self.find('#items button').first.press('Enter')
        expect(self.find('#depth')).to_have_text('Level 1')
        print('After Enter on root row',focus())
        p.keyboard.press("ArrowRight")
        p.keyboard.press("Enter")
        self.observe()
        print('After Right Enter',focus(),self.find('#depth').text_content())
        if self.find('#depth').text_content()=='Level 1':
            p.keyboard.press('Tab')
            print('Tab from here',focus())
    def test_ancestor(self):
        self.setup_data([record('n'+str(i),list('abcdefgh')[:i]) for i in range(9)])
        self.begin()
        for i in range(8):
            self.find('#items button').first.click()
            expect(self.find('#depth')).to_have_text('Level '+str(i+1))
        self.click('#link')
        url=self.find('#address').input_value()
        self.p.goto(url)
        expect(self.find('#depth')).to_have_text('Level 8')
        self.click('#depth')
        self.find('#ancestors').select_option(index=3)
        self.find('#ancestors').press('Enter')
        expect(self.find('#depth')).to_have_text('Level 3')
        self.p.reload()
        self.p.wait_for_function("document.querySelector('#depth').textContent.startsWith('Level ')")
        print('After level 8 → jump to 3 → browser reload',self.find('#depth').text_content())
def load_tests(loader,tests,pattern):
    return unittest.TestSuite(Reader(name) for name in Reader.__dict__ if name.startswith("test_"))
if __name__=='__main__': unittest.main()
