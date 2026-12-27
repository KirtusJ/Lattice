// Exercise the actual Field threshold schedule, including the callback.
// The projection is shared. Exhaustive membership, the count per marker,
// pan sensitivity and monotonicity use no bounding-ball or index shortcut.
import assert from 'node:assert/strict'
import {Field} from '../../../frontend/assets/field.js'
import {Detail} from '../../../frontend/assets/detail.js'
import {Orbit} from '../../../frontend/assets/orbit.js'

const noop=()=>{}
const drawing=new Proxy({measureText:t=>({width:t.length*7})},{
  get:(target,key)=>target[key]??noop
})
const elements=new Map()
globalThis.document={
  createElement:()=>({getContext:()=>drawing}),
  getElementById(id){
    if(!elements.has(id))elements.set(id,{dataset:{},style:{},addEventListener:noop})
    return elements.get(id)
  }
}
globalThis.getComputedStyle=()=>({getPropertyValue:s=>s})
let seed=614751
const sample=()=>2*(seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296-1

const stats={sets:0,frames:0,checks:0,groups:0,raw:0,clipped:0,shared:0}
for(const mode of ['uniform','tight','axial','stack','offset']){
  const w=1000,h=720
  const mesh={el:{clientWidth:w,clientHeight:h},key:'0',points:new Map(),x:w/2,y:h/2}
  const app={mesh,settings:{detail:'always',labels:'none'}}
  const f=app.field=new Field(app)
  for(let i=0;i<4096;i++){
    const point=mode==='uniform'?[sample(),sample(),sample()]:
      mode==='tight'?[sample()*.032,sample()*.024,sample()*.01]:
      mode==='axial'?[0,0,sample()]:
      mode==='stack'?[0,0,(i%13===0?sample():0)*1e-12]:
      i===111?[.99,.6,.8]:[.4+sample()*.021,-.3+sample()*.01,sample()*.02]
    const id=String(i)
    mesh.points.set(id,{id,xyz:point,node:{role:'Seed',title:id,risk:+(i%17===11)},
      landmark:i%29===10,deg:1})
  }
  f.order=[...mesh.points.values()]
  f.index=new Detail(f.order)
  f.links=[];f.edges=[];f.total=0
  stats.sets++
  for(const yaw of [0,.13,1.85]){
    mesh.orbit={yaw,pitch:yaw/2}
    const project=Orbit.prototype.frame.call(mesh.orbit)
    const projected=f.order.map(p=>project(p.xyz))
    const center=projected[0]
    for(const cut of [2,center.d]){
      let prior
      for(const k of [11.999999,12,12.000001,...Array.from({length:36},(_,i)=>13+i)]){
        for(const pan of [0,1]){
          const r=215*k
          mesh.scale=k;mesh.x=w/2-r*center.x+pan;mesh.y=h/2-r*center.y
          f.paint(drawing,project,r,cut)
          const states=new Uint8Array(f.order.length),actual=new Map()
          for(const [i,p] of f.order.entries()){
            const q=projected[i],x=q.x*r,y=q.y*r
            const hit=x>=-mesh.x&&x<=w-mesh.x&&y>=-mesh.y&&y<=h-mesh.y&&q.d<=cut
            const g=f.index.marker(p)
            stats.checks++
            assert.equal(!!g,hit)
            if(!hit){stats.clipped++;continue}
            if(p.landmark||i===0)assert.equal(g,p)
            if(g===p){states[i]=2;stats.raw++}
            else{
              states[i]=1
              const pair=actual.get(g)||[0,0]
              pair[0]++;pair[1]+=p.node.risk;actual.set(g,pair)
            }
            if(prior?.[i]){
              if(pan)assert.equal(states[i],prior[i],'one-pixel pan altered detail')
              else assert(states[i]>=prior[i],'closer zoom masked an existing mark')
              stats.shared++
            }
          }
          const groups=f.visible.filter(p=>p.count)
          assert.equal(groups.length,actual.size)
          for(const g of groups)assert.deepEqual(actual.get(g),[g.count,g.flags])
          stats.groups+=groups.length
          stats.frames++
          prior=states
        }
      }
    }
  }
}
assert(stats.clipped&&stats.shared&&stats.raw&&stats.groups)
console.log(JSON.stringify(stats))

// Independently scan single-strip output. The browser test covers crossing
// two strips and checks the material against an actual Canvas gradient.
const pixels={frames:0,checks:0,empty:0,overlap:0,ties:0}
const mesh={el:{clientWidth:188,clientHeight:148},points:new Map(),x:92.4,y:73.25,scale:1}
const app={mesh,settings:{detail:'off',labels:'none'}}
const f=app.field=new Field(app)
const roles=['Seed','Active','Catalyst']
for(let i=0;i<720;i++){
  const id=String(i)
  const xyz=i<4?[0,0,.4]:[sample()*.84,sample()*.88,sample()*.9]
  mesh.points.set(id,{id,xyz,node:{role:roles[i%3],title:id},deg:i%11})
}
f.order=[...mesh.points.values()]
f.index=new Detail(f.order)
f.links=[];f.edges=[];f.total=0
globalThis.getComputedStyle=()=>({getPropertyValue:()=>'#114478'})
drawing.createImageData=(w,h)=>({data:new Uint8ClampedArray(w*h*4),width:w,height:h})
for(const dpr of [1,1.5,2]){
  globalThis.devicePixelRatio=dpr
  const width=188*dpr,height=148*dpr
  drawing.canvas={width,height}
  for(const angle of [0,.3,1.4,2,3.7,5.2,0]){
    mesh.orbit={yaw:angle,pitch:angle*.36}
    const project=Orbit.prototype.frame.call(mesh.orbit)
    f.paint(drawing,project,49,2)
    pixels.frames++
    const pos=f.visible.map(p=>[(p.x+mesh.x)*dpr,(p.y+mesh.y)*dpr,p.d,p.radiusOnScreen*dpr+.5])
    assert.equal(f.visible.length,720)
    const {owner,image}=f.strip
    assert.equal(image.height,height)
    const check=(x,y)=>{
      let winner=0,depth=-Infinity,alpha=0,covered=0
      for(let i=0;i<pos.length;i++){
        const [u,v,d,r]=pos[i]
        if(Math.abs(u-x-.5)>=r||Math.abs(v-y-.5)>=r)continue
        const distance=Math.hypot(x+.5-u,y+.5-v)
        if(distance>=r)continue
        covered++
        if(d===depth)pixels.ties++
        if(d<=depth)continue
        winner=i+1;depth=d;alpha=Math.min(1,r-distance)*255
      }
      if(covered>1)pixels.overlap++
      if(!covered)pixels.empty++
      const at=y*width+x
      assert.equal(owner[at],winner)
      assert(Math.abs(image.data[4*at+3]-alpha)<=.51)
      pixels.checks++
    }
    for(let x=0;x<width;x+=7)for(let y=0;y<height;y+=7)check(x,y)
    for(const [x,y] of pos)check(Math.floor(x),Math.floor(y))
  }
}
assert(pixels.empty&&pixels.overlap&&pixels.ties)
console.log(JSON.stringify(pixels))
