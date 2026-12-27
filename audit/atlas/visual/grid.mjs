// Independent scan vs the bins shared by the Field, Regions and Volume.
import assert from 'node:assert/strict'
import {Captions} from '../../../frontend/assets/captions.js'

let state=522103, trials=0, free=0
const draw=x=>x*(state=(Math.imul(state,1664525)+1013904223)>>>0)/4294967296
for(const n of [0,4,16,180,649,650,651,25000]){
  const w=1480,h=950
  const points=Array.from({length:n},(_,i)=>({
    x:draw(1.2*w)-w*.1,y:draw(1.2*h)-h*.1,r:i%17?draw(8):draw(55)
  }))
  points.push({x:40,y:80,r:28},{x:80,y:160,r:32})
  const visible=points.filter(p=>p.x>=0&&p.x<=w&&p.y>=0&&p.y<=h)
  const planner=new Captions(w,h,points)
  planner.block(70,145,50,35)
  for(let step=0;step<5000;step++){
    const x=draw(w),y=draw(h),a=draw(115),b=draw(15)
    const left=x-a,right=x+a,top=y-b,bottom=y+b
    const expected=left>=5&&top>=5&&right<=w-5&&bottom<=h-5&&
      (right<=67||bottom<=142||left>=123||top>=183)&&
      visible.every(p=>{
        const u=Math.max(left,Math.min(right,p.x)),v=Math.max(top,Math.min(bottom,p.y))
        return Math.hypot(u-p.x,v-p.y)>=p.r+2
      })
    assert.equal(planner.available(x,y,a,b),expected)
    trials++
    if(expected)free++
  }
}
const edge=new Captions(200,200,[{x:80,y:80,r:8}])
assert(edge.available(110,80,20,10))
assert(!edge.available(110-1e-6,80,20,10))
assert(trials>free&&free>0)
console.log({trials,free,blocked:trials-free})
