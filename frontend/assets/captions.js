// A small screen-space label planner for a bounded local view. All geometry
// is in CSS pixels. It never moves a record, index entry or pointer target.
export class Captions {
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
    this.points=points.filter(p=>p.x>=0&&p.x<=w&&p.y>=0&&p.y<=h)
    const xs=this.points.map(p=>p.x),ys=this.points.map(p=>p.y)
    // Budget according to the actual projected footprint. Even a modest
    // graph can be smaller than one title when viewed from far enough away.
    const dx=Math.max(...xs)-Math.min(...xs),dy=Math.max(...ys)-Math.min(...ys)
    this.limit=xs.length?Math.max(1,Math.ceil((dx+42)*(dy+35)/7700)):0
    this.used=0
  }
  block(x,y,width,height){
    this.boxes.push([x+width/2,y+height/2,width/2,height/2])
  }
  available(x,y,w,h){
    if(x-w<5||x+w>this.w-5||y-h<5||y+h>this.h-5)return false
    for(const [u,v,a,b] of this.boxes)
      if(Math.abs(u-x)<w+a+3&&Math.abs(v-y)<h+b+3)return false
    for(const p of this.points){
      const dx=Math.max(0,Math.abs(x-p.x)-w),dy=Math.max(0,Math.abs(y-p.y)-h)
      if(dx*dx+dy*dy<(p.r+2)**2)return false
    }
    return true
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
        this.boxes.push([x,y,w,h])
        return {x,y,w,h,leader:d!==first}
      }
    }
  }
}
