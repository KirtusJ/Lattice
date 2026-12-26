# What survives a change?

A version on either side of a pin can be stale. A perfectly matching version can lack canon. A human can decide that a record is a Catalyst even when its inputs need review. These facts use independent fields.

## Replay

Use Linux x86-64, Python 3.11+, Rust (tested with 1.101.0), [Lean 4.19.0](https://github.com/leanprover/lean4/releases/tag/v4.19.0) and [Splendida 0.1.0](https://github.com/KirtusJ/Splendida/tree/229b72d5b2b566f139eb50a7de7455df45afa2bc). From the repository root, with Lean and Rust on PATH, run

```sh
git clone https://github.com/KirtusJ/Splendida.git ../splendida
git -C ../splendida checkout --detach 229b72d5b2b566f139eb50a7de7455df45afa2bc
make -C backend
make -C proofs test SPLENDIDA_DIR="$PWD/../splendida" LEAN="$(command -v lean)" RUSTC="$(command -v rustc)"
```

Use absolute tool and Splendida paths when overriding the defaults. No network or external package resolution occurs during replay. All generated proof data stays in `proofs/build/`. A change to the checked production files during a run invalidates that run. Rebuild the backend after editing it. Run `make -C proofs clean` to remove the local observations and proofs.

## Statements and scope

| Evidence | What it checks |
| --- | --- |
| [Pin.lean](Pin.lean) | Either direction of inequality implies drift, including a rollback. Code 2 is exactly Catalyst drift. A missing canon suffices for a warning. A successful one-target repair preserves role and aligns the pin with the selected target or the supplied self successor. A denied repair leaves the model unchanged. |
| [Splendida finite invariant](https://github.com/KirtusJ/Splendida/blob/229b72d5b2b566f139eb50a7de7455df45afa2bc/docs/invariant.md) | The projection has two flags. A change flips one or neither. Lean proves this simulation for every model event and closure over arbitrary finite sequences. The four-state certificate has both outgoing branches per state. All four states are reachable. This small graph alone cannot establish correct drift or repair logic. |
| [History.lean](History.lean) | Existing revision values and named locks survive arbitrary finite sequences of fresh insertions, head selections and lock captures. A previously successful locked pin inspection returns the same observation. Every exact path from an existing snapshot remains reachable and no new endpoint is reachable from it, provided the old graph had no dangling pins. Cycles are allowed. |
| [observe.py](observe.py), [Observe.lean](Observe.lean), [receiver.rs](receiver.rs) | Test the actual transaction functions, JSON round trip, graph bridge and compiled Canary output. Lean checks the concrete results against the model. A separate Rust receiver checks input coverage and uses native Splendida search and closure over the observations for each source role and link topology. |

Role preservation excludes an explicit editorial change to the source role. The single-pin model covers a consumer with one dependency. Self-link fixtures use the same role and pin on all three source snapshots. A self successor is supplied by the allocator. The model does not establish allocator correctness. A fresh lock captures the whole selection, including canon flags. Record fields outside role and pins are opaque in the history model. Operations that would overwrite a key stutter in this model, while a concrete API may refuse the entire transaction. No theorem here proves the implementation, storage isolation, content accuracy or suitability of a repair. In particular, updating the gauge pin on a camera decision cannot decide which lens the crew ought to pack.

## Concrete checks

The fixed grid is two topologies (external and self), three source roles, three pinned versions, three selected versions, both canon states and eight events. Events 1–3 select a version, 4–5 unset and choose canon, 6 requests repair, 7 revises the target, 8 captures a second lock. Every event runs from a fresh equivalent state. Each line of `build/rows.txt` contains the six inputs in that order, then a success bit and three seven-number readings for the original, resulting and locked states. Each reading is role index, pin, target head, canon bit, drift code, direct risk and source version. A denied repair must return the conflict code and leave the input untouched. Historical traces and the complete original revision and lock prefixes are checked separately.

The first corrected run on 26 December 2026 observed 792 accepted transitions and 72 expected refusals, all 864 matching. The generated `build/Observed.lean` contains one kernel comparison per row. The independent Rust checker rejected a missing start, missing unsettled mismatch state, erased canon branch and mutations to acceptance, drift, role and the locked pin. Lean rejected a changed observation claiming a rolled-back Catalyst was aligned. These are deterministic development cases, with no sampling or extrapolation to arbitrary production inputs.

### Failure record

- A self-link initially repaired to the old head. Repeated repair produced heads 3 and 4 with pins 2 and 3. The repair now uses the successor for selected self-links while still requiring real drift before acting.
- An initial batch could lock a reference to a future version, then silently supply it in a later operation. The sequence was create D, create S citing D@2, capture a lock, revise D. The locked trace included a later record. Ordinary authoring now requires existence at each operation, permitting a reference to its own new version. A complete imported graph can still contain mutually referencing or forward-listed snapshots. The import cannot establish the chronology of a historical authoring session. See [workspace controls](../test/test_workspace.py).
- The first Lean attempt used an unavailable tactic and an incorrect Boolean rewriting lemma. An unescaped keyword also blocked the history proof. The first Rust receiver lacked a concrete collection type. Those attempts failed before they could provide evidence. The corrected proof uses Lean core lemmas and checks the emitted axiom reports on every run.

## Trust boundary

Lean imports the pinned Splendida invariant module from source. The [axiom reports](https://lean-lang.org/theorem_proving_in_lean4/Axioms-and-Computation/) are checked against a list permitting only propositional extensionality and quotient soundness. Concrete equalities use `decide +kernel`. The replay checks source digests to catch accidental changes. It trusts the local tools, Lean kernel, generated inputs and observation code. The Rust checker uses the actual Splendida library, a fixed rule and full equality over its four state labels. A model that omits a transition can pass a closure check, so the receiver also checks that each branch occurs. The Rust and Lean implementations share their specification, fixtures and host. There is no end-to-end refinement proof between either checker and compiled Lattice.
