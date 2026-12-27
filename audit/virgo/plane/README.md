# Which distances survive a flat map?

**No single flat map preserves all the Virgo centre distances.** Four
records suffice to rule it out. On Y–Z, the projected gap between
PGC 39718 and PGC 41729 is only 6.68 kpc. Their stored centres are
9,756.67 kpc apart in space. Use the 3D separation in Measure when
comparing physical distances.

[Opening questions](../intake.md) · [Geometry checks](check.cjs) ·
[Browser checks](readout.py) · [Observed failures and repairs](readings.txt)

## G1 · Scope

The question concerns **all pairwise Euclidean distances** in one
exported set of centres. It is separate from drawing citation links
or preserving just a graph's edge lengths. An isolated or folded view
still uses the full set's classification. Many subsets of a spatial
sample do fit a plane. A radius, an uncertainty and a grouping are
additional data, outside this test.

## G2 · A construction and an obstruction

Translate one centre to zero. The affine rank is the dimension of the
span of the resulting displacements.

* An orthogonal chart with coordinates $(u,v,w)$ displays squared
  gap $u^2+v^2$ for a displacement. The squared loss is $w^2$.
  Every pair survives precisely when the omitted coordinate is constant.
* At rank zero all positions coincide. At rank one choose a plane
  through the line. At rank two a nonzero displacement and one
  nonparallel displacement determine the plane. A unit vector along
  the first and a perpendicular unit vector within this plane give a
  distance-preserving U–V chart. Atlas offers this extra chart when
  none of X–Y, X–Z and Y–Z already works.
* At rank three choose three independent displacements $a,b,c$.
  The six lengths determine the Gram matrix of their dot products
  since $2a\cdot b=\|a\|^2+\|b\|^2-\|a-b\|^2$, and similarly
  for the other pairs. Its determinant is
  $((a\times b)\cdot c)^2>0$. Any three displacement vectors in
  a plane give determinant zero. Even freely rearranging four points
  in a flat map therefore cannot preserve all six lengths.

The argument applies to real Euclidean coordinates.
[Plane.lean](../../../proofs/Plane.lean) checks the squared gap,
overlap criterion, determinant identity, preservation of the Gram
determinant and four-point obstruction on a **common integer grid**.
A finite set of dyadic coordinates fits after common scaling. The
general real-coordinate argument above, the construction of the
basis and its numerical implementation remain outside that proof.

## G3 · Independent tests

[The input check](../../../core/atlas.py) permits zero or magnitudes
from 10⁻¹² through 10¹². The smallest permitted binary64 exponent is
−40. A normal significand has 52 fractional bits, so multiplication by
2⁹² is exact and integral over this domain. The largest scaled inputs
are below 2¹³². [The classifier](../../../frontend/assets/plane.js)
subtracts, crosses and takes scalar products of these integers using
BigInt. It chooses the first nonzero difference and first nonzero
cross product. Any subsequent nonzero triple product certifies rank
three. No tolerance enters this decision. Basis normalization and
[screen calculations](../../../frontend/assets/atlas.js) use Number.

The Node check decodes the bit fields with DataView and performs
integer row elimination on homogeneous coordinates $(1,x,y,z)$.
The matrix rank minus one is the reference affine rank. The test
exercises all 255 nonempty subsets of the unit cube, repeated and
collinear records, changed order and sign, translations at both
magnitude limits, one-ulp steps and a fourth independent position
arriving last in a 4,096-record list. It checks axes, flags, lengths,
pixel displacements and five rotations in each example.

The Node harness exposes production camera, projection and framing
functions in memory. It stops before event wiring. For larger sets
it samples five record indices in the pose checks. A separate census
runs every unordered pair in all three Virgo coordinate charts. The
Playwright check opens standalone pages and uses the real controls.

## G4 · Findings

The Milky Way, M87, Andromeda and Triangulum give a Gram determinant
of about **3.23734 × 10¹⁸ kpc⁶**. The check reconstructs the determinant
from their six squared lengths using integers. A separate calculation
using Python fractions gave the same value exactly after squaring the
scalar triple product. The [certificate replay](certificate.py) scales
the three displacements by 2⁴⁶ steps per kpc and generates a Lean
instance of the four-point theorem. The kernel checks that the triple
product is nonzero. This binds the result to the supplied integers.
It trusts Python to select and convert the intended records. These
are nominal catalogue inputs.

For each of 1,062,153 pairs of distinct centres, divide the chart
distance by the spatial distance. Each pair receives equal weight.
The certificate replay independently compares squared lengths on the
complete sample using 2⁵² steps per kpc. Integer comparisons reproduce
all three counts and the identities of the three minimizing pairs.

| Chart | Median ratio | Ratio ≤ ½ | Smallest ratio | PGC pair at minimum |
| --- | ---: | ---: | ---: | --- |
| X–Y | 0.87679 | 140,020 | 0.0018140 | 69270 and 69253 |
| X–Z | 0.94363 | 55,689 | 0.0028082 | 18431 and 18315 |
| Y–Z | 0.73102 | 276,712 | 0.0006848 | 39718 and 41729 |

[Taylor's four tests](../../../taylor/depth.csv) use the Milky Way and
M87 as identified markers. The separation was 16,519.4855 kpc at every
pose. We converted projected pixels back to kpc using the camera scale.

| Pose | Observed chart or screen gap / spatial gap |
| --- | ---: |
| Opening rotation | 0.97630664 |
| Equal depth | 1 |
| Line tilted 60° out of the plane | 0.4999999999999999 |
| Sight line along the pair | 1.38 × 10⁻¹⁶ |

The final residual is consistent with evaluating trigonometric
functions in binary64. A separate axial test displays exactly zero
for a projected 3 kpc gap along Z. Equal screen height alone fails
as a test of equal depth. A 3–4–5 displacement can show a horizontal
gap of 3 with a hidden difference of 4.

In the 348 test sets, ranks zero through three occurred 20, 52, 94 and
182 times. All agreed with elimination. In 2,875 poses and 18,763
pair checks the largest absolute displacement residual was below
2.3 × 10⁻¹³ CSS pixels. The acceptance limits were 10⁻⁸ CSS pixels and
64 times machine epsilon times the reference scale for scalar checks.
These are regression thresholds. They do not set the rank or estimate
source accuracy.

## G5 · Challenges and repairs

* Substituting Number for exact determinant arithmetic lost a real
  dimension. With $m=2^{30}$ the vectors $(m,m-1,0)$,
  $(m+1,m,0)$, $(0,0,1)$ have determinant one. The two large
  products round to the same number, giving the mutant rank two.
* Swapping camera height and depth preserves orthonormality. The
  60° control exposed a ratio of 0.86603 where 0.5 was required.
* Replacing Triangulum with a second copy of M87 made the triple
  product zero. Lean rejected the generated nonzero claim for that
  reason. This control changes the input vectors after selection.
* An early reader displayed a spurious depth of 3.6240 × 10⁻⁵ kpc
  in a certified U–V plane. On a certified chart the repaired readout
  uses the spatial gap and zero depth directly. A genuine 10⁻¹² kpc
  depth beside a projected 1.4142 × 10¹¹ kpc gap remains visible.
* Adding a large coordinate offset before computing grid phase erased
  an 18-pixel pan. Reducing the base and local offsets separately
  restored matching marker and grid motion in Chromium and Firefox.
  [The readings](readings.txt) also record the browser harness issue.

**SUPPORTED_IN_SCOPE** for the reported chart classifications,
orthographic distance losses, depth readout and grid motion.
**REFUTED_IN_SCOPE** for a flat isometry of all the stored Virgo centres.
Decimal inputs intended to lie on a plane can acquire rank three after
binary conversion. For example, the exact binary values of 0.1 and
0.2 sum to a value exceeding the exact binary value of 0.3 by 2⁻⁵⁵.
This test says nothing about the physical significance of such a deviation.
See [catalogue uncertainties](../science/README.md).

## G6 · Replay

From a built checkout, with Node, Python Playwright browsers and Lean
on the path, run

```sh
node audit/virgo/plane/check.cjs
python3 -B audit/virgo/plane/readout.py chromium firefox
lean -j2 -DwarningAsError=true proofs/Plane.lean
python3 -B audit/virgo/plane/certificate.py --negative
```

Observed with Node 24.24.0, Playwright 1.62.0, Chromium 158.0.8127.0,
Firefox 153.0 and Lean 4.19.0. LATTICE_CHROMIUM can select a local
Chromium executable. The five general proofs and the generated witness
reported only propext and Quot.sound. The tests share a host and input records with the product.
The geometric checks do not certify rasterization, usability or sky data.
