# Two readers through a rollback

This replay checks whether a reader can keep an exact citation on the Payload tab after the live selection temporarily becomes identical to that citation and then moves away. Another reader must follow the live selection throughout. A page stuck on v1 or a client that silently converts the citation into a live choice fails a different side of the comparison.

## Running the replay

Use Python 3.11 or newer and Playwright with Chromium and Firefox. Point `LATTICE_ROOT` at a fresh extracted source tree built with `make all`. Set `LATTICE_CHROMIUM` for a custom Chromium executable and `PLAYWRIGHT_BROWSERS_PATH` for a custom browser installation. Each run creates two separate disposable workspaces and loopback servers on ephemeral ports. Neither workspace is loaded from existing user data.

From the parent of this directory, run the following commands for a full trial.

```sh
python3 readers/replay.py --cycles 120 --interval 20 > readers/long.jsonl 2> readers/long.err
python3 readers/check_log.py < readers/long.jsonl
```

For one complete eight-write pilot, pass `--cycles 8 --interval 20` and choose fresh log filenames. Both stores run concurrently by default. Pass `--store sqlite` or `--store json` to isolate one. Inspect the exit code and final event. Only a zero exit and a final `pass` count as a completed trial. The second command independently checks the log for missing samples, phase and head errors, inconsistent pairings, timing bounds and summary counts.

## What happens

Four browser contexts open Glassfin Observatory in ordinary visible headless pages at 1440 × 960. Chromium holds the citation for SQLite and Firefox follows its selection. The roles reverse for JSON. The two readers take different routes.

- The citation reader clicks the paper shortcut, the exact input `level@1`, then the exact input `cal@1`.
- The other reader clicks the sidebar shortcut for `cal` with no version.
- Both choose Payload once. The script leaves the panels open and clicks Export packet on each observation. It never navigates back to a record, reloads, selects a tab again, or supplies a browser response. A visibility listener records if the document becomes hidden. The generation label and a settled inspector must update through the app's normal passive polling.

One scheduled cycle makes one CLI change per store, checking the previous generation before writing. A full sequence runs as follows.

| Step | CLI action | Selected calibration | Canon |
| --- | --- | --- | --- |
| Initial | Initialize observatory | v2 | Off |
| 1 | Revise staff on the other measurement branch | v2 | Off |
| 2 | Select calibration v1 | v1 | Off |
| 3 | Restore canon | v1 | On |
| 4 | Revise staff again | v1 | On |
| 5 | Select calibration v2 | v2 | On |
| 6 | Fork from v1 with a unique trial number and offset | New fork | On |
| 7 | Withdraw canon | New fork | Off |
| 8 | Select calibration v2 | v2 | Off |

Each repetition creates a new fork from v1. During steps 2–4 the packets must match. At step 5 the earlier citation must still show the 6 cm offset, while the following reader must show 8 cm. At steps 6–7 only the following reader should see the new offset. The missing canon and selected version cues must update independently.

Every observation checks the actual revision heading, selected-version shortcut, warning, selected revision cue, open tab and complete displayed snapshot. Each browser download must equal its corresponding CLI packet byte for byte after restoring the CLI's single newline. The checker also verifies the filename, current generation, exact output, input identities and order, warnings, workspace, lack of a lock and embedded SHA-256. The logged SHA-256 covers the complete downloaded file, including its embedded checksum. Full packet files are discarded. Each store ends with CLI verification.

Three negative controls exercise the checker with local copies of the initial downloads. It must reject an added byte, a correctly serialized v2 packet presented as the cited v1, and a stale generation. These controls do not alter the app, server or downloaded files. The independent log check compares citation digests across both stores and compares live digests when the selected revision is one of the original two. Fork timestamps can differ by store.

## Timing and interpretation

The initial observation is at time zero after browser setup. A monotonic schedule starts subsequent writes at multiples of the requested interval. Each pair finishes before the next action, and a late cycle remains in the log. A full schedule covers 2,400 seconds plus setup, final observation and cleanup. Each store produces 121 pairs at generations 1–121, with 45 identical pairs and 76 distinct pairs. Expect 15 new calibration forks, 30 unrelated staff changes and 54 total revisions per store. The two stores together yield 484 downloads.

A refresh fails if the expected generation and settled panel are absent 12 seconds after CLI return. The app normally checks every 4.5 seconds. The download limit is 10 seconds from starting the export. Other CLI calls have a 15-second timeout. These limits apply only to this replay. Logged refresh times include observation overhead. Initial values measure readiness at setup. Pages must report visible throughout. Visibility is the browser's Page Visibility state, independent of keyboard focus. This checks settled observations under serialized changes. It does not measure competing writers, background tabs, sub-frame rendering, production reliability or device coverage beyond the stated setup.

## Pilot evidence

The 20-second pilot used a fresh local Git archive of `b3ae65359a36208b4e44d8502cf18e3dccc6e6f4` and a clean build. All 185 archived files matched the original archive after building. Python 3.12.16, Playwright 1.62.0, Chromium 158.0.8127.0 and Firefox 153.0 ran one complete eight-write sequence. The evidence is in `pilot.jsonl`. Standard error was empty.

| Store | Pairs | Identical | Distinct | Peak refresh | Peak download | Largest start delay |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SQLite | 9 | 3 | 6 | 4.488 s | 0.412 s | 0.034 s |
| JSON | 9 | 3 | 6 | 4.279 s | 0.580 s | 0.046 s |

The measured window lasted 165.253 seconds. Both stores reached generation 9 with 12 revisions. The exact readers retained cal v1 at 6 cm through each update. The live readers returned to 8 cm after the temporary convergence, followed the v3 fork at 106 cm, then returned to 8 cm. All 36 packet downloads matched the CLI. The independent checker accepted the complete log. It rejected three modified copies containing a substituted live revision, a stale generation or a missing final line.

The SHA-256 of `replay.py` is `ca095a35d582c0bad86a832dc1be5693290f7eb59b30ef79e796ad79ea0af122`. The SHA-256 of `pilot.jsonl` is `2ea14174134142e638816e8378f1f0542e8c03feccc90b0a0c1ffc4fa2857d55`. This short pilot establishes the workflow and observed bounds for one sequence. The 120-cycle run requires its own log.
