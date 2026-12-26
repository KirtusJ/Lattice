# Field navigation and frame comparisons

A separate examiner ran the browser and reported failures to the implementer during development. Both worked on the same Linux x86-64 host. Each checkpoint came from a Git archive and a fresh build. Tests written later were copied into the matching archive. All use the real CLI, a disposable SQLite database, the local server and Chromium. Each case compares the exported workspace bytes before and after navigation. None recorded a change to those bytes.

## Checkpoints

Each cell counts passed test methods over methods exercised. Subtests and browser error handlers can report several failures for one method. The test set grew during the review. Earlier cells include individual replays of added cases, including the caption and empty search checks.

| Frozen source | [Transitions](transitions.py) | [Sampling](sampling.py) | [Time controls](time_controls.py) |
| --- | ---: | ---: | ---: |
| V7 `ab3c9c8` | 2/10 | 1/3 | Controls unavailable |
| V9 `e3aadb6` | 9/10 | 3/3 | 3/6 |
| `2cbeb51` | 9/10 | 3/3 | 6/6 |
| `5868bb9` | 10/10 | 3/3 | 6/6 |

## Failures and controls

| Action | Earlier observation | First passing checkpoint tested here |
| --- | --- | --- |
| Enable Field in Glass Bay, switch to Records, set Projection to 2D, select Field pack | The inspector stayed busy. Mesh.transform tried to access a missing SVG label on a Field point. | V9 |
| In the last revision frame choose Field pack, toggle Field, choose Crew note, toggle back | Both switches reset the current record to Tide gauge v2. The frame itself stayed fixed. | V9 |
| Use Locate and ten zoom steps, open Time, change renderer, return to live | Time opened with 0 of 17 points in view. In separate trials switching to local 3D in Time or on return left zoom at 1863%. Zoom in reduced it to 1200%. | V9 |
| Locate at high zoom, then close the inspector | Resizing discarded the pan. All 17 points left the view. | V9 |
| Shift-drag a singleton two pixels beyond the left edge. Hover and press two pixels inside the edge. | The readout said 0 of 1. The invisible point showed a hint and opened an inspector. | V9 |
| Filter a 422-link star down to one link. Select each endpoint in turn. | The same edge alternated between Sampled links and All links. A separate 420-edge case with one self-link also incorrectly claimed sampling. The background threshold at 2,100 versus 2,101 behaved correctly. | V9 |
| Hold one genuine First survey slice request while changing from Revisions to Baselines. Attempt Compare from here if enabled. | V9 compared the previous axis with the new one, reporting 17 changes under “From Reading frame…”. A valid comparison between First survey and live shows one change. | `2cbeb51` |
| Navigate the frame picker with 24 Down and 10 Up presses per run | At 300 records the picker followed the sequence. At 340 it alternated between r000 and r001. After narrowing to r3, it alternated between r300 and r301. A search without a match showed just the unrelated current item. | `2cbeb51` |
| Select r0000, r1999, r2000 and r2200 among 2,201 isolated records | All four markers and hover targets were present. The first two selected captions had 720 opaque pixels in the test area. The last two had zero, corresponding to the 2,000-candidate cutoff. | `5868bb9` |

The 75-record tree checks start with 40 local vertices. The desktop and touch tests use XYZ coordinates from the field response and a separate Python projection to choose points. They exercise IDs beyond that local set, a 50-record role filter, depth exclusion and recovery, and a trip through the plane. The time tests also exercise changed target versions, propagation, withdrawn canon, added and removed records, switching renderers during a comparison and returning from a 340-record mobile workspace.

The caption probe reads alpha in a 10 × 10 marker center and a 60 × 12 region inside the expected backing rectangle. It requires all 100 center pixels and over 600 backing pixels to be opaque for each selection. This measures caption presence for four fixtures at device pixel ratio 1. It cannot establish text legibility, discover every occlusion or assess touch accuracy on physical devices. The 390 × 844 mobile cases use Chromium emulation. The checks use reduced motion.

## Replay

The run used Python 3.12.16, Playwright 1.62.0 and Chromium 158.0.8127.0. Set `LATTICE_CHROMIUM` if using an installed Chromium executable. From the repository root, substitute any checkpoint above. The V7 commands omit the later time controls. Earlier failures produce nonzero suite exits.

```sh
revision=5868bb9
dest=$(mktemp -d)
git archive "$revision" | tar -x -C "$dest"
mkdir -p "$dest/audit/volume/field-review"
cp audit/volume/field-review/*.py "$dest/audit/volume/field-review/"
(
    cd "$dest" || exit 1
    make all || exit 1
    failed=0
    for suite in transitions sampling time_controls; do
        if [ "$revision" = ab3c9c8 ] && [ "$suite" = time_controls ]; then continue; fi
        python3 -B "audit/volume/field-review/$suite.py" -v || failed=1
    done
    exit "$failed"
)
```
