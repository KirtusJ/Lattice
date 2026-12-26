import {strict as assert} from 'node:assert'
import {Detail} from '../../frontend/assets/detail.js'
import {Orbit} from '../../frontend/assets/orbit.js'

let state=23878
function unit(){return (state=Math.imul(state,1664525)+1013904223>>>0)/4294967296}
const value=()=>2*unit()-1
let trials=0,records=0,visible=0,groups=0
for(const n of [0,1,17,125,2068,25000]){
  const points=Array.from({length:n},(_,i)=>({
    id:'p'+i,xyz:i<8?[0,1,2].map(j=>i>>j&1?1:-1):
      i%5===0?[0,0,0]:[value(),value(),value()],
    node:{risk:i%13===0?1:0},landmark:i%770===0,score:i%37
  }))
  const index=new Detail(points,p=>p.score)
  for(let k=0;k<96;k++){
    const project=Orbit.prototype.frame.call({yaw:value()*Math.PI,pitch:value()*Math.PI/2})
    const r=10**(1+unit()*3),w=100+unit()*1800,h=85+unit()*1000
    const a=-w/2+(k%2?value()*r:0),b=-h/2+(k%2?value()*r:0)
    const cut=k%4?2:2*value(),chosen=points[Math.floor(unit()*n)]
    const plan=index.plan(project,r,a,b,w,h,cut,chosen,k%7===0?0:48)
    let count=0,deep=0
    const expected=new Map()
    for(const p of points){
      const q=project(p.xyz),x=q.x*r,y=q.y*r
      if(q.d<=cut)deep++
      const ok=q.d<=cut&&x>=a&&x<=a+w&&y>=b&&y<=b+h
      const marker=index.marker(p)
      assert.equal(!!marker,ok)
      if(ok){
        count++
        if(p.landmark||p===chosen||k%7===0)assert.equal(marker,p)
        if(marker!==p){
          const vals=expected.get(marker)||[0,0]
          vals[0]++;vals[1]+=p.node.risk
          expected.set(marker,vals)
        }
      }
    }
    assert.equal(plan.inDepth,deep);assert.equal(plan.on,count)
    assert.equal(plan.marks.length+plan.groups.reduce((n,g)=>n+g.count,0),count)
    assert.equal(plan.culled,n-count)
    assert.equal(expected.size,plan.groups.length)
    for(const g of plan.groups)assert.deepEqual([g.count,g.flags],expected.get(g))
    groups+=plan.groups.length;visible+=count;trials++;records+=n
  }
}
assert(groups>0)
console.log({trials,records,visible,groups})
