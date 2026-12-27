/- Orthographic length loss and a four-point obstruction. A vector denotes
   the displacement from one chosen centre. All components use the same
   integer grid, so a finite list of dyadic coordinates fits after rescaling.
   No claim here covers trigonometric or raster rounding. -/
import Std

namespace Lattice.Plane

structure Vec where
  x : Int
  y : Int
  z : Int

def dot (a b : Vec) : Int := a.x * b.x + a.y * b.y + a.z * b.z

def flat2 (a : Vec) : Int := a.x * a.x + a.y * a.y

private theorem nonnegative (n : Int) : 0 ≤ n * n := by
  cases Int.le_total 0 n with
  | inl h => exact Int.mul_nonneg h h
  | inr h => exact Int.mul_nonneg_of_nonpos_of_nonpos h h

/-- Squared loss in camera coordinates is the squared depth difference. -/
theorem projectedGap (a : Vec) : flat2 a ≤ dot a a ∧
    (flat2 a = dot a a ↔ a.z = 0) := by
  have hz := nonnegative a.z
  unfold dot flat2
  constructor
  · omega
  · constructor
    · intro h
      have h0 : a.z * a.z = 0 := by omega
      exact (Int.mul_eq_zero.mp h0).elim id id
    · intro h
      simp [h]

/-- Looking down the line erases the projected gap, even for separate centres. -/
theorem coincidence (a : Vec) : flat2 a = 0 ↔ a.x = 0 ∧ a.y = 0 := by
  unfold flat2
  constructor
  · intro h
    have hx := nonnegative a.x
    have hy := nonnegative a.y
    have x0 : a.x * a.x = 0 := by omega
    have y0 : a.y * a.y = 0 := by omega
    exact ⟨(Int.mul_eq_zero.mp x0).elim id id, (Int.mul_eq_zero.mp y0).elim id id⟩
  · rintro ⟨hx, hy⟩
    simp [hx, hy]

def cross (a b : Vec) : Vec :=
  ⟨a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x⟩

def gram (a b c : Vec) : Int :=
  dot a a * (dot b b * dot c c - dot b c * dot b c) -
  dot a b * (dot a b * dot c c - dot b c * dot a c) +
  dot a c * (dot a b * dot b c - dot b b * dot a c)

set_option maxHeartbeats 1500000 in
theorem gramSquare (a b c : Vec) :
    gram a b c = dot (cross a b) c * dot (cross a b) c := by
  simp only [gram, cross, dot, Int.mul_add, Int.add_mul, Int.sub_mul, Int.mul_sub,
    Int.mul_assoc, Int.mul_left_comm, Int.mul_comm]
  omega

def gap2 (a b : Vec) : Int :=
  (a.x - b.x) * (a.x - b.x) + (a.y - b.y) * (a.y - b.y) + (a.z - b.z) * (a.z - b.z)

private theorem polarization (a b : Vec) :
    dot a a + dot b b - gap2 a b = 2 * dot a b := by
  simp only [dot, gap2, Int.mul_sub, Int.sub_mul, Int.mul_comm]
  omega

/-- The six squared lengths on four centres, with the first translated
    to the origin. The second triple need not arise from a projection. -/
def sameLengths (a b c u v w : Vec) : Prop :=
  dot a a = dot u u ∧ dot b b = dot v v ∧ dot c c = dot w w ∧
  gap2 a b = gap2 u v ∧ gap2 b c = gap2 v w ∧ gap2 a c = gap2 u w

theorem sameGram (a b c u v w : Vec) (same : sameLengths a b c u v w) :
    gram a b c = gram u v w := by
  obtain ⟨a0, b0, c0, ab, bc, ac⟩ := same
  have preserve (s t p q : Vec) (hs : dot s s = dot p p)
      (ht : dot t t = dot q q) (h : gap2 s t = gap2 p q) : dot s t = dot p q := by
    have left := polarization s t
    have right := polarization p q
    omega
  unfold gram
  rw [a0, b0, c0, preserve a b u v a0 b0 ab, preserve b c v w b0 c0 bc,
      preserve a c u w a0 c0 ac]

/-- A nonzero scalar triple product precludes *every* planar realization
    on the common grid preserving all six lengths. -/
theorem noFlatFit (a b c u v w : Vec) (volume : dot (cross a b) c ≠ 0)
    (hu : u.z = 0) (hv : v.z = 0) (hw : w.z = 0) :
    ¬ sameLengths a b c u v w := by
  intro same
  have h := sameGram a b c u v w same
  have zero : dot (cross u v) w = 0 := by simp [dot, cross, hu, hv, hw]
  rw [gramSquare, gramSquare, zero, Int.zero_mul] at h
  exact (Int.mul_ne_zero volume volume) h

#print axioms projectedGap
#print axioms coincidence
#print axioms gramSquare
#print axioms sameGram
#print axioms noFlatFit

end Lattice.Plane
