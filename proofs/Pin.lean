/- Lattice · the one-link projection. Natural numbers are exact, version zero
   included. Concrete documents admit strictly positive versions only.
   Every finite execution and every role is quantified, not just test fixtures. -/
import Splendida.Invariant

namespace Lattice
open Splendida.Invariant

inductive Role where
  | seed | active | catalyst
  deriving DecidableEq, Repr

structure Pin where
  role : Role
  pin : Nat
  head : Nat
  chosen : Bool

/-- The numeric convention of Canary lattice_pins. Canon is a separate bit. -/
def drift (p : Pin) : Nat :=
  if p.pin = p.head then 0 else if p.role = .catalyst then 2 else 1

def warning (p : Pin) : Bool := decide (drift p ≠ 0) || !p.chosen

theorem driftIff (p : Pin) :
    drift p ≠ 0 ↔ p.pin < p.head ∨ p.head < p.pin := by
  unfold drift
  rw [← Nat.ne_iff_lt_or_gt]
  split
  · simp_all
  · split <;> simp_all

theorem catalystIff (p : Pin) :
    drift p = 2 ↔ p.pin ≠ p.head ∧ p.role = .catalyst := by
  unfold drift
  split <;> simp_all

theorem warningIff (p : Pin) :
    warning p = true ↔ p.pin ≠ p.head ∨ p.chosen = false := by
  simp only [warning, Bool.or_eq_true, decide_eq_true_eq, Bool.not_eq_true', driftIff, ← Nat.ne_iff_lt_or_gt]

/-- Select includes a rollback or dependency edit. Denied repairs stutter.
    The rule models a single chosen target, with a fresh successor for self-pins. -/
inductive Event where
  | select (v : Nat)
  | canon (b : Bool)
  | repair (selfVersion : Option Nat)

def canRepair (p : Pin) : Bool := p.chosen && decide (p.pin ≠ p.head)

def evolve (p : Pin) : Event → Pin
  | .select v => { p with head := v }
  | .canon b => { p with chosen := b }
  | .repair next =>
    if canRepair p then
      let target := next.getD p.head
      { p with pin := target, head := target }
    else p

theorem repairSpec (p : Pin) (next : Option Nat) :
    (canRepair p = true ↔ p.chosen = true ∧ p.pin ≠ p.head) ∧
    (canRepair p = false → evolve p (.repair next) = p) ∧
    (canRepair p = true →
      let q := evolve p (.repair next)
      q.role = p.role ∧ q.pin = next.getD p.head ∧ q.head = q.pin ∧ warning q = false) := by
  refine ⟨by simp [canRepair], fun h => by simp [evolve, h], ?_⟩
  intro h
  have chosen : p.chosen = true := (Bool.and_eq_true_iff.mp h).1
  simp [evolve, h, warning, drift, chosen]

/-- No event makes an editorial decision to change role. -/
theorem roleHistory (p : Pin) (events : List Event) :
    (events.foldl evolve p).role = p.role := by
  induction events generalizing p with
  | nil => rfl
  | cons e rest ih =>
    rw [List.foldl_cons, ih]
    cases e <;> simp only [evolve]
    split <;> rfl

/- The two flags are orthogonal. A changing step flips just one.
   Non-changes need no edge. -/
inductive Status where
  | clean | stale | openMatch | openStale
  deriving DecidableEq, Repr

open Status

def code (mismatch missing : Bool) : Status :=
  match mismatch, missing with
  | false, false => clean
  | true, false => stale
  | false, true => openMatch
  | true, true => openStale

def project (p : Pin) := code (decide (p.pin ≠ p.head)) (!p.chosen)

def step : Status → Outcome Status
  | clean => .both stale openMatch
  | stale => .both clean openStale
  | openMatch => .both openStale clean
  | openStale => .both openMatch stale

def certificate := [clean, stale, openMatch, openStale]

theorem accepted : check step clean certificate = true := by decide +kernel

theorem exactStates (s : Status) : s ∈ certificate ↔ Reach (Edge step) clean s :=
  exactReach accepted (by decide +kernel) s

-- Dropping the unsettled mismatch state loses two required transitions.
example : check step clean [clean, stale, openMatch] = false := by decide +kernel

def Adjacent (x y : Status) : Prop := x = y ∨ Edge step x y

private theorem switchPin (a b c : Bool) : Adjacent (code a c) (code b c) := by
  cases a <;> cases b <;> cases c <;> simp [Adjacent, code, Edge, step, targets]

private theorem switchCanon (a b c : Bool) : Adjacent (code a b) (code a c) := by
  cases a <;> cases b <;> cases c <;> simp [Adjacent, code, Edge, step, targets]

theorem simulation (p : Pin) (e : Event) :
    Adjacent (project p) (project (evolve p e)) := by
  cases e with
  | select => exact switchPin ..
  | canon => exact switchCanon ..
  | repair next =>
    simp only [evolve]
    split
    · exact switchPin ..
    · exact Or.inl rfl

theorem allHistories (p : Pin) (events : List Event)
    (start : Reach (Edge step) clean (project p)) :
    Reach (Edge step) clean (project (events.foldl evolve p)) := by
  induction events generalizing p with
  | nil => exact start
  | cons e rest ih =>
    apply ih
    rcases simulation p e with same | move
    · exact same ▸ start
    · exact .advance start move

theorem closure (p : Pin) (events : List Event) :
    project (events.foldl evolve p) ∈ certificate ∧
    step (project (events.foldl evolve p)) ≠ .error := by
  have initial : project p ∈ certificate := by
    cases project p <;> decide +kernel
  exact sound accepted (allHistories p events ((exactStates _).mp initial))

#print axioms driftIff
#print axioms catalystIff
#print axioms warningIff
#print axioms repairSpec
#print axioms roleHistory
#print axioms accepted
#print axioms exactStates
#print axioms simulation
#print axioms closure
end Lattice
