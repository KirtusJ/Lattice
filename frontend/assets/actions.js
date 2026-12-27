// Event adapter for the native record views. No arbitrary shell or SQL input.
const options=(items,chosen,esc)=>items.map(k=>`<option value="${esc(k)}" ${k===chosen?'selected':''}>${esc(k)}</option>`).join('')
const roles=['Seed','Active','Catalyst']
const pretty=x=>JSON.stringify(x,null,2)
const json=(s,name)=>{
  try{return JSON.parse(s)}catch{throw new Error(name+' needs valid JSON.')}
}
const download=(text,name,type='application/json')=>{
  const u=URL.createObjectURL(new Blob([text],{type}))
  const a=document.createElement('a')
  a.href=u;a.download=name;a.click()
  setTimeout(()=>URL.revokeObjectURL(u),5000)
}
// A rule can span lines. Keep the source alongside each field so a browser's
// LF normalization cannot rewrite an untouched rule when a neighbour changes.
function ruleList(root,name,items){
  const label=name==='use'?'Use':'Avoid'
  if(items.length>100){
    // Large imports should not create thousands of form controls.
    root.innerHTML=`<label>${label} · ${items.length} rules · JSON array of strings<textarea name="${name}" class="code" rows="6" spellcheck="false"></textarea></label>`
    const area=root.querySelector('textarea')
    area.value=pretty(items)
    return ()=>json(area.value,label+' rules')
  }
  root.innerHTML=`<div class="rule-list"></div><button type="button" class="textbtn" data-add-rule="${name}">+ Add ${label} rule</button>`
  const list=root.firstElementChild,add=root.lastElementChild
  const original=new WeakMap()
  const fields=()=>[...list.querySelectorAll('textarea')]
  function number(){
    fields().forEach((field,i)=>{
      field.name=i?name+'-'+(i+1):name
      const caption=label+' '+(i+1)
      field.previousElementSibling.textContent=caption
      field.closest('.rule-row').querySelector('button').setAttribute('aria-label','Remove '+caption)
    })
  }
  function append(source){
    const row=document.createElement('div')
    row.className='rule-row'
    row.innerHTML='<label><span></span><textarea rows="2" placeholder="One rule, as many lines as needed"></textarea></label><button type="button" class="textbtn">Remove</button>'
    const area=row.querySelector('textarea')
    if(source!==undefined){
      area.value=source
      original.set(area,{source,display:area.value})
    }
    row.querySelector('button').onclick=()=>{
      const next=row.nextElementSibling||row.previousElementSibling
      row.remove()
      number()
      ;(next?.querySelector('textarea')||add).focus()
    }
    list.append(row)
    return area
  }
  if(items.length)items.forEach(append)
  else append()
  number()
  add.onclick=()=>{
    const field=append()
    number()
    field.focus()
  }
  return ()=>fields().flatMap(area=>{
    const old=original.get(area)
    if(!old&&area.value==='')return []
    if(area.value==='')throw new Error('Use Remove to delete an existing rule.')
    return [old?.display===area.value?old.source:area.value]
  })
}
export class Actions{
  constructor(app,helpers){
    this.app=app
    Object.assign(this,helpers)
    this.box=this.$('modal')
    // Reload protection is best effort. Never persist unsaved review text.
    this.guardLeave=e=>{e.preventDefault();e.returnValue=true}
    this.box.addEventListener('cancel',e=>{e.preventDefault();this.requestClose()})
    this.box.addEventListener('input',()=>{this.markDraft()})
    this.box.addEventListener('click',e=>{
      if(e.target.closest('.rule-row button'))this.markDraft()
    })
    this.box.addEventListener('click',e=>{
      const b=e.target.closest('[data-do]')
      if(!b)return
      const key=b.dataset.do
      if(key==='cancel')this.requestClose()
      else if(this.handlers[key])this.safely(()=>this.handlers[key](b),b)
    })
    this.box.addEventListener('submit',e=>{
      e.preventDefault()
      if(this.submit)this.safely(()=>this.submitForm(e.target))
    })
    this.seq=0
  }
  async submitForm(form){
    const primary=this.box.querySelector('.foot .primary')
    if(primary?.disabled)return
    const data=Object.fromEntries(new FormData(form))
    if(!primary)return this.submit(data)
    // Capture enabled fields before freezing them. Keep dismissal available.
    // A later dialog must be unaffected even if it opens before this settles.
    const controls=this.box.querySelectorAll('input:enabled,select:enabled,textarea:enabled,button:enabled:not([data-do=cancel])')
    const cancel=primary.previousElementSibling,label=primary.textContent
    for(const field of controls)field.disabled=true
    primary.textContent=this.$('guidanceFields')?'Saving…':'Working…'
    cancel.textContent='Dismiss'
    try{await this.submit(data)}
    finally{
      if(form.isConnected&&this.prompt?.open)this.prompt.close()
      for(const field of controls)field.disabled=false
      primary.textContent=label
      cancel.textContent='Cancel'
    }
  }
  async safely(task,b){
    const seq=this.seq
    if(this.$('error'))this.$('error').textContent=''
    if(b)b.disabled=true
    try{await task()}catch(e){
      if(seq===this.seq&&this.box.open&&this.$('error')){
        this.$('error').textContent=this.dirty&&e.status===409?
          'Your draft was not saved. Copy your edits before reloading, then compare with the latest record. '+e.message:e.message
      }
      else this.notify(e.message)
    }finally{if(b)b.disabled=false}
  }
  markDraft(){
    if(!this.protectDraft||this.dirty)return
    this.dirty=true
    window.addEventListener('beforeunload',this.guardLeave)
  }
  clearDraft(){
    window.removeEventListener('beforeunload',this.guardLeave)
    this.dirty=false
  }
  requestClose(){
    if(!this.dirty)return this.close()
    const pending=this.box.querySelector('.foot .primary')?.disabled
    if(this.prompt?.open)return
    const prompt=document.createElement('dialog')
    prompt.id='draftPrompt'
    prompt.setAttribute('aria-labelledby','draftQuestion')
    prompt.innerHTML=`<h2 id="draftQuestion">${pending?'Close while saving?':'Discard unsaved changes?'}</h2>
      <p>${pending?'Closing cannot cancel a submitted change. If it fails, you will lose this draft.':'Your edits have not been saved. Keep editing to return to this draft.'}</p>
      <div class="foot"><button type="button" autofocus data-do="keep">${pending?'Stay here':'Keep editing'}</button>
      <button type="button" data-do="discard">${pending?'Close anyway':'Discard changes'}</button></div>`
    this.prompt=prompt
    document.body.append(prompt)
    prompt.onclose=()=>prompt.remove()
    prompt.querySelector('[data-do=keep]').onclick=()=>prompt.close()
    prompt.querySelector('[data-do=discard]').onclick=()=>this.close()
    prompt.showModal()
  }
  close(){
    this.clearDraft()
    this.seq++
    if(this.prompt?.open)this.prompt.close()
    if(this.box.open)this.box.close()
  }
  async copyAndClose(text,message='Copied JSON.'){
    const seq=this.seq
    await navigator.clipboard.writeText(text)
    if(seq===this.seq)this.close()
    this.notify(message)
  }
  modal(title,body,submit,fn,handlers={}){
    this.seq++
    if(this.prompt?.open)this.prompt.close()
    this.clearDraft()
    this.protectDraft=['New record','Revise record','Add work','Record judgment'].includes(title)||title.startsWith('Fork from v')
    this.box.classList.remove('wide')
    this.editSnapshot=this.app.data?.snapshot
    this.submit=fn;this.handlers=handlers
    this.box.innerHTML=`<form><div class="between"><h2 id="mtitle">${this.esc(title)}</h2><button type="button" class="ib" aria-label="Close" data-do="cancel">${this.icon('x')}</button></div>
    ${body}<div id="error" class="err" role="alert"></div>
    ${submit?`<div class="foot"><button type="button" data-do="cancel">Cancel</button><button class="primary">${submit}</button></div>`:''}</form>`
    this.box.setAttribute('aria-labelledby','mtitle')
    if(!this.box.open)this.box.showModal()
    this.box.scrollTop=0
    ;(this.box.querySelector('[autofocus]')||this.box.querySelector('[data-do=cancel]'))?.focus({preventScroll:true})
  }
  button(key,label,ico=''){
    return `<button class="thin" type="button" data-do="${key}">${ico?this.icon(ico):''}${this.esc(label)}</button>`
  }
  opt(key,title,desc='',ico='arrow-right',index=''){
    return `<button class="option" type="button" data-do="${key}" data-index="${index}">${this.icon(ico)}<span>${this.esc(title)}${desc?`<small>${this.esc(desc)}</small>`:''}</span></button>`
  }
  async record(k=this.app.key,v=this.app.version,forwarding=false){
    const panel=this.app.panelSeq,seq=this.seq
    const r=await this.app.api({action:'editor',snapshot:this.app.data.snapshot,id:k,version:v,forwarding})
    if(this.seq!==seq||this.app.panelSeq!==panel)throw new Error('The selection changed. Open the record again.')
    if(r._generation!==this.app.data.generation)throw new Error('Workspace updated. Refresh before editing.')
    return r
  }
  async run(name){
    const app=this.app
    const editing=['assess','create','edit','link','repair','more','reconcile','lock','select','templates']
    if(editing.includes(name)&&app.lock){this.notify('Return to live to make changes.');return}
    const fn=({assess:()=>this.assess(),create:()=>this.editor(),edit:async()=>this.editor(await this.record()),link:()=>this.links(),repair:()=>this.repair(),
      copy:async()=>{await navigator.clipboard.writeText(await app.raw({action:'query',request:{query:'show',id:app.key,version:app.version||app.node.version,...(app.lock?{lock:app.lock}:{})}}));this.notify('Snapshot copied.')},
      packet:()=>this.packet(),handoff:()=>this.handoff(),more:()=>this.more(),select:()=>this.choose(),settings:()=>this.settings(),search:()=>this.search(),
      compare:()=>this.compare(),
      filters:()=>this.filters(),workspace:()=>this.workspace(),help:()=>this.help(),console:()=>this.console(),
      templates:()=>this.templates(),diagnostics:()=>this.report(),lock:()=>this.lock(),explain:()=>this.explain(),
      reconcile:()=>this.reconcile()})[name]
    if(fn)return this.safely(fn)
  }
  editor(r=null,template=null,repins=new Set()){
    const {app:a,esc:E}=this
    const expected=a.data.generation
    const t=template?{...template,id:'protocol-'+template.id}:null
    if(t){
      const stem=t.id
      let i=2
      while(a.byID.has(t.id))t.id=stem+'-'+i++
    }
    const initial=r||{id:t?.id||'',title:t?.title||'',kind:t?'Protocol':'Note',role:'Seed',facts:{},components:[],payload:null,
      body:'',rules:{use:t?[t.use]:[],avoid:t?[t.avoid]:[]},links:[]}
    const [position,badPlace]=initial._placement||[null,false]
    const current=r&&a.mesh.points.get(r.id)
    const canUse=a.page==='mesh'&&current&&current.node.version===r?.version&&a.mesh.coordinates(current,position?.xyz)
    const fillPoint=xyz=>{
      this.markDraft()
      xyz.forEach((x,i)=>this.box.querySelector('[name=coord'+i+']').value=x)
      refreshPosition()
    }
    const refreshPosition=()=>{
      const panel=this.box.querySelector('.positionPanel')
      if(!panel)return
      const entries=[...panel.querySelectorAll('[type=number]')].filter(e=>e.value!=='')
      const hint=entries.length===3?'fixed':entries.length?'incomplete':
        panel.querySelector('[name=featured]').checked?'featured':'automatic'
      panel.querySelector('summary').textContent='Placement · '+hint
    }
    const places=badPlace?'<p>Invalid placement. Using automatic layout. Repair the lattice/placement/v1 entry in Components.</p>':
      `<details class="positionPanel" ${position?'open':''}><summary>Placement · ${position?.xyz?'fixed':position?.featured?'featured':'automatic'}</summary>
      <p>Set all three coordinates from −1 to 1, or leave all blank for automatic layout. The flat view uses X and Y. Positive Y points down before rotation.</p>
      <div class="horizontal">${['X','Y','Z'].map((axis,i)=>`<label>${axis}${a.axes[i]?' · '+E(a.axes[i]):''}<input name="coord${i}" type="number" step="any" min="-1" max="1" value="${position?.xyz?.[i]??''}" placeholder="Auto"></label>`).join('')}</div>
      <label class="check"><input type="checkbox" name="featured" ${position?.featured?'checked':''}>Keep visible outside groups</label>
      <div class="horizontal">${canUse?this.button('usePoint','Use current point'):''}${this.button('clearPoint','Automatic position')}</div>
      ${current&&!a.mesh.spatial?(canUse?'<p>Use current point copies X and Y from the flat view. Z keeps its value or starts at zero.</p>':current.moved?'<p>The flat point is outside the cube. Enter coordinates above.</p>':''):''}
      <p>Saved with this revision and included in exports. Other revisions keep their own placement.</p></details>`
    const [range,badTime]=initial._time||[null,false]
    const period=badTime?'<p>Invalid world time. Repair the lattice/time/v1 entry in Components.</p>':
      `<div class="worldInput"><button id="timeBounds" type="button" aria-controls="timeInputs" aria-expanded="${!!range}">World time · ${range?'ticks '+range.join(' – '):'optional'} ${this.icon('chevron-down')}</button><div id="timeInputs" ${range?'':'hidden'}>
      <p>When this object exists in your project. Use whole ticks, including both endpoints. Leave both blank for an untimed record.</p>
      <div class="horizontal">${['Start','End'].map((name,i)=>`<label>${name}<input name="tick${i}" type="number" min="-1000000000" max="1000000000" step="1" value="${range?.[i]??''}" placeholder="Untimed"></label>`).join('')}</div></div></div>`
    const old=r&&r.version!==a.byID.get(r.id).version
    const changes=initial.links.filter(e=>!a.byID.get(e.to).unsettled&&
      (a.byID.get(e.to).version!==e.version||(e.to===r?.id&&repins.has(e.to))))
    const text=(label,name,value,n=3)=>`<label>${label}<textarea name="${name}" rows="${n}" class="code" spellcheck="false">${E(initial._text?.[name]??pretty(value))}</textarea></label>`
    this.modal(!r?'New record':old?`Fork from v${r.version}`:'Revise record',
      `<label>Title<input autofocus required name="title" value="${E(initial.title)}" maxlength="160" placeholder="What are you working on?"></label>
      ${r?'':`<label>Record ID<input name="id" placeholder="Generated from title" value="${E(initial.id)}"></label>`}
      <div class="horizontal"><label>Kind<input name="kind" list="kinds" required value="${E(initial.kind)}"></label>
      <datalist id="kinds">${options([...new Set(['Note','Observation','Decision','Protocol','Plan','Source',...a.data.nodes.map(n=>n.kind)])],'',E)}</datalist>
      <label>Role<select name="role">${options(roles,initial.role,E)}</select></label></div>
      <div id="dropGuidance" hidden><p>Only Protocol records carry rules. Choose Protocol to keep the guidance.</p>
      <label class="check"><input type="checkbox" name="discardRules">Save without these rules</label></div>
      <label>Details<textarea rows="4" name="body" placeholder="What should a reader know?">${E(initial.body)}</textarea></label>
      <div id="guidanceFields"><h3>Guidance</h3><p>Each rule can span multiple lines. Add a rule for a separate instruction.</p>
      <div id="useRules"></div><div id="avoidRules"></div></div>
      ${changes.length?`<h3>Changed inputs</h3>${changes.map((e,i)=>`<label class="check"><input type="checkbox" name="update${i}" ${repins.has(e.to)?'checked':''}>Update ${E(e.to)} (${E(e.type)}) from v${e.version} to ${e.to===r.id?'the new revision':'v'+a.byID.get(e.to).version}</label>`).join('')}`:''}
      ${period}${places}
      <details><summary>Facts, components and payload</summary>${text('Facts · JSON object','facts',initial.facts)}
      ${text('Components · array of objects','components',initial.components)}
      ${text('Payload · JSON value','payload',initial.payload,5)}</details>
      <label>Author<input name="author" required value="${E(a.settings.author)}"></label>`,
      r?'Save revision':'Create record',async data=>{
        const id=r?.id||data.id.trim()||data.title.toLowerCase().normalize('NFKD').replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'').slice(0,64)||'record-'+crypto.randomUUID().slice(0,8)
        if(data.kind.trim()!=='Protocol'&&hasRules()&&!data.discardRules)
          throw new Error('Choose Protocol or confirm that this record should be saved without rules.')
        const op={op:r?'revise':'create',id,kind:data.kind.trim(),title:data.title.trim(),author:data.author.trim(),role:data.role,body:data.body,
          rules:data.kind.trim()==='Protocol'?{use:readUse(),avoid:readAvoid()}:{use:[],avoid:[]}}
        const jsonFields={}
        for(const k of ['facts','components','payload'])if(!r||data[k]!==r._text[k])jsonFields[k]=data[k]
        if(r&&data.body===r.body.replace(/\r\n?/g,'\n'))delete op.body
        if(r){
          for(const k of ['title','kind'])if(data[k]===r[k])op[k]=r[k]
          op.base=r.version
          op.links=r.links.map(e=>{
            if(!data['update'+changes.indexOf(e)])return e
            const next={...e,version:a.byID.get(e.to).version}
            if(e.to===r.id)delete next.version
            return next
          })
        }
        let worldSpan
        if(!badTime){
          const fields=[data.tick0,data.tick1]
          if(fields.some((v,i)=>v!==String(range?.[i]??''))){
            if(fields.filter(Boolean).length===1)throw new Error('Supply both start and end, or clear both.')
            worldSpan=fields.filter(Boolean).map(Number)
            if(worldSpan[0]>worldSpan[1])throw new Error('World time starts after its end.')
            if(r&&data.components!==r._text.components||!r&&data.components!==pretty([]))
              throw new Error('Edit world time and raw components in separate revisions.')
            jsonFields.components=data.components
          }
        }
        let placement
        if(!badPlace){
          const parts=[data.coord0,data.coord1,data.coord2]
          const supplied=parts.filter(s=>s!=='').length
          if(supplied&&supplied!==3)throw new Error('Supply all three coordinates, or clear them all.')
          const xyz=supplied?parts.map(Number):null
          const featured=!!data.featured
          if(JSON.stringify(position?.xyz??null)!==JSON.stringify(xyz)||!!position?.featured!==featured){
            if(data.components!==(r?r._text.components:pretty([])))
              throw new Error('Edit placement and raw components in separate revisions.')
            placement=xyz||featured?{xyz,featured}:null
            jsonFields.components=data.components
          }
        }
        await a.edit([op],expected,id,null,jsonFields,worldSpan,placement)
      },{
        clearPoint:()=>fillPoint(['','','']),
        usePoint:()=>fillPoint(canUse)
      })
    this.box.querySelector('.positionPanel')?.addEventListener('input',refreshPosition)
    this.box.querySelector('[name=body]').value=initial.body
    const bounds=this.$('timeBounds')
    if(bounds)bounds.onclick=()=>{
      const fields=this.$('timeInputs')
      fields.hidden=!fields.hidden
      bounds.setAttribute('aria-expanded',!fields.hidden)
    }
    const readUse=ruleList(this.$('useRules'),'use',initial.rules.use)
    const readAvoid=ruleList(this.$('avoidRules'),'avoid',initial.rules.avoid)
    const kind=this.box.querySelector('[name=kind]')
    const fields=this.$('guidanceFields'),warning=this.$('dropGuidance')
    const hasRules=()=>[...fields.querySelectorAll('textarea')].some(t=>t.value!=='')
    const reveal=()=>{
      fields.hidden=kind.value.trim()!=='Protocol'
      warning.hidden=!fields.hidden||!hasRules()
      warning.querySelector('input').checked=false
    }
    kind.addEventListener('input',reveal);reveal()
  }
  async links(){
    const {app:a,esc:E}=this
    const expected=a.data.generation,r=await this.record(a.key,a.version,true)
    const items=[...r.links],reach=r._forwarders
    const reachList=reach.examples.map(n=>`<li>${E(n.title)} · v${n.version} <small>${E(n.id)} · ${n.depth} hop${n.depth===1?'':'s'}</small></li>`).join('')
    const opts=a.data.nodes.map(n=>`<option value="${E(n.id)}">${E(n.title)} · ${E(n.id)} v${n.version}</option>`).join('')
    this.modal('Edit inputs',`<p>Each link cites a specific revision. Earlier citations are preserved.</p>
      <section class="forwardHint"><strong>Forwarding is not a privacy setting</strong>
      <p>A direct Protocol always applies here, even with Forward off. Records that forward through this revision also receive it. Forward controls only rules beyond the linked record. Packets include all cited inputs.</p>
      ${reach.count?`<details id="forwarders" ${items.some((_,i)=>r._linkKinds[i]==='Protocol')?'open':''}>
        <summary>${reach.count} selected ${reach.count===1?'record forwards':'records forward'} through saved v${r.version}</summary>
        <ol>${reachList}</ol>${reach.count>10?'First ten shown. ':''}These paths stay on v${r.version} after you save.</details>`:
        `<small>No selected record currently forwards through saved v${r.version}.</small>`}</section>
      <div id="existing"></div><h3>Add a dependency</h3>
      <label>Record<select id="dest" name="target"><option value="">Choose a record</option>${opts}</select></label>
      <div class="horizontal"><label>Relationship<input name="type" value="depends" list="relations"></label>
      <datalist id="relations">${options(['depends','uses','cites','includes','follows','supports','contradicts'],'',E)}</datalist>
      <label>Version<select name="version" id="link-v"><option value="">Selected</option></select></label></div>
      <label class="check"><input type="checkbox" name="propagate">Forward guidance from deeper inputs</label>
      <p>Only link material that may travel with the complete evidence packet.</p>`,'Save revision',async d=>{
        const links=items.flatMap((e,i)=>d['remove'+i]?[]:[{...e,propagate:!!d['forward'+i]}])
        if(d.target)links.push({to:d.target,type:d.type.trim(),version:Number(d.version)||a.byID.get(d.target).version,propagate:!!d.propagate})
        if(JSON.stringify(links)===JSON.stringify(r.links))throw new Error('Choose a target or edit an existing link first.')
        await a.edit([{op:'revise',id:r.id,links,author:a.settings.author}],expected,r.id)
      })
    this.$('existing').innerHTML=items.map((e,i)=>`<div class="tile"><strong>${E(r._linkTitles[i])} · v${e.version}</strong> <small>${E(e.type)} · ${E(e.to)}</small>
      ${r._linkKinds[i]==='Protocol'?'<p class="directRule">Direct Protocol · Its own rules apply with Forward on or off.</p>':''}
      <div class="horizontal"><label class="check"><input type="checkbox" name="forward${i}" ${e.propagate?'checked':''}>Forward</label>
      <label class="check"><input type="checkbox" name="remove${i}">Remove</label></div></div>`).join('')
    this.$('dest').onchange=async e=>{
      const id=e.target.value
      this.$('link-v').innerHTML='<option value="">Selected</option>'
      if(!id)return
      const history=await a.query('versions',{id})
      if(this.$('dest')?.value===id)this.$('link-v').innerHTML=history.reverse().map(v=>`<option value="${v.version}" ${v.selected?'selected':''}>v${v.version} · ${E(v.title)}</option>`).join('')
    }
  }
  async repair(){
    const {app:a,esc:E}=this
    const expected=a.data.generation,r=await this.record()
    const links=new Map(),versions=new Map()
    // A selected self target advances with its own repair. Include every
    // relation to that target even if one pin matches the outgoing head.
    const moveSelf=r.links.some(e=>e.to===r.id&&e.version!==a.byID.get(r.id).version)
    r.links.forEach((e,i)=>{
      const dest=a.byID.get(e.to)
      if(e.version===dest.version&&!dest.unsettled&&!(moveSelf&&e.to===r.id))return
      if(!links.has(e.to))links.set(e.to,[])
      if(e.version!==dest.version){
        if(!versions.has(e.to))versions.set(e.to,new Set())
        versions.get(e.to).add(e.version)
      }
      links.get(e.to).push(`${E(r._linkTitles[i])} · v${e.version} (${E(e.type)})`)
    })
    this.modal('Review pinned inputs',`<p>Choose which records to cite at their selected versions. All link types to each checked record will update.</p>
      ${r.components.some(c=>c.type==='lattice/review/v1')?`<p class="pinNotice">Updating the subject pin detaches this judgment on this branch. Open the new subject revision and record a fresh judgment to assess it.</p>`:''}
      ${Array.from(links,([key,from])=>{
        const dest=a.byID.get(key)
        return `<label class="check"><input type="checkbox" name="${E(key)}" ${dest.unsettled?'disabled':'checked'}>
          <span>${from.join('<br>')}<br>→ ${dest.unsettled?'No canon':key===r.id?'new revision':E(dest.title)+' · v'+dest.version}</span></label>
          ${Array.from(versions.get(key)||[],v=>`<details class="pinDiff" data-input="${E(key)}" data-before="${v}" data-after="${dest.version}">
          <summary>Compare pinned v${v} with ${dest.unsettled?'unchosen head':'selected'} v${dest.version}</summary><div></div></details>`).join('')}`
      }).join('')}
      <div class="alert"><div><strong>Check the decision too</strong><p>Updating citations preserves the body, facts and payload. Revise them together if the conclusion has changed.</p>
      ${this.button('revise','Revise with inputs','pencil')}</div></div>`,'Update citations',async d=>{
        const targets=Array.from(links.keys()).filter(k=>Object.hasOwn(d,k))
        if(!targets.length)throw new Error('Select a changed input with a chosen canon.')
        await a.edit([{op:'repair',id:r.id,targets,author:a.settings.author}],expected,r.id)
      },{revise:()=>this.editor(r,null,new Set(new FormData(this.box.querySelector('form')).keys()))})
    const panels=this.box.querySelectorAll('.pinDiff')
    const seq=this.seq
    for(const details of panels)details.ontoggle=async()=>{
      if(!details.open||details.dataset.loaded)return
      const {input,before,after}=details.dataset
      const box=details.querySelector('div')
      box.textContent='Loading changes…'
      details.dataset.loaded='true'
      try{
        const d=await a.api({action:'comparison',expected,id:input,version:+before,to:+after})
        if(seq===this.seq)box.innerHTML=this.delta(d,before,after)
      }catch(e){
        delete details.dataset.loaded
        box.textContent=e.message
      }
    }
    if(panels.length)this.box.classList.add('wide')
    if(panels.length===1)panels[0].open=true
  }
  reconcile(){
    const {app:a,esc:E}=this
    const expected=a.data.generation
    const candidates=a.data.nodes.filter(n=>!n.reviewOutcome&&(n.risk||n.cycle))
    this.modal('Repair a group',`<p>Creates one successor for every checked record. Updates all their inputs at once, including circular references. Body and payload stay unchanged. Other records may need review afterwards. Bound judgments stay on their original revisions and are excluded here.</p>
      ${candidates.map((n,i)=>`<label class="check"><input name="r${i}" type="checkbox">${E(n.title)} · v${n.version}${n.cycle?' · cycle':''}</label>`).join('')||'<p>No open drift or cycles.</p>'}`,'Create revisions',d=>
        a.edit([{op:'reconcile',ids:candidates.filter((n,i)=>d['r'+i]).map(n=>n.id),author:a.settings.author}],expected))
  }
  async assess(){
    const a=this.app,r=await this.record(),generation=a.data.generation,E=this.esc
    const title=Array.from(r.title).slice(0,119).join('').trimEnd()
    this.modal('Record judgment',`<p><strong>${E(r.title)} · v${r.version}</strong> · ${r.links.length} direct inputs</p>
      <p>This adds a linked assessment. It preserves the subject, its role and all warnings. A later revision needs its own assessment.</p>
      <label>Finding<select name="outcome"><option>Revisit</option><option>Disagree</option><option>Reviewed</option></select></label>
      <label>Reason<textarea autofocus required name="reason" rows="4" placeholder="Which evidence did you check?"></textarea></label>
      <label>Reviewer<input required name="author" maxlength="160" value="${E(a.settings.author)}"></label>`,'Save assessment',async data=>{
      if(!data.reason.trim())throw new Error('Describe what you checked.')
      const id='review-'+crypto.randomUUID()
      const item={type:'lattice/review/v1',subject:r.id,version:r.version,outcome:data.outcome}
      await a.edit([{op:'create',kind:'Assessment',id,title:data.outcome+' · '+title+' v'+r.version,
        body:data.reason,author:data.author.trim(),components:[item],
        links:[{to:r.id,version:r.version,type:'reviews',propagate:false}]}],generation,id)
    })
  }
  more(){
    const a=this.app,n=a.node,expected=a.data.generation
    const version=a.version||n.version
    this.modal('Record actions',(a.version?'':this.opt('canon',n.unsettled?'Choose this head as canon':'Withdraw canon','Keep the record and all its pins.','bookmark'))+
      this.opt('assess','Record judgment','Write a separate assessment tied to this revision and its exact inputs.','check-check')+
      this.opt('handoff','Review handoff','Inspect citations, get a receipt or save an offline reader.','layers')+
      this.opt('packet','Export packet','Exact inputs, output, warnings and guidance.','package')+
      this.opt('trace','Trace citations','See every pinned input.','git-branch')+
      this.opt('guide','View guidance','Follow opted-in paths.','shield-check')+
      this.opt('path','Find a live path','Explain a dependency or impact.','route')+
      this.opt('command','Copy CLI command','Inspect this exact snapshot from a terminal.','terminal'),null,null,{
      canon:()=>a.edit([{op:'canon',id:n.id,chosen:n.unsettled}],expected,n.id),
      assess:()=>this.assess(),handoff:()=>this.handoff(),packet:()=>this.packet(),trace:()=>this.result('Exact inputs',a.query('trace',{id:n.id,version})),
      guide:()=>this.result('Guidance',a.query('guidance',{id:n.id,version})),path:()=>this.path(),
      command:()=>this.copyAndClose(`${a.data.cli} show ${n.id} --version ${version}`,'Command copied for this workspace.'),
    })
  }
  choose(){
    const a=this.app,expected=a.data.generation
    this.modal('Choose v'+a.version,`<p>Change the selected version of ${this.esc(a.node.title)}. Existing links still cite their original versions. This can change warnings across the mesh.</p>`,
      'Select version',()=>a.edit([{op:'select',id:a.key,version:a.version}],expected,a.key))
  }
  packetText(){
    const a=this.app
    return a.raw({action:'query',request:{query:'packet',id:a.key,version:a.version||a.node.version,...(a.lock?{lock:a.lock}:{}),budget:64*1024*1024}})
  }
  async handoff(input=null){
    const {app:a,esc:E}=this,seq=this.seq,panel=a.panelSeq
    const raw=input||await this.packetText()
    const c=await a.post('/check-packet',raw)
    if(seq!==this.seq||(!input&&panel!==a.panelSeq))return
    const p=JSON.parse(typeof raw==='string'?raw:new TextDecoder().decode(raw))
    const base=c.id+'-v'+c.version
    const notice=w=>w.head==null?'Outside baseline':w.noCanon?'No canon · selected v'+w.head:'Selected v'+w.head
    const notices=new Map(p.warnings.map(w=>[w.id+' '+w.version,notice(w)]))
    const row=r=>{
      const issue=notices.get(r.id+' '+r.version)
      return `<div class="citation"><span>${E(r.title)} · v${r.version}<small>${E(r.id)} · ${E(r.kind)} · ${r.role}</small></span>
        ${issue?`<span class="warn">${E(issue)}</span>`:''}</div>`
    }
    const printable=c.inputs<500&&c.bytes<=2097152&&c.links<=5000
    // Incoming reviews are a separate read. Never join by title, generation
    // or root alone. Do not query the open workspace for an imported file.
    let context='<p>Incoming judgments are separate. Packet warnings cover citations only.</p>'
    if(!input){
      try{
        const review=await a.query('review-context',{id:c.id,version:c.version})
        if(review.packetSha256!==c.sha256)throw new Error('The packet changed.')
        const items=review.judgments
        const count=items.filter(j=>j.outcome==='Disagree').length
        context=`<details data-context>
          <summary class="context-summary">${items.length} incoming judgment${items.length===1?'':'s'} · ${count} Disagree</summary>
          <p>Selected assessments of the output and its exact inputs. A count of zero does not imply approval. The packet and reader follow outgoing citations only.</p>
          ${items.map(j=>`<div data-judgment class="callout"><strong>${E(j.outcome)} · ${E(j.subject)} v${j.subjectVersion}</strong>
            ${j.subjectVersion!==j.subjectHead?' · now v'+j.subjectHead:''}
            ${j.subjectNoCanon?' · subject has no canon':''}
            ${j.noCanon?' · judgment has no canon':''}
            <p>${E(j.reason)}</p><small>${E(j.author)} · ${E(j.id)} v${j.version}</small></div>`).join('')}
        </details>`
      }catch{
        context='<p role="status">Incoming judgments unavailable. Reopen the record or use review-context with a larger budget. Packet warnings cover citations only.</p>'
      }
      if(seq!==this.seq||panel!==a.panelSeq)return
    }
    this.modal(input?'Check packet':'Evidence handoff',
      `<p>${E(c.workspace)} · g${c.generation}${c.lock?' · '+E(c.lock):''}</p>
      <div class="handoff-metrics">${[[c.inputs,'Inputs'],[c.maxDepth,'Depth'],[c.protocols,'Protocols'],[c.warnings,'Warnings']].map(([n,label])=>`<div><strong>${n}</strong><small>${label}</small></div>`).join('')}</div>
      ${context}
      <div class="section">Output</div>${row(p.output)}
      ${p.inputs.length?`<div class="section">Exact citations</div>
        <label class="findCitation">Search the packet<input id="findCitation" type="search" placeholder="Title, ID or version" autocomplete="off"></label>
        <p id="citeCount" role="status"></p><div class="citations"></div>`:''}
      <div class="section">Packet checksum · ${c.bytes.toLocaleString()} bytes</div>
      <pre class="receipt">${c.sha256}</pre>
      <p>Internal checks passed. A selection can be a rollback. Uncited versions stay outside this packet. Compare the source generation with <code>check-packet FILE --against</code>.</p>
      <div class="horizontal">${this.button('receipt','Copy receipt','copy')}
        ${!input?this.button('save','JSON','download'):''}
        ${printable?this.button('html','HTML reader','layers'):''}</div>
      <p>${printable?'The offline reader includes every cited record. Review the contents before sharing.':'The HTML reader is limited to 500 revisions, 5,000 links and 2 MiB.'}</p>`,null,null,{
        save:()=>download(raw,base+'.packet.json'),
        html:async()=>download(await a.post('/report',raw,true),base+'.html','text/html;charset=utf-8'),
        receipt:async()=>{await navigator.clipboard.writeText(c.sha256);this.notify('Receipt copied.')}
      })
    const filter=this.$('findCitation')
    if(filter){
      const records=p.inputs.map(r=>[r,(r.title+' '+r.id+' v'+r.version).toLowerCase()])
      const container=this.box.querySelector('.citations')
      filter.oninput=()=>{
        const needle=filter.value.trim().toLowerCase()
        const matches=records.filter(([,label])=>label.includes(needle))
        this.$('citeCount').textContent=matches.length+' of '+records.length+' citations'+
          (matches.length>80?' · First 80 shown. Narrow your search.':matches.length?'':' · No match in this packet.')
        container.innerHTML=matches.slice(0,80).map(([r])=>row(r)).join('')
        container.scrollTop=0
      }
      filter.oninput()
    }
  }
  async packet(){
    const seq=this.seq
    const raw=await this.packetText()
    const p=JSON.parse(raw)
    download(raw,p.output.id+'-v'+p.output.version+'.packet.json')
    if(seq===this.seq)this.close()
    this.notify(`Exported one output and ${p.inputs.length} exact inputs.`)
  }
  async result(title,promise){
    const seq=this.seq
    const data=await promise
    if(seq!==this.seq)return
    this.modal(title,`<pre>${this.esc(pretty(data))}</pre>`+this.button('copy','Copy JSON','copy'),null,null,
      {copy:()=>this.copyAndClose(pretty(data))})
  }
  async explain(){
    const a=this.app,seq=this.seq,panel=a.panelSeq
    const g=await a.query('graph',{id:a.key})
    if(seq!==this.seq||panel!==a.panelSeq)return
    const first=g.nodes.filter(n=>n.risk===1&&n.dependencies>0).sort((a,b)=>a.dependencies-b.dependencies)[0]
    if(first)await this.showPath(a.key,first.id,false)
  }
  path(){
    const a=this.app
    this.modal('Find a path',`<p>From ${this.esc(a.node.title)} along the selected mesh.</p><label>To<select name="target">${a.data.nodes.map(n=>`<option value="${n.id}">${this.esc(n.title)} · ${n.id}</option>`).join('')}</select></label>
      <label class="check"><input type="checkbox" name="reverse">Follow impact instead of dependencies</label>`,'Find shortest path',d=>this.showPath(a.key,d.target,!!d.reverse))
  }
  async showPath(id,target,reverse){
    const seq=this.seq
    const x=await this.app.query('why',{id,target,reverse})
    if(seq!==this.seq)return
    const visual=x.path.length<=180
    const cue=visual?this.button('follow','Show on mesh','route'):'<p>Paths over 180 records are available here as a list.</p>'
    const a=this.app,nodes=a.byID,start=reverse?target:id
    const version=start===a.key&&a.version||nodes.get(start).version
    const source=a.lock?'Baseline':'Live'
    const gaps=x.relations?.some(row=>row.some(e=>e.drift||e.noCanon))
    const other=a.version&&a.key===id?`<p class="warn">Inspecting ${this.esc(id)} v${a.version}. This path starts at the selected v${nodes.get(id).version}.</p>`:''
    const prompt=other+`<p>${source} path through selected records. Each step opens the selected version.</p>`+
      (gaps?'<div class="alert"><div><strong>Check the citations</strong><p>A citation differs from the selection or has no canon. Follow the exact trace before using this path as evidence.</p></div></div>':'')+
      `<div class="horizontal">${cue}${this.button('exact','Trace '+start+' v'+version,'git-branch')}</div>`
    const label=e=>{
      const jump=e.drift?` → selected v${e.head}`:''
      return `${e.source} v${nodes.get(e.source).version} ${e.type} ${e.to} v${e.version}${jump}${e.noCanon?' · No canon':''}`
    }
    this.modal(reverse?'Impact path':'Dependency path',x.found?prompt+x.path.map((k,i)=>this.opt('open',
      nodes.get(k).title+' · v'+nodes.get(k).version,x.relations[i]?.map(label).join(' · ')||'Destination','circle-dot',i)).join(''):'<p>No directed path in this view.</p>',
      null,null,{open:b=>a.select(x.path[Number(b.dataset.index)]),follow:()=>a.follow(x),
        exact:()=>this.result('Exact inputs',a.query('trace',{id:start,version}))})
  }
  report(){return this.result('Review report',this.app.query('diagnostics'))}
  async diff(before,after=null){
    const a=this.app,seq=this.seq,E=this.esc
    const ticket=this.diffSeq=(this.diffSeq||0)+1
    const rows=await a.query('diff',after===null?{before}:{before,after})
    if(ticket!==this.diffSeq)return
    if(seq!==this.seq)return
    const label=(v,u)=>v==null?'Absent':'v'+v+(u?' · no canon':'')
    const render=(r,i)=>{
      // The open view can be unrelated to both endpoints. This query returns
      // IDs and versions only. The pair dialog resolves each exact title.
      const title=r.id
      const line=`${label(r.before,r.wasUnsettled)} → ${label(r.after,r.unsettled)}`
      if(r.before&&r.after&&r.before!==r.after)return this.opt('pair',title,line,'git-branch',i)
      return `<div class="citation"><span>${E(title)}<small>${E(line)}</small></span></div>`
    }
    const locks=a.data.locks
    const added=rows.filter(r=>r.before==null).length
    const removed=rows.filter(r=>r.after==null).length
    const changed=rows.filter(r=>r.before&&r.after&&r.before!==r.after).length
    const canon=rows.length-added-removed-changed
    this.modal('Changes since '+before,`<label>Compare with
      <select id="compareWith"><option value="">Live selection</option>
      ${locks.map((b,i)=>`<option value="${i}" ${after===b.name?'selected':''}>Baseline · ${E(b.name)}</option>`).join('')}</select></label>
      <p id="comparisonCounts">${rows.length} changed selection${rows.length===1?"":"s"} · ${added} new · ${removed} removed · ${changed} version change${changed===1?"":"s"} · ${canon} canon only</p>
      <div class="diff-list">${rows.slice(0,100).map(render).join('')}</div>
      ${rows.length>100?'<p>Showing the first 100. The complete list is below.</p>':''}
      <pre>${E(pretty(rows))}</pre>`+this.button('copy','Copy JSON','copy'),null,null,{
        copy:()=>this.copyAndClose(pretty(rows)),
        pair:b=>{const r=rows[Number(b.dataset.index)];return this.compare(r.id,r.before,r.after,true)}
      })
    const selector=this.$('compareWith')
    selector.onchange=()=>{
      const next=selector.value===''?null:locks[Number(selector.value)].name
      this.safely(async()=>{
        selector.disabled=true
        const form=selector.closest('form')
        form.classList.add('readingDiff')
        try{
          await this.diff(before,next)
          if(!selector.isConnected)this.$('compareWith')?.focus({preventScroll:true})
        }finally{
          form.classList.remove('readingDiff')
          selector.disabled=false
          selector.value=after===null?'':String(locks.findIndex(b=>b.name===after))
        }
      })
    }
  }
  delta(d,left,right){
    const E=this.esc
    // Display body paragraphs as written. Preserve the JSON representation
    // for other fields, including numeric spelling and structured payloads.
    const value=(name,raw)=>E(name==='body'?JSON.parse(raw):raw)
    return Object.entries(d.changes).map(([k,fields])=>`<section><h3>${E(k)}</h3><div class="delta">
      <div><small>v${left}</small><pre>${value(k,fields.before)}</pre></div>
      <div><small>v${right}</small><pre>${value(k,fields.after)}</pre></div></div></section>`).join('')||'<p>All editable fields match.</p>'
  }
  async compare(id=this.app.key,left=this.app.version,right=null,live=false){
    const a=this.app,E=this.esc,seq=this.seq,panel=a.panelSeq
    const base=live?{}:(a.lock?{lock:a.lock}:{})
    const vs=await a.api({action:'query',expected:a.data.generation,request:{query:'versions',id,...base}})
    if(seq!==this.seq||panel!==a.panelSeq)return
    right??=vs.find(r=>r.selected).version
    left??=vs.find(r=>r.version===right).parent??vs.find(r=>r.version!==right).version
    const d=await a.api({action:'comparison',expected:a.data.generation,id,version:left,to:right})
    if(seq!==this.seq||panel!==a.panelSeq)return
    const select=(name,label,v)=>`<label>${label}<select name="${name}">${vs.map(t=>
      `<option value="${t.version}" ${v===t.version?'selected':''}>v${t.version} · ${E(t.title)}${t.selected?' · selected':''}</option>`).join('')}</select></label>`
    this.modal('Compare revisions',`<p>${E(id)} · Common ancestor v${d.commonAncestor} · ${Object.keys(d.changes).length} changed fields</p>
      <div class="horizontal">${select('from','From',left)}${select('to','To',right)}${this.button('update','Compare')}</div>
      <div id="delta">${this.delta(d,left,right)}</div>`,null,null,{
        update:()=>{const f=new FormData(this.box.querySelector('form'));return this.compare(id,Number(f.get('from')),Number(f.get('to')),live)}
      })
    this.box.classList.add('wide')
  }
  lock(){
    const a=this.app, expected=a.data.generation
    this.modal('Save baseline','<label>Name<input name="name" placeholder="Before review" autofocus required maxlength="160"></label><p>The baseline holds selected versions and canon choices. You can continue working on new revisions.</p>','Save baseline',async d=>{
      await a.edit([{op:'lock',name:d.name.trim()}],expected,null,'Baseline saved.')
      if(a.page!=='board')a.go('locks')
      else if(!this.box.open)this.$('board')?.querySelector('[data-a=lock]')?.focus({preventScroll:true})
    })
  }
  templates(){
    this.modal('Protocol templates','<p>Six starting points from Taylor. Each opens as an editable Seed.</p>'+
      this.app.data.templates.map((t,i)=>this.opt('template',t.title,t.use,'shield-check',i)).join(''),null,null,
      {template:b=>this.editor(null,this.app.data.templates[Number(b.dataset.index)])})
  }
  settings(){
    const a=this.app,s=a.settings,E=this.esc
    const sel=(k,title,values)=>`<label>${title}<select name="${k}">${options(values,s[k],E)}</select></label>`
    const pick=(k,title,values)=>`<label>${title}<select name="${k}">${Object.entries(values).map(([id,label])=>`<option value="${id}" ${s[k]===id?'selected':''}>${label}</option>`).join('')}</select></label>`
    const check=(k,title)=>`<label class="check"><input type="checkbox" name="${k}" ${s[k]?'checked':''}>${title}</label>`
    this.modal('Settings',`<div class="preferences"><section><h3>Appearance</h3>
      <div class="horizontal">${sel('theme','Theme',['dark','light','system'])}${sel('density','Density',['comfortable','compact'])}</div>
      ${check('motion','Animate connections')}${check('dust','Show spatial grain in the cube')}
      <p>Grain gives the cube depth. Only records are selectable.</p></section>
      <section><h3>Navigation</h3>
      <div class="horizontal">${pick('projection','Projection',{'3d':'3D volume','2d':'2D plane'})}${sel('labels','Labels',['auto','all','none'])}</div>
      <div class="horizontal">${sel('max','Local records',[12,24,40,60,100,180])}${sel('depth','Focus depth',[1,2,3,4,5,8])}</div>
      <p>Field uses all matching records. Focus and Impact follow the selected number of hops.</p></section>
      <section><h3>Field detail</h3>
      ${pick('detail','Spatial groups',{auto:'Automatic · dense fields',always:'Group at any size',off:'Off · individual points'})}
      ${pick('rank','Label priority',{review:'Review warnings first',links:'Most connections first',role:'Catalysts first'})}
      ${check('excerpts','Show note excerpts at 300% zoom')}
      <p>Click a group to zoom. Shift-click to list its members. In Field, open the compass or focus the graph and press G to list visible records, including overlapping points.</p></section>
      <section><h3>Workspace</h3><label>Default author<input required name="author" maxlength="160" value="${E(s.author)}"></label>
      ${check('refresh','Refresh after CLI and MCP changes')}
      <p>Preferences and pins stay in this browser. Lattice · ${a.data.driver}</p>
      ${this.button('reset','Restore defaults','rotate-ccw')}</section>
      <section><h3>Placement</h3>${check('placements','Use saved coordinates and featured records')}
      <div id="axesNames" class="horizontal">${['X','Y','Z'].map((axis,i)=>`<label>${axis} meaning<input name="meaning${i}" maxlength="32" value="${E(a.axes[i])}" placeholder="Unspecified"></label>`).join('')}</div>
      <p>Axis names apply only to fixed coordinates in this workspace and browser. To set a point, open Revise → Placement. Automatic coordinates have no semantic units.</p></section></div>`,'Save settings',async d=>{
        if(!d.author.trim())throw new Error('Enter an author name.')
        const axes=[0,1,2].map(i=>d['meaning'+i].trim())
        for(let i=0;i<3;i++)delete d['meaning'+i]
        a.setAxes(axes)
        a.settings={...d,excerpts:!!d.excerpts,placements:!!d.placements,author:d.author.trim(),motion:!!d.motion,dust:!!d.dust,refresh:!!d.refresh,max:Number(d.max),depth:Number(d.depth)}
        this.close();a.applySettings()
      },{reset:()=>{a.setAxes(['','','']);a.settings={...this.defaults};a.applySettings();this.settings()}})
  }
  filters(){
    const a=this.app
    this.modal('Filters',`<h3>Roles</h3><div class="horizontal">${roles.map(k=>`<label class="check"><input name="${k}" type="checkbox" ${a.roles.has(k)?'checked':''}>${k}</label>`).join('')}</div>
      <label>Kind<select name="kind"><option value="">Any kind</option>${options([...new Set(a.data.nodes.map(n=>n.kind))].sort(),a.kind,this.esc)}</select></label>
      <label>Condition<select name="filter"><option value="">All records</option>${Object.entries({direct:'Direct change',indirect:'Indirect change',cycle:'In a cycle',orphan:'Isolated',unsettled:'No canon'}).map(([k,v])=>`<option value="${k}" ${a.filter===k?'selected':''}>${v}</option>`).join('')}</select></label>
      ${this.button('reset','Clear all')}`,'Apply filters',d=>{
        a.trail=null
        a.roles=new Set(roles.filter(k=>d[k]));a.kind=d.kind;a.filter=d.filter;a.offset=0
        this.close();a.navigation();a.draw(true)
      },{reset:()=>{this.close();a.act('clear')}})
  }
  search(){
    const a=this.app
    let hits=[],seq=0
    const choose=async i=>{
      const n=hits[i]
      if(!n)return
      this.close();a.reset();a.page='mesh'
      await a.select(n.id);await a.draw()
    }
    this.modal('Search workspace','<input autofocus type="search" aria-label="Search text" id="term" autocomplete="off" maxlength="512" placeholder="Title, ID, facts, details or payload"><p class="muted" id="matches"></p><div id="results"></div>',null,()=>choose(0),
      {pick:b=>choose(Number(b.dataset.index))})
    const entry=this.$('term'),results=this.$('results')
    const refresh=async()=>{
      const n=++seq
      const res=await a.query('search',{text:entry.value,limit:60})
      if(n!==seq||!entry.isConnected)return
      hits=res.matches
      this.$('matches').textContent=`${res.total} matches${res.total>60?' · Showing 60. Narrow your search.':''}`
      results.innerHTML=hits.map((x,i)=>this.opt('pick',x.title,`${x.kind} · ${x.role} · ${x.id} v${x.version}`,'circle-dot',i)).join('')
    }
    entry.oninput=()=>{hits=[];this.safely(refresh)}
    entry.onkeydown=e=>{if(e.key==='ArrowDown'){e.preventDefault();results.firstElementChild?.focus()}}
    results.onkeydown=e=>{
      if(e.key==='ArrowDown'||e.key==='ArrowUp'){
        e.preventDefault()
        const b=e.target
        const target=e.key==='ArrowDown'?b.nextElementSibling:(b.previousElementSibling||entry)
        target?.focus()
      }
    }
    return refresh()
  }
  console(){
    const a=this.app
    this.modal('Lattice CLI',`<p>Read the live workspace with the same commands as the terminal. No shell or writes. Use a lock name explicitly for a baseline.</p>
      <label>Command<input id="prompt" name="cmd" autofocus spellcheck="false" autocomplete="off" value="${a.key?'show '+a.key+(a.version?' --version '+a.version:''):'summary'}"></label>
      <div class="horizontal">${this.button('guide','Examples')}${this.button('copy','Copy command','copy')}</div>
      <pre id="answer" hidden tabindex="0"></pre>`,'Run command',async d=>{
        const out=this.$('answer')
        out.hidden=true
        out.textContent=await a.raw({action:'command',text:d.cmd})
        out.hidden=false
      },{guide:()=>{
        const k=a.key||'camera'
        this.$('answer').hidden=false
        this.$('answer').textContent=['summary','slice --step 2','slice --tick 3','search "field"','diagnostics','graph --id '+k,'versions '+k,'impact '+k,'dependencies '+k,'trace '+k,'packet '+k,'guidance '+k,'why '+k+' '+(a.data.nodes[0]?.id||'gauge'),'show '+k+' --version 1','diff "First survey"'].join('\n')
      },copy:async()=>{
        const input=this.$('prompt')
        await a.api({action:'command',text:input.value})
        await navigator.clipboard.writeText(input.value)
        input.select()
      }})
  }
  async workspace(){
    const a=this.app,E=this.esc,seq=this.seq
    const items=await a.api({action:'spaces'})
    if(this.seq!==seq)return
    const current=items.find(s=>s.key===a.space)
    const dest=key=>{location.href='/?space='+encodeURIComponent(key)}
    const created=async promise=>{
      const submit=this.seq
      const {key}=await promise
      if(submit===this.seq)dest(key)
      else this.notify('Copy ready. Open Workspace data to find it.')
    }
    this.modal('Workspace data',`<p>${E(current?.path||'Local data')} · ${a.data.records} records · ${a.data.revisions} revisions</p>
      <div class="horizontal">${this.button('new','New','plus')}${this.button('import','Import','upload')}${this.button('export','Export','download')}${this.button('verify','Verify','check-check')}</div>
      <h3>Explore</h3>${this.opt('samples','Examples','Trace a disputed reading or explore the Virgo Supercluster.','layers')}
      <h3>Local workspaces</h3>${items.map((s,i)=>this.opt('open',s.name,s.disabled?'Unable to read':`${s.driver} · ${s.records} records · ${s.path}`,s.key===a.space?'check':'database',i)).join('')}
      <h3>Current workspace</h3>${this.button('rename','Rename','pencil')} ${this.button('reload','Refresh','refresh-cw')} ${this.button('check','Check packet','package')}
      <p>Export includes all versions and baselines in one portable file. Import creates a separate workspace.</p>`,null,null,{
      open:b=>{const s=items[Number(b.dataset.index)];if(!s.disabled)dest(s.key)},
      samples:()=>this.modal('Examples',`<label>Workspace<select name="sample" autofocus>
          <option value="first-light">First Light · opening night board</option>
          <option value="nine-knocks">Nine Knocks · a city through five eras</option>
          <option value="virgo">Virgo Supercluster region · 1,458 galaxies</option>
          <option value="local-group">Local Group · 106 galaxies</option>
          <option value="strata">Strata · a 3D cave survey</option>
          <option value="archipelago">Archipelago · 24 ports, 30 days</option>
          <option value="observatory">Glassfin Observatory · disputed calibration</option>
          <option value="review">Browser review · release evidence</option>
          <option value="glass-bay">Glass Bay · complete survey</option>
          <option value="tide">Glass Bay · six records</option></select></label>
        ${this.driver()}<p>Each example opens in a new workspace. Choose Atlas in a galaxy example for physical distances.</p>`,
        'Open copy',d=>created(a.api({action:'new',sample:d.sample,driver:d.driver}))),
      new:()=>this.modal('New workspace',`<label>Name<input name="name" autofocus required maxlength="160"></label>${this.driver()}`,'Create',d=>created(a.api({action:'new',name:d.name.trim(),driver:d.driver}))),
      import:()=>this.modal('Import workspace',`<label>Lattice JSON<input type="file" name="file" accept=".json,application/json" required></label>${this.driver()}<p>Import only complete lattice/v1 documents. A packet is a handoff that may omit history.</p>`,'Import',async d=>{
        if(d.file.size>16777216)throw new Error('Workspace is larger than 16 MiB.')
        await created(d.file.arrayBuffer().then(bytes=>a.post('/import/'+d.driver,bytes)))
      }),
      export:async()=>{
        const ticket=this.seq,raw=await a.raw({action:'export'})
        download(raw,'lattice-g'+JSON.parse(raw).generation+'.json')
        if(ticket===this.seq)this.close()
      },
      verify:()=>this.result('Integrity check',a.api({action:'verify'})),
      rename:()=>{
        if(a.lock)throw new Error('Return to live to rename the workspace.')
        const expected=a.data.generation
        this.modal('Rename workspace',`<label>Name<input name="name" required autofocus maxlength="160" value="${E(a.data.name)}"></label>`,
          'Rename',d=>a.edit([{op:'rename',name:d.name.trim()}],expected))
      },
      check:()=>this.modal('Check packet','<label>Packet JSON<input type="file" name="file" accept=".json,application/json" required></label><p>Check the receipt, revision closure and guidance locally without importing or editing the workspace.</p>','Check',async d=>{
        if(d.file.size>64*1024*1024)throw new Error('Packet exceeds 64 MiB.')
        const ticket=this.seq,bytes=await d.file.arrayBuffer()
        if(ticket===this.seq)return this.handoff(bytes)
      }),
      reload:async()=>{this.close();await a.load(null,true,true)}
    })
  }
  driver(){return '<label>Storage<select name="driver"><option value="sqlite">SQLite · relational</option><option value="document">JSON · local document</option></select></label>'}
  help(){
    this.modal('Working in Lattice',`<h3>Plan the work</h3><p>Open Board and choose Add work. Use Move to change a card’s status. Save a baseline before a decision, then come back to compare it with live work. Use Review to check changed inputs and dissent.</p>
      <h3>Read the mesh</h3><p>Each circle is a record. Arrows point toward its inputs. Amber dashed links need review. A dot marks a direct warning or a missing canon.</p>
      <h3>Explore time</h3><p>Revisions follow file order. Baselines preserve author selections. World ticks use optional inclusive ranges on live records. Set both ticks in the editor or leave both blank. Time playback uses the live layout to keep matching IDs in place. Points are records. The faint grain in the cube is a depth cue.</p>
      <h3>Trace a decision</h3><p>Select a record, then choose <b>Focus</b> for its neighborhood or <b>Impact</b> for records that rely on it. Set the depth in Settings. Drag the cube to orbit. Locate a record to turn around it. Shift-drag to pan. Use the axis compass for angle buttons and a depth cut, or switch to 2D to move individual nodes. Fit resets the camera. Use Records for the same data without dragging.</p>
      <h3>Keep a version</h3><p>Seed marks an idea, Active a working record and Catalyst a chosen reference. Moving a card leaves that role unchanged. Every revision keeps its own pins. A warning leaves that decision in your hands.</p>
      <p>Use Baselines to save the current selections. A baseline opens read-only. Find an older snapshot on Versions and fork it if needed.</p>
      <h3>Keyboard</h3><p><kbd>Ctrl K</kbd> Search &nbsp; <kbd>N</kbd> Create &nbsp; <kbd>I</kbd> Inspector &nbsp; <kbd>F</kbd> Fit<br><kbd>&#96;</kbd> Command line &nbsp; <kbd>?</kbd> Guide &nbsp; <kbd>Esc</kbd> Dismiss</p>
      <p>Tab to individual records in the local mesh. For large scenes, use Records, search or the time picker to select a point. Use Enter to inspect, arrow keys to pan, Shift + arrows to orbit, + or − to zoom and 0 to fit.</p>`,null,null)
  }
}
