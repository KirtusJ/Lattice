// Whole-field level of detail. This is a display index, never a reachability
// index. Every record gets a point. Large link sets are explicitly sampled.
const $=id=>document.getElementById(id)
const clamp=(n,lo,hi)=>Math.min(hi,Math.max(lo,n))
const LIMIT=2100
const SPOT=420

export class Field {
  constructor(app){
    this.app=app
    this.enabled=false
    this.active=false
    this.cache=null
    this.edges=[]
    this.button=$('fullField')
    this.button.onclick=()=>{
      this.enabled=!this.enabled
      if(this.app.time.opened)this.app.time.seek(this.app.time.index,false,true)
      else this.app.draw(true)
    }
  }
  toggle(allowed){
    this.button.hidden=!allowed
    this.button.setAttribute('aria-pressed',this.enabled&&allowed)
    return this.enabled&&allowed
  }
  clear(){
    this.active=false
    this.edges=[]
    this.incident=null
    $('fieldReadout').hidden=true
  }
  async show(nodes,edges,reset,live=false){
    const a=this.app,m=a.mesh
    const seq=++m.seq,lock=live?null:a.lock
    const stamp=JSON.stringify([a.space,a.data.generation,a.data.snapshot,lock])
    let byID=this.cache?.stamp===stamp?this.cache.byID:null
    if(!byID){
      const raw=await a.api({action:'field',snapshot:a.data.snapshot,expected:a.data.generation,lock})
      if(seq!==m.seq)return
      byID=new Map(raw)
      this.cache={stamp,byID}
    }
    const first=!this.active||this.source!==stamp
    this.source=stamp
    m.hide()
    this.active=true
    m.identity=null
    m.points.clear()
    m.allPoints=[];m.wires=[]
    $('threads').replaceChildren();$('vertices').replaceChildren()
    $('overflow').hidden=true
    m.orbit.mode()
    for(const node of nodes){
      const xyz=byID.get(node.id)
      if(!xyz)throw new Error('Record outside the reference field')
      m.points.set(node.id,{id:node.id,xyz,node,el:m.el,radiusOnScreen:3,deg:node.incoming+node.outgoing})
    }
    this.incident=new Map()
    this.truncated=new Set()
    this.edges=[]
    this.total=edges.length
    const stride=Math.max(1,edges.length/LIMIT)
    let cursor=0
    for(let i=0;i<edges.length;i++){
      const e=edges[i],src=m.points.get(e.source),dst=m.points.get(e.to)
      if(!src||!dst)continue
      const w={a:src,b:dst,stale:e.noCanon||e.drift}
      for(const p of src===dst?[src]:[src,dst]){
        if(!this.incident.has(p.id))this.incident.set(p.id,[])
        const rows=this.incident.get(p.id)
        if(rows.length<SPOT)rows.push(w)
        else this.truncated.add(p.id)
      }
      if(i===Math.floor(cursor)){this.edges.push(w);cursor+=stride}
    }
    $('fieldReadout').hidden=false
    if(first||reset)m.fit()
    else m.transform()
  }
  // The context already has the same DPR and translation as the grid.
  paint(ctx,project,r,cut){
    const m=this.app.mesh,w=m.el.clientWidth,h=m.el.clientHeight
    const css=getComputedStyle(document.documentElement)
    const get=name=>css.getPropertyValue('--'+name).trim()
    const colors={Seed:get('seed'),Active:get('active'),Catalyst:get('catalyst')}
    const warn=get('warn'),bg=get('map'),ink=get('ink')
    const count=m.points.size
    const large=count>650
    const size=clamp(28/Math.sqrt(count+5),.8,5.1)*Math.pow(m.scale,.40)
    let on=0,inDepth=0
    const selected=m.points.get(m.key)
    const candidates=[]
    const queue=this.incident.get(m.key)||[]
    const related=new Set()
    for(const e of queue){related.add(e.a);related.add(e.b)}
    const groups=Array.from({length:12},()=>[])
    for(const p of m.points.values()){
      const q=project(p.xyz)
      p.x=r*q.x;p.y=r*q.y;p.d=q.d
      p.off=q.d>cut
      if(p.off)continue
      inDepth++
      p.inView=p.x+m.x>=0&&p.y+m.y>=0&&p.x+m.x<=w&&p.y+m.y<=h
      if(!p.inView)continue
      on++
      p.radiusOnScreen=clamp(size*q.k*(1+Math.min(1,Math.sqrt(p.deg)/6)),.85,9)
      const role=p.node.role==='Active'?0:p.node.role==='Seed'?1:2
      const band=clamp(Math.floor(2+p.d*1.8),0,3)
      groups[role*4+band].push(p)
      if(candidates.length<2000||related.has(p)||p===selected)candidates.push(p)
    }
    ctx.save()
    const draw=(e,arrows)=>{
      const a=e.a,b=e.b
      if(a.off||b.off)return
      if(a===b){ctx.moveTo(a.x+7,a.y-7);ctx.arc(a.x,a.y-7,7,0,Math.PI*2);return}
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
    ctx.globalAlpha=clamp(11/Math.sqrt(this.edges.length+1),.115,.35)
    ctx.beginPath()
    for(const e of this.edges)draw(e,false)
    ctx.stroke()
    ctx.lineWidth=1.4;ctx.globalAlpha=Math.min(.95,5/Math.sqrt(queue.length+1))
    for(const stale of [false,true]){
      ctx.strokeStyle=stale?warn:get('mint')
      ctx.setLineDash(stale?[3,4]:[])
      ctx.beginPath()
      for(const e of queue)if(!!e.stale===stale)draw(e,queue.length<=60)
      ctx.stroke()
    }
    for(let i=0;i<groups.length;i++){
      const points=groups[i]
      if(!points.length)continue
      ctx.fillStyle=colors[points[0].node.role]
      ctx.globalAlpha=(.48+.16*(i%4))*(count>4000&&m.scale<3?.75:1)
      ctx.beginPath()
      for(const p of points){
        const s=p.radiusOnScreen
        ctx.moveTo(p.x+s,p.y);ctx.arc(p.x,p.y,s,0,2*Math.PI)
      }
      ctx.fill()
    }
    ctx.globalAlpha=1
    if(large&&selected&&!selected.off){
      ctx.setLineDash([])
      ctx.lineWidth=1.6
      ctx.globalAlpha=clamp(7/Math.sqrt(queue.length+1),.32,1)
      for(const stale of [false,true]){
        ctx.strokeStyle=stale?warn:get('mint')
        ctx.setLineDash(stale?[4,4]:[])
        ctx.beginPath()
        for(const e of queue)if(!!e.stale===stale)draw(e,queue.length<=60)
        ctx.stroke()
      }
      ctx.setLineDash([]);ctx.globalAlpha=1
    }
    for(const p of related){
      if(p.off||!p.inView)continue
      ctx.beginPath();ctx.arc(p.x,p.y,p.radiusOnScreen+1.5,0,Math.PI*2)
      ctx.fillStyle=colors[p.node.role];ctx.fill()
    }
    if(selected&&!selected.off&&selected.inView){
      const p=selected,c=colors[p.node.role]
      ctx.fillStyle=c;ctx.strokeStyle=c;ctx.setLineDash([])
      const s=Math.max(8,p.radiusOnScreen+4)
      ctx.fillStyle=bg
      ctx.beginPath();ctx.arc(p.x,p.y,s+7,0,Math.PI*2);ctx.fill()
      ctx.fillStyle=c;ctx.lineWidth=2
      ctx.beginPath();ctx.arc(p.x,p.y,s,0,2*Math.PI);ctx.fill()
      ctx.beginPath();ctx.arc(p.x,p.y,s+5,0,2*Math.PI);ctx.stroke()
      ctx.fillStyle=bg;ctx.beginPath();ctx.arc(p.x,p.y,3,0,2*Math.PI);ctx.fill()
    }
    ctx.globalAlpha=1
    const occupied=[]
    ctx.textAlign='center';ctx.font='530 12px Inter'
    ctx.lineWidth=4;ctx.lineJoin='round';ctx.strokeStyle=bg
    const priority=p=>Number(p===selected)*1e7+Number(related.has(p))*1e6+p.deg*5+p.d
    candidates.sort((a,b)=>priority(b)-priority(a))
    const cap=this.app.settings.labels==='none'?1:Math.min(75,Math.max(4,w*h/31000)*Math.sqrt(m.scale))
    for(const p of candidates){
      if(occupied.length>=cap)break
      if(this.app.settings.labels==='none'&&p!==selected)continue
      const label=Array.from(p.node.title)
      const title=label.length<=20?p.node.title:label.slice(0,18).join('')+'…'
      const width=ctx.measureText(title).width/2+4
      const x=p.x,y=p.y+p.radiusOnScreen+(p===selected?25:16)
      if(x+m.x<width||x+m.x>w-width||y+m.y<15||y+m.y>h-36)continue
      if(occupied.some(([a,b,v])=>Math.abs(a-x)<width+v+6&&Math.abs(b-y)<21))continue
      if(selected&&p!==selected&&!selected.off&&Math.abs(x-selected.x)<width+18&&Math.abs(y-selected.y)<24)continue
      if(p!==selected&&m.scale<1.8&&!related.has(p)&&occupied.length>=(large?6:12))continue
      occupied.push([x,y,width])
      if(p===selected){
        ctx.fillStyle=bg;ctx.fillRect(x-width-3,y-14,width*2+6,20)
      }
      ctx.fillStyle=p===selected?colors[p.node.role]:ink
      ctx.strokeText(title,x,y);ctx.fillText(title,x,y)
    }
    ctx.restore()
    $('layerCount').textContent=inDepth+' of '+count+' in depth'
    m.viewer?.delta.marks(ctx,Array.from(m.points.values()))
    const sampled=this.total>LIMIT||this.truncated.has(m.key)
    $('fieldReadout').textContent=on+' / '+count+' points in view · '+(sampled?'Sampled links':'All links')+
      (selected?.off?' · Selection peeled':'')
  }
}
