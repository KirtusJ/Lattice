// Run with Node 24: node /path/to/field-control.mjs /path/to/Lattice
// No browser or host. Call the selected checkout's actual seek, plot, Field
// and FrameStream against a delayed local API. This is a transport control,
// not a timing benchmark, network cancellation test or a canvas paint check.
import {readFile} from 'node:fs/promises'
import {resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
const root=resolve(process.argv[2]||'.')
const asset=name=>pathToFileURL(resolve(root,'frontend/assets',name))
const {Field}=await import(asset('field.js'))
const source=(await readFile(asset('time.js'),'utf8'))
    .replace(/from (['"])(\.\/[^'"]+)\1/g,(_,q,path)=>'from '+q+asset(path).href+q)
// Expose the private queue constructor without altering its implementation.
const {TimeRoom,FrameStream}=await import('data:text/javascript;base64,'+
    Buffer.from(source+'\nexport {FrameStream}\n').toString('base64'))
const dom=new Map()
globalThis.document={hidden:true,getElementById(id){
  if(!dom.has(id)){
    const attrs=new Map()
    dom.set(id,{getAttribute:k=>attrs.get(k)??'false',setAttribute:(k,v)=>attrs.set(k,String(v)),
      replaceChildren(){},toggleAttribute(){},removeAttribute:k=>attrs.delete(k),close(){},
      addEventListener(){},querySelector(){return null},dataset:{},style:{setProperty(){}}})
  }
  return dom.get(id)
}}
const live={mode:'live',generation:1,edges:[],nodes:Array.from({length:60},(_,i)=>({
  id:'r'+String(i).padStart(2,'0'),title:'Marker '+i,version:1,span:[0,30],role:'Seed',
  incoming:0,outgoing:0,risk:0,unsettled:false
}))}
const positions=x=>live.nodes.map(n=>[n.id,[x,0,0]])
const pending=[]
const app={lock:null,space:'demo',data:{generation:1,snapshot:'a'.repeat(64)},
  settings:{max:40,rank:'review'},pins:[],
  mesh:{seq:0,points:new Map(),wires:[],allPoints:[],hide(){},orbit:{mode(){}},
    fit(){},transform(){},placement(){return null}},
  api:(p,signal)=>{
    if(p.action==='generation')return Promise.resolve({generation:1})
    assert.equal(p.action,'field')
    return new Promise((resolve,reject)=>pending.push({p,signal,resolve,reject}))
  }}
const field=app.field=new Field(app)
field.enabled=true
const room=app.time=Object.assign(Object.create(TimeRoom.prototype),{
  ticket:0,inspection:0,app,live,mode:'tick',fullStart:0,fullEnd:30,key:'r00',
  room:{open:true,querySelectorAll:()=>[]},locks:[],ticks:Array.from({length:31},(_,i)=>i),
  delta:{compare(){},update(){}},hasTime:true,continuous:true,
  list(){},inspect(){},pause(){},preload(){},revalidate(){}
})
const open=()=>{
  room.stream=new FrameStream(app)
  room.stream.live=live
  room.stream.marks=[0,30,31]
  room.result={...live,mode:'tick',tick:0}
  room.painted=true;room.failed=false;room.confirmed='World tick 0'
  app.mesh.viewer=room
}
const close=()=>{
  room.ticket++;room.inspection++;app.mesh.seq++
  room.stream.close();clearTimeout(room.pendingStatus)
  field.clear();app.mesh.points.clear()
}
const turn=()=>new Promise(r=>setImmediate(r))
const burst=()=>Array.from({length:20},(_,i)=>room.seek(i,false,i===0))
open()
const first=burst()
await turn()
const held=pending.splice(0)
close()
const aborted=held.filter(x=>x.signal?.aborted).length
// Simulate a response body that settles even after its signal was aborted.
for(const req of held)req.resolve(positions(-1))
await Promise.all(first)
const stale=field.active||app.mesh.points.size!==0||!!field.cache
open()
const failing=room.seek(0,false,true)
await turn()
const faults=pending.splice(0)
for(const req of faults)req.reject(new Error('Synthetic Field failure'))
await failing
const failed=!!room.failed
close()
open()
const retry=burst()
await turn()
const fresh=pending.splice(0)
for(const req of fresh)req.resolve(positions(1))
await Promise.all(retry)
const latest=room.result.tick
const restored=field.active&&app.mesh.points.size===60&&app.mesh.points.get('r00')?.xyz[0]===1&&!room.failed
close()
const result={held:held.length,aborted,stale,failing:faults.length,failed,retry:fresh.length,latest,restored}
console.log(JSON.stringify(result))
assert.deepEqual(result,{held:1,aborted:1,stale:false,failing:1,failed:true,retry:1,latest:19,restored:true})
