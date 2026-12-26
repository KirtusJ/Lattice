import {Orbit} from '../../frontend/assets/orbit.js'
import assert from 'node:assert/strict'
const dot=(a,b)=>a.reduce((sum,v,i)=>sum+v*b[i],0)
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
const mul=(a,t)=>a.map(q=>t*q)
const add=(a,b)=>a.map((e,i)=>e+b[i])
let seed=35531
function rand(){return (seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296*2-1}
let checks=0,maxError=0
for(let i=0;i<513;i++){
  const pitch=i%3?rand()*Math.PI/2:((i/3)%2?1:-1)*Math.PI/2
  const yaw=rand()*20*Math.PI
  const project=Orbit.prototype.frame.call({yaw,pitch})
  // Intersect a ray from an orbiting eye with the plane through the origin.
  const n=[-Math.cos(pitch)*Math.sin(yaw),Math.sin(pitch),Math.cos(pitch)*Math.cos(yaw)]
  const right=[Math.cos(yaw),0,Math.sin(yaw)]
  const down=cross(n,right)
  const eye=mul(n,5)
  for(let j=0;j<256;j++){
    const xyz=j<8?[0,1,2].map(t=>j>>t&1?1:-1):[rand(),rand(),rand()]
    const ray=add(xyz,mul(eye,-1))
    const k=-dot(eye,n)/dot(ray,n)
    const onPlane=add(eye,mul(ray,k))
    const p=project(xyz)
    const errs=[p.k-k,p.x-dot(onPlane,right),p.y-dot(onPlane,down),p.d-dot(xyz,n)]
    maxError=Math.max(maxError,...errs.map(Math.abs))
    checks++
  }
}
assert.ok(maxError<1e-12)
console.log({checks,maxError})
