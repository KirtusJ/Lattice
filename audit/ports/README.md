# CLI, MCP and local HTTP review · 26 December 2026

**[C5](../plan.md) failed on the first implementation and passed the corrected interface cases.** Five of eleven CLI and MCP test methods failed initially. The same eleven passed after four source files changed. One additional test exercised two live local web sessions. The Python MCP SDK completed four sessions.

This internal check followed the [relayed commission](../commission.md) and [exchange contract](../../docs/contract.md). For CLI and MCP composition in the tested cases, the [initial finding](before.json) is REFUTED_IN_SCOPE and the [corrected finding](after.json) is SUPPORTED_IN_SCOPE. An accepted malformed command, unintended write, incomplete packet or changed exchange bytes would defeat the latter finding. Wider UI and release decisions remain with the director.

## What changed

| Initial observation | Corrected behavior |
| --- | --- |
| `mcp --a` activated the write tool. A disposable Tide workspace advanced from generation 1 to 2. | The CLI rejects shortened long options, including `--a` and `--exp`, with a usage error. Enabling writes requires `--allow-write`. |
| A client with an empty identity could initialize. An initialized notification with an array as parameters unlocked the tools. | The handshake checks client name and version. A malformed notification leaves the server waiting for a valid notification. |
| Explicit null selected the default graph root, head or live state. A null repair target list could repin all links. | Six isolated cases reject null for ID, version, comparison baseline, lock, repair targets and revision base. Null remains a valid payload. |
| A compact 16,777,216-byte workspace passed verification. Standard output added a newline, so the next validator rejected 16,777,217 bytes. Pretty printing expanded it further. | Standard output and file exports now carry identical compact bytes, even with `--pretty`. Validation accepts the boundary case and rejects a trailing extra byte. |

The baseline reports eleven assertion failures across five methods because several methods use subtests. Counts describe the selected cases. Two early test assumptions also needed correction. A new link revision credits the local author while preserving the original author on its source. A truncation control must remove the JSON closing brace, since dropping only the old framing newline still leaves valid JSON. Both recorded runs used the corrected tests, with separate destinations for invalid imports and null arguments.

## Challenge cases

- [Port tests](../../test/test_ports.py) start the real launcher from outside the repository. Thirteen read tools and two resources match CLI values. The direction check independently expects Gauge → Camera → Crew → Pack on reverse traversal. Typed relation witnesses retain their original orientation.
- A packet cites two versions of the same protocol. Both sides of conflicting guidance survive. A blocked branch retains its cited protocol as an input without inheriting its rules. The tests compare whole snapshots, count repeated pins once, check a two-record cycle, recompute the packet digest and lower its exact UTF-8 budget by one byte. The MCP read cap applies to 2 MiB of compact structured content. Its text copy and transport framing add bytes. A larger result fails explicitly and the next request still works.
- CLI file, stdin and inline JSON inputs cover case-sensitive IDs, Unicode paths, NUL, composed and decomposed text, negative zero, a safe integer boundary, and a deliberate payload reset. A repaired Catalyst keeps its old pin on its old version. Disabled, stale and partially invalid writes cannot publish a successful prefix in the tested cases.
- [Loopback check](loopback.py) keeps one HTTP session open per driver. A CLI update and an MCP repair invalidate the view. A stale HTTP writer gets 409. A current HTTP change then yields an identical packet through all three interfaces. An invalid old pin prevents import. A valid transfer to the other driver preserves every export byte.

## Replay

Run from the repository root on Linux x86-64. The standard-library checks use fresh temporary directories. The full replay additionally needs the Python MCP SDK, tested with 1.29.0. The web check binds only to a temporary loopback port.

```sh
make all
python3 -m unittest test.test_ports -v
python3 audit/ports/loopback.py -v
python3 audit/ports/replay.py
```

For the earlier result, use a disposable copy of the first B3 implementation with the CLI digest beginning `e0b727a2`. Use the port tests and replay script from the [B3.1 archive](https://github.com/KirtusJ/Lattice/tree/08faab6ee76b6755a0fb18c1103d91e9dbd47fa8) in their matching paths there. The current interface adds comparison and schema resources. Run `make -C backend` and `python3 audit/ports/replay.py --stdio-only`. Expect exit status 1. The common input hashes differ only for the CLI, MCP server, query handler and workspace transitions.

A fresh archive of B3.1 was rebuilt with `make all` and replayed at 13:04:22 UTC. Every field in [after.json](after.json) matched except the run start time, including the hashes of the rebuilt native library and Humboldt view.

The runner checks input digests before and after each run. SHA-256 detects accidental drift. The CLI, MCP and HTTP processes share application code, so agreement does not independently establish every graph answer. The controlled fixtures target specific counterexamples and became regression cases during repair. HTTP checks stop at the response body. Browser downloads, rendering, remote storage and full protocol conformance require separate evidence.

## B7 extension

Version comparison is now available in the browser, CLI and MCP. The official Python SDK 1.29.0 exercised both databases with writes disabled and enabled. The SDK read the two workspace resources and three [schema resources](../../schemas/README.md), compared gauge revisions and observed 14 read tools or 15 tools with apply. The writer advertises the complete batch schema. All 11 current port test methods passed. The [MCP resource and input schema references](../../docs/integration.md) inform discovery. These observations do not cover arbitrary clients.
