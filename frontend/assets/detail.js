// Spatial planning only. A cell is a set of records, never a new record.
// Ancestors contain contiguous ranges in a single immutable permutation.
export class Detail {
  constructor(points,score){
    this.frame=0
    this.score=score
    this.size=0
    this.root=points.length?this.build(points,0,null):null
  }
  build(rows,depth,parent){
    const cell={parent,start:this.size,count:rows.length,flags:0,landmark:false,depth}
    let minX=1,minY=1,minZ=1,maxX=-1,maxY=-1,maxZ=-1
    let sx=0,sy=0,sz=0
    let top=rows[0]
    for(const p of rows){
      const [x,y,z]=p.xyz
      minX=Math.min(minX,x);maxX=Math.max(maxX,x)
      minY=Math.min(minY,y);maxY=Math.max(maxY,y)
      minZ=Math.min(minZ,z);maxZ=Math.max(maxZ,z)
      sx+=x;sy+=y;sz+=z
      if(p.node.unsettled||p.node.risk>0)cell.flags++
      if(p.landmark)cell.landmark=true
      if(this.score(p)>this.score(top)||this.score(p)===this.score(top)&&p.id<top.id)top=p
    }
    const x=(minX+maxX)/2,y=(minY+maxY)/2,z=(minZ+maxZ)/2
    cell.center=[x,y,z]
    cell.xyz=[sx/rows.length,sy/rows.length,sz/rows.length]
    cell.radius=Math.hypot(maxX-x,maxY-y,maxZ-z)
    cell.top=top
    cell.samples=rows.length<4?[]:[top,rows[0],rows[rows.length>>1],rows[rows.length-1]]
    if(rows.length<=6||depth>=14||cell.radius<1e-8){
      cell.rows=rows
      if(!cell.radius&&rows.length>=6){
        // One cell may contain the entire workspace at the same coordinate.
        // Keep the two best ordinary rows to replace a selected representative.
        cell.fixed=rows.filter(p=>p.landmark)
        const ordinary=rows.filter(p=>!p.landmark).sort((p,q)=>this.score(q)-this.score(p))
        cell.pair=ordinary.slice(0,2)
        cell.alerts=ordinary.filter(p=>p.node.risk>0||p.node.unsettled).length
        cell.stack={samples:[],xyz:cell.center,radius:0,radiusOnScreen:23}
      }
      for(const p of rows){p.cell=cell;p.index=this.size++}
    }else{
      // Bisect the occupied box. Sparse regions need no empty branches.
      const bins=Array.from({length:8},()=>[])
      for(const p of rows)bins[(p.xyz[0]>x?1:0)|(p.xyz[1]>y?2:0)|(p.xyz[2]>z?4:0)].push(p)
      cell.children=bins.filter(b=>b.length).map(b=>this.build(b,depth+1,cell))
    }
    return cell
  }
  // Visibility of centers in CSS pixels. The enclosing ball survives rotation.
  // For f(u,d)=5u/(5-d), displacement is bounded by
  // (5+|f|) R / (5-d-R). Reject or collapse only with a strict margin.
  plan(project,r,left,top,w,h,cut,selected,threshold){
    const frame=++this.frame,marks=[],groups=[]
    let on=0,inDepth=0,visited=0,culled=0
    const right=left+w,bottom=top+h
    const visit=c=>{
      visited++
      const q=project(c.center),radius=c.radius+1e-10
      if(q.d-radius>cut){culled+=c.count;return}
      const whole=q.d+radius<=cut
      const bound=(5+Math.max(Math.abs(q.x),Math.abs(q.y)))*radius*r/(5-q.d-radius)
      const x=q.x*r,y=q.y*r
      if(whole&&(x+bound<left||x-bound>right||y+bound<top||y-bound>bottom)){
        inDepth+=c.count;culled+=c.count;return
      }
      const active=selected&&selected.index>=c.start&&selected.index<c.start+c.count
      const extra=active&&!selected.landmark
      if(threshold&&c.stack&&(active||c.landmark)&&c.count-c.fixed.length-Number(!!extra)>=4){
        // Every position is bitwise equal. A boundary point belongs in the
        // view exactly when the exhaustive center test admits it.
        if(q.d>cut){culled+=c.count;return}
        inDepth+=c.count
        if(x<left||x>right||y<top||y>bottom){culled+=c.count;return}
        on+=c.count
        const keep=p=>{
          p.x=x;p.y=y;p.d=q.d;p.mag=q.k;p.frame=frame
          p.inView=true;p.off=false;marks.push(p)
        }
        for(const p of c.fixed)keep(p)
        if(extra)keep(selected)
        const g=c.stack
        g.count=c.count-c.fixed.length-Number(!!extra)
        g.flags=c.alerts-Number(!!extra&&(selected.node.unsettled||selected.node.risk>0))
        g.top=extra&&selected===c.pair[0]?c.pair[1]:c.pair[0]
        g.frame=frame;g.x=x;g.y=y;g.d=q.d
        groups.push(g)
        return
      }
      if(threshold&&whole&&!active&&!c.landmark&&c.count>=4&&bound<threshold&&
          x-bound>=left&&x+bound<=right&&y-bound>=top&&y+bound<=bottom){
        inDepth+=c.count;on+=c.count
        const center=project(c.xyz)
        c.x=center.x*r;c.y=center.y*r;c.d=center.d
        c.radiusOnScreen=Math.min(10,2.25+Math.log2(c.count)*.70)
        c.frame=frame
        groups.push(c)
        return
      }
      if(c.children){for(const child of c.children)visit(child);return}
      for(const p of c.rows){
        const v=project(p.xyz)
        if(v.d>cut){culled++;continue}
        inDepth++
        const a=v.x*r,b=v.y*r
        if(a<left||a>right||b<top||b>bottom){culled++;continue}
        p.x=a;p.y=b;p.d=v.d;p.mag=v.k;p.frame=frame
        p.inView=true;p.off=false
        marks.push(p)
        on++
      }
    }
    if(this.root)visit(this.root)
    return {on,inDepth,marks,groups,visited,culled}
  }
  // An old coordinate never counts as a current hit or wire endpoint.
  marker(p){
    if(p.frame===this.frame)return p
    if(p.cell.stack?.frame===this.frame)return p.cell.stack
    for(let c=p.cell;c;c=c.parent)if(c.frame===this.frame)return c
    return null
  }
}
