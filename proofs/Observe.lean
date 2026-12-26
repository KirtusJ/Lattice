/- Kernel-facing codec for concrete observations. Columns and domain limits
   are also checked independently in the Rust receiver. -/
import Pin
namespace Lattice

def bit (b : Bool) := if b then 1 else 0

def roleIndex : Role → Nat
  | .seed => 0
  | .active => 1
  | .catalyst => 2

def reading (p : Pin) (version : Nat) : List Nat :=
  [roleIndex p.role, p.pin, p.head, bit p.chosen, drift p, bit (warning p), version]

/-- One transaction. All initial fixtures already have versions 1, 2, 3 of
    the dependency. Pre-existing self snapshots share one pin and role. -/
def expectation (selfLink r pin head chosen op : Nat) : List Nat :=
  let role := if r = 0 then Role.seed else if r = 1 then .active else .catalyst
  let p : Pin := ⟨role, pin, head, chosen == 1⟩
  let self := selfLink == 1
  let source := if self then head else 1
  let success := op != 6 || canRepair p
  let q := match op with
    | 4 => evolve p (.canon false)
    | 5 => evolve p (.canon true)
    | 6 => evolve p (.repair (if self then some 4 else none))
    | 7 => evolve p (.select 4)
    | 8 => p
    | v => evolve p (.select v)
  let next := if self then q.head else if op == 6 && success then 2 else 1
  [bit success] ++ reading p source ++ reading q next ++ reading p source

/-- Fixed mutation controls. A rollback is a mismatch. Missing canon and
    disagreement are distinct. Repairing a stale self-edge pins v4, not v3. -/
example : expectation 0 2 3 1 1 6 =
   [1, 2,3,1,1,2,1,1, 2,1,1,1,0,0,2, 2,3,1,1,2,1,1] := by decide +kernel
example : expectation 0 1 1 1 0 6 =
   [0, 1,1,1,0,0,1,1, 1,1,1,0,0,1,1, 1,1,1,0,0,1,1] := by decide +kernel
example : expectation 1 2 1 3 1 6 =
   [1, 2,1,3,1,2,1,3, 2,4,4,1,0,0,4, 2,1,3,1,2,1,3] := by decide +kernel

end Lattice
