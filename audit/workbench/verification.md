# Independent workbench checks · 27 December 2026 UTC

I read the workflow and recovery paths at b1c629c and exercised the built copy in disposable local workspaces. I repeated the checks against the director's corrected working tree. No edits to the repository or supplied workspaces were part of this examination.

## Five failures and retests

I reproduced all five on Chromium 158.0.8127.0 before correction. The retests passed on both that engine and Firefox 153.0 with Playwright 1.62.0.

| Operation | Earlier result | Corrected result |
| --- | --- | --- |
| First Light, update proof citations, then save an unchanged revision | Reminder disappeared even though only time, parent and revision number changed | Both card and inspector retain the reminder |
| Revise with inputs and change only status to Done | No reminder despite unchanged 6 pm text citing 7 pm | Both surfaces show the reminder |
| Add work, delay the real save, let another CLI write win, press Escape, release the save | Draft lost after conflict | During the wait, Stay here has focus. On conflict the draft is editable and a warning advises copying it |
| Clear an existing fixed position using Automatic position, press Escape | Draft closed immediately | Keep editing has focus |
| Search for ID target among 71 identically titled records | First 60 excluded the exact ID | Exact ID available, no automatic selection, saved pin matches explicit choice |

One retest initially expected the pending confirmation to remain after the conflict. The error itself dismisses the confirmation. I corrected the check to verify focus during the wait and draft recovery afterward.

## Branches, edges and storage

I ran the same deterministic sequence on JSON and SQLite in each build. Each store had five work items, 64 transitions after setup, 21 revisions based on a nonselected parent, nine targeted repairs and five named baselines. For 85 live or saved selections per store I checked the card set, status, exact input preview, chosen versions, absence of canon, reverse warning distance and exact forward traversal from two roots. Separate Python walks used stored revision links and the expected selection maps. Each store rejected ten wrong-digest writes and ten batches containing a final missing selection. The full canonical document stayed unchanged on every rejection. Prior revisions stayed intact across accepted writes. Both stores passed verify. This is one seeded history, not 85 independent histories or a durability test.

## Recovery edge

On the corrected tree in Chromium, I saved a sidebar shortcut to task v2, restored an older JSON copy containing only task v1 at the same path and reloaded. Clicking the stale shortcut left an empty busy inspector and an unhandled missing-version error. A separate passive refresh after restoration showed the earlier card but reported a lost connection. I found no damage to saved revisions. The documented restore procedure already advises reopening clients. A citation reminder cannot establish that the decision is sound.

The first five fixes correspond to b04a488. After the additional restore correction in app.js (file SHA-256 beginning 93d6220f9db3), both Chromium and Firefox showed “Saved revision unavailable” with a “View selected v1” button. Activating it opened v1. Passive refresh also reached v1 and cleared the busy indicator on both engines.

## Parallel self-links

At b04a488, a Chromium check used a v2 work item with one self-link to v1 and a second type to v2. Review pins listed only the older relation. Update citations brought both to v3. Revise with inputs offered only one checkbox and left the second pin on v2, so the edited item immediately showed drift. This observation concerns the two paths at that revision. No earlier record changed.

## Director follow-up

The parallel self-link example supplied a further counterexample.
Both self-relations now appear in the grouped preview and are checked
by Revise with inputs when the target is checked. Both bind to revision
three on save. See test_parallel_self_citations in test/draft_browser.py.

One joint run lost a hover hint during time playback. A forced, late
delivery of the real resize callback after a pointer move reproduced
the loss with unchanged dimensions. The same-size path now preserves
the hint. This identifies a sufficient mechanism. The earlier failure
had no timing trace to establish its exact cause. See
test_late_same_size_observation in test/volume_picking.py.
