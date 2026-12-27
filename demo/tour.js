// Native model and layout replies were captured at build time. Only the
// fixture driver is special to the tour. The camera and frame UI are shared.
const el=id=>document.getElementById(id)
const icon=name=>`<svg class="ico" aria-hidden="true"><use href="#${name}"></use></svg>`
const esc=value=>String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
async function tour(){
  if(typeof DecompressionStream!=='function')
    throw Error('This browser needs gzip support through DecompressionStream.')
  const packed=Uint8Array.from(atob(el('fixture').textContent),c=>c.charCodeAt(0))
  const stream=new Blob([packed]).stream().pipeThrough(new DecompressionStream('gzip'))
  const examples=await new Response(stream).json()
  let book
  const app={
    settings:{detail:'auto',projection:'3d',labels:'auto',max:40,dust:true},
    counter:0,lock:null,
    act(name){
      if(['zoom','plus','minus'].includes(name))this.mesh.zoom(name==='minus'?.8:1.25)
      if(name==='fit')this.mesh.fit()
    },
    async api(p){
      if(p.action==='volume')return p.ids.map(id=>book.local[id])
      if(p.action==='field')return book.field
      if(p.action==='timeDetail')return book.detail[p.id+'@'+p.version]
      if(p.action==='timeIndex')return book.index
      if(p.action==='query'){
        const q=p.request
        for(const key of ['lock','step','tick'])if(key in q)return book[key][q[key]]
        return book.live
      }
      throw Error('Unavailable in the sample')
    }
  }
  app.field=new Field(app)
  app.mesh=new Mesh(app)
  const t=app.time=new TimeRoom(app,{esc,icon})
  const head=document.querySelector('.timeHead')
  head.insertAdjacentHTML('afterbegin',`
    <div id="demoChooser"><b><svg viewBox="0 0 36 36" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="2.1" stroke-linejoin="round"><path d="m18 2 14 8v16l-14 8-14-8V10zM4 10l14 8 14-8M18 18v16"/><path d="M11 6v15l14 9M25 6v15L11 30"/></g><circle cx="18" cy="18" r="3.5" fill="var(--warn)"/></svg> Lattice</b>
    <select id="sample" aria-label="Sample">
      <option value="0">Nine Knocks</option><option value="1">Archipelago</option><option value="2">Strata</option>
    </select><span>Offline tour</span></div>
    <button class="thin" id="lightMode">Light</button>`)
  el('projector').insertAdjacentHTML('beforeend',
    '<span id="demoHint">Drag to orbit &nbsp; · &nbsp; Scroll to zoom &nbsp; · &nbsp; Shift + drag to pan</span>')
  const zero=document.createElement('button')
  zero.className='thin'
  zero.id='origin'
  zero.textContent='Start at zero'
  zero.title='Rewind Nine Knocks to the empty cube'
  zero.onclick=async()=>{
    if(app.space!=='0'){
      el('sample').value='0'
      await choose()
    }
    app.field.enabled=false
    t.axis('step')
    await t.seek(0)
    app.mesh.fit()
  }
  head.insertBefore(zero,el('lightMode'))
  const help=el('leaveTime')
  help.textContent='Guide'
  help.setAttribute('aria-label','Guide')
  help.onclick=()=>{t.pause();el('demoHelp').showModal();el('demoHelp').scrollTop=0}
  el('tourGrouping').onchange=e=>{
    app.settings.detail=e.target.value
    if(app.field.active)app.mesh.transform()
  }
  el('continue').onclick=()=>el('demoHelp').close()
  t.room.oncancel=e=>{e.preventDefault();t.pause()}
  el('lightMode').onclick=()=>{
    const root=document.documentElement
    const light=root.dataset.theme!=='light'
    root.dataset.theme=light?'light':'dark'
    el('lightMode').textContent=light?'Dark':'Light'
    app.mesh.transform()
  }
  if(matchMedia('(prefers-reduced-motion: reduce)').matches)document.documentElement.dataset.motion='off'
  async function choose(){
    if(t.opened){
      t.pause()
      t.inspection++
      t.ticket++
      t.delta.clear()
      t.room.close()
      t.placeholder.replaceWith(el('map'))
      app.mesh.viewer=null
    }
    app.space=el('sample').value
    book=examples[Number(app.space)]
    app.data=book.meta
    app.axes=app.space==='2'?['East × 80 m','South × 80 m','Depth × 45 + 45 m']:[]
    app.key=book.key
    app.field.enabled=!book.local
    app.mesh.orbit.reset()
    t.room.classList.toggle('large',!book.local)
    el('worldTick').min=1
    el('worldTick').max=book.days
    await t.open()
    if(t.mode==='tick'&&t.index!==book.start-1)await t.seek(book.start-1)
  }
  el('sample').onchange=choose
  await choose()
  el('launch').hidden=true
}
tour().catch(e=>{
  const message='Cannot load this offline tour. Open the full HTML in a recent desktop browser. '+e.message
  el('launch').textContent=message
  el('reelStatus').hidden=false
  el('reelStatus').textContent=message
})
