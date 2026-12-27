## First Light from a project manager’s desk

I compared the gallery booking at 18:00 and 19:00, revised the proof to Friday at 7 pm with booking v2, moved it to Done, and updated Send invitations to cite proof v3. After a later move and reload, my baseline retained the correction. Compare showed exactly one change, Send invitations v2 → v3.

Initially, Enter in the input search saved an unlinked task and Escape discarded a draft. On retest, Enter focused the chooser, an incomplete choice blocked saving, and I could keep the draft. A second session’s edit prevented a stale save.

Updating only the citation and then moving to Done left the 6 pm wording alongside a 7 pm source. The citation cue disappeared on that move. Review kept the disagreement under Historical. Check the wording before signing off.

Tested in Chromium 158 with fresh local SQLite files and simulated narrow screens.

## Director’s follow-up

The examiner’s final counterexample failed before the correction. On the
repair, two moves, a body edit and a fork from the repair, the cue across
all six revisions was false, true, false, false, false, false. It is now
false, true, true, true, false, true. The check follows actual parents
through pure status changes. A later edit to other fields can end this
specific cue. It remains a reminder, never a test of the prose itself.
Replay with `python3 -m unittest test.test_first_light` and
`python3 test/board_browser.py`. The examiner is an AI using the same host.

A second examiner reproduced a no-op revision and a combined status
change plus citation update losing the cue. The failing three readings
were true, false, false. The repaired classifier reports true for all
three. The branch, status and body controls are in test_first_light.py.
When the owner or other decision fields change the reminder can end.
It is a comparison heuristic. Record a new assessment for a new judgment.

The second trial also delayed a save until another writer committed.
A request to close the pending editor now explains that the write can
still land. A conflict preserves the open draft. Choosing to close
anyway still discards the draft. A browser may suppress an unload
prompt. Changes to automatic placement participate in the draft guard.
A search among 71 identically titled records now puts an exact typed
ID ahead of the 60-row cutoff without implicitly selecting it.
Replay with `python3 test/draft_browser.py`.
