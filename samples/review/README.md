# Which delayed requests still needed a retest?

The Camera repair passed at B4.1. By B4.3 the inspector also switched correctly, yet a delayed download still used the wrong filename and a late workspace list erased an unsaved draft. Both checks passed at B4.5. The [sample workspace](browser.json) traces those changes through Lattice’s own [recorded results](../../audit/browser/results.json).

From the repository root, choose a fresh database.

```sh
make all
./lattice --db review.sqlite import samples/review/browser.json
./lattice --db review.sqlite serve --open
```

1. Follow **Next tests → Edits & drafts → Browser run**. The plan cites v3 from B4.3. Open **Payload** for the Git tree ID and method outcomes.
2. Select **Browser run** on the mesh to see v4 from B4.5. Choose **Impact**. Three claims need review, though only two scores changed. **Next tests** remains a Catalyst.
3. Open **Baselines → B4.3** and select **Next tests** again. The old decision has no warning in that baseline.

The sample stops with the B4.5 run awaiting review. The last row shows the scores after the replay updates the claims.

| Recorded run | Edits & drafts | Navigation | Data exchange | Common tests |
| --- | ---: | ---: | ---: | ---: |
| B4 | 2/6 | 2/8 | 2/4 | 6/18 |
| B4.1 | 4/6 | 4/8 | 3/4 | 11/18 |
| B4.3 | 5/6 | 8/8 | 3/4 | 16/18 |
| B4.5 | 6/6 | 8/8 | 4/4 | 18/18 |

## Can every warning disappear while the failure list stays stale?

Yes. The [replay](replay.py) rebuilds the sample in temporary stores, compares the bytes, checks the CLI and read-only MCP packets and tries changing pins alone. That clears all warnings while the plan still lists two failures. A separate batch revises all three claims and the decision together. Use a fresh filename to keep this successor.

```sh
python3 samples/review/replay.py --follow-up reviewed.json
./lattice --db reviewed.json --pretty show action --lock B4.3
./lattice --db reviewed.json --pretty show action
```

The replay reads archived observations. It runs no browser tests. The [browser review](../../audit/browser/README.md) explains the changed dense test, new fraction test and partial B4.4 run excluded from the comparison. The [C3–C5](../../audit/plan.md) grouping and plans are illustrative. Revision and baseline times use a fixed fixture clock on 26 December 2026. This exercise covers one Chromium build and makes no release decision.
