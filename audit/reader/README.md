# Evidence reader review · 26 December 2026

**B6.1 passed all seven methods.** The original B6 archive passed four. This review covers handoff fidelity, bounded rendering and keyboard access under [C3–C5](../plan.md), the [contract](../../docs/contract.md) and the [reader design](../reader.md). A wrong revision, lost field, spurious rule, divergent file, unexpected write, incorrect limit decision or lost focus defeats its corresponding check.

| Built Git tree | Methods passed | Failed assertions | Seconds | Exit |
| --- | ---: | ---: | ---: | ---: |
| B6 · `9b9e7111a94cad5268a6934e891fa03ecd9643d8` | 4/7 | 7 | 23.700 | 1 |
| B6.1 · `d2c5e6b78bd3f7c2f2ca5dc2594271bf70bf5610` | 7/7 | 0 | 19.189 | 0 |

## Failure record

| Reproduction | B6 | B6.1 |
| --- | --- | --- |
| Press Enter on Versions, Payload and Details | Each replacement inspector lost focus | All three retained focus |
| Open More actions → Review handoff | Replacing the dialog contents lost focus | Close received focus and Escape returned to More actions |
| Use a workspace name of 160 X characters. Open Payload → Review handoff | At viewport widths 320, 568 and 1440 the dialog needed 1431, 1431 and 1437 CSS pixels. Available widths were 284, 532 and 548 | Dialog, citations and receipt fit within one pixel |

These failures refute the tested B6 usability claims in scope. They were reported during construction and became regression cases. The corrected B6.1 results support the tested behavior in scope.

## Checks that passed on both trees

- Camera v2 cites both v1 and itself. Relay cites v2. A short path blocks guidance while a longer forwarding path admits it at depth three. The independent fixture specifies both complete packets by hand, including a baseline missing three cited concepts. Both CLI stores matched their expected canonical bytes and receipts.
- The real loopback app and CLI produced identical JSON and HTML. Checks included an uploaded reformatted packet, a changed rule, clipboard receipt, existing output file, full workspace comparisons and exact numeric representations including negative zero.
- An offline Chromium context with JavaScript disabled requested only its local file. Light and dark runs checked article contents, structured values, warning links, citations, guidance, table headings, keyboard navigation and print media with details open.
- Both interfaces accepted 500 revisions, 5,000 links and 2,097,152 canonical bytes independently. Each additional unit blocked HTML creation while the JSON remained intact. A ring reached 499 hops. The modal disclosed its 80-input preview limit.

A separate B6 probe kept only gauge v1 from Glass Bay, selected it, removed locks, emptied its body and placed 900,000 zeros in a payload list wrapped in another 26 arrays. The packet occupied 1,800,642 canonical bytes, plus one CLI newline. Indentation expanded its HTML to 53,107,064 bytes. Input limits alone leave room for large documents. In Chromium print media, collapsed details stayed closed. Reopen them before printing and keep the JSON for exact content.

## Replay

Use Linux x86-64, Python with Playwright and a trusted Chromium. Build a disposable archive, then run [replay.py](replay.py) against it. The same script ran on both trees with Python 3.12.16, Playwright 1.62.0 and Chromium 158.0.8127.0.

```sh
make all
python3 -B audit/reader/replay.py -v
```

Set `LATTICE_ROOT` to a built archive's absolute path for historical replays and `LATTICE_CHROMIUM` for a custom executable. Script SHA-256 was `4d125bc93a5458052cda6a1189c43847c041bf3159db8e1106a2c27d8fa00067`.

The reviewer and developer shared infrastructure. Both product paths share backend code. Counts cover synthetic methods with overlapping cases. Timings describe these runs only. Other engines, screen readers, physical printing, source authenticity and release readiness remain outside this finding.
