# Release qualification · 26 December 2026

**RC2 passed 21 of 21 stages in a clean extraction of the fetched public source.** The program under test is commit [4e6a520](https://github.com/KirtusJ/Lattice/tree/4e6a5202e4c1257b61b9682ebf9980b090cf42b6), tree `06ca66ffd34309a7e3e4fbedfdd5dab833804749`. The candidate's [183-file input list](inputs.json) matched this tree byte for byte. The runner confirmed the same inputs after execution. A [later reader objection](../acceptance/rc2.md) exposed misleading labels despite this result. RC2 is superseded for release.

| Test basis | Stage exits zero | Monotonic seconds | What this did not settle |
| --- | ---: | ---: | --- |
| [B7 dry run](https://github.com/KirtusJ/Lattice/tree/722b23a773ca14a38a6671e81d98a004bf4927b3) · [record](dryrun.json) | 19/19 | 436.472 | Firefox focus, interrupted drafts and choice of historical input |
| [B9](https://github.com/KirtusJ/Lattice/tree/f44fb3c72d78619a27a5664eb2ece5623415b018) · [record](trial9.json) | 19/19 | 691.231 | Independent map checks found four keyboard failures |
| [RC1](https://github.com/KirtusJ/Lattice/tree/b3ae65359a36208b4e44d8502cf18e3dccc6e6f4) · [record](rc1.json) | 21/21 | 677.698 | Fresh acceptance exercise found search and nesting mismatches |
| [RC2](rc2.json) | 21/21 | 564.027 | Scope remains local, finite and subject to the [review limits](../plan.md) |

These were different workloads under variable host load. Elapsed seconds do not show improvement or regression. Earlier failures remain in Git and in the [browser](../browser/B8.md), [map](../map/README.md) and [acceptance](../acceptance/README.md) records. The driver runs stages sequentially. Other sessions on the host ran concurrently. Exit zero is the stage result. The source and detailed outputs below show which observations are actually asserted. Some successful stages explicitly record residual issues.

## RC2 observations

| Area | Discriminating checks and results |
| --- | --- |
| Languages | [Build](stages/build.txt), [Canary](stages/canary.txt) and [functional](stages/functional.txt). Three regenerated modules matched their checked counterparts. Seven native functions matched 1,923 exported bytes. The native graph stress run checked 262,144 roots across all four-vertex directed subsets, then larger fixtures including a 250,000-vertex chain. These sizes are for the native interface. The workspace limit remains 25,000 revisions. |
| Construction and proof | [Proof transcript](stages/proofs.txt). Splendida and Lean replayed 864 transitions. The group grid covered 5,184 assignments, including refusal semantics. Lean checked the 64 guidance lists and rejected a changed depth. See the exact [hypotheses and limits](../../proofs/README.md). Some pin lemmas use propext. Five packet theorems reported no axiom dependencies. |
| Exchange | [Schemas](stages/schemas.txt), [205 projections](stages/packets.txt), [local HTTP](stages/ports.txt) and [official MCP SDK](stages/sdk.txt). Both read-only and write-enabled cases ran. The SDK sessions and schema checks share project definitions. |
| Interaction | [31 Chromium methods](stages/browser.txt), [seven reader methods](stages/reader.txt) and [five map methods](stages/map.txt), including exact-version links, focus, packet downloads and delayed events. [Review example](stages/review-example.txt) and [Taylor’s table](stages/observatory.txt) replayed. |
| Geometry | [Humboldt layout](stages/layout.txt), [mesh](stages/mesh.txt) and [inspector](stages/inspector.txt). In the 5,000-node star, 40 nodes appeared on the canvas. The center had 4,999 users. Pagination returned all 4,999. Nine unrelated caption contacts remained. |
| Durability | [History smoke run](stages/history.txt), [races and process interruption](stages/storage.txt), [size envelope](stages/envelope.txt). One pre-publication document interruption left a temporary file. The visible generation remained readable. Do not infer whole-system power-loss recovery. |
| Optional database | [Offline BSON](stages/mongo-offline.txt) and [live MongoDB](stages/mongo-live.txt). The disposable local server restored JSON and SQLite after a forced restart. No real credentials, replicas or external cluster were tested. |

## Reproduce

Run on Linux x86-64 in an extracted archive. The basic runner needs the [normal offline build](../../README.md#run-it). Point it to a new output path outside the source tree. The commands below demonstrate both tiers. The full run includes tests that deliberately interrupt disposable subprocesses and local databases.

```sh
d="$(mktemp -d)"
python3 -B audit/qualify.py "$d/basic"
python3 -B audit/qualify.py "$d/full" --full --mongod "$(command -v mongod)"
python3 -B audit/qualification/verify.py
```

The full runner expects [Canary](../../backend/README.md) built at CANARY_DIR, [Splendida](../../proofs/README.md) at SPLENDIDA_DIR, rustc and lean on PATH, and a compatible Chromium discoverable by Playwright or LATTICE_CHROMIUM. Export the two checkout variables as absolute paths if using nondefault locations. The tested versions were CPython 3.12.16, GCC 14.2.0, binutils 2.44, Rust 1.101.0, Lean 4.19.0, jsonschema 4.26.0, MCP Python SDK 1.29.0, Playwright 1.62.0, Chromium 158.0.8127.0, PyMongo 4.20.3 and MongoDB 7.0.50. Omit --mongod to skip the disposable server. The [Firefox](../compatibility/README.md) and elapsed-time checks are separate. Run disposable browser tests only against their own loopback servers. The Chromium harness disables the browser sandbox in this isolated test environment.

The original stage output digests are in rc2.json. [Public transcript digests](transcripts.json) differ for six stages where the local checkout or temporary directory was replaced with a placeholder. The other fifteen match the original outputs. Only summary receipts are included for the first three runs. [verify.py](verify.py) checks the listed candidate inputs and the displayed transcript copies, including explicit allowances for the later history write-up and an exact set of three changed hashes for the RC3 labels and test. Those differences are printed. RC2 results cannot qualify the substitution. It checks neither newly added files nor any external signature. To check the exact original 183 files pass a clean RC2 directory as its argument. No origin or trust guarantee follows from matching these local digests.
