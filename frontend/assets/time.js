import {FrameDelta} from './delta.js'
// Read-only temporal projections. This room borrows the SVG and camera;
// the working selection, edit generation and exact packet source stay outside.
const $=id=>document.getElementById(id)
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v))
const unique=a=>[...new Set(a)].sort((a,b)=>a-b)
const stamp=t=>t.slice(0,19).replace('T',' ')+' UTC'
const explanation={
  step:'Latest revision per ID in file order. Selection and canon changes are not recorded here.',
  lock:'Saved selections in capture order, followed by live. A lock preserves pins and canon decisions.',
  tick:'Live selections in world time. Both endpoints count. Untimed records stay visible.'
}
// Only the browser requests this encoding. CLI, MCP and prebuilt tours keep
// the same complete slice contract. Expand in place before any comparison.
function expandSlice(d){
  if(!d.pinRows)return d
  const rows=d.pinRows
  for(let i=0;i<rows.length;i++){
    const [from,into,type,version,propagate,drift]=rows[i]
    const a=d.nodes[from],b=d.nodes[into]
    if(!a||!b)throw new Error('Missing frame endpoint')
    rows[i]={source:a.id,to:b.id,type,version,propagate,drift,
      head:b.version,noCanon:b.unsettled}
  }
  d.edges=rows
  delete d.pinRows
  return d
}
// The world axis changes membership only. Keep the exact ordered pins from
// this opening. Check membership and every degree before a frame can enter
// the cache. Exposure comes from the induced Canary traversal on the host.
function expandWorld(d,live,identity,tick){
  const inconsistent=()=>{throw new Error('Inconsistent world frame. Close time and refresh.')}
  const rows=d.activeRows,packed=rows instanceof Uint32Array
  if(!live||d.snapshot!==identity.snapshot||d.generation!==live.generation||
    d.tick!==tick||!packed&&!Array.isArray(rows))inconsistent()
  const count=packed?rows.length/5:rows.length
  const rowAt=i=>packed?rows.subarray(5*i,5*i+5):rows[i]
  const nodes=[],edges=[],visible=new Map()
  for(let i=0;i<live.nodes.length;i++){
    const n=live.nodes[i]
    if(n.span&&(tick<n.span[0]||tick>n.span[1]))continue
    const row=rowAt(nodes.length)
    if((!packed&&!Array.isArray(row))||row.length!==5||row[0]!==i||
      !Number.isInteger(row[4])||row[4]<0||row[4]>count)inconsistent()
    const node={...n,incoming:0,outgoing:0,outside:0,risk:row[4]}
    visible.set(n.id,node)
    nodes.push(node)
  }
  if(nodes.length!==count)inconsistent()
  let omitted=0
  for(const e of live.edges){
    const source=visible.get(e.source)
    if(!source)continue
    const dest=visible.get(e.to)
    if(!dest){source.outside++;omitted++;continue}
    edges.push(e)
    source.outgoing++;dest.incoming++
  }
  for(let i=0;i<nodes.length;i++){
    const n=nodes[i],row=rowAt(i)
    if(n.incoming!==row[1]||n.outgoing!==row[2]||n.outside!==row[3])inconsistent()
  }
  return {...live,mode:'tick',tick,nodes,edges,omitted}
}
// Two independent reads may be in flight. One waiting consumer can replace
// an older one, even for the same key. Each queue is independent. Closing a room cancels all three.
class LatestReads{
  constructor(signal){
    this.signal=signal
    this.pending=new Set()
  }
  supersede(){
    this.waiter?.resolve()
    this.waiter=null
  }
  request(key,current,load){
    this.supersede()
    return new Promise((resolve,reject)=>{
      this.waiter={key,current,load,resolve,reject}
      this.dispatch()
    })
  }
  async dispatch(){
    if(!this.waiter||this.pending.size>=2)return
    const {key,current,load}=this.waiter
    if(!current()||this.signal.aborted)return this.supersede()
    if(this.pending.has(key))return
    this.pending.add(key)
    try{
      const data=await load()
      if(this.waiter?.key===key){
        this.waiter.resolve(data)
        this.waiter=null
      }
    }catch(error){
      if(this.waiter?.key===key){
        this.waiter.reject(error)
        this.waiter=null
      }
    }finally{
      this.pending.delete(key)
      this.dispatch()
    }
  }
}
// One read-only session per opening. Cache exact native results, never images
// or interpolated edges. Unit and entry limits also apply to background reads.
class FrameStream{
  constructor(app){
    this.app=app
    this.identity={expected:app.data.generation,snapshot:app.data.snapshot,space:app.space,lock:null}
    this.scope=new AbortController()
    this.frames=new Map()
    this.details=new Map()
    this.slices=new LatestReads(this.scope.signal)
    this.bodies=new LatestReads(this.scope.signal)
    this.layouts=new LatestReads(this.scope.signal)
    this.units=this.packedBytes=0
  }
  close(){
    clearTimeout(this.preload)
    clearTimeout(this.verify)
    this.scope.abort()
    this.slices.supersede()
    this.bodies.supersede()
    this.layouts.supersede()
    this.live=null
    this.frames.clear()
    this.details.clear()
    this.slices.pending.clear()
    this.bodies.pending.clear()
    this.layouts.pending.clear()
    this.units=this.packedBytes=0
  }
  request(data){
    return this.app.api({...data,...this.identity},this.scope.signal)
  }
  key(params){
    if(params.tick==null)return JSON.stringify(params)
    // Upper bound counts every entrance and first absence through this tick.
    // Clock.lean proves that equal ranks preserve membership. Authored last
    // ticks are extra stops to keep the displayed endpoints distinguishable.
    let lo=0,hi=this.marks.length
    while(lo<hi){
      const mid=(lo+hi)>>>1
      if(this.marks[mid]<=params.tick)lo=mid+1
      else hi=mid
    }
    return 'tick@'+lo
  }
  cache(key,d,index){
    if(this.scope.signal.aborted)return
    // Store small ready-to-render frames. Large world frames keep only
    // five bounded uint32 values per active row. Never duplicate their
    // high-degree pin arrays across the sweep.
    let entry=d,cost=d.nodes.length+d.edges.length,bytes=0
    if(cost>24000){
      if(!index)return
      const packed=new Uint32Array(5*index.activeRows.length)
      index.activeRows.forEach((row,i)=>packed.set(row,i*5))
      bytes=packed.byteLength
      if(bytes>2*1024*1024)return
      entry={generation:index.generation,snapshot:index.snapshot,tick:index.tick,activeRows:packed}
      cost=0
    }
    while(this.frames.size>=40||this.units+cost>24000||this.packedBytes+bytes>2*1024*1024){
      const oldest=this.frames.keys().next().value
      const f=this.frames.get(oldest)
      if(f.activeRows)this.packedBytes-=f.activeRows.byteLength
      else this.units-=f.nodes.length+f.edges.length
      this.frames.delete(oldest)
    }
    this.frames.set(key,entry)
    this.units+=cost
    this.packedBytes+=bytes
  }
  async read(params,current){
    if(!current()||this.scope.signal.aborted)return
    const key=this.key(params)
    if(this.frames.has(key)){
      const d=this.frames.get(key)
      this.frames.delete(key);this.frames.set(key,d)
      return d.activeRows?expandWorld(d,this.live,this.identity,d.tick):d
    }
    return this.slices.request(key,current,async()=>{
      const indexed=params.tick!=null&&!!this.identity.snapshot
      const reply=await this.request({action:'query',compact:true,indexed,request:{query:'slice',...params}})
      if(this.scope.signal.aborted)return
      const d=indexed?expandWorld(reply,this.live,this.identity,params.tick):expandSlice(reply)
      this.cache(key,d,indexed?reply:null)
      return d
    })
  }
  async detail(n,current){
    const key=n.id+'@'+n.version
    this.bodies.supersede()
    if(this.details.has(key))return this.details.get(key)
    return this.bodies.request(key,current,async()=>{
      const d=await this.request({action:'timeDetail',id:n.id,version:n.version})
      if(!this.scope.signal.aborted){
        if(this.details.size>=64)this.details.delete(this.details.keys().next().value)
        this.details.set(key,d)
      }
      return d
    })
  }
}
export class TimeRoom{
  constructor(app,tools){
    this.app=app
    Object.assign(this,tools)
    this.room=$('timeRoom')
    this.delta=new FrameDelta(this)
    this.ticket=this.inspection=0
    $('leaveTime').onclick=()=>this.leave()
    $('cameraTools').addEventListener('click',e=>{
      const b=e.target.closest('[data-a]')
      if(this.opened&&b)this.app.act(b.dataset.a)
    })
    $('reelFind').oninput=()=>{this.pause();this.list()}
    this.room.oncancel=e=>{e.preventDefault();this.leave()}
    this.room.onkeydown=e=>{
      if(e.ctrlKey||e.metaKey||e.altKey||e.target.closest('input,select,button,#canvas'))return
      if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
        e.preventDefault();this.advance(e.key==='ArrowRight'?1:-1)
      }
    }
    for(const b of this.room.querySelectorAll('[data-axis]'))b.onclick=()=>this.axis(b.dataset.axis)
    const frame=$('frame')
    frame.title='Scroll or drag to move through time'
    frame.oninput=e=>this.seek(Number(e.target.value),false,false,true)
    let wheel=0,lastScroll=0
    frame.addEventListener('wheel',e=>{
      if(frame.disabled||e.ctrlKey||e.metaKey)return
      const raw=Math.abs(e.deltaX)>Math.abs(e.deltaY)?e.deltaX:e.deltaY
      if(!raw)return
      e.preventDefault()
      const now=performance.now()
      if(now-lastScroll>180||wheel*raw<0)wheel=0
      lastScroll=now
      wheel+=e.deltaMode===0?raw:Math.sign(raw)*60
      const whole=Math.trunc(wheel/60)
      if(!whole)return
      wheel-=whole*60
      const target=clamp(this.index+clamp(whole,-5,5),0,this.max)
      if(target!==this.index)this.seek(target,false,false,true)
    },{passive:false})
    $('toggleDetails').onclick=()=>{
      const m=this.app.mesh,panel=$('timePanel')
      panel.hidden=!panel.hidden
      $('toggleDetails').setAttribute('aria-expanded',!panel.hidden)
      if(panel.hidden){
        this.inspection++
        this.stream?.bodies.supersede()
        $('frameDetail').replaceChildren()
        $('reelList').replaceChildren()
      }else{
        this.pause()
        if(!this.failed&&this.painted&&$('reelBody').getAttribute('aria-busy')==='false'){
          this.list();this.delta.update();this.inspect()
        }
      }
      // A fitted overview should use the space we just made available.
      if(m.scale===1)m.orbit.fit(false)
    }
    $('earlier').onclick=()=>this.advance(-1)
    $('later').onclick=()=>this.advance(1)
    $('worldTick').onchange=e=>{
      const el=e.target
      if(!el.value||!el.checkValidity()){el.value=this.ticks[this.index];return}
      const tick=el.valueAsNumber
      this.ticks=unique([...this.stops,tick])
      this.seek(this.ticks.indexOf(tick))
    }
    $('worldTick').onkeydown=e=>{if(e.key==='Enter')e.target.blur()}
    $('reelList').onchange=e=>this.select(e.target.value)
    $('frameDetail').onclick=e=>{
      const b=e.target.closest('button')
      if(b?.dataset.jump)this.select(b.dataset.jump)
      if(b?.dataset.open)this.leave(b.dataset.open,Number(b.dataset.rev))
    }
    $('playTime').onclick=()=>{
      if(this.playing)return this.pause()
      this.playing=true
      $('playTime').textContent='Ⅱ'
      $('playTime').setAttribute('aria-label','Pause')
      this.seek(this.index>=this.max?0:this.index+1,true)
    }
  }
  get opened(){return this.room.open}
  get max(){return this.mode==='step'?this.revisionCount:this.mode==='lock'?this.locks.length:this.ticks.length-1}
  rail(map){
    const el=$('timeRail'),a=this.app,d=a.data
    el.hidden=!map
    if(!map)return
    const count=d.revisions
    const ratio=Math.min(90,count)
    const marks=Array.from({length:ratio},()=>'<i></i>').join('')
    el.innerHTML='<button id="exploreTime" title="Open revisions, baselines and world time">'+this.icon('clock-3')+
      '<b>Explore time</b><span class="railLine" aria-hidden="true">'+marks+'</span>'+
      '<span class="timeSummary">'+count+' revision'+(count===1?'':'s')+' · '+d.locks.length+' saved</span>'+this.icon('arrow-right')+'</button>'
    $('exploreTime').onclick=()=>this.open()
  }
  pause(){
    this.playing=false;clearTimeout(this.timer)
    $('playTime').textContent='▶'
    $('playTime').setAttribute('aria-label','Play')
  }
  async open(){
    if(this.opened||!this.app.data)return
    const a=this.app,m=a.mesh
    this.pause()
    const ticket=++this.ticket
    a.counter++
    this.stream?.close()
    this.stream=new FrameStream(a)
    this.expected=a.data.generation
    this.confirmed=''
    this.painted=false
    this.failed=false
    $('reelBody').removeAttribute('data-hold')
    $('map').inert=false
    $('timePanel').inert=false
    this.locks=a.data.locks
    this.previous={home:m.orbit.home,pivot:m.orbit.pivot,field:a.field.enabled,width:m.el.clientWidth,height:m.el.clientHeight,x:m.x,y:m.y,scale:m.scale,yaw:m.orbit.yaw,pitch:m.orbit.pitch,
      peel:$('peel').value,radius:m.orbit.radius,spatial:m.spatial}
    a.field.clear()
    m.points.clear();m.allPoints=[];m.wires=[]
    $('threads').replaceChildren();$('vertices').replaceChildren()
    this.key=a.key
    this.positions=new Map()
    this.result=null
    this.live=null
    this.mode=null
    this.index=0
    this.ids=[]
    this.placeholder=document.createComment('mesh')
    $('map').before(this.placeholder)
    $('projector').append($('map'))
    $('map').hidden=false
    $('overflow').hidden=true
    m.seq++;m.identity=null;m.viewer=this;m.orbit.close()
    m.orbit.lastSize=null
    $('timeTitle').textContent=a.data.name+' · g'+this.expected
    $('reelFind').value=''
    $('frameDetail').replaceChildren()
    $('reelList').replaceChildren()
    $('frameName').textContent='Opening time…'
    for(const id of ['frameInfo','frameCount','counter'])$(id).textContent=''
    $('timePanel').hidden=false
    $('toggleDetails').setAttribute('aria-expanded','true')
    this.room.showModal()
    this.busy('Opening the mesh…',true)
    try{
      const live=await this.stream.read({},()=>ticket===this.ticket)
      if(ticket!==this.ticket)return
      // State already reports the revision count. The offline tour has
      // its own index. Live nodes carry the exact validated world spans.
      const count=a.data.revisions??(await this.stream.request({action:'timeIndex'})).edits.length
      if(ticket!==this.ticket)return
      this.live=this.stream.live=live
      this.revisionCount=count
      const spans=live.nodes.flatMap(n=>n.span?[n.span]:[])
      this.fullStart=-Infinity;this.fullEnd=Infinity
      for(const [x,y] of spans){
        this.fullStart=Math.max(this.fullStart,x)
        this.fullEnd=Math.min(this.fullEnd,y)
      }
      const boundaries=unique(spans.flat())
      this.stream.marks=unique(spans.flatMap(([x,y])=>[x,y,y+1]))
      const hi=boundaries.at(-1)??0,lo=boundaries[0]??0
      // Keep small integral ranges continuous. Jump over large unchanged gaps.
      this.continuous=hi-lo<=500
      this.stops=this.continuous?Array.from({length:hi-lo+1},(_,i)=>lo+i):
        unique(spans.flatMap(([x,y])=>y<hi?[x,y,y+1]:[x,y]))
      this.hasTime=spans.length>0
      this.ticks=this.stops
      this.axis(a.lock?'lock':this.hasTime?'tick':'step')
    }catch(e){if(ticket===this.ticket)this.error(e)}
  }
  // Inside this intersection no record or link can be omitted. Untimed
  // records (including malformed intervals) are present throughout.
  covers(tick){return this.fullStart<=tick&&tick<=this.fullEnd}
  preload(ticket,direction){
    // Do not speculate across irregular gaps, arbitrary revision forks,
    // expensive reference graphs or a hidden tab. Never interrupt a seek.
    const stream=this.stream
    if(!this.app.data.snapshot||this.mode!=='tick'||!this.continuous||
      this.ticks.length<8||this.live.nodes.length+this.live.edges.length>24000)return
    const current=()=>ticket===this.ticket&&!document.hidden&&this.opened
    stream.preload=setTimeout(async()=>{
      for(const offset of [1,-1,2,3,-2,4]){
        const tick=this.ticks[this.index+direction*offset]
        if(tick===undefined||this.covers(tick))continue
        if(!current()||stream.slices.pending.size)return
        try{
          const d=await stream.read({tick},current)
          if(!d||d.nodes.length+d.edges.length>3000)return
        }catch{return} // A foreground read retries and reports errors.
      }
    },160)
  }
  revalidate(stream){
    // A cache hit describes the current opening, explicitly identified by
    // generation. Even continuous scrubs must eventually check freshness.
    if(!stream.identity.snapshot||stream.verify)return // The tour is immutable.
    stream.verify=setTimeout(async()=>{
      stream.verify=null
      if(stream.scope.signal.aborted)return
      if(stream.checking)return this.revalidate(stream)
      stream.checking=true
      try{await stream.request({action:'generation'})}
      catch(e){if(this.stream===stream&&!stream.scope.signal.aborted)this.error(e)}
      finally{stream.checking=false}
    },160)
  }
  busy(text,initial=false){
    $('reelStatus').hidden=!text
    $('reelStatus').textContent=text
    $('reelBody').setAttribute('aria-busy',!!text)
    for(const button of this.room.querySelectorAll('#timeModes button, #transport button,#transport input'))
      button.disabled=initial
    $('rememberFrame').disabled=true
  }
  error(e){
    this.failed=true
    this.ticket++;this.inspection++;this.app.mesh.seq++
    this.stream?.close()
    clearTimeout(this.pendingStatus)
    $('reelBody').removeAttribute('data-hold')
    $('frameDetail').replaceChildren()
    this.pause()
    this.busy(e.message||String(e),true)
    $('frameName').textContent='Unavailable · close to refresh'
    $('frameCount').textContent=''
    $('frameInfo').textContent=''
  }
  axis(mode){
    if(!this.opened||!this.live||this.failed)return
    this.delta.clear()
    this.mode=mode
    this.painted=false
    for(const b of this.room.querySelectorAll('[data-axis]'))b.setAttribute('aria-pressed',b.dataset.axis===mode)
    $('worldTick').hidden=mode!=='tick'
    this.ticks=this.stops
    const lock=this.locks.findIndex(l=>l.name===this.app.lock)
    const selected=this.live.nodes.find(n=>n.id===this.app.key)
    const tick=selected?.span?.[0]
    this.seek(mode==='step'?this.max:mode==='lock'&&lock>=0?lock:
      mode==='tick'&&(this.app.data.survey||this.app.data.name==='Archipelago')&&tick!==undefined?this.ticks.indexOf(tick):0)
  }
  advance(delta){this.seek(clamp(this.index+delta,0,this.max))}
  async seek(index,auto=false,retain=false,scrub=false){
    if(this.failed||!this.opened)return
    if(!auto)this.pause()
    const ticket=++this.ticket,mode=this.mode,stream=this.stream
    const direction=index<this.index?-1:1
    clearTimeout(stream.preload)
    stream.slices.supersede()
    this.app.mesh.seq++
    this.index=index
    const step=mode==='step',world=mode==='tick'
    const tick=this.ticks[index],lock=this.locks[index]
    const params=step?{step:index}:world?{tick}:lock?{lock:lock.name}:{}
    const key=stream.key(params)
    const full=world&&this.covers(tick)
    const same=world&&this.result?.mode==='tick'&&
      (full?this.result.nodes===this.live.nodes:stream.key(this.result)===key)
    const redraw=!same||!this.painted||retain
    // With identical membership the confirmed graph already is the exact
    // requested graph. Keep the inspector and camera active during the seek.
    const immediate=!redraw&&$('reelBody').getAttribute('aria-busy')==='false'
    if(!immediate){
      stream.bodies.supersede()
      this.inspection++
      const hold=!!this.confirmed
      this.busy('Preparing frame…')
      $('map').inert=true
      $('timePanel').inert=true
      $('reelBody').toggleAttribute('data-hold',hold)
      clearTimeout(this.pendingStatus)
      if(hold){
        $('reelStatus').hidden=true
        this.pendingStatus=setTimeout(()=>{
          if(ticket===this.ticket)$('reelStatus').hidden=false
        },120)
      }
      $('frameName').textContent=hold?'Seeking · still showing '+this.confirmed:'Preparing frame…'
      $('frameCount').textContent=''
      $('frameInfo').textContent=explanation[mode]
    }
    const input=$('frame')
    input.max=this.max;input.value=index
    input.setAttribute('aria-valuetext',$('frameName').textContent)
    input.style.setProperty('--progress',this.max?(100*index/this.max)+'%':'0%')
    $('worldTick').value=world?tick:''
    $('earlier').disabled=index===0
    $('later').disabled=index===this.max
    $('playTime').disabled=input.disabled=!this.max
    $('counter').textContent=step?index+' / '+this.max:(index+1)+' / '+(this.max+1)
    try{
      if(scrub&&!immediate){
        await new Promise(resolve=>requestAnimationFrame(resolve))
        if(ticket!==this.ticket)return
      }
      const cached=same||full||stream.frames.has(key)
      const source=same?this.result:full?this.live:await stream.read(params,()=>ticket===this.ticket)
      if(ticket!==this.ticket)return
      // Only the outer tick changes in a quiet interval. Never change the
      // object in the cache or prior comparison. A renderer switch still draws.
      const d=world&&source.tick!==tick?{...source,mode:'tick',tick}:source
      this.result=d
      if(redraw){
        this.painted=false
        this.nodes=new Map(d.nodes.map(n=>[n.id,n]))
        if(!this.nodes.has(this.key))this.key=d.nodes[0]?.id||null
        if(step&&d.event&&!retain)this.key=d.event.id
        this.delta.compare(d)
        await this.plot(ticket)
        if(ticket!==this.ticket)return
        this.painted=true
      }
      const name=step?(d.event?d.event.title+' · v'+d.event.version:'Before the first revision'):
        world?(this.hasTime?'World tick '+tick:'All records are untimed'):
        lock?lock.name:'Live selection'
      const time=step?d.event?.created:world?null:lock?.created
      this.confirmed=name
      $('frameName').textContent=name
      input.setAttribute('aria-valuetext',name)
      if(!immediate){
        const count=(value,unit)=>value+' '+unit+(value===1?'':'s')
        $('frameCount').textContent=count(d.nodes.length,'record')+' · '+count(d.edges.length,'link')+
          (d.omitted?' · '+d.omitted+' outside':'')
        const errors=d.nodes.filter(n=>n.spanError).length
        $('frameInfo').textContent=(time?stamp(time)+' · ':'')+explanation[mode]+
          (errors?' '+errors+(errors===1?' invalid span':' invalid spans')+' treated as untimed.':'')+
          (world&&!this.hasTime?' Set a range under World time when revising a record.':'')
        if(redraw){
          this.list()
          this.delta.update(name)
        }
        clearTimeout(this.pendingStatus)
        $('reelBody').removeAttribute('data-hold')
        $('map').inert=false
        $('timePanel').inert=false
        if(redraw||!$('frameDetail').querySelector('[data-open]'))this.inspect(scrub)
      }
      if(cached)this.revalidate(stream)
      this.preload(ticket,direction)
      $('reelStatus').hidden=!!d.nodes.length
      $('reelStatus').textContent=d.nodes.length?'':'No records at this point'
      $('reelBody').setAttribute('aria-busy','false')
      $('rememberFrame').disabled=false
      if(this.playing&&index<this.max)this.timer=setTimeout(()=>this.seek(index+1,true),1250)
      else this.pause()
    }catch(e){if(ticket===this.ticket)this.error(e)}
  }
  // Use a live reference layout, fixed across the whole sweep. Density controls
  // bound only what is drawn. Every visible frame record remains in the picker.
  async plot(ticket,recenter=false){
    const a=this.app,m=a.mesh,d=this.result
    if(a.field.toggle(true)){
      this.dense=false
      return a.field.show(d.nodes,d.edges,false,true)
    }
    const first=!this.ids.length
    if(first||recenter){
      const max=a.settings.max
      const all=this.live.nodes.map(n=>n.id)
      const adj=new Map(all.map(id=>[id,new Set()]))
      for(const e of this.live.edges){
        adj.get(e.source).add(e.to);adj.get(e.to).add(e.source)
      }
      const scope=new Set()
      for(const root of [this.key,...all]){
        if(!root||scope.has(root))continue
        if(scope.size>=max)break
        const q=[root];scope.add(root)
        for(let i=0;i<q.length&&scope.size<max;i++)for(const other of adj.get(q[i])){
          if(!scope.has(other)){scope.add(other);q.push(other)}
          if(scope.size>=max)break
        }
      }
      const ids=[...scope]
      // Dense live meshes keep their center springs as an orientation aid.
      const dense=this.live.edges.filter(e=>scope.has(e.to)&&scope.has(e.source)).length>2000
      const stream=this.stream,hub=dense?ids[0]:null
      const xyz=ids.length?await stream.layouts.request(JSON.stringify([hub,ids]),
        ()=>ticket===this.ticket,()=>stream.request({action:'volume',ids,hub,trail:false})):[]
      if(ticket!==this.ticket)return
      this.ids=ids
      this.positions=new Map(ids.map((id,i)=>[id,xyz[i]]))
    }
    if(this.key&&!this.positions.has(this.key)&&!recenter)return this.plot(ticket,true)
    const nodes=d.nodes.filter(n=>this.positions.has(n.id))
    let edges=d.edges.filter(e=>this.positions.has(e.source)&&this.positions.has(e.to))
    this.dense=edges.length>350
    if(this.dense)edges=edges.filter(e=>e.source===this.key||e.to===this.key)
    const limit=nodes.length!==d.nodes.length
    $('overflow').hidden=!limit&&!this.dense
    $('overflow').textContent=(this.dense?'Center links only · ':'')+'Showing '+nodes.length+' of '+d.nodes.length+' · Choose another record to recenter'
    await m.show(nodes,edges,first,null,nodes.map(n=>this.positions.get(n.id)))
  }
  list(){
    if($('timePanel').hidden)return
    const select=$('reelList')
    select.disabled=!this.key
    select.hidden=!this.key
    select.replaceChildren()
    const frag=document.createDocumentFragment()
    const find=$('reelFind'),many=this.nodes.size>300
    find.hidden=!many
    const needle=many?find.value.trim().toLowerCase():''
    const add=n=>frag.append(new Option(n.title+' · v'+n.version+' / '+n.id,n.id))
    let matches=0
    for(const n of this.nodes.values()){
      if(needle&&!n.title.toLowerCase().includes(needle)&&!n.id.toLowerCase().includes(needle))continue
      if(matches++<300)add(n)
    }
    // Keep the matching order stable under arrow-key selection. The current
    // record may still sit outside a narrowed or truncated list.
    if(many&&![...frag.children].some(o=>o.value===this.key)){
      const current=this.nodes.get(this.key)
      frag.prepend(new Option('Current · '+current.title+' / '+current.id,current.id))
    }
    if(!matches&&many){
      const none=new Option('No matches','');none.disabled=true;frag.append(none)
      frag.firstChild.textContent='No matches · '+this.key
    }
    if(matches>300){
      const more=new Option('First 300 · refine search','');more.disabled=true;frag.append(more)
    }
    select.append(frag)
    select.value=this.key||''
  }
  async select(id){
    if(!this.nodes?.has(id)||$('reelBody').getAttribute('aria-busy')==='true')return
    this.pause()
    this.key=id
    this.painted=false
    this.inspection++
    $('frameDetail').replaceChildren()
    const ticket=++this.ticket
    if(this.nodes.size>300)this.list()
    $('reelList').value=id
    try{
      if(!this.app.field.active&&(this.dense||!this.positions.has(id)))await this.plot(ticket,!this.positions.has(id))
      if(ticket!==this.ticket)return
      this.app.mesh.selected()
      this.painted=true
      this.revalidate(this.stream)
      this.inspect()
    }catch(e){if(ticket===this.ticket)this.error(e)}
  }
  async inspect(scrub=false){
    if($('timePanel').hidden)return
    const token=++this.inspection,el=$('frameDetail')
    const n=this.nodes.get(this.key),E=this.esc
    el.replaceChildren()
    if(!n){
      const hint=this.mode==='step'&&this.max?'Press Play or step forward to see the first revision.':
        this.mode==='tick'?'Move through world time to find an active record.':'Choose another frame or return to the workspace.'
      el.innerHTML='<h2>Empty mesh</h2><p class="emptyFrame">'+hint+(this.app.settings.dust?' The grain inside the cube is a depth guide.':'')+'</p>'
      return
    }
    el.innerHTML=`<h2>${E(n.title)}</h2><div class="frameMeta"><b class="dot ${n.role}"></b>${n.role} · v${n.version} · ${E(n.kind)}</div>
      <div class="frameFacts">${n.span?'World '+n.span.join(' – '):n.spanError?'Invalid range':'Untimed'}${n.unsettled?' · No canon':''}</div>
      ${n.risk?'<p class="frameWarn">'+(n.risk===1?'Check inputs':'Upstream change')+'</p>':''}
      <div id="frameText"></div>`
    try{
      if(scrub&&!this.stream.details.has(n.id+'@'+n.version)){
        await new Promise(resolve=>setTimeout(resolve,60))
        if(token!==this.inspection)return
      }
      const r=await this.stream.detail(n,()=>token===this.inspection)
      if(token!==this.inspection)return
      // Inspect at most 100 links. Avoid serializing an entire dense field
      // merely to decide which of this one revision's pins are clickable.
      const visible=new Set()
      if(n.outgoing)for(const e of this.result.edges)if(e.source===n.id){
        visible.add(JSON.stringify([e.type,e.to,e.version]))
        if(visible.size===n.outgoing)break
      }
      const pin=e=>{
        const target=this.nodes.get(e.to)
        const here=visible.has(JSON.stringify([e.type,e.to,e.version]))
        const extra=here?(target.version!==e.version?' · shows v'+target.version:''):' · outside frame'
        return `<button class="timePin" ${here?'data-jump="'+e.to+'"':'disabled'}><strong>${E(e.to)} · v${e.version}</strong><small>${E(e.type)}${extra}</small></button>`
      }
      $('frameText').innerHTML=`
        ${r.reviewInvalid?'<div class="frameWarn">Review binding is invalid in this revision or its history.</div>':''}
        <p>${E(r.body)}${r.long?'…':''}</p>
        <button data-open="${n.id}" data-rev="${n.version}" class="thin">Open v${n.version} in live workspace ${this.icon('arrow-right')}</button>
        <h3>Inputs · ${r.count}${n.outside?' · '+n.outside+' outside':''}</h3>
        ${r.links.map(pin).join('')}${r.count>100?'<p>First 100 inputs. Open the revision for all pins.</p>':''}
        <small>${E(n.id)} · ${r.parent?'from v'+r.parent:'original'}<br>${stamp(n.created)}</small>`
    }catch(e){if(token===this.inspection)this.error(e)}
  }
  async leave(id,version){
    if(!this.opened)return
    this.pause();this.ticket++;this.inspection++
    this.stream?.close()
    clearTimeout(this.pendingStatus)
    $('map').inert=false
    $('timePanel').inert=false
    const a=this.app,m=a.mesh
    m.seq++;m.viewer=null;m.identity=null;m.orbit.close()
    this.live=this.result=this.nodes=null
    this.ids=[];this.positions.clear();this.revisionCount=0
    $('frameDetail').replaceChildren()
    $('reelList').replaceChildren()
    this.delta.clear()
    a.field.enabled=this.previous.field
    // A stale, failed or delayed return must never leave a frame on the live canvas.
    $('threads').replaceChildren();$('vertices').replaceChildren()
    a.field.clear()
    m.points.clear();m.wires=[];m.allPoints=[]
    m.orbit.erase()
    this.placeholder.replaceWith($('map'))
    // Closing the modal exposes the live inspector immediately. Do not let
    // the previous revision's buttons act while this return is unresolved.
    if(id)a.invalidatePanel()
    const panel=a.panelSeq
    this.room.close()
    const next=this.ticket
    const g=await a.api({action:'generation',withSnapshot:true})
    if(next!==this.ticket||this.opened)return
    const changed=g.generation!==this.expected||g.snapshot!==this.stream.identity.snapshot
    if(id&&!changed&&panel===a.panelSeq){
      a.lock=null;a.inspector=true;a.reset()
      return a.load(id,true,false,version,{source:this.stream.identity.snapshot})
    }
    if(changed||a.data.lock!==a.lock||
      a.inspector&&$('panel').getAttribute('aria-busy')==='true'){
      await a.load(null,true,!changed)
      if(changed)this.notify('Workspace changed during playback. Showing the refreshed selection.')
      return
    }
    try{await a.draw(true)}catch(e){
      if(!this.opened)await a.load(null,true,true)
      return
    }
    if(next!==this.ticket||this.opened)return
    const p=this.previous
    if(m.spatial===p.spatial&&m.el.clientWidth===p.width&&m.el.clientHeight===p.height){
      m.x=p.x;m.y=p.y;m.scale=p.scale
      m.orbit.pivot=p.pivot;m.orbit.home=p.home
      m.orbit.yaw=p.yaw;m.orbit.pitch=p.pitch;m.orbit.radius=p.radius
      $('peel').value=p.peel
      m.transform()
    }
    $('exploreTime')?.focus({preventScroll:true})
  }
}
