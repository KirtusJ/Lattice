/- Geometry contract for the fixed-point camera in frontend/layout/volume.txt.
   Unit length is 1,000. The screen approximation uses integer division toward zero.
   This is a model proof, with no assumption that a successful certificate by
   itself proves correctness of the implementation or layout quality. -/
import Splendida.Invariant

namespace Lattice.Volume
open Splendida.Invariant

def bounded (x : Int) : Prop := -1000 ≤ x ∧ x ≤ 1000

private theorem quotientUpper {v r d : Int} (pos : 0 < d) (le : v ≤ r * d) : v / d ≤ r := by
  apply Int.le_of_lt_add_one
  apply (Int.ediv_lt_iff_lt_mul pos).mpr
  rw [Int.add_mul, Int.one_mul]
  exact Int.lt_of_le_of_lt le (Int.lt_add_of_pos_right _ pos)

theorem tdivBound {v r d : Int} (pos : 0 < d) (rad : 0 ≤ r)
    (low : -(r * d) ≤ v) (high : v ≤ r * d) :
    -r ≤ v.tdiv d ∧ v.tdiv d ≤ r := by
  by_cases h : 0 ≤ v
  · have nonneg := Int.tdiv_nonneg h (Int.le_of_lt pos)
    have le : v / d ≤ r := quotientUpper pos high
    rw [← Int.tdiv_eq_ediv_of_nonneg h] at le
    exact ⟨Int.le_trans (Int.neg_nonpos_of_nonneg rad) nonneg, le⟩
  · have nn : 0 ≤ -v := Int.neg_nonneg_of_nonpos (Int.le_of_not_le h)
    have nonneg := Int.tdiv_nonneg nn (Int.le_of_lt pos)
    have le : (-v) / d ≤ r := quotientUpper pos (Int.neg_le_of_neg_le low)
    rw [← Int.tdiv_eq_ediv_of_nonneg nn, Int.neg_tdiv] at le
    rw [Int.neg_tdiv] at nonneg
    have ht := Int.le_neg_of_le_neg nonneg
    rw [Int.neg_zero] at ht
    exact ⟨Int.neg_le_of_neg_le le, Int.le_trans ht rad⟩

/-- Common axis map for the bounded volume and the whole-workspace field. -/
theorem axisBound {v lo hi extent size : Int}
    (inside : lo ≤ v ∧ v ≤ hi) (radius : 0 ≤ extent)
    (positive : 0 < size) (fit : hi - lo ≤ size) :
    let x := ((v*2 - lo - hi) * extent).tdiv size
    (-extent ≤ x ∧ x ≤ extent) := by
  let t := v * 2 - lo - hi
  have h : t = (v - lo) + (v - hi) := by
    change v * (1 + 1) - lo - hi = _
    simp only [Int.mul_add, Int.mul_one, Int.sub_eq_add_neg]
    ac_rfl
  have a : -size ≤ t := by
    rw [h]
    have bound := Int.neg_le_neg fit
    rw [Int.neg_sub] at bound
    have left := Int.sub_nonneg_of_le inside.1
    have right := Int.le_trans bound (Int.sub_le_sub_right inside.1 hi)
    have add := Int.add_le_add left right
    rw [Int.zero_add] at add
    exact add
  have b : t ≤ size := by
    rw [h]
    have left := Int.le_trans (Int.sub_le_sub_right inside.2 lo) fit
    have right := Int.sub_nonpos_of_le inside.2
    have add := Int.add_le_add left right
    rw [Int.add_zero] at add
    exact add
  have lower := Int.mul_le_mul_of_nonneg_right a radius
  have upper := Int.mul_le_mul_of_nonneg_right b radius
  rw [Int.neg_mul, Int.mul_comm size extent] at lower
  rw [Int.mul_comm size extent] at upper
  exact tdivBound positive radius lower upper

/-- The axis map used before camera-specific separation. -/
theorem framed {v lo hi extent size : Int}
    (inside : lo ≤ v ∧ v ≤ hi) (extentOk : 0 ≤ extent ∧ extent ≤ 828)
    (positive : 0 < size) (fit : hi - lo ≤ size) :
    bounded (((v * 2 - lo - hi) * extent).tdiv size) := by
  have result := axisBound inside extentOk.1 positive fit
  have bound := Int.le_trans extentOk.2 (by decide : (828:Int) ≤ 1000)
  exact ⟨Int.le_trans (Int.neg_le_neg bound) result.1, Int.le_trans result.2 bound⟩

/-- Whole-field output uses ten-thousandths. Degenerate axes center at zero. -/
def field (v lo hi : Int) : Int :=
  if lo = hi then 0 else ((2*v - lo - hi) * 9200).tdiv (hi - lo)

theorem fieldBound {v lo hi : Int} (inside : lo ≤ v ∧ v ≤ hi) :
    -9200 ≤ field v lo hi ∧ field v lo hi ≤ 9200 := by
  by_cases eq : lo = hi
  · simp only [field, if_pos eq]
    decide
  · have pos : lo < hi := Int.lt_of_not_ge
      (fun h => eq (Int.le_antisymm (Int.le_trans inside.1 inside.2) h))
    simp only [field, if_neg eq, Int.mul_comm 2 v]
    exact axisBound inside (by decide : (0:Int) ≤ 9200)
      (Int.sub_pos_of_lt pos) (Int.le_refl _)

theorem fieldCentered {lo hi : Int} (lt : lo < hi) :
    field lo lo hi = -9200 ∧ field hi lo hi = 9200 := by
  have denom := Int.ne_of_gt (Int.sub_pos_of_lt lt)
  have left : 2*lo - lo - hi = -(hi-lo) := by
    change (1+1)*lo - lo - hi = _
    rw [Int.add_mul, Int.one_mul, Int.add_sub_cancel, Int.neg_sub]
  have right : 2*hi - lo - hi = hi-lo := by
    change (1+1)*hi - lo - hi = _
    rw [Int.add_mul, Int.one_mul, Int.add_sub_assoc, Int.add_comm hi, Int.add_sub_cancel]
  simp only [field, if_neg (Int.ne_of_lt lt), left, right, Int.neg_mul, Int.neg_tdiv,
    Int.tdiv_eq_ediv_of_nonneg (Int.mul_nonneg (Int.le_of_lt (Int.sub_pos_of_lt lt))
      (by decide : (0:Int) ≤ 9200)), Int.mul_ediv_cancel_left _ denom, and_self]

/-- A nudge may be arbitrary before clamping, including on a coincident pair. -/
theorem nudged (proposed : Int) : bounded (max (-932) (min 932 proposed)) := by
  exact ⟨Int.le_trans (by decide : (-1000:Int) ≤ -932) (Int.le_max_left ..),
    Int.max_le.mpr ⟨by decide, Int.le_trans (Int.min_le_left ..) (by decide : (932:Int) ≤ 1000)⟩⟩

def denom (focal x y z : Int) : Int :=
  focal - (488*x + 315*y + 814*z).tdiv 1000

/-- All interior points are covered, even those not in the certificate. -/
theorem aperture {x y z : Int} (hx : bounded x) (hy : bounded y) (hz : bounded z) :
    3383 ≤ denom 5000 x y z ∧ denom 5000 x y z ≤ 6617 := by
  unfold bounded at hx hy hz
  have r : -(1617*1000) ≤ 488*x + 315*y + 814*z :=
    Int.add_le_add
      (Int.add_le_add (Int.mul_le_mul_of_nonneg_left hx.1 (by decide : (0:Int) ≤ 488))
        (Int.mul_le_mul_of_nonneg_left hy.1 (by decide : (0:Int) ≤ 315)))
      (Int.mul_le_mul_of_nonneg_left hz.1 (by decide : (0:Int) ≤ 814))
  have s : 488*x + 315*y + 814*z ≤ 1617*1000 :=
    Int.add_le_add
      (Int.add_le_add (Int.mul_le_mul_of_nonneg_left hx.2 (by decide : (0:Int) ≤ 488))
        (Int.mul_le_mul_of_nonneg_left hy.2 (by decide : (0:Int) ≤ 315)))
      (Int.mul_le_mul_of_nonneg_left hz.2 (by decide : (0:Int) ≤ 814))
  have t := tdivBound (by decide : (0:Int) < 1000) (by decide : (0:Int) ≤ 1617) r s
  exact ⟨Int.sub_le_sub_left t.2 5000, Int.sub_le_sub_left t.1 5000⟩

/-- The field projects in ten-thousandths before binning. These bounds
    require no assumption about how positions were chosen inside the box. -/
def inField (x : Int) : Prop := -9200 ≤ x ∧ x ≤ 9200

theorem fieldAperture {x y z : Int} (hx : inField x) (hy : inField y) (hz : inField z) :
    35123 ≤ denom 50000 x y z ∧ denom 50000 x y z ≤ 64877 := by
  have r : -(14877*1000) ≤ 488*x + 315*y + 814*z :=
    Int.le_trans (by decide)
      (Int.add_le_add
        (Int.add_le_add (Int.mul_le_mul_of_nonneg_left hx.1 (by decide : (0:Int) ≤ 488))
          (Int.mul_le_mul_of_nonneg_left hy.1 (by decide : (0:Int) ≤ 315)))
        (Int.mul_le_mul_of_nonneg_left hz.1 (by decide : (0:Int) ≤ 814)))
  have s : 488*x + 315*y + 814*z ≤ 14877*1000 :=
    Int.le_trans
      (Int.add_le_add
        (Int.add_le_add (Int.mul_le_mul_of_nonneg_left hx.2 (by decide : (0:Int) ≤ 488))
          (Int.mul_le_mul_of_nonneg_left hy.2 (by decide : (0:Int) ≤ 315)))
        (Int.mul_le_mul_of_nonneg_left hz.2 (by decide : (0:Int) ≤ 814))) (by decide)
  have t := tdivBound (by decide : (0:Int) < 1000) (by decide : (0:Int) ≤ 14877) r s
  exact ⟨Int.sub_le_sub_left t.2 50000, Int.sub_le_sub_left t.1 50000⟩

private theorem gridRange {v d : Int} (safe : 35123 ≤ d)
    (span : -12705200 ≤ v ∧ v ≤ 12705200) :
    let px := 20000 + (v * 50).tdiv d
    1000 ≤ px ∧ px ≤ 39000 := by
  have low := Int.mul_le_mul_of_nonneg_right span.1 (by decide : (0:Int) ≤ 50)
  have high := Int.mul_le_mul_of_nonneg_right span.2 (by decide : (0:Int) ≤ 50)
  have bound := Int.mul_le_mul_of_nonneg_left safe (by decide : (0:Int) ≤ 19000)
  have ctrl := tdivBound (Int.lt_of_lt_of_le (by decide : (0:Int) < 35123) safe)
    (by decide : (0:Int) ≤ 19000)
    (Int.le_trans (Int.neg_le_neg bound) (Int.le_trans (by decide) low))
    (Int.le_trans high (Int.le_trans (by decide) bound))
  exact ⟨Int.add_le_add (Int.le_refl 20000) ctrl.1, Int.add_le_add (Int.le_refl 20000) ctrl.2⟩

def fieldProjection (x y z : Int) : Int × Int × Int :=
    let d := denom 50000 x y z
    let u := 20000 + ((858*x - 514*z)*50).tdiv d
    let v := 20000 + ((-162*x + 949*y - 270*z)*50).tdiv d
    (u,v,d)

theorem fieldBins {x y z : Int} (hx : inField x) (hy : inField y) (hz : inField z) :
    let (u,v,_) := fieldProjection x y z
    (1000 ≤ u ∧ u ≤ 39000) ∧ (1000 ≤ v ∧ v ≤ 39000) := by
  have depth := (fieldAperture hx hy hz).1
  constructor
  · apply gridRange depth
    exact ⟨Int.le_trans (by decide)
        (Int.sub_le_sub (Int.mul_le_mul_of_nonneg_left hx.1 (by decide : (0:Int) ≤ 858))
          (Int.mul_le_mul_of_nonneg_left hz.2 (by decide : (0:Int) ≤ 514))),
      Int.le_trans
        (Int.sub_le_sub (Int.mul_le_mul_of_nonneg_left hx.2 (by decide : (0:Int) ≤ 858))
          (Int.mul_le_mul_of_nonneg_left hz.1 (by decide : (0:Int) ≤ 514))) (by decide)⟩
  · apply gridRange depth
    rw [Int.neg_mul]
    exact ⟨Int.sub_le_sub
        (Int.add_le_add (Int.neg_le_neg (Int.mul_le_mul_of_nonneg_left hx.2 (by decide : (0:Int) ≤ 162)))
          (Int.mul_le_mul_of_nonneg_left hy.1 (by decide : (0:Int) ≤ 949)))
        (Int.mul_le_mul_of_nonneg_left hz.2 (by decide : (0:Int) ≤ 270)),
      Int.sub_le_sub
        (Int.add_le_add (Int.neg_le_neg (Int.mul_le_mul_of_nonneg_left hx.1 (by decide : (0:Int) ≤ 162)))
          (Int.mul_le_mul_of_nonneg_left hy.2 (by decide : (0:Int) ≤ 949)))
        (Int.mul_le_mul_of_nonneg_left hz.1 (by decide : (0:Int) ≤ 270))⟩

/-- A projected coordinate is the ratio u/d in fixed screen units.
    An interval with rational endpoints can use an integer common scale.
    Fit the corner projections at a fixed pose, then combine adjacent corners
    along each axis. A clipped or behind-camera endpoint violates the premise. -/
def within (lo hi u d : Int) : Prop :=
  0 < d ∧ lo * d ≤ u ∧ u ≤ hi * d

theorem between {lo hi u v d e a b : Int}
    (p : within lo hi u d) (q : within lo hi v e)
    (ha : 0 ≤ a) (hb : 0 ≤ b) (nz : 0 < a ∨ 0 < b) :
    within lo hi (a*u+b*v) (a*d+b*e) := by
  refine ⟨?_, ?_, ?_⟩
  · rcases nz with left | right
    · exact Int.add_pos_of_pos_of_nonneg (Int.mul_pos left p.1)
        (Int.mul_nonneg hb (Int.le_of_lt q.1))
    · exact Int.add_pos_of_nonneg_of_pos (Int.mul_nonneg ha (Int.le_of_lt p.1))
        (Int.mul_pos right q.1)
  · rw [Int.mul_add, Int.mul_left_comm lo a, Int.mul_left_comm lo b]
    exact Int.add_le_add (Int.mul_le_mul_of_nonneg_left p.2.1 ha)
      (Int.mul_le_mul_of_nonneg_left q.2.1 hb)
  · rw [Int.mul_add, Int.mul_left_comm hi a, Int.mul_left_comm hi b]
    exact Int.add_le_add (Int.mul_le_mul_of_nonneg_left p.2.2 ha)
      (Int.mul_le_mul_of_nonneg_left q.2.2 hb)

/-- Splendida certificate states are the heap indices of a complete binary tree.
    Each of three binary choices supplies one sign of a world-cube corner. -/
def endpoint (i stride : Nat) : Int := if i / stride % 2 = 0 then -1000 else 1000

def gate (focal : Int) (i : Nat) : Outcome Nat :=
  if i = 0 ∨ i > 15 then .error
  else if i < 8 then .both (2*i) (2*i+1)
  else if 0 < denom focal (endpoint i 4) (endpoint i 2) (endpoint i 1)
    then .stop else .error

def cert : List Nat := [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15]

theorem corners : check (gate 5000) 1 cert = true := by decide +kernel

theorem coverage (i : Nat) : i ∈ cert ↔ Reach (Edge (gate 5000)) 1 i :=
  exactReach corners (by decide +kernel) i

theorem missingCorner : check (gate 5000) 1 cert.dropLast = false := by decide +kernel

/-- At the all-positive corner, the denominator would be zero. -/
theorem tooClose : check (gate 1617) 1 cert = false := by decide +kernel

#print axioms tdivBound
#print axioms axisBound
#print axioms framed
#print axioms fieldBound
#print axioms fieldCentered
#print axioms nudged
#print axioms aperture
#print axioms fieldAperture
#print axioms fieldBins
#print axioms between
#print axioms corners
#print axioms coverage
#print axioms missingCorner
#print axioms tooClose
end Lattice.Volume
