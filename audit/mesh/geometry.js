// Inspect browser-produced geometry. This function only reads the live DOM.
() => {
  const all = selector => Array.from(document.querySelectorAll(selector))
  const first = selector => document.querySelector(selector)
  const box = el => el.getBoundingClientRect()
  const inside = (rect, point) => point.x >= rect.left && point.x <= rect.right &&
                                    point.y >= rect.top && point.y <= rect.bottom
  const overlap = (a,b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom
  const dist = (a,b) => Math.hypot(a.x-b.x,a.y-b.y)
  const world = first('#world').getScreenCTM(), zoom = world.a, frame = box(first('#canvas'))
  const seen = all('.vertex').map(el => {
    const main = el.querySelector('.outline'), t = el.querySelector('text')
    const m = main.getScreenCTM()
    return {
      id:el.dataset.node, x:m.e, y:m.f, radius:main.r.baseVal.value*zoom,
      label:box(t), font:parseFloat(getComputedStyle(t).fontSize)*zoom,
      name:el.getAttribute('aria-label'), button:el.getAttribute('role')==='button' && el.tabIndex===0,
      pressed:el.getAttribute('aria-pressed')==='true',
      hit:el.querySelector('circle').r.baseVal.value*zoom*2
    }
  })
  const labels = seen.filter(n=>n.label.width)
  const clipped = rect => rect.left<frame.left || rect.right>frame.right || rect.top<frame.top || rect.bottom>frame.bottom
  const unrelated = (m,a,b) => m!==a && m!==b
  const nodeAt = pt => seen.reduce((a,b)=>dist(pt,a)<dist(pt,b)?a:b)
  const closeTo = (a,b,t) => dist(a,b)<=t
  // Vertex and caption intersections are counted once per unrelated edge-vertex pair.
  let nodeHits=0,labelHits=0,arrowHits=0,arrowErrors=0,badEnds=0,cutPaths=0
  const edges=[],lines=[]
  for(const g of all('.thread')) {
    const path=g.querySelector('.fiber'), arrow=g.querySelector('.arrow')
    const matrix=path.getScreenCTM(), length=path.getTotalLength()
    const count=Math.max(12,Math.ceil(length/3))
    const pts=Array.from({length:count+1},(_,i)=>path.getPointAtLength(i*length/count).matrixTransform(matrix))
    const head=arrow.getScreenCTM(),tip={x:head.e,y:head.f}
    const a=nodeAt(pts[0]),b=nodeAt(pts[count])
    const tolerance=zoom*(a===b?11:0.2)
    if(!closeTo(a,pts[0],tolerance)||!closeTo(b,pts[count],tolerance))badEnds++
    edges.push([a.id,b.id,g.classList.contains('stale')])
    if(clipped(box(path)))cutPaths++
    // Test the actual arrow transform against the closest sampled tangent.
    let idx=1
    for(let k=2;k<count;k++)if(dist(tip,pts[k])<dist(tip,pts[idx]))idx=k
    const dx=pts[idx+1].x-pts[idx-1].x,dy=pts[idx+1].y-pts[idx-1].y
    const cosine=(head.a*dx+head.b*dy)/(Math.hypot(dx,dy)*Math.hypot(head.a,head.b))
    if(!Number.isFinite(cosine)||cosine<.95||dist(tip,pts[idx])>3*zoom)arrowErrors++
    if(seen.some(n=>closeTo(n,tip,n.radius)||inside(n.label,tip)))arrowHits++
    for(const n of seen)if(unrelated(n,a,b)){
      if(pts.some(p=>closeTo(n,p,n.radius)))nodeHits++
      if(n.label.width && pts.some(p=>inside(n.label,p)))labelHits++
    }
    lines.push({a,b,pts})
  }
  const turn=(a,b,c)=>(b.x-a.x)*(c.y-a.y)-(c.x-a.x)*(b.y-a.y)
  function crosses(u,v){
    for(let i=1;i<u.length;i++)for(let j=1;j<v.length;j++){
      const a=u[i-1],b=u[i],c=v[j-1],d=v[j]
      if(turn(a,b,c)*turn(a,b,d)<0 && turn(c,d,a)*turn(c,d,b)<0)return true
    }
    return false
  }
  let crossings=null
  if(lines.length<75){
    crossings=0
    lines.forEach((e,i)=>{
      for(const f of lines.slice(0,i))
        if(unrelated(e.a,f.a,f.b) && unrelated(e.b,f.a,f.b) && crosses(e.pts,f.pts))crossings++
    })
  }
  const ctrls=all('#lens button,#cameraTools button,[data-a=filters],[data-a=inspect]')
  const round=v=>Math.round(v*100)/100
  const metrics={
    vertices:seen.length,wires:edges.length,staleWires:edges.filter(e=>e[2]).length,
    selected:seen.filter(v=>v.pressed).map(v=>v.id),
    shownLabels:labels.length,minLabelPx:round(Math.min(...labels.map(n=>n.font))),
    minTargetPx:round(Math.min(...seen.map(n=>n.hit))),scale:round(zoom),
    badButtons:seen.filter(n=>!n.button||!n.name).length,
    obscuredCenters:seen.filter(n=>document.elementFromPoint(n.x,n.y)?.closest('.vertex')?.dataset.node!==n.id).length,
    overlappingLabels:labels.reduce((num,n,i)=>num+labels.slice(0,i).filter(o=>overlap(n.label,o.label)).length,0),
    cutLabels:labels.filter(n=>clipped(n.label)).length,
    controls:ctrls.length,badControls:ctrls.filter(el=>{
      const r=box(el)
      return r.width<24||r.height<24||!el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))
    }).length,
    cutPaths,crossings,nodeHits,labelHits,arrowHits,arrowErrors,badEnds,
    animated:all('.thread .flow').filter(el=>getComputedStyle(el).display!=='none').length,
    scrollExcess:Math.max(0,document.body.scrollWidth-innerWidth,document.body.scrollHeight-innerHeight)
  }
  return {metrics,edges,ids:seen.map(v=>v.id),names:seen.map(v=>v.name)}
}
