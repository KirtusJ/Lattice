/- A non-vacuity witness for the group hypotheses. B1 uses A1. A2 now
   uses B1. Either linear order temporarily references a future key. -/
import Reconcile

namespace Lattice.History.Cycle

private def a1 : Snapshot := ⟨.seed, [], "first"⟩
private def a2 : Snapshot := ⟨.catalyst, [⟨"B",1⟩], "revised"⟩
private def b1 : Snapshot := ⟨.active, [⟨"A",1⟩], "field"⟩

private def original : Store where
  history r :=
    if r = ⟨"A",1⟩ then some a1 else
    if r = ⟨"A",2⟩ then some a2 else
    if r = ⟨"B",1⟩ then some b1 else none
  heads k :=
    if k = "A" then some ⟨2, true⟩ else if k = "B" then some ⟨1, true⟩ else none
  locks _ := none

private def plan : Plan where
  members := ["A", "B"]
  current k := ⟨if k = "A" then 2 else 1, true⟩
  source k := if k = "A" then a2 else b1
  freshVersion k := if k = "A" then 3 else 2

private theorem closed : Complete original := by
  intro key r h e inList
  simp only [original] at h
  split at h
  · cases h
    simp [a1] at inList
  split at h
  · cases h
    simp [a2] at inList
    subst e
    exact ⟨b1, rfl⟩
  split at h
  · cases h
    simp [b1] at inList
    subst e
    exact ⟨a1, rfl⟩
  contradiction

private theorem ready : plan.Ready original := by
  constructor
  · decide +kernel
  · exact ⟨"B", by decide +kernel, ⟨"A",1⟩, by decide +kernel, by decide +kernel⟩
  · intro k h
    simp [plan] at h
    rcases h with rfl | rfl <;> exact ⟨rfl, rfl⟩
  · intro k h
    simp [plan] at h
    rcases h with rfl | rfl <;> rfl
  · intro k h e hp
    simp [plan] at h
    rcases h with rfl | rfl
    · simp [plan, a2] at hp
      subst e
      exact ⟨rfl, rfl, b1, rfl⟩
    · simp [plan, b1] at hp
      subst e
      exact ⟨rfl, rfl, a2, rfl⟩

theorem atomicBoundary :
    ¬ Complete (plan.run original ["A"]) ∧
    ¬ Complete (plan.run original ["B"]) ∧
    Complete (plan.run original ["A", "B"]) := by
  refine ⟨?_, ?_, Plan.completeAfter ready closed⟩
  · intro valid
    obtain ⟨r, h⟩ := valid ⟨"A",3⟩ (plan.successor "A") rfl ⟨"B",2⟩ (by decide +kernel)
    change none = some r at h
    contradiction
  · intro valid
    obtain ⟨r, h⟩ := valid ⟨"B",2⟩ (plan.successor "B") rfl ⟨"A",3⟩ (by decide +kernel)
    change none = some r at h
    contradiction

#print axioms atomicBoundary
end Lattice.History.Cycle
