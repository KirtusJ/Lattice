# Plan a project with Lattice

Imagine a small library preparing **First Light**, a photography exhibition.
The room is booked and the prints are up. Opening night just moved an hour
later. You need to catch the time on the invitation before the mailing goes out.

Open **Workspace data → Examples → First Light** to work on a fresh copy.
A missing workspace also starts with First Light. Existing research
workspaces without work items open on Mesh. Choose Board to add your
first task.

## Trace the mistake

1. Open **Check the invitation** by its title. The linked Gallery booking
   on the card opens the exact earlier source. The inspector on the work
   item shows the changed input and Jules’s disagreement.
2. Open **Review pins**. Compare the pinned booking with the selected
   revision. The start moved from 18:00 to 19:00.
3. Leave Gallery booking selected. Choose **Revise with inputs** and
   change the text to “Friday at 7 pm in the east gallery.” Save.
4. Open **Send invitations → Review pins**. Compare the original proof
   with the corrected one. If the mailing instructions still fit, choose
   **Update citations**. Otherwise choose **Revise with inputs** and
   edit the instructions. Check the exact inputs before moving the card.
   If you followed these steps without extra edits, `trace send` now
   reaches proof v2 and booking v2.

![The inspector shows a changed Gallery booking and Jules’s disagreement on the selected invitation.](screens/inspect.png)

Try the other choice in a fresh copy. **Update citations** changes the
pin while leaving the 6 pm wording intact. **Citations changed** reminds
you to reread it. Moving the card preserves this cue through status-only
changes. Other edits can end the cue even when the time is still wrong.
The software cannot verify the meaning of your text.

## Read Review

| Queue | Use it to |
| --- | --- |
| Open checks | Inspect changed inputs, records without canon, pending or invalid judgments and current objections or requests to revisit. |
| Historical | Read a judgment on a different revision. A rollback can make it current again. |
| Topology | Inspect loops and isolated records. Both can be intentional. |

A record can appear in multiple queues. **Impact** shows downstream work.
The raw `diagnostics` query keeps historical warnings for clients that
need every mismatch. An empty queue says nothing about a missing link.

**No canon** means the author has left a choice open. A selected revision
remains available to read. Choose canon explicitly before moving an
unsettled card. A review of an earlier revision never approves a new one.

## Save the agreement

Use **Save baseline** on the live board. A baseline holds the selected
revisions and canon choices across the workspace. Select it above the
columns and choose **Compare with live**. Return to live to make edits.

The illustration below is a separate exercise. Move Send invitations to
Done, save B1, then move it to In review and save B2. Open B1 again.
The earlier card still says Done. Live work and B2 say In review.
Keeping the changed input visible is intentional.

![The saved B1 selection shows Send invitations in Done while live work has moved to In review.](screens/earlier.png)

For significant decisions, add a record explaining who decided what and
why. Back up the full export separately from the working file. Anyone
who can replace the file can also replace its baselines.

## Start your own board

Choose **Workspace data → New**. Add a task with **Add work** and give
it a concrete next action. The owner field is a free-text label. To
link evidence, search for an existing record and choose the specific
result. Clear the search to continue without an input. Add more links
through the inspector.

Use **Move** or drag the card to a column and confirm. Use Tab and Enter
for the keyboard path. Each move creates a revision. If someone cites the
work item, a move can trigger a new warning. Keep a separate decision
record when the approval depends on content independently of routine
status changes. The role of a record stays independent of its column.

![The opening board in the light theme, with two completed work items and two open checks.](screens/light.png)

On narrow screens, scroll through the columns vertically. The same Move
action is available without dragging.

![The To do column and the start of In progress on a narrow screen.](screens/portrait.png)

## Link a workflow to a script

This example creates a separate file. Run from a built checkout with a
fresh destination.

```sh
./lattice --db opening.sqlite init --sample first-light
./lattice --db opening.sqlite --pretty show proof
./lattice --db opening.sqlite --pretty diff 'Print proof'
./lattice --db opening.sqlite --pretty impact room
./lattice --db opening.sqlite --pretty review-context send
```

The final query finds Jules’s objection through the cited proof. An
outgoing packet on its own need not include it. See the
[integration guide](integration.md) for matching a packet and its review
context, including how to check a snapshot before writing.
