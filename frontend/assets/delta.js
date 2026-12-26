// Frame differences are local to one axis, one generation and one opening.
// A visible pin is a typed historical reference, not just a source/target pair.
const $=id=>document.getElementById(id)
const pins=d=>new Set(d.edges.map(e=>JSON.stringify([e.source,e.type,e.to,e.version,e.propagate])))
export class FrameDelta{
  constructor(room){
    this.room=room
    this.button=$('rememberFrame')
    this.button.onclick=()=>{
      if(!room.result||this.button.disabled||$('reelBody').getAttribute('aria-busy')!=='false')return
      room.pause()
      if(this.base)this.clear()
      else{
        this.base={nodes:room.nodes,pins:room.mode==='tick'?null:pins(room.result),
          count:room.result.edges.length,name:$('frameName').textContent}
        this.button.textContent='Clear comparison'
        this.button.setAttribute('aria-pressed','true')
        this.compare(room.result)
        this.update()
      }
      room.app.mesh.transform()
    }
    $('deltaBody').onclick=e=>{
      const b=e.target.closest('[data-record]')
      if(b)this.room.select(b.dataset.record)
    }
  }
  clear(){
    this.button.textContent='Compare from here'
    this.button.setAttribute('aria-pressed','false')
    this.base=null
    this.flags=null
    $('deltaNotes').hidden=true
    $('deltaNotes').open=false
    $('deltaBody').replaceChildren()
  }
  compare(d){
    if(!this.base)return
    const now=this.room.nodes,then=this.base.nodes
    this.flags=new Map()
    let plus=0,minus=0,changed=0,added=0,lost=0
    for(const n of now.values()){
      const prev=then.get(n.id)
      if(!prev){this.flags.set(n.id,'+');plus++}
      else if(prev.version!==n.version||prev.unsettled!==n.unsettled){
        this.flags.set(n.id,'Δ');changed++
      }
    }
    for(const k of then.keys())if(!now.has(k)){this.flags.set(k,'−');minus++}
    if(this.base.pins){
      const before=this.base.pins,after=pins(d)
      for(const p of after)if(!before.has(p))added++
      for(const p of before)if(!after.has(p))lost++
    }else if(then!==now){
      // On this one world axis every pin is fixed. It persists exactly
      // when both endpoints belonged to the reference. Parallel types and
      // self links each count, with no second serialized copy of all pins.
      let shared=0
      for(const e of d.edges)if(then.has(e.source)&&then.has(e.to))shared++
      added=d.edges.length-shared
      lost=this.base.count-shared
    }
    this.label='+'+plus+' entered · −'+minus+' left · '+changed+' changed'
    this.summary='Visible pins  +'+added+' / −'+lost
  }
  update(){
    if(!this.base||$('timePanel').hidden)return
    const E=this.room.esc
    $('deltaNotes').hidden=false
    $('deltaTitle').textContent=this.label
    const rows=[]
    for(const [key,status] of this.flags){
      if(rows.length===50)break
      const prev=this.base.nodes.get(key),node=this.room.nodes.get(key)
      const desc=n=>n?'v'+n.version+(n.unsettled?' · no canon':''):'absent'
      rows.push(`<button class="timePin" ${node?'data-record="'+key+'"':'disabled'}>
        <strong>${status} ${E((node||prev).title)}</strong><small>${key} · ${desc(prev)} → ${desc(node)}</small></button>`)
    }
    $('deltaBody').innerHTML=`<p>From ${E(this.base.name)}<br>${this.summary}</p><small>+ entered · Δ revision or canon changed · − left</small>${rows.join('')}`+
      (this.flags.size>50?'<p>First 50 changes shown.</p>':'')
  }
  marks(ctx,points){
    if(!this.flags?.size)return
    ctx.save()
    ctx.setLineDash([2,3]);ctx.lineWidth=1.5
    const css=getComputedStyle(document.documentElement)
    const entered=css.getPropertyValue('--mint'),changed=css.getPropertyValue('--lilac')
    for(const p of points){
      const delta=this.flags.get(p.id)
      if(!delta||p.off||p.inView===false)continue
      ctx.strokeStyle=delta==='+'?entered:changed
      ctx.beginPath();ctx.arc(p.x,p.y,p.radiusOnScreen+(points.length>250?4:10),0,2*Math.PI);ctx.stroke()
    }
    ctx.restore()
  }
}
