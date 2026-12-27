// A list is authored metadata. No proximity test invents a membership, no
// member is displaced and the browsing target is a record, never a centroid.
'use strict'
const AtlasPlaces=(()=>{
  function index(records){
    const byName=new Map(),membership=new Map()
    for(const p of records){
      const key=p.info.list
      if(typeof key!=='string'||!key.trim())continue
      let group=byName.get(key)
      if(!group){
        group={title:key,members:[],first:p,folded:false}
        byName.set(key,group)
      }
      group.members.push(p)
      membership.set(p,group)
    }
    const groups=[...byName.values()]
    // Use a rotation-independent measure in world units. The largest
    // actual size also participates, so a large sphere is never absorbed.
    for(const g of groups){
      const lo=[Infinity,Infinity,Infinity],hi=lo.map(x=>-x)
      for(const p of g.members)p.local.forEach((v,i)=>{
        lo[i]=Math.min(lo[i],v-(p.radius||0))
        hi[i]=Math.max(hi[i],v+(p.radius||0))
      })
      g.span=Math.hypot(...hi.map((v,i)=>v-lo[i]))
      g.threshold=Math.min(104,30+5*Math.sqrt(g.members.length))
      g.label={title:g.title+' · '+g.members.length,place:g,priority:Math.min(100,g.first.priority+Math.min(1,g.members.length/12))}
    }
    return {groups,membership}
  }
  function update(groups,scale,adaptive,open){
    for(const g of groups){
      // Re-entering a scale yields the same membership, from either direction.
      // Quantize the extent in CSS pixels, never the member positions.
      // Stabilize half-pixel ties after a zoom and its reciprocal
      // (for example 40.5 returning as 40.49999999999999).
      const size=Math.round(g.span*scale*1e7)/1e7
      g.folded=adaptive&&g!==open&&g.members.length>=3&&Math.round(size)<Math.round(g.threshold)
    }
  }
  // Convex outline of the projected member centres. This is also the
  // projection of their 3D convex hull. It carries no physical size claim.
  function hull(points){
    const sorted=points.slice().sort((a,b)=>a[0]-b[0]||a[1]-b[1])
    function half(nodes){
      const out=[]
      for(const c of nodes){
        while(out.length>1){
          const a=out[out.length-2],b=out[out.length-1]
          if((b[0]-a[0])*(c[1]-a[1])>(b[1]-a[1])*(c[0]-a[0]))break
          out.pop()
        }
        out.push(c)
      }
      out.pop()
      return out
    }
    return half(sorted).concat(half(sorted.reverse()))
  }
  return {index,update,hull}
})()
