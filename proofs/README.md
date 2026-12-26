# What survives a change?

A pinned version may be older or newer than the selected head. Both cause drift. A perfectly matching version can lack canon. A human can decide that a record is a Catalyst even when its inputs need review. These facts use independent fields.

## Replay

Use Linux x86-64, Python 3.11+, Rust (tested with 1.101.0), [Lean 4.19.0](https://github.com/leanprover/lean4/releases/tag/v4.19.0) and [Splendida 0.1.0](https://github.com/KirtusJ/Splendida/tree/229b72d5b2b566f139eb50a7de7455df45afa2bc). From the repository root, with Lean and Rust on PATH, run

```sh
git clone https://github.com/KirtusJ/Splendida.git ../splendida
git -C ../splendida checkout --detach 229b72d5b2b566f139eb50a7de7455df45afa2bc
make all
make -C proofs test SPLENDIDA_DIR="$PWD/../splendida" LEAN="$(command -v lean)" RUSTC="$(command -v rustc)"
```

Use absolute tool and Splendida paths when overriding the defaults. No network or external package resolution occurs during replay. All generated proof data stays in `proofs/build/`. A digest difference in the checked production files between the start and end invalidates the run. Rebuild the backend after editing it. Run `make -C proofs clean` to remove the local observations and proofs.

## Statements and scope

| Evidence | What it checks |
| --- | --- |
| [Packet.lean and fixture](packet/README.md) | Under agreement about outgoing citations, closure and reachability characterize the exact inputs. A missing-edge control separates internal consistency from agreement with a source. |
| [Pin.lean](Pin.lean) | Either direction of inequality implies drift, including a rollback. Code 2 is exactly Catalyst drift. A missing canon suffices for a warning. A successful one-target repair preserves role and aligns the pin with the selected target or the supplied self successor. A denied repair leaves the model unchanged. |
| [Splendida finite invariant](https://github.com/KirtusJ/Splendida/blob/229b72d5b2b566f139eb50a7de7455df45afa2bc/docs/invariant.md) | The projection has two flags. A change flips one or neither. Lean proves this simulation for every model event and closure over arbitrary finite sequences. The four-state certificate has both outgoing branches per state. All four states are reachable. This small graph alone cannot establish correct drift or repair logic. |
| [History.lean](History.lean) | Existing revision values and named locks survive arbitrary finite sequences of fresh insertions, head selections and lock captures. A previously successful locked pin inspection returns the same observation. The set of reachable endpoints from an existing exact snapshot stays the same, provided the old graph had no dangling pins. Cycles are allowed. |
| [Authoring.lean](Authoring.lean) | Adding one fresh revision preserves closure exactly when each pin resolves to an existing snapshot or the key being added. A later allocation cannot fix that earlier boundary. |
| [Reconcile.lean](Reconcile.lean) | Given a closed starting graph and a group with fresh distinct keys, valid source selections, a mismatch and chosen target heads, the planned rewrite preserves old evidence, keeps source roles, restores closure and gives every successor pin a chosen, existing head. Permuting writes of the same fixed plan preserves the resulting heads. |
| [Cycle.lean](Cycle.lean) | A two-node cycle satisfies the group hypotheses. Publishing either member first leaves an unresolved pin. Committing both restores complete references. |
| [observe.py](observe.py), [Observe.lean](Observe.lean), [receiver.rs](receiver.rs) | Test the actual transaction functions, JSON round trip, graph bridge and compiled Canary output. Lean checks the concrete results against the model. A separate Rust receiver checks input coverage and uses native Splendida search and closure over the observations for each source role and link topology. |

The role result quantifies over dependency selections, canon changes and one-pin repairs of a fixed source. Choosing a different source revision can display a different role. A concrete control selects an older Catalyst after an Active revision and checks both roles in their respective locks. The single-pin model covers a consumer with one dependency. Self-link fixtures use the same role and pin on all three source snapshots. A self successor is supplied by the allocator. The model does not establish allocator correctness. In group proofs the opaque evidence field denotes content retained on a successor, excluding publication metadata such as author and timestamp. A fresh lock captures the whole selection, including canon flags. Record fields outside role and pins are opaque in the history model. Operations that would overwrite a key stutter in this model, while a concrete API may refuse the entire transaction. No theorem here proves the implementation, storage isolation, content accuracy or suitability of a repair. In particular, updating the gauge pin on a camera decision cannot decide which lens the crew ought to pack.

## Concrete checks

The fixed grid is two topologies (external and self), three source roles, three pinned versions, three selected versions, both canon states and eight events. Events 1–3 select a version, 4–5 unset and choose canon, 6 requests repair, 7 revises the target, 8 captures a second lock. Every event runs from a fresh equivalent state. Each line of `build/rows.txt` contains the six inputs in that order, then a success bit and three seven-number readings for the original, resulting and locked states. Each reading is role index, pin, target head, canon bit, drift code, direct risk and source version. A denied repair must return the conflict code and leave the input untouched. Historical traces and the complete original revision and lock prefixes are checked separately.

The first corrected run on 26 December 2026 observed 792 accepted transitions and 72 expected refusals, all 864 matching. The generated `build/Observed.lean` contains one kernel comparison per row. The independent Rust checker rejected a missing start, missing unsettled mismatch state, erased canon branch and mutations to acceptance, drift, role and the locked pin. Lean rejected a changed observation claiming a rolled-back Catalyst was aligned. These are deterministic development cases, with no sampling or extrapolation to arbitrary production inputs.

### Group and authoring checks

[The group tests](grouped.py) independently construct two-record histories. Each of four possible directed links is absent, current or stale. Both heads can move back to v1 or select v2. Each canon bit varies independently. Requests select A alone, B alone or both together in either order. The resulting 5,184 concrete cases cover that product exactly.

| Outcome | Cases |
| --- | ---: |
| Valid successor sets | 1,104 |
| No selected mismatch | 1,664 |
| Mismatch and at least one unsettled target | 2,416 |

Both group orderings agreed in 1,296 comparisons of the heads and keyed successors or failure category. This excludes timestamps outside the fixed test clock, order of append and which unsettled field is reported first. The original comparator checked the conflict code and inferred the category from the fixture. A second reviewer found that it would also accept an unrelated conflict. The revised comparator checks the actual refusal message and verifies the field is among the blocking targets or is the group ID list as appropriate. Two new negative controls substitute a stale-generation conflict. Both are detected. All accepted cases checked earlier traces, lock reads and record preservation. Three deliberately corrupted but still structurally valid results changed a group pin, an old role or a lock. The comparator rejected all three at the intended check and accepted the unmodified case. Seven authoring probes rejected future references at the offending operation. Three valid controls included a new revision that cites itself. The six-object Glass Bay example also retained its locked trace through four sequential repairs.

The [distinction between immediate and deferred constraints](https://www.sqlite.org/foreignkeys.html#fk_deferred) is useful here. Each ordinary operation is a possible lock boundary. A group is one operation whose intermediate states stay private. The same in-memory contract applies before either storage adapter. Group comparisons use a separate Python oracle. Only the 864 single-link observations are passed individually to both proof checkers.

### Failure record

- A self-link initially repaired to the old head. Repeated repair produced heads 3 and 4 with pins 2 and 3. The repair now uses the successor for selected self-links while still requiring real drift before acting.
- An initial batch could lock a reference to a future version, then silently supply it in a later operation. The sequence was create D, create S citing D@2, capture a lock, revise D. The locked trace included a later record. Ordinary authoring now requires existence at each operation, permitting a reference to its own new version. A complete imported graph can still contain mutually referencing or forward-listed snapshots. The import cannot establish the chronology of a historical authoring session. See [workspace controls](../test/test_workspace.py).
- The first Lean attempt used an unavailable tactic and an incorrect Boolean rewriting lemma. An unescaped keyword also blocked the history proof. The first Rust receiver lacked a concrete collection type. Those attempts failed before they could provide evidence. The corrected proof uses Lean core lemmas and checks the emitted axiom reports on every run.

## Trust boundary

Lean imports the pinned Splendida invariant module from source. The 41 main [axiom reports](https://lean-lang.org/doc/reference/latest/Axioms/) are checked against a list permitting only propositional extensionality and quotient soundness. Concrete equalities use [kernel reduction](https://lean-lang.org/doc/reference/latest/Tactic-Proofs/Tactic-Reference/) with `decide +kernel`. The replay checks source digests to catch accidental changes. It trusts the local tools, Lean kernel, generated inputs and observation code. The Rust checker uses the actual Splendida library, a fixed rule and full equality over its four state labels. A model that omits a transition can pass a closure check, so the receiver also checks that each branch occurs. The Rust and Lean implementations share their specification, fixtures and host. There is no end-to-end refinement proof between either checker and compiled Lattice.

## Spatial projection

[Volume.lean](Volume.lean) models the integer world coordinates and default projection in [Humboldt](../frontend/layout/volume.txt). It proves bounds for nonnegative extents up to 828, given a positive scale denominator covering the source span, and for arbitrary displacements clamped to ±932. Each output fits in the ±1,000 coordinate contract. For every point in that full integer cube the projection denominator lies between 3,383 and 6,617 inclusive, under signed division toward zero. The positive lower bound excludes a division by zero in that calculation.

The separate `between` lemma treats screen coordinates as ratios. Positive-depth endpoints in one interval remain inside it under nonnegative homogeneous combinations of nonzero total weight. Successive combinations allow corner bounds to guide a fixed-pose perspective fit along each axis. This is exact integer arithmetic on ratios, conditional on the endpoint bounds. The browser uses floating-point arithmetic.

The Splendida invariant covers the complete two-way tree of depth three, enumerating the signs of all cube corners. Lean checks certificate acceptance, exact abstract reachability and rejection of both an omitted corner and a focal distance with a zero denominator. The interior bound above has its own argument. A finite list of corners by itself cannot prove safety on interior points.

During `make proofs`, [project.py](project.py) swaps the entry point on a disposable copy of the checked-in Humboldt source. It compiles the actual camera function and observes 729 projections at the Cartesian product of nine signed coordinates including ±1, ±999, ±1,000 and zero. [camera.rs](camera.rs) independently checks coverage in order, the three arithmetic outputs and the denominator range. It then uses native Splendida search and closure on those corner readings. Negative controls remove a corner, move a corner onto the projection pole, perturb the horizontal reading and perturb depth.

These model and fixture checks supply no general refinement proof of the Humboldt compiler, browser camera, collision pass, layout quality, temporal semantics or user task. See [geometric testing](../audit/volume/layout.md) for observed center contacts, orientation and drift.

## Whole-workspace field and world time

[Volume.lean](Volume.lean) also models the larger [field](../frontend/layout/field.txt) in units of 1/10,000. Given a source coordinate within its axis extrema, the signed integer map returns a coordinate in ±9,200. A constant axis maps to zero. For a nonconstant axis, the minimum and maximum map exactly to opposite limits. Each subsequent projection of a point in this box has a denominator between 35,123 and 64,877 inclusive. Its two coordinates before binning lie in [1,000, 39,000]. These bounds are conservative and assume exact integer intermediates. They do not establish buffer safety, layout separation, or immunity to machine overflow.

[Clock.lean](Clock.lean) treats world ticks as integers. A record with a parsed interval is visible through both endpoints. A record without an interval stays visible. For a fixed choice of heads and links, a sweep can keep each interval's start, end and first tick past the end when that tick lies within the sweep. For any two ticks in order within the sweep, record visibility and visible link membership agree if there is no such stop after the first tick through the second. Keeping endpoints alone misses the disappearance of [1, 5] on tick 6 when the sweep runs through 1,000. The proof concerns the long-sweep rule in [time.js](../frontend/assets/time.js). It assumes already parsed intervals and leaves UI behavior, tag warnings, revision prefixes and head changes outside the claim.

[space_time.py](space_time.py) compiles a disposable Humboldt wrapper around the actual field functions. Each triple from a seven-value signed grid is treated both as three values on one axis for framing and as one 3D point for projection. The same tool creates a workspace with nine records and eight links and calls [slice_graph](../core/temporal.py) at 19 ticks including both legal limits. Lean checks 343 frame triples, 343 coordinate and depth triples, and 323 visibility decisions. The two negative controls propose a lower extreme off by one and an exclusive end. The replay requires both to be rejected.

## Regional frames

[RegionBounds.lean](RegionBounds.lean) checks arithmetic for balanced cuts
and available slots. [Frame.lean](Frame.lean) checks both endpoints of
an induced link, exhibits a disappearing cross-frame link and uses
Splendida's finite-path relation to prove a visible-detail invariant
across arbitrary replacements and replies. A stale ticket cannot change
the modeled state. Ticket uniqueness, the identity of an opening, faithful
decoding, disjoint membership and the binding to JavaScript remain
assumptions or separate engineering checks.

[frames.py](frames.py) reads the public Coast example, loads it through
SQLite and traverses the actual workspace handler on live and both saved
selections. Generated kernel checks compare ordered selected-revision
pairs, deduplicated by endpoint, against the diagram and check the combined
membership list including multiplicity. One changed output with all its
local arrows removed must fail. Python constructs the observations and
assigns numeric IDs. A shared extraction defect, pixel error or incorrect
historical pin could escape this test. Use the exact records for citations.
