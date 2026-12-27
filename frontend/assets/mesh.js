// Local SVG interaction surface. Native Humboldt supplies the ordered positions.
import {Orbit} from './orbit.js'
import {Captions} from './captions.js'
const $ = id => document.getElementById(id)
const sv = (name, props, parent) => {
  const el=document.createElementNS('http://www.w3.org/2000/svg', name)
  for(const [k,v] of Object.entries(props)) el.setAttribute(k,v)
  parent.append(el)
  return el
}
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x))
const unit = p => Math.hypot(p.x,p.y)||1
const gap = (a,b)=>Math.hypot(a.x-b.x,a.y-b.y)
const curve=(a,b,c,t)=>({x:(1-t)**2*a.x+2*t*(1-t)*c.x+t*t*b.x,
                        y:(1-t)**2*a.y+2*t*(1-t)*c.y+t*t*b.y})
const nearCaption=(p,q)=>Math.abs(p.x-q.x)<q.width/2+8 &&
  Math.abs(p.y-q.y-q.captionY+q.size*.35)<q.size*.6+5
function bend(a,b,points,extra) {
  const dx=b.x-a.x, dy=b.y-a.y, d=Math.hypot(dx,dy)||1
  let best,low=Infinity
  const sign=(a.index+b.index)%2===0?1:-1
  const options=extra?[.19,.3,.43]:[.12*sign,-.15*sign,.24*sign,-.27*sign,0,.4,-.4]
  for(let k=0;k<options.length;k++) {
    const z=options[k]*Math.min(1,400/d)
    let score=k*6
    const c={x:(a.x+b.x)/2+dy*z,y:(a.y+b.y)/2-dx*z}
    for(let i=1;i<16;i++){
      const p=curve(a,b,c,i/16)
      for(const q of points) {
        // A node hit costs more than all 15 samples on one caption plus bend preference.
        if(q!==a&&q!==b&&gap(p,q)<21) score+=400
        if(nearCaption(p,q)) score+=24
      }
    }
    if(score<low){low=score;best=c}
    if(!score)break
  }
  return best
}
const measure=document.createElement('canvas').getContext('2d')
function caption(text,id,selected,size=selected?13.5:12,width=108) {
  measure.font=(selected?'680 ':'500 ')+size+'px Inter'
  text=Captions.title(measure,text,id,size,30)
  const chars=Array.from(text).slice(0,30)
  let s=chars.join('')
  while(measure.measureText(s+(s===text?'':'…')).width>width&&s.length){chars.pop();s=chars.join('')}
  if(s!==text)s+='…'
  return [s,measure.measureText(s).width]
}

export class Mesh {
  placement(n){
    return this.app.settings.placements===false?null:this.app.data.placements?.[n.id+'@'+n.version]
  }
  description(p){
    if(!p?.manual)return 'Automatic coordinates'
    return ['X','Y','Z'].map((k,i)=>(this.app.axes?.[i]||k)+' '+p.manual[i]).join(' · ')
  }
  coordinates(p,original){
    if(!!p.xyz!==this.spatial||!this.spatial&&!this.flatBox)return null
    if(this.spatial)return p.xyz
    // A flat drag is a draft. Never clamp an out-of-bounds position into a
    // different statement or reset authored depth while capturing X and Y.
    if(!p.moved&&p.manual)return p.manual
    // Fit can rescale the SVG without changing its layout coordinates.
    // Invert the same extents that generated this point.
    const [width,height]=this.flatBox
    const xyz=[2*(p.x-80)/width-1,2*(p.y-60)/height-1,original?.[2]??0]
    return xyz.every(x=>x>=-1&&x<=1)?xyz:null
  }
  get key(){return this.viewer?this.viewer.key:this.app.key}
  get spatial(){return !!this.viewer||this.app.settings.projection!=='2d'}
  select(id){return (this.viewer||this.app).select(id)}
  constructor(host) {
    this.app=host
    this.el=$('canvas')
    this.world=$('world')
    this.points=new Map()
    this.orbit=new Orbit(this)
    this.wires=[]
    this.seq=0
    this.scale=1
    this.x=this.y=0
    this.pointers=new Map()
    this.el.addEventListener('wheel',e=>{
      // A trackpad pinch can arrive as Ctrl+wheel. Keep browser zoom available.
      if(e.ctrlKey||e.metaKey||!e.deltaY)return
      e.preventDefault()
      const r=this.el.getBoundingClientRect()
      const amount=e.deltaY*(e.deltaMode===1?20:e.deltaMode===2?r.height:1)
      this.zoom(Math.exp(clamp(-amount*.0016,-.6,.6)),e.clientX-r.x,e.clientY-r.y)
    },{passive:false})
    this.el.addEventListener('pointerdown',e=>this.down(e))
    // Our pointer handler opens a sheet. Suppress the compatibility click
    // which could land on a different control in that newly opened sheet.
    this.el.addEventListener('touchend',e=>{if(e.cancelable)e.preventDefault()},{passive:false})
    this.el.addEventListener('pointermove',e=>this.move(e))
    this.el.addEventListener('pointerleave',()=>this.hide())
    for(const type of ['pointerup','pointercancel','lostpointercapture'])this.el.addEventListener(type,e=>this.up(e))
    this.el.addEventListener('dblclick',e=>{if(!this.pick(e))this.fit()})
    this.el.addEventListener('keydown',e=>{
      if(e.ctrlKey||e.metaKey||e.altKey)return
      if(e.key==='Escape')this.orbit.close()
      if(['+','=','-','0'].includes(e.key)){
        e.preventDefault()
        if(e.key==='0')this.fit()
        else this.zoom(e.key==='-'?.8:1.25)
      }
      const v={ArrowLeft:[1,0],ArrowRight:[-1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key]
      if(v&&this.spatial&&e.shiftKey){
        e.preventDefault()
        this.orbit.turn(-v[0]*.18,-v[1]*.18)
        return
      }
      if(v){e.preventDefault();this.x+=v[0]*48;this.y+=v[1]*48;this.transform()}
    })
    new ResizeObserver(()=>{
      if(!this.el.clientWidth||!this.points.size&&!this.spatial)return
      if(this.spatial)this.orbit.resize()
      // Returning from time reparents this SVG. A late observation of the
      // already fitted size must not undo the restored pan and zoom.
      else if(this.flatWidth!==this.el.clientWidth||this.flatHeight!==this.el.clientHeight)this.fit()
    }).observe(this.el)
  }
  stack(p){
    return this.allPoints.filter(q=>q.x===p.x&&q.y===p.y)
  }
  flatPick(e,q){
    // A caption remains a direct target. Nearby centers often fall inside
    // another record's transparent SVG halo. Use the same center for the
    // hint, click, focus and drag, regardless of the SVG paint order.
    const target=this.points.get(e.target.closest('.vertex')?.dataset.node)
    if(target&&e.target===target.label)return target
    let best=null,distance=Infinity
    for(const p of this.points.values()){
      const d=(p.x-q.x)**2+(p.y-q.y)**2
      // A 17 CSS pixel radius encloses a 24 px square at low zoom.
      if(d>=distance||d>Math.max(17/this.scale,p.hitRadius*this.glyph)**2)continue
      best=p;distance=d
    }
    if(!best)return target
    // A depth-only difference has no direction in the plane. Keep an
    // exact keyboard selection and let Shift-click step through the stack.
    const stack=this.stack(best),i=stack.findIndex(p=>p.id===this.key)
    return stack[e.shiftKey?(i+1)%stack.length:Math.max(0,i)]
  }
  pick(e){
    // The last SVG halo painted can cover several nearer node centers.
    // Inverse-map the pointer once and use the same pick for hint and press.
    const matrix=this.world.getScreenCTM()
    if(!matrix)return null
    const q=new DOMPoint(e.clientX,e.clientY).matrixTransform(matrix.inverse())
    if(!this.spatial)return this.flatPick(e,q)
    let best=null,distance=Infinity
    for(const p of this.app.field.active?this.app.field.visible:this.points.values()){
      if(p.off||!p.xyz)continue
      const d=(p.x-q.x)**2+(p.y-q.y)**2
      const target=this.app.field.active?(p.count?12:6):16
      if(d>Math.max(target,p.radiusOnScreen+4)**2)continue
      // At a shared center, Shift-click must reach the enclosing summary.
      // Round trips through the screen CTM can move a coincident center
      // a few ulps. Use depth for that tie, independent of role and order.
      if(Math.abs(d-distance)<1e-10){
        if(e.shiftKey&&!!p.count!==!!best.count){
          if(p.count)best=p
        }else if(p.d>best.d)best=p
      }else if(d<distance){distance=d;best=p}
    }
    return best
  }
  hover(e){
    const p=this.pick(e)
    if(!p){this.hide();return}
    if(p===this.hovered)return
    this.hovered?.el.classList.remove('picked')
    this.hovered=p
    p.el.classList.add('picked')
    this.highlight(p.id)
    this.hint(p)
  }
  down(e){
    if(e.button!==0&&!(this.spatial&&e.button===1))return
    this.hide()
    this.el.setPointerCapture(e.pointerId)
    this.pointers.set(e.pointerId,{x:e.clientX,y:e.clientY})
    const picked=this.pick(e),id=picked?.id
    this.drag={id,yaw:this.orbit.yaw,pitch:this.orbit.pitch,pan:e.shiftKey||e.button===1,x:e.clientX,y:e.clientY,startX:this.x,startY:this.y,p:picked,moved:false}
    // Do not let browser focus jump to a different vertex under the pointer.
    e.preventDefault()
    if(e.pointerType!=='touch')(this.drag.p?.el||this.el).focus({preventScroll:true})
    if(this.drag.p){this.drag.px=this.drag.p.x;this.drag.py=this.drag.p.y}
    this.el.classList.add('grabbing')
    if(this.pointers.size>1){this.drag=null;this.pinch=gap(...this.pointers.values())}
  }
  move(e){
    if(!this.pointers.has(e.pointerId)){
      if(!this.pointers.size&&e.pointerType!=='touch')this.hover(e)
      return
    }
    this.pointers.set(e.pointerId,{x:e.clientX,y:e.clientY})
    if(this.pointers.size>1){
      const [a,b]=this.pointers.values(), r=this.el.getBoundingClientRect(),dist=gap(a,b)
      this.zoom(dist/(this.pinch||dist||1),(a.x+b.x)/2-r.x,(a.y+b.y)/2-r.y)
      this.pinch=dist
      return
    }
    const d=this.drag
    if(!d)return
    const dx=e.clientX-d.x,dy=e.clientY-d.y
    if(!d.moved&&Math.hypot(dx,dy)<5)return
    d.moved=true
    if(this.spatial&&!d.pan){
      this.orbit.turn(d.yaw-this.orbit.yaw+dx*.008,d.pitch-this.orbit.pitch-dy*.008)
      return
    }
    if(this.spatial||!d.p){this.x=d.startX+dx;this.y=d.startY+dy;this.transform();return}
    d.p.moved=true
    d.p.x=d.px+dx/this.scale
    d.p.y=d.py+dy/this.scale
    d.p.el.setAttribute('transform',`translate(${d.p.x} ${d.p.y})`)
    for(const w of this.wires)if(w.a===d.p||w.b===d.p)this.drawWire(w,true)
  }
  up(e){
    if(!this.pointers.has(e.pointerId))return
    this.pointers.delete(e.pointerId)
    const d=this.drag
    this.drag=null
    this.el.classList.remove('grabbing')
    if(!this.spatial&&d?.p&&d.moved){
      for(const w of this.wires)if(w.a===d.p||w.b===d.p)this.drawWire(w)
      this.relabel(true)
      this.app.actions?.notify('Temporary move. Select this record, then Revise → Placement → Use current point to keep it.')
    }
    if(e.type==='pointerup'&&d?.p?.count&&!d.moved){
      const field=this.app.field
      if(e.shiftKey&&field.visible.includes(d.p))field.browse(d.p)
      else if(!d.pan)field.expand(d.p)
      return
    }
    if(e.type==='pointerup'&&d?.id&&!d.moved&&!(this.spatial&&d.pan)&&this.points.get(d.id)===d.p&&!d.p.off&&(!this.app.field.active||d.p.frame===this.app.field.index?.frame))
      this.select(d.id)
  }
  zoom(by,cx=this.el.clientWidth/2,cy=this.el.clientHeight/2) {
    const next=this.spatial?clamp(this.scale*by,.16,this.app.field.active?48:12):clamp(this.scale*by,.07,4.5)
    this.x=cx-(cx-this.x)*next/this.scale
    this.y=cy-(cy-this.y)*next/this.scale
    this.scale=next
    this.transform()
  }
  fit() {
    if(this.spatial)return this.orbit.fit()
    const p=[...this.points.values()]
    const w=this.el.clientWidth,h=this.el.clientHeight
    if(!p.length||!w||!h)return
    this.flatWidth=w;this.flatHeight=h
    const x=p.map(q=>q.x),y=p.map(q=>q.y)
    const left=Math.min(...x)-73,top=Math.min(...y)-45
    const width=Math.max(...x)+73-left,height=Math.max(...y)+55-top
    const banner=$('overflow').hidden?0:$('overflow').offsetHeight+9
    this.scale=clamp(Math.min((w-10)/width,(h-77-banner)/height),.07,1.4)
    this.x=(w-width*this.scale)/2-left*this.scale
    this.y=(h+banner-65-height*this.scale)/2-top*this.scale
    this.transform()
  }
  relabel(force=false){
    const boost=this.spatial?12:clamp(Math.round(11.5/this.scale*10)/10,12,21)
    // Fit tops out at 140%. Beyond that, increase the distance between
    // anchors, keeping each marker, its hit surface and text at fitted size.
    const glyph=this.spatial?1:Math.min(1,1.4/this.scale)
    const thin=this.scale<.66&&this.points.size>29
    const measure=force||this.boost!==boost||this.thinLabels!==thin
    if(!measure&&this.glyph===glyph)return
    this.glyph=glyph
    if(!this.spatial)this.world.style.setProperty('--flat-glyph',glyph)
    this.boost=boost
    this.thinLabels=thin
    for(const p of this.points.values()){
      if(measure){
        const sel=p.id===this.key
        const size=boost+(sel?1.5:0)
        const y=(sel?41:32)+.7*(boost-12)
        const limit=boost>12?Math.min(128,...this.allPoints.filter(q=>q!==p&&Math.abs(q.y-p.y)<size+12)
          .map(q=>Math.max(66,Math.abs(q.x-p.x)-9))):108
        const [title,width]=caption(p.node.title,p.id,sel,size,limit)
        if(!this.spatial&&!p.metrics)for(const part of p.el.children)
          part.style.transform='scale(var(--flat-glyph))'
        p.metrics={width,y,size}
        p.label.style.fontSize=size+'px'
        p.label.textContent=title
        p.label.setAttribute('y',y)
        p.hitRadius=Math.max(sel?24:18,boost*1.28)
        p.hit.setAttribute('r',p.hitRadius)
      }
      p.width=p.metrics.width*glyph
      p.captionY=p.metrics.y*glyph
      p.size=p.metrics.size*glyph
    }
    if(!this.spatial)this.flatLabels()
    if(measure)for(const w of this.wires)if(w.c)this.positionArrow(w)
  }
  flatLabels(){
    // Flat coordinates are fixed. Negotiate space for the captions alone,
    // in the same SVG units as the nodes and the wire-routing checks.
    const mode=this.app.settings.labels,key=this.key
    if(mode!=='auto'){
      for(const p of this.allPoints)p.label.style.display=mode==='none'&&p.id!==key?'none':''
      return
    }
    const pinned=new Set((this.app.pins||[]).map(id=>id.split('@')[0]))
    const priority=p=>p.id===key?5:p.landmark||pinned.has(p.id)?4:p.near?3:
      p.node.unsettled||p.node.risk===1?2:p.node.risk?1:0
    const radius=p=>(p.id===key?24:p.radius+2)*this.glyph
    const boxes=[]
    for(const p of this.allPoints.slice().sort((a,b)=>priority(b)-priority(a))){
      const w=p.width/2+Math.min(5,p.size/2),h=p.size*.66+Math.min(3,p.size/4)
      const gap=Math.max(p.captionY-p.size*.35,radius(p)+h+this.glyph)
      const free=dy=>{
        const cy=p.y+dy
        if(boxes.some(([x,y,a,b])=>Math.abs(p.x-x)<a+w&&Math.abs(cy-y)<b+h))return false
        // Closest point of the text box to each round marker.
        return !this.allPoints.some(q=>{
          const x=Math.max(0,Math.abs(p.x-q.x)-w),y=Math.max(0,Math.abs(cy-q.y)-h)
          return x*x+y*y<radius(q)**2
        })
      }
      const dy=[gap,-gap].find(free)??(p.id===key?gap:null)
      if(dy===null||this.thinLabels&&priority(p)<3){
        p.label.style.display='none'
        continue
      }
      p.label.style.display=''
      p.captionY=dy+p.size*.35
      p.label.setAttribute('y',p.captionY/this.glyph)
      boxes.push([p.x,p.y+dy,w,h])
    }
  }
  transform(){
    if(this.spatial)return this.orbit.paint()
    this.hide()
    this.relabel()
    this.world.setAttribute('transform',`translate(${this.x} ${this.y}) scale(${this.scale})`)
    // Keep high zoom from broadening a link into a band. Only the arrow's
    // local shape scales with the markers. Its position stays on the curve.
    const fixed=this.scale>1
    for(const w of this.wires){
      if(w.fixed!==fixed){
        for(const path of [...w.strokes,w.arrow])path.style.vectorEffect=fixed?'non-scaling-stroke':''
        w.fixed=fixed
      }
      if(w.glyph!==this.glyph){
        const x=4*this.glyph,y=3*this.glyph
        w.arrow.setAttribute('d',`M-${x} -${y} 0 0 -${x} ${y}`)
        w.glyph=this.glyph
      }
    }
    $('scale').textContent=Math.round(this.scale*100)+'%'
  }
  hide(){
    $('hint').hidden=true
    $('hint').textContent=''
    if(this.hovered){
      this.hovered.el.classList.remove('picked')
      this.hovered=null
      this.highlight(this.key)
    }
  }
  hint(p){
    if(this.drag)return
    const el=$('hint'),n=p.node
    el.textContent=p.count?`Unnamed spatial group · ${p.count} record${p.count===1?'':'s'} in view\n${p.flags} with warnings or no canon${p.changed?' · '+p.changed+' comparison marks':''}\n${this.scale>=48||this.scale>2&&p.radius<1e-8?'Select to list members':'Select to zoom · Shift-click to list members'}`:`${n.title} · v${n.version}\n${n.kind} · ${n.role}\n${n.outgoing} inputs · ${n.incoming} incoming links`
    if(p.moved)el.textContent+='\nUnsaved 2D position'
    else if(p.manual)el.textContent+='\nFixed · '+this.description(p)
    if(p.landmark)el.textContent+='\nKept outside groups'
    if(!this.spatial){
      const count=this.stack(p).length
      if(count>1)el.textContent+='\n'+count+' records here · Shift-click the point to cycle'
    }
    el.style.overflow='hidden'
    el.hidden=false
    const r=this.el.getBoundingClientRect()
    const f=this.spatial?1:this.scale, x=p.x*f+this.x,y=p.y*f+this.y
    el.style.left=clamp(x+18,5,r.width-el.offsetWidth-4)+'px'
    el.style.top=clamp(y-el.offsetHeight-15,4,r.height-el.offsetHeight-4)+'px'
  }
  highlight(id){
    if(this.app.field.active)return
    const near=new Set([id])
    for(const w of this.wires){
      const lit=w.a.id===id||w.b.id===id
      w.el.classList.toggle('lit',lit)
      w.el.classList.toggle('faint',!!id&&id!==this.key&&!lit)
      if(lit){near.add(w.a.id);near.add(w.b.id)}
    }
    for(const p of this.points.values()){
      p.near=near.has(p.id)
      const faint=!!id&&id!==this.key&&!p.near
      p.el.classList.toggle('faint',faint)
      if(p.disk)p.disk.style.filter=faint?'saturate(.25) brightness(.7)':''
    }
  }
  selected(){
    if(this.app.field.active)return this.spatial?this.transform():undefined
    for(const p of this.points.values()){
      const selected=p.id===this.key
      p.el.classList.toggle('selected',selected)
      p.el.setAttribute('aria-pressed',selected)
      p.ring.setAttribute('r',selected?23:p.radius+6)
      p.outer.setAttribute('r',selected?17:p.radius)
      p.core.setAttribute('r',selected?11:p.radius-4)
      p.glow.setAttribute('r',selected?30:p.radius+5)
      p.flag.setAttribute('cx',selected?15:p.radius*.8)
      p.flag.setAttribute('cy',selected?-14:-p.radius*.8)
    }
    this.highlight(this.key)
    this.relabel(true)
    this.transform()
  }
  makeNode(p){
    const n=p.node,r=p.radius
    const el=sv('g',{'class':'vertex '+n.role,'data-node':n.id,transform:`translate(${p.x} ${p.y})`,
      'aria-label':`${n.title}, ${n.role}, version ${n.version}${n.risk===1?', needs review':''}`,role:'button',tabindex:0},$('vertices'))
    p.el=el
    p.hit=sv('circle',{fill:'transparent',r:22},el)
    p.glow=sv('circle',{'class':'halo',r:r+5},el)
    p.ring=sv('circle',{'class':'ring',r:r+6},el)
    p.outer=sv('circle',{'class':'outline',r},el)
    if(!this.spatial&&this.points.size<60)sv('circle',{'class':'light',r:r+2},el)
    p.core=sv('circle',{'class':'core',r:r-4},el)
    if(this.spatial){
      // Keep the semantic hit targets in tab order. A separate decorative
      // layer between arrows and labels can now sort by depth on each turn.
      p.glow.style.opacity=p.outer.style.opacity=p.core.style.opacity=0
      p.disk=sv('circle',{fill:'url(#sphere-'+n.role+')'},this.disks)
    }else if(n.role==='Catalyst')sv('path',{'class':'point',d:'M0 -4 4 0 0 4 -4 0Z'},el)
    if(!this.spatial&&n.role==='Seed')sv('circle',{'class':'point',r:2},el)
    p.flag=sv('circle',{'class':'attention',r:n.risk===1||n.unsettled?4.7:0},el)
    p.label=sv('text',{y:32},el)
    el.addEventListener('focus',()=>{
      if(this.drag)return
      this.hide()
      const f=this.spatial?1:this.scale, x=p.x*f+this.x,y=p.y*f+this.y
      if(x<55||y<30||x>this.el.clientWidth-55||y>this.el.clientHeight-95){
        this.x=this.el.clientWidth/2-p.x*f
        this.y=this.el.clientHeight/2-p.y*f
        this.transform()
      }
      this.hint(p)
    })
    el.addEventListener('blur',()=>this.hide())
    el.addEventListener('keydown',e=>{
      if(e.key==='Enter'||e.key===' '){e.preventDefault();this.select(n.id)}
    })
    el.addEventListener('click',e=>{if(!e.detail)this.select(n.id)})
  }
  positionArrow(w,fast=false){
    const {a,b,c,arrow}=w
    if(a===b){
      arrow.setAttribute('transform',`translate(${a.x} ${a.y-53}) rotate(180)`)
      return
    }
    let t=.6
    if(!fast){
      for(const s of [.6,.5,.7,.4,.3,.8,.25,.75,.2]){
        const p=curve(a,b,c,s)
        if(this.allPoints.some(q=>
          nearCaption(p,q)||
          gap(p,q)<(q.id===this.key?29:q.radius+7)))continue
        t=s;break
      }
    }
    const pos=curve(a,b,c,t)
    const angle=Math.atan2((1-t)*(c.y-a.y)+t*(b.y-c.y),(1-t)*(c.x-a.x)+t*(b.x-c.x))*180/Math.PI
    arrow.setAttribute('transform',`translate(${pos.x} ${pos.y}) rotate(${angle})`)
  }
  drawWire(w,fast=false,control=null){
    const {a,b,el,grad}=w
    let c=control?control:fast?{x:(a.x+b.x)/2,y:(a.y+b.y)/2}:bend(a,b,this.allPoints,w.twin)
    let path=`M${a.x} ${a.y} Q${c.x} ${c.y} ${b.x} ${b.y}`
    w.c=c
    if(a===b)path=`M${a.x+6} ${a.y-7} c55 -62 -55 -62 -12 0`
    if(grad){
      for(const [k,n] of [['x1',a.x],['y1',a.y],['x2',b.x],['y2',b.y]])grad.setAttribute(k,n)
    }
    for(const stroke of w.strokes)stroke.setAttribute('d',path)
    this.positionArrow(w,fast)
  }
  makeWire(a,b,stale,twin){
    const i=this.wires.length
    const group=sv('g',{'class':'thread'+(stale?' stale':'')},$('threads'))
    let grad=null
    let stroke=stale?'var(--warn)':`var(--${a.node.role.toLowerCase()})`
    const target=stale?'var(--warn)':`var(--${b.node.role.toLowerCase()})`
    if(!stale&&a!==b&&this.allPoints.length<75&&stroke!==target){
      grad=sv('linearGradient',{id:'grad'+i,gradientUnits:'userSpaceOnUse'},this.defs)
      sv('stop',{offset:0,'stop-color':stroke},grad)
      sv('stop',{offset:1,'stop-color':target},grad)
      stroke=`url(#grad${i})`
    }
    const strokes=[sv('path',{'class':'fiber',stroke},group)]
    if(this.allPoints.length<55&&this.edgeCount<=100){
      const anim=sv('path',{'class':'flow',stroke:target},group)
      anim.style.animationDelay=-(i%13)*.43+'s'
      strokes.push(anim)
    }
    const arrow=sv('path',{'class':'arrow',d:'M-4 -3 0 0 -4 3',stroke:target},group)
    const w={a,b,strokes,arrow,grad,twin,el:group}
    this.wires.push(w)
  }
  detach(){
    // Invalidate pending layout responses before clearing either render path.
    this.seq++
    this.identity=null
    this.hide()
    this.app.field.clear()
    this.drag=null
    this.pointers.clear()
    this.el.classList.remove('grabbing')
    this.points.clear()
    this.allPoints=[];this.wires=[]
    this.defs=this.disks=this.lights=null
    $('threads').replaceChildren();$('vertices').replaceChildren()
    $('axisLegend').textContent=''
    $('locate').disabled=true
    this.orbit.erase()
  }
  async show(nodes,edges,reset=false,hub=null,positions=null){
    if(this.app.field.active){
      reset=true
      this.app.field.clear()
      this.points.clear();this.allPoints=[]
    }
    this.orbit.mode()
    const seq=++this.seq
    const el=this.el
    const ids=nodes.map(n=>n.id)
    const chosen=new Set(ids)
    const pairs=new Map()
    for(const edge of edges){
      if(!chosen.has(edge.source)||!chosen.has(edge.to))continue
      const k=edge.source+' '+edge.to
      if(!pairs.has(k)||edge.drift||edge.noCanon)pairs.set(k,edge)
    }
    const identity=JSON.stringify([this.spatial,nodes,Array.from(pairs),positions,nodes.map(n=>this.placement(n))])
    if(this.identity===identity&&!reset){this.selected();return}
    const xy=positions||(ids.length&&this.spatial?
      await this.app.api({action:'volume',snapshot:this.app.data.snapshot,expected:this.app.data.generation,ids,hub,trail:!!this.app.trail}):
      ids.length?await this.app.api({action:'layout',snapshot:this.app.data.snapshot,ids,hub,trail:!!this.app.trail,
        width:clamp(el.clientWidth,400,3200),height:clamp(el.clientHeight-62,400,3200)}):[])
    if(this.seq!==seq)return
    this.identity=identity
    this.points.clear();this.wires=[];this.hide()
    $('threads').replaceChildren();$('vertices').replaceChildren()
    this.defs=sv('defs',{},$('threads'))
    const dx=Math.max(...xy.map(p=>p[0]))-Math.min(...xy.map(p=>p[0]))
    const dy=Math.max(...xy.map(p=>p[1]))-Math.min(...xy.map(p=>p[1]))
    const stretch=el.clientWidth<510&&dy&&dx?clamp((el.clientHeight-96)*(dx+146)/(el.clientWidth*(dy+100)),1,1.5):1
    if(!this.spatial)this.flatBox=[clamp(el.clientWidth,400,3200)-160,clamp(el.clientHeight-62,400,3200)-120]
    nodes.forEach((n,i)=>{
      const place=this.placement(n),manual=place?.xyz
      const loc=manual&&!this.spatial?
        [80+(manual[0]+1)*this.flatBox[0]/2,
         60+(manual[1]+1)*this.flatBox[1]/2]:null
      const p={id:n.id,xyz:this.spatial?manual||xy[i]:null,index:i,manual,landmark:place?.featured,
        x:loc?loc[0]:xy[i][0],y:loc?loc[1]:xy[i][1]*stretch,node:n,radius:9+Math.min(4,Math.sqrt(n.incoming+n.outgoing)*1.65)}
      this.points.set(n.id,p)
    })
    this.allPoints=Array.from(this.points.values())
    this.edgeCount=pairs.size
    for(const e of pairs.values())this.makeWire(this.points.get(e.source),this.points.get(e.to),e.drift||e.noCanon,pairs.has(e.to+' '+e.source))
    this.disks=this.lights=null
    if(this.spatial){
      this.disks=sv('g',{'aria-hidden':'true','pointer-events':'none','class':'spheres'},$('threads'))
      this.lights=['Seed','Active','Catalyst'].map(role=>{
        const color='--'+role.toLowerCase()
        const paint=sv('radialGradient',{id:'sphere-'+role},this.defs)
        const stops=Array.from({length:5},()=>sv('stop',{},paint))
        return {paint,color,stops}
      })
    }
    for(const p of this.allPoints)this.makeNode(p)
    if(this.spatial){
      if(reset||!this.orbit.radius||!positions)this.orbit.fit(!positions||reset)
      this.selected()
      return
    }
    this.selected();this.fit()
    // Route against the fitted captions, which can grow when the mesh scales down.
    for(const w of this.wires)this.drawWire(w)
  }
}
