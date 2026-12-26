/- Ordinary authoring differs from importing a closed graph or committing
   a planned group. A lock may follow any single accepted operation. -/
import History
namespace Lattice.History

def Resolved (s : Store) (key : Ref) (r : Snapshot) : Prop :=
  ∀ p ∈ r.pins, p = key ∨ ∃ old, s.history p = some old

/-- Exact precondition for preserving closure on one fresh single write. -/
theorem immediatelyClosed {s : Store} (old : Complete s)
    {key : Ref} (vacant : s.history key = none) (r : Snapshot) (chosen : Bool) :
    Complete (edit s (.publish key r chosen)) ↔ Resolved s key r := by
  let t := edit s (.publish key r chosen)
  have inserted : t.history key = some r := by simp [t, edit, vacant, set]
  have untouched : ∀ q, q ≠ key → t.history q = s.history q := by
    intro q ne
    simp [t, edit, vacant, set, ne]
  change Complete t ↔ _
  constructor
  · intro valid p pin
    by_cases eq : p = key
    · exact Or.inl eq
    · obtain ⟨w, h⟩ := valid key r inserted p pin
      exact Or.inr ⟨w, (untouched p eq).symm.trans h⟩
  · intro allowed q v h p pin
    have keep : ∀ w, s.history p = some w → ∃ u, t.history p = some u := by
      intro w earlier
      by_cases eq : p = key
      · exact ⟨r, eq.symm ▸ inserted⟩
      · exact ⟨w, (untouched p eq).trans earlier⟩
    by_cases eq : q = key
    · subst q
      have vr := Option.some.inj (h.symm.trans inserted)
      subst v
      rcases allowed p pin with same | ⟨w, was⟩
      · exact ⟨r, same.symm ▸ inserted⟩
      · exact keep w was
    · obtain ⟨w, was⟩ := old q v ((untouched q eq).symm.trans h) p pin
      exact keep w was

/-- Even when a later operation will supply the missing key, it cannot
    establish that an earlier single-write boundary was closed. -/
theorem unresolvedAtBoundary {s : Store} (old : Complete s)
    {key : Ref} (vacant : s.history key = none) (r : Snapshot) (chosen : Bool)
    (p : Ref) (pin : p ∈ r.pins) (other : p ≠ key) (missing : s.history p = none) :
    ¬ Complete (edit s (.publish key r chosen)) := by
  intro valid
  obtain ⟨v, h⟩ := ((immediatelyClosed old vacant r chosen).mp valid p pin).resolve_left other
  rw [missing] at h
  contradiction

#print axioms immediatelyClosed
#print axioms unresolvedAtBoundary
end Lattice.History
