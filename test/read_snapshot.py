"""A replacement with matching generation must never change an open packet."""
import json
import unittest
from playwright.sync_api import expect
import browser

class Reads(browser.Browser):
    def test_json(self):
        self.probe("json")

    def test_sqlite(self):
        self.probe("sqlite")

    def probe(self,suffix):
        self.db=self.folder/("original."+suffix)
        other=self.folder/("copy."+suffix)
        for db,title in [(self.db,"First"),(other,"Replacement")]:
            self.cli("init",db=db)
            self.cli("apply","-",db=db,data=json.dumps(dict(expected=0,changes=[
                dict(op="create",id="a",title=title,body=title)])).encode())
        replacement=self.raw("export",db=other)
        self.start()
        self.panel("First",1)
        # Get the live browser instance via an ordinary modal. Preserve all
        # request, rendering and response implementations.
        self.p.evaluate("""async()=>{
          const {Actions}=await import('/actions.js')
          const modal=Actions.prototype.modal
          Actions.prototype.modal=function(...args){
            window.reader=this.app
            Actions.prototype.modal=modal
            return modal.apply(this,args)
          }
        }""")
        self.act('settings')
        expect(self.find('#modal')).to_be_visible()
        run="""async()=>{
          const a=reader,q={query:'show',id:'a',version:1}
          const calls=[
            ()=>a.actions.packetText(),()=>a.raw({action:'query',request:q}),
            ()=>a.query('trace',{id:'a',version:1}),
            ()=>a.api({action:'rows',ids:['a']}),
            ()=>a.api({action:'comparison',id:'a',version:1,to:1,expected:1}),
            ()=>a.raw({action:'export'}),()=>a.raw({action:'command',text:'show a'}),
            ()=>a.api({action:'command',text:'show a'})]
          return Promise.all(calls.map(async call=>{
            try{await call();return 'ok'}catch(e){return e.message}
          }))
        }"""
        self.assertEqual(self.p.evaluate(run),['ok']*8)
        other.replace(self.db)
        answers=self.p.evaluate(run)
        self.assertTrue(all('Workspace changed' in m for m in answers),answers)
        self.assertEqual(self.raw('export'),replacement)

def load_tests(loader,tests,pattern):
    return unittest.TestSuite(Reads(n) for n in Reads.__dict__ if n.startswith('test_'))

if __name__=='__main__':
    unittest.main()
