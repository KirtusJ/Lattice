/- Lattice · append-only evidence and lock reads under arbitrary finite edits.
   A total function with optional values models each partial table. -/
import Pin
namespace Lattice.History

structure Ref where
  id : String
  version : Nat
  deriving DecidableEq

structure Snapshot where
  role : Role
  pins : List Ref
  evidence : String -- opaque, e.g. serialized remaining data

structure Focus where
  version : Nat
  chosen : Bool

abbrev Selection := String → Option Focus

structure Store where
  history : Ref → Option Snapshot
  heads : Selection
  locks : String → Option Selection

/-- Publish covers creates, revisions and repairs. Select covers canon edits
    and moving a head. A duplicate write is modeled as stuttering. -/
inductive Edit where
  | publish (key : Ref) (value : Snapshot) (chosen : Bool)
  | select (id : String) (focus : Focus)
  | seal (name : String)

def set {K A : Type} [DecidableEq K] (m : K → Option A) (k : K) (v : A) (i : K) :=
  if i = k then some v else m i

def edit (s : Store) : Edit → Store
  | .publish k r b =>
    if (s.history k).isSome then s
    else { s with history := set s.history k r, heads := set s.heads k.id ⟨k.version, b⟩ }
  | .select id h => { s with heads := set s.heads id h }
  | .seal n =>
    if (s.locks n).isSome then s
    else { s with locks := set s.locks n s.heads }

structure Extends (s t : Store) : Prop where
  records : ∀ k r, s.history k = some r → t.history k = some r
  seals : ∀ n h, s.locks n = some h → t.locks n = some h

private theorem setFresh {K A : Type} [DecidableEq K] (m : K → Option A) (k : K) (v : A)
    (fresh : ¬(m k).isSome = true) (x : K) (r : A) (old : m x = some r) :
    set m k v x = some r := by
  have ne : x ≠ k := by
    intro eq
    subst x
    simp [old] at fresh
  simp [set, ne, old]

private theorem oneEdit (s : Store) (e : Edit) : Extends s (edit s e) := by
  cases e with
  | select => exact ⟨fun _ _ h => h, fun _ _ h => h⟩
  | publish k r b =>
    simp only [edit]
    split
    · exact ⟨fun _ _ h => h, fun _ _ h => h⟩
    · exact ⟨setFresh s.history k r (by assumption), fun _ _ h => h⟩
  | «seal» n =>
    simp only [edit]
    split
    · exact ⟨fun _ _ h => h, fun _ _ h => h⟩
    · exact ⟨fun _ _ h => h, setFresh s.locks n s.heads (by assumption)⟩

theorem appendOnly (s : Store) (changes : List Edit) :
    Extends s (changes.foldl edit s) := by
  induction changes generalizing s with
  | nil => exact ⟨fun _ _ h => h, fun _ _ h => h⟩
  | cons e rest ih =>
    have a := oneEdit s e
    have b := ih (edit s e)
    exact ⟨fun k r h => b.records k r (a.records k r h),
           fun n m h => b.seals n m (a.seals n m h)⟩

theorem sealCaptures (s : Store) (n : String) (fresh : s.locks n = none)
    (later : List Edit) :
    (later.foldl edit (edit s (.seal n))).locks n = some s.heads := by
  apply (appendOnly _ _).seals
  simp [edit, fresh, set]

/-- Compute the one-link inspection result at a named lock. Missing records,
    absent pins and incomplete selections are not interpreted as alignment. -/
def inspect (s : Store) (n id : String) (i : Nat) : Option Pin := do
  let selection ← s.locks n
  let focus ← selection id
  let source ← s.history ⟨id, focus.version⟩
  let link ← source.pins[i]?
  let target ← selection link.id
  return ⟨source.role, link.version, target.version, target.chosen⟩

theorem inspectionStable (s : Store) (later : List Edit) (n id : String) (i : Nat)
    (p : Pin) (was : inspect s n id i = some p) :
    inspect (later.foldl edit s) n id i = some p := by
  have ext := appendOnly s later
  cases h : s.locks n with
  | none => simp [inspect, h] at was
  | some m =>
    cases f : m id with
    | none => simp [inspect, h, f] at was
    | some focus =>
      cases r : s.history ⟨id, focus.version⟩ with
      | none => simp [inspect, h, f, r] at was
      | some source =>
        simp [inspect, h, f, r] at was
        simpa [inspect, ext.seals n m h, f, ext.records _ source r] using was

/-- The exact evidence graph is separate from the graph of current heads.
    Closure is the no-dangling-pins obligation of document validation. -/
def Complete (s : Store) : Prop :=
  ∀ k r, s.history k = some r → ∀ p ∈ r.pins, ∃ v, s.history p = some v

inductive Path (s : Store) (start : Ref) : Ref → Prop where
  | here : Path s start start
  | follow {fromKey toKey : Ref} (r : Snapshot) :
      Path s start fromKey → s.history fromKey = some r →
      toKey ∈ r.pins → Path s start toKey

private theorem reflect {s t : Store} (ext : Extends s t) (closed : Complete s)
    {start finish : Ref} (existsStart : ∃ r, s.history start = some r)
    (path : Path t start finish) :
    Path s start finish ∧ ∃ r, s.history finish = some r := by
  induction path with
  | here => exact ⟨.here, existsStart⟩
  | @follow k p r _ now pin ih =>
    obtain ⟨earlier, v, h⟩ := ih
    have equal := Option.some.inj ((ext.records k v h).symm.trans now)
    subst v
    exact ⟨.follow r earlier h pin, closed k r h p pin⟩

theorem exactPaths (s : Store) (later : List Edit) (closed : Complete s)
    (start finish : Ref) (existsStart : ∃ r, s.history start = some r) :
    Path s start finish ↔ Path (later.foldl edit s) start finish := by
  have ext := appendOnly s later
  constructor
  · intro path
    induction path with
    | here => exact .here
    | follow r _ old pin ih => exact .follow r ih (ext.records _ _ old) pin
  · intro path
    exact (reflect ext closed existsStart path).1

#print axioms appendOnly
#print axioms sealCaptures
#print axioms inspectionStable
#print axioms exactPaths
end Lattice.History
