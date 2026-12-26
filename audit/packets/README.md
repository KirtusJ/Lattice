# Packet interchange review · 26 December 2026

**The first two builds failed to preserve the displayed revision during an external edit. The corrected build passed all 35 checks.** After the browser loaded April chart v1, the CLI saved v2. Before a refresh, both the downloaded packet and the value sent to Copy silently switched to v2. The corrected browser requests v1 explicitly. Its download matches the CLI packet for v1 byte for byte, including the warning that v2 is selected.

This review covers the packet and client portions of [C3 and C5](../plan.md) under the [commission](../commission.md) and [contract](../../docs/contract.md). A changed snapshot, inconsistent warning, missing applied rule, accepted negative control or silently altered editor value defeats the corresponding finding. The director decides release.

| Recorded build | History | CLI | Dialog | MCP SDK | Limits | Finding |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| [Initial](before.json) | 2/2 | 12/15 | 3/10 | 4/4 | 3/4 | REFUTED_IN_SCOPE |
| [Intermediate](intermediate.json) | 2/2 | 15/15 | 8/10 | 4/4 | 4/4 | REFUTED_IN_SCOPE |
| [Corrected](after.json) | 2/2 | 15/15 | 10/10 | 4/4 | 4/4 | SUPPORTED_IN_SCOPE |

The counts describe named assertions. Several checks share fixtures. The three saved source copies came from the working tree during development. Their reports identify the files checked by SHA-256. The final comparison ran in reverse build order with identical test scripts. The full product tree may have changed since. Initial and intermediate runs exited 1. The corrected run exited 0.

## Other failures corrected in the intermediate build

| Trial | Initial observation | Recheck |
| --- | --- | --- |
| Give a selected chart or one of its selected inputs a direct dependency with a null head in the Draft lock. Recompute the packet receipt. | The standalone checker accepted both impossible selections. | Both return exit 2. A later, unselected snapshot may still cite an input outside a lock. |
| Nest a scalar inside 30 arrays in the output payload. | The source rejected depth 33. The checker counted 32 because the output sits one level higher on the wire. | Both reject 30 arrays and accept 29. |
| Supply a 16 MiB output body plus its enclosing snapshot. | The checker accepted citations that cannot fit inside any legal workspace. | The checker rejects the packet while accepting a 33,552,060-byte packet from a valid 16 MiB workspace with repeated guidance. |
| Cite April rainfall v1 and May rainfall v2 from one chart after selecting June rainfall v3. | Edit inputs showed June for both pins. Review showed only v2. | Both old titles appear with their exact versions. Review shows both relations and the June destination. |
| Paste a packet from the embedded CLI into the standalone checker. | JavaScript reformatted `1.0` and `-0.0`, invalidating the receipt. | The server formats the result. The displayed JSON passes `check-packet --against`. |
| Change only Use in a Protocol. | The untouched Avoid list split a multiline rule and lost outer spaces. The title lost an initial U+FEFF. | Both fields survive exactly. Body line endings, NUL and structured numbers also survive. |

## Positive controls and boundaries

- Seed 64129 generates 17 concepts with five revisions each. The [reference walk](replay.py) tracks each revision with forwarding available or stopped. An immediate Protocol contributes even at the stopping edge. Across 85 live, 35 early-lock and 85 later-lock projections, all ordered inputs, warnings, guidance, receipts and maximum depths matched. Of those 205 packets, 41 start at a selected version, 147 cite several versions of one concept, 27 include an absent concept, 187 encounter unsettled canon, 146 contain a blocked protocol and 20 receive guidance by a longer eligible path. Categories overlap.
- Three exact CLI projections per store passed receipt and source comparison. Both exports remained unchanged. After a rename, the old packets still passed standalone inspection and returned conflict status 3 against the changed source.
- The Python MCP SDK read 5,328 numerical values through both result channels and wrote them back to SQLite. Canonical JSON comparisons include subnormal values, negative zero, integral floats and the safe integer limit. A preliminary browser probe compared objects in insertion order and falsely flagged a reordered payload. The recorded comparisons sort object keys and preserve number representations.
- An imported 25,000-record ring reached depth 24,999. A second ring of 2,000 records with 100 outgoing links per record reached depth 20. Each covered every vertex. The checker used both native traversals.

## Replay and limitations

From a fresh Linux x86-64 copy, run the standard checks or add the optional clients and large cases. The full run used Python 3.12.16, MCP 1.29.0, Playwright 1.62.0 and Chromium 158.0.8127.0. Set `LATTICE_CHROMIUM` to a trusted Chromium executable if needed.

```sh
make all
python3 -B audit/packets/replay.py
python3 -B audit/packets/replay.py --large --clients
```

The [client runner](clients.py) mounts the real Actions dialog in offline Chromium. It supplies a small application host, calls the HTTP handler in memory, reads the actual download and captures the clipboard argument in memory. Browser navigation, HTTP transport, clipboard integration with the OS and other request orderings remain outside this trial. See the separate [browser](../browser/README.md) and [ports](../ports/README.md) reviews.

These controlled examples became regression tests after disclosure to the developer. The reviewer and developer share infrastructure and may share model lineage. The reference walk is independently written. The product paths share the same parser and graph code. The standalone checks impose necessary constraints. A receipt detects accidental changes. Establishing authorship, source truth or the existence of an original workspace requires separate evidence.
