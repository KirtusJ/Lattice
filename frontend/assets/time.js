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
      if(e.target.closest('input,select,button,#canvas'))return
      if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
        e.preventDefault();this.advance(e.key==='ArrowRight'?1:-1)
      }
    }
    for(const b of this.room.querySelectorAll('[data-axis]'))b.onclick=()=>this.axis(b.dataset.axis)
    $('frame').oninput=e=>this.seek(Number(e.target.value),false,false,true)
    $('toggleDetails').onclick=()=>{
      const m=this.app.mesh,panel=$('timePanel')
      panel.hidden=!panel.hidden
      $('toggleDetails').setAttribute('aria-expanded',!panel.hidden)
      if(!panel.hidden)this.pause()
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
  get max(){return this.mode==='step'?this.edits.length:this.mode==='lock'?this.locks.length:this.ticks.length-1}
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
    this.expected=a.data.generation
    this.locks=a.data.locks
    this.previous={pivot:m.orbit.pivot,field:a.field.enabled,width:m.el.clientWidth,height:m.el.clientHeight,x:m.x,y:m.y,scale:m.scale,yaw:m.orbit.yaw,pitch:m.orbit.pitch,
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
    $('timeTitle').textContent=a.data.name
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
      const [info,live]=await Promise.all([
        a.api({action:'timeIndex',expected:this.expected,lock:null}),this.query({})])
      if(ticket!==this.ticket)return
      this.live=live
      this.edits=info.edits
      const spans=info.spans.flatMap(([v])=>v?[v]:[])
      const boundaries=unique(spans.flat())
      const hi=boundaries.at(-1)??0,lo=boundaries[0]??0
      // Keep small integral ranges continuous. Jump over large unchanged gaps.
      this.stops=hi-lo<=500?Array.from({length:hi-lo+1},(_,i)=>lo+i):
        unique(spans.flatMap(([x,y])=>y<hi?[x,y,y+1]:[x,y]))
      this.hasTime=spans.length>0
      this.ticks=this.stops
      this.axis(a.lock?'lock':this.hasTime?'tick':'step')
    }catch(e){if(ticket===this.ticket)this.error(e)}
  }
  query(params){
    return this.app.api({action:'query',lock:null,expected:this.expected,request:{query:'slice',...params}})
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
    this.pause()
    this.busy(e.message||String(e),true)
    $('frameName').textContent='Unavailable · close to refresh'
    $('frameCount').textContent=''
    $('frameInfo').textContent=''
  }
  axis(mode){
    if(!this.opened||!this.live)return
    this.delta.clear()
    this.mode=mode
    for(const b of this.room.querySelectorAll('[data-axis]'))b.setAttribute('aria-pressed',b.dataset.axis===mode)
    $('worldTick').hidden=mode!=='tick'
    this.ticks=this.stops
    const lock=this.locks.findIndex(l=>l.name===this.app.lock)
    const selected=this.live.nodes.find(n=>n.id===this.app.key)
    const tick=selected?.span?.[0]
    this.seek(mode==='step'?this.max:mode==='lock'&&lock>=0?lock:
      mode==='tick'&&this.app.data.name==='Archipelago'&&tick!==undefined?this.ticks.indexOf(tick):0)
  }
  advance(delta){this.seek(clamp(this.index+delta,0,this.max))}
  async seek(index,auto=false,retain=false,scrub=false){
    if(!auto)this.pause()
    const ticket=++this.ticket,mode=this.mode
    this.inspection++
    this.index=index
    const step=mode==='step',world=mode==='tick'
    const tick=this.ticks[index],lock=this.locks[index]
    const params=step?{step:index}:world?{tick}:lock?{lock:lock.name}:{}
    this.busy('Reading frame…')
    $('frameName').textContent='Reading frame…'
    $('frameCount').textContent=''
    $('frameInfo').textContent=explanation[mode]
    const input=$('frame')
    input.max=this.max;input.value=index
    input.style.setProperty('--progress',this.max?(100*index/this.max)+'%':'0%')
    $('worldTick').value=world?tick:''
    $('earlier').disabled=index===0
    $('later').disabled=index===this.max
    $('playTime').disabled=input.disabled=!this.max
    $('counter').textContent=step?index+' / '+this.max:(index+1)+' / '+(this.max+1)
    try{
      // A fast drag can cross thousands of revisions. Invalidate the
      // previous result immediately, but read only after input settles.
      if(scrub){
        await new Promise(resolve=>setTimeout(resolve,70))
        if(ticket!==this.ticket)return
      }
      const d=await this.query(params)
      if(ticket!==this.ticket)return
      this.result=d
      this.nodes=new Map(d.nodes.map(n=>[n.id,n]))
      this.visiblePins=new Set(d.edges.map(e=>JSON.stringify([e.source,e.type,e.to,e.version])))
      if(!this.nodes.has(this.key))this.key=d.nodes[0]?.id||null
      if(step&&d.event&&!retain)this.key=d.event.id
      this.delta.compare(d)
      await this.plot(ticket)
      if(ticket!==this.ticket)return
      const name=step?(d.event?d.event.title+' · v'+d.event.version:'Before the first revision'):
        world?(this.hasTime?'World tick '+tick:'All records are untimed'):
        lock?lock.name:'Live selection'
      const time=step?d.event?.created:world?null:lock?.created
      $('frameName').textContent=name
      input.setAttribute('aria-valuetext',name)
      $('frameCount').textContent=d.nodes.length+' records · '+d.edges.length+' links'+
        (d.omitted?' · '+d.omitted+' outside':'')
      const errors=d.nodes.filter(n=>n.spanError).length
      $('frameInfo').textContent=(time?stamp(time)+' · ':'')+explanation[mode]+
        (errors?' '+errors+' invalid spans treated as untimed.':'')+
        (world&&!this.hasTime?' Set a range under World time when revising a record.':'')
      this.list()
      this.delta.update(name)
      this.inspect()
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
      const xyz=ids.length?await a.api({action:'volume',expected:this.expected,lock:null,
        ids,hub:dense?ids[0]:null,trail:false}):[]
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
    this.inspection++
    $('frameDetail').replaceChildren()
    const ticket=++this.ticket
    if(this.nodes.size>300)this.list()
    $('reelList').value=id
    try{
      if(!this.app.field.active&&(this.dense||!this.positions.has(id)))await this.plot(ticket,!this.positions.has(id))
      if(ticket!==this.ticket)return
      this.app.mesh.selected()
      this.inspect()
    }catch(e){if(ticket===this.ticket)this.error(e)}
  }
  async inspect(){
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
      const r=await this.app.api({action:'timeDetail',lock:null,expected:this.expected,id:n.id,version:n.version})
      if(token!==this.inspection)return
      const pin=e=>{
        const target=this.nodes.get(e.to)
        const here=this.visiblePins.has(JSON.stringify([n.id,e.type,e.to,e.version]))
        const extra=here?(target.version!==e.version?' · shows v'+target.version:''):' · outside frame'
        return `<button class="timePin" ${here?'data-jump="'+e.to+'"':'disabled'}><strong>${E(e.to)} · v${e.version}</strong><small>${E(e.type)}${extra}</small></button>`
      }
      $('frameText').innerHTML=`<p>${E(r.body)}${r.long?'…':''}</p>
        <button data-open="${n.id}" data-rev="${n.version}" class="thin">Open v${n.version} in live workspace ${this.icon('arrow-right')}</button>
        <h3>Inputs · ${r.count}${n.outside?' · '+n.outside+' outside':''}</h3>
        ${r.links.map(pin).join('')}${r.count>100?'<p>First 100 inputs. Open the revision for all pins.</p>':''}
        <small>${E(n.id)} · ${r.parent?'from v'+r.parent:'original'}<br>${stamp(n.created)}</small>`
    }catch(e){if(token===this.inspection)this.error(e)}
  }
  async leave(id,version){
    if(!this.opened)return
    this.pause();this.ticket++;this.inspection++
    const a=this.app,m=a.mesh
    m.seq++;m.viewer=null;m.identity=null;m.orbit.close()
    this.live=this.result=null
    this.delta.clear()
    a.field.enabled=this.previous.field
    // A stale, failed or delayed return must never leave a frame on the live canvas.
    $('threads').replaceChildren();$('vertices').replaceChildren()
    a.field.clear()
    m.points.clear();m.wires=[];m.allPoints=[]
    m.orbit.ctx.clearRect(-10000,-10000,20000,20000)
    this.placeholder.replaceWith($('map'))
    this.room.close()
    if(id){
      a.lock=null;a.inspector=true;a.reset()
      return a.load(id,true,false,version)
    }
    const next=this.ticket
    const g=await a.api({action:'generation'})
    if(next!==this.ticket||this.opened)return
    if(g.generation!==this.expected||a.data.lock!==a.lock||
      a.inspector&&$('panel').getAttribute('aria-busy')==='true'){
      await a.load(null,true,true)
      if(g.generation!==this.expected)this.notify('Workspace changed during playback. Showing the refreshed selection.')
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
      m.orbit.pivot=p.pivot
      m.orbit.yaw=p.yaw;m.orbit.pitch=p.pitch;m.orbit.radius=p.radius
      $('peel').value=p.peel
      m.transform()
    }
    $('exploreTime')?.focus({preventScroll:true})
  }
}
