/- Arithmetic model for balanced chunks, median recursion and page limits.
   n counts inputs, k counts requested groups. These statements assume the
   caller supplies these counts and uses half-open consecutive chunks. -/
import Init

namespace Lattice.RegionBounds

def cut (n k i : Nat) := i * n / k

private theorem quotientMono {a b k : Nat} (le : a ≤ b) (pos : 0 < k) :
    a / k ≤ b / k :=
  (Nat.le_div_iff_mul_le pos).mpr (Nat.le_trans (Nat.div_mul_le_self a k) le)

/-- Each interval holds at least one input per requested group. -/
theorem strictCuts {n k i j : Nat} (pos : 0 < k) (enough : k ≤ n) (le : i ≤ j) :
    cut n k i + (j - i) ≤ cut n k j := by
  unfold cut
  rw [← Nat.add_mul_div_left _ _ pos]
  apply quotientMono _ pos
  calc
    _ ≤ i * n + (j - i) * n := by
      rw [Nat.mul_comm k]
      exact Nat.add_le_add_left (Nat.mul_le_mul_left _ enough) _
    _ = j * n := by rw [← Nat.add_mul, Nat.add_sub_of_le le]

def counted (n k : Nat) : Nat → Nat
  | 0 => 0
  | i + 1 => counted n k i + (cut n k (i + 1) - cut n k i)

/-- Summing the widths of consecutive chunks returns the entire input. -/
theorem conserveRows {n k : Nat} (pos : 0 < k) (enough : k ≤ n) :
    counted n k k = n := by
  have prefixCount (i : Nat) : counted n k i = cut n k i := by
    induction i with
    | zero => simp [cut, counted]
    | succ i ih =>
      have h := strictCuts pos enough (Nat.le_succ i)
      have mono := Nat.le_trans (Nat.le_add_right _ _) h
      rw [counted, ih, Nat.add_sub_of_le mono]
  rw [prefixCount, cut, Nat.mul_div_cancel_left _ pos]

/-- Both sides of a median split can still produce their assigned groups. -/
theorem spatialHalves {n k : Nat} (split : 2 ≤ k) (enough : k ≤ n) :
    0 < k/2 ∧ k/2 < k ∧ k/2 ≤ cut n k (k/2) ∧ k - k/2 ≤ n - cut n k (k/2) := by
  have pos : 0 < k := Nat.lt_of_lt_of_le (by decide +kernel : 0 < 2) split
  have left := strictCuts pos enough (Nat.zero_le (k/2))
  have right := strictCuts pos enough (Nat.div_le_self k 2)
  have first : cut n k 0 = 0 := by simp [cut]
  have last : cut n k k = n := Nat.mul_div_cancel_left _ pos
  rw [first, Nat.zero_add, Nat.sub_zero] at left
  rw [last] at right
  exact ⟨(Nat.le_div_iff_mul_le (by decide +kernel : 0 < 2)).mpr (show 1 * 2 ≤ k from split), Nat.div_lt_self pos (by decide +kernel),
         left, Nat.le_sub_of_add_le' right⟩

def pages (n : Nat) := max 2 ((n + 15) / 16)

/-- At least nine siblings are required to enter the paging loop. Each
    pass shrinks the sibling list and every page holds at most 16 entries. -/
theorem pageBound {n : Nat} (overflow : 8 < n) (i : Nat) :
    2 ≤ pages n ∧ pages n < n ∧
    cut n (pages n) (i+1) - cut n (pages n) i ≤ 16 := by
  have size : 2 < n := Nat.lt_trans (by decide +kernel : 2 < 8) overflow
  have shrink : (n + 15)/16 < n := by
    apply (Nat.div_lt_iff_lt_mul (by decide +kernel : 0 < 16)).mpr
    have lower := Nat.mul_le_mul_right 15 (Nat.le_of_lt size)
    have more : 15 < n * 15 := Nat.lt_of_lt_of_le (by decide +kernel : 15 < 2 * 15) lower
    rw [Nat.add_comm n 15, Nat.mul_succ n 15]
    exact Nat.add_lt_add_right more n
  have width : n ≤ 16 * pages n := by
    have remain : (n + 15) % 16 ≤ 15 := Nat.le_of_lt_succ (Nat.mod_lt _ (by decide +kernel))
    have bound := Nat.mul_le_mul_left 16 (Nat.le_max_right 2 ((n+15)/16))
    apply Nat.le_of_add_le_add_right (b := 15)
    calc
      n + 15 = _ := (Nat.div_add_mod (n+15) 16).symm
      _ ≤ _ := Nat.add_le_add bound remain
  have pos : 0 < pages n := Nat.lt_of_lt_of_le (by decide +kernel : 0 < 2) (Nat.le_max_left _ _)
  have h : cut n (pages n) (i+1) ≤ cut n (pages n) i + 16 := by
    unfold cut
    rw [Nat.succ_mul, ← Nat.add_mul_div_left _ _ pos, Nat.mul_comm (pages n)]
    exact quotientMono (Nat.add_le_add_left width _) pos
  exact ⟨Nat.le_max_left _ _, Nat.max_lt.mpr ⟨size, shrink⟩, Nat.sub_le_iff_le_add'.mpr h⟩

/-- With at most eight authored outlines and up to four priority records,
    splitting excess direct records fits all available slots. -/
theorem directFanout {direct free keep : Nat} (slots : 8 ≤ free ∧ free ≤ 16)
    (excess : free < direct) (priority : keep ≤ 4) :
    let k := min (free - keep) (pages (direct - keep))
    2 ≤ k ∧ k ≤ direct - keep ∧ keep + k ≤ free := by
  have room : 2 + keep ≤ free :=
    Nat.le_trans (Nat.add_le_add_left priority 2)
      (Nat.le_trans (by decide +kernel : 2 + 4 ≤ 8) slots.1)
  have cap := Nat.min_le_left (free-keep) (pages (direct-keep))
  have fits := Nat.le_trans (Nat.le_add_left keep 2) room
  exact ⟨Nat.le_min.mpr ⟨Nat.le_sub_of_add_le room, Nat.le_max_left _ _⟩,
         Nat.le_trans cap (Nat.sub_le_sub_right (Nat.le_of_lt excess) keep),
         Nat.le_trans (Nat.add_le_add_left cap keep) (Nat.le_of_eq (Nat.add_sub_of_le fits))⟩

#print axioms strictCuts
#print axioms conserveRows
#print axioms spatialHalves
#print axioms pageBound
#print axioms directFanout

end Lattice.RegionBounds
