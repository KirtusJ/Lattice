# Histories · C3, C4 and C5

The [pilot](pilot.jsonl) matched the predictions for all ten histories on each store. Each pair used one script twice, on fresh JSON and SQLite files. Counts below are **per store**. The opening 22 batches repeat in every history. Only the 48 subsequent batches vary by seed and case index.

| Pilot observation | Matched | Attempted |
| --- | ---: | ---: |
| Accepted batches, including receipts | 501 | 501 |
| Expected refusals, including rollback | 199 | 199 |
| Generated subset of those batches | 401 accepted and 79 refused | 480 |
| Graph, trace, guidance and exact packet | 700 | 700 |
| Locked subset, including live diff | 265 | 265 |
| Source and receipt check plus one byte short | 144 | 144 |
| Retained packet passed alone and failed against later source | 10 | 10 |

Seed 10259, cases 0 through 9, Python 3.12.16, Linux x86-64. The paired pilot took 16.863 elapsed seconds on shared hardware. Each counted observation may depend on earlier batches and on the same application code. These counts describe the sample.

## Predictions

[The script](plan.py) assigns each publication a global slot. References point to slots. A negative selection keeps a slot visible without choosing canon. A baseline retains the selections at a particular operation within a batch. For a group, assign all the new slots before changing references. A failed operation should leave the entire previous state readable. Invalid batches start with a rename and a lock. Subsequent successful use of the same lock name tests recovery.

One early probe requests version 2 of B against Origin. B cites conflicting protocol versions and a later record missing from Origin. The packet should include both protocol snapshots and the later record, with a null selection warning for the latter. A separate rewind chooses an older version while leaving canon undecided. Partial repair should preserve the unrelated stale pin. Other probes cover case-sensitive IDs, self and group cycles, forks, blocked guidance, duplicate relations, a future pin, stale generations and repeated group members.

[The projection](projection.py) computes all-pairs distances on the selected concepts by matrix relaxation. It separately pulls evidence and eligible protocol summaries into consumers until their minimum depths stabilize. The runner constructs the expected order, rules, warnings, complete records, receipts and UTF-8 byte count. It reads actual new UTC timestamps once and requires those values to persist.

## Discriminating controls

The [unchanged control and 17 altered copies](controls.jsonl) used only the opening script. The unchanged copy passed. All 17 changes produced a recorded difference. Stopping at the first difference means most were observed on JSON. One change zeroed SQLite forwarding flags. The built-in verifier rebuilt the rows with the same altered writer and passed. The independent read of the SQL links detected the wrong flag. This was a deliberate alteration. The pilot found no such disagreement.

[The runner](replay.py) uses Lattice Store, query and check_packet, including Canary and, on selected checks, Humboldt. The two stores share transition logic. The packet checker shares projection code with its producer. The prediction modules import neither Lattice nor its helpers. The author inspected the implementation and contract, including defaults and error codes. Shared interpretations can miss defects. The histories exercise serial local API calls and final raw storage checks. They do not test competing processes, crashes or browser interaction.

## Replay

From the repository root, run these commands for a short pair, the pilot and the controls. Use an executable temporary filesystem for the private copy of the native programs.

```sh
make all
python3 -B audit/histories/replay.py
nice -n 15 python3 -B audit/histories/replay.py --cases 10
nice -n 15 python3 -B audit/histories/controls.py
```

[The reserved seed](holdout.json) fixes a separate prediction before use. Run one low-priority worker for 3,600 monotonic seconds, finishing the last pair. It makes no scheduled waits. The number of completed pairs depends on available resources. Only a finish event counts as completion.

```sh
nice -n 15 python3 -B audit/histories/replay.py --holdout
```

Each run records digests of copied application dependencies and runner inputs. The predictions digest covers the ordered frames and read predictions before inserting timestamps. To repeat a completed range, pass its seed and pair count with `--seed` and `--cases`. For one failure use `--start` with its zero-based case index and `--cases 1`. Preserve the Python version, runner, build and step count. A case used for repair becomes development evidence.

## Reserved run · 826 pairs

The [complete event stream](long.jsonl) reached its finish event after 3,603.162 monotonic seconds on 26 December. The final pair completed just beyond the 3,600-second budget, as planned. The harness reported 1,553.811 CPU seconds including child processes. It ran at nice 15 with background app, browser and compilation work on the same host. Throughput across these builds is not comparable.

No discrepancy was reported in 826 paired histories, cases 0 through 825. The [B6.1 application](https://github.com/KirtusJ/Lattice/tree/9dcb177361106c30a6246163a28c9759969fb701) and frozen runner fingerprints are recorded in the first event. Each store saw the same 57,820 batch predictions. Of these 18,172 were repeats of the fixed opening. The remaining 39,648 were generated. All figures below are **per store**. Each row after the first three can overlap the others.

| Observation | Count |
| --- | ---: |
| Fixed opening, accepted / denied | 8,260 / 9,912 |
| Generated, accepted / denied | 33,840 / 5,808 |
| Total, accepted / denied | 42,100 / 15,720 |
| Compared packets | 57,820 |
| Checked receipts and one-byte-short budget | 11,552 |
| Locked selection | 22,449 |
| Explicit revision | 14,029 |
| Older selection than cited revision among warnings | 13,078 |
| No canon among warnings | 25,391 |
| Input outside selected baseline | 1,225 |
| More than one revision of a concept in trace | 34,561 |
| Guidance inherited at depth greater than one | 19,842 |
| Final store verification and retained packet check | 826 |

The prediction digest was `f687aa23d68f89f7a81da9ed21b906c83a7baa846c3adf7f28c81736be59aabc`. This describes finite agreement under the recorded model. The stores share code. Within-history observations are dependent. A rejection count is a count of successful tests of refused operations. It is not an error rate.

The later release changes parts of the code included in this fingerprint. A separate regression replay on [B10.1](https://github.com/KirtusJ/Lattice/tree/4e6a5202e4c1257b61b9682ebf9980b090cf42b6) uses the same seed and order with a ceiling of 826 pairs and 2,490 seconds. It cannot add any new held-out cases to this result.
