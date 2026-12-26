/- Lattice · planning every member's version before publishing the first.
   No topological order or acyclicity assumption. -/
import History

namespace Lattice.History

structure Plan where
  members : List String
  current : String → Focus
  source : String → Snapshot
  freshVersion : String → Nat

namespace Plan

def future (p : Plan) (k : String) : Ref := ⟨k, p.freshVersion k⟩

def nextVersion (p : Plan) (k : String) : Nat :=
  if k ∈ p.members then p.freshVersion k else (p.current k).version

def retarget (p : Plan) (e : Ref) : Ref := ⟨e.id, p.nextVersion e.id⟩

def successor (p : Plan) (k : String) : Snapshot :=
  { p.source k with pins := (p.source k).pins.map p.retarget }

def issue (p : Plan) (k : String) : Edit :=
  .publish (p.future k) (p.successor k) (p.current k).chosen

def run (p : Plan) (s : Store) (order : List String) : Store :=
  (order.map p.issue).foldl edit s

/-- Ordinary role-preserving commit, conditional on an accepted group request.
    The total lookup functions are required to agree with the pre-state only
    at participating identifiers and dependencies. The group can contain
    members with no links. A member needs canon only if it is cited. -/
structure Ready (p : Plan) (s : Store) : Prop where
  unique : p.members.Nodup
  existsDrift : ∃ k ∈ p.members, ∃ e ∈ (p.source k).pins, e.version ≠ (p.current e.id).version
  origin : ∀ k ∈ p.members,
    s.heads k = some (p.current k) ∧
    s.history ⟨k, (p.current k).version⟩ = some (p.source k)
  fresh : ∀ k ∈ p.members, s.history (p.future k) = none
  dependencies : ∀ k ∈ p.members, ∀ e ∈ (p.source k).pins,
    s.heads e.id = some (p.current e.id) ∧
    (p.current e.id).chosen = true ∧
    ∃ r, s.history ⟨e.id, (p.current e.id).version⟩ = some r

variable {p : Plan} {s : Store} {order : List String}

private theorem outside (p : Plan) (s : Store) (order : List String) (k : String)
    (absent : k ∉ order) :
    (p.run s order).heads k = s.heads k ∧
    ∀ v, (p.run s order).history ⟨k, v⟩ = s.history ⟨k, v⟩ := by
  induction order generalizing s with
  | nil => exact ⟨rfl, fun _ => rfl⟩
  | cons i rest ih =>
    have ne : k ≠ i := fun h => absent (List.mem_cons.mpr (.inl h))
    have old := ih (edit s (p.issue i)) (fun h => absent (List.mem_cons.mpr (.inr h)))
    change (p.run (edit s (p.issue i)) rest).heads k = _ ∧
      ∀ v, (p.run (edit s (p.issue i)) rest).history ⟨k,v⟩ = _
    rw [old.1]
    constructor
    · simp only [issue, edit]
      split <;> simp [set, future, ne]
    · intro v
      rw [old.2]
      simp only [issue, edit]
      split <;> simp [set, future, ne]

private theorem written (unique : order.Nodup)
    (fresh : ∀ i ∈ order, s.history (p.future i) = none)
    (k : String) (included : k ∈ order) :
    (p.run s order).heads k = some ⟨p.freshVersion k, (p.current k).chosen⟩ ∧
    (p.run s order).history (p.future k) = some (p.successor k) := by
  induction order generalizing s with
  | nil => contradiction
  | cons i rest ih =>
    have vacant := fresh i List.mem_cons_self
    have nd := List.nodup_cons.mp unique
    change (p.run (edit s (p.issue i)) rest).heads k = _ ∧
      (p.run (edit s (p.issue i)) rest).history (p.future k) = _
    rcases List.mem_cons.mp included with eq | tail
    · subst k
      have old := outside p (edit s (p.issue i)) rest i nd.1
      rw [old.1, show p.future i = ⟨i, p.freshVersion i⟩ from rfl, old.2]
      simp [issue, edit, vacant, set, future] at *
    · apply ih nd.2 _ tail
      intro j hj
      have ne : j ≠ i := fun h => nd.1 (h ▸ hj)
      have still := fresh j (List.mem_cons_of_mem i hj)
      simp only [issue, edit, vacant]
      simp [set, future, ne] at still ⊢
      exact still

/-- No record other than an allocated member key is added. -/
private theorem onlyNew (p : Plan) (s : Store) (order : List String)
    (k : Ref) (avoid : ∀ i ∈ order, k ≠ p.future i) :
    (p.run s order).history k = s.history k := by
  induction order generalizing s with
  | nil => rfl
  | cons i rest ih =>
    have ne := avoid i List.mem_cons_self
    change (p.run (edit s (p.issue i)) rest).history k = _
    rw [ih _ (fun j hj => avoid j (List.mem_cons_of_mem i hj))]
    simp only [issue, edit]
    split <;> simp [set, ne]

/-- An accepted commit writes exactly the new member key at each selected
    head. The body's role and opaque evidence are preserved. -/
theorem result (ready : p.Ready s) (k : String) (member : k ∈ p.members) :
    let t := p.run s p.members
    t.heads k = some ⟨p.freshVersion k, (p.current k).chosen⟩ ∧
    t.history (p.future k) = some (p.successor k) ∧
    (p.successor k).role = (p.source k).role ∧
    (p.successor k).evidence = (p.source k).evidence := by
  have posted := written ready.unique ready.fresh k member
  exact ⟨posted.1, posted.2, rfl, rfl⟩

/-- Every link in a written snapshot ends at an existing chosen head.
    This includes internal cycles, self-edges and external references. -/
theorem targetsChosen (ready : p.Ready s) (k : String) (member : k ∈ p.members)
    (e : Ref) (pin : e ∈ (p.successor k).pins) :
    let t := p.run s p.members
    t.heads e.id = some ⟨e.version, true⟩ ∧ ∃ r, t.history e = some r := by
  obtain ⟨old, prior, rfl⟩ := List.mem_map.mp pin
  obtain ⟨head, chosen, record, stored⟩ := ready.dependencies k member old prior
  by_cases inside : old.id ∈ p.members
  · have out := result ready _ inside
    refine ⟨?_, p.successor old.id, ?_⟩
    · simpa only [retarget, nextVersion, if_pos inside, chosen] using out.1
    · simpa only [retarget, nextVersion, if_pos inside, future] using out.2.1
  · have out := outside p s p.members old.id inside
    refine ⟨?_, record, ?_⟩
    · have focus : p.current old.id = ⟨(p.current old.id).version, true⟩ := by
        rw [← chosen]
      simp only [retarget, nextVersion, if_neg inside, out.1, head]
      exact congrArg some focus
    · simpa only [retarget, nextVersion, if_neg inside, out.2] using stored

theorem oldEvidence (p : Plan) (s : Store) : Extends s (p.run s p.members) :=
  appendOnly s _

/-- Completeness is recovered at the atomic group boundary. Some intermediate
    prefixes of a cyclic group need not be complete. -/
theorem completeAfter (ready : p.Ready s) (closed : Complete s) :
    Complete (p.run s p.members) := by
  intro key r now pin link
  by_cases present : key.id ∈ p.members ∧ key = p.future key.id
  · obtain ⟨hi, goal⟩ := present
    have same := (result ready _ hi).2.1
    have equal : r = p.successor key.id := Option.some.inj (now.symm.trans
      ((congrArg (p.run s p.members).history goal).trans same))
    subst r
    exact (targetsChosen ready _ hi pin link).2
  · have avoid : ∀ i ∈ p.members, key ≠ p.future i := by
      intro i hi eq
      have idEq : key.id = i := congrArg Ref.id eq
      exact present ⟨idEq.symm ▸ hi, by rw [idEq, eq]⟩
    rw [onlyNew p s p.members key avoid] at now
    obtain ⟨v, old⟩ := closed key r now pin link
    exact ⟨v, (oldEvidence p s).records _ _ old⟩

/-- Any permutation of a fixed plan produces the same selected heads.
    Allocation and readings use the original group, never a partial one. -/
theorem headOrder (ready : p.Ready s) (order : List String)
    (perm : order.Perm p.members) (k : String) :
    (p.run s order).heads k = (p.run s p.members).heads k := by
  by_cases mem : k ∈ order
  · have fresh : ∀ i ∈ order, s.history (p.future i) = none :=
      fun i h => ready.fresh i (perm.mem_iff.mp h)
    have left := written (perm.nodup_iff.mpr ready.unique) fresh k mem
    exact left.1.trans (result ready k (perm.mem_iff.mp mem)).1.symm
  · have out : k ∉ p.members := fun h => mem (perm.mem_iff.mpr h)
    exact (outside p s _ _ mem).1.trans (outside p s _ _ out).1.symm

#print axioms completeAfter
#print axioms headOrder
#print axioms result
#print axioms targetsChosen
#print axioms oldEvidence
end Plan
end Lattice.History
