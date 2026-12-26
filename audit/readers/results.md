# Citation versus selection · settled observations

**The exact reader kept Zero check v1 at 6 cm in every sampled state.** The live reader followed each selection, including the temporary return to v1, a fork from v1 and the later choice of v2. Both stores advanced. Each browser downloaded a real packet on every observation. The runner checked each file against the CLI. The [log checker](check_log.py) separately verified the schedule, engine roles, identities, measurements and paired digests.

| Source and log | Store | Samples | Same / different versions | Peak refresh | Peak download |
| --- | --- | ---: | ---: | ---: | ---: |
| [RC2](long.jsonl) | SQLite | 121 | 45 / 76 | 4.616 s | 569 ms |
| RC2 | JSON | 121 | 45 / 76 | 4.942 s | 481 ms |
| [RC3](rc3.jsonl) | SQLite | 9 | 3 / 6 | 4.590 s | 179 ms |
| RC3 | JSON | 9 | 3 / 6 | 4.332 s | 155 ms |

[RC2 source](https://github.com/KirtusJ/Lattice/tree/4e6a5202e4c1257b61b9682ebf9980b090cf42b6) ran for 2,405.579 seconds between the measurement anchor and the end of the last sample. On each store there were 120 changes, including 15 forks, plus the initial observation. The 484 downloads include the two simultaneous perspectives on each store. Both stores finished at generation 121 with 54 revisions. The largest start delay was 226 ms.

[RC3 source](https://github.com/KirtusJ/Lattice/tree/b4b4171e30613fd7de982dfc814968a3496d66ea) repeated one full eight-write sequence for 161.944 seconds after setup, with 36 downloads and both stores at generation nine. The change concerns how the warnings read. The [handoff tests](../rc3/stages/reader.txt) check that wording. The longer run provides evidence on the prior version, with different duration and load.

Both executions used the [same harness](README.md) and 20-second schedule. No missing observations or standard error output. There was no test of unobserved intervals, delayed background tabs or comprehension by human readers.

```sh
python3 -B audit/readers/check_log.py <audit/readers/long.jsonl
python3 -B audit/readers/check_log.py <audit/readers/rc3.jsonl
```
