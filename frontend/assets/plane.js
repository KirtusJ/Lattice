// A flat diagram is an independent chart. Classify the actual binary64
// coordinates, without fitting a tolerance or testing just one projection.
'use strict'
const AtlasPlane=(()=>{
  // Metric contract: each coordinate is zero or in [1e-12,1e12] in
  // magnitude. The least possible exponent is -40. Scaling by 2^92
  // shifts even the final significand bit above the binary point.
  const integer=x=>BigInt(x*2**92)
  const cross=([x,y,z],[u,v,w])=>[y*w-z*v,z*u-x*w,x*v-y*u]
  const scalar=([x,y,z],[u,v,w])=>x*u+y*v+z*w
  const unit=a=>{
    const xyz=a.map(Number),mag=Math.hypot(...xyz)
    return xyz.map(x=>x/mag)
  }
  const X=[1,0,0],Y=[0,1,0],Z=[0,0,1]
  function describe(points){
    const origin=points[0].xyz.map(integer)
    const fixed=[true,true,true]
    let line,normal
    for(const p of points){
      const d=p.xyz.map((x,i)=>integer(x)-origin[i])
      for(let i=0;i<3;i++)if(d[i])fixed[i]=false
      if(!line){
        if(d.some(Boolean))line=d
      }else if(!normal){
        const w=cross(line,d)
        if(w.some(Boolean))normal=w
      }else if(scalar(d,normal)!==0n){
        return {rank:3,fixed:[false,false,false],intrinsic:null}
      }
    }
    if(!line)return {rank:0,fixed,intrinsic:[X,Y,Z]}
    // Any plane through a line works. Choose the least parallel reference
    // axis, so a line straight down Z remains visible.
    const u=unit(line)
    const i=u.map(Math.abs).indexOf(Math.min(...u.map(Math.abs)))
    const n=normal?unit(normal):unit(cross(u,[X,Y,Z][i]))
    return {rank:normal?2:1,fixed,intrinsic:[u,unit(cross(n,u)),n]}
  }
  function maps(points){
    const a=describe(points)
    const charts=[
      {key:'xy',name:'X–Y',axes:[X,Y,Z],exact:a.fixed[2]},
      {key:'xz',name:'X–Z',axes:[X,Z,Y],exact:a.fixed[1]},
      {key:'yz',name:'Y–Z',axes:[Y,Z,X],exact:a.fixed[0]}
    ]
    if(a.intrinsic&&!a.fixed.some(Boolean))
      charts.push({key:'uv',name:'U–V',axes:a.intrinsic,exact:true})
    return {rank:a.rank,charts}
  }
  return {describe,maps}
})()
