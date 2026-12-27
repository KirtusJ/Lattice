// Work is an ordinary revision with an explicit status fact. Every movement
// uses the same expected generation and source snapshot as the full editor.
const lanes=['To do','In progress','In review','Done']
const glyphs=['circle-dashed','circle-dot','eye','circle-check','circle-help']
const size=20
const laneName=i=>lanes[i]??'Unclassified'
const nextLane=status=>(lanes.indexOf(status)+1)%lanes.length
const laneOf=card=>card.status===null?lanes.length:lanes.indexOf(card.status)
const options=(selected,omit)=>lanes.map(s=>s===omit?'':`<option ${s===selected?'selected':''}>${s}</option>`).join('')

export class Board{
  constructor(app,helpers){
    this.app=app
    Object.assign(this,helpers)
    this.root=this.$('board')
    this.reset()
    this.root.addEventListener('click',e=>this.click(e))
    this.root.addEventListener('change',e=>{
      if(e.target.id==='boardBaseline')this.baseline(e.target.value)
    })
    this.dragEvents()
  }
  reset(){
    this.pages=[]
    this.returnTo=null
    this.reveal=null
    this.root.scrollTop=0
  }
  highlight(){
    const a=this.app
    for(const b of this.root.querySelectorAll('[data-id]')){
      const on=a.inspector&&b.dataset.id===a.key&&(Number(b.dataset.version)||null)===(a.version||a.node.version)
      if(on)b.setAttribute('aria-current','true')
      else b.removeAttribute('aria-current')
    }
  }
  restore(){
    const button=this.returnTo&&this.root.querySelector(this.returnTo)
    ;(button||this.root.querySelector('#boardBaseline')||document.querySelector('[data-a=addWork]'))?.focus()
  }
  show(ids){
    this.clearDrag()
    const {app:a,esc:E,icon:I}=this
    const {cards,locks}=a.data
    const groups=lanes.map(()=>[])
    const visible=cards.filter(c=>ids.has(c.id))
    for(const card of visible)(groups[laneOf(card)]??=[]).push(card)
    if(this.reveal){
      for(const [i,items] of groups.entries()){
        const index=items.findIndex(c=>c.id===this.reveal)
        if(index>=0)this.pages[i]=Math.floor(index/size)
      }
    }
    this.$('counts').textContent=`${visible.length===cards.length?'':visible.length+' of '}${cards.length} item${cards.length===1?'':'s'} · ${groups[3].length} done`
    const baseline=locks.findIndex(b=>b.name===a.lock)
    const tools=`<div class="boardTools">
      <label>${I('layers')}<select id="boardBaseline" aria-label="View live board or a saved baseline">
      <option value="">Live board</option>
      ${locks.map((b,i)=>`<option value="${i}" ${i===baseline?'selected':''}>Baseline · ${E(b.name)}</option>`).join('')}
      </select></label>
      ${a.lock?`<button data-diff="${baseline}">${I('git-compare-arrows')}Compare with live</button>`:
        `<button data-a="lock">${I('bookmark-plus')}Save baseline</button>`}
      <button data-board-help>${I('circle-help')}<span>How it works</span></button>
    </div>`
    const empty=!visible.length?`<div class="boardBlank">
        <h2>${cards.length?'No matching work':a.lock?'This baseline has no work items':'Start with one task'}</h2>
        <p>${cards.length?'Change the filters to see more work.':a.lock?'Return to live to add work.':'Add a work item and link the record behind it. Move it as the work progresses.'}</p>
        ${cards.length?'<button class="thin" data-a="clear">Clear filters</button>':''}
      </div>`:''
    this.root.innerHTML=tools+empty+`<div class="lanes">${groups.map((items,i)=>this.lane(items,i)).join('')}</div>`
    this.highlight()
    if(this.reveal){
      this.root.querySelector(`[data-card="${CSS.escape(this.reveal)}"] .workTitle`)?.focus()
      this.reveal=null
    }
  }
  lane(items,i){
    const {app:a,icon:I}=this
    const title=laneName(i)
    const page=this.pages[i]=Math.min(this.pages[i]||0,Math.max(0,Math.ceil(items.length/size)-1))
    const first=page*size
    const pager=items.length>size?`<div class="lanePager">
        <button data-step="-1" aria-label="Previous ${title} items" ${page?'':'disabled'}>${I('chevron-left')}</button>
        ${first+1}–${Math.min(first+size,items.length)} / ${items.length}
        <button data-step="1" aria-label="Next ${title} items" ${first+size>=items.length?'disabled':''}>${I('chevron-right')}</button></div>`:''
    const add=!a.lock&&i<lanes.length
    return `<section class="lane" data-lane="${i}" aria-labelledby="lane${i}">
      <div class="laneHead"><h2 id="lane${i}">${I(glyphs[i])}${title}<span>${items.length}</span></h2>
      ${add?`<button class="ib" data-add="${i}" aria-label="Add to ${title}" title="Add to ${title}">${I('plus')}</button>`:''}</div>
      ${pager}${items.slice(first,first+size).map(c=>this.card(c)).join('')||
      `<p class="laneEmpty">No items</p>`}</section>`
  }
  card(c){
    const {app:a,esc:E,icon:I}=this
    const n=a.byID.get(c.id),p=c.pin,target=p&&a.byID.get(p.id)
    const editable=!a.lock&&!n.unsettled
    const warnings=[]
    if(n.unsettled)warnings.push('No canon')
    if(n.cycle)warnings.push('Cycle')
    if(n.risk>1)warnings.push('Upstream change')
    if(n.risk===1)warnings.push(target.unsettled?'Input has no canon':`Input v${p.version} → v${target.version}`)
    const pin=p?`<button class="workInput" data-id="${E(p.id)}" data-version="${p.version}"
       title="Open pinned input · ${E(p.title)} · ${E(p.id)} v${p.version}">
      ${I('link')}<span class="truncate">${E(p.title)}</span><span>v${p.version}</span>
      ${n.outgoing>1?`<span>+${n.outgoing-1}</span>`:''}</button>`:''
    const live=c.live
    const delta=live&&(live.version!==n.version||live.unsettled!==n.unsettled)?
      `<span class="boardDelta">Live · ${E(live.status??'Unclassified')} · v${live.version}${live.unsettled?' · no canon':''}</span>`:''
    const owner=c.owner.trim()
    const initials=owner.split(/\s+/u).slice(0,2).map(s=>[...s][0]).join('').toUpperCase()
    return `<article data-card="${E(c.id)}" draggable="${editable}">
      <button class="workTitle" data-id="${E(c.id)}" data-version="${n.version}">
        <span class="workRef"><span class="truncate">${E(c.id)}</span>v${n.version}</span>
        <strong>${E(n.title)}</strong>
        ${c.excerpt?`<span class="workExcerpt">${E(c.excerpt)}</span>`:''}
        ${warnings.length?`<span class="workAlert">${I('circle-alert')}${warnings.join(' · ')}</span>`:''}
        ${delta}
      </button>${pin}
      <div class="workFoot">
        ${owner?`<span class="workInitial" aria-hidden="true">${E(initials)}</span>`:''}
        <span class="truncate" title="${E(owner)}">${E(owner)||'Unassigned'}</span>
        ${editable?`<button data-move="${E(c.id)}" aria-label="Move ${E(n.title)}">Move ${I('arrow-right')}</button>`:''}
      </div></article>`
  }
  click(e){
    const b=e.target.closest('button')
    if(!b)return
    const d=b.dataset
    if(d.id)this.returnTo=`[data-card="${CSS.escape(b.closest('[data-card]').dataset.card)}"] .${b.className}`
    if(d.add!==undefined)this.add(lanes[Number(d.add)])
    if(d.move)this.move(d.move)
    if(d.boardHelp!==undefined)this.help()
    if(d.step){
      const i=b.closest('[data-lane]').dataset.lane
      this.pages[i]+=Number(d.step)
      this.app.draw()
      this.root.querySelector(`[data-lane="${i}"] .workTitle`)?.focus()
    }
  }
  help(){
    this.app.actions.modal('Working on the board',`
      <h3>Set the status</h3><p>Add work, then use Move or drag the card to another column. Confirm the destination. Each move saves a new revision of the work item. Its role, evidence and input pins stay as they were.</p>
      <h3>Read the evidence</h3><p>Open an item for all inputs and judgments. The link on a card opens an exact input, with changed inputs shown first. Use Link to add more. Done records progress only. A changed input can still need review.</p>
      <h3>Save a checkpoint</h3><p>Save a baseline to freeze the whole selection. Choose it from Live board to see the earlier status and compare with live.</p>
      <p>The board shows records of kind Work item. Unrecognized or missing status appears under Unclassified. A work item without canon needs a choice in the inspector before it can move.</p>`)
  }
  async baseline(value){
    const a=this.app
    if(a.renderLock!==a.lock)return
    a.lock=value===''?null:a.data.locks[Number(value)].name
    a.reset()
    a.inspector=false
    await a.load(null,true)
    this.$('boardBaseline')?.focus()
  }
  add(status=lanes[0]){
    const {app:a,esc:E}=this
    if(a.lock||a.renderLock!==a.lock)return
    const {generation,nodes}=a.data
    const evidence=nodes.length?`<label>Link an input · optional
       <input id="boardFind" type="search" placeholder="Find by title or ID" maxlength="160"></label>
       <select name="input" aria-label="Pinned input"></select>
       <p id="boardMatches"></p>`:''
    a.actions.modal('Add work',`
      <label>Title<input name="title" required autofocus maxlength="160" placeholder="What needs doing?"></label>
      <div class="horizontal"><label>Status<select name="status">${options(status)}</select></label>
      <label>Owner · optional<input name="owner" maxlength="80" placeholder="Name"></label></div>
      <label>Details<textarea name="body" rows="3" placeholder="What will count as done?"></textarea></label>
      ${evidence}`,'Add work',async data=>{
        const id='work-'+crypto.randomUUID().slice(0,8)
        const facts={status:data.status}
        if(data.owner.trim())facts.owner=data.owner.trim()
        const input=data.input&&a.byID.get(data.input)
        const links=input?[{to:input.id,type:'uses',propagate:false,version:input.version}]:[]
        const change={op:'create',id,kind:'Work item',title:data.title.trim(),facts,body:data.body,links,author:a.settings.author}
        await a.edit([change],generation,id,'Work item added.')
        this.focusSaved(id)
      })
    if(!nodes.length)return
    const find=this.$('boardFind'),select=find.form.elements.input
    const update=()=>{
      const term=find.value.trim().toLowerCase()
      const rows=nodes.filter(n=>n.id.toLowerCase().includes(term)||n.title.toLowerCase().includes(term))
      select.innerHTML='<option value="">No input</option>'+rows.slice(0,60).map(n=>
        `<option value="${E(n.id)}">${E(n.title)} · ${E(n.id)} v${n.version}${n.unsettled?' · no canon':''}</option>`).join('')
      this.$('boardMatches').textContent=rows.length>60?'First 60 matches. Refine your search.':rows.length?'Choose a record to pin its exact revision.':'No matching records.'
    }
    find.addEventListener('input',update)
    update()
  }
  move(id,destination){
    const {app:a,esc:E}=this
    const n=a.byID.get(id)
    if(!n||n.unsettled||a.lock||a.renderLock!==a.lock)return
    const {generation,cards}=a.data
    const card=cards.find(c=>c.id===id)
    if(!card||card.status===destination)return
    const selected=destination||lanes[nextLane(card.status)]
    a.actions.modal('Move work item',`
      <p><strong>${E(n.title)}</strong> · v${n.version} · ${E(card.status||'Unclassified')}</p>
      <label>Move to<select name="status" autofocus>${options(selected,card.status)}</select></label>
      ${card.status?'':'<p class="warn">This replaces the missing or unrecognized status fact.</p>'}
      <p>This saves a new revision of the work item. Its role and pinned inputs stay the same.</p>
      ${n.incoming?`<p class="warn">This record has ${n.incoming} incoming link${n.incoming===1?'':'s'}. Existing citations and judgments will still point to their original revisions.</p>`:''}
      ${n.risk?'<p class="warn">Moving this item leaves its input warning open.</p>':''}`,
      'Move item',async data=>{
        const r=await a.actions.record(id,n.version)
        // Do not round-trip unrelated numbers (e.g. -0.0 or 1.0) via JS.
        const rest=r._workFacts
        const facts=rest.slice(0,-1)+(rest==='{}'?'':',')+'"status":'+JSON.stringify(data.status)+'}'
        const change={op:'revise',id,base:n.version,author:a.settings.author}
        await a.edit([change],generation,id,'Moved to '+data.status+'.',{facts})
        this.focusSaved(id)
      })
  }
  focusSaved(id){
    if(this.app.page!=='board'||this.$('modal').open||this.app.key!==id)return
    this.reveal=id
    this.app.draw()
  }
  clearDrag(){
    this.root.querySelector('.dropHere')?.classList.remove('dropHere')
    this.drag=null
  }
  dragEvents(){
    const root=this.root
    root.addEventListener('dragstart',e=>{
      const card=e.target.closest('[data-card][draggable=true]')
      if(!card)return
      this.drag=card.dataset.card
      e.dataTransfer.effectAllowed='move'
      e.dataTransfer.setData('application/x-lattice-card','move')
    })
    root.addEventListener('dragover',e=>{
      if(!this.drag)return
      root.querySelector('.dropHere')?.classList.remove('dropHere')
      const lane=e.target.closest('[data-lane]')
      if(!lane||!lanes[lane.dataset.lane])return
      e.preventDefault()
      lane.classList.add('dropHere')
    })
    root.addEventListener('drop',e=>{
      const lane=e.target.closest('[data-lane]')
      if(!this.drag||!lane)return
      e.preventDefault()
      const status=lanes[lane.dataset.lane]
      if(status)this.move(this.drag,status)
      this.clearDrag()
    })
    root.addEventListener('dragend',()=>this.clearDrag())
  }
}
