# What the notebook supports

## 1. The two counts

`README.mcp` v1 reports **14** read tools. `docs.integration.mcp-tools-and-resources` v1 agrees. Its v2 reports **15** and adds **lattice_slice** to the worked calls. The separate write tool requires opt-in. These are statements in the frozen documentation. The notebook alone cannot certify a running server's tool list.

Check `README.md` line 105 and `docs/integration.md` line 88 at `abe0b79`. At `5868bb9`, compare `docs/integration.md` lines 105, 112 and 120. The quickstart itself was unchanged at the second snapshot.

## 2. What the editor can cite

`README.command-line` v1 **cites** `docs.integration` **v1**. The selected guide is **v2**. The inline link occurs in `README.md` line 64 at `abe0b79`. Only v2 contains `docs.integration.choose-a-time-view` v1, introduced in `docs/integration.md` lines 52–67 at `5868bb9`.

A path through selected heads reaches the new section. The exact handoff **excludes it**. Following the stored citation back to v1 preserves the older guide’s sections. The handoff includes 50 input snapshots and nine warnings. It exceeds the default CLI packet budget.

## 3. A different route

| Source | Relation | Destination |
| --- | --- | --- |
| `audit.volume.time` v1 | contains | `audit.volume.time.question-and-contract` v1 |
| **Question and contract** v1 | cites | `docs.integration.choose-a-time-view` v1 |

See `audit/volume/time.md` lines 1–9 and `docs/integration.md` lines 52–58 at `5868bb9`. A canon choice or a head selection can change without appending a revision. Step 232 and the earlier baseline have identical ID/version pairs here. The step returns unknown canon for every row. The saved baseline has explicit decisions for all 232.

## 4. How much changed

**60 records appeared and 20 existing records changed version** between the 232-record and 292-record selections. Only four of the latter have different excerpt text. A changed file triggers fresh snapshots of all its indexed sections, even when some excerpts stay identical. The two locks preserve the selections for comparison.

## Reproduce the distinction

From a built checkout, set `LATTICE_DB` to the example path in a disposable extraction. These reads make the selected route and the actual handoff separately inspectable.

```sh
export LATTICE_DB="$PWD/examples/notebook.json"
./lattice search lattice_slice
./lattice search lattice_slice --lock abe0b79
./lattice why README.command-line docs.integration.choose-a-time-view
./lattice trace README.command-line
./lattice packet README.command-line --budget 131072 | ./lattice check-packet - --against
./lattice why audit.volume.time docs.integration.choose-a-time-view
./lattice diff abe0b79 --after 5868bb9
unset LATTICE_DB
```
