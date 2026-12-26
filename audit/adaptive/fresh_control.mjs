import assert from 'node:assert/strict'
import {Detail} from '../../frontend/assets/detail.js'
import {Orbit} from '../../frontend/assets/orbit.js'
let random=74266
const rand=()=>((random=Math.imul(random,1103515245)+12345>>>0)>>>0)/4294967296
const signed=()=>2*rand()-1
let counts={sets:0,frames:0,points:0,grouped:0,edge_cases:0,marks:0}
for(const [name,n] of [['all-same',5000],['vertices',10000],['thin',25000],['tiny',9000],['sheet',2000],['line',25000],['wall',2000],['landmarks',25000],['random',25000],['trim',19]]){
 const points=Array.from({length:n},(_,i)=>{
  const xyz=({
   'all-same':()=>[1,1,1],
   'vertices':()=>[0,1,2].map(j=>i>>j&1?1:-1),
   'thin':()=>[signed(),signed(),((i%2)?1:-1)*rand()*1e-8],
   'tiny':()=>[1,1,1].map(x=>x-1e-10*rand()),
   'sheet':()=>[signed(),0,signed()],
   'line':()=>[Math.pow(.9,i),0,0],
   'wall':()=>[-1,signed(),signed()],
   'landmarks':()=>[signed(),signed(),signed()],
   'random':()=>[signed(),signed(),signed()],
   'trim':()=>[Math.pow(.52,i),0,0]
  })[name]()
  return {id:String(i),xyz,node:{unsettled:i%41===0,risk:i%13===0?2:i%7===0?1:0},score:i%6,landmark:name==='landmarks'||i%1093===0}
 })
 const index=new Detail(points,p=>p.score)
 counts.sets++
 for(let frame=0;frame<52;frame++){
  const yaw=frame%5?Math.PI*signed():0,pitch=frame%2?Math.PI*signed()/2:Math.PI/2*(frame%3-1)
  const project=Orbit.prototype.frame.call({yaw,pitch})
  const r=frame%2?Math.pow(10,rand()*4+1):10
  const cut=[2,-Math.sqrt(3),0,Math.sqrt(3),2*signed()][frame%5]
  const anchor=points[Math.floor(rand()*n)]
  const chosen=frame%4?points[Math.floor(rand()*n)]:null
  const q=project(anchor.xyz)
  const w=300+1200*rand(),h=100+900*rand()
  const left=[q.x*r,q.x*r-w,q.x*r-w/2,-w/2][frame%4]
  const top=[q.y*r-h,q.y*r,q.y*r-h/2,-h/2][frame%4]
  const depth=frame%2?q.d:cut
  const threshold=frame%9===0?0:50
  const out=index.plan(project,r,left,top,w,h,depth,chosen,threshold)
  const actual=new Map()
  let inDepth=0,on=0
  for(const p of points){
   const v=project(p.xyz),x=v.x*r,y=v.y*r
   const within=v.d<=depth
   if(within)inDepth++
   const hit=within&&x>=left&&x<=left+w&&y>=top&&y<=top+h
   const marker=index.marker(p)
   assert.equal(hit,!!marker)
   if(x===left||x===left+w||y===top||y===top+h||v.d===depth)counts.edge_cases++
   if(!hit)continue
   on++
   if(!threshold||p.landmark||p===chosen)assert.equal(marker,p)
   if(marker===p){assert.equal(p.x,x);assert.equal(p.y,y);counts.marks++;continue}
   const stats=actual.get(marker)||[0,0]
   stats[0]++
   stats[1]+=+(p.node.unsettled||p.node.risk>0)
   actual.set(marker,stats)
   counts.grouped++
  }
  for(const g of out.groups){
   assert.deepEqual(actual.get(g),[g.count,g.flags])
   assert.equal(g.x>=left&&g.x<=left+w&&g.y>=top&&g.y<=top+h,true)
  }
  assert.equal(out.inDepth,inDepth);assert.equal(out.on,on);assert.equal(out.culled,n-on)
  counts.points+=n;counts.frames++
 }
}
console.log(counts)
