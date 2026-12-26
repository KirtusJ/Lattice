// Replay Field.paint with a recording canvas. Visibility oracles that only
// inspect the planner cannot see stale labels, sample dots or doubled wires.
import assert from 'node:assert/strict'
import {Field} from '../../frontend/assets/field.js'
import {Detail} from '../../frontend/assets/detail.js'
import {Orbit} from '../../frontend/assets/orbit.js'

const dom=new Map()
globalThis.document={getElementById(id){
  if(!dom.has(id))dom.set(id,{dataset:{},style:{},addEventListener(){}})
  return dom.get(id)
}}
globalThis.document.createElement=()=>({getContext(){return new Proxy({},{get:()=>()=>{}})}})
const {Mesh}=await import('../../frontend/assets/mesh.js')
globalThis.getComputedStyle=()=>({getPropertyValue:s=>s})
const el={clientWidth:1024,clientHeight:820,getBoundingClientRect(){return {width:1024,height:820}}}
const mesh={el,key:'source',points:new Map(),x:512,y:410,scale:1,spatial:true}
const app={mesh,settings:{detail:'always',labels:'auto'}}
const field=app.field=new Field(app)
const add=(id,xyz,landmark=false)=>{
  const p={id,xyz,landmark,node:{title:id,role:'Active',risk:0},deg:1}
  mesh.points.set(id,p)
  return p
}
const a=add('source',[-.58,-.7,0]),b=add('target',[-.14,-.7,0],true)
const children=Array.from({length:700},(_,i)=>add('HIDDEN-'+i,[.66+i%20*.004,.51+Math.floor(i/20)*.003,0]))
const points=Array.from(mesh.points.values())
field.order=points
field.index=new Detail(points,p=>p.deg)
field.links=[]
field.edges=[]
for(const [from,to] of [[a,b],[a,children[0]],[children[1],b],[children[3],children[0]]]){
  field.links.push({source:from.id,to:to.id,drift:from===a})
  field.edges.push({a:from,b:to})
}
field.total=field.links.length
const project=Orbit.prototype.frame.call({yaw:0,pitch:0})
function trial(){
  const calls=[]
  const ctx=new Proxy({measureText:t=>({width:t.length*7})},{
    get(target,k){return target[k]??((...args)=>calls.push([k,...args]))}
  })
  field.paint(ctx,project,300,2)
  return calls
}
// Start with an expanded frame to exercise old marker invalidation.
app.settings.detail='off'
trial()
assert.equal(field.visible.length,702)
app.settings.detail='always'
const calls=trial()
const g=field.index.marker(children[0])
assert.equal(g.count,700)
assert.equal(field.visible.length,3)
assert.ok(children.every(p=>field.index.marker(p)===g&&!field.visible.includes(p)))
Mesh.prototype.hint.call(mesh,g)
const lines=(src,to)=>calls.filter(([k,x,y],i)=>k==='lineTo'&&x===to.x&&y===to.y&&
  calls[i-1]?.[0]==='moveTo'&&calls[i-1][1]===src.x&&calls[i-1][2]===src.y).length
const result={
  samples:calls.filter(([k,,,w,h])=>k==='fillRect'&&w===1.8&&h===1.8).length,
  caption:calls.some(([k,t])=>k==='fillText'&&t.includes('HIDDEN')),
  tooltip:document.getElementById('hint').textContent.includes('HIDDEN'),
  groupWires:lines(a,g)+lines(g,b),incidentStrokes:lines(a,b),
}
console.log(result)
assert.deepEqual(result,{samples:0,caption:false,tooltip:false,groupWires:0,incidentStrokes:1})

// A screen edge or peel is not a zoom. A clipped subset must still be
// represented by a summary, even if only one of the centers remains.
const cloud=Array.from({length:101},(_,i)=>({
  id:String(i),xyz:[-.1+i*.002,0,0],node:{risk:i%2}
}))
const idx=new Detail(cloud)
let exposed=0
for(let i=0;i<=100;i++){
  const left=cloud[i].xyz[0]*300
  const plan=idx.plan(project,300,left,-300,600,600,2,null,50)
  assert.equal(plan.on,101-i)
  for(const [j,p] of cloud.entries()){
    assert.equal(!!idx.marker(p),j>=i)
    exposed+=Number(idx.marker(p)===p)
  }
}
// A visible selected wire survives hundreds of earlier collapsed contacts.
field.selection=null
field.links=children.map(p=>({source:a.id,to:p.id}))
field.links.push({source:a.id,to:b.id})
field.total=field.links.length
calls.splice(0,calls.length,...trial())
console.log({exposed,afterHidden:lines(a,b)})
assert.deepEqual({exposed,afterHidden:lines(a,b)},{exposed:0,afterHidden:1})

// Tiny is not equal. Walk a peel in both directions, including endpoints,
// and compare each row against an independent depth predicate. The selected
// row stays separate. A featured record may be clipped too.
for(const step of [0,1e-12,1e-4]){
  const rows=Array.from({length:101},(_,i)=>({
    id:String(i),xyz:[0,0,(i-50)*step],landmark:i===48,node:{risk:i%2}
  }))
  const index=new Detail(rows)
  const selected=rows[52]
  const cuts=rows.map(p=>p.xyz[2])
  for(const cut of [...cuts,...cuts.reverse()]){
    const result=index.plan(project,300,-300,-300,600,600,cut,selected,50)
    for(const p of rows){
      const marker=index.marker(p)
      if(p.xyz[2]>cut)assert.equal(marker,null)
      else if(p===selected||p.landmark)assert.equal(marker,p)
      else assert.ok(marker?.count)
    }
    assert.equal(result.on,rows.filter(p=>p.xyz[2]<=cut).length)
  }
}
