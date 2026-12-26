# Historical warnings and concurrent links

Internal engineering and QA observations for the [one-hour review](charter.md). This covers fresh-audit items 4 and 5. The same contributor implemented and checked both fixes, using synthetic local data. Changes in interfaces, graph risk, revision lookup, CLI parsing or store locking require replay. No certification or estimate of failure frequency follows.

## Historical warnings

**Criterion.** When viewing a specific revision in a live workspace or saved baseline, show a warning if any reachable pin disagrees with that view's selection or lacks canon. An old root by itself should show only the selected-version cue. A historical indirect warning must open the actual source of a changed pin, even when the selected branch has dropped that dependency. Direct alerts take precedence. Guidance forwarding never suppresses dependency review.

**Control abe0b79.** Approval v1 and v2 cited Bridge v1, which cited Rules v1. With Rules v2 selected, Chromium showed an indirect alert only on Approval v2. Both CLI packets flagged Rules v1. A different branch with no inputs must stay clear even when the selected branch has a warning. The original behavior satisfied the latter case. Simply copying the current risk into old panels would break it.

**Corrections.** At e5810f9, the Python binding walks exact revisions in minimum-depth order and checks each source's outgoing pins. This catches cycles that return to the old root. The Humboldt panel names one nearest warning and links to the exact citing revision. It never launches the selected graph's path finder for that historical alert. A pin to a record absent from the baseline now says so explicitly. At this first fix, a 160-character title overflowed the review button by 78 CSS pixels. At 8ccbd90 the title moves to a wrapping paragraph. The Chromium replay checks the button dimensions, keyboard activation, matching source version and baseline read-only state.

At 98e1c83 the inspector skips a redundant historical traversal when the direct pins all match, and each target has zero selected risk. To justify the shortcut, consider the first problematic edge on an exact path. Every preceding edge points to a selected revision. Consequently the exact path from the first target to the source of that problem is also a selected path, and its first target has nonzero risk. The shortcut cannot skip that witness given correct selected risk. The raw-record check below challenges this dependency without using the product traversal to compute expectations.

## Concurrent CLI link changes

**Criterion.** A replacement link list must be based on the generation that the caller expects and the store accepts. A competing accepted link must survive a stale command and a subsequent fresh retry.

**Control abe0b79.** Start with A → B at generation 1. A second store commits A → B,C after the command reads generation 1 but before it attempts its write. With an explicit expectation of 2, linking D yielded B,D and unlinking B yielded no links. Both lost C in the resulting selection. The older revisions survived. Default expectation and explicit 1 both rejected these writes. This deterministic schedule exercises a deliberately anticipated future expectation, not a typical race frequency.

[SQLite isolation](https://www.sqlite.org/isolation.html) explains why transaction scope matters. Lattice starts its write transaction after the CLI has already read a snapshot. The JSON driver also reads separately before locking for publication. In e5810f9, link and unlink check the explicit generation before computing a new list. The store still checks the generation at commit.

Across SQLite and JSON, both operations and three expectations (default, 1, 2), all 12 stale attempts returned an expected-generation conflict. Each of 12 fresh retries at generation 2 preserved C and made its requested change. The tests use real stores and a scheduling wrapper at the read boundary.

## Evidence and replay

The new regression file detected four inspector failures and four future-generation subtest failures on the original code. All six top-level tests passed after correction. The extra generated check uses Python's queue over raw versioned edges and examines rendered HTML. Seeds 3721 through 3752 produce 32 imported workspaces, each with 24 revisions, assessed in live and locked selections. These graphs include parallel relations, branching and cycles. Counts describe this corpus only.

| Panel | Clean | Direct | Indirect | Total |
| --- | ---: | ---: | ---: | ---: |
| Historical | 285 | 551 | 188 | 1,024 |
| Selected | 142 | 280 | 90 | 512 |

All 1,536 alert classes matched. All 188 historical indirect buttons pointed to a nearest exact source. A chain with 25,000 revisions used zero extra warning traversals when clean and one after canon withdrawal at depth 24,998. Its button identified the source at depth 24,997. This checks traversal counts, without a latency guarantee. Only the first problem is explained inline. The packet supplies the full set of warned revisions.

Run from the built source checkout with the optional Playwright dependency and a Chromium executable. The panel tests need the rebuilt Humboldt program.

```sh
make all
python3 -B -m unittest test.test_revision_integrity test.test_workspace test.test_storage test.test_ports -v
LATTICE_CHROMIUM=/path/to/chromium python3 -B test/revision_integrity_browser.py -v
LATTICE_CHROMIUM=/path/to/chromium python3 -B test/browser.py Browser.test_inspect_path Browser.test_history_actions_fork_and_reversal -v
python3 -B audit/volume/replay_integrity.py
python3 -B audit/volume/replay_integrity.py --chain
```

**Readback.** A fresh archive of 98e1c83 built on Linux x86-64. The commands above passed 35 unittest cases, one targeted Chromium test, two existing Chromium tests and the two generated checks. Chromium 158.0.8127.0 ran with Playwright 1.62.0. A separate rerun of the previous audit's concurrent-writer control produced one winner and seven conflicts in each of 16 rounds per store, with every export verified. That last control covers normal generation contention rather than the anticipated-generation schedule above. The claims for these two corrections are supported in this scope. Other environments and future integrated builds require separate checks.
