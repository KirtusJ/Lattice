/- Lattice world time is a discrete integer independent of authoring order.
   Input to this model is the result of parsing, with none for an untimed
   record. Warnings about invalid tags are a separate responsibility. -/
import Init

namespace Lattice.Clock

abbrev Window := Option (Int × Int)

def visible (w : Window) (t : Int) : Bool :=
  match w with
  | none => true
  | some (a,b) => decide (a ≤ t ∧ t ≤ b)

/-- These are the stops contributed by one record to a long sweep.
    hi is the greatest endpoint of the chosen world-time sweep. -/
def stops (hi : Int) (w : Window) : List Int :=
  match w with
  | none => []
  | some (a,b) => if b < hi then [a,b,b+1] else [a,b]

theorem untimed (t : Int) : visible none t = true := rfl

theorem inclusive {a b : Int} (ordered : a ≤ b) :
    visible (some (a,b)) a = true ∧ visible (some (a,b)) b = true ∧
    visible (some (a,b)) (b+1) = false := by
  have no : ¬ b+1 ≤ b :=
    fun h => Int.lt_irrefl b (Int.lt_of_add_one_le h)
  simp [visible, ordered, no]

/-- No listed transition in the half-open interval (u,v]. Order and
    multiplicity of the supplied stop list do not affect this condition. -/
def quiet (marks : List Int) (u v : Int) : Prop :=
  ∀ t ∈ marks, ¬ (u < t ∧ t ≤ v)

theorem localStable {w : Window} {u v hi : Int} (fwd : u ≤ v) (cap : v ≤ hi)
    (gap : quiet (stops hi w) u v) :
    visible w u = true ↔ visible w v = true := by
  cases w with
  | none => exact Iff.rfl
  | some win =>
    obtain ⟨a,b⟩ := win
    simp only [visible, decide_eq_true_eq]
    constructor
    · rintro ⟨start, last⟩
      refine ⟨Int.le_trans start fwd, Int.le_of_not_gt ?_⟩
      intro late
      have next : b+1 ∈ stops hi (some (a,b)) := by
        simp [stops, Int.lt_of_lt_of_le late cap]
      exact gap _ next ⟨Int.lt_add_one_of_le last, Int.add_one_le_of_lt late⟩
    · rintro ⟨start, last⟩
      refine ⟨Int.le_of_not_gt ?_, Int.le_trans fwd last⟩
      intro early
      have hit : a ∈ stops hi (some (a,b)) := by
        by_cases h : b < hi <;> simp [stops,h]
      exact gap _ hit ⟨early, start⟩

/-- Every record's visibility stays fixed in a gap between sweep stops. -/
theorem stable {all : List Window} {w : Window} (member : w ∈ all)
    {u v hi : Int} (fwd : u ≤ v) (cap : v ≤ hi)
    (gap : quiet (all.flatMap (stops hi)) u v) :
    visible w u = true ↔ visible w v = true :=
  localStable fwd cap fun k hk => gap k (List.mem_flatMap.mpr ⟨w,member,hk⟩)

/-- A link between two fixed selected records appears exactly when both do. -/
theorem linkStable {all : List Window} {src dst : Window}
    (source : src ∈ all) (target : dst ∈ all)
    {u v hi : Int} (fwd : u ≤ v) (cap : v ≤ hi)
    (gap : quiet (all.flatMap (stops hi)) u v) :
    (visible src u && visible dst u) = true ↔
    (visible src v && visible dst v) = true := by
  simp only [Bool.and_eq_true]
  exact and_congr (stable source fwd cap gap) (stable target fwd cap gap)

/-- Keeping just start/end misses the exit immediately after an inclusive end. -/
theorem endpointsAlone :
    quiet [0,1,5,1000] 5 6 ∧
    visible (some (1,5)) 5 ≠ visible (some (1,5)) 6 ∧
    6 ∈ stops 1000 (some (1,5)) := by
  refine ⟨?_, by decide +kernel, by decide +kernel⟩
  intro t mem
  simp only [List.mem_cons, List.not_mem_nil, or_false] at mem
  rcases mem with rfl | rfl | rfl | rfl <;> decide +kernel

/-- Cache keys count inclusive entrance and first-absent marks at or before t.
    The proof needs coverage, but neither distinctness nor any particular
    ordering of the marks. Searching a sorted, unique list is one realization. -/
def epoch : List Int → Int → Nat
  | [], _ => 0
  | t :: rest, x => if t ≤ x then epoch rest x + 1 else epoch rest x

theorem epochMono {u v : Int} (fwd : u ≤ v) (marks : List Int) :
    epoch marks u ≤ epoch marks v := by
  induction marks with
  | nil => exact Nat.le_refl 0
  | cons t rest ih =>
    by_cases hit : t ≤ u
    · simp only [epoch, if_pos hit, if_pos (Int.le_trans hit fwd)]
      exact Nat.succ_le_succ ih
    · by_cases seen : t ≤ v
      · simp only [epoch, if_neg hit, if_pos seen]
        exact Nat.le_trans ih (Nat.le_succ _)
      · simp only [epoch, if_neg hit, if_neg seen]
        exact ih

theorem epochQuiet {u v : Int} (fwd : u ≤ v) {marks : List Int}
    (same : epoch marks u = epoch marks v) : quiet marks u v := by
  induction marks with
  | nil => intro t mem; exact False.elim (List.not_mem_nil mem)
  | cons t rest ih =>
    by_cases hit : t ≤ u
    · simp only [epoch, if_pos hit, if_pos (Int.le_trans hit fwd)] at same
      intro k mem pos
      rcases List.mem_cons.mp mem with eq | tail
      · exact Int.lt_irrefl u (Int.lt_of_lt_of_le (eq ▸ pos.1) hit)
      · exact ih (Nat.succ.inj same) k tail pos
    · by_cases seen : t ≤ v
      · simp only [epoch, if_neg hit, if_pos seen] at same
        exact False.elim (Nat.not_succ_le_self _ (same ▸ epochMono fwd rest))
      · simp only [epoch, if_neg hit, if_neg seen] at same
        intro k mem pos
        rcases List.mem_cons.mp mem with eq | tail
        · exact seen (eq ▸ pos.2)
        · exact ih same k tail pos

def covers (marks : List Int) (w : Window) : Prop :=
  match w with
  | none => True
  | some (a,b) => a ∈ marks ∧ b+1 ∈ marks

/-- Includes custom seeks on either side of the last authored tick. -/
theorem epochStable {w : Window} {marks : List Int} (ok : covers marks w)
    {u v : Int} (fwd : u ≤ v) (same : epoch marks u = epoch marks v) :
    visible w u = true ↔ visible w v = true := by
  have gap := epochQuiet fwd same
  cases w with
  | none => exact Iff.rfl
  | some win =>
    obtain ⟨a,b⟩ := win
    simp only [covers] at ok
    simp only [visible, decide_eq_true_eq]
    constructor
    · rintro ⟨start, last⟩
      refine ⟨Int.le_trans start fwd, Int.le_of_not_gt ?_⟩
      intro late
      exact gap _ ok.2 ⟨Int.lt_add_one_of_le last, Int.add_one_le_of_lt late⟩
    · rintro ⟨start, last⟩
      refine ⟨Int.le_of_not_gt ?_, Int.le_trans fwd last⟩
      intro early
      exact gap _ ok.1 ⟨early, start⟩

theorem epochLinkStable {src dst : Window} {marks : List Int}
    (source : covers marks src) (target : covers marks dst)
    {u v : Int} (same : epoch marks u = epoch marks v) :
    (visible src u && visible dst u) = true ↔
    (visible src v && visible dst v) = true := by
  simp only [Bool.and_eq_true]
  rcases Int.le_total u v with fwd | back
  · exact and_congr (epochStable source fwd same) (epochStable target fwd same)
  · exact (and_congr (epochStable source back same.symm) (epochStable target back same.symm)).symm

#print axioms epochMono
#print axioms epochQuiet
#print axioms epochStable
#print axioms epochLinkStable

#print axioms untimed
#print axioms inclusive
#print axioms localStable
#print axioms stable
#print axioms linkStable
#print axioms endpointsAlone

end Lattice.Clock
