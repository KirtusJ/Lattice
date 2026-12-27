import {Captions} from './captions.js'
// Camera is presentation state. Axes are layout coordinates with +Y down.
// Humboldt places records in [-1,1]^3. Camera distance 5 > sqrt(3).
const $=id=>document.getElementById(id)
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x))
const axes=['X','Y','Z']
const origin=[0,0,0]
function grain(){
  let state=328731
  const unit=()=>((state=Math.imul(state,1664525)+1013904223>>>0)/4294967296)*2-1
  return Array.from({length:7000},(_,i)=>Array.from({length:3},
    ()=>i<4100?unit():(unit()+unit()+unit())*(i<5500?.33:.205)))
}
const dust=grain()
const cube=Array.from({length:8},(_,i)=>axes.map((_,d)=>(i>>d)&1?1:-1))
export class Orbit{
  constructor(mesh){
    this.mesh=mesh
    this.canvas=$('spaceDust')
    this.ctx=this.canvas.getContext('2d')
    this.axis=$('orientation').querySelector('canvas').getContext('2d')
    this.reset()
    $('orientation').onclick=()=>{
      const open=$('adjust').hidden
      $('adjust').hidden=!open
      $('orientation').setAttribute('aria-expanded',open)
    }
    $('peel').oninput=()=>this.paint()
    $('locate').onclick=()=>{
      const p=mesh.points.get(mesh.key)
      if(!p?.xyz)return
      this.pivot=p.id
      $('peel').value='0'
      const q=this.frame()(p.xyz)
      mesh.scale=Math.max(mesh.scale,mesh.app.field.active?clamp(Math.sqrt(mesh.points.size)/10,2,13):1.6)
      mesh.x=mesh.el.clientWidth/2-q.x*this.radius*mesh.scale
      mesh.y=(mesh.el.clientHeight-55)/2-q.y*this.radius*mesh.scale
      this.paint()
    }
    $('resetOrbit').onclick=()=>mesh.fit()
    $('frameAngle').onclick=()=>{mesh.scale=1;this.fit(false)}
    for(const b of document.querySelectorAll('[data-turn]')){
      b.onclick=()=>{
        const [x,y]={left:[-1,0],right:[1,0],up:[0,-1],down:[0,1]}[b.dataset.turn]
        this.turn(x*.28,y*.28)
      }
    }
    for(const b of document.querySelectorAll('[data-projection]')){
      b.onclick=()=>{
        if(mesh.app.settings.projection===b.dataset.projection)return
        mesh.app.settings.projection=b.dataset.projection
        mesh.app.applySettings()
      }
    }
    document.addEventListener('pointerdown',e=>{
      if(!e.target.closest('#attitude'))this.close()
    })
  }
  close(){
    $('adjust').hidden=true
    $('orientation').setAttribute('aria-expanded',false)
  }
  reset(){
    this.pivot=null
    this.yaw=-.54
    this.pitch=.32
    $('peel').value='0'
  }
  mode(){
    const active=this.mesh.spatial
    $('map').classList.toggle('volume',active)
    $('locate').hidden=$('attitude').hidden=this.canvas.hidden=!active
    for(const b of document.querySelectorAll('[data-projection]'))
      b.setAttribute('aria-pressed',b.dataset.projection===(active?'3d':'2d'))
    if(!active)this.close()
  }
  turn(dx,dy){
    // After Locate, orbit about the record instead of sending a close-up
    // through the edge of the viewport. Translation stays in CSS pixels.
    const m=this.mesh
    const anchor=this.pivot&&this.pivot===m.key&&m.points.get(this.pivot)?.xyz
    const before=anchor&&this.frame()(anchor)
    this.yaw+=dx
    this.pitch=clamp(this.pitch+dy,-Math.PI/2,Math.PI/2)
    if(!anchor&&this.isFramed())return this.fit(false,this.home.origin)
    if(anchor){
      const after=this.frame()(anchor)
      m.x+=(before.x-after.x)*this.radius*m.scale
      m.y+=(before.y-after.y)*this.radius*m.scale
    }
    this.paint()
  }
  resize(){
    const m=this.mesh,w=m.el.clientWidth,h=m.el.clientHeight
    // A late size delivery after reparenting must keep a fresh pointer hint.
    if(this.lastSize?.[0]===w&&this.lastSize?.[1]===h)return this.paint(true)
    if(!this.lastSize||!m.viewer&&m.scale===1)return this.fit(false)
    const [pw,ph]=this.lastSize
    // A mobile caption can wrap as playback advances. A temporary resize
    // must not erase the user's pan or change the projected scale.
    m.x+=(w-pw)/2;m.y+=(h-ph)/2
    this.lastSize=[w,h]
    this.paint()
  }
  isFramed(){
    const m=this.mesh,f=this.home
    return f&&m.scale===1&&m.x===f.x&&m.y===f.y&&this.radius===f.r
  }
  fit(reset=true,origin=null){
    const m=this.mesh,w=m.el.clientWidth,h=m.el.clientHeight
    if(!w||!h)return
    this.lastSize=[w,h]
    this.pivot=null
    if(reset){this.reset();m.scale=1}
    const top=$('overflow').hidden?0:$('overflow').offsetHeight+14
    const bottom=h<300?44:32
    // Bound the perspective hull. A fitted drag only moves the center or
    // reduces radius if necessary. Re-evaluate from the original pose every
    // turn so a round trip cannot accumulate shrinkage. Pan and zoom opt out.
    const hull=cube.map(this.frame())
    const xs=hull.map(p=>p.x),ys=hull.map(p=>p.y)
    const [l,u,t,v]=[Math.min(...xs),Math.max(...xs),Math.min(...ys),Math.max(...ys)]
    this.radius=Math.max(15,Math.min((w-18)/(u-l),(h-top-bottom-18)/(v-t)))
    if(origin){
      const r=this.radius=Math.min(origin.r,this.radius)
      m.x=clamp(origin.x,9-l*r,w-9-u*r)
      m.y=clamp(origin.y,top+9-t*r,h-bottom-9-v*r)
    }else{
      m.x=w/2-(l+u)*this.radius/2
      m.y=(h+top-bottom)/2-(t+v)*this.radius/2
    }
    const pose={x:m.x,y:m.y,r:this.radius}
    this.home={...pose,origin:origin||pose}
    this.paint()
  }
  frame(){
    const s=Math.sin(this.yaw),c=Math.cos(this.yaw)
    const b=Math.sin(this.pitch),a=Math.cos(this.pitch)
    return ([x,y,z])=>{
      const u=c*x+s*z,v=c*z-s*x
      const d=b*y+a*v
      const k=5/(5-d)
      return {x:k*u,y:k*(a*y-b*v),d,k}
    }
  }
  erase(){
    // Paint leaves the origin at the camera pivot in device-scaled units.
    // Clear the entire backing store even when it was panned off screen.
    const {ctx,canvas}=this
    ctx.save()
    ctx.resetTransform()
    ctx.clearRect(0,0,canvas.width,canvas.height)
    ctx.restore()
  }
  backdrop(project,r){
    const m=this.mesh,w=m.el.clientWidth,h=m.el.clientHeight
    const dpi=Math.min(2,window.devicePixelRatio||1)
    const canvas=this.canvas,ctx=this.ctx
    if(canvas.width!==Math.round(w*dpi)||canvas.height!==Math.round(h*dpi)){
      canvas.width=Math.round(w*dpi);canvas.height=Math.round(h*dpi)
    }
    ctx.setTransform(dpi,0,0,dpi,0,0)
    ctx.clearRect(0,0,w,h)
    ctx.translate(m.x,m.y)
    const light=document.documentElement.dataset.theme==='light'
    const tint=light?'41,96,142':'130,192,240'
    const edge=light?'37,100,146':'109,198,248'
    const alpha=light?1.15:1
    const points=cube.map(project)
    const line=(p,q,width,opacity)=>{
      ctx.lineWidth=width
      ctx.strokeStyle='rgba('+edge+','+opacity*alpha+')'
      ctx.beginPath();ctx.moveTo(p.x*r,p.y*r);ctx.lineTo(q.x*r,q.y*r);ctx.stroke()
    }
    // Grid only on the three away-facing walls. The measuring ticks are in
    // world coordinates and project with the same camera as the records.
    for(let i=0;i<3;i++){
      const v=[0,0,0];v[i]=1
      const sign=project(v).d>0?-1:1
      for(let j=0;j<3;j++)if(j!==i){
        for(let k=1;k<10;k++){
          const a=[-1,-1,-1]
          a[i]=sign;a[j]=k/5-1
          const b=a.slice();b[3-i-j]=1
          line(project(a),project(b),.7,k===5?.18:.085)
        }
      }
    }
    if(m.app.settings.dust&&(!m.app.field.active||!m.points.size)){
      ctx.fillStyle='rgb('+tint+')'
      const empty=m.points.size===0
      const total=empty?dust.length:2600
      for(let i=0;i<total;i++){
        const p=project(dust[i])
        if(p.d>this.cut)continue
        const size=p.k*(i%9===0?1.9:1.05)
        if(empty&&i===5500)ctx.fillStyle=light?'#3047a3':'#a7c8ff'
        ctx.globalAlpha=(empty?.52:i<1900?.30:.19)*p.k
        ctx.fillRect(p.x*r,p.y*r,size,size)
      }
      ctx.globalAlpha=1
    }
    for(let i=0;i<8;i++)for(let axis=0;axis<3;axis++){
      const j=i^(1<<axis)
      if(j<=i)continue
      const p=points[i],q=points[j],z=(p.d+q.d)/2
      line(p,q,1,.35+.155*z)
      for(let n=1;n<10;n++){
        const a=cube[i].slice();a[axis]=n/5-1
        const b=a.slice();b[(axis+1)%3]*=n===5?.947:.973
        line(project(a),project(b),1,.27+z*.09)
      }
    }
    for(const p of points){
      ctx.beginPath()
      ctx.arc(p.x*r,p.y*r,2.1*p.k,0,Math.PI*2)
      ctx.fillStyle='rgba('+edge+','+(.73+.15*p.d)+')';ctx.fill()
    }
    this.compass(project,light)
  }
  compass(project,light){
    const ctx=this.axis
    ctx.setTransform(2,0,0,2,78,78)
    ctx.clearRect(-39,-39,78,78)
    ctx.font='500 10px Plex'
    ctx.textBaseline='middle';ctx.textAlign='center'
    const colors=light?['#704bb4','#855009','#1858a0']:['#c3abff','#ffc47e','#6ebeff']
    const tips=axes.flatMap((_,i)=>[1,-1].map(sign=>{
      const a=origin.slice()
      a[i]=sign
      const p=project(a)
      return {i,sign,d:p.d,x:p.x/p.k*27,y:p.y/p.k*27}
    })).sort((a,b)=>a.d-b.d)
    for(const p of tips){
      ctx.fillStyle=ctx.strokeStyle=colors[p.i]
      ctx.globalAlpha=p.sign===1?1:.4
      ctx.lineWidth=1.25
      ctx.beginPath();ctx.moveTo(0,0);ctx.lineTo(.74*p.x,.74*p.y);ctx.stroke()
      if(p.sign===1)ctx.fillText(axes[p.i],p.x,p.y)
      else {ctx.beginPath();ctx.arc(.74*p.x,.74*p.y,2,0,2*Math.PI);ctx.fill()}
    }
    ctx.globalAlpha=1
  }
  paint(keepHint=false){
    const m=this.mesh
    if(!m.spatial||!m.el.clientWidth||!this.radius)return
    if(!keepHint)m.hide()
    const project=this.frame(),r=this.radius*m.scale
    this.cut=Math.sqrt(3)*(1-Number($('peel').value)/50)
    this.backdrop(project,r)
    m.world.setAttribute('transform','translate('+m.x+' '+m.y+')')
    $('scale').textContent=Math.round(m.scale*100)+'%'
    if(this.pivot!==m.key)this.pivot=null
    $('locate').disabled=!m.points.has(m.key)
    const legend=$('axisLegend'),current=m.points.get(m.key)
    if(legend){
      const caption=current?.manual?'Fixed · '+m.description(current):'Automatic layout · no axis units'
      if(legend.textContent!==caption)legend.textContent=caption
    }
    if(m.app.field.active)return m.app.field.paint(this.ctx,project,r,this.cut)
    const list=[]
    for(const p of m.points.values()){
      if(!p.xyz)continue
      const q=project(p.xyz)
      p.x=r*q.x;p.y=r*q.y;p.d=q.d;p.mag=q.k
      p.off=q.d>this.cut
      p.el.style.display=p.off?'none':''
      if(p.off)continue
      p.el.setAttribute('transform','translate('+p.x+' '+p.y+')')
      const sel=m.key===p.id
      const small=m.points.size>50?.72:m.points.size>26?.86:1
      const a=clamp(q.k*small*Math.sqrt(m.scale),.55,1.35)
      p.el.style.setProperty('--depth',clamp(.87+q.d*.18,.52,1))
      p.el.dataset.depth=q.d.toFixed(4)
      p.el.dataset.xyz=p.xyz.join(',')
      p.radiusOnScreen=clamp(p.radius*a*.46+(sel?1:0),sel?5:2.5,8)
      const d=p.radiusOnScreen
      p.ring.setAttribute('r',d+(sel?5:3))
      p.glow.setAttribute('r',Math.max(12,d+4))
      p.outer.setAttribute('r',d)
      p.core.setAttribute('r',d)
      p.disk.setAttribute('r',d)
      p.disk.setAttribute('cx',p.x)
      p.disk.setAttribute('cy',p.y)
      // A small marker still gets a 32 CSS pixel pointer target.
      p.hit.setAttribute('r',16)
      p.flag.setAttribute('cx',d+3);p.flag.setAttribute('cy',-d-3)
      list.push(p)
    }
    $('layerCount').textContent=list.length+' of '+m.points.size+' in depth'
    const light=Captions.light(this)
    const css=getComputedStyle(document.documentElement)
    for(const lamp of m.lights||[]){
      lamp.paint.setAttribute('fx',.5+light.x/2)
      lamp.paint.setAttribute('fy',.5+light.y/2)
      const color=css.getPropertyValue(lamp.color).trim()
      if(lamp.last===color)continue
      lamp.last=color
      Captions.ramp(color).forEach(([offset,tint],i)=>{
        lamp.stops[i].setAttribute('offset',offset)
        lamp.stops[i].setAttribute('stop-color',tint)
      })
    }
    // Draw far to near. Equal-depth picks prefer the first input record.
    const disks=list.slice().sort((a,b)=>a.d-b.d||b.index-a.index)
    if(m.disks&&(disks.length!==m.disks.childElementCount||disks.some((p,i)=>p.disk!==m.disks.children[i])))
      m.disks.replaceChildren(...disks.map(p=>p.disk))
    m.viewer?.delta.marks(this.ctx,list)
    this.labels(list)
    for(const w of m.wires){
      const {a,b}=w
      w.el.style.display=a.off||b.off?'none':''
      if(a.off||b.off)continue
      const dx=b.x-a.x,dy=b.y-a.y,dist=Math.hypot(dx,dy)||1
      const bend=(w.twin?.20:((a.index+b.index)%2?.082:-.082))*Math.min(1,280/dist)
      const c={x:(a.x+b.x)/2+dy*bend,y:(a.y+b.y)/2-dx*bend}
      m.drawWire(w,true,c)
    }
  }
  labels(list){
    const m=this.mesh,w=m.el.clientWidth,h=m.el.clientHeight,pref=m.app.settings.labels
    const key=m.key,rank=m.app.settings.rank
    const nodes=list.map(p=>({x:p.x+m.x,y:p.y+m.y,r:p.radiusOnScreen+(p.id===key?6:3),p}))
    const planner=new Captions(w,h,nodes)
    planner.block(0,0,150,48)
    planner.block(w-86,0,86,86)
    planner.block(0,h-54,w,54)
    if(!$('overflow').hidden)planner.block(0,0,w,$('overflow').offsetHeight+14)
    const priority=({p})=>{
      const n=p.node
      const review=n.risk===1||n.unsettled||n.spanError
      const score=rank==='links'?Math.min(n.incoming+n.outgoing,100)/5:
        rank==='role'?(n.role==='Catalyst'?20:n.role==='Active'?10:0):review?20:n.risk?10:0
      return (p.id===key?500:0)+(p.landmark?120:0)+(p.near?40:0)+score+p.d
    }
    nodes.sort((a,b)=>priority(b)-priority(a))
    const allowance=Math.ceil(Math.min(w*h/12500,75)*clamp((m.scale-.9)/1.1,0,1))
    let ordinary=0
    for(const q of nodes){
      const p=q.p,selected=p.id===key
      const eligible=selected||pref!=='none'&&
        (pref!=='auto'||m.points.size<=42||p.near||p.landmark||ordinary<allowance)
      const spot=eligible&&planner.place(q,p.width,selected)
      if(spot&&!selected&&!p.near&&!p.landmark)ordinary++
      const force=eligible&&!spot&&pref==='all'
      p.label.style.display=spot||force?'':'none'
      if(p.leader)p.leader.style.display='none'
      if(!spot&&!force)continue
      const x=spot?spot.x-q.x:0,y=spot?spot.y-q.y:q.r+16
      p.label.setAttribute('x',x)
      p.label.setAttribute('y',y+4)
      if(spot?.leader){
        if(!p.leader){
          p.leader=document.createElementNS('http://www.w3.org/2000/svg','line')
          p.leader.setAttribute('stroke','var(--c)')
          p.leader.setAttribute('stroke-opacity','.7')
          p.leader.setAttribute('pointer-events','none')
          p.el.prepend(p.leader)
        }
        p.leader.setAttribute('x2',clamp(0,x-spot.w,x+spot.w))
        p.leader.setAttribute('y2',clamp(0,y-spot.h,y+spot.h))
        p.leader.style.display=''
      }
    }
  }
}
