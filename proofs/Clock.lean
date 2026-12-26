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

#print axioms untimed
#print axioms inclusive
#print axioms localStable
#print axioms stable
#print axioms linkStable
#print axioms endpointsAlone

end Lattice.Clock
