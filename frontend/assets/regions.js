// Regions is a replacement viewer. The page requests one bounded level, never
// /state. Only camera transforms (not record or hit arrays) survive a descent.
import {Captions} from './captions.js'

const $=id=>document.getElementById(id)
const token=document.querySelector('meta[name=lattice-session]').content
const restricted=document.querySelector('meta[name=lattice-mode]')?.content==='regions-only'
const params=new URLSearchParams(location.search)
const space=params.get('space')??'main'
const canvas=$('graph'), ctx=canvas.getContext('2d')
const clamp=(x,lo,hi)=>Math.min(hi,Math.max(lo,x))
const kinds={root:'Workspace',authored:'Named section',unnamed:'Unnamed section',
  derived:'Derived region',unsectioned:'No section',invalid:'Invalid section',page:'Page'}
const fresh=()=>({scale:1,x:0,y:0,yaw:-.25,pitch:.16})
const cameras=new Map()
const captions=new WeakMap()
const plural=(n,label)=>n+' '+label+(n===1?'':'s')
// Keep ordinary scripts and grapheme joiners. A blank-looking title, bidi
// override or excessive accent stack must never cover another item. This
// projection leaves the source document, including its name, untouched.
function readable(text,fallback){
  return /[\p{Bidi_Control}\u2028\u2029]|\p{M}{9}|^[\p{C}\p{Z}\p{M}\u2800\u3164]+$/u.test(text)
    ?fallback:text
}
function presentation(data){
  const heading=s=>readable(s,'Section title limited')
  return {...data,name:readable(data.name,'Workspace title limited'),title:heading(data.title),
    trail:data.trail.map(p=>({...p,title:heading(p.title)})),
    groups:data.groups.map((g,i)=>({...g,title:readable(g.title,'Section '+(i+1)+' · title limited')})),
    nodes:data.nodes.map(n=>({...n,title:readable(n.title,n.id+' · title limited')}))}
}
let frame, items=[], marks=[], focus=-1, selected=-1, camera=fresh(), drag, pending
let queued=0, lastWheel=-Infinity
let settings
try{
  settings=JSON.parse(localStorage.getItem('lattice.v1.settings'))||{}
}catch{
  settings={}
}
let spatial=settings.projection!=='2d'
let light=settings.theme==='light'
const describe=o=>o.key!==undefined?kinds[o.kind]:o.role+' · v'+o.version+
  (o.unsettled?' · No canon':o.risk===1?' · Review':o.risk>1?' · Indirect':'')
const tint=o=>o.key===undefined?o.role.toLowerCase():({
  authored:'catalyst',page:'seed',derived:'active',invalid:'warn'
})[o.kind]||'muted'
function span(text,style){
  const el=document.createElement('span')
  el.textContent=text
  if(style)el.className=style
  return el
}
function icon(id,style){
  const ns='http://www.w3.org/2000/svg'
  const svg=document.createElementNS(ns,'svg'),use=document.createElementNS(ns,'use')
  svg.setAttribute('aria-hidden','true')
  if(style)svg.setAttribute('class',style)
  use.setAttribute('href','#region-glyph-'+id)
  svg.append(use)
  return svg
}
function editor(record){
  const q=new URLSearchParams({space})
  if(record!==undefined){
    q.set('record',record)
    q.set('snapshot',frame.snapshot)
  }
  return '/?'+q
}
if(restricted){
  $('editor').hidden=$('live').hidden=true
  $('editor').after(span('Read only','restricted'))
}else $('editor').href=editor()
function status(){
  if(pending){$('status').textContent=pending.detail?'Reading revision…':'Opening level…';return}
  $('status').textContent=frame?[plural(frame.groups.length,'region'),plural(frame.nodes.length,'record')+' here',
    plural(frame.edges.length,'local link'),plural(frame.omitted,'other pin')].join(' · '):'No frame loaded'
}
function abort(){
  if(!pending)return
  pending.controller.abort()
  pending=null
  status()
}
function close(){
  if(pending?.detail)abort()
  selected=-1
  $('read').hidden=true
  for(const id of ['role','caption','identity','exposure','excerpt','localLinks'])$(id).replaceChildren()
  $('live').removeAttribute('href')
  for(const row of $('items').children)row.removeAttribute('aria-expanded')
  schedule()
}
function dismiss(){
  $('levels').close()
  $('ancestors').replaceChildren()
  $('sharing').close()
  $('address').value=''
}
function empty(){
  close()
  dismiss()
  $('depth').disabled=true
  cameras.clear()
  frame=null; items=[]; marks=[]; focus=-1; drag=null
  $('items').replaceChildren()
  $('trail').replaceChildren()
  for(const id of ['title','kind','stamp','depth','total','hint']){
    $(id).replaceChildren()
    $(id).removeAttribute('title')
  }
  $('link').disabled=true
  $('up').disabled=true
  $('empty').hidden=true
  camera=fresh()
  draw()
}
function issue(message,retry){
  $('error').textContent=message
  $('retry').hidden=!retry
  $('retry').onclick=retry||null
  $('issue').hidden=false
}
async function request(payload,accept,retry){
  abort()
  $('issue').hidden=true
  $('retry').onclick=null
  const ticket={controller:new AbortController(),detail:payload.action==='timeDetail'}
  pending=ticket
  status()
  const timer=setTimeout(()=>ticket.controller.abort(),20000)
  try{
    const response=await fetch('/api',{method:'POST',signal:ticket.controller.signal,
      headers:{'Content-Type':'application/json','X-Lattice':token},
      body:JSON.stringify({space,lock:null,...payload})})
    const data=await response.json()
    // Checking identity after parsing also covers completed requests racing
    // a subsequent navigation on the same frame.
    if(pending!==ticket)return
    if(response.status===409){
      empty()
      issue('Workspace changed. Reload to start a new snapshot.')
      return
    }
    if(!response.ok)throw Error(data.message||'Unable to open this level.')
    accept(data)
  }catch(error){
    if(pending!==ticket)return
    pending=null
    if(ticket.detail)close()
    issue(ticket.controller.signal.aborted?'Request timed out.':error.message,retry)
  }finally{
    clearTimeout(timer)
    if(pending===ticket)pending=null
    status()
  }
}
function level(key='root',snapshot=frame?.snapshot){
  close()
  if(key!=='root'&&!snapshot){
    issue('This section requires a snapshot. Reload from the root.')
    return
  }
  request({action:'region',snapshot,key},next=>{
    if(next.key!==key||(snapshot&&next.snapshot!==snapshot)){
      empty()
      issue('Unexpected section. Reload from the root.')
      return
    }
    if(frame)cameras.set(frame.key,{...camera})
    camera=cameras.get(key)||fresh()
    const ancestors=new Set(next.trail.map(o=>o.key))
    for(const k of cameras.keys())if(!ancestors.has(k))cameras.delete(k)
    frame=presentation(next)
    items=[...frame.groups,...frame.nodes]
    focus=-1; drag=null
    // Rebuilding the list removes a focused row. Capture intent first,
    // leaving the initial document and an unrelated header control alone.
    const active=document.activeElement
    const navigating=active?.closest('#items,#trail,#levels,#issue')||
      [canvas,$('up'),$('depth'),$('refresh')].includes(active)
    paintLevel()
    draw()
    if(navigating)canvas.focus({preventScroll:true})
  },()=>level(key,snapshot))
}
function up(){
  if(pending&&!pending.detail){abort();return}
  if(frame?.parent!=null)level(frame.parent)
}
function activate(i){
  if(!items[i])return
  const item=items[i]
  if(item.key!==undefined){level(item.key);return}
  close()
  const {snapshot,generation:expected}=frame
  request({action:'timeDetail',regionExcerpt:true,key:frame.key,expected,snapshot,id:item.id,version:item.version},d=>{
    selected=i
    $('read').hidden=false
    $('role').textContent=describe(item)
    $('caption').textContent=item.title
    $('identity').textContent=item.id+' · '+plural(d.count,'pin')
    $('exposure').textContent=[
      item.unsettled?'This record has no agreed version.':'',
      item.risk===1?'A direct input changed or has no chosen version.':
        item.risk>1?'Nearest input warning is '+plural(item.risk-1,'link')+' away in the full graph.':''
    ].filter(Boolean).join(' ')
    const local=i-frame.groups.length
    for(const [axis,name] of [[0,'Local targets'],[1,'Local sources']]){
      const ids=frame.edges.filter(pair=>pair[axis]===local).map(pair=>frame.nodes[pair[1-axis]].id)
      if(ids.length)$('localLinks').append(span(name+' · '+ids.join(', ')))
    }
    $('excerpt').textContent=(d.reviewInvalid?'Invalid assessment binding. ':'')+
      (d.body||'No body text.')+(d.long?'…':'')
    if(!restricted)$('live').href=editor(item.id)
    $('items').children[i].setAttribute('aria-expanded','true')
    $('read').scrollTop=0
    $('close').focus({preventScroll:true})
    schedule()
  },()=>activate(i))
}
function highlight(i){
  if(focus===i)return
  $('items').children[focus]?.classList.remove('hot')
  focus=i
  $('items').children[focus]?.classList.add('hot')
  schedule()
}
function paintLevel(){
  dismiss()
  $('trail').replaceChildren()
  // Bound the tab order independently of depth. The native ancestor
  // selector can still reach every level omitted from this short path.
  const depth=frame.trail.length
  const trail=depth>3?[frame.trail[0],null,frame.trail.at(-1),frame]:[...frame.trail,frame]
  for(const part of trail){
    if($('trail').childElementCount)$('trail').append(icon('chevron-right'))
    if(part===null){
      $('trail').append(span('…','overflow'))
      continue
    }
    const b=document.createElement('button')
    b.title=part.parent===null||part.key==='root'?frame.name:part.title
    b.append(span(b.title))
    b.onclick=()=>level(part.key)
    if(part===frame){
      b.disabled=true
      b.setAttribute('aria-current','page')
    }
    if(part!==frame&&depth>1)b.className='older'
    $('trail').append(b)
  }
  $('trail').scrollLeft=$('trail').scrollWidth
  $('link').disabled=false
  $('up').disabled=frame.parent===null
  $('depth').disabled=!depth
  $('depth').textContent='Level '+depth
  if(depth)$('depth').append(icon('chevron-down'))
  $('kind').textContent=(frame.parent===null?frame.title:kinds[frame.kind])+' · Local layout'
  $('title').textContent=$('title').title=frame.parent===null?frame.name:frame.title
  $('stamp').textContent='g'+frame.generation+' · '+frame.snapshot.slice(0,10)
  $('stamp').title=frame.snapshot
  $('total').textContent=frame.count+' total'
  $('empty').hidden=!!items.length
  $('items').replaceChildren()
  items.forEach((o,i)=>{
    const row=document.createElement('button'),meta=span(''),end=span('','end')
    const group=o.key!==undefined
    row.title=o.title+' · '+describe(o)+(group?' · '+plural(o.count,'record'):' · '+o.id)
    const sub=group?({unnamed:'Blank path segment',unsectioned:'No path assigned',
      invalid:'Check section metadata'})[o.kind]||describe(o):describe(o)+' · '+o.id
    meta.append(span(o.title,'name'),span(sub,'sub'))
    if(group)end.append(span(o.count),icon('chevron-right'))
    else if(o.risk||o.unsettled)end.append(icon(o.risk>1&&!o.unsettled?'route':'circle-alert','warn'))
    row.append(icon(group?'box':'circle-dot',tint(o)),meta,end)
    row.onpointermove=row.onfocus=()=>highlight(i)
    row.onpointerleave=row.onblur=()=>highlight(-1)
    row.onclick=()=>activate(i)
    $('items').append(row)
  })
  $('items').scrollTop=0
}

// Keep the world bounded by reprojecting a local normalized basis at each
// level. No cumulative scale factor or floating point offset across levels.
function projection(w,h){
  const {yaw,pitch,x,y,scale}=camera
  const a=Math.cos(yaw),b=Math.sin(yaw),c=Math.cos(pitch),d=Math.sin(pitch)
  const transform=([u,v,z])=>{
    const depth=a*z-b*u
    const m=spatial?6/(6-depth*c-v*d):1
    return {x:m*(spatial?a*u+b*z:u),y:m*(spatial?c*v-d*depth:v),m}
  }
  const cube=Array.from({length:8},(_,i)=>transform([i&1?1:-1,i&2?1:-1,i&4?1:-1]))
  const extent=axis=>{
    const values=cube.map(q=>q[axis]),lo=Math.min(...values),hi=Math.max(...values)
    return items.length===1?[0,2*Math.max(-lo,hi)]:[(lo+hi)/2,hi-lo]
  }
  const [cx,dx]=extent('x'),[cy,dy]=extent('y')
  const unit=.94*Math.min(w/dx,h/dy)*scale
  return xyz=>{
    const p=transform(xyz)
    return {x:w/2+x+unit*(p.x-cx),y:h/2+y+unit*(p.y-cy),m:p.m}
  }
}
function path(points){
  ctx.beginPath()
  for(const p of points)ctx.lineTo(p.x,p.y)
}
function basis(project,colors){
  ctx.save()
  ctx.strokeStyle=colors.edge
  const z=spatial?-1:0
  const lines=(a,b)=>{path([project(a),project(b)]);ctx.stroke()}
  ctx.globalAlpha=.18
  for(let i=-.8;i<.99;i+=.2){
    lines([i,-1,z],[i,1,z])
    lines([-1,i,z],[1,i,z])
  }
  for(const k of spatial?[-1,1]:[0]){
    ctx.globalAlpha=.34
    for(const t of [-1,1]){
      lines([t,-1,k],[t,1,k])
      lines([-1,t,k],[1,t,k])
      if(spatial)lines([t,k,1],[t,k,-1])
    }
  }
  ctx.restore()
}
function link(a,b,emphasis,colors){
  const dx=b.x-a.x,dy=b.y-a.y,D=Math.hypot(dx,dy)
  ctx.save()
  ctx.globalAlpha=!emphasis&&frame.edges.length>44?.27:1
  ctx.strokeStyle=emphasis?colors.accent:colors.edge
  ctx.lineWidth=emphasis?2:1.5
  ctx.translate(a.x,a.y)
  ctx.beginPath()
  if(a===b){
    ctx.arc(0,-a.r-5,7,0,Math.PI*2)
    ctx.stroke()
  }else if(D>a.r+b.r+4){
    ctx.rotate(Math.atan2(dy,dx))
    const end=D-b.r
    ctx.moveTo(a.r,0)
    ctx.quadraticCurveTo(D/2,8,end,0)
    ctx.stroke()
    if(emphasis||frame.edges.length<=44){
      ctx.translate(end,0)
      ctx.rotate(Math.atan2(-8,end-D/2))
      ctx.beginPath()
      ctx.moveTo(-7,-3.5)
      ctx.lineTo(0,0)
      ctx.lineTo(-7,3.5)
      ctx.fillStyle=ctx.strokeStyle
      ctx.fill()
    }
  }
  ctx.restore()
}
function hexagon(r){
  path(Array.from({length:6},(_,i)=>({x:r*Math.sin(i*Math.PI/3),y:r*Math.cos(i*Math.PI/3)})))
  ctx.closePath()
}
function marker(p,colors,light){
  const o=p.item,r=p.radius,color=colors[tint(o)]
  ctx.save()
  ctx.translate(p.x,p.y)
  ctx.fillStyle=colors.map
  ctx.strokeStyle=color
  if(p.group){
    hexagon(r)
    ctx.fill()
    ctx.fillStyle=color
    ctx.globalAlpha=p.hot?.24:.1
    ctx.fill()
    ctx.globalAlpha=1
    ctx.lineWidth=p.hot?2:1.4
    if(o.kind==='unnamed'||o.kind==='unsectioned')ctx.setLineDash([4,3])
    ctx.stroke()
    if(r>=14){
      hexagon(r+4)
      ctx.lineWidth=1
      ctx.globalAlpha=p.hot?.85:.48
      ctx.stroke()
    }
    ctx.globalAlpha=1
    ctx.font='500 '+clamp(Math.round(r*.55),11,18)+'px Plex,monospace'
    if(ctx.measureText(o.count).width<1.55*r){
      ctx.fillStyle=colors.ink
      ctx.fillText(o.count,0,0)
    }
  }else{
    ctx.beginPath()
    ctx.arc(0,0,r+3,0,Math.PI*2)
    ctx.fill()
    ctx.lineWidth=p.hot?2:1
    if(o.risk||o.unsettled)ctx.strokeStyle=colors.warn
    if(o.risk>1&&!o.unsettled)ctx.setLineDash([2,3])
    ctx.stroke()
    if(spatial)Captions.ball(ctx,0,0,r,Captions.ramp(color),light)
    else{
      ctx.fillStyle=color
      ctx.beginPath()
      ctx.arc(0,0,r,0,Math.PI*2)
      ctx.fill()
    }
  }
  if(p.hot){
    ctx.setLineDash([])
    ctx.lineWidth=1.5
    ctx.strokeStyle=colors.ink
    ctx.beginPath()
    ctx.arc(0,0,r+8,0,Math.PI*2)
    ctx.stroke()
  }
  ctx.restore()
}
function label(p,plan,colors,w){
  ctx.font='550 12px Inter,system-ui,sans-serif'
  const cap=Math.min(176,w*.42)
  let metrics=captions.get(p.item)
  if(metrics?.cap!==cap||metrics.fonts!==document.fonts.status){
    const chars=Array.from(p.item.title)
    let n=Math.min(chars.length,38),title,width
    do{
      title=chars.slice(0,n).join('')+(n<chars.length?'…':'')
      const m=ctx.measureText(title)
      width=Math.max(m.width,2*m.actualBoundingBoxRight,2*m.actualBoundingBoxLeft)
    }while(width>cap&&--n)
    metrics={title,width,cap,fonts:document.fonts.status}
    captions.set(p.item,metrics)
  }
  const {title,width}=metrics
  const spot=plan.place(p,width)
  if(!spot)return
  p.label=spot
  ctx.fillStyle=p.hot?colors.zone:colors.map
  ctx.beginPath()
  ctx.roundRect(spot.x-spot.w,spot.y-spot.h,2*spot.w,2*spot.h,5)
  ctx.fill()
  ctx.fillStyle=p.hot?colors.accent:colors.ink
  ctx.save()
  ctx.clip()
  ctx.fillText(title,spot.x,spot.y)
  ctx.restore()
}
function schedule(){
  if(!queued)queued=requestAnimationFrame(draw)
}
function draw(){
  cancelAnimationFrame(queued)
  queued=0
  const w=canvas.clientWidth,h=canvas.clientHeight,dpr=Math.min(devicePixelRatio,2)
  const width=Math.round(w*dpr),height=Math.round(h*dpr)
  if(canvas.width!==width)canvas.width=width
  if(canvas.height!==height)canvas.height=height
  ctx.setTransform(dpr,0,0,dpr,0,0)
  ctx.clearRect(0,0,w,h)
  marks=[]
  canvas.classList.toggle('point',focus!==-1)
  $('zoom').textContent=Math.round(camera.scale*100)+'%'
  if(!frame||!w||!h)return
  const styles=getComputedStyle(canvas)
  const colors=Object.fromEntries(['ink','edge','map','warn','active','seed','catalyst','muted','accent','zone']
    .map(k=>[k,styles.getPropertyValue('--'+(k==='zone'?'active-bg':k))]))
  // Enter acts on focus. Keep the selected excerpt visible in its own row.
  const current=focus<0?selected:focus
  const pointed=items[current]
  $('hint').textContent=pointed?pointed.title+' · '+(pointed.key?plural(pointed.count,'record'):describe(pointed)):
    frame.groups.length?'Select an outline or zoom into it':'Select a record to inspect'
  const project=projection(w,h)
  basis(project,colors)
  ctx.textAlign='center'
  ctx.textBaseline='middle'
  marks=items.map((item,i)=>({...project(item.xyz),item,i,group:i<frame.groups.length,hot:i===current}))
  for(const p of marks){
    let nearest=Infinity
    for(const other of marks)if(other!==p)nearest=Math.min(nearest,Math.hypot(p.x-other.x,p.y-other.y))
    const radius=p.group?clamp(Math.min(w,h)*camera.scale*.046*p.m,10,49):
      spatial?clamp(Math.sqrt(camera.scale)*5*p.m,3,8):clamp(camera.scale*6*p.m,4,12)
    p.radius=clamp(nearest*.45-4,3,radius)
    p.r=p.radius+8
  }
  const local=marks.slice(frame.groups.length)
  for(const active of [false,true])for(const [a,b] of frame.edges){
    if((local[a].hot||local[b].hot)===active)link(local[a],local[b],active,colors)
  }
  const light=Captions.light(camera)
  const order=[...marks].sort((a,b)=>a.m-b.m||b.i-a.i)
  for(const p of order)marker(p,colors,light)
  const plan=new Captions(w,h,marks)
  plan.limit=marks.length
  for(const p of marks)label(p,plan,colors,w)
}

function hit(x,y){
  let best=Infinity,result=-1
  for(const p of marks){
    if(p.x<0||p.y<0||p.x>canvas.clientWidth||p.y>canvas.clientHeight)continue
    const b=p.label
    if(b&&Math.abs(b.x-x)<=b.w&&Math.abs(b.y-y)<=b.h)return p.i
    const d=Math.hypot(x-p.x,y-p.y)
    if(d<=Math.max(12,p.radius+4)&&(d<best-1e-8||Math.abs(d-best)<1e-8&&p.m>marks[result].m)){
      result=p.i;best=d
    }
  }
  return result
}
function zoom(factor,x,y,i){
  if(!frame||pending&&!pending.detail)return
  const k=clamp(camera.scale*factor,.54,6)
  if(k<.78&&factor<1&&frame.parent!==null){up();return}
  if(k>1.42&&factor>1&&marks[i]?.group){activate(i);return}
  const ratio=k/camera.scale
  const dx=x-canvas.clientWidth/2,dy=y-canvas.clientHeight/2
  camera.x=dx-(dx-camera.x)*ratio
  camera.y=dy-(dy-camera.y)*ratio
  camera.scale=k
  schedule()
}
function step(factor){
  const p=marks[focus]
  zoom(factor,p?.x??canvas.clientWidth/2,p?.y??canvas.clientHeight/2,focus)
}
function fit(){
  camera=fresh()
  highlight(-1)
  schedule()
}
function dimension(use3d){
  spatial=use3d
  $('d3').setAttribute('aria-pressed',spatial)
  $('d2').setAttribute('aria-pressed',!spatial)
  $('turn').hidden=!spatial
  cameras.clear()
  fit()
}
function theme(isLight){
  light=isLight
  document.documentElement.dataset.theme=light?'light':'dark'
  $('theme').replaceChildren(icon(light?'moon':'sun'))
  schedule()
}
function local(e){
  const r=canvas.getBoundingClientRect()
  return [e.clientX-r.x,e.clientY-r.y]
}
canvas.addEventListener('wheel',e=>{
  if(!frame||e.ctrlKey||e.metaKey||!e.deltaY)return
  e.preventDefault()
  const [x,y]=local(e)
  const amount=e.deltaY*(e.deltaMode===1?20:e.deltaMode===2?canvas.clientHeight:1)
  const now=performance.now()
  // Do not tunnel down several levels on the inertia from one scroll.
  if(now-lastWheel<165){lastWheel=now;return}
  const i=hit(x,y)
  highlight(i)
  zoom(Math.exp(-clamp(amount,-200,200)*.0025),x,y,i)
  if(pending&&!pending.detail)lastWheel=now
},{passive:false})
canvas.onpointerdown=e=>{
  if(!e.isPrimary||e.button!==0)return
  canvas.setPointerCapture(e.pointerId)
  const [x,y]=local(e)
  drag={id:e.pointerId,x,y,pan:!spatial||e.shiftKey,start:{...camera},i:hit(x,y)}
}
canvas.onpointermove=e=>{
  if(!e.isPrimary)return
  const [x,y]=local(e)
  if(!drag){highlight(hit(x,y));return}
  if(drag.id!==e.pointerId)return
  const dx=x-drag.x,dy=y-drag.y
  if(!drag.moved&&Math.hypot(dx,dy)<5)return
  drag.moved=true
  highlight(-1)
  if(drag.pan){
    camera.x=drag.start.x+dx
    camera.y=drag.start.y+dy
  }else{
    camera.yaw=drag.start.yaw+dx*.008
    camera.pitch=clamp(drag.start.pitch-dy*.008,-Math.PI/2,Math.PI/2)
  }
  schedule()
}
canvas.onpointerup=e=>{
  if(drag?.id!==e.pointerId)return
  const {i,x,y,moved}=drag
  drag=null
  const [u,v]=local(e)
  if(!moved&&Math.hypot(x-u,y-v)<5)activate(i)
}
canvas.onlostpointercapture=canvas.onpointercancel=e=>{if(drag?.id===e.pointerId)drag=null}
canvas.onpointerleave=()=>highlight(-1)
canvas.setAttribute('aria-describedby','hint')
canvas.onkeydown=e=>{
  if(e.ctrlKey||e.metaKey||e.altKey)return
  if(['ArrowLeft','ArrowRight'].includes(e.key)&&items.length){
    const f=e.key==='ArrowRight'
    highlight(f?(focus+1)%items.length:focus<0?items.length-1:(focus+items.length-1)%items.length)
    $('items').children[focus].scrollIntoView({block:'nearest'})
  }else if(e.key==='Enter'&&!e.repeat)activate(focus)
  else if(e.key==='Backspace'){
    if(!e.repeat)up()
  }else if(e.key==='+'||e.key==='=')step(1.25)
  else if(e.key==='-')step(.8)
  else if(e.key==='0')fit()
  else if(e.key==='Escape'){close();highlight(-1)}
  else return
  e.preventDefault()
}
$('zoom').onclick=$('fit').onclick=fit
$('plus').onclick=()=>step(1.25)
$('minus').onclick=()=>step(.8)
$('d3').onclick=()=>dimension(true)
$('d2').onclick=()=>dimension(false)
$('left').onclick=()=>{camera.yaw-=.25;schedule()}
$('right').onclick=()=>{camera.yaw+=.25;schedule()}
$('theme').onclick=()=>theme(!light)
$('up').onclick=up
$('close').onclick=()=>{close();canvas.focus()}
$('depth').onclick=()=>{
  const ancestors=$('ancestors')
  ancestors.replaceChildren(...frame.trail.map((p,i)=>new Option(
    i+' · '+(i?p.title:frame.name),p.key)))
  $('levels').showModal()
  ancestors.selectedIndex=ancestors.length-1
  ancestors.focus()
}
$('back').onclick=()=>$('levels').close()
$('levels').onclose=()=>$('ancestors').replaceChildren()
$('jump').onclick=()=>{
  const key=$('ancestors').value
  if(!key)return
  $('levels').close()
  level(key)
}
$('ancestors').onkeydown=e=>{
  if(e.key==='Enter'){e.preventDefault();$('jump').click()}
}
$('link').onclick=()=>{
  const {key,snapshot}=frame
  $('address').value=location.origin+'/regions?'+new URLSearchParams({space,key,snapshot})
  $('copied').textContent=''
  $('sharing').showModal()
  $('address').select()
}
$('dismiss').onclick=()=>$('sharing').close()
$('sharing').onclose=()=>{$('address').value=''}
$('copy').onclick=async()=>{
  const value=$('address').value
  let note='Copied'
  try{await navigator.clipboard.writeText(value)}
  catch{note='Select the link and copy it manually.'}
  if(value===$('address').value)$('copied').textContent=note
}
$('help').onclick=()=>$('guide').showModal()
$('done').onclick=()=>$('guide').close()
$('refresh').onclick=$('reset').onclick=()=>{
  abort()
  empty()
  level()
}
new ResizeObserver(schedule).observe(canvas)
document.fonts.ready.then(schedule)
theme(light)
dimension(spatial)
empty()
level(params.get('key')??'root',params.get('snapshot')??undefined)
