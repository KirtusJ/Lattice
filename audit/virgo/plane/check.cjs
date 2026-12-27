// Run with Node. The scripts are read from the checkout on each invocation.
'use strict'
const assert = require('node:assert/strict')
const {readFileSync} = require('node:fs')
const {join} = require('node:path')
const vm = require('node:vm')
const read = name => readFileSync(join(__dirname, '../../..', name), 'utf8')
const plane = read('frontend/assets/plane.js')
const places = read('frontend/assets/places.js')
const atlas = read('frontend/assets/atlas.js')
const records = rows => rows.map(xyz => ({xyz,info:{}}))

// Independent oracle. Decode the IEEE significand and exponent, then perform
// elimination on homogeneous rows. No coordinate cutoff or cross product.
function integerGrid(rows) {
  const ieee = new DataView(new ArrayBuffer(8))
  function parts(x) {
    assert(Number.isFinite(x) && (x === 0 || Math.abs(x) >= 1e-12 && Math.abs(x) <= 1e12))
    if (x === 0) return [0n, 0]
    ieee.setFloat64(0, x)
    const bits = ieee.getBigUint64(0)
    const e = Number((bits >> 52n) & 2047n)
    const f = (1n << 52n) | (bits & ((1n << 52n) - 1n))
    return [x < 0 ? -f : f, e]
  }
  const binary = rows.map(r => r.map(parts))
  const base = Math.min(...binary.flat().map(([m, e]) => m ? e : 2047))
  return {exponent: base-1023-52,
          grid: binary.map(r => r.map(([m, e]) => m ? m << BigInt(e - base) : 0n))}
}
function affineRank(rows) {
  const A = integerGrid(rows).grid.map(r => [1n, ...r])
  let rank = 0
  for (let j = 0; j < 4; j++) {
    const i = A.findIndex((row, k) => k >= rank && row[j] !== 0n)
    if (i < 0) continue
    const pivot = A[i]
    A[i] = A[rank]
    A[rank++] = pivot
    for (let k = rank; k < A.length; k++) {
      const m = A[k][j]
      if (m) A[k] = A[k].map((x, l) => x * pivot[j] - m * pivot[l])
    }
  }
  return rank - 1
}

function replaceOnce(s, target, replacement) {
  assert.equal(s.split(target).length, 2, 'review instrumentation for ' + target)
  return s.replace(target, replacement)
}

// Expose only geometry from the production closure. Skip event wiring,
// drawing and network initialization. readout.py tests the actual reader.
function geometry(source=atlas) {
  const select = {append() {}}
  const probe = `
  W=1024;H=768;cx=504;cy=388
  return {planes, distance, view(index, az, el) {
    flat=index!==null; $('plane').selectedIndex=index; yaw=az; pitch=el
    axes=basis()
    ;[center,scale]=framing(records)
    return {camera, axes, scale, drawn:records.map(p=>project(p.local))}
  }}
  `
  let instrumented = replaceOnce(source, '  function overview(', probe + '  function overview(')
  instrumented = replaceOnce(instrumented, 'openData().then(activate)',
    'globalThis.activate=activate;return;openData().then(activate)')
  const document = {querySelector() {}, getElementById: id => id === 'map' ? {getContext() {}} : select}
  return vm.runInNewContext([plane, places, instrumented].join('\n;\n') + '\n;activate', {
    URLSearchParams, location: {search:''}, document, matchMedia() {}, Option: class {}
  })
}
const activate = geometry()

const root = a => Math.sqrt(a.reduce((s, x) => s + x*x, 0))
const delta = (a, b) => a.map((x, i) => x - b[i])
const dot = (a, b) => a.reduce((s, x, i) => s + x*b[i], 0)
const counts = [0, 0, 0, 0]
let views = 0, gaps = 0, maxPixel = 0, maxRelative = 0
function close(a, b, scale=1) {
  const error = Math.abs(a-b)
  assert(error <= 64*Number.EPSILON*scale, `${a} ≠ ${b} at scale ${scale}`)
  if (scale) maxRelative = Math.max(maxRelative, error/scale)
}
const omit = {xy:2, xz:1, yz:0}
function challenge(rows) {
  const points = records(rows)
  const {planes:{rank, charts}, view, distance} = activate({points})
  const expected = affineRank(rows)
  assert.equal(rank, expected)
  counts[rank]++
  const exact = Object.fromEntries(Object.entries(omit).map(([key, k]) =>
    [key, rows.every(r => r[k] === rows[0][k])]))
  if (rank < 3 && !Object.values(exact).some(Boolean)) exact.uv = true
  assert.deepEqual(Array.from(charts, c => [c.key, c.exact]), Object.entries(exact))
  const sample = rows.length <= 12 ? rows.map((_, i) => i) : [0, 1, 2, 3, rows.length-1]
  const turns = [[0,0], [0, Math.PI/2], [1.7, -Math.PI/2], [-2.9, .32], [.53, .53]]
  const poses = [...charts.map((_, i) => [i,0,0]), ...turns.map(t => [null, ...t])]
  for (const [idx, az, el] of poses) {
    const {axes, camera, drawn, scale} = view(idx, az, el)
    assert(Number.isFinite(scale) && scale > 0)
    views++
    axes.forEach((r, i) => axes.forEach((s, j) => close(dot(r, s), Number(i === j))))
    for (const i of sample) for (const j of sample) if (i > j) {
      const d = delta(rows[i], rows[j]), length = root(d)
      const [x,y,z] = camera(d), flat = root([x,y])
      close(distance(points[i], points[j]), length, length)
      close(root([x,y,z]), length, length)
      assert(flat <= (1+64*Number.EPSILON)*length)
      if (idx !== null) {
        const {key} = charts[idx]
        if (key !== 'uv') {
          const coords = Array.from(key, c => d['xyz'.indexOf(c)])
          close(x, coords[0], length)
          close(y, coords[1], length)
          close(z, d[omit[key]], length)
        }
        if (exact[key]) {
          close(flat, length, length)
          close(z, 0, length)
        }
      }
      const [px, py] = delta(drawn[i], drawn[j])
      const error = root([px-x*scale, py+y*scale])
      assert(error < 1e-8, 'pixel projection residual ' + error)
      maxPixel = Math.max(maxPixel, error)
      gaps++
    }
  }
  return rank
}

// All nonempty subsets of the unit cube, including diagonal planes.
const cube = Array.from({length:8}, (_, i) => [i&1, (i>>1)&1, (i>>2)&1])
for (let mask = 1; mask < 256; mask++) challenge(cube.filter((_, i) => mask & (1<<i)))

const O = [0,0,0], L = [1,2,3], M = [3,5,2]
const examples = [
  [O, O], [O, O, L, [2,4,6]], [O, L, M, [4,7,5]], [O, L, M, [4,7,6]]
]
// Translation, orientation reversal, input order and exact grid changes.
// Steps at the endpoints are one representable increment (ulp).
for (const [offset, step] of [[0,1], [1e-12,2**-92], [1e12, -(2**-13)]]) {
  for (const sign of [-1, 1]) examples.forEach((group, rank) => {
    const pts = group.map(p => p.map(x => sign*(offset+step*x)))
    for (let i = 0; i < pts.length; i++) {
      assert.equal(challenge(pts), rank)
      pts.push(pts.shift())
    }
  })
}
const m = 2**30
const thin = [O, [m,m-1,0], [m+1,m,0], [0,0,1]]
assert.equal(challenge(thin), 3)
assert.equal(challenge(thin.slice(0,3)), 2)
assert.equal(challenge([O, [1e11,0,0], [0,1e11,0], [1e11,1e11,1e-12]]), 3)
assert.equal(challenge([O, [1e11,2e11,3e11], [3e11,5e11,2e11]]), 2)
assert.equal(challenge([O, [1e-12,0,0], [0,1e-12,0], [0,0,1e-12]]), 3)
assert.equal(challenge([O, L, M, ...Array(4092).fill(L), [4,7,6]]), 3)
// Decimal x + y = z fails by one dyadic increment after these inputs
// are individually converted to binary64.
assert.equal(challenge([O, [.1,0,.1], [0,.2,.2], [.1,.2,.3]]), 3)

// The fabricated mutant does every determinant calculation in Number.
// m² - (m-1)(m+1) is 1, but the rounded difference vanishes.
let mutation = replaceOnce(plane, 'BigInt(x*2**92)', 'x')
mutation = replaceOnce(mutation, '!==0n', '!==0')
const wrong = vm.runInNewContext(mutation + '\n;AtlasPlane.maps')(records(thin)).rank
assert.equal(wrong, 2)
assert.notEqual(wrong, affineRank(thin))

// The four Taylor controls use two identified galaxy centres. Use sight
// lines in physical space, independent of the camera implementation.
const doc = JSON.parse(read('examples/Virgo.json'))
const selected = doc.revisions.filter(r => r.version === doc.heads[r.id])
const catalogue = selected.flatMap(r => r.components.filter(c => c.type === 'lattice/metric/v1')
  .map(c => ({id:r.id, xyz:c.xyz, info:{}})))
assert.equal(catalogue.length, 1458)
assert.equal(challenge(catalogue.map(p => p.xyz)), 3)
const markers = ['mw', 'pgc_41361', 'm_031', 'm_033'].map(id => catalogue.find(p => p.id === id).xyz)
assert.equal(challenge(markers), 3)
// Recover the Gram matrix *only* from six squared lengths and evaluate
// its determinant on the exact integer grid. See proofs/Plane.lean.
const {exponent, grid} = integerGrid(markers)
function squared(i,j) {
  return delta(grid[i],grid[j]).reduce((sum,x) => sum + x*x, 0n)
}
const gram = [1,2,3].map(i => [1,2,3].map(j => {
  const twice = squared(0,i) + squared(0,j) - squared(i,j)
  assert.equal(twice%2n, 0n)
  return twice/2n
}))
const [[a,b,c], [,d,e], [,,f]] = gram
const determinant = a*d*f + 2n*b*c*e - a*e*e - d*c*c - f*b*b
assert(determinant > 0n)
console.log('Gram determinant (kpc^6)', determinant.toString(), '× 2^', 6*exponent,
            '≈', Number(determinant)*2**(6*exponent))
const pair = records(markers.slice(0,2))
const {view, distance} = activate({points:pair})
const vector = delta(markers[1], markers[0]), gap = root(vector)
const [x,y,z] = vector, az = Math.atan2(y,x), el = Math.atan2(z, root([x,y]))
function taylor(yaw, pitch, fraction, depth, pose=view) {
  const {drawn, camera, scale} = pose(null, yaw, pitch)
  const [dx,dy] = delta(drawn[1], drawn[0])
  const [u,v,w] = camera(vector)
  const physical = root([dx,dy])/scale
  const full = distance(...pair)
  close(full, gap, gap)
  close(root([u,v,w]), full, full)
  close(physical, root([u,v]), full)
  assert(physical <= (1+64*Number.EPSILON)*full)
  if (fraction !== undefined) close(physical, fraction*gap, gap)
  if (depth !== undefined) close(Math.abs(w), depth*gap, gap)
  return physical/gap
}
const ratios = [taylor(.53,.53), taylor(az,0,1,0),
  taylor(az+Math.PI/2, el-Math.PI/6, .5, Math.sqrt(3)/2),
  taylor(az+Math.PI/2, el, 0, 1)]
// Equal screen height is insufficient. The following line has depth 4.
const horizontal = view(null,0,0).camera([3,4,0])
assert.equal(horizontal[1], 0)
assert.equal(root(horizontal), 5)
assert.equal(Math.abs(horizontal[0]), 3)
// Swapping camera Y with depth keeps an orthonormal basis. It violates
// the stated sight line and returns sin(60°) instead of cos(60°).
const swapped = replaceOnce(atlas, '[-s*h,c*h,v],[s*v,-c*v,h]', '[s*v,-c*v,h],[-s*h,c*h,v]')
const changedView = geometry(swapped)({points:records(markers.slice(0,2))}).view
const measured = taylor(az+Math.PI/2, el-Math.PI/6, undefined, undefined, changedView)
close(measured, Math.sqrt(3)/2)
assert(Math.abs(measured-.5) > .3)
console.log('Affine ranks 0..3', counts, 'views', views, 'pair checks', gaps)
console.log('Largest absolute screen residual (px)', maxPixel,
            'largest scaled scalar residual', maxRelative)
console.log('Rank of thin tetrahedron | exact', affineRank(thin), 'Number mutant', wrong)
console.log('Milky Way ↔ M87 (kpc)', gap, 'flat/3D in depth.csv order', ratios)
console.log('Swapped depth at 60 degrees', measured)

// Distortion census. Every unordered pair has equal weight within this
// nominal sample. Derive the reference by omitting the named coordinate.
const all = activate({points:catalogue})
for (const [i, {key}] of all.planes.charts.entries()) {
  const {camera} = all.view(i)
  const ratios = new Float64Array(catalogue.length*(catalogue.length-1)/2)
  let count = 0, halved = 0, min = Infinity, worst
  for (let j=0; j<catalogue.length; j++) for (let k=0; k<j; k++) {
    const p = catalogue[j], q = catalogue[k]
    const diff = delta(p.xyz, q.xyz)
    const [u,v] = camera(diff)
    const projected = Math.sqrt(u*u+v*v)
    diff[omit[key]] = 0
    const reference = root(diff), full = all.distance(p,q)
    assert(full > 0)
    close(projected, reference, full)
    assert(projected <= (1+64*Number.EPSILON)*full)
    const ratio = projected/full
    if (ratio <= .5) halved++
    if (ratio < min) {
      min = ratio
      worst = [q.id, p.id, projected, full]
    }
    ratios[count++] = ratio
  }
  assert.equal(count, 1062153)
  ratios.sort()
  console.log(key, 'pairs', count, 'projected ≤ half', halved, 'median', ratios[count>>1],
              'minimum', min, 'worst (ids and kpc)', worst)
}
