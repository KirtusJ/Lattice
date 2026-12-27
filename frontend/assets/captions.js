// A small screen-space label planner for a bounded local view. All geometry
// is in CSS pixels. It never moves a record, index entry or pointer target.
export class Captions {
  // Shared marker and caption geometry. The key light is partly fixed to
  // the cube and partly to the viewer so the glint moves without losing
  // contrast on the back side. This is a visual cue, not photometry.
  static light({yaw=0,pitch=0}={}){
    const c=Math.cos(yaw),s=Math.sin(yaw)
    const u=-.55*c+.58*s,v=.58*c+.55*s
    return {x:-.26+.28*u,y:-.29+.28*(-.60*Math.cos(pitch)-v*Math.sin(pitch))}
  }
  static stops(color){
    // Current themes supply six-digit sRGB tokens. Keep unknown palettes
    // usable without inventing a different role for a high-contrast theme.
    const tint=t=>{
      if(!/^#[0-9a-f]{6}$/i.test(color))return color
      const mix=i=>Math.round(parseInt(color.slice(i,i+2),16)*(1-Math.abs(t))+255*Math.max(t,0))
      return [mix(1),mix(3),mix(5)]
    }
    return [[0,tint(.94)],[.18,tint(.61)],[.46,tint(0)],[.82,tint(-.24)],[1,tint(-.55)]]
  }
  static ramp(color){
    return Captions.stops(color).map(([t,c])=>[t,Array.isArray(c)?'rgb('+c.join(',')+')':c])
  }
  static ball(ctx,x,y,r,ramp,key){
    const paint=ctx.createRadialGradient(x+key.x*r,y+key.y*r,0,x,y,r)
    if(paint?.addColorStop)for(const [stop,color] of ramp)paint.addColorStop(stop,color)
    ctx.fillStyle=paint||ramp[2][1]
    ctx.beginPath()
    ctx.arc(x,y,r,0,2*Math.PI)
    ctx.fill()
  }

  // Advance width alone does not bound painted ink. A valid label can
  // contain zero-width format characters or a tower of combining marks.
  // Use the record ID in the graph only, preserving the authored title.
  static title(ctx,text,id,size,limit){
    if(/^[ -~]+$/.test(text))return text
    const prefix=Array.from(text).slice(0,limit).join('')
    const q=ctx.measureText(prefix)
    const width=q.actualBoundingBoxLeft+q.actualBoundingBoxRight
    const height=q.actualBoundingBoxAscent+q.actualBoundingBoxDescent
    if(q.width===0||width<=0||height<=0||width>q.width+size*2||
      q.actualBoundingBoxAscent>size*1.6||q.actualBoundingBoxDescent>size*.8)return '#'+id
    return text
  }
  constructor(w,h,points){
    this.w=w
    this.h=h
    this.boxes=[]
    // Keep one exact placement rule for both a sparse scene and a close
    // view into a dense one. A point belongs to just its center bin. The
    // query expands by the largest marker radius before testing circles.
    this.stride=Math.floor(w/40)+1
    this.pad=0
    this.bins=new Map()
    let x0=w,y0=h,x1=0,y1=0
    for(const p of points){
      if(p.x<0||p.x>w||p.y<0||p.y>h)continue
      x0=Math.min(x0,p.x);y0=Math.min(y0,p.y)
      x1=Math.max(x1,p.x);y1=Math.max(y1,p.y)
      this.pad=Math.max(this.pad,p.r+2)
      const id=Math.floor(p.y/40)*this.stride+Math.floor(p.x/40)
      let bin=this.bins.get(id)
      if(!bin){bin=[];this.bins.set(id,bin)}
      bin.push(p)
    }
    // Budget according to the actual projected footprint. Even a modest
    // graph can be smaller than one title when viewed from far enough away.
    this.limit=this.bins.size?Math.max(1,Math.ceil((x1-x0+42)*(y1-y0+35)/7700)):0
    this.used=0
  }
  block(x,y,width,height){
    this.boxes.push([x+width/2,y+height/2,width/2,height/2])
  }
  available(x,y,w,h,own=null){
    if(x-w<5||x+w>this.w-5||y-h<5||y+h>this.h-5)return false
    for(const box of this.boxes){
      if(box===own)continue
      const [u,v,a,b]=box
      if(Math.abs(u-x)<w+a+3&&Math.abs(v-y)<h+b+3)return false
    }
    // A dense field usually has a point inside the box itself. Check the
    // center bin before walking its neighbors to reject crowded spots early.
    const center=Math.floor(y/40)*this.stride+Math.floor(x/40)
    const nearby=this.bins.get(center)
    if(nearby&&collides(nearby,x,y,w,h))return false
    const left=Math.floor(Math.max(0,x-w-this.pad)/40)
    const right=Math.floor(Math.min(this.w,x+w+this.pad)/40)
    const top=Math.floor(Math.max(0,y-h-this.pad)/40)
    const bottom=Math.floor(Math.min(this.h,y+h+this.pad)/40)
    for(let i=top;i<=bottom;i++)for(let j=left;j<=right;j++){
      const id=i*this.stride+j
      if(id===center)continue
      const bin=this.bins.get(id)
      if(bin&&collides(bin,x,y,w,h))return false
    }
    return true
  }
  // An isolated selection can be deep in a crowded cloud. Look beyond the
  // usual anchors for its nearest clear nameplate, reserving that space
  // before any other title. Cap the search cost even on large displays.
  distant(p,width){
    const w=width/2+5,h=11
    const dx=Math.max(10,this.w/125),dy=Math.max(8,this.h/100)
    let best=Infinity,box
    for(let y=h+5;y<=this.h-h-5;y+=dy){
      const v=(p.y-y)**2
      if(v>=best)continue
      for(let x=w+5;x<=this.w-w-5;x+=dx){
        const d=(p.x-x)**2+v
        if(d>=best||!this.available(x,y,w,h))continue
        best=d;box=[x,y,w,h]
      }
    }
    if(!box)return
    this.used++
    this.boxes.push(box)
    return {x:box[0],y:box[1],w,h,box,leader:true}
  }
  place(p,width,selected=false){
    if(!selected&&this.used>=this.limit)return
    if(p.x<0||p.x>this.w||p.y<0||p.y>this.h)return
    const w=width/2+5,h=selected?11:10
    const first=p.r+4
    for(const d of selected?[first,first+16,first+36,first+60,first+88]:[first]){
      const dx=d+w,dy=d+h
      for(const [u,v] of [[0,dy],[0,-dy],[dx,0],[-dx,0],[w,dy],[-w,dy],[w,-dy],[-w,-dy]]){
        const x=p.x+u,y=p.y+v
        if(!this.available(x,y,w,h))continue
        this.used++
        const box=[x,y,w,h]
        this.boxes.push(box)
        return {x,y,w,h,box,leader:d!==first}
      }
    }
  }
}

function collides(bin,x,y,w,h){
  for(const p of bin){
    const dx=Math.max(0,Math.abs(x-p.x)-w),dy=Math.max(0,Math.abs(y-p.y)-h)
    if(dx*dx+dy*dy<(p.r+2)**2)return true
  }
  return false
}
