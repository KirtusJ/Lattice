// Pure geometry only. Use the shipped JS projection with a synthetic canvas
// rectangle. Browser painting, text and pointer behavior require separate QA.
import {strict as assert} from 'node:assert'
import {Orbit} from '../../frontend/assets/orbit.js'

const corners=Array.from({length:8},(_,i)=>[1,2,4].map(bit=>i&bit?1:-1))
const axis=[-1,-.5,0,.5,1]
const points=axis.flatMap(x=>axis.flatMap(y=>axis.map(z=>[x,y,z])))
const overflow={hidden:true,offsetHeight:32}
const peel={value:'91'}
globalThis.document={getElementById:id=>({overflow,peel})[id]}
const sizes=[[320,225],[390,570],[620,510],[960,705],[1280,780]]
let samples=0,poses=0,clipped=0,worst=0
const eps=1e-8
for(const [w,h] of sizes)for(const hidden of [false,true]){
  overflow.hidden=hidden
  const m={el:{clientWidth:w,clientHeight:h},scale:1}
  const camera=Object.assign(Object.create(Orbit.prototype),{mesh:m,paint(){}})
  const top=hidden?0:overflow.offsetHeight+14
  const bottom=h<300?44:32
  function box(p) {
    return [m.x+camera.radius*p.x,m.y+camera.radius*p.y]
  }
  function visible([x,y]){
    return x>=9-eps&&x<=w-9+eps&&y>=top+9-eps&&y<=h-bottom-9+eps
  }
  camera.fit()
  assert.equal(peel.value,'0')
  assert(corners.map(camera.frame()).map(box).every(visible))
  const base={x:m.x,y:m.y,r:camera.radius}
  for(let a=0;a<16;a++)for(let b=0;b<9;b++){
    const yaw=a*Math.PI/8,pitch=(b-4)*Math.PI/8
    m.x=base.x;m.y=base.y;camera.radius=base.r
    camera.home=null // free camera control
    camera.turn(yaw-camera.yaw,pitch-camera.pitch)
    const project=camera.frame()
    const over=corners.map(project).map(box).map(([x,y])=>Math.max(-x,x-w,-y,y-h,0))
    if(Math.max(...over)>eps)clipped++
    worst=Math.max(worst,...over)
    camera.fit()
    camera.turn(yaw-camera.yaw,pitch-camera.pitch)
    assert(corners.map(camera.frame()).map(box).every(visible),'fitted turn clips a corner')
    assert(camera.radius<=base.r+eps)
    camera.turn(-.54-camera.yaw,.32-camera.pitch)
    assert(Math.abs(m.x-base.x)<eps&&Math.abs(m.y-base.y)<eps&&Math.abs(camera.radius-base.r)<eps)
    m.x+=28
    camera.turn(.42,.60)
    assert(Math.abs(m.x-base.x-28)<eps,'panning opts out')
    camera.yaw=yaw;camera.pitch=pitch
    camera.fit(false)
    for(const q of points){
      const p=project(q)
      assert(p.k>0&&Number.isFinite(p.k))
      assert(Math.hypot(p.x,p.y)<=5*Math.sqrt(3/22)+eps)
      assert(Math.abs(Math.hypot(p.x/p.k,p.y/p.k,p.d)-Math.hypot(...q))<eps)
      assert(visible(box(p)))
      samples++
    }
    poses++
  }
}
console.log('Fitted poses',poses,'grid observations',samples,'all in frame at unit zoom')
console.log('Corner overruns on fitted turns: 0; pan preserved; round trip stable')
console.log('Orientations with clipped corners at the initial fixed radius',clipped,'of',poses)
console.log('Maximum observed corner overrun in px',worst.toFixed(2))
