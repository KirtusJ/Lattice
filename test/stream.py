"""Exercise the actual local server through the time slider.

Run python3 -B test/stream.py -v. For a comparison set LATTICE_STREAM_CONTROL=1
on a frozen pre-cache checkout, copying this file into its test directory.
Timings from the page end at the ready DOM, not a presented pixel.
"""
import json
import os
import unittest

from playwright.sync_api import expect

import browser


CONTROL = os.environ.get("LATTICE_STREAM_CONTROL") == "1"


class Stream(browser.Browser):
    @unittest.skipIf(CONTROL, "requires time instrumentation")
    def test_cold_field(self):
        span=dict(type='lattice/time/v1',start=0,end=30)
        self.begin([dict(op='create',id=f'r{i:02}',title=f'Marker {i:02}',components=[span]) for i in range(60)])
        state=self.p.evaluate("""async()=>{
          const room=streamRoom, old=window.fetch
          let count=0,release,signal
          const paused=new Promise(resolve=>release=resolve)
          window.fetch=async(url,options)=>{
            if(JSON.parse(options.body).action!=='field')return old(url,options)
            count++;signal=options.signal
            await paused
            return old(url,options)
          }
          room.app.field.enabled=true
          const calls=Array.from({length:20},(_,i)=>room.seek(i,false,true))
          const held=count
          release()
          await Promise.all(calls)
          return [held,count,signal===room.stream.scope.signal,room.result.tick,
                  room.app.mesh.points.size,room.app.field.active]
        }""")
        self.assertEqual(state,[1,1,True,19,60,True])
        expect(self.find('#frameName')).to_have_text('World tick 19')
        self.assertEqual(self.before,self.raw('export'))

    def begin(self, sample="archipelago"):
        if os.getenv("TIME_STORE") == "json":
            self.db = self.db.with_suffix(".json")
        if isinstance(sample, str):
            self.cli("init", "--sample", sample)
        else:
            self.cli("init")
            self.cli("apply", "-", data=json.dumps(dict(expected=0,changes=sample)).encode())
        self.before = self.raw("export")
        self.start()
        self.p.evaluate("""() => {
            window.requests = []
            const old = window.fetch
            window.fetch = function(url, options) {
                if(url === '/api') {
                    const p=JSON.parse(options.body)
                    requests.push([p.action,p.request])
                }
                return old.call(this,url,options)
            }
        }""")
        if not CONTROL:
            self.p.evaluate("""async()=>{
                const {TimeRoom}=await import('/time.js')
                const inspect=TimeRoom.prototype.inspect
                TimeRoom.prototype.inspect=function(...args){
                    window.streamRoom=this
                    window.readback=()=>({
                        frame:this.result,
                        frames:this.stream.frames.size,
                        units:this.stream.units,
                        details:this.stream.details.size,
                        pending:this.stream.slices.pending.size,
                    })
                    return inspect.apply(this,args)
                }
            }""")
        self.click("#exploreTime")
        expect(self.find("#reelBody")).to_have_attribute("aria-busy","false")
        expect(self.find("#frameText [data-open]")).to_be_visible()

    @unittest.skipIf(CONTROL, "requires time instrumentation")
    def test_layout_backpressure(self):
        span=dict(type='lattice/time/v1',start=0,end=1)
        self.begin([dict(op='create',id=f'r{i:02}',title=f'Marker {i:02}',components=[span]) for i in range(60)])
        state=self.p.evaluate("""async()=>{
          const old=window.fetch
          let count=0,active=0,max=0,release
          const paused=new Promise(resolve=>release=resolve)
          window.fetch=async(url,options)=>{
            if(JSON.parse(options.body).action!=='volume')return old(url,options)
            count++;active++;max=Math.max(max,active)
            await paused
            try{return await old(url,options)}
            finally{active--}
          }
          const calls=[]
          for(let i=40;i<60;i++)calls.push(streamRoom.select('r'+i))
          const held=count
          release()
          await Promise.all(calls)
          return [held,max,count,streamRoom.key,streamRoom.app.mesh.points.has('r59')]
        }""")
        self.assertEqual(state,[2,2,3,'r59',True])
        expect(self.find('#frameDetail h2')).to_have_text('Marker 59')
        self.assertEqual(self.before,self.raw("export"))

    def seek(self, ticks):
        # Measure a continuous sweep without Playwright sleeps between stops.
        return self.p.evaluate("""async ticks => {
            const marks=[], frame=document.getElementById('frame')
            for(const tick of ticks) {
                const start=performance.now(), index=requests.length
                const ready=new Promise(resolve=>{
                    const watch=new MutationObserver(()=>{
                        if(reelBody.getAttribute('aria-busy')==='false' &&
                           frameName.textContent==='World tick '+tick) {
                            watch.disconnect()
                            resolve()
                        }
                    })
                    watch.observe(document.getElementById('reelBody'),
                                  {attributes:true, attributeFilter:['aria-busy']})
                    setTimeout(()=>{watch.disconnect();resolve()},5000)
                })
                frame.value=tick-1
                frame.dispatchEvent(new Event('input'))
                await ready
                const elapsed=performance.now()-start
                if(frameName.textContent!=='World tick '+tick)throw Error('Wrong tick '+tick)
                marks.push({tick,ms:+elapsed.toFixed(2),label:frameCount.textContent,
                    reads:requests.slice(index).filter(([a,p])=>a==='query'&&p?.tick===tick).length})
            }
            return marks
        }""", ticks)

    def test_sweep(self):
        self.begin()
        first = self.seek([1,2,3,4,5,6,7,8])
        back = self.seek([7,6,5,4,3,2,1])
        print(json.dumps(dict(first=first, back=back)),flush=True)
        self.assertEqual([r["label"] for r in first[:-1]][::-1],[r["label"] for r in back])
        for row in first:
            doc=self.cli("slice","--tick",str(row["tick"]))
            n, m = len(doc['nodes']), len(doc['edges'])
            expected = f"{n} record{'' if n == 1 else 's'} · {m} link{'' if m == 1 else 's'}"
            self.assertEqual(row["label"], expected +
                             (f" · {doc['omitted']} outside" if doc["omitted"] else ""))
        self.assertEqual(self.before,self.raw("export"))
        if not CONTROL:
            self.assertFalse(any(r["reads"] for r in back))

    def test_burst(self):
        self.begin("nine-knocks")
        self.p.evaluate("""() => {
            window.requests.length=0
            const frame=document.getElementById('frame')
            for(let i=0;i<100;i++) {
                frame.value=i%5
                frame.dispatchEvent(new Event('input'))
            }
        }""")
        expect(self.find("#frameName")).to_have_text("World tick 5")
        expect(self.find("#frameText [data-open]")).to_be_visible()
        read=self.p.evaluate("() => requests.filter(([a,p])=>a==='query'&&p?.tick!=null)")
        print("Burst of 100", read, flush=True)
        self.assertLessEqual(len(read),1)
        self.assertEqual(self.before,self.raw("export"))


    def test_hold_out_of_order_and_cancel(self):
        self.begin("nine-knocks")
        # Hold actual completed server responses before the browser consumes
        # their payloads. Never substitute a simulated success result.
        self.p.evaluate("""() => {
            const fetchBefore=window.fetch
            window.release={}
            window.signals={}
            window.fetch=async(url,options)=>{
                const tick=JSON.parse(options.body).request?.tick
                const reply=await fetchBefore(url,options)
                if([2,3,4].includes(tick)) {
                    signals[tick]=options.signal
                    await new Promise(resolve=>release[tick]=resolve)
                }
                return reply
            }
        }""")
        for i in (2,3):
            self.click("#later")
            self.p.wait_for_function("i => !!release[i]",arg=i)
        self.click("#later")
        self.click("#later")
        expect(self.find("#frameName")).to_contain_text("still showing World tick 1")
        expect(self.find("#map")).to_be_visible()
        self.assertTrue(self.find("#map").evaluate("el=>el.inert"))
        self.assertTrue(self.find("#timePanel").evaluate("el=>el.inert"))
        expect(self.find("#rememberFrame")).to_be_disabled()
        self.assertEqual(self.p.evaluate("() => requests.filter(([a,p])=>p?.tick===4).length"),0)
        self.p.evaluate("release[2]()")
        expect(self.find("#frameName")).to_have_text("World tick 5")
        self.p.evaluate("release[3]()")
        expect(self.find("#frameName")).to_have_text("World tick 5")
        self.click("#earlier")
        self.p.wait_for_function("() => !!release[4]")
        self.click("#leaveTime")
        self.p.wait_for_function("() => signals[4].aborted")
        self.p.evaluate("release[4]()")
        expect(self.find("#exploreTime")).to_be_visible()
        self.click("#exploreTime")
        expect(self.find("#frameName")).to_have_text("World tick 1")
        self.assertEqual(self.before,self.raw("export"))

    def test_stalled_rapid_seek_waiters(self):
        self.begin("nine-knocks")
        self.p.evaluate("""() => {
            const fetchBefore=window.fetch
            window.release={}
            window.waiters=0
            const stream=streamRoom.stream
            const before=stream.read.bind(stream)
            stream.read=async(...args)=>{
                window.waiters++
                try{return await before(...args)}
                finally{window.waiters--}
            }
            window.fetch=async(url,opts)=>{
                const tick=JSON.parse(opts.body).request?.tick
                const r=await fetchBefore(url,opts)
                if([2,3].includes(tick))await new Promise(resolve=>release[tick]=resolve)
                return r
            }
        }""")
        for i in (2,3):
            self.click("#later")
            self.p.wait_for_function("i => !!release[i]",arg=i)
        self.p.evaluate("""async()=>{
            for(let i=0;i<128;i++)streamRoom.seek(1+i%4)
            await new Promise(resolve=>setTimeout(resolve,0))
        }""")
        self.assertEqual(self.p.evaluate("readback().pending"),2)
        self.assertEqual(self.p.evaluate("waiters"),1)
        self.assertEqual(self.p.evaluate("requests.filter(([a,p])=>p?.tick===4).length"),0)
        self.p.evaluate("release[2]()")
        expect(self.find("#frameName")).to_have_text("World tick 5")
        self.p.evaluate("release[3]()")
        self.p.wait_for_function("() => readback().pending===0&&waiters===0")
        self.assertEqual(self.p.evaluate("requests.filter(([a,p])=>p?.tick===4).length"),0)
        self.assertEqual(self.before,self.raw("export"))

    def test_stalled_inspector(self):
        self.begin([dict(op="create",id=f"r{i:02}",title=f"Card {i}",
                         components=[dict(type="lattice/time/v1",start=1,end=2)])
                    for i in range(16)])
        self.p.evaluate("""() => {
            const fetchBefore=window.fetch
            window.release={}
            window.details=[]
            window.fetch=async(url,opts)=>{
                const p=JSON.parse(opts.body)
                if(p.action==='timeDetail')details.push(p.id)
                const r=await fetchBefore(url,opts)
                if(p.action==='timeDetail'&&['r02','r03'].includes(p.id))
                    await new Promise(resolve=>release[p.id]=resolve)
                return r
            }
        }""")
        for key in ("r02","r03"):
            self.find("#reelList").select_option(key)
            self.p.wait_for_function("k => !!release[k]",arg=key)
        self.p.evaluate("""async()=>{
            for(let i=4;i<16;i++)await streamRoom.select('r'+String(i).padStart(2,'0'))
        }""")
        self.assertEqual(self.p.evaluate("window.details"),["r02","r03"])
        self.p.evaluate("release.r02()")
        expect(self.find("#frameText [data-open=r15]")).to_be_visible()
        self.p.evaluate("release.r03()")
        expect(self.find("#frameText [data-open=r15]")).to_be_visible()
        self.assertEqual(self.p.evaluate("window.details"),["r02","r03","r15"])
        self.assertEqual(self.before,self.raw("export"))

    def test_restore_fitted_camera(self):
        self.begin("nine-knocks")
        self.click("#leaveTime")
        expect(self.find(".vertex")).to_have_count(14)
        pose="""() => {
            const m=streamRoom.app.mesh,o=m.orbit
            return {home:o.home,framed:o.isFramed(),x:m.x,y:m.y,r:o.radius,
                    yaw:o.yaw,pitch:o.pitch,zoom:m.scale}
        }"""
        self.click("#orientation")
        self.click("[data-turn=up]")
        self.click("[data-turn=up]")
        self.click("[data-turn=right]")
        before=self.p.evaluate(pose)
        self.assertTrue(before["framed"])
        self.click("#exploreTime")
        expect(self.find("#frameName")).to_have_text("World tick 1")
        self.click("#cameraTools [data-a=plus]")
        expect(self.find("#scale")).to_have_text("125%")
        self.click("#leaveTime")
        expect(self.find(".vertex")).to_have_count(14)
        self.assertEqual(self.p.evaluate(pose),before)
        self.click("#orientation")
        self.click("[data-turn=left]")
        self.assertTrue(self.p.evaluate(pose)["framed"])
        self.assertEqual(self.before,self.raw("export"))

    def test_replaced_under_hot_selection(self):
        self.begin("nine-knocks")
        self.seek([2,3])
        replacement = self.db.with_name("replacement"+self.db.suffix)
        d=json.loads(self.before)
        d["name"]="Replacement data"
        d["revisions"][0]["body"]="Different at same generation"
        self.cli("import","-",data=json.dumps(d).encode(),db=replacement)
        os.replace(replacement,self.db)
        self.click("#earlier")
        expect(self.find("#frameName")).to_contain_text("Unavailable")
        expect(self.find("#rememberFrame")).to_be_disabled()
        expect(self.find("#frameDetail [data-open]")).to_have_count(0)
        self.click("#leaveTime")
        expect(self.find("#exploreTime")).to_be_visible()
        self.click("#exploreTime")
        expect(self.find("#timeTitle")).to_contain_text("Replacement data")
        expect(self.find("#frameName")).to_have_text("World tick 1")

    def replace_during_exact_open(self,stage):
        self.begin([
            dict(op="create",id="a",title="Initial",body="Original archive"),
            dict(op="revise",id="a",title="Current",body="Current selection"),
        ])
        self.click("#earlier")
        expect(self.find("#frameText [data-rev='1']")).to_be_visible()
        self.p.evaluate("""stage=>{
            streamRoom.app.settings.refresh=false
            const before=window.fetch
            window.wrong=[]
            new MutationObserver(()=>{
                if(document.querySelector('#panel')?.textContent.includes('Substituted'))
                    wrong.push(true)
            }).observe(document.getElementById('panel'),{childList:true,subtree:true})
            let hold=true
            window.fetch=async(url,opts)=>{
                const p=JSON.parse(opts.body)
                if(hold&&p.action===stage){
                    hold=false
                    if(stage==='generation'){
                        const reply=await before(url,opts)
                        await new Promise(resolve=>window.resumeOpen=resolve)
                        return reply
                    }
                    await new Promise(resolve=>window.resumeOpen=resolve)
                }
                return before(url,opts)
            }
        }""",stage)
        self.click("#frameText [data-open]")
        self.p.wait_for_function("()=>!!window.resumeOpen")
        replacement=self.db.with_name("replacement"+self.db.suffix)
        doc=json.loads(self.before)
        doc["name"]="Replacement"
        doc["revisions"][0]["title"]="Substituted"
        doc["revisions"][0]["body"]="Substituted historical text"
        self.cli("import","-",data=json.dumps(doc).encode(),db=replacement)
        os.replace(replacement,self.db)
        self.p.evaluate("resumeOpen()")
        expect(self.find("#name")).to_have_text("Replacement")
        expect(self.find("#panel")).to_have_attribute("aria-busy","false")
        self.assertEqual(self.p.evaluate("window.wrong"),[])
        self.panel("Current",2)
        expect(self.find("#toast")).to_contain_text("Workspace changed")

    def test_replaced_after_generation(self):
        self.replace_during_exact_open("generation")

    def test_replaced_after_state(self):
        self.replace_during_exact_open("panel")

    def test_old_panel_inert_before_generation(self):
        self.begin([
            dict(op="create",id="a",title="First"),
            dict(op="revise",id="a",title="Current"),
        ])
        self.click("#earlier")
        expect(self.find("#frameText [data-rev='1']")).to_be_visible()
        self.p.evaluate("""()=>{
            const before=window.fetch
            window.fetch=async(url,opts)=>{
                const p=JSON.parse(opts.body)
                if(p.action==='generation'&&p.withSnapshot)
                    await new Promise(resolve=>window.finishProbe=resolve)
                return before(url,opts)
            }
        }""")
        self.click("#frameText [data-open]")
        self.p.wait_for_function("()=>!!window.finishProbe")
        self.assertEqual(self.find("#panel .phead").count(),0)
        self.assertEqual(self.find("#panel button").count(),0)
        self.p.evaluate("finishProbe()")
        self.panel("First",1)
        self.assertEqual(self.before,self.raw("export"))

    def test_repeated_panel_conflict_is_bounded(self):
        self.begin("nine-knocks")
        self.p.evaluate("""()=>{
            const before=window.fetch
            window.attempts=0
            window.fetch=async(url,opts)=>{
                const p=JSON.parse(opts.body)
                if(p.action==='panel'&&++attempts<=4){
                    p.snapshot='0'.repeat(64)
                    return before(url,{...opts,body:JSON.stringify(p)})
                }
                return before(url,opts)
            }
        }""")
        self.click("#frameText [data-open]")
        self.p.wait_for_function("()=>window.attempts>=2&&panel.getAttribute('aria-busy')==='false'")
        self.assertEqual(self.p.evaluate("window.attempts"),2)
        expect(self.find("#panel")).to_contain_text("Workspace changed repeatedly")
        self.assertEqual(self.find("#panel button").count(),0)
        self.assertEqual(self.before,self.raw("export"))

    def test_missing_baseline_after_restore(self):
        self.begin([
            dict(op="create",id="a",title="Original"),
            dict(op="lock",name="Prior"),
            dict(op="revise",id="a",title="Current"),
        ])
        self.click("#leaveTime")
        expect(self.find("#exploreTime")).to_be_visible()
        self.click('[data-page="locks"]')
        self.click('[data-lock="0"]')
        self.panel("Original",1)
        self.click("#exploreTime")
        expect(self.find("#frameName")).to_have_text("Prior")
        doc=json.loads(self.before)
        doc["name"]="Replacement"
        doc["locks"]=[]
        replacement=self.db.with_name("replacement"+self.db.suffix)
        self.cli("import","-",data=json.dumps(doc).encode(),db=replacement)
        os.replace(replacement,self.db)
        self.p.evaluate("""()=>{
            streamRoom.app.settings.refresh=false
            const before=window.fetch
            window.fetch=async(url,opts)=>{
                const p=JSON.parse(opts.body)
                const r=await before(url,opts)
                if(p.action==='state'&&p.lock===null)
                    await new Promise(resolve=>window.confirmLive=resolve)
                return r
            }
        }""")
        self.click("#leaveTime")
        self.p.wait_for_function("()=>!!window.confirmLive")
        self.assertEqual(self.p.evaluate("streamRoom.app.lock"),"Prior")
        expect(self.find('header [data-a="create"]')).to_be_disabled()
        expect(self.find('[data-a="dismissRestore"]')).to_have_count(0)
        self.p.evaluate("confirmLive()")
        expect(self.find("#name")).to_have_text("Replacement")
        self.panel("Current",2)
        expect(self.find('header [data-a="create"]')).to_be_enabled()
        expect(self.find('[data-a="live"]')).to_have_count(0)
        expect(self.find("#toast")).to_contain_text("Workspace changed")
        notice=self.find('[data-a="dismissRestore"]')
        expect(notice).to_contain_text("Live editing enabled")
        expect(notice).to_contain_text("baseline missing")
        self.click('[data-page="records"]')
        expect(notice).to_be_visible()
        self.click('[data-a="dismissRestore"]')
        expect(notice).to_have_count(0)
        self.assertEqual(self.cli("export"),doc)

    def test_same_generation_open_guard(self):
        self.begin("nine-knocks")
        # An opening may be stale without a seek or a periodic poll.
        replacement = self.db.with_name("replacement"+self.db.suffix)
        d=json.loads(self.before)
        d["name"]="Second opening"
        self.cli("import","-",data=json.dumps(d).encode(),db=replacement)
        os.replace(replacement,self.db)
        self.click("#frameText [data-open]")
        expect(self.find("#exploreTime")).to_be_visible()
        expect(self.find("#toast")).to_contain_text("Workspace changed")
        self.click("#exploreTime")
        expect(self.find("#timeTitle")).to_contain_text("Second opening")

    def test_wheel(self):
        self.begin("nine-knocks")
        def wheel(delta,ctrl=False):
            return self.find("#frame").evaluate("""(el,[deltaY,ctrlKey])=>el.dispatchEvent(
                new WheelEvent('wheel',{deltaY,ctrlKey,cancelable:true}))""",[delta,ctrl])
        self.assertTrue(wheel(100,True))  # leave page zoom to the browser
        self.assertFalse(wheel(60))
        expect(self.find("#frameName")).to_have_text("World tick 2")
        self.assertFalse(wheel(-60))
        expect(self.find("#frameName")).to_have_text("World tick 1")
        self.assertEqual(self.before,self.raw("export"))

    def test_preload(self):
        self.begin("archipelago")
        self.p.wait_for_function("() => requests.some(([a,p])=>p?.tick===16)")
        start=self.p.evaluate("() => requests.length")
        self.click("#later")
        expect(self.find("#frameName")).to_have_text("World tick 16")
        reads=self.p.evaluate("s => requests.slice(s).filter(([a,p])=>p?.tick===16).length",start)
        self.assertEqual(reads,0)
        self.assertEqual(self.before,self.raw("export"))

    def test_entry_limit(self):
        self.begin([dict(op="create",id=f"d{i}",title=f"Day {i}",
                         components=[dict(type="lattice/time/v1",start=i,end=i)])
                    for i in range(1,46)])
        for batch in range(2,46,8):
            frames=self.seek(list(range(batch,min(46,batch+8))))
            self.assertTrue(all(row["label"]==("1 records · 0 links" if CONTROL else "1 record · 0 links") for row in frames))
        self.assertEqual(self.seek([1])[0]["reads"],1)
        self.assertEqual(self.before,self.raw("export"))


    def test_mismatched_projection_fails_closed(self):
        self.begin("nine-knocks")
        # Damage one returned count after a real authorized response. A
        # partial frame must never inherit valid pixels or open controls.
        self.p.evaluate("""() => {
            const fetchBefore=window.fetch
            window.fetch=async(url,opts)=>{
                const r=await fetchBefore(url,opts)
                if(url!=='/api'||!JSON.parse(opts.body).indexed)return r
                const d=await r.json()
                d.activeRows[0][2]++
                return new Response(JSON.stringify(d),{status:r.status})
            }
        }""")
        self.click("#later")
        expect(self.find("#reelStatus")).to_contain_text("Inconsistent world frame")
        expect(self.find("#frameName")).to_contain_text("Unavailable")
        expect(self.find("#rememberFrame")).to_be_disabled()
        expect(self.find("#frameText [data-open]")).to_have_count(0)
        self.assertEqual(self.p.evaluate("readback().frames"),0)
        self.assertEqual(self.before,self.raw("export"))

    def test_parallel_pin_delta(self):
        self.begin([
            dict(op="create",id="parent",title="Trace",links=[dict(to="parent")],
                 components=[dict(type="lattice/time/v1",start=1,end=2)]),
            dict(op="create",id="child",title="Comparison",
                 links=[dict(to="parent",type="uses",propagate=True),
                        dict(to="parent",type="cites")],
                 components=[dict(type="lattice/time/v1",start=2,end=3)]),
        ])
        self.click("#rememberFrame")
        self.seek([2])
        expect(self.find("#deltaBody")).to_contain_text("Visible pins +2 / −0")
        self.click("#toggleDetails")
        self.seek([3])
        self.click("#toggleDetails")
        expect(self.find("#deltaBody")).to_contain_text("Visible pins +0 / −1")
        self.seek([2])
        self.click("#rememberFrame")
        self.click("#rememberFrame")
        self.seek([3])
        expect(self.find("#deltaBody")).to_contain_text("Visible pins +0 / −3")
        self.assertEqual(self.before,self.raw("export"))

    def test_quiet_interval_has_no_busy_frame(self):
        self.begin([
            dict(op="create",id="a",title="Anchor",
                 components=[dict(type="lattice/time/v1",start=1,end=20)]),
            dict(op="create",id="b",title="Elsewhere",links=[dict(to="a")],
                 components=[dict(type="lattice/time/v1",start=14,end=15)]),
        ])
        result=self.p.evaluate("""()=>{
            const frame=document.querySelector('#frame')
            const before=document.querySelector('#frameText button')
            frame.value=3
            frame.dispatchEvent(new Event('input'))
            return [frameName.textContent,frame.getAttribute('aria-valuetext'),
                    reelBody.getAttribute('aria-busy'),document.querySelector('#map').inert,
                    document.querySelector('#frameText button')===before]
        }""")
        self.assertEqual(result,["World tick 4","World tick 4","false",False,True])
        self.assertEqual(self.p.evaluate("readback().frame"),self.cli("slice","--tick","4"))
        self.assertEqual(self.before,self.raw("export"))

    def test_full_coverage_is_live_graph(self):
        self.begin([
            dict(op="create",id="a",title="Anchor",
                 components=[dict(type="lattice/time/v1",start=1,end=20)]),
            dict(op="create",id="b",title="Timed",links=[dict(to="a",propagate=True)],
                 components=[dict(type="lattice/time/v1",start=3,end=10)]),
            dict(op="create",id="c",title="Untimed",links=[dict(to="b")]),
            dict(op="revise",id="a",title="Changed"),
            dict(op="canon",id="b",chosen=False),
        ])
        # At ticks 3 through 10 the visible graph is exactly the live graph.
        for t in [5,10,11,6]:
            self.seek([t])
            self.assertEqual(self.p.evaluate("readback().frame"),self.cli("slice","--tick",str(t)))
        self.assertEqual(self.p.evaluate("requests.filter(([a,p])=>p?.tick>=3&&p?.tick<=10)"),[])
        self.assertEqual(self.p.evaluate("requests.filter(([a,p])=>a==='timeIndex')"),[])
        self.assertEqual(self.before,self.raw("export"))

    def test_hidden_inspector(self):
        self.begin([dict(op="create",id=f"r{i}",title=f"Day {i}",
                         components=[dict(type="lattice/time/v1",start=i,end=i)])
                    for i in range(1,4)])
        self.click("#toggleDetails")
        self.p.evaluate("requests.length=0")
        self.seek([2,3])
        expect(self.find("#reelBody")).to_have_attribute("aria-busy","false")
        expect(self.find("#reelList option")).to_have_count(0)
        expect(self.find("#frameDetail [data-open]")).to_have_count(0)
        self.assertEqual(self.p.evaluate("requests.filter(([a])=>a==='timeDetail')"),[])
        self.click("#toggleDetails")
        expect(self.find("#reelList")).to_have_value("r3")
        expect(self.find("#frameDetail [data-open=r3]")).to_be_visible()
        self.assertEqual(self.before,self.raw("export"))

    def test_epoch_membership_and_compact_payload(self):
        def card(key, a=None, b=None, links=None):
            return dict(op="create",id=key,title="Record "+key,links=links or [],
                        components=[] if a is None else [dict(type="lattice/time/v1",start=a,end=b)])
        self.begin([
            card("a",-10**9, -1),
            card("b",-7,2,[dict(to="a",type="depicts"),dict(to="a",type="cites",propagate=True)]),
            card("c",0,0,[dict(to="b")]),
            card("d",3,1000,[dict(to="c")]),
            card("e",None,None,[dict(to="b")]),
            dict(op="lock",name="Previous"),
            dict(op="revise",id="a",title="Correction"),
            dict(op="canon",id="b",chosen=False),
        ])
        expect(self.find("#frameName")).to_have_text("World tick -1000000000")
        def custom(t):
            el=self.find("#worldTick")
            el.fill(str(t)); el.press("Enter")
            expect(self.find("#frameName")).to_have_text(f"World tick {t}")
            self.assertEqual(self.p.evaluate("readback().frame"),self.cli("slice","--tick",str(t)))
        self.p.evaluate("requests.length=0")
        for t in [-999999999,-43,-8]:
            custom(t)
        self.assertEqual(self.p.evaluate("requests.filter(([a,p])=>p?.tick!=null).length"),0)
        for t in [-7,-2,-1,0,1,2,3,4,999,1000,1001,10**9,0,-10**9]:
            custom(t)
        self.click("[data-axis=step]")
        expect(self.find("#reelBody")).to_have_attribute("aria-busy","false")
        self.assertEqual(self.p.evaluate("readback().frame"), self.cli("slice","--step","6"))
        self.click("[data-axis=lock]")
        expect(self.find("#reelBody")).to_have_attribute("aria-busy","false")
        self.assertEqual(self.p.evaluate("readback().frame"), self.cli("slice","--lock","Previous"))
        self.click("#later")
        expect(self.find("#reelBody")).to_have_attribute("aria-busy","false")
        self.assertEqual(self.p.evaluate("readback().frame"), self.cli("slice"))
        self.assertEqual(self.before,self.raw("export"))


def load_tests(loader, tests, pattern):
    cases = ["test_sweep","test_burst"] if CONTROL else [name for name in Stream.__dict__ if name.startswith("test_")]
    return unittest.TestSuite(Stream(name) for name in cases)


if __name__=="__main__":
    unittest.main()
