/- Coordinates and characteristic radii on a common integer grid.
   Refocusing and changing the length unit preserve geometric ratios.
   Does not model projection, orbital motion, trigonometry or rounding. -/
import Splendida.Invariant

namespace Lattice.Atlas

structure Point where
  x : Int
  y : Int
  z : Int

def shift (o a : Point) : Point := ⟨a.x - o.x, a.y - o.y, a.z - o.z⟩
def scale (k : Int) (a : Point) : Point := ⟨k * a.x, k * a.y, k * a.z⟩
def sq (x : Int) := x * x
def d2 (a b : Point) := sq (a.x - b.x) + sq (a.y - b.y) + sq (a.z - b.z)

private theorem cancel (x y o : Int) : x - o - (y - o) = x - y := by omega

theorem translation (a b o : Point) : d2 (shift o a) (shift o b) = d2 a b := by
  simp only [d2, shift, cancel]

private theorem squareProduct (k a : Int) : sq (k * a) = sq k * sq a := by
  unfold sq
  rw [Int.mul_assoc, Int.mul_left_comm a k, ← Int.mul_assoc]

theorem uniformScale (k : Int) (a b : Point) :
    d2 (scale k a) (scale k b) = sq k * d2 a b := by
  simp only [d2, scale, ← Int.mul_sub, squareProduct, Int.mul_add]

theorem scaleOrder {k : Int} (pos : 0 < k) (a b c d : Point) :
    d2 (scale k a) (scale k b) ≤ d2 (scale k c) (scale k d) ↔
    d2 a b ≤ d2 c d := by
  rw [uniformScale, uniformScale]
  have hk : 0 < sq k := Int.mul_pos pos pos
  exact ⟨fun h => Int.le_of_mul_le_mul_left h hk,
         fun h => Int.mul_le_mul_of_nonneg_left h (Int.le_of_lt hk)⟩

structure Lens where
  a : Point
  b : Point
  r : Int

/-- One jump changes the origin and applies one scale to all lengths. -/
def Jump (u v : Lens) : Prop := ∃ (o : Point) (k : Int), 0 < k ∧
  v = ⟨scale k (shift o u.a), scale k (shift o u.b), k * u.r⟩

/-- Across any finite path, the squared separation measured in units
    of the reference radius is preserved. No division is needed. -/
theorem pathRatio {u v : Lens} (pos : 0 < u.r)
    (walk : Splendida.Invariant.Reach Jump u v) :
    0 < v.r ∧ d2 v.a v.b * sq u.r = d2 u.a u.b * sq v.r := by
  induction walk with
  | here => exact ⟨pos, rfl⟩
  | @advance x y _ step ih =>
    obtain ⟨o, k, hk, rfl⟩ := step
    constructor
    · exact Int.mul_pos hk ih.1
    · change d2 (scale k (shift o x.a)) (scale k (shift o x.b)) * sq u.r =
        d2 u.a u.b * sq (k * x.r)
      rw [uniformScale, translation, Int.mul_assoc, ih.2, squareProduct,
          Int.mul_left_comm (sq k) (d2 u.a u.b)]

def stretch (p : Point) : Point := ⟨2 * p.x, p.y, p.z⟩

/-- Doubling X alone can reverse a nearest-neighbor comparison. -/
theorem axisStretchWitness :
    let a : Point := ⟨0,0,0⟩
    let b : Point := ⟨2,0,0⟩
    let c : Point := ⟨0,3,0⟩
    d2 a b < d2 a c ∧ d2 (stretch a) (stretch c) < d2 (stretch a) (stretch b) := by
  decide +kernel

#print axioms translation
#print axioms uniformScale
#print axioms scaleOrder
#print axioms pathRatio
#print axioms axisStretchWitness

end Lattice.Atlas
