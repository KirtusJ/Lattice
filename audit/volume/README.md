# Volume and time · 1.0.0-alpha.2

**Finding — CONDITIONAL.** Release this branch for local exploration and evaluation on Linux x86-64. The construction supports spatial inspection and three distinct ways to ask when something changed. It cannot recover missing selections, decide whether reasoning holds or keep a cited rule secret. Faster understanding by people remains UNRESOLVED.

[Try the tour](../../docs/example/Lattice-Tour.html) · [Controls and limits](../../docs/volume.md) · [Read a real project](notebook/README.md) · [What happened when readers tried it](trials.md) · [Replay instructions](../../CONTRIBUTING.md)

## Basis and changes

Kirtus Justus's ACR 1.0, FULL, under direct commission. [G1 through G3 and the amendment](charter.md) preserve the question, strongest use case, competing explanations and rejection conditions. Control [abe0b79](https://github.com/KirtusJ/Lattice/tree/abe0b7947e25aa411afb83e2fb9f76bb871bfefe) remained available. One hour beginning at 17:32:21 UTC on 26 December 2026 became 75 minutes by explicit extension, ending at 18:47:21 UTC. The earlier three-hour commission belongs to the control.

During construction the owner supplied further evidence, extended the time and chose MIT. We revisited scope, retained the spatial target and data contracts, added host and authoring checks, and challenged the repairs on later snapshots. Material changes reopened the affected obligations. The original design record establishes a board and evolving dependencies. This commission supplied the cube. Spatial proximity is a way to inspect those dependencies. It assigns no strength to an argument.

The director integrated the application, weighed contributions and decided the local release. Separate builders, critics and fresh observers shared a machine, model family and in some cases the same test infrastructure. No enforced blinding, independent certification or human acceptance study. [Taylor's three contributions](guest.md) are concrete inputs. Their use confers no authority on the viewer or the verdict. The two outside reviews concern older builds. Their assertions were leads for checks.

## G4 · Preserve the failures

Short IDs below are construction commits in the delivered Git bundle. GitHub publishes grouped snapshots, so commit IDs can differ even where the trees agree. The local V16 application 050ac44 matches [the published V16 tree](https://github.com/KirtusJ/Lattice/commit/a753aa262cd8b6286b9d729ad591fd3d9bb476ce) at 159a80908c21ca04d2ba235756d4005f9d029337. Later additions contain documentation, illustrations, a generated tour and a research example.

| Checkpoint | What went wrong and what changed |
| --- | --- |
| V1–V4 | The first camera clipped a corner, arrows stole pan, and empty space and sparse graphs needed a stable frame. [Geometry](layout.md) and [screen observations](visual.md) distinguish fit from free rotation. Revision order failed as a surrogate for selected history. [Temporal model](time.md) |
| V5–V7 | A late reply could restore an obsolete view. Zoom, recenter, return and external commits interfered. [Held-response trials](independent/time_workflows.md) ran against both stores. [Field](field.md) retains one point per selected record beyond the local view. |
| V8–V11 | An [incoming counterexample](incoming.md) survived a pin repair. Added explicit assessments. A pending axis change, filter order, lost labels and dense link boundaries needed separate [transition tests](field-review/README.md). The loopback adapter also failed framing and duplicate-key controls at ca95639. |
| V12–V13 | At 3c1f8fc a judgment detached from v1 by repair to v2, edited while detached, then repaired after rollback, could appear valid again. At c753622 every ancestor on the assessment branch must bind the same pre-existing subject revision. The last substantive reviewer survives mechanical repairs. [Four regression cases](../../test/test_judgments.py) include forks and preapproval. A test selector matching multiple cancel buttons and a missing exception import were corrected separately. |
| V14–V16 | An actual project exposed the cost of manual tallies. Added searchable exact citations and direct baseline comparison. At 22b4091 a located point moved about 226 px on orbit. V15 fixes the pivot. [An author's forwarding surprise](trials.md) led to saved-revision recipient counts and explicit direct-rule semantics in V16. |

## G5 · What the checks establish

| Obligation | Executed evidence and finding |
| --- | --- |
| Visible depth, empty start, selection, zoom and scale | SUPPORTED_IN_SCOPE. Native three-coordinate layouts, perspective, orbit, depth cut, focus, keyboard and pointer checks. [Camera script](camera.mjs) fitted 1,440 poses covering 180,000 observations. Keeping one initial radius while turning clipped corners in 540 poses. Use Fit at the new angle. Points can occlude each other. |
| Time changes membership and citations without rewriting data | SUPPORTED_IN_SCOPE for the tested slices. [Nine Knocks](city.md) includes appearing and disappearing objects. [Archipelago](archipelago.md) exercises all 30 world days. Controls check inclusive endpoints, untimed records, exact versions, return from locks, delayed responses and store equality. NOT_IDENTIFIED_IN_SCOPE for unrecorded intervening canon choices. |
| Editor and historical correctness | All five original adverse cases were reproduced and retested. [Multiline guidance, pending saves and third-context labels](editor.md) and [historical warnings and stale CLI links](accuracy.md) now have dedicated controls. A copied current warning would fail on the other branch. |
| A clean pin proves the conclusion | REFUTED_IN_SCOPE. Both the 82 to 103 measurement and the 24-skiff task leave incorrect reasoning after repair. An assessment records a person's stated judgment and exact subject. The stated identity and quality of reasoning remain unverified. |
| Export, exchange and persistence | SUPPORTED_IN_SCOPE for checked examples, negative cases and store transitions. Nine schema tests included 58 exact packets. MCP SDK 1.29.0 exercised both stores with 15 read tools and a sixteenth opt-in writer. [Supplied data replay](trials.md) recovered both readers and both packets exactly. A digest check establishes byte agreement under the given reference. It supplies no provenance authentication. |
| Usability | CONDITIONAL for task completion by the two [AI observers](trials.md). UNRESOLVED for human advantage, learning time or accessibility conformance. The flat view remains available. |

### Outside audit disposition

* **M1, L1, L2, L5.** [Transport controls](transports.md) reproduced unhandled timeouts, unrestricted resource payloads, missing success schemas and blank-line shell exits at ba35867. Six tests failed before repair and passed after. A real sleeping child triggered CLI and HTTP recovery. MCP request correlation was fault-injected since no current MCP tool runs that renderer. The 2 MiB bound concerns encoded payloads, with separate framing overhead.
* **M2, M3.** [Storage controls](store-fixes.md) reproduced stale WAL reads and redirected lock acquisition at 3a64917. A single SQLite snapshot now covers generation, digest and reload. The JSON writer checks the descriptor and refuses final-component symlinks. Metadata-respecting writers and a trusted parent directory remain assumptions.
* **M4, L7.** With the owner's explicit choice, 599d325 added the [MIT license](../../LICENSE) for Lattice and [Git attributes](../../.gitattributes). Dependencies retain their notices. A fresh checkout under core.autocrlf=true built and had clean tracked status. Compare the [MIT text](https://opensource.org/license/mit) and [Git's attribute rules](https://git-scm.com/docs/gitattributes).
* **L3.** [Five local controls](../../test/test_local.py) cover file listing, framing, worker recovery, packet size and native verification order. Reject ambiguous lengths and transfer coding before reading. Bound concurrency to 12 workers and two heavy reads. See [HTTP message length](https://www.rfc-editor.org/rfc/rfc9112.html#section-6.3) and [token comparison](https://docs.python.org/3/library/secrets.html). Only loopback use is in scope.
* **L4.** The [filesystem requirement](../../docs/integration.md) is explicit. Hard links remain required for no-overwrite publication. Other filesystems remain unsupported.
* **L6.** Guarded the verifier's symbol order, cleaned up loop names and documented the Humboldt cap. No static analyzer completeness claim.

### Frozen application replay

Python 3.12.16, Playwright 1.62, Chromium 158 and Firefox 153 on Linux x86-64. Native backend 13 tests, Python suite 97, Taylor checks and sensitivity controls passed. In **each** browser 32 general workflows, nine volume/time cases and five selection cases passed. Chromium also ran 18 time workflows per store, nine editor cases, the historical integrity test, 19 field and transition cases, seven reader cases, five map cases and the notebook task. The portable tour replayed 61 frames across the sample set in each engine, with four viewport sizes. A Firefox delayed-download check previously timed out. Separate server checks completed. Deferring cleanup of the intercepted request until after its response resolved the timing failure in repeated runs. Headless narrow and touch simulations cannot replace physical devices.

[Limit measurements](limits.py) used 24 successive synchronous event dispatches per case, with other processes active. All four retained identical database bytes and returned no page errors. A depth cut removed a proper subset in every case.

| Records | Links | First ready, s | Median synchronous turn, ms |
| ---: | ---: | ---: | ---: |
| 16 | 256 | 0.26 | 0.8 |
| 1,024 | 4,096 | 0.91 | 2.9 |
| 25,000 | 75,000 | 4.18 | 19.5 |
| 1,000 | 200,000 | 6.23 | 2.5 |

These are distinct workloads. Turn times exclude subsequent display and do not estimate FPS. Field samples up to 2,100 background links and highlights up to 420 incident links. Local layout stops at 180 records. A visible point is not evidence that every edge is visible.

The [proof run](../../proofs/README.md) passed on V15 and V16 with Lean 4.19.0, Rust 1.101.0 and Splendida. Checks include 729 native camera observations, 343 axis triples, 343 field projections, 323 tick observations, 5,184 grouped cases, 864 observed transitions and 64 guidance lists. Mutated corners, screen coordinates, time observations, rollback statements and guidance depths were rejected. Canary 0.1.2 at c4fff4b2cd0ab9afb8341ff56eb597610a6aa665 reproduced the three checked modules and 1,923 native bytes across seven exported functions. These finite observations and the stated theorems have different scopes. They do not prove the browser, operating system, toolchain or whole application correct.

The private external harness on V16 checked 80 histories, 2,376 trace/guidance/warning cases, 1,188 graph queries and 72 source comparisons. Separately the old generator initially failed because it omitted new modules. [This adapter](histories.py) extends its input manifest with temporal and review code, retaining the predictor. We generated 64 paired histories on V13, 96 on V15 and 48 on V16, each with 48 steps, using seeds 202612261119, 202612261127 and 202612261136. All completed. An invocation of the historical comparator with no ranges counted zero. Passing the three archived RC files explicitly confirmed receipts for 826 distinct older pairs. That count is historical and excluded from fresh coverage.

## G6 · Distribution decision

Permit the local alpha on the review branch. Leave main and all user data untouched. The application, portable demonstration, project workspace and replay sources are present. A fresh ZIP extraction built with make all, reported 1.0.0-alpha.2, verified 292 records and 312 revisions, created a 2,068-record SQLite example, and checked the race packet against its source. Rebuilding the tour yielded the distributed bytes. The companion archive carries the local commit history, selected transcripts and a file manifest. Private guest state and submitted audit material are excluded.

Reopen affected checks after a renderer, schema, store, native compiler or proof-input change. Revisit the decision on any mismatch between selected and exported versions, a stale view after a completed commit, a lost input or an unsourced review attached to the wrong revision. Keep local backups. A human study and separate design for rule scope remain open. This release grants no production or public-server assurance.
