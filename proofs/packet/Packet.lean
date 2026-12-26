/- A vertex in Lattice is an exact (id, version). Relations forget ordering,
   multiplicity and content. A walk may repeat vertices, including its root. -/
namespace Lattice.Packet
variable {V : Type}
abbrev Edges (V : Type) := V → V → Prop

inductive Walk (e : Edges V) (r : V) : V → Nat → Prop where
  | here : Walk e r r 0
  | step {x y n} : Walk e r x n → e x y → Walk e r y (n + 1)

structure Closed (p : Edges V) (r : V) (has : V → Prop) : Prop where
  output : has r
  pins : ∀ {x y}, has x → p x y → has y

structure Checked (p : Edges V) (r : V) (has : V → Prop) : Prop extends Closed p r has where
  used : ∀ {x}, has x → ∃ n, Walk p r x n

/-- Only outgoing links of included snapshots need to agree with the source. -/
def Agree (has : V → Prop) (p s : Edges V) : Prop :=
  ∀ {x y}, has x → (p x y ↔ s x y)

variable {p s : Edges V} {r x : V} {has : V → Prop} {n : Nat}

theorem paths (c : Closed p r has) (a : Agree has p s) :
    (Walk p r x n → Walk s r x n ∧ has x) ∧ (Walk s r x n → Walk p r x n ∧ has x) := by
  constructor
  · intro w
    induction w with
    | here => exact ⟨.here, c.output⟩
    | step _ e ih => exact ⟨.step ih.1 ((a ih.2).mp e), c.pins ih.2 e⟩
  · intro w
    induction w with
    | here => exact ⟨.here, c.output⟩
    | step _ e ih =>
      have pin := (a ih.2).mpr e
      exact ⟨.step ih.1 pin, c.pins ih.2 pin⟩

theorem exactVertices (a : Agree has p s) :
    Checked p r has ↔ ∀ x, has x ↔ ∃ n, Walk s r x n := by
  constructor
  · intro ok x
    constructor
    · intro h
      obtain ⟨n, w⟩ := ok.used h
      exact ⟨n, ((paths ok.toClosed a).1 w).1⟩
    · rintro ⟨n, w⟩
      exact ((paths ok.toClosed a).2 w).2
  · intro same
    have c : Closed p r has := by
      refine ⟨(same r).mpr ⟨0, .here⟩, ?_⟩
      intro x y h e
      obtain ⟨n, w⟩ := (same x).mp h
      exact (same y).mpr ⟨n + 1, .step w ((a h).mp e)⟩
    refine ⟨c, ?_⟩
    intro x h
    obtain ⟨n, w⟩ := (same x).mp h
    exact ⟨n, ((paths c a).2 w).1⟩

/-- A root-only packet with no citations passes its internal checks even if
    the workspace has a citation from the root to a second snapshot. -/
theorem omittedLink :
    let packet : Edges Bool := fun _ _ => False
    let source : Edges Bool := fun x y => x = false ∧ y = true
    let onlyRoot := fun x => x = false
    Checked packet false onlyRoot ∧ ¬ Agree onlyRoot packet source ∧
      ¬ (∀ x, onlyRoot x ↔ ∃ n, Walk source false x n) := by
  intro packet source onlyRoot
  have e : source false true := ⟨rfl, rfl⟩
  refine ⟨⟨⟨rfl, fun _ h => False.elim h⟩, ?_⟩, fun a => (a rfl).mpr e, ?_⟩
  · intro x h
    change x = false at h
    subst x
    exact ⟨0, .here⟩
  · intro same
    have bad : true = false := (same true).mpr ⟨1, .step .here e⟩
    contradiction

/-- Assumptions on the packet's forwarding-only distance table.
    Reachable vertices receive an actual walk length no larger than any other. -/
structure Distances (f : Edges V) (r : V) (d : V → Option Nat) : Prop where
  sound : ∀ {x n}, d x = some n → Walk f r x n
  bound : ∀ {x n}, Walk f r x n → ∃ m, d x = some m ∧ m ≤ n

/-- Local checks suffice for a shortest distance table, including on cycles. -/
theorem certify {f : Edges V} {d : V → Option Nat}
    (start : d r = some 0) (zero : ∀ {v}, d v = some 0 → v = r)
    (prev : ∀ {v i}, d v = some (i + 1) → ∃ u, d u = some i ∧ f u v)
    (next : ∀ {u v i}, d u = some i → f u v → ∃ j, d v = some j ∧ j ≤ i + 1) :
    Distances f r d := by
  constructor
  · intro v i hit
    induction i generalizing v with
    | zero => exact (zero hit).symm ▸ Walk.here
    | succ i ih =>
      obtain ⟨u, found, e⟩ := prev hit
      exact .step (ih found) e
  · intro v i walk
    induction walk with
    | here => exact ⟨0, start, Nat.le_refl 0⟩
    | step _ e ih =>
      obtain ⟨i, found, le⟩ := ih
      obtain ⟨j, reached, bound⟩ := next found e
      exact ⟨j, reached, Nat.le_trans bound (Nat.succ_le_succ le)⟩

/-- Depth candidates in View.trace and check_packet before taking the minimum. -/
def Candidate (p : Edges V) (d : V → Option Nat) (x : V) (n : Nat) : Prop :=
  d x = some n ∨ ∃ y m, d y = some m ∧ p y x ∧ n = m + 1

/-- Source policy. The root qualifies at zero. Otherwise all steps except
    the last must opt into forwarding. The final citation may have either flag. -/
def Route (s g : Edges V) (r x : V) (n : Nat) : Prop :=
  (x = r ∧ n = 0) ∨ ∃ y m, Walk g r y m ∧ s y x ∧ n = m + 1

def Minimum (q : Nat → Prop) (n : Nat) := q n ∧ ∀ m, q m → n ≤ m

/-- p, f are packet citations and forwarding links. s, g are the corresponding
    workspace relations. P and S identify Protocol revisions on each side. -/
theorem directOrForwarded {f g : Edges V} {d : V → Option Nat} {P S : V → Prop}
    (c : Closed p r has) (pins : Agree has p s)
    (sub : ∀ {u v}, f u v → p u v) (flags : Agree has f g)
    (kind : ∀ {u}, has u → (P u ↔ S u)) (dist : Distances f r d) :
    P x ∧ Minimum (Candidate p d x) n ↔ S x ∧ Minimum (Route s g r x) n := by
  have fc : Closed f r has := ⟨c.output, fun h e => c.pins h (sub e)⟩
  have send : ∀ {k}, Candidate p d x k → Route s g r x k ∧ has x := by
    intro k candidate
    rcases candidate with atVertex | ⟨y, m, atParent, e, rfl⟩
    · cases dist.sound atVertex with
      | here => exact ⟨.inl ⟨rfl, rfl⟩, c.output⟩
      | step w e =>
        obtain ⟨path, h⟩ := (paths fc flags).1 w
        exact ⟨.inr ⟨_, _, path, (pins h).mp (sub e), rfl⟩, fc.pins h e⟩
    · obtain ⟨path, h⟩ := (paths fc flags).1 (dist.sound atParent)
      exact ⟨.inr ⟨y, m, path, (pins h).mp e, rfl⟩, c.pins h e⟩
  have cover : ∀ {k}, Route s g r x k → ∃ j, Candidate p d x j ∧ j ≤ k := by
    intro k route
    rcases route with ⟨rfl, rfl⟩ | ⟨y, m, walk, e, rfl⟩
    · obtain ⟨j, found, le⟩ := dist.bound .here
      exact ⟨j, .inl found, le⟩
    · obtain ⟨path, h⟩ := (paths fc flags).2 walk
      obtain ⟨j, found, le⟩ := dist.bound path
      exact ⟨j + 1, .inr ⟨y, j, found, (pins h).mpr e, rfl⟩, Nat.succ_le_succ le⟩
  constructor
  · rintro ⟨isProtocol, hit, min⟩
    obtain ⟨route, h⟩ := send hit
    refine ⟨(kind h).mp isProtocol, route, ?_⟩
    intro k path
    obtain ⟨j, candidate, le⟩ := cover path
    exact Nat.le_trans (min j candidate) le
  · rintro ⟨isProtocol, route, min⟩
    obtain ⟨j, candidate, le⟩ := cover route
    obtain ⟨path, h⟩ := send candidate
    have eq := Nat.le_antisymm le (min j path)
    exact ⟨(kind h).mpr isProtocol, eq ▸ candidate, fun k hit => min k (send hit).1⟩

#print axioms paths
#print axioms exactVertices
#print axioms omittedLink
#print axioms certify
#print axioms directOrForwarded
end Lattice.Packet
