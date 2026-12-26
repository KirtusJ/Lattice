"""Probe clipping and overlap in the two graph toolbars and time controls."""
import sys
from argparse import ArgumentParser
from pathlib import Path
import unittest
from playwright.sync_api import expect

sys.path.insert(0,str(Path.cwd() / "test"))
from browser import Browser

# Phone, 400% equivalent, short landscape, narrow desktop and breakpoints.
SIZES = [(320,568),(320,256),(320,300),(375,256),(431,256),(610,256),(611,256),(731,256),(1024,256),(360,640),(375,667),(390,844),(400,700),(568,320),(640,360),
         (730,375),(731,375),(768,1024),(800,768),(801,768),(1024,768),(1060,768),(1061,768),
         (1280,720),(1440,900)]
LAYOUT = """selector => Array.from(document.querySelectorAll(selector)).flatMap(e=>{
    const r=e.getBoundingClientRect(),id=e.id||e.getAttribute("aria-label")||e.textContent.trim()
    if(!r.width||!r.height||getComputedStyle(e).visibility==='hidden')return []
    const errors=[]
    if (r.left<-.5||r.right>innerWidth+.5||r.top<-.5||r.bottom>innerHeight+.5) errors.push('outside')
    if (r.width<23.99||r.height<23.99) errors.push('under 24px')
    const hit=document.elementFromPoint((r.left+r.right)/2, (r.top+r.bottom)/2)
    if(!e.contains(hit))errors.push('center behind '+(hit?.id||hit?.nodeName))
    return errors.length?[[id,errors.join(','),[r.x,r.y,r.width,r.height].map(Math.round)]]:[]
})"""

# Stress the available space with plausible long text, without a 25k-node fixture.
# This checks physical placement only. No claim about the counts is made.
READOUT = """()=>{
    const $=s=>document.getElementById(s)
    const f=$('fieldReadout'), before=f.textContent, hidden=f.hidden
    try{
        f.hidden=false
        f.textContent="24193 / 25000 points in view · Sampled links · 502 groups · 15000 singles · Selection peeled"
        const r=f.getBoundingClientRect(), frame=$('map').getBoundingClientRect()
        const errors=[]
        if(r.left<frame.left||r.top<frame.top||r.right>frame.right||r.bottom>frame.bottom)
            errors.push('outside')
        if(f.scrollHeight>f.clientHeight||f.scrollWidth>f.clientWidth) errors.push('overflow')
        for(const id of ['orientation','cameraTools','lens','toggleDetails','fullField','projection']){
            const k=$(id)
            if(!k||!k.offsetWidth) continue
            const b=k.getBoundingClientRect()
            if(r.left<b.right&&r.right>b.left&&r.top<b.bottom&&r.bottom>b.top)errors.push(id)
        }
        return errors.length?[errors, [r.width,r.height,frame.width,frame.height].map(Math.round)]:[]
    }finally{ f.hidden=hidden;f.textContent=before }
}"""

# The depth controls must scroll within the graph, even with three long axis names.
CAMERA = """()=>{
    const $=s=>document.getElementById(s)
    const box=$('adjust'), legend=$('axisLegend'), before=legend?.textContent, hidden=box.hidden
    const item=legend||document.createElement('span')
    try{
        box.hidden=false
        if(!legend)box.append(item)
        item.textContent=[...'XYZ'].map(x=>x+' · '+x.repeat(32)).join(' / ')
        const r=box.getBoundingClientRect(), frame=$('map').getBoundingClientRect()
        const errors=[]
        if(r.left<frame.left||r.top<frame.top||r.right>frame.right||r.bottom>frame.bottom)
            errors.push('outside')
        if(box.scrollWidth>box.clientWidth+1) errors.push('overflow')
        if(box.clientHeight<55) errors.push('short')
        const hit=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2)
        if(!box.contains(hit)) errors.push('behind '+(hit?.id||hit?.nodeName))
        return errors.length?[errors,[r.x,r.y,r.width,r.height,frame.width,frame.height].map(Math.round)]:[]
    }finally{box.hidden=hidden;if(legend)legend.textContent=before;else item.remove()}
}"""


class Bars(Browser):
    def test_toolbar(self):
        self.cli('init','--sample','nine-knocks')
        self.start(320,568)
        for w,h in SIZES:
            with self.subTest(width=w,height=h):
                self.p.set_viewport_size({'width':w,'height':h})
                # Match cold start. A floating inspector intentionally covers the graph below 801 px.
                self.p.reload()
                self.ready()
                expect(self.find('#fullField')).to_be_visible()
                self.p.evaluate('document.fonts.ready')
                self.assertEqual(self.p.evaluate(LAYOUT,'header button,.stage-head button,#map button,#exploreTime'),[])
                self.assertEqual(self.p.evaluate(READOUT),[])
                self.assertEqual(self.p.evaluate(CAMERA),[])
        self.p.set_viewport_size(dict(width=1440,height=900))
        self.click('#exploreTime')
        self.click('[data-axis=tick]')
        expect(self.find('#worldTick')).to_be_visible()
        expect(self.find('#reelBody')).to_have_attribute('aria-busy','false')
        for w,h in SIZES:
            with self.subTest(time_width=w,time_height=h):
                self.p.set_viewport_size({'width':w,'height':h})
                if shots:
                    self.p.screenshot(path=shots/f'world-{w}-{h}.png',animations='disabled')
                self.assertEqual(self.p.evaluate(LAYOUT,
                    '.timeHead button,#timeRoom #map button,#toggleDetails,#transport button,#transport input'),[])
                self.assertEqual(self.p.evaluate(READOUT),[])
                self.assertEqual(self.p.evaluate(CAMERA),[])


if __name__=='__main__':
    args=ArgumentParser()
    args.add_argument('--shots',type=Path)
    shots=args.parse_args().shots
    if shots:
        shots.mkdir()
    suite=unittest.TestSuite([Bars('test_toolbar')])
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
