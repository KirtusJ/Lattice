// Use the shipped list code. Synthetic world positions never enter a screen grid.
'use strict'
const assert = require('node:assert/strict')
const {readFileSync} = require('node:fs')
const {join} = require('node:path')
const source = readFileSync(join(__dirname, '../../../frontend/assets/places.js'), 'utf8')
const places = require('node:vm').runInNewContext(source + '\nAtlasPlaces')
const point = (id, list, z=0, radius=null) =>
  ({id, info:{list}, priority:5, radius, local:[0,0,z]})

// Proximity, identical coordinates and a similar name confer no membership.
const rows = [point('p','Pair'), point('q','Pair'), point('r','pair'),
              point('s',undefined), point('t','  '), point('u',3)]
const lists = places.index(rows)
assert.equal(lists.membership.size, 3)
assert.deepEqual(Array.from(lists.groups, g=>Array.from(g.members, p=>p.id)), [['p','q'],['r']])
for (const k of [1e-8, 1, 1e8]) {
  places.update(lists.groups, k, true, null)
  assert(lists.groups.every(g=>!g.folded))
}

// Fixed split points in CSS px, including the cap. Each list has just
// one nonzero spatial dimension. Small and large units must agree.
let probes=0
for (const [n, edge] of [[3,38.5],[5,40.5],[16,49.5],[161,92.5],[4096,103.5]]) {
  for (const length of [1e-10, 27, 1e10]) {
    const members=Array.from({length:n}, (_,i)=>point(i,'Z',i*length/(n-1)))
    const {groups:[g]}=places.index(members)
    for (const delta of [-1e-5, 0, 1e-5]) {
      let k=(edge+delta)/length
      for(let i=0;i<100;i++){
        places.update([g], k, true, null)
        assert.equal(g.folded, delta<0, JSON.stringify({n, length, delta, k, i}))
        const f=[1.4, 1.25, Math.exp(.2), Math.exp(-.2)][i%4]
        k*=f
        places.update([g], k, true, null)
        assert.equal(g.folded, f<1)
        k*=1/f
        probes+=2
      }
    }
    assert.deepEqual(Array.from(g.members), members)
    places.update([g], 1/length, true, g)
    assert(!g.folded)
    places.update([g], 1/length, false, null)
    assert(!g.folded)
  }
}
const wide=places.index([point('a','Wide'),point('b','Wide',0,30),point('c','Wide')])
places.update(wide.groups, 1, true, null)
assert.equal(wide.groups[0].folded, false)
console.log(probes, 'threshold and reciprocal probes passed, including Z-only positions')
