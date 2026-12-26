# Regression across 826 previously seen histories

**All 826 indices in the [one-hour test](README.md) ran on the later application logic.** There were 1,043 paired executions with 217 repeated indices. Counting each distinct index once gives 57,820 checked batches per store. Of these, 42,100 were accepted and 15,720 were expected refusals. The 22 fixed opening probes repeated in each history. The remaining 39,648 probes came from the generator. All comparisons completed. No new held-out evidence is claimed.

| Execution | Starting checkout | Indices inclusive | Completed pairs | Elapsed seconds |
| --- | --- | --- | ---: | ---: |
| [First range](rc2.jsonl) | [RC2](https://github.com/KirtusJ/Lattice/tree/4e6a5202e4c1257b61b9682ebf9980b090cf42b6) | 0–516 | 517 | 2,490.941 |
| [Middle](rc3-middle.jsonl) | [RC3](https://github.com/KirtusJ/Lattice/tree/b4b4171e30613fd7de982dfc814968a3496d66ea) | 300–562 | 263 | 1,314.159 |
| [End](rc3-end.jsonl) | RC3 | 563–825 | 263 | 1,309.564 |

The first worker stopped starting histories after its 2,490-second budget. With variable load and a fixed deadline, two more workers started before it finished. They had a 1,664-second limit each and completed their assigned ranges. The 300–516 overlap is counted once. Durations overlap in wall time. No failed run was replaced by a passing one.

## Why combine these ranges?

The [replay](replay.py) copies only the files listed in FILES to a temporary environment, compares their contents, and checks for changes at the end. All three workers recorded the same application fingerprint `7d7734fcbe17732b78d883fdfe1325527a3fe43b1ef046aa3bd6704d0707079e`. The copied files were also compared byte for byte between built RC2 and RC3 extractions. The two changed reader labels are outside this set. These results cannot be transferred to browser behavior. The [independent reader cases](../readers/results.md) address the UI separately.

The [receipt comparison](compare.py) reconstructs the predictions for all case indices, checks the cumulative digests at every recorded checkpoint and all reported outcome counts for each range, then counts the union by index. The [result](regression.json) has no gaps. Its distinct counts match the original log for every reported category. The checker shares the pinned prediction and tally code and cannot establish execution from a digest alone. A full behavioral repeat takes longer.

```sh
cd audit/histories
out="$(mktemp)"
python3 -B compare.py rc2.jsonl rc3-middle.jsonl rc3-end.jsonl > "$out"
cmp regression.json "$out"
```

To rerun the full union once from a built repository root, omit the time limits. The original holdout and the new regression share a seed and predictions.

```sh
python3 -B audit/histories/replay.py --seed 169518144676019288 --cases 826
```
