import {Board} from './board.js'
import {Field} from './field.js'
import {TimeRoom} from './time.js'
import {Mesh} from './mesh.js'
import {Actions} from './actions.js'

const $=id=>document.getElementById(id)
const all=s=>Array.from(document.querySelectorAll(s))
const mobile=()=>matchMedia('(max-width:800px)').matches
const session=document.querySelector('meta[name="lattice-session"]').content
const esc=x=>String(x).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const icon=name=>`<svg aria-hidden="true" class="ico"><use href="#region-glyph-${name}"/></svg>`
const defaults={excerpts:true,placements:true,detail:'auto',rank:'review',projection:'3d',dust:true,theme:'dark',motion:true,density:'comfortable',labels:'auto',max:40,depth:2,author:'Local',refresh:true}
const pageNames={board:'Work board',mesh:'Dependency mesh',records:'All records',review:'Review',protocols:'Protocols',locks:'Baselines'}
// A cycle may also have an independent stale pin. Queue counts can overlap.
const queues={
  liveQueue:{
    name:'Open checks',
    match:n=>n.unsettled||n.reviewPending||n.reviewInvalid||
      (!n.historicalReview&&(n.risk===1||['Disagree','Revisit'].includes(n.reviewOutcome))),
    note:'Check changed pins, missing canon, pending or invalid judgments and current Revisit or Disagree findings. For indirect changes, use Mesh.',
    empty:'No open checks. This does not imply approval.'
  },
  historyQueue:{
    name:'Historical', match:n=>n.historicalReview,
    note:'Selected judgments about other revisions. Inspect the original subject before drawing a new conclusion.',
    empty:'No historical judgments.'
  },
  shapeQueue:{
    name:'Topology', match:n=>n.cycle||n.orphan,
    note:'Cycles and isolated records can be intentional. A record with a separate warning also appears in Open checks.',
    empty:'No cycles or isolated records.'
  }
}
const roles=['Catalyst','Active','Seed']
function read(name,other){
  try{return JSON.parse(localStorage.getItem('lattice.v1.'+name))??other}catch{return other}
}
function save(name,value){
  try{localStorage.setItem('lattice.v1.'+name,JSON.stringify(value))}catch{notify('Preferences are temporary in this browser.')}
}
let timeout
function notify(text){
  $('toast').textContent=text
  clearTimeout(timeout)
  timeout=setTimeout(()=>$('toast').textContent='',4200)
}
function fail(error){
  console.error(error)
  if($('modal').open&&$('error'))$('error').textContent=error.message
  else notify(error.message)
}
window.addEventListener('unhandledrejection',e=>{fail(e.reason);e.preventDefault()})

class Lattice {
  constructor(){
    this.settings={...defaults,...read('settings',{})}
    this.space=new URLSearchParams(location.search).get('space')||'main'
    this.page='mesh'
    this.queue='liveQueue'
    this.roles=new Set(roles)
    this.inspector=!mobile()
    this.lens=''
    this.tab=0
    this.lock=null
    this.kind=''
    this.filter=''
    this.key=null
    this.version=null
    this.offset=0
    this.counter=this.panelSeq=this.drawSeq=0
    this.applySettings()
    this.field=new Field(this)
    this.mesh=new Mesh(this)
    this.actions=new Actions(this,{$,esc,icon,notify,fail,defaults})
    this.board=new Board(this,{$,esc,icon,notify})
    this.time=new TimeRoom(this,{esc,icon,notify})
    this.bind()
  }
  get node(){return this.byID.get(this.key)}
  applySettings(){
    const s=this.settings
    document.documentElement.dataset.theme=s.theme==='system'?(matchMedia('(prefers-color-scheme: light)').matches?'light':'dark'):s.theme
    document.documentElement.dataset.motion=s.motion?'on':'off'
    document.body.classList.toggle('compact',s.density==='compact')
    if(this.data){save('settings',s);this.draw(true)}
  }
  async post(path,payload,asText=false,signal){
    const r=await fetch(path,{method:'POST',signal,headers:{'Content-Type':'application/json','X-Lattice':session},body:payload})
    if(asText&&r.ok)return r.text()
    const data=await r.json()
    if(!r.ok)throw Object.assign(new Error([data.message,data.field].filter(Boolean).join(' · ')),{status:r.status,code:data.code,field:data.field})
    return data
  }
  envelope(p){
    // Bind reads from an existing view, including copy and download. State
    // and generation probes intentionally discover replacements. Each write
    // instead carries the snapshot at which its draft was opened.
    const bound=['query','comparison','rows','command','export'].includes(p.action)
    const snapshot=bound?this.data?.snapshot:undefined
    return JSON.stringify({lock:this.lock,space:this.space,snapshot,...p})
  }
  async raw(p){
    const r=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-Lattice':session},body:this.envelope(p)})
    if(!r.ok)throw new Error((await r.json()).message)
    return r.text()
  }
  api(p,signal){return this.post('/api',this.envelope(p),false,signal)}
  query(query,params={}){
    return this.api({action:'query',expected:this.data?.generation,request:{query,...(this.lock&&!['diff','summary'].includes(query)?{lock:this.lock}:{}),...params}})
  }
  async load(prefer,reset=false,passive=false,exact=null,{source,retry=true,entrySnapshot}={}){
    if(this.time.opened)return
    const seq=++this.counter
    this.invalidatePanel()
    this.trail=null
    const panel=this.panelSeq
    let d
    try{d=await this.api({action:'state',compact:true,snapshot:entrySnapshot})}
    catch(e){
      if(seq!==this.counter)return
      if(!this.lock||e.code!=='missing'||e.field!=='lock')throw e
      // A restored workspace need not include this baseline. Keep its
      // read-only guard until a valid live snapshot has actually arrived.
      d=await this.api({action:'state',compact:true,lock:null})
      if(seq!==this.counter)return
      this.lock=null
      this.lostBaseline=true
      prefer=null;exact=null;passive=false;retry=false
      notify('Workspace changed. The previous baseline is unavailable. Live editing is enabled.')
    }
    if(seq!==this.counter)return
    if(entrySnapshot&&!d.nodes.some(n=>n.id===prefer))throw Error('Record unavailable in this workspace.')
    if(this.lock)this.lostBaseline=false
    // A replacement may preserve generation, id and revision number.
    // Never resolve an exact time selection against a different opening.
    if(source&&source!==d.snapshot){
      prefer=null;exact=null;passive=false
      notify('Workspace changed during playback. Showing the refreshed selection.')
    }
    // A record chosen during a delayed state fetch owns the inspector.
    if(panel!==this.panelSeq){
      prefer=null;exact=null;passive=true
    }
    if(d.displayEdges){
      const rows=d.nodes
      d.edges=d.displayEdges.map(([i,j,f])=>({source:rows[i].id,to:rows[j].id,drift:f&3,noCanon:!!(f&4)}))
      delete d.displayEdges
    }
    // A same-generation replacement also invalidates a passive historical
    // selection. An ordinary append can still preserve a cited revision.
    if(this.data?.generation>=d.generation&&this.data.snapshot!==d.snapshot)passive=false
    // State and inspector can arrive before the replacement layout. Never
    // let a new revision capture, pick or annotate a previous source's point.
    if(this.data&&(this.data.snapshot!==d.snapshot||this.renderLock!==this.lock))
      this.mesh.detach()
    const regions=document.querySelector('nav [data-a="regions"]')
    document.querySelector('nav [data-a="atlas"]').hidden=!d.metric
    regions.disabled=!!this.lock
    regions.title=this.lock?'Return to live to browse regions':'Browse one section at a time'
    this.renderLock=this.lock
    if(!this.data&&!this.opening&&(d.cards.length||!d.nodes.length)){
      this.page='board'
      this.inspector=false
    }
    this.data=d
    this.byID=new Map(d.nodes.map(n=>[n.id,n]))
    if(!this.field.initialized&&!this.lock){
      this.field.enabled=d.nodes.length>180
      this.field.initialized=true
    }
    const suggested=d.survey?['arch-card','arch-tip','cu']:d.name==='Archipelago'?['moonwake','lamp-plan','landing-15-lantern-reach']:d.name==='Nine Knocks'?['vote','dives','jars']:d.name==='Glass Bay'?['camera','gauge','pack']:
      d.name==='Glassfin Observatory'?['paper','cal','sight']:
      d.name==='Browser review'?['action','run','c3']:[]
    const retain=passive&&this.byID.has(this.key)
    this.key=[prefer,this.key,suggested[0],d.nodes[0]?.id].find(k=>this.byID.has(k))||null
    if(!retain){this.requested=this.key===prefer?exact:null;this.tab=0}
    this.version=this.requested&&this.requested!==this.node?.version?this.requested:null
    this.axisKey='axes.'+JSON.stringify([d.preferenceKey,d.name,!!d.survey])
    const axes=read(this.axisKey,d.survey?['East × 80 m','South × 80 m','Depth × 45 + 45 m']:[])
    this.axes=[0,1,2].map(i=>Array.isArray(axes)&&typeof axes[i]==='string'?axes[i].slice(0,32):'')
    this.pinName='pins.'+d.preferenceKey
    this.pins=read(this.pinName,suggested)
    if(!Array.isArray(this.pins))this.pins=suggested
    this.pins=this.pins.filter(k=>typeof k==='string'&&/^[A-Za-z0-9._-]+(@[1-9][0-9]{0,4})?$/.test(k))
    document.title=d.name+' · Lattice'
    $('name').textContent=d.name
    $('local').innerHTML=`${d.driver==='sqlite'?'SQLite':'Document'} · Local<span class="mono">g${d.generation}</span>`
    this.queueCounts=Object.fromEntries(Object.entries(queues).map(([key,q])=>[key,d.nodes.filter(q.match).length]))
    this.counts={board:d.cards.length,records:d.nodes.length,review:this.queueCounts.liveQueue,
                 protocols:d.nodes.filter(n=>n.kind==='Protocol').length}
    for(const [k,v] of Object.entries(this.counts))$('count-'+k).textContent=v||''
    for(const role of roles)$('role-'+role).textContent=d.nodes.filter(n=>n.role===role).length
    if(!this.key)this.inspector=false
    if(this.lens&&this.key)await this.calculateLens()
    this.navigation()
    try{await Promise.all([this.draw(reset),this.inspect(null,null,retry)])}
    catch(e){
      if(e.status!==409)throw e
      if(seq!==this.counter)return
      if(!retry)throw e
      notify('Workspace changed. Showing the refreshed selection.')
      return this.load(null,true,false,null,{retry:false})
    }
    $('boot').hidden=true
  }
  async edit(changes,expected,prefer,toast,jsonFields,worldSpan,placement){
    if(this.lock||this.renderLock!==this.lock)throw new Error('Return to live before editing.')
    const seq=this.actions.seq
    const snapshot=this.actions.editSnapshot
    if(!snapshot)throw new Error('Reopen the editor to bind this change to its source.')
    const result=await this.api({action:'apply',changes,expected,snapshot,jsonFields,worldSpan,placement})
    if(seq!==this.actions.seq){
      notify(`Earlier save completed at g${result.generation}. Review the new generation before saving another draft.`)
      if(!$('modal').open)await this.load(null,false,true)
      return
    }
    this.actions.close()
    if(jsonFields&&(this.page!=='board'||changes[0].op==='create')){
      this.reset()
      if(changes[0].op==='create')this.page='mesh'
    }
    if(this.page!=='board')this.inspector=true
    else if(changes[0].op==='create')this.reset()
    await this.load(prefer)
    notify(toast||`Saved generation ${result.generation}`)
  }
  setAxes(axes){
    this.axes=axes
    save(this.axisKey,axes)
  }
  pinKey(){
    const exact=this.key+'@'+(this.version||this.node?.version)
    return this.pins.includes(exact)||this.version||!this.pins.includes(this.key)?exact:this.key
  }
  navigation(){
    for(const b of all('[data-page]')){
      b.classList.toggle('active',b.dataset.page===this.page)
      if(b.dataset.page===this.page)b.setAttribute('aria-current','page')
      else b.removeAttribute('aria-current')
    }
    for(const b of all('[data-filter]'))b.setAttribute('aria-pressed',this.roles.has(b.dataset.filter))
    $('pinned').innerHTML=this.pins.map(pin=>{
      const [k,v]=pin.split('@'),n=this.byID.get(k)
      if(!n)return ''
      const hint=v?`Saved revision · ${k} v${v}`:`Follows selection · ${k} v${n.version}`
      return `<button data-id="${esc(k)}" ${v?'data-version="'+v+'"':''} title="${esc(hint)}" aria-label="${esc(hint)}">
        ${icon(v?'bookmark':'pin')}<span class="truncate">${esc(v?k:n.title)}</span><small>v${v||n.version}</small></button>`
    }).join('')||'<p>Pin a revision from the inspector.</p>'
    all('[data-a="create"]').forEach(b=>b.disabled=!!this.lock)
    $('aside').hidden=!this.inspector||!this.key
    all('[data-a="inspect"]').forEach(b=>b.setAttribute('aria-pressed',this.inspector))
    all('[data-a="pin"]').forEach(b=>{
      const key=this.pinKey(),on=this.pins.includes(key)
      b.setAttribute('aria-pressed',on)
      b.title=on?(key===this.key?'Remove record shortcut':'Remove saved revision'):'Pin this exact revision'
      b.setAttribute('aria-label',b.title)
    })
  }
  invalidatePanel(){
    this.panelSeq++
    $('panel').replaceChildren()
    $('panel').setAttribute('aria-busy','true')
  }
  async inspect(section,index,retry=true){
    this.invalidatePanel()
    const seq=this.panelSeq
    this.navigation()
    if(!this.inspector||!this.key)return
    if(section)this.pages[section]=index
    else this.pages={}
    let res
    try{
      res=await this.api({action:'panel',id:this.key,version:this.version,tab:this.tab,
        pages:this.pages,snapshot:this.data.snapshot})
    }catch(e){
      if(seq!==this.panelSeq)return
      if(this.version&&e.code==='missing'&&e.field==='version'){
        // A restored file can lack a revision saved in browser preferences.
        // Never silently substitute the head for an exact shortcut.
        $('panel').innerHTML=`<div class="tile"><h3>Saved revision unavailable</h3>
          <p>${esc(this.key)} v${this.version} is absent from this workspace. Check the source or remove the shortcut using the pin button.</p>
          <button class="thin" data-id="${esc(this.key)}">View selected v${this.node.version}</button></div>`
        $('panel').setAttribute('aria-busy','false')
        return
      }
      if(e.status!==409){
        $('panel').textContent='Could not load this record. Try again or refresh the workspace.'
        $('panel').setAttribute('aria-busy','false')
        throw e
      }
    }
    if(seq!==this.panelSeq)return
    if(!res||res.generation!==this.data.generation||res.snapshot!==this.data.snapshot){
      if(this.opening)throw Error('Workspace changed during opening.')
      if(!retry){
        $('panel').textContent='Workspace changed repeatedly. Refresh before continuing.'
        $('panel').setAttribute('aria-busy','false')
        return
      }
      notify('Workspace changed. Showing the refreshed selection.')
      return this.load(null,false,false,null,{retry:false})
    }
    $('panel').innerHTML=res.html
    $('panel').setAttribute('aria-busy','false')
    if(section){
      const pager=$('panel').querySelector(`[data-anchor="${section}"]`)
      pager?.scrollIntoView({block:'start'})
      pager?.querySelector('button:last-child')?.focus({preventScroll:true})
    }
  }
  focusStep(direction='nextStep'){
    if(!this.trail)return
    const active=document.querySelector(`#context [data-a="${direction}"]:enabled`)
    const fallback=document.querySelector('.trail button:enabled:not([data-a=clear]),.trail button:only-child')
    ;(active||fallback||document.querySelector('.trail [data-a=clear]'))?.focus({preventScroll:true})
  }
  async select(key,version=null,origin=''){
    if(!this.byID.has(key)){
      notify(this.lock?'Outside this baseline. Return to live to inspect the record.':'This record is unavailable.')
      return
    }
    if($('modal').open)this.actions.close()
    document.body.classList.remove('nav-on')
    this.invalidatePanel()
    const same=this.key===key
    const exiting=this.trail&&!this.trail.path.includes(key)
    if(exiting)this.trail=null
    this.key=key
    this.requested=version
    this.version=version&&version!==this.node.version?version:null
    this.inspector=true
    this.tab=0
    if(this.page==='mesh')this.mesh.selected()
    this.navigation()
    if(this.lens&&!same)await this.calculateLens()
    if(this.page==='board')this.board.highlight()
    else if(this.page!=='mesh'||this.lens||this.hub||this.trail||exiting||!this.mesh.points.has(key))await this.draw()
    await this.inspect()
    if(this.key!==key||$('modal').open)return
    if(mobile())$('aside').querySelector('[data-a=close]').focus()
    else if(origin&&document.activeElement===document.body){
      const suffix=origin==='pinned'?(version?`[data-version="${version}"]`:':not([data-version])'):''
      const expected=origin==='panel'?'#panel [data-tab="0"]':`#${origin} [data-id="${CSS.escape(key)}"]${suffix}`
      document.querySelector(expected)?.focus({preventScroll:true})
    }
  }
  async calculateLens(){
    if(!this.lens||!this.key)return
    const graph=await this.query('graph',{id:this.key})
    if(graph.root===this.key)this.distances=new Map(graph.nodes.map(n=>[n.id,n]))
  }
  async changeLens(lens){
    if(!this.key)return
    this.trail=null
    this.page='mesh'
    this.lens=this.lens===lens?'':lens
    await this.calculateLens()
    this.offset=0
    this.navigation()
    await this.draw(true)
  }
  reset(){
    this.trail=null
    this.roles=new Set(roles)
    this.board.reset()
    this.kind=this.filter=this.lens=''
    this.offset=0
    this.navigation()
  }
  go(page){
    document.body.classList.remove('nav-on')
    this.page=page
    this.queue='liveQueue'
    this.reset()
    if(mobile()||page==='board')this.inspector=false
    this.navigation()
    return this.draw()
  }
  async follow(route){
    this.actions.close()
    this.reset()
    this.page='mesh'
    this.trail=route
    this.requested=null
    this.version=null
    this.tab=0
    this.key=route.path[0]
    if(mobile())this.inspector=false
    await Promise.all([this.draw(true),this.inspect()])
    this.focusStep()
  }
  filtered(){
    if(this.trail)return this.trail.path.map(k=>this.byID.get(k))
    let nodes=this.data.nodes
    if(this.page==='review')nodes=nodes.filter(queues[this.queue].match)
    if(this.page==='board')nodes=nodes.filter(n=>n.kind==='Work item')
    if(this.page==='protocols')nodes=nodes.filter(n=>n.kind==='Protocol')
    if(this.page==='mesh'&&this.lens){
      nodes=nodes.filter(n=>{
        const t=this.distances?.get(n.id)
        if(!t)return false
        const ds=this.lens==='impact'?[t.impact]:[t.impact,t.dependencies]
        return ds.some(x=>x>=0&&x<=this.settings.depth)
      })
    }
    return nodes.filter(n=>this.roles.has(n.role)&&(!this.kind||n.kind===this.kind)&&(!this.filter||
      (this.filter==='direct'?n.risk===1:this.filter==='indirect'?n.risk>1:n[this.filter])))
  }
  visible(nodes){
    const max=this.settings.max
    if(nodes.length<=max)return nodes
    const allowed=new Set(nodes.map(n=>n.id))
    const links=new Map(nodes.map(n=>[n.id,new Set()]))
    for(const e of this.data.edges)if(allowed.has(e.source)&&allowed.has(e.to)){
      links.get(e.source).add(e.to)
      links.get(e.to).add(e.source)
    }
    const queue=allowed.has(this.key)?[this.key]:[]
    const chosen=new Set(queue)
    for(const n of nodes){
      if(!chosen.has(n.id)&&!queue.length){queue.push(n.id);chosen.add(n.id)}
      while(queue.length&&chosen.size<max){
        const k=queue.shift()
        for(const id of links.get(k))if(!chosen.has(id)){
          queue.push(id);chosen.add(id)
          if(chosen.size===max)break
        }
      }
      if(chosen.size===max)break
    }
    return nodes.filter(n=>chosen.has(n.id))
  }
  async draw(reset=false){
    if(this.time.opened)return
    const seq=++this.drawSeq
    const map=this.page==='mesh',locks=this.page==='locks',board=this.page==='board',d=this.data
    // A new layout or Field can take a round trip. Retire the old plane
    // or volume before its marks can be drawn or picked in the other view.
    if(map&&this.mesh.spatial!==$('map').classList.contains('volume')){
      this.mesh.detach()
      this.mesh.orbit.mode()
    }
    this.time.rail(map)
    $('heading').textContent=pageNames[this.page]
    const nodes=this.filtered()
    const ids=new Set(nodes.map(n=>n.id))
    const links=board?[]:this.trail?this.trail.relations.flat():nodes.length===d.nodes.length?d.edges:d.edges.filter(e=>ids.has(e.source)&&ids.has(e.to))
    $('counts').textContent=locks?`${d.locks.length} saved · ${d.revisions} revisions`:
      `${nodes.length} record${nodes.length===1?'':'s'}  ·  ${links.length} link${links.length===1?'':'s'}`
    const filters=[this.kind,this.filter,this.lens&&this.lens+' · '+this.node?.title+' · '+this.settings.depth+' hops',this.roles.size!==3&&'Role filter'].filter(Boolean).join(' · ')
    $('context').innerHTML=(this.lock?`<button data-a="live" title="${esc(this.lock)}">${icon('lock')}<span class="truncate">${esc(this.lock)}</span>Return to live ${icon('x')}</button>`:'')+
      (this.lostBaseline?`<button data-a="dismissRestore" aria-label="Dismiss notice. Previous baseline missing. Live editing enabled."><span role="status" class="truncate">Live editing enabled · baseline missing</span>${icon('x')}</button>`:'')+
      (filters?`<button data-a="clear" title="${esc(filters)}"><span class="truncate">${esc(filters)}</span> ${icon('x')}</button>`:'')
    if(this.trail){
      const p=this.trail.path,i=p.indexOf(this.key)
      const name=this.trail.projection==='impact'?'Impact · against arrows':'Dependency · along arrows'
      $('context').insertAdjacentHTML('beforeend',`<div class="trail"><button data-a="priorStep" ${i<=0?'disabled':''} aria-label="Previous step">‹</button>
        <button data-a="clear" aria-label="Close path"><span class="truncate">${name}</span> ${i+1} / ${p.length} ${icon('x')}</button>
        <button data-a="nextStep" ${i===p.length-1?'disabled':''} aria-label="Next step">›</button></div>`)
    }
    const noData=!nodes.length&&!locks&&!board&&this.page!=='protocols'&&this.page!=='review'
    if(!board&&!$('board').hidden)$('board').replaceChildren()
    $('board').hidden=!board
    $('stage').classList.toggle('onBoard',board)
    document.querySelector('[data-a="addWork"]').hidden=!board||!!this.lock
    $('map').hidden=!map
    $('map').classList.toggle('emptyPlane',map&&noData&&!this.mesh.spatial)
    $('table').hidden=map||board||noData
    $('empty').hidden=!noData
    $('empty').classList.toggle('inCube',map&&this.mesh.spatial)
    all('[data-a="filters"]').forEach(b=>b.hidden=locks)
    // A short path can collapse to one pixel in a large field.
    // Give small Focus / Impact sets their own volume, then restore Field.
    const localLens=this.lens&&nodes.length<=this.settings.max
    const field=this.field.toggle(map&&this.mesh.spatial&&!this.trail&&!localLens&&!noData)
    if(board)return this.board.show(ids)
    if(noData){
      const blank=!d.nodes.length
      $('empty').innerHTML=`<h2>${blank?'Start a mesh':'No matching records'}</h2><p>${blank?'Create a record, then pin it as an input to another record.':'Change the filters to expand this view.'}</p>`+
        (blank&&this.lock?'':`<button class="thin" data-a="${blank?'create':'clear'}">${blank?'New record':'Clear filters'}</button>`)
      if(map){
        $('overflow').hidden=true
        await this.mesh.show([],[],reset)
      }
      return
    }
    if(map){
      if(field){
        this.hub=null
        for(const b of all('#lens button'))b.setAttribute('aria-pressed',b.dataset.a===this.lens)
        return this.field.show(nodes,links,reset)
      }
      let shown=this.trail?nodes:this.visible(nodes)
      const region=new Set(shown.map(n=>n.id))
      const pairs=new Set(links.filter(e=>region.has(e.source)&&region.has(e.to)).map(e=>e.source+' '+e.to))
      this.hub=null
      if(pairs.size>Math.min(350,Math.max(16,shown.length*3))){
        const hub=region.has(this.key)?this.key:shown[0].id
        const neighbors=new Set([hub])
        for(const e of links){
          if(neighbors.size>=Math.min(14,this.settings.max))break
          if(e.source===hub)neighbors.add(e.to)
          if(e.to===hub)neighbors.add(e.source)
        }
        shown=nodes.filter(n=>neighbors.has(n.id))
        this.hub=hub
      }
      $('overflow').hidden=!this.hub&&nodes.length===shown.length
      $('overflow').textContent=(this.hub?'Dense mesh · Center links only · ':'')+`Showing ${shown.length} of ${nodes.length}. Search or use Records.`
      for(const b of all('#lens button'))b.setAttribute('aria-pressed',b.dataset.a===this.lens)
      await this.mesh.show(shown,this.hub?links.filter(e=>e.source===this.hub||e.to===this.hub):links,reset,this.hub)
      return
    }
    const head=this.page==='protocols'?`<div class="tile"><h3>Reusable guidance</h3><p>Link a protocol to a record. Choose which connections pass its guidance on.</p><button data-a="templates" class="thin">${icon('layers')}Browse templates</button></div>`:
      this.page==='review'?this.reviewHeader(nodes.length):''
    if(locks){
      $('table').innerHTML=`<div class="tile"><h3>Capture a baseline</h3><p>Keep the selected versions and canon choices. New revisions remain possible.</p><button class="thin" data-a="lock">${icon('plus')}Save baseline</button></div>`+
        [...d.locks].reverse().map((x,i)=>`<div class="tile"><h3>${esc(x.name)}</h3><p>${x.records} records · ${esc(x.created.slice(0,16).replace('T',' '))} UTC</p><button data-lock="${d.locks.length-1-i}" class="thin">Open</button><button data-diff="${d.locks.length-1-i}">Compare with live</button></div>`).join('')
      return
    }
    if(!nodes.length){$('table').innerHTML=head;return}
    if(this.offset>=nodes.length)this.offset=0
    const slice=nodes.slice(this.offset,this.offset+50)
    const res=await this.api({action:'rows',ids:slice.map(n=>n.id)})
    if(seq!==this.drawSeq)return
    $('table').innerHTML=head+res.html+(nodes.length>50?`<div class="foot"><button data-a="prev" ${this.offset?'':'disabled'}>Previous</button>${this.offset+1}–${this.offset+slice.length} / ${nodes.length}<button data-a="next" ${this.offset+50<nodes.length?'':'disabled'}>Next</button></div>`:'')
    for(const el of all('.row')){
      const n=this.byID.get(el.dataset.id)
      if(n.id===this.key)el.setAttribute('aria-current','true')
      const warn=el.querySelector('span:nth-child(4)')
      if(this.page==='review'&&this.queue==='historyQueue'){
        warn.textContent='Past'
        warn.classList.remove('warn')
      }else if(this.page==='review'&&this.queue==='shapeQueue'){
        warn.textContent=n.cycle?'Cycle':'Isolated'
        warn.classList.remove('warn')
      }else if(n.unsettled||this.page!=='review'&&(n.cycle||n.orphan)){
        warn.textContent=n.unsettled?'No canon':n.cycle?'Cycle':'Isolated'
        warn.classList.add('warn')
      }else if(n.reviewPending||n.reviewInvalid||n.reviewOutcome){
        warn.textContent=n.reviewInvalid?'Invalid':n.reviewPending?'Pending':n.historicalReview?'Past':n.reviewOutcome
        if(!n.historicalReview&&warn.textContent!=='Reviewed')warn.classList.add('warn')
      }
    }
  }
  reviewHeader(length){
    const q=queues[this.queue],counts=this.queueCounts
    const buttons=Object.entries(queues).map(([key,entry])=>
      `<button class="thin" data-a="${key}" aria-pressed="${this.queue===key}">${entry.name} · ${counts[key]}</button>`).join('')
    return `<div class="tile"><div class="checkQueues">${buttons}</div>
      <p>${q.note}</p>
      <button data-a="diagnostics" class="thin">Open report</button>
      ${this.queue==='historyQueue'||this.lock?'':'<button data-a="reconcile" class="thin">Group repair</button>'}</div>
      ${length?'':`<p class="queueEmpty">${counts[this.queue]?'No matches for these filters.':q.empty}</p>`}`
  }
  bind(){
    document.addEventListener('click',e=>{
      if(e.target.closest('dialog'))return
      const b=e.target.closest('button')
      if(!b)return
      const d=b.dataset
      if(d.id)return this.select(d.id,Number(d.version)||null,b.closest('#table,#pinned,#panel,#board')?.id)
      if(d.page)return this.go(d.page)
      if(d.list)return this.inspect(d.list,Number(d.index))
      if(d.filter){
        this.trail=null
        if(this.roles.has(d.filter))this.roles.delete(d.filter);else this.roles.add(d.filter)
        this.navigation();this.draw()
        return
      }
      if(d.tab!==undefined){
        this.tab=Number(d.tab)
        return this.inspect().then(()=>$('panel').querySelector(`[data-tab="${d.tab}"]`)?.focus({preventScroll:true}))
      }
      if(d.v)return this.select(this.key,Number(d.v),'panel')
      if(d.lock!==undefined){this.lock=this.data.locks[Number(d.lock)].name;this.reset();this.page='mesh';this.navigation();return this.load(null,true)}
      if(d.diff!==undefined)return this.actions.diff(this.data.locks[Number(d.diff)].name)
      if(d.a)this.act(d.a)
    })
    $('veil').onclick=()=>document.body.classList.remove('nav-on')
    document.addEventListener('keydown',e=>{
      if(!$('boot').hidden||$('modal').open||$('nearby').open||this.time.opened)return
      const k=e.key.toLowerCase()
      if((e.ctrlKey||e.metaKey)&&k==='k'){e.preventDefault();this.act('search');return}
      if(e.altKey||e.ctrlKey||e.metaKey||e.target.closest('input,textarea,select'))return
      const action=({'/':'search','n':'create','?':'help','f':'fit','i':'inspect','\x60':'console'})[k]
      if(action){e.preventDefault();this.act(action)}
      if(k==='escape'){
        if(document.body.classList.contains('nav-on'))document.body.classList.remove('nav-on')
        else if((mobile()||this.page==='board')&&this.inspector)this.act('close')
        else this.act('clear')
      }
    })
    matchMedia('(prefers-color-scheme: light)').onchange=()=>this.applySettings()
    setInterval(async()=>{
      if(!$('boot').hidden||!this.data||this.time.opened||!this.settings.refresh||document.hidden||$('modal').open||$('nearby').open)return
      try{
        const g=await this.api({action:'generation',withSnapshot:true})
        if((g.generation!==this.data.generation||g.snapshot!==this.data.snapshot)&&!this.time.opened&&!$('modal').open){
          await this.load(null,false,true)
          notify('Workspace updated from another client.')
        }
      }catch{notify('Connection lost. Reload after restarting Lattice.')}
    },4500)
  }
  act(name){
    if(name!=='menu')document.body.classList.remove('nav-on')
    switch(name){
      case 'historyQueue':case 'liveQueue':case 'shapeQueue':
        this.queue=name
        this.offset=0
        return this.draw().then(()=>$('table').querySelector(`[data-a="${name}"]`)?.focus({preventScroll:true}))
      case 'addWork':return this.board.add()
      case 'time':return this.time.open()
      case 'menu':document.body.classList.toggle('nav-on');return
      case 'zoom':case 'plus':this.mesh.zoom(1.25);return
      case 'minus':this.mesh.zoom(.8);return
      case 'fit':this.mesh.fit();return
      case 'priorStep':case 'nextStep':{
        if(!this.trail)return
        const path=this.trail.path
        return this.select(path[path.indexOf(this.key)+(name==='nextStep'?1:-1)]).then(()=>{
          if(!mobile()&&document.activeElement===document.body)this.focusStep(name)
        })
      }
      case 'focus':case 'impact':return this.changeLens(name)
      case 'inspect':case 'close':
        this.inspector=name==='inspect'&&!this.inspector
        this.navigation()
        if(this.page==='board'){
          this.board.highlight()
          if(!this.inspector)this.board.restore()
        }
        if(!this.inspector&&mobile()&&this.page==='mesh')this.mesh.points.get(this.key)?.el.focus()
        return this.inspect()
      case 'dismissRestore':this.lostBaseline=false;return this.draw()
      case 'clear':this.reset();return this.draw(true)
      case 'live':
        if(this.page==='board')return this.board.baseline('')
        this.lock=null;this.reset();return this.load(null,true)
      case 'openSelected':return this.select(this.key,null,'panel')
      case 'pin':{
        const key=this.pinKey()
        this.pins=this.pins.includes(key)?this.pins.filter(k=>k!==key):[key,...this.pins]
        save(this.pinName,this.pins);this.navigation();if(this.field.active&&this.page==='mesh')return this.draw();return
      }
      case 'atlas': {
        if(!this.data?.metric||this.time.opened)return notify('Return to a metric workspace to open the atlas.')
        const params=new URLSearchParams({space:this.space,snapshot:this.data.snapshot})
        if(this.lock)params.set('lock',this.lock)
        location.href='/atlas?'+params
        break
      }
      case 'regions':
        if(this.lock||!this.data||this.time.opened)return notify('Return to the live mesh to browse regions.')
        location.href='/regions?'+new URLSearchParams({space:this.space,snapshot:this.data.snapshot})
        return
      case 'next':case 'prev':this.offset+=(name==='next'?50:-50);$('table').scrollTop=0;return this.draw()
      default:return this.actions.run(name)
    }
  }
}
const app=new Lattice()
document.fonts.load('500 12px Inter').catch(()=>{}).then(async()=>{
  const query=new URLSearchParams(location.search)
  const id=query.get('record')
  if(!query.has('record'))return app.load()
  if(!id)throw Error('Record unavailable in this workspace.')
  const snapshot=query.get('snapshot')
  // Pin the initial state request itself. Never silently select the same
  // record id in a replacement workspace. Drop the guard on later reloads.
  if(!/^[0-9a-f]{64}$/.test(snapshot||''))throw Error('Missing source snapshot.')
  app.inspector=true
  app.opening=true
  try{await app.load(id,false,false,null,{entrySnapshot:snapshot,retry:false})}
  finally{app.opening=false}
  if(app.data)history.replaceState(null,'','/?'+new URLSearchParams({space:app.space}))
}).catch(e=>{
  const boot=$('boot')
  if(boot.hidden)return fail(e)
  const box=document.createElement('section'),link=document.createElement('a')
  const fromRegion=new URLSearchParams(location.search).has('record')
  box.textContent=(fromRegion?'Could not open this record. ':'Could not open the workspace. ')+e.message
  link.textContent=fromRegion?'Open current workspace':'Try again'
  link.href='/?'+new URLSearchParams({space:app.space})
  box.append(link)
  boot.replaceChildren(box)
  for(const el of document.querySelectorAll('body > header,.work'))el.inert=true
  link.focus()
  if(!fromRegion)console.error(e)
})
