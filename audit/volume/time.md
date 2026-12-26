# Time slices · backend review

## Question and contract

Can an author move through a mesh in revision order or world time while preserving the live selection and its exact citations? This is an internal build and check within the [volume commission](charter.md). See the [CLI and MCP contract](../../docs/integration.md#choose-a-time-view).

The [W3C provenance model](https://www.w3.org/TR/prov-dm/) treats revision as derivation. [OWL-Time](https://www.w3.org/TR/owl-time/) distinguishes instants and intervals. These are design references. The local tag, integer bounds, single interval, inclusive endpoints and treatment of malformed entries are application decisions. No interchange support for either vocabulary is claimed. The [MCP tool specification](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) guides discovery of the extra read operation.

**Control.** In abe0b79 the graph projects selected heads, optionally from a baseline. The workspace stores ordered revisions and selected states. The available data cannot distinguish all histories of author decisions. For instance, after creating two revisions in one batch, the author could select v1 and then reselect v2 in that batch. Omitting those two selections can leave exactly the same document. A purported complete replay of canon would therefore be ambiguous. The new interface labels the projection and leaves canon unknown during prefix replay. Multiple changes can share a timestamp. Sorting by time would fail to distinguish some ordered edits.

**Design.** In 312e1e9 the new slice operation reads the existing document without modifying the schema or the packet. It selects revisions in append order, by named state, or from live heads filtered by optional world time. For a validated document, the versions of each ID appear consecutively from 1, even when parent links fork. A pin to version V is in a prefix exactly when that ID has appeared and its highest included version is at least V. Unavailable pins count as outside and trigger a direct warning. This covers imports where a link precedes its destination and prevents an older version from being silently substituted. By contrast a tick can hide inactive destinations by design. Those links count as outside, while the tick's risk calculation uses visible edges only.

Canary computes pin drift and reverse warning distance over the visible edges. A direct issue is one hop from the synthetic origin. Each subsequent reverse hop adds one. A visible record can have an empty neighborhood in one view yet still rely on real evidence in its packet. Every slice retains the live workspace generation, visible revision IDs, omission counts and invalid-tag flags. A global diagnosis still requires the complete workspace.

## Defeaters and observations

A wrong selected version, borrowed future pin, lost untimed object, missing invalid-tag warning, misdirected edge, count discrepancy or change to stored data rejects the projection claim for the corresponding case. A small rendering, a valid packet and a successful server handshake alone would not detect these mistakes.

* **Finite controls.** Seven tests include distinct receipts for identical workspace bytes, equal timestamps, two versions with the same parent, rollback, parallel edge labels, a missing target, an absent future version of an already visible target, reversed intervals, duplicate tags, foreign components, both tick bounds and zero. No discrepancy observed. Thirteen port tests passed after adding slice to the enumerated read contract.
* **Transport.** MCP Python SDK 1.29.0 over stdio negotiated 2025-11-25. On SQLite and JSON, in read-only and write-enabled mode, the CLI and both MCP result forms agreed for live, a negative tick, an empty prefix, a full prefix and a saved selection. The mixed tick and step call was rejected in each session. The existing 2 MiB read response ceiling still applies to MCP. A full large slice can exceed it.
* **Independent calculation.** A separate Python calculation traversed raw imports using pair membership, known span assignments and an all-pairs shortest-path matrix. The implementation uses native pin classification and reverse graph traversal. Both checks share the document validator and the same author. This is internal checking without blinding or human validation.

Seeds 7600–7663 each supplied 24 revisions, 25 prefixes, 11 ticks, one saved selection and the live view. All 2,432 projections agreed. There were 14,891 node appearances, 14,256 visible edge appearances and 8,105 omissions. The 5,732 malformed-tag appearances represent deliberate test inputs viewed repeatedly. No user error rate can be inferred.

| Capacity case | Visible records | Visible edges | Omitted links |
| --- | ---: | ---: | ---: |
| Chain, live | 25,000 | 24,999 | 0 |
| Chain, step 200 | 200 | 199 | 0 |
| Chain, tick 1 | 12,500 | 0 | 12,500 |
| Dense, live | 500 | 200,000 | 0 |
| Dense, step 200 | 200 | 40,000 | 40,000 |
| Dense, tick 1 | 250 | 50,000 | 50,000 |

At tick 2 both capacity fixtures were empty. All count and risk checks passed. The script prints elapsed seconds per projection for local investigation. Those timings start after validation and exclude serialization, transfer, layout and rendering. There is no frame-rate assertion.

**Disposition.** Supported in scope for the read projections and checked interfaces. Full historical reconstruction is underdetermined. This assessment excludes the usability of visual playback, authoring controls, future releases and production operation.

## Replay

Run from the source root on a supported machine with Python assertions enabled. SDK tests require the MCP Python client.

```sh
make all
python3 -B -m unittest test.test_temporal test.test_ports -v
python3 -B test/sdk_client.py
python3 -B audit/volume/replay_time.py
```
