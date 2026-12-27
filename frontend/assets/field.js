import {Captions} from './captions.js'
import {Detail} from './detail.js'
// The overview groups positions without merging evidence identities.
const $=id=>document.getElementById(id)
const clamp=(n,lo,hi)=>Math.min(hi,Math.max(lo,n))
const LIMIT=2100
const SPOT=420

// A bounded atlas of aggregate-only symbols. Inputs are shape and paint,
// never records or coordinates. Each icon is independent of its members.
function hexagon(s,dpi,ink,bg,alert){
  const tile=document.createElement('canvas'),u=s+2,t=s*.866
  tile.width=tile.height=Math.ceil(2*u*dpi)
  const c=tile.getContext('2d')
  c.setTransform(tile.width/(2*u),0,0,tile.height/(2*u),tile.width/2,tile.height/2)
  c.moveTo(0,-s)
  c.lineTo(t,-s/2);c.lineTo(t,s/2);c.lineTo(0,s)
  c.lineTo(-t,s/2);c.lineTo(-t,-s/2);c.closePath()
  if(s!==Detail.halo){c.fillStyle=bg;c.fill()}
  c.strokeStyle=ink;c.lineWidth=alert?2:1.25;c.stroke()
  // On a shared center keep the middle clear. Shift the symbol into
  // the gap between the record and the outer boundary.
  if(s===Detail.halo)c.translate(0,-23.25)
  const arm=s===Detail.halo?2.25:Math.min(3,s*.4)
  c.beginPath()
  if(alert){
    // An exclamation mark also distinguishes warnings without color.
    c.moveTo(0,-arm-.6);c.lineTo(0,arm-2)
    c.moveTo(0,arm-.65);c.lineTo(0,arm+.85)
  }else{
    c.moveTo(-arm,0);c.lineTo(arm,0)
    c.moveTo(0,-arm);c.lineTo(0,arm)
  }
  c.stroke()
  return tile
}

// Many tiny images incur high per-call cost. Above the batch threshold,
// rasterize the visible spheres into short transparent strips. A pixel stores
// the frontmost point index. Disjoint strips need no shared depth state.
class SphereStrip{
  constructor(width,height){
    this.layer=document.createElement('canvas')
    this.layer.width=width;this.layer.height=height
    this.drawer=this.layer.getContext('2d')
    this.image=this.drawer.createImageData(width,height)
    this.rgba=new Uint32Array(this.image.data.buffer)
    this.owner=new Uint32Array(width*height)
    this.palette={}
  }
  // Sample the same two-circle gradient as Canvas without reading pixels
  // from a browser canvas. A radius t has its center at (1−t) times the
  // light offset. Solve for t at the center of each material texel.
  material(colors,key){
    const {x,y}=key,a=1-x*x-y*y
    for(const role of Object.keys(colors)){
      const stops=Captions.stops(colors[role])
      const rgba=new Uint8ClampedArray(32*32*4)
      this.palette[role]=new Uint32Array(rgba.buffer)
      for(let i=0;i<32*32;i++){
        const u=(i%32+.5)/16-1-x,v=((i>>5)+.5)/16-1-y
        const b=x*u+y*v,t=Math.min(1,(b+Math.sqrt(b*b+a*(u*u+v*v)))/a)
        let j=1
        while(t>stops[j][0])j++
        const [lo,l]=stops[j-1],[hi,h]=stops[j],k=(t-lo)/(hi-lo)
        for(let c=0;c<3;c++)rgba[4*i+c]=l[c]+k*(h[c]-l[c])
        rgba[4*i+3]=255
      }
    }
  }
  paint(ctx,marks,m,dpi,colors,key){
    const shade=[key.x,key.y,...Object.values(colors)].join('|')
    if(this.shade!==shade){
      this.material(colors,key)
      this.shade=shade
    }
    const {width,height}=this.image,rgba=this.rgba,alpha=this.image.data,owner=this.owner
    ctx.save()
    ctx.setTransform(1,0,0,1,0,0)
    for(let y0=0;y0<ctx.canvas.height;y0+=height){
      const rows=Math.min(height,ctx.canvas.height-y0)
      rgba.fill(0);owner.fill(0)
      for(let i=0;i<marks.length;i++){
        const p=marks[i],r=p.radiusOnScreen*dpi
        const y=(m.y+p.y)*dpi-y0-.5,edge=r+.5
        if(y+edge<0||y-edge>=rows)continue
        const x=(m.x+p.x)*dpi-.5
        const top=Math.max(0,Math.ceil(y-edge)),bottom=Math.min(rows-1,Math.floor(y+edge))
        const left=Math.max(0,Math.ceil(x-edge)),right=Math.min(width-1,Math.floor(x+edge))
        const inside=Math.max(0,r-.5)**2,sq=edge*edge,factor=16/r
        const colors=this.palette[p.node.role]
        for(let v=top;v<=bottom;v++){
          const dy=v-y,offset=v*width
          for(let u=left;u<=right;u++){
            const dx=u-x,d=dy*dy+dx*dx
            if(d>=sq)continue
            const at=offset+u,prev=owner[at]
            if(prev&&marks[prev-1].d>=p.d)continue
            owner[at]=i+1
            const rim=d>inside
            const k=d>=r*r?15.99/Math.sqrt(d):factor
            rgba[at]=colors[((dy*k+16)|0)*32+((dx*k+16)|0)]
            if(rim)alpha[4*at+3]=255*(edge-Math.sqrt(d))
          }
        }
      }
      this.drawer.putImageData(this.image,0,0)
      ctx.drawImage(this.layer,0,0,width,rows,0,y0,width,rows)
    }
    ctx.restore()
  }
}

export class Field {
  constructor(app){
    this.app=app
    this.enabled=false
    this.active=false
    this.cache=null
    this.edges=[]
    this.excerpts=new Map()
    $('browseField').onclick=()=>this.browse()
    $('closeNearby').onclick=()=>$('nearby').close()
    $('canvas').addEventListener('keydown',e=>{
      if(this.active&&e.key.toLowerCase()==='g'&&!e.metaKey&&!e.altKey&&!e.ctrlKey){
        e.preventDefault();this.browse()
      }
    })
    this.button=$('fullField')
    this.button.onclick=()=>{
      this.enabled=!this.enabled
      if(this.app.time.opened)this.app.time.seek(this.app.time.index,false,true)
      else this.app.draw(true)
    }
  }
  toggle(allowed){
    if(!allowed)this.unload()
    this.button.hidden=!allowed
    this.button.setAttribute('aria-pressed',this.enabled&&allowed)
    return this.enabled&&allowed
  }
  unload(){
    clearTimeout(this.wait)
    this.pending?.abort()
    this.pending=null
    this.excerpts.clear()
    this.signature=''
    this.missed=false
    $('fieldReadout').dataset.excerpts='0'
  }
  // Keep only what is captioned now. An exact-version excerpt never changes
  // its box size, priority or hit target as the network responds.
  enrich(points){
    if(!points.length){
      if(this.signature)this.unload()
      return
    }
    const a=this.app
    const keys=points.map(p=>[p.id,p.node.version])
    const signature=JSON.stringify(keys)
    if(signature===this.signature)return
    this.signature=signature
    clearTimeout(this.wait)
    this.pending?.abort()
    this.pending=null
    this.missed=false
    for(const p of this.excerpts.keys())if(!points.includes(p))this.excerpts.delete(p)
    const missing=points.filter(p=>!this.excerpts.has(p))
    if(!missing.length)return
    const req={action:'captions',snapshot:a.data.snapshot,expected:a.data.generation,
      space:a.space,lock:a.lock,keys:missing.map(p=>[p.id,p.node.version])}
    const job=this.pending=new AbortController()
    this.wait=setTimeout(async()=>{
      try{
        const rows=await a.api(req,job.signal)
        if(this.pending!==job||!this.active||a.data.snapshot!==req.snapshot)return
        if(!Array.isArray(rows)||rows.length!==missing.length||rows.some(x=>typeof x!=='string'))throw Error('Invalid captions')
        missing.forEach((p,i)=>this.excerpts.set(p,rows[i].replace(/\s+/gu,' ').trim()))
      }catch{
        if(this.pending!==job)return
        this.missed=true
      }finally{
        if(this.pending===job){
          this.pending=null
          if(this.active&&a.page==='mesh'&&!a.mesh.viewer&&a.data.snapshot===req.snapshot)a.mesh.orbit.paint(true)
        }
      }
    },165)
  }
  clear(){
    this.unload()
    this.active=false
    $('browseField').hidden=true
    $('nearby').close()
    this.edges=[]
    this.index=this.selection=this.strip=null
    this.links=this.visible=this.order=[]
    this.bySource=null
    $('fieldReadout').hidden=true
  }
  async show(nodes,edges,reset,live=false){
    this.unload()
    const a=this.app,m=a.mesh
    const seq=++m.seq,lock=live?null:a.lock
    const stamp=JSON.stringify([a.space,a.data.generation,a.data.snapshot,lock])
    let byID=this.cache?.stamp===stamp?this.cache.byID:null
    if(!byID){
      // The entire sweep uses one reference field. Only the latest frame
      // may consume a delayed layout. Share its queue and abort on close.
      const stream=live?a.time.stream:null
      const raw=stream?await stream.layouts.request('field:'+stamp,()=>seq===m.seq,
        ()=>stream.request({action:'field'})):
        await a.api({action:'field',snapshot:a.data.snapshot,expected:a.data.generation,lock})
      if(seq!==m.seq)return
      byID=new Map(raw)
      this.cache={stamp,byID}
    }
    const first=!this.active||this.source!==stamp
    this.source=stamp
    m.hide()
    $('nearby').close()
    this.active=true
    $('browseField').hidden=false
    m.identity=null
    m.points.clear()
    m.allPoints=[];m.wires=[]
    m.defs=m.disks=m.lights=null
    $('threads').replaceChildren();$('vertices').replaceChildren()
    $('overflow').hidden=true
    m.orbit.mode()
    for(const node of nodes){
      const manual=m.placement(node)?.xyz,xyz=manual||byID.get(node.id)
      if(!xyz)throw new Error('Record outside the reference field')
      m.points.set(node.id,{id:node.id,xyz,manual,node,el:m.el,radiusOnScreen:3,deg:node.incoming+node.outgoing})
    }
    this.total=edges.length
    this.selection=null
    this.links=edges
    this.bySource=null
    this.edges=[]
    const stride=Math.max(1,edges.length/LIMIT)
    for(let i=0;i<Math.min(LIMIT,edges.length);i++){
      const e=edges[Math.floor(i*stride)]
      this.edges.push({a:m.points.get(e.source),b:m.points.get(e.to)})
    }
    const rank=a.settings.rank||'review'
    const saved=new Set(a.pins||[])
    const rows=Array.from(m.points.values())
    for(const p of rows){
      const n=p.node
      const warning=n.unsettled||n.risk===1?2:n.risk>1?1:0
      const level=rank==='review'?warning:rank==='role'?(n.role==='Catalyst'?2:n.role==='Active'?1:0):0
      p.score=level*1e6+p.deg
      p.landmark=saved.has(p.id)||saved.has(p.id+'@'+n.version)||!!m.placement(n)?.featured
    }
    this.order=rows.slice().sort((a,b)=>Number(b.landmark)-Number(a.landmark)||b.score-a.score)
    this.order.forEach((p,i)=>{p.priority=i})
    this.index=new Detail(rows)
    $('fieldReadout').hidden=false
    if(first||reset)m.fit()
    else m.transform()
  }
  // Keep references only for this selection. Group by opposite endpoint
  // so even many parallel links to a hidden record cost one frame check.
  incidentFor(key){
    const m=this.app.mesh
    if(this.selection?.key!==key){
      const neighbors=new Map()
      for(const e of this.links)if(e.source===key||e.to===key){
        const p=m.points.get(e.source===key?e.to:e.source)
        let list=neighbors.get(p)
        if(!list)neighbors.set(p,list=[])
        list.push(e)
      }
      this.selection={key,neighbors}
    }
    const rows=[]
    for(const [p,list] of this.selection.neighbors){
      if(p.frame!==this.index.frame)continue
      for(const e of list){
        if(rows.length===SPOT)return {rows,more:true}
        rows.push({a:m.points.get(e.source),b:m.points.get(e.to),stale:e.noCanon||e.drift})
      }
    }
    return {rows,more:false}
  }
  // Refine the background sample locally instead of trying to find a
  // close-up in a stride sample taken at the scale of the entire cube.
  localLinks(marks){
    if(!this.bySource){
      this.bySource=new Map()
      for(const e of this.links){
        let row=this.bySource.get(e.source)
        if(!row)this.bySource.set(e.source,row=[])
        row.push(e.to)
      }
    }
    const inFrame=[],points=this.app.mesh.points
    let checked=0
    for(const a of marks){
      const row=this.bySource.get(a.id)
      if(!row)continue
      for(const id of row){
        if(++checked>12000)return inFrame
        const b=points.get(id)
        if(b.frame!==this.index.frame)continue
        inFrame.push({a,b})
        if(inFrame.length===LIMIT)return inFrame
      }
    }
    return inFrame
  }
  // An on-demand exact list handles coincident points and keyboard users.
  // Take the membership from the displayed frame, including grouped records.
  browse(cell=null){
    const a=this.app,m=a.mesh,index=this.index,dialog=$('nearby')
    if(!this.active||!index||dialog.open||m.viewer&&$('reelBody').getAttribute('aria-busy')==='true')return
    m.viewer?.pause()
    const all=this.order.filter(p=>cell?index.marker(p)===cell:!!index.marker(p))
    const query=$('nearQuery'),list=$('nearRows'),prev=$('nearPrev'),next=$('nearNext')
    $('nearTitle').textContent=cell?'Group members':'Visible records'
    let matches=all,start=0
    const render=()=>{
      const end=Math.min(start+30,matches.length)
      $('nearCount').textContent=(end?(start+1)+'–'+end+' of '+matches.length:'No matches')+
        ' · '+all.length+' in '+(cell?'group':'view')+' when opened · includes grouped points'
      prev.disabled=!start;next.disabled=end===matches.length
      list.replaceChildren()
      for(const p of matches.slice(start,end)){
        const n=p.node,b=document.createElement('button')
        b.className='option'
        b.setAttribute('aria-current',p.id===m.key?'true':'false')
        const title=document.createElement('strong'),meta=document.createElement('small')
        title.textContent=n.title
        meta.textContent=p.id+' · v'+n.version+' · '+n.role+(p.manual?' · Fixed':'')+
          (n.unsettled?' · No canon':n.risk===1?' · Review':n.risk>1?' · Indirect':'')
        b.append(title,meta)
        b.onclick=()=>{
          dialog.close()
          if(this.active&&this.index===index&&m.points.get(p.id)===p)m.select(p.id)
        }
        list.append(b)
      }
      list.scrollTop=0
    }
    prev.onclick=()=>{start-=30;render();list.firstChild?.focus()}
    next.onclick=()=>{start+=30;render();list.firstChild?.focus()}
    query.value=''
    query.oninput=()=>{
      const term=query.value.trim().toLowerCase()
      matches=term?all.filter(p=>p.id.toLowerCase().includes(term)||p.node.title.toLowerCase().includes(term)):all
      start=0;render()
    }
    dialog.onclose=()=>{
      if(dialog.open)return // A delayed close must not empty a new session.
      list.replaceChildren()
      prev.onclick=next.onclick=query.oninput=dialog.onclose=null
      query.value=''
      if(m.el.clientWidth)m.el.focus({preventScroll:true})
    }
    m.orbit.close()
    render()
    dialog.showModal()
    query.focus()
  }
  expand(cell){
    const m=this.app.mesh
    if(!this.active||cell.frame!==this.index.frame||!this.visible.includes(cell))return
    if(m.scale>=48||m.scale>2&&cell.radius<1e-8)return this.browse(cell)
    m.orbit.pivot=null
    const factor=Math.min(2.4,48/m.scale)
    m.scale*=factor
    m.x=m.el.clientWidth/2-cell.x*factor
    m.y=(m.el.clientHeight-55)/2-cell.y*factor
    m.transform()
  }
  paint(ctx,project,r,cut){
    const m=this.app.mesh,w=m.el.clientWidth,h=m.el.clientHeight
    const css=getComputedStyle(document.documentElement)
    const get=name=>css.getPropertyValue('--'+name).trim()
    const colors={Seed:get('seed'),Active:get('active'),Catalyst:get('catalyst')}
    const warn=get('warn'),bg=get('map'),ink=get('ink')
    const count=m.points.size
    const large=count>650
    const size=clamp(25/Math.sqrt(count+5),1.55,4.6)*Math.pow(m.scale,.35)
    const selected=m.points.get(m.key)
    const detail=this.app.settings.detail||'auto'
    // Sparse, disconnected records often need direct picking more than
    // aggregation. Link density and a narrow viewport lower the threshold.
    const dense=count+Math.min(this.total,count*3)*.5>Math.min(4000,Math.max(2400,w*h/182))
    const adaptive=detail==='always'||(detail==='auto'&&large&&dense)
    // Tighten the projected grouping radius through the final two octaves.
    // A hard switch at 48× used to swap entire layers on the last wheel tick.
    // At the stop, activation of a remaining group opens its exact list.
    const wide=clamp(Math.min(w,h)*.078,32,65)
    const closeRadius=clamp(size*2,3,20)
    const t=clamp((m.scale-12)/36,0,1)
    const index=this.index
    // Use the occupied box center, independent of pan, clipping, selection
    // and role. Equal-sized patches then resolve in rings on a regular grid.
    // Ease out most strongly at the center. Every patch uses the same
    // limits and stays on its curve all the way to the stop.
    const refine=adaptive&&t>0?cell=>{
      const {center,radius}=index.root
      const [x,y,z]=cell.center
      const distance=radius?Math.hypot(x-center[0],y-center[1],z-center[2])/radius:0
      const phase=1-Math.pow(1-t,4-3*Math.min(1,distance))
      return wide*(1-phase)+closeRadius*phase
    }:null
    const {marks,groups:cells,on,inDepth,visited,culled}=index.plan(project,r,-m.x,-m.y,w,h,cut,selected,adaptive?wide:0,refine)
    this.visible=cells.length?marks.concat(cells):marks
    const focused=selected?.frame===index.frame
    const peeled=selected&&project(selected.xyz).d>cut
    const candidates=[]
    // Budget only wires between current individual markers.
    const {rows:incident,more}=focused?this.incidentFor(m.key):{rows:[],more:false}
    const related=new Set()
    for(const e of incident){related.add(e.a);related.add(e.b)}
    for(const p of marks){
      const weight=1+Math.min(.55,Math.sqrt(p.deg)/10)
      const cue=p===selected?1.6:related.has(p)?.65:0
      p.radiusOnScreen=clamp(size*p.mag*weight+cue,p===selected?4.5:1.2,7)
    }
    if(focused)candidates.push(selected)
    for(const p of related)if(p!==selected)candidates.push(p)
    // For a sparse view, rank only what is drawn. The same unique ordinal
    // preserves the label order through either path, including ties.
    const ranked=marks.length<=650&&count>650?marks.slice().sort((a,b)=>a.priority-b.priority):this.order
    for(const p of ranked){
      if(candidates.length>=650)break
      if(p.frame===index.frame&&p!==selected&&!related.has(p))candidates.push(p)
    }
    ctx.save()
    const draw=(e,arrows)=>{
      const {a,b}=e
      if(a===b){
        ctx.moveTo(a.x+7,a.y-7);ctx.arc(a.x,a.y-7,7,0,Math.PI*2);return
      }
      ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y)
      if(!arrows)return
      const len=Math.hypot(b.x-a.x,b.y-a.y)
      if(len<26)return
      const x=(b.x-a.x)/len,y=(b.y-a.y)/len
      const u=a.x+x*len*.64,v=a.y+y*len*.64
      ctx.moveTo(u-4*x-2.5*y,v-4*y+2.5*x)
      ctx.lineTo(u,v);ctx.lineTo(u-4*x+2.5*y,v-4*y-2.5*x)
    }
    ctx.strokeStyle=get('sky');ctx.lineWidth=large?.72:.93
    const local=m.scale>=3&&this.total>LIMIT&&cells.length===0&&marks.length<count*.65
    const links=local?this.localLinks(marks):this.edges
    ctx.globalAlpha=clamp(11/Math.sqrt(links.length+1),.115,.35)
    ctx.beginPath()
    for(const e of links){
      if(e.a.frame!==index.frame||e.b.frame!==index.frame||e.a===selected||e.b===selected)continue
      draw(e,false)
    }
    ctx.stroke()
    ctx.lineWidth=large?1.6:1.4
    ctx.globalAlpha=clamp(7/Math.sqrt(incident.length+1),.32,1)
    for(const stale of [false,true]){
      ctx.strokeStyle=stale?warn:get('mint')
      ctx.setLineDash(stale?[3,4]:[])
      ctx.beginPath()
      for(const e of incident)if(!!e.stale===stale)draw(e,incident.length<=60)
      ctx.stroke()
    }
    ctx.setLineDash([])
    const accent=get('sky')
    const flags=m.viewer?.delta.flags,changes=new Map()
    if(flags?.size)for(const [id] of flags){
      const p=m.points.get(id),g=p&&index.marker(p)
      if(g?.count)changes.set(g,(changes.get(g)||0)+1)
    }
    const ring=focused?Math.max(5,Math.max(8,selected.radiusOnScreen+4)*Math.min(1,Math.sqrt(m.scale))):0
    // Radius buckets 4–12 and one halo, with or without an alert. At most
    // twenty backing tiles, discarded together on palette or DPI change.
    const dpi=Math.min(2,globalThis.devicePixelRatio||1)
    const palette=[accent,bg,warn,dpi].join('|')
    if(this.palette!==palette){this.palette=palette;this.tiles=new Map()}
    ctx.globalAlpha=1
    for(const g of cells){
      g.el=m.el
      g.changed=changes.get(g)||0
      if(focused&&Math.hypot(g.x-selected.x,g.y-selected.y)+g.radiusOnScreen<ring+12)
        g.radiusOnScreen=Detail.halo
      const s=Math.round(g.radiusOnScreen),u=s+2,key=g.flags?-s:s
      let tile=this.tiles.get(key)
      if(!tile){
        tile=hexagon(s,dpi,g.flags?warn:accent,bg,g.flags)
        this.tiles.set(key,tile)
      }
      ctx.drawImage(tile,g.x-u,g.y-u,2*u,2*u)
    }
    if(changes.size){
      ctx.setLineDash([2,3]);ctx.lineWidth=1.5;ctx.strokeStyle=get('lilac');ctx.beginPath()
      for(const g of changes.keys()){
        const s=g.radiusOnScreen+4
        ctx.moveTo(g.x+s,g.y);ctx.arc(g.x,g.y,s,0,Math.PI*2)
      }
      ctx.stroke();ctx.setLineDash([])
    }
    // Paint only resident spheres. The first visible mark wins a depth
    // tie in hit testing. The dense path keeps that pixel owner while
    // the sparse path reverse-sorts to paint that mark last.
    const key=Captions.light(m.orbit)
    const batch=marks.length>650&&ctx.canvas?.width>0&&ctx.canvas.height>0&&
      Object.values(colors).every(color=>/^#[0-9a-f]{6}$/i.test(color))
    if(batch){
      const width=ctx.canvas.width
      const height=Math.min(ctx.canvas.height,Math.max(1,Math.floor(1048576/width)))
      if(width!==this.strip?.image.width||height!==this.strip?.image.height)this.strip=new SphereStrip(width,height)
      this.strip.paint(ctx,marks,m,dpi,colors,key)
    }else{
      this.strip=null
      const paint=Object.fromEntries(Object.entries(colors).map(([role,color])=>[role,Captions.ramp(color)]))
      const ordered=marks.slice().reverse().sort((a,b)=>a.d-b.d)
      for(const p of ordered)Captions.ball(ctx,p.x,p.y,p.radiusOnScreen,paint[p.node.role],key)
    }
    for(const p of marks)if(p.landmark||p.node.risk===1||p.node.unsettled){
      ctx.strokeStyle=p.node.risk===1||p.node.unsettled?warn:ink
      ctx.lineWidth=1.25
      const x=p.x,y=p.y,s=p.radiusOnScreen+2.8
      ctx.beginPath();ctx.arc(x,y,s,0,2*Math.PI);ctx.stroke()
    }
    if(focused){
      // Selection is an overlay. A hollow reticle leaves an occluding
      // record visible even when it is closer than the current selection.
      const p=selected
      ctx.setLineDash([])
      ctx.beginPath();ctx.arc(p.x,p.y,ring,0,Math.PI*2)
      ctx.lineWidth=4;ctx.strokeStyle=bg;ctx.stroke()
      ctx.lineWidth=1.8;ctx.strokeStyle=colors[p.node.role];ctx.stroke()
    }
    ctx.globalAlpha=1
    const targets=[],labels=[]
    const close=m.scale>=3&&w>=390&&h>=235&&!m.viewer&&this.app.page==='mesh'&&
      this.app.settings.excerpts&&this.app.data.snapshot
    ctx.textAlign='center';ctx.font='530 12px Inter'
    ctx.lineWidth=4;ctx.lineJoin='round';ctx.strokeStyle=bg
    const pref=this.app.settings.labels
    const obstacle=p=>({x:p.x+m.x,y:p.y+m.y,
      r:p===selected?ring+3:p.radiusOnScreen+(p.count||p.landmark||p.node.risk===1||p.node.unsettled?4:1)})
    const planner=new Captions(w,h,this.visible.map(obstacle))
    planner.block(0,0,Math.min(440,w),80)
    planner.block(w-88,0,88,88)
    planner.block(0,h-58,w,58)
    // Add label slots progressively. Crossing a single zoom threshold
    // must not replace the planner or expose a whole new set of titles.
    const cap=Math.min(75,Math.max(4,w*h/42000)*Math.pow(m.scale,.3))
    const initial=Math.min(large?6:12,cap)
    const ordinary=Math.round(initial+(cap-initial)*clamp((m.scale-1)/1.5,0,1))
    planner.limit=pref==='all'?Math.ceil(cap):Math.min(planner.limit,Math.ceil(cap))
    for(const p of candidates){
      if(planner.used>=planner.limit&&p!==selected)break
      if(pref==='none'&&p!==selected)continue
      if(pref!=='all'&&p!==selected&&!related.has(p)&&!p.landmark&&planner.used>=ordinary)continue
      const display=Captions.title(ctx,p.node.title,p.id,12,18)
      const chars=Array.from(display)
      const title=chars.length<=20?display:chars.slice(0,18).join('')+'…'
      const origin=obstacle(p),width=ctx.measureText(title).width
      const spot=planner.place(origin,width,p===selected)||(p===selected&&planner.distant(origin,width))
      if(!spot)continue
      labels.push({p,title,spot})
    }
    // Reserve only free areas for excerpts after fixing all titles.
    // Response timing and the 3× load threshold cannot displace names.
    for(const {p,title,spot} of labels){
      const x=spot.x-m.x,y=spot.y-m.y+4
      if(spot.leader){
        ctx.save();ctx.lineWidth=1;ctx.strokeStyle=accent
        ctx.beginPath();ctx.moveTo(p.x,p.y)
        ctx.lineTo(clamp(p.x,x-spot.w,x+spot.w),clamp(p.y,y-4-spot.h,y-4+spot.h))
        ctx.stroke();ctx.restore()
      }
      // The selected note gets a second chance above its title. Shorten
      // the excerpt before sacrificing a marker or moving any title.
      let xText=x,yText=y,span=0
      if(close&&targets.length<8){
        reserve:for(const half of p===selected?[95,78,62,50,40,32]:[95]){
          for(const dy of p===selected?[20,-20]:[20]){
            for(const dx of p===selected?[0,-half*.75,half*.75]:[0]){
              if(!planner.available(spot.x+dx,spot.y+dy,half,10,spot.box))continue
              planner.block(spot.x+dx-half,spot.y+dy-10,half*2,20)
              xText+=dx;yText+=dy;span=half
              targets.push(p)
              break reserve
            }
          }
        }
      }
      const line=span&&this.excerpts.get(p)
      if(p===selected||line){
        ctx.fillStyle=bg
        ctx.fillRect(x-spot.w,y-14,spot.w*2,20)
      }
      if(line){
        ctx.save();ctx.font='450 11px Inter'
        ctx.fillStyle=bg;ctx.fillRect(xText-span,yText-14,span*2,20)
        ctx.fillStyle=get('muted')||ink
        ctx.beginPath();ctx.rect(xText-span,yText-14,span*2,20);ctx.clip()
        const chars=Array.from(line)
        let text=line
        if(ctx.measureText(line).width>span*2-6){
          let low=0,high=chars.length
          while(high>low+1){
            const mid=(low+high)>>1
            if(ctx.measureText(chars.slice(0,mid).join('')+'…').width>span*2-6)high=mid
            else low=mid
          }
          text=chars.slice(0,low).join('')+'…'
        }
        ctx.fillText(text,xText,yText);ctx.restore()
      }
      ctx.fillStyle=p===selected?colors[p.node.role]:ink
      ctx.strokeText(title,x,y);ctx.fillText(title,x,y)
    }
    ctx.restore()
    $('layerCount').textContent=inDepth+' of '+count+' in depth'
    m.viewer?.delta.marks(ctx,marks)
    this.enrich(targets)
    const sampled=this.total>LIMIT||more
    const info=$('fieldReadout')
    const wireStatus=cells.length?'Grouped links hidden'+(sampled?' · Others sampled':''):
      sampled?'Sampled links':on<count?'Visible links':'All links'
    info.textContent=on+' / '+count+' points in view · '+wireStatus+
      (cells.length?' · '+cells.length+(cells.length===1?' group · ':' groups · ')+marks.length+(marks.length===1?' single':' singles'):'')+
      (this.missed?' · Excerpts unavailable':'')+
      (peeled?' · Selection peeled':selected&&!focused?' · Selection off screen':'')
    Object.assign(info.dataset,{excerpts:this.excerpts.size,localLinks:local?links.length:0,drawn:this.visible.length,resident:marks.length,groups:cells.length,visited,culled})
  }
}
