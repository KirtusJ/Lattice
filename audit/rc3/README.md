# RC3 · release qualification

[Source b4b4171](https://github.com/KirtusJ/Lattice/tree/b4b4171e30613fd7de982dfc814968a3496d66ea) · Git tree `8773c5568bfdade644cac2fd42bb8963ae4f8a56` · [Stage receipts](result.json) · [Offline checker](verify.py)

**All 21 stages exited zero on a fresh extraction of the fetched source.** The run took 818.081 monotonic seconds. Separate Firefox checks and a paired size sweep also passed. The two runtime changes since [RC2](../qualification/README.md) are the offline and live labels for a citation to an unsettled record. [Two tests failed first](../acceptance/rc2.md). The earlier machine-readable packet still reproduces unchanged. Layout contacts, limited display sizes and the local trust assumptions remain.

## What ran

| Question | Observed result | Evidence |
| --- | --- | --- |
| Can it rebuild and run the native graph functions? | The runtime compiled four Humboldt programs. Three Canary modules reproduced. Seven native functions matched their checked bytes. Checks included every four-vertex directed subset with each root and a 250,000-vertex native chain. | [Build](stages/build.txt) · [Native](stages/canary.txt) |
| Does implementation behavior agree with the examples? | 13 native and 37 application unit methods passed. The browser example and Taylor's table replayed. The Tide checker accepted an equivalent comparison and detected seven mutations. | [Functional](stages/functional.txt) · [Browser example](stages/review-example.txt) · [Observatory](stages/observatory.txt) |
| Which statements were checked formally? | Lean and Splendida ran on 864 observations. A separate grid exercised 5,184 group cases. The transcript lists theorems, assumptions and adverse cases. | [Transcript](stages/proofs.txt) · [Interpretation](../../proofs/README.md) |
| Can local clients exchange exact records? | Schema controls, loopback sessions, read-only and enabled MCP clients, standalone and source-relative packet checks, and oversized requests ran. A successful receipt comparison does not identify the author. | [Schemas](stages/schemas.txt) · [HTTP](stages/ports.txt) · [SDK](stages/sdk.txt) · [Packets](stages/packets.txt) |
| Can a reader see and use the intended revision? | 31 browser methods, seven handoff methods and five map methods passed in Chromium. Both the source selection and the displayed revision are checked. | [Browser](stages/browser.txt) · [Handoff](stages/reader.txt) · [Citation map](stages/map.txt) |
| Can a dense result be traced? | All 4,999 dependents returned in order. The initial star showed 40 vertices, 39 wires and nine caption contacts. A separate check navigated each affected link from a known vertex. | [Layout](stages/layout.txt) · [Mesh](stages/mesh.txt) · [Inspector](stages/inspector.txt) · [Nine cases](../contacts/README.md) |
| Do rejected and interrupted changes preserve recoverable state? | The short history replay, writer races, interrupted processes and document boundaries ran. Complete power failure remains untested. | [History](stages/history.txt) · [Storage](stages/storage.txt) · [Limits](stages/envelope.txt) |
| Can the optional snapshot archive round-trip data? | Nine offline tests and a disposable MongoDB 7.0.50 exercise ran. After forced restart, JSON and SQLite restores matched exactly. | [BSON](stages/mongo-offline.txt) · [Local server](stages/mongo-live.txt) |

Some checks appear in more than one stage. These rows should not be summed. Measurements used a shared host with other test runs in progress.

## Cross-browser checks

| Candidate | Firefox 153 methods | Elapsed seconds | Glass Bay sizes per engine | Successful emulated taps across engines |
| --- | ---: | ---: | ---: | ---: |
| [RC1](rc1-firefox.txt) | 48/48 | 332.941 | 22 | 68/68 |
| [RC2](rc2-firefox.txt) | 48/48 | 287.983 | 22 | 68/68 |
| [RC3](rc3-firefox.txt) | 48/48 | 412.246 | 22 | 68/68 |

The [paired geometry results](fit.json) were byte-identical across all three candidate runs. The [digests](fit-digests.json) refer to this one copy. The paired sweep covers the default dark Glass Bay from 320 × 568 to 1920 × 1080, with Chromium 158 and Firefox 153. The larger method suites include light mode. The label expectations changed at RC3. Times cannot rank candidates. [Prior failures and setup](../compatibility/README.md) · [Reproduce the sweep](../compatibility/fit.py)

## Reproduce or check the record

Use [the recorded dependencies and full runner](../qualification/README.md#reproduce) to repeat qualification on a clean RC3 checkout. For the checks below, start from the **later evidence checkout containing this page**. The RC3 source predates this directory. To compare an original extraction, run `python3 -B audit/rc3/verify.py /path/to/extracted-rc3` from the evidence checkout. The following commands check the current copy, exercise the Rain examples and reproduce the offline reader. Use the matching historical test code to interpret earlier runs. For example, the [B6 reader record](../reader/README.md) predates the two changed label expectations.

```sh
make all
python3 -B audit/rc3/verify.py
python3 -B audit/acceptance/rain.py
out="$(mktemp -d)"
./lattice --db samples/observatory.json packet paper > "$out/packet.json"
cmp "$out/packet.json" docs/example/third-bell.packet.json
./lattice report "$out/packet.json" "$out/paper.html"
cmp "$out/paper.html" docs/example/third-bell.html
```

The [qualification input list](inputs.json) covers 220 files. [Ten more](other.json) complete the tracked RC3 tree, including the examples, screenshots and documentation. All 230 original files were compared with Git after execution. The checker reports changes to the root README but accepts any contents there. It ignores files added later. To check a separate clean extraction pass its directory to the checker.

[Original log hashes](result.json) match the [displayed copies](transcripts.json) for fifteen stages. The six exceptions replace the absolute checkout or temporary directory with a placeholder. Checksum consistency is a record check. To challenge behavior, rerun the tests. The separate histories, endurance observations and review decisions have their own scopes.
