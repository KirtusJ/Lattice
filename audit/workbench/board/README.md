# Does moving work change the evidence?

On 27 December 2026 UTC we used the fictional First Light exhibition
and disposable workspaces. The question was whether an operator could
record progress, inspect a changed input, and get back to a saved
selection without silently changing any citation.

## What a move means

[Board](../../../frontend/assets/board.js) uses a normal `Work item` revision.
The [projection](../../../core/board.py) reads the selected head for each
ID, even after a rollback. Only four exact `facts.status` strings have
named columns. Other values appear under Unclassified until the user
chooses a replacement. Neither role nor canon supplies a status.
The optional owner is text and grants no authority.

A move replaces the status in a copy of the facts. The server provides
the remaining JSON as text so a browser does not rewrite numbers such
as `-0.0` or `1.0`. Revision metadata changes. The record keeps its role,
body, links, components, payload and other facts. The source generation
and snapshot must still match. A saved baseline and an item without
canon both disable movement.

**Important boundary.** A work item can itself be evidence. If another
record cites that card, moving it produces a different selected revision
and the existing pin can become stale. The confirmation warns about
incoming links. In First Light, moving the invitation proof left the
booking untouched and the proof pinned at booking v1. The mailing task
still cited proof v1 and now had a direct warning. Jules's disagreement
remained on proof v1. Selecting that revision again restored its current
disagreement. Use a separate source record for evidence whose identity
should survive a status change.

In a trial, updating a pin left a 6 pm proof citing a 7 pm booking.
A later move hid the Citations changed reminder. The corrected
[inspector rule](../../../core/review.py) follows the parent chain back
through changes to status alone before testing for a pure change of
input versions. A move without a prior pin change creates no reminder.
The [controls](../../../test/test_board.py) include a second move,
a changed owner, a different relationship type and an edited conclusion.
Changing more than the status can end the reminder. Its absence cannot
establish that anyone accepted a decision.

## Findings and corrections

* [Taylor's scenarios](../../../taylor/moves.csv) ran in the [browser](../../../test/board_browser.py)
  and through [both stores](../../../test/test_first_light.py). Send invitations
  moved from To do to Done, then to In review. Reload preserved the live
  position. B1 retained Done and showed the live difference, B2 retained
  In review, and Print proof retained To do. The browser also tested
  drag cancellation, a keyboard move, explicit citation repair, a
  withdrawal of canon, a rollback and two stale writers. One test swapped
  the entire file after reading the work item but before applying the
  change, with the same ID and generation. The replacement stayed intact.
* In an early trial Enter in the input search could save an unlinked
  card. Enter now focuses the chooser. A search with no selection blocks
  submission until cleared or resolved. Selecting the booking identifies
  the exact revision and clears the validation error. The regression
  includes one exact match and no matches. Text that looks like markup
  remained text. The shell also hit the Humboldt data limit during
  development. Grouping static markup in the existing shell literals
  restored the build.
* The welcome project initially put three isolated tasks in the same
  queue as two active checks. Topology now has its own view. A cycle
  with a stale pin can appear in both queues. [Judgment checks](../judgments/)
  cover pending, historical and invalid assessments. The card summary
  counts only settled judgments on the selected work revision.
* An empty workspace opened Board and could switch to Mesh. A crowded
  case exercised 101 tasks in one column and one unclassified task.
  The UI pages 20 cards per column. Above 20 work items a local title,
  ID and owner search covers the filtered cards beyond the first page.
  Touch controls worked at 390 × 844. Checks for horizontal overflow
  covered seven widths from 320 to 1440 pixels.
* [Replay](replay.py) used the incoming CLI on JSON and SQLite. The old
  CLI rejected a stale generation with exit 3. Its export matched the
  current canonical bytes. It saved a second move and lock and withdrew
  canon. The current writer restored canon and selected an earlier
  revision. Both clients then agreed on the live and two saved records.
  The first harness mistakenly expected a newline after export. Export
  emits the exact document bytes and show appends a newline. The corrected
  check distinguishes them. This tests the incoming command line only.

## Scope and reproduction

All nine focused unit tests passed in 1.570 s. Ten board scenarios
passed with Playwright 1.62.0 on Chromium 158 in 20.050 s and Firefox
153 in 28.336 s. The Chromium pass included captures. A further
baseline check on each engine confirmed that keyboard focus returns
to Save baseline. A separate Chromium run passed the 32 existing
browser scenarios in 81.915 s. Two local Chromium runs produced matching SHA-256 values for each of the five
PNG files. This checks the rendered application on this host. It does
not measure comprehension or certify assistive technology support.

The synthetic import contained 25,000 work items, 24,999 links, one
baseline and 25,000 withdrawals of canon. The document occupied
9,331,367 canonical bytes. All four groups held 6,250 items and each ID
appeared exactly once. Five successive calls to `cards` took 0.2421,
0.1480, 0.2850, 0.1911 and 0.5888 seconds on a shared Linux host during
other browser and build work. These are individual measurements of the
projection on an already validated and indexed selection. They exclude
loading, graph construction, transport and browser rendering.

From a repository with the incoming commit and browser prerequisites
available, run the following in a trusted checkout.

```sh
make all
python3 -m unittest -v test.test_board test.test_first_light test.test_compact
trial=$(mktemp -d)
git archive 7f98dd890679a2821f530504dc7498c224c17eca core backend lattice | tar -x -C "$trial"
PYTHONPATH=. python3 audit/workbench/board/replay.py "$trial"
LATTICE_BOARD_CAPTURES="$trial/screens" python3 test/board_browser.py -v
LATTICE_ENGINE=firefox python3 test/board_browser.py -v
python3 test/browser.py -v
```
