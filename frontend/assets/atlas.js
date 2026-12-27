// Atlas uses one Euclidean scale. A camera rotation changes only the basis.
// No force solver, catalogue-specific placement, or inferred relationship.
'use strict'
;(()=>{
const $=id=>document.getElementById(id), canvas=$('map'), ctx=canvas.getContext('2d',{alpha:false})
const root=document.documentElement, mobile=()=>innerWidth<=780
const clamp=(v,a,b)=>Math.max(a,Math.min(v,b)), tau=Math.PI*2
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
const add=(a,b)=>a.map((x,i)=>x+b[i]), sub=(a,b)=>a.map((x,i)=>x-b[i])
const mul=(a,b)=>a.map(x=>x*b)
const distance=(a,b)=>Math.hypot(...sub(a.xyz,b.xyz))
const fmt=x=>x===0?'0':Math.abs(x)<0.001||Math.abs(x)>=1e6?x.toExponential(4):Number(x.toPrecision(5)).toLocaleString('en-US',{maximumSignificantDigits:5})
const text=(id,value)=>{$(id).textContent=value}
const press=(id,value)=>$(id).setAttribute('aria-pressed',String(value))
function element(tag,value){
  const el=document.createElement(tag)
  if(value!==undefined)el.textContent=value
  return el
}
const params=new URLSearchParams(location.search), packet=document.querySelector('meta[name=atlas-packet]')
async function openData(){
  if(packet){
    const bytes=Uint8Array.from(atob(packet.content),c=>c.charCodeAt(0))
    return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes))
  }
  const space=params.get('space')||'main'
  $('back').href='/?'+new URLSearchParams({space})
  $('back').hidden=false
  const session=document.querySelector('meta[name=lattice-session]').content
  const response=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-Lattice':session},
    body:JSON.stringify({action:'atlas',space,lock:params.get('lock'),snapshot:params.get('snapshot')})})
  const payload=await response.json()
  if(!response.ok)throw Error([payload.field,payload.message||'Reopen Atlas from the current workspace.'].filter(Boolean).join(' · '))
  return payload
}
function activate(data){
  const records=data.points, unit=data.unit
  if(data.lock)text('back','Live ↗')
  let active=records[0], second=null, hovered=null, items=[], labels=new Map()
  const frameNames=['x','y','z'], identity=[[1,0,0],[0,1,0],[0,0,1]]
  let flat=false, pan=false, yaw=.53, pitch=.53, axes=identity
  let W=1,H=1,dpr=1,cx=0,cy=0, center=[0,0,0], scale=1, initial=1
  let palette={}, dark=true, scheduled=false, flight=null, last=0, stop='overview'
  let mode='', motionOK=matchMedia('(prefers-reduced-motion: reduce)')
  // Translate once, before framing. Keeping the camera in a small local
  // frame preserves neighbouring centres near a large catalogue offset.
  const base=records[0].xyz
  for(const p of records)p.local=sub(p.xyz,base)
  const {groups,membership}=AtlasPlaces.index(records)
  const dense=records.length>300
  let isolated=null,destination=null,foldCount=0,hiddenCount=0
  const planes=AtlasPlane.maps(records), chart=()=>planes.charts[$('plane').selectedIndex]
  for(const spec of planes.charts){
    const label=spec.exact?'True plane':'Projection'
    $('plane').append(new Option(spec.name+' · '+label,spec.key))
  }
  const lower=[Infinity,Infinity,Infinity],upper=lower.map(v=>-v)
  for(const p of records){
    p.local.forEach((x,i)=>{
      lower[i]=Math.min(lower[i],x-(p.radius||0))
      upper[i]=Math.max(upper[i],x+(p.radius||0))
    })
  }
  const midpointWorld=mul(add(lower,upper),.5)
  const extent=Math.max(...sub(upper,lower))||1
  const minimum=Math.max(Number.MIN_VALUE,Number.EPSILON*Math.max(extent)*32)
  // Derive navigation limits from the full sample, independent of the
  // projected span. Looking down a long axis must never reverse the wheel.
  const baseScale=()=>Math.min(W,H)/extent
  const maxScale=()=>Math.min(Math.min(W,H)/minimum,baseScale()*1e7)
  const zoomRange=s=>clamp(s,Math.min(initial*.28,baseScale()*.06),maxScale())
  function basis(){
    if(flat)return chart().axes
    const c=Math.cos(yaw),s=Math.sin(yaw),h=Math.sin(pitch),v=Math.cos(pitch)
    return [[c,s,0],[-s*h,c*h,v],[s*v,-c*v,h]]
  }
  function camera(a){return axes.map(row=>dot(row,a))}
  function project(xyz){
    const [x,y,z]=camera(sub(xyz,center))
    return [cx+x*scale,cy-y*scale,z]
  }
  function shift(x,y){return add(mul(axes[0],x/scale),mul(axes[1],-y/scale))}
  function framing(points){
    const origin=points===records?midpointWorld:points[0].local
    let left=Infinity,right=-Infinity,top=-Infinity,bottom=Infinity,near=Infinity,far=-Infinity
    for(const p of points){
      const [x,y,z]=camera(sub(p.local,origin)),r=p.radius||0
      left=Math.min(left,x-r);right=Math.max(right,x+r)
      top=Math.max(top,y+r);bottom=Math.min(bottom,y-r)
      near=Math.min(near,z);far=Math.max(far,z)
    }
    const aim=add(origin,add(add(mul(axes[0],(left+right)*.5),mul(axes[1],(top+bottom)*.5)),mul(axes[2],(near+far)*.5)))
    const floor=points===records?extent/1000:extent/1e7
    const spanX=Math.max(right-left,floor,minimum)
    const spanY=Math.max(top-bottom,floor,minimum)
    return [aim,Math.min(Math.max(40,W-122)/spanX,Math.max(40,H-183)/spanY)*.91]
  }
  function overview(animate=true){
    if(isolated){isolated=null;panel()}
    destination=null
    axes=basis()
    const [aim,k]=framing(records)
    initial=k
    move(aim,k,'overview',animate)
  }
  function move(aim,k,id='',animate=true){
    k=zoomRange(k)
    stop=id
    flight=null
    if(animate&&$('motion').checked&&!motionOK.matches){
      flight={t:performance.now(),from:center,aim,start:scale,k,duration:430}
    }else{center=aim;scale=k}
    request()
  }
  function advance(now){
    const a=flight
    if(!a)return
    const t=clamp((now-a.t)/a.duration,0,1),u=t*t*(3-2*t)
    scale=a.start*Math.pow(a.k/a.start,u)
    // Linear screen travel avoids losing the target on a long zoom.
    const f=a.k>=a.start?(1-u)*a.start/scale:1-u*a.k/scale
    center=add(a.aim,mul(sub(a.from,a.aim),clamp(f,0,1)))
    if(t===1){center=a.aim;scale=a.k;flight=null}
  }
  function vicinity(){
    const widths=records.map(p=>distance(p,active)).filter(x=>x>0).sort((a,b)=>a-b)
    const radius=Math.max(widths[Math.min(widths.length-1,9)]||extent*.12,(active.radius||0)*2,minimum)
    move(active.local,Math.min(W,H)*.34/radius,'near')
  }
  function closeup(){
    if(!active.radius){move(active.local,scale);return}
    move(active.local,Math.min(W,H)*.246/active.radius,'closeup')
  }
  function pair(animate=true){
    if(!second)return
    initial=framing(records)[1]
    const pair=[active,second],[aim,fit]=framing(pair)
    const room=canvas.getBoundingClientRect(),pad=12
    const avoid=['heading','views','tools','scale','stops','zoom'].flatMap(id=>{
      const r=$(id).getBoundingClientRect()
      if(!r.width||!r.height)return []
      // The ruler and the zoom number change width after a fit.
      const left=id==='zoom'?Math.min(r.left,r.right-98):r.left
      const right=id==='scale'?Math.max(r.right,r.left+(W<460?82:128)):r.right
      return [[left-room.left-pad,r.top-room.top-pad,right-room.left+pad,r.bottom-room.top+pad]]
    })
    if(W>=400&&H>=425)avoid.push([W-122,68,W-14,163])
    const endpoints=pair.map(p=>camera(sub(p.local,aim)))
    // Try the original physical fit first. If a control obscures a
    // centre, step back uniformly. Only the camera changes.
    for(const factor of [1,.96,.91,.85,.78,.7,.6,.5,.4,.3,.2,.1]){
      const k=zoomRange(fit*factor)
      const safe=endpoints.every(([a,b])=>{
        const x=cx+a*k,y=cy-b*k
        return !avoid.some(([l,t,r,u])=>x>=l&&x<=r&&y>=t&&y<=u)
      })
      if(safe){move(aim,k,'pair',animate);return}
    }
    move(aim,fit,'pair',animate)
  }
  function focus(){
    // Carry scale across targets unless the new extent would swallow
    // the viewport. An explicit Focus also recovers excessive wheel zoom.
    const fit=active.radius?Math.min(W,H)*.246/active.radius:scale
    move(active.local,Math.min(scale,fit))
  }
  function zoomAt(f,x=cx,y=cy){
    flight=null;stop=''
    const before=shift(x-cx,y-cy)
    scale=zoomRange(scale*f)
    center=add(center,sub(before,shift(x-cx,y-cy)))
    request()
  }
  function translate(dx,dy){
    flight=null;stop=''
    center=sub(center,shift(dx,dy))
    request()
  }
  function turn(dx,dy){
    flight=null;stop=''
    yaw=(yaw+dx)%tau;pitch=clamp(pitch+dy,-Math.PI/2,Math.PI/2)
    axes=basis();request()
  }
  // A view change and a resize preserve a pending navigation target.
  // Explicit steering (drag, wheel, keys) takes control at the current pose.
  function arrive(){
    if(!flight)return
    center=flight.aim;scale=flight.k;flight=null
  }
  function plane(next){
    arrive()
    const [oldX,oldY]=project(active.local)
    const wasVisible=oldX>=0&&oldX<=W&&oldY>=0&&oldY<=H
    flat=next;axes=basis()
    $('flatPanel').hidden=!flat
    root.classList.toggle('flat',flat)
    const full=planes.charts.find(c=>c.exact)
    text('flatNote',chart().exact?'All centre distances fit this plane.':
      full?'Depth is omitted. Select '+full.name+' to preserve all centre distances.':
      'The full sample spans three dimensions. No flat map preserves all its centre distances.')
    canvas.setAttribute('aria-label',flat?chart().name+' map. Drag to pan. Press slash to find a record.':
      'Metric atlas. Drag to orbit, shift-drag to pan. Press slash to find a record.')
    clearHover();labels.clear()
    document.querySelector('aside').scrollTop=0
    initial=framing(records)[1]
    press('two',flat);press('three',!flat)
    press('pan',pan||flat);$('pan').disabled=flat
    text('hint',flat?chart().name+' map · Drag to pan · Scroll to zoom':'Drag to orbit · Shift + drag to pan · Scroll to zoom')
    if(stop==='overview')overview(false)
    else if(stop==='pair'&&second)pair(false)
    else if(stop==='group'&&destination)frameGroup(destination,false)
    else{
      // If changing projections hides a previously visible selection,
      // retain the scale and restore its centre. Panning stays explicit.
      const [x,y]=project(active.local)
      if(wasVisible&&(x<0||x>W||y<0||y>H))center=active.local
      request()
    }
  }
  function size(){
    const rect=canvas.getBoundingClientRect()
    if(rect.width<=0||rect.height<=0)return
    // Honour a pending destination. A one-pixel resize during a flight
    // must never leave the selected object outside the viewport.
    arrive()
    W=rect.width;H=rect.height;cx=W*.5-8;cy=H*.5+4
    dpr=clamp(devicePixelRatio||1,1,2)
    canvas.width=Math.round(W*dpr);canvas.height=Math.round(H*dpr)
    ctx.setTransform(dpr,0,0,dpr,0,0)
    initial=framing(records)[1]
    if(stop==='overview')overview(false)
    else if(stop==='pair'&&second)pair(false)
    else if(stop==='group'&&destination)frameGroup(destination,false)
    else if(stop==='closeup'&&active.radius){center=active.local;scale=zoomRange(Math.min(W,H)*.246/active.radius)}
    else scale=zoomRange(scale)
    request()
  }
  function theme(light){
    dark=!light
    root.classList.toggle('light',light)
    const style=getComputedStyle(root)
    for(const k of ['ink','muted','blue','sun','grid','sky','sky2','dot','violet','ring','paper','halo'])
      palette[k]=style.getPropertyValue('--'+k).trim()
    press('theme',light)
    $('theme').title=light?'Use dark theme':'Use light theme'
    request()
  }
  function request(){
    if(!scheduled){scheduled=true;requestAnimationFrame(draw)}
  }
  function path(points,color,width=1,alpha=1){
    ctx.beginPath()
    for(const [x,y] of points)ctx.lineTo(x,y)
    ctx.strokeStyle=color;ctx.lineWidth=width;ctx.globalAlpha=alpha
    ctx.stroke();ctx.globalAlpha=1
  }
  function circle(x,y,r){ctx.beginPath();ctx.arc(x,y,r,0,tau)}
  function roundStep(goal){
    const base=Math.pow(10,Math.floor(Math.log10(goal)))
    return [1,2,5,10].map(a=>a*base).filter(x=>x<=goal).pop()||base
  }
  function flatGround(){
    // Draw a full screen Cartesian plot, with origin and pitch independent
    // of the bounding box. U and V use the first record as the origin.
    ctx.fillStyle=palette.sky;ctx.fillRect(0,0,W,H)
    if(!$('grid').checked)return
    // Reduce the large offset separately so a sub-ulp pan still moves the grid.
    const [x,y]=camera(center),[bx,by]=chart().key==='uv'?[0,0]:camera(base)
    const pitch=roundStep(150/scale),span=pitch*scale
    const left=cx-((x%pitch+bx%pitch)%pitch)*scale,top=cy+((y%pitch+by%pitch)%pitch)*scale
    for(let i=left-Math.ceil(left/span)*span;i<W;i+=span)
      path([[i,0],[i,H]],palette.grid,.8,.3)
    for(let j=top-Math.ceil(top/span)*span;j<H;j+=span)
      path([[0,j],[W,j]],palette.grid,.8,.3)
    const zeroX=cx-(x+bx)*scale,zeroY=cy+(y+by)*scale
    if(zeroX>=0&&zeroX<=W)path([[zeroX,0],[zeroX,H]],palette.ring,1,.52)
    if(zeroY>=0&&zeroY<=H)path([[0,zeroY],[W,zeroY]],palette.ring,1,.52)
  }
  function ground(){
    if(flat)return flatGround()
    const bg=ctx.createRadialGradient(cx,cy,0,cx,cy,Math.max(W,H)*.68)
    bg.addColorStop(0,palette.sky2);bg.addColorStop(.94,palette.sky)
    ctx.fillStyle=bg;ctx.fillRect(0,0,W,H)
    if(!$('grid').checked)return
    // World-aligned XY reference through the camera target. Adjacent
    // decades crossfade, so a wheel tick never replaces the whole grid.
    const level=Math.log2(100/scale),exp=Math.floor(level),mix=level-exp
    for(const [step,weight] of [[2**exp,1-mix],[2**(exp+1),mix]]){
      const n=Math.min(64,Math.ceil(Math.hypot(W,H)/(step*scale))+3)
      const z=center[2],x0=Math.floor(center[0]/step)*step,y0=Math.floor(center[1]/step)*step
      for(let i=-n;i<=n;i++){
        const t=i*step,r=n*step,amp=.22*weight
        const fade=flat?1:Math.min(1,Math.abs(Math.sin(pitch))*5)
        path([project([x0+t,y0-r,z]),project([x0+t,y0+r,z])],palette.grid,.8,amp*fade)
        path([project([x0-r,y0+t,z]),project([x0+r,y0+t,z])],palette.grid,.8,amp*fade)
      }
    }
    if(!flat){
      // A spatial envelope around the nominal sample, never a physical boundary.
      const corners=Array.from({length:8},(_,bits)=>project(lower.map((a,i)=>bits&(1<<i)?upper[i]:a)))
      const fade=clamp((3-scale/initial)/2,0,1)
      if(fade>0)corners.forEach((a,i)=>{
        for(let k=1;k<=4;k*=2)if(!(i&k))path([a,corners[i+k]],palette.grid,.9,fade*.42)
      })
    }
  }
  function triad(){
    if(H<425||W<400)return
    const x=W-70,y=116
    ctx.font='11px Plex, monospace';ctx.textAlign='center';ctx.textBaseline='middle'
    const basis=flat?axes.slice(0,2):identity
    basis.forEach((a,i)=>{
      const [u,v]=camera(a),color=[palette.blue,palette.violet,palette.sun][i]
      path([[x,y],[x+u*25,y-v*25]],color,1.5)
      ctx.fillStyle=color;ctx.fillText((flat?chart().key[i]:frameNames[i]).toUpperCase(),x+u*36,y-v*36)
    })
  }
  // Every small locator shares a world light. Sample that light once
  // per new pose and reuse its high-resolution disk for the faint marks.
  const stamp=element('canvas')
  stamp.width=stamp.height=32
  let pose=null,shadeDark
  function prepareStamp(){
    if(pose===axes&&shadeDark===dark)return
    pose=axes;shadeDark=dark
    const c=stamp.getContext('2d')
    const [a,b,d]=camera([-.65,-.32,.68])
    const light=c.createRadialGradient(16+8.26*a,16-8.26*b,0,16,16,14)
    light.addColorStop(0,'#fbfcff')
    light.addColorStop(.24,'#c5daff')
    light.addColorStop(.58+d*.09,'#6394df')
    light.addColorStop(.91,'#193574')
    light.addColorStop(1,'#5486c2')
    c.clearRect(0,0,32,32)
    c.beginPath();c.arc(16,16,14,0,tau)
    c.fillStyle=light;c.fill()
    c.lineWidth=2.8;c.strokeStyle=palette.dot;c.stroke()
  }
  function sphere(item){
    const {x,y,r,p}=item
    if(r<=0)return
    const key=p===active, ruler=p===second, bright=p.priority>=94
    const base=key?palette.sun:ruler?palette.violet:palette.dot
    if(dense&&!flat&&r<3&&r>item.real&&r>1.1){
      const d=r*16/14
      ctx.drawImage(stamp,x-d,y-d,d*2,d*2)
      return
    }
    if(!flat&&r>=1.1){
      // Directional lobe follows a world-space illuminant, biased toward
      // the visible hemisphere. No image of the object is inferred.
      const [a,b,c]=camera([-.65,-.32,.68])
      const light=ctx.createRadialGradient(x+r*a*.59,y-r*b*.59,0,x,y,r)
      const warm=key
      light.addColorStop(0,warm?'#fff8d1':'#fbfcff')
      light.addColorStop(.24,warm?'#ffde92':ruler?'#e7ddff':bright?'#cbeaff':'#c5daff')
      light.addColorStop(.58+c*.09,warm?'#d79148':ruler?'#9973ea':bright?'#69affc':'#6394df')
      light.addColorStop(.91,warm?'#693f2e':ruler?'#382460':'#193574')
      light.addColorStop(1,warm?'#b37d50':ruler?'#947dab':'#5486c2')
      ctx.fillStyle=light
    }else ctx.fillStyle=base
    // XY has no foreground surface. Let projected circles overlap, with
    // smaller extents on top. The corresponding hit order is reversed.
    if(flat&&r>7)ctx.globalAlpha=.22
    circle(x,y,r);ctx.fill();ctx.globalAlpha=1
    if(r>=1.5&&($('markers').checked||flat)){
      if(flat&&!$('markers').checked)circle(x,y,r-.5)
      ctx.strokeStyle=base;ctx.lineWidth=clamp(.14*r,.45,1.2)
      ctx.globalAlpha=dark?.82:.9;ctx.stroke();ctx.globalAlpha=1
    }
    if(!flat&&r>21&&r<Math.max(W,H)*3&&$('shade').checked){
      const alpha=.32*clamp((r-21)/45,0,1)
      // Front halves of a world-locked graticule. No back-face ink.
      const parallel=(lat,lon)=>[Math.cos(lat)*Math.cos(lon),Math.cos(lat)*Math.sin(lon),Math.sin(lat)]
      function curve(fn){
        let visible=false
        ctx.beginPath()
        for(let i=0;i<=128;i++){
          const [a,b,c]=camera(fn(tau*i/128))
          if(c>=0){
            if(visible)ctx.lineTo(x+a*r,y-b*r)
            else ctx.moveTo(x+a*r,y-b*r)
          }
          visible=c>=0
        }
        ctx.strokeStyle='#fff';ctx.globalAlpha=alpha;ctx.lineWidth=.8;ctx.stroke()
        ctx.globalAlpha=1
      }
      for(let j=-3;j<=3;j++)curve(t=>parallel(j*tau/16,t))
      for(let j=0;j<8;j++)curve(t=>parallel(t,j*tau/16))
    }
  }
  function frameGroup(g,animate=true){
    destination=g
    if(g.span>0)move(...framing(g.members),'group',animate)
    else move(g.first.local,scale,'group',animate)
  }
  function visit(g,p=g.first,only=false){
    isolated=only?g:null
    if(isolated&&second&&membership.get(second)!==g)isolated=null
    choose(p)
    frameGroup(g)
  }
  function browse(){
    const q=$('groupQuery').value.trim().toLowerCase()
    const matches=groups.filter(g=>g.title.toLowerCase().includes(q))
    const rows=matches.map(g=>{
      const row=element('button',g.title+' · '+g.members.length)
      row.append(element('span',g.first.title))
      row.onclick=()=>{$('box').close();visit(g)}
      return row
    })
    if(!matches.length)rows.push(element('p','No matching groups.'))
    $('matchesGroup').replaceChildren(...rows)
    $('matchesGroup').scrollTop=0
  }
  if(groups.length){
    for(const id of ['groups','groupSettings','groupGuide'])$(id).hidden=false
    text('groupStats',groups.length+' lists · '+(records.length-membership.size)+' records without a list')
    $('fold').checked=$('outline').checked=dense
    $('groupQuery').oninput=browse
    $('groupQuery').onkeydown=e=>{
      if(e.key==='Enter'&&!e.isComposing&&!e.repeat){
        e.preventDefault()
        const rows=$('matchesGroup').querySelectorAll('button')
        if(rows.length===1)rows[0].click()
      }
    }
    $('groups').onclick=()=>dialog('groups')
    $('visit').onclick=()=>visit(membership.get(active),active,!!isolated)
    $('isolate').onclick=()=>visit(membership.get(active),active,!isolated)
    if(dense){
      for(const g of groups.filter(g=>g.members.length>1).slice(0,2)){
        const button=element('button',g.title)
        button.title='Visit '+g.title+' · '+g.members.length
        button.onclick=()=>visit(g)
        $('shortcuts').append(button)
      }
      $('shortcuts').hidden=false
    }
  }
  function boundaries(){
    if(!$('outline').checked)return
    const selected=membership.get(active)
    for(const g of groups){
      if(g.folded||g.members.length<3||(isolated&&isolated!==g))continue
      if(g!==selected&&(g.members.length<10||g.first.priority<80))continue
      const outline=AtlasPlaces.hull(g.members.map(p=>project(p.local)))
      if(outline.length<3)continue
      const color=g===selected?palette.sun:palette.blue
      ctx.setLineDash([4,4])
      path([...outline,outline[0]],color,1,g===selected?.82:.5)
      ctx.setLineDash([])
      ctx.fillStyle=color;ctx.globalAlpha=g===selected?.046:.026;ctx.fill();ctx.globalAlpha=1
    }
  }
  function marks(){
    const list=[],locate=$('markers').checked
    const open=isolated||destination
    AtlasPlaces.update(groups,scale,locate&&$('fold').checked,open)
    boundaries()
    const hiddenGroups=new Set()
    hiddenCount=0
    for(const p of records){
      const g=membership.get(p),key=p===active||p===second
      if(isolated&&g!==isolated)continue
      const [x,y,z]=project(p.local)
      if(g?.folded&&!key&&g.first!==p){
        // A member can be in frame even when its landmark is just outside.
        if(x>=0&&x<=W&&y>=0&&y<=H){
          hiddenGroups.add(g)
          hiddenCount++
        }
        continue
      }
      const real=(p.radius||0)*scale
      const point=dense?(p.priority>=85?3:1.22+.74*p.priority/100):2.85+1.65*p.priority/100
      const locator=locate?(key?5.6:point):0
      const r=Math.max(locator,real)
      const margin=Math.max(24,r+5)
      if(x < -margin||x>W+margin||y < -margin||y>H+margin)continue
      const landmark=g&&g.first===p&&locate&&(g.folded||
          (dense&&g.members.length>=10&&g.first.priority>=80&&g.span*scale<Math.min(W,H)*.65))
      list.push({p,x,y,z,r,real,plate:landmark&&!key?g.label:p})
    }
    foldCount=hiddenGroups.size
    items=list.sort((a,b)=>flat?b.r-a.r||a.z-b.z:a.z-b.z)
    if(second){
      const a=project(active.local),b=project(second.local)
      ctx.setLineDash([6,5])
      path([a,b],palette.violet,1.4,.95)
      ctx.setLineDash([])
    }
    if(dense&&!flat)prepareStamp()
    for(const a of items){
      sphere(a)
      if(a.plate.place&&a.r<8&&a.plate.place.first.priority>=85){
        circle(a.x,a.y,a.r+3)
        ctx.strokeStyle=palette.blue;ctx.lineWidth=1;ctx.globalAlpha=.86;ctx.stroke();ctx.globalAlpha=1
      }
    }
    for(const {x,y,r,p} of items){
      const key=p===active, ruler=p===second
      if(!key&&!ruler&&p!==hovered)continue
      const color=key?palette.sun:ruler?palette.violet:palette.ink
      if(r>Math.max(W,H)*4)continue
      const R=Math.max(10,r+5)
      circle(x,y,R)
      if(key||ruler){ctx.strokeStyle=palette.sky;ctx.lineWidth=3.6;ctx.stroke()}
      ctx.strokeStyle=color;ctx.lineWidth=1.4;ctx.stroke()
      if(!key)continue
      for(let j=0;j<4;j++){
        const a=Math.cos(j*tau/4),b=Math.sin(j*tau/4)
        path([[x+a*(R+2),y+b*(R+2)],[x+a*(R+6),y+b*(R+6)]],color,1.2)
      }
    }
  }
  // Retain a label's attachment as obstacles move. Look around its
  // last place before considering a different side of the point.
  const nudges=[[0,0]]
  for(const d of [2,5,9,14,20,26]){
    for(let i=0;i<12;i++)nudges.push([Math.cos(tau*i/12)*d,Math.sin(tau*i/12)*d])
  }
  function captions(dt){
    const density=$('density').value
    if(density==='none'){labels.clear();return}
    const rank=p=>p===active?1000:p===second?999:p.priority
    const byPriority=items.filter(a=>a.x>0&&a.x<W&&a.y>0&&a.y<H&&(a.r>=.5||rank(a.p)>100))
      .sort((a,b)=>rank(b.plate)-rank(a.plate))
    const cap=clamp(Math.sqrt(W*H)/85,4,18)*({few:.48,auto:1,more:2.1})[density]
    const occupied=[],placed=new Map()
    const room=canvas.getBoundingClientRect()
    for(const id of ['heading','views','tools','scale','stops','zoom']){
      const rect=$(id).getBoundingClientRect()
      occupied.push([rect.left-room.left,rect.top-room.top,rect.right-room.left,rect.bottom-room.top])
    }
    for(const a of items){
      if(a.p===active||a.p===second)occupied.push([a.x-11,a.y-11,a.x+11,a.y+11])
    }
    if(W>=400&&H>=425)occupied.push([W-118,70,W-15,160])
    const intersects=(a,b,m)=>a[0]<b[2]+m&&a[2]>b[0]-m&&a[1]<b[3]+m&&a[3]>b[1]-m
    // Give a landmark a longer leader when its immediate neighbourhood
    // is crowded. Hold the same attachment until clearance is exhausted.
    // Index visible marks in horizontal bands. Each plate only needs
    // the rows intersecting its vertical footprint. Large disks still
    // block all bands they touch, including disks centred off screen.
    const bands=Array.from({length:Math.ceil(H/32)+1},()=>[])
    for(const b of items){
      if(b.r<=0)continue
      const end=Math.min(bands.length-1,Math.floor((b.y+b.r+5)/32))
      for(let j=Math.max(0,Math.floor((b.y-b.r-25)/32));j<=end;j++)bands[j].push(b)
    }
    const offset=(dense?[0,32,67,104,145,197,248,310]:[0,32,67,104,145]).flatMap(d=>
      [[1,-1],[-1,-1],[1,1],[-1,1],[0,-1],[0,1],[1,0],[-1,0]].map(([x,y])=>[x,y,d]))
    const edge=6
    ctx.textAlign='left';ctx.textBaseline='middle';ctx.font='520 12px Inter, sans-serif'
    let count=0,changing=false
    for(const a of byPriority.slice(0,160)){
      const {plate:p,x,y,r}=a,special=p===active||p===second
      const old=labels.get(p)
      const weight=special?1:clamp(cap+.7-count,0,1)
      if(!weight)break
      if(!p.caption){
        let title=Array.from(p.title).slice(0,45)
        while(title.length>2&&ctx.measureText(title.join('')).width>150)title.pop()
        p.caption=title.join('')+(title.join('')===p.title?'':'…')
      }
      const width=ctx.measureText(p.caption).width+12
      const n=special?offset.length:p.priority>=94?40:8
      const order=Array.from({length:n},(_,i)=>i)
      const carry=old&&Math.abs(old.x-x)+Math.abs(old.y-y)<100&&Math.abs(old.r-r)<40
      if(old&&old.j>=0&&old.j<n){order.splice(old.j,1);order.unshift(old.j)}
      const reuse=carry?(special?nudges.length:37):0
      for(let trial=0;trial<n+reuse;trial++){
        const sticky=trial<reuse,j=sticky?-1:order[trial-reuse]
        let left,top,reach
        if(sticky){
          const [u,v]=nudges[trial]
          left=old.rect[0]+(x-old.x)+u;top=old.rect[1]+(y-old.y)+v
          const dx=clamp(x,left,left+width)-x,dy=clamp(y,top,top+20)-y
          const d=Math.hypot(dx,dy)
          const clearance=special?Math.max(19,r+12):r+6
          if(!d||d>r+(special?(dense?390:216):190))continue
          // Maintain a small gap to the actual sphere. A growing marker
          // pushes the plate away a few pixels instead of flipping it.
          if(d<clearance){
            left+=dx*(clearance/d-1);top+=dy*(clearance/d-1)
          }
          reach=d>clearance+10
        }else{
          const [ax,ay,t]=offset[j]
          reach=t
          const gap=(special?19:9)+r+reach
          const sx=x+ax*gap*(ay?.76:1),sy=y+ay*gap*(ax?.65:1)
          left=sx-(1-ax)*width*.5;top=sy+10*(ay-1)
        }
        const rect=[left,top,left+width,top+20]
        const margin=sticky||j===old?.j?1:5
        const space=Math.min(left,top,W-left-width,H-top-20)
        if(space<edge||occupied.some(b=>intersects(rect,b,margin)))continue
        if(bands[Math.floor(top/32)].some(b=>b!==a&&!(flat&&b.r>28&&special)&&
          b.x+b.r>left-margin&&b.x-b.r<rect[2]+margin&&
          b.y+b.r>top-margin&&b.y-b.r<rect[3]+margin))continue
        const target=Math.min(weight,clamp((space-edge)/14,0,1))
        if(target<.03)continue
        const alpha=!special&&$('motion').checked&&!motionOK.matches?
          Math.min(target,(old?.alpha||0)+dt/120):target
        if(alpha<target)changing=true
        if(reach||special||p.place){
          const endX=clamp(x,left+3,left+width-3),endY=clamp(y,top+2,top+18)
          const h=Math.hypot(endX-x,endY-y)
          const f=(special?Math.max(11,r+6):r+2)/h
          if(f<1)path([[x+f*(endX-x),y+f*(endY-y)],[endX,endY]],
            p===active?palette.sun:p===second?palette.violet:palette.blue,1,alpha*.85)
        }
        ctx.globalAlpha=alpha
        ctx.fillStyle=palette.sky
        ctx.beginPath();ctx.roundRect(left,top,width,20,4);ctx.fill()
        ctx.fillStyle=p===active?palette.sun:p===second?palette.violet:p.place?palette.blue:palette.ink
        ctx.fillText(p.caption,left+6,top+10.5)
        ctx.globalAlpha=1
        placed.set(p,{j,rect,alpha,x,y,r});occupied.push(rect);count++;break
      }
    }
    labels=placed
    if(changing)request()
  }
  function draw(now){
    scheduled=false
    if(W<1||H<1)return
    const dt=clamp(now-last,1,48);last=now
    advance(now)
    const length=roundStep((W<460?70:115)/scale)
    $('rule').style.width=(length*scale)+'px'
    text('scaleText',fmt(length)+' '+unit)
    text('zoom',Number((scale/initial).toPrecision(3)).toLocaleString('en-US',{maximumSignificantDigits:3})+'×')
    ground();marks();triad();captions(dt)
    if(second){
      const [x,y,z]=camera(sub(second.xyz,active.xyz))
      // The affine certificate is exact. Do not report a floating-point
      // residue of the U–V basis as physical separation in depth.
      const samePlane=flat&&chart().exact
      const projected=samePlane?distance(active,second):Math.hypot(x,y)
      const value=(flat?chart().name:'On screen')+'  '+fmt(projected)+' '+unit+
        '  ·  Depth '+fmt(samePlane?0:Math.abs(z))+' '+unit
      if($('projected').textContent!==value)text('projected',value)
    }
    for(const id of ['overview','near','closeup'])press(id,id===stop)
    const visible=items.filter(a=>a.x>=0&&a.y>=0&&a.x<=W&&a.y<=H).length
    const extra=foldCount?' · '+foldCount+' folded group'+(foldCount===1?'':'s')+' ('+hiddenCount+' hidden)':''
    const count=isolated?isolated.members.length:records.length
    const scaleMode=$('markers').checked?'Locator minimum on':'True scale'
    const [ax,ay]=project(active.local)
    const beyond=ax<0||ax>W||ay<0||ay>H
    const summary=(beyond?'Selection off screen · Focus · ':'')+(isolated?'Isolated · ':'')+visible+' / '+count+
      (foldCount?' individual centres in view':' centres in view')+extra+' · '+scaleMode
    text('status',summary)
    $('status').title=summary
    const r=active.radius*scale
    text('actual',!active.radius?($('markers').checked?'Unspecified size · locator only':'Unspecified size · reticle only'):
      ($('markers').checked&&r<5.6?'Enlarged · ':'')+'Projected radius '+fmt(r)+' px')
    if(flight)request()
  }
  function panel(){
    const p=active,g=membership.get(p)
    text('identity',p.id+' · v'+p.version+(groups.length&&!g?' · No group listed':''))
    $('area').hidden=!g
    if(g){
      text('visit',g.title+' · '+g.members.length)
      $('visit').title='Fit '+g.title
      press('isolate',!!isolated)
      text('isolate',isolated?'Show all':'Isolate')
      const apart=second&&membership.get(second)!==g
      $('isolate').disabled=!!apart
      $('isolate').title=apart?'Clear the measurement before isolating this group':'Filter to this list'
    }
    text('kind',p.kind+' · '+(data.lock?'Locked':'Selected'));text('title',p.title)
    $('warning').hidden=!p.risk&&!p.unsettled
    const warning=v=>[v.unsettled?'No canon':'',v.risk===1?'Input needs review':v.risk>1?'Indirect input warning':''].filter(Boolean).join(' · ')
    text('warning',warning(p))
    text('body',p.body+(p.clipped?'…':''))
    text('unit',unit)
    $('axes').replaceChildren(...p.xyz.map((k,i)=>{
      const cell=element('div')
      cell.className='mono'
      cell.append(element('span',frameNames[i].toUpperCase()),document.createTextNode(fmt(k)))
      cell.title=String(k)+' '+unit
      return cell
    }))
    text('frame',data.frame)
    text('radius',p.radius?fmt(p.radius)+' '+unit:'Unknown')
    text('definition',p.measure)
    $('closeup').disabled=!p.radius
    text('source',p.source)
    const facts=[...p.xyz.map((x,i)=>[frameNames[i].toUpperCase()+' ('+unit+')',x]),
      ['Radius ('+unit+')',p.radius??'Unspecified'],...Object.entries(p.info)]
    $('facts').replaceChildren(...facts.map(([key,val])=>{
      const row=element('div')
      row.append(element('dt',key.replaceAll('_',' ')),element('dd',String(val)))
      return row
    }))
    text('hash','Workspace snapshot · '+data.snapshot)
    $('compare').disabled=records.length===1
    $('measurement').hidden=!second
    if(second){
      const identify=v=>v.title+' ('+v.id+' · v'+v.version+')'
      text('target',identify(p)+' ↔ '+identify(second))
      $('secondWarning').hidden=!warning(second)
      text('secondWarning',second.id+' · '+warning(second))
      text('distance',fmt(distance(p,second))+' '+unit)
      text('swap','Inspect '+second.title)
      text('precision','Computed from the stored centres. Source uncertainty is excluded.')
      $('distance').title=String(distance(p,second))+' '+unit
    }
    request()
  }
  function choose(p,recenter=false){
    if(!p)return
    if(p.place){visit(p.place);return}
    if(destination&&membership.get(p)!==destination)destination=null
    if(isolated&&membership.get(p)!==isolated)isolated=null
    clearHover();flight=null
    if(second===p)second=active
    if(p!==active)stop=''
    active=p;panel()
    document.querySelector('aside').scrollTop=0
    if(recenter)focus()
  }
  // Index the identities before excluding either endpoint. Otherwise an
  // exact self-match can quietly turn into the first partial match instead.
  const alias=s=>s.toLowerCase().replace(/^([a-z]+)[ _-]*0*([0-9]+)([a-z]?)$/,'$1$2$3')
  const searchIndex=records.map(p=>{
    const names=[p.title,p.id,...p.title.split(/[()]/)].map(t=>alias(t.trim())).filter(Boolean)
    return {p,names,search:(p.title+' '+p.id).toLowerCase()}
  })
  function findList(){
    const raw=$('query').value.trim(),q=raw.toLowerCase(),needle=alias(raw)
    const hits=[]
    for(const {p,names,search} of searchIndex){
      const score=!q ? 0 : p.id===raw ? 5 : p.id.toLowerCase()===q ? 4 :
        p.title.toLowerCase()===q ? 3 : names.includes(needle) ? 2 :
        search.includes(q) ? 1 : -1
      if(score>=0)hits.push({p,score})
    }
    hits.sort((a,b)=>b.score-a.score)
    const match=hits[0],single=q&&match&&match.score!==hits[1]?.score
    const measuring=mode==='compare'
    const self=measuring&&hits.some(h=>h.p===active&&h.score>=2&&h.score===match.score)
    const list=hits.filter(h=>!measuring||h.p!==active).map(h=>h.p)
    const prompt=$('prompt')
    prompt.hidden=!q||(!self&&(single||!list.length))
    prompt.textContent=self?'This is the starting record. Choose a different endpoint.':
      'Several records match. Choose a result or enter its exact ID.'
    const entries=list.slice(0,100).map(p=>{
      const row=element('button',p.title)
      if(single&&!self&&match.p===p)row.dataset.accept='true'
      row.append(element('span',mode==='compare'?fmt(distance(p,active))+' '+unit+' · '+p.id:p.id))
      row.onclick=()=>{
        $('box').close()
        if(mode==='compare'){
          if(isolated&&membership.get(p)!==isolated)isolated=null
          second=p;panel();pair()
          $('measurement').scrollIntoView({block:'nearest'})
        }
        else {choose(p,true)}
      }
      return row
    })
    if(!entries.length&&!self)entries.push(element('p','No matching records.'))
    // A group is a destination, never an eligible ruler endpoint.
    if(q&&!measuring&&groups.some(g=>g.title.toLowerCase().includes(q))){
      const action=element('button','Browse matching groups →')
      action.onclick=()=>{
        $('box').close();dialog('groups')
        $('groupQuery').value=raw;browse()
      }
      entries.unshift(action)
    }
    if(list.length>100)entries.push(element('p','Showing the first 100. Refine your search or enter an exact ID.'))
    $('matches').replaceChildren(...entries)
    $('matches').scrollTop=0
  }
  function dialog(view){
    clearHover();mode=view
    $('directory').hidden=view!=='groups'
    text('dialogTitle',({groups:'Browse groups',prefs:'Display settings',guide:'Using Atlas',find:'Find a record',compare:'Measure from '+active.title})[view])
    $('guide').hidden=view!=='guide'
    $('prefs').hidden=view!=='prefs'
    $('searchPanel').hidden=!['compare','find'].includes(view)
    $('box').showModal()
    if(view==='groups'){$('groupQuery').value='';browse();$('groupQuery').focus()}
    if(!$('searchPanel').hidden){
      $('query').value=''
      findList();$('query').focus()
    }
  }
  function pick(x,y){
    for(const [p,{rect:[l,t,r,b],alpha}] of labels){
      if(alpha>.4&&x>=l&&x<=r&&y>=t&&y<=b)return p
    }
    // A reticle is a foreground control. Keep its centre clickable
    // even when a projected neighbour sits on the very same pixel.
    let nearest=null,limit=5.6
    for(const a of items){
      if(a.p!==active&&a.p!==second)continue
      const gap=Math.hypot(a.x-x,a.y-y)
      if(gap<limit){nearest=a.p;limit=gap}
    }
    if(nearest)return nearest
    let best=null,offset=10
    for(let i=items.length-1;i>=0;i--){
      const a=items[i],d=Math.hypot(a.x-x,a.y-y)
      if(a.r<=0)continue
      if(d<=a.r)return a.p
      if(d<offset){offset=d;best=a.p}
    }
    return best
  }
  $('find').onclick=()=>dialog('find')
  $('compare').onclick=()=>dialog('compare')
  $('help').onclick=()=>dialog('guide')
  $('tune').onclick=()=>dialog('prefs')
  $('dismiss').onclick=()=>$('box').close()
  $('query').oninput=findList
  $('query').onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing){
      e.preventDefault()
      if(!e.repeat){
        const entry=$('matches').querySelector('[data-accept]')
        if(entry)entry.click()
        else if(!$('query').value.trim()){
          $('prompt').hidden=false
          text('prompt','Type a name or choose a result.')
        }
      }
    }}
  $('clear').onclick=()=>{if(stop==='pair')stop='';second=null;panel()}
  $('framePair').onclick=()=>pair()
  $('swap').onclick=()=>{
    if(!second)return
    choose(second)
    pair()
    $('swap').focus({preventScroll:true})
  }
  $('theme').onclick=()=>theme(dark)
  $('pan').onclick=()=>{pan=!pan;press('pan',pan)}
  $('plane').onchange=()=>plane(true)
  $('two').onclick=()=>plane(true)
  $('three').onclick=()=>plane(false)
  $('plus').onclick=()=>zoomAt(1.4)
  $('minus').onclick=()=>zoomAt(1/1.4)
  $('fit').onclick=()=>overview()
  $('overview').onclick=()=>{yaw=.53;pitch=.53;overview()}
  $('near').onclick=vicinity
  $('closeup').onclick=closeup
  $('focus').onclick=focus
  $('prev').onclick=()=>choose(records[(records.indexOf(active)+records.length-1)%records.length],true)
  $('next').onclick=()=>choose(records[(records.indexOf(active)+1)%records.length],true)
  for(const id of ['markers','density','grid','motion','shade','fold','outline'])$(id).onchange=request
  function clearHover(){
    if(hovered){hovered=null;request()}
    $('hover').hidden=true
  }
  const pointers=new Map()
  let moved=false
  const midpoint=()=>{
    const [a,b]=pointers.values()
    return [(a.x+b.x)/2,(a.y+b.y)/2,Math.hypot(a.x-b.x,a.y-b.y)]
  }
  function local(e){
    const rect=canvas.getBoundingClientRect()
    return {x:e.clientX-rect.left,y:e.clientY-rect.top}
  }
  canvas.onpointerdown=e=>{
    if(e.button!==0||pointers.size>=2)return
    clearHover()
    canvas.focus({preventScroll:true});canvas.setPointerCapture(e.pointerId)
    const p=local(e)
    pointers.set(e.pointerId,{...p,start:p})
    moved=pointers.size>1
    canvas.classList.add('dragging')
  }
  canvas.onpointermove=e=>{
    const p=local(e),old=pointers.get(e.pointerId)
    if(!old){
      if(e.pointerType==='touch'||pointers.size||flight)return
      const hit=pick(p.x,p.y)
      if(!hit){clearHover();return}
      hovered=hit;request()
      const tip=$('hover')
      tip.textContent=hit.place?'Fit '+hit.title:hit.title+' · '+hit.id
      tip.hidden=false
      tip.style.left=clamp(p.x+12,0,W-tip.offsetWidth-5)+'px'
      tip.style.top=clamp(p.y-tip.offsetHeight-10,0,H-tip.offsetHeight-5)+'px'
      return
    }
    if(pointers.size===2){
      const [x,y,r]=midpoint()
      pointers.set(e.pointerId,{...p,start:old.start})
      const [a,b,s]=midpoint()
      if(r>3&&s>3)zoomAt(s/r,x,y)
      translate(a-x,b-y)
      return
    }
    if(!moved&&Math.hypot(p.x-old.start.x,p.y-old.start.y)<4)return
    moved=true
    pointers.set(e.pointerId,{...p,start:old.start})
    if(e.shiftKey||flat||pan)translate(p.x-old.x,p.y-old.y)
    else turn((p.x-old.x)*-.007,(p.y-old.y)*.007)
  }
  function up(e){
    if(!pointers.delete(e.pointerId))return
    if(!pointers.size){
      canvas.classList.remove('dragging')
      if(!moved&&e.type==='pointerup'){
        const p=local(e)
        choose(pick(p.x,p.y))
      }
    }
  }
  canvas.onpointerup=canvas.onpointercancel=canvas.onlostpointercapture=up
  canvas.onpointerleave=clearHover
  canvas.addEventListener('wheel',e=>{
    if(e.ctrlKey||e.metaKey||e.altKey)return
    e.preventDefault();clearHover()
    const p=local(e),delta=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?H:1)
    zoomAt(Math.exp(clamp(-delta*.0025,-.5,.5)),p.x,p.y)
  },{passive:false})
  window.addEventListener('keydown',e=>{
    if(e.ctrlKey||e.metaKey||e.altKey||$('box').open||e.isComposing)return
    if(e.key==='/'){e.preventDefault();dialog('find');return}
    if(e.target!==canvas)return
    const [x,y]=({ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]})[e.key]||[0,0]
    if(x||y){
      if(e.shiftKey||pan||flat)translate(x*18,y*18)
      else turn(-x*Math.PI/12,y*Math.PI/12)
    }else if(e.key==='0')overview()
    else if(['+','='].includes(e.key))zoomAt(1.25)
    else if(e.key==='-')zoomAt(.8)
    else if(e.key.toLowerCase()==='f')focus()
    else return
    e.preventDefault();clearHover()
  })
  const selection=data.lock?'Lock · '+data.lock:'Selected heads'
  const category=(data.space==='physical'?'Physical':'Coordinates')+' · '+unit+' / '+selection
  text('category',category)
  $('category').title=category
  text('selection',selection)
  text('name',data.name)
  $('name').title=data.name
  document.title=data.name+' · Atlas · Lattice'
  text('meta',records.length+' placed · '+data.omitted+' unplaced')
  text('edition',data.version+' · '+data.snapshot.slice(0,10))
  $('motion').checked=!motionOK.matches
  let light=false
  if(!packet)try{light=JSON.parse(localStorage.getItem('lattice.v1.settings'))?.theme==='light'}catch{}
  theme(light)
  axes=basis()
  size();panel()
  new ResizeObserver(size).observe(canvas)
  document.fonts.ready.then(()=>{for(const g of groups)delete g.label.caption;for(const p of records)delete p.caption;request()})
}
openData().then(activate).catch(e=>{
  text('name','Cannot open this atlas')
  text('error',e.message);$('error').hidden=false
  for(const el of document.querySelectorAll('button'))el.disabled=true
})
})()
