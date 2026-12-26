# Four baselines under continuing edits

**1,136 accepted batches and 1,136 stale retries rejected.** The same scheduled [runner](run.py) operated on two separate Glass Bay workspaces per run, one SQLite and one JSON. These are totals across four builds. Only the last row measures RC3.

| Source and log | Seconds | Cycles per store | Final generation | Final revisions / locks per store | Median observation time, SQLite / JSON |
| --- | ---: | ---: | ---: | ---: | ---: |
| [B4.1](https://github.com/KirtusJ/Lattice/tree/b3cf967165dad2c0c409d91b01babb82dd812122) · [log](b41.jsonl) | 7,206.2 | 241 | 242 | 259 / 31 | 2,198 / 1,029 ms |
| [B7](https://github.com/KirtusJ/Lattice/tree/3f7842764de767ecdb2e21553dc52d1101d0f6f2) · [log](b7.jsonl) | 5,403.6 | 181 | 182 | 199 / 23 | 2,301 / 1,091 ms |
| [B9](https://github.com/KirtusJ/Lattice/tree/f44fb3c72d78619a27a5664eb2ece5623415b018) · [log](b9.jsonl) | 3,605.4 | 121 | 122 | 139 / 16 | 2,256 / 1,039 ms |
| [RC3](https://github.com/KirtusJ/Lattice/tree/b4b4171e30613fd7de982dfc814968a3496d66ea) · [log](rc3.jsonl) | 723.9 | 25 | 26 | 43 / 4 | 1,904 / 550 ms |

The first cycle starts at zero, followed by one every 30 seconds. SQLite runs before JSON on each tick. Every eighth change adds a baseline in the same batch. The writer rotates through enabled MCP, an HTTP call issued by a browser page and the CLI. All-stores totals are 384, 376 and 376 writes respectively. Retrying each old generation over MCP must give an error. The selected generation, version, title and payload must then match. The HTTP write uses the API directly. The subsequent SVG assertion waits for the actual refreshed accessible label.

Every cycle compares the packet returned through MCP with the embedded command result and looks for the unchanged v1 observation cited by Field pack. Every fourth cycle retrieves the First survey pin. Every tenth verifies the database and reloads the page. Both workspaces pass final verification in all four runs.

[The offline analysis](check.py) checked all recorded generations, end states, counts and matching 12-digit packet digest prefixes across the two stores and each common range of versions. It rejected altered packet, index, generation and missing-end controls. Prefixes are coarse drift indicators. The actual per-cycle packet equality check compares full objects within one store. The database hashes themselves can differ because revision creation times differ. None of these observations establishes authenticity.

## Interpretation

The [summary](summary.json) lists medians, nearest-rank 95th percentiles, maxima and Linux resident memory readings for the MCP processes. Observation time includes CLI startup, polling for the UI, transport checks and periodic verification. It is sensitive to ordering, background tests and the polling phase. Do not use it to rank databases or builds. The highest sampled MCP reading was 21,072 KiB in the B7 JSON run. The histories and documents grew throughout. A memory leak can neither be diagnosed nor excluded from these snapshots.

The tests share code and a fixed sequence. The longer windows predate the final fixes. The runs overlap in real time. There is no pooled uptime guarantee or claim of multi-user capacity.

## Repeat

Use an extracted, built archive on Linux x86-64 and Playwright. For a short trial use three cycles. The recorded durations used the cycle counts above. Use a fresh output file.

```sh
make all
python3 -B audit/endurance/run.py --chromium /path/to/chromium --cycles 25 --interval 30
cd audit/endurance
out="$(mktemp)"
python3 -B check.py b41.jsonl b7.jsonl b9.jsonl rc3.jsonl > "$out"
cmp "$out" summary.json
```

The runner had SHA-256 4634668470b8659735fc2ecb1b0a9f9acf1b8efa23041ff7de33d10cefd19448 in all four source locks. It uses each archive's local application and its own transport helpers. No assertion is made that all imported dependencies remained identical across builds.
