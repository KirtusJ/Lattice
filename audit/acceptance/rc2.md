# RC2 · which version is on this page?

A fresh reader examined the worked offline example after the 21-stage pass. In [the RC2 document](https://github.com/KirtusJ/Lattice/blob/4e6a5202e4c1257b61b9682ebf9980b090cf42b6/docs/example/third-bell.html), the warning and article say “No canon · showing v2”. The article actually displays v1 and an offset of 6 cm. The supplied packet says v2 is selected, no canon has been declared, and v1 is cited. The offset in v2 is absent from that packet. Even a correct machine-readable result can lead the reader to attribute a number to the wrong version.

The original offline check required the misleading phrase. The browser check allowed the ambiguous “No canon · v2”. Change the expected wording to “No canon · selected v2” while still checking the separate citation version. Both checks failed against RC2 in 5.634 seconds on Chromium. The first failed browser assertion concerns the selection label. The first failed offline subtest concerns the dark unlocked warning. This is a C4/C5 objection. The [earlier latest-versus-selected challenge](../../taylor/README.md#a-packet-returns-to-tailorbird) addresses a different ambiguity.

```sh
python3 -B audit/reader/replay.py Reader.test_browser_exchange Reader.test_offline_document -v
```

Check the human-facing warning in both places. Keep the exact JSON packet, checksum, graph and historic article unchanged. Review the narrow layout and both browsers after the wording change.

## Revision

[The failing lock](https://github.com/KirtusJ/Lattice/commit/9055418d7cf656a750bf632ca34528bdbcfe4ee6) precedes the two label substitutions. Both corrected methods plus Reader.test_narrow_handoff passed in 16.581 seconds in Chromium 158. Regenerating [the worked example](../../docs/example/third-bell.html) left the JSON byte-identical and changed exactly those two notices in the HTML. The source map and interpreter stayed unchanged.

The same examiner exposed a silent switch of datasets in the [integration guide](../../docs/integration.md). Three of the MCP examples failed on the preceding Rain study. The revised table uses the same study throughout. The [table replay](rain.py) parses the actual examples and matches the first four results to the CLI, then checks that the opt-in write creates the expected lock. Both sessions passed on SQLite and JSON. The guide now explicitly excludes summary from locked queries. The model contract also clarifies two overstatements exposed in Glass Bay. Rolling back to an already cited version can clear a mismatch. Reconciliation can leave aligned external pins unchanged.

```sh
python3 -B audit/acceptance/rain.py
```
