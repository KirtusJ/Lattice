/-
A selected frame contains visible revision IDs. A request belongs to an
opening and a frame. The model assumes a trusted decoder, the same
snapshot naming the same revision set, and a fresh ticket per intent.
It does not verify those assumptions, transport or canvas operations.
-/
import Splendida.Invariant

namespace Lattice.Frame
open Splendida.Invariant

abbrev Revision := Nat × Nat
abbrev Link := Revision × Revision

def localLinks (shown : List Revision) (links : List Link) : List Link :=
  links.filter fun e => decide (e.1 ∈ shown ∧ e.2 ∈ shown)

theorem endpoints {shown : List Revision} {links : List Link} {e : Link} :
    e ∈ localLinks shown links ↔ e ∈ links ∧ e.1 ∈ shown ∧ e.2 ∈ shown := by
  simp only [localLinks, List.mem_filter, decide_eq_true_eq]

theorem hidden {shown : List Revision} {links : List Link} {r : Revision}
    (closed : r ∉ shown) (other : Revision) :
    (r, other) ∉ localLinks shown links ∧ (other, r) ∉ localLinks shown links := by
  exact ⟨fun e => closed (endpoints.mp e).2.1, fun e => closed (endpoints.mp e).2.2⟩

/-- Counting local links inside children cannot reconstruct cross-frame links. -/
theorem cutWitness :
    let a : Revision := (0, 1)
    let b : Revision := (1, 1)
    localLinks [a] [(a, b)] ++ localLinks [b] [(a, b)] ≠ localLinks [a, b] [(a, b)] := by
  decide +kernel

structure Ticket where
  opening : Nat
  frame : Nat
  serial : Nat
  deriving DecidableEq

structure State where
  active : Ticket
  shown : List Revision
  detail : Option Revision

def safe (s : State) := ∀ r, s.detail = some r → r ∈ s.shown

def receive (s : State) (id : Ticket) (r : Revision) : State :=
  if id = s.active ∧ r ∈ s.shown then {s with detail := some r} else s

theorem stale (s : State) (id : Ticket) (r : Revision) (old : id ≠ s.active) :
    receive s id r = s := by
  simp [receive, old]

inductive Step : State → State → Prop where
  | replace (s : State) (t : Ticket) (visible : List Revision) :
      Step s ⟨t, visible, none⟩
  | reply (s : State) (id : Ticket) (r : Revision) : Step s (receive s id r)

theorem detailVisible {first current : State} (empty : first.detail = none)
    (path : Reach Step first current) : safe current := by
  induction path with
  | here => simp [safe, empty]
  | advance _ event pre =>
    cases event with
    | replace => simp [safe]
    | reply id r =>
      unfold receive
      split
      · rename_i guard
        simpa [safe] using guard.2
      · exact pre

/-- Matching only the frame and revision fails even if both still exist. -/
theorem sameFrameWitness :
    let now : State := ⟨⟨9, 1, 2⟩, [(7, 1)], none⟩
    let old : Ticket := ⟨8, 1, 1⟩
    (receive now old (7, 1)).detail ≠ (receive now now.active (7, 1)).detail := by
  decide +kernel

#print axioms endpoints
#print axioms hidden
#print axioms cutWitness
#print axioms stale
#print axioms detailVisible
#print axioms sameFrameWitness

end Lattice.Frame
