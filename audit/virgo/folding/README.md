# Which records return after zoom?

[Taylor's four challenges](../../../taylor/places.csv) exposed a real
boundary error. At 40.5 CSS pixels, one press each of Zoom in and Zoom out
hid four of five listed records. The selection itself stayed put. Both
browsers reproduce the error with the old scripts.

## What counts

* A **centre** is a record's stored position. Distinct records can have
  the same position or project to one pixel.
* A **group** uses an exact, nonblank text value of the supplied list
  field. Virgo has 354 such lists for 998 records and 460 unlisted records.
  Having no list here says nothing about physical membership. A list may
  have one member. A pair alone never folds.
* A **disk** is a draw call for a locator or scaled radius. The folded
  view keeps the list's first record and any selected endpoints. Each
  occurs at its own position, once. A folded count gives no extra centre.
  Unknown radii can give zero disks in true scale. A selection reticle,
  a nameplate and a dashed outline are separate marks.

## Paired tests

We used freshly generated [offline pages](../../../core/atlas.py) and
the [browser controls](check.py) at 1240 × 875 with reduced motion.
The comparison substituted the frontend assets of `626c36b` in the
same exporter. The shell's explanatory text changed separately. On that
baseline, four of the first seven tests failed per engine. With `116b442`
all seven passed on Chromium and Firefox. A separate edge case below
led to an eighth test. [Recorded results](results.txt) include both
engines, the old failures and the final replay.

| Challenge | Observation |
| --- | --- |
| Keep one ID selected | Find C in a five-member synthetic list. All 20 keyboard zoom steps at five pan offsets retained C. With the ruler on D the folded view also kept D and the first record A. The separation stayed 7 m. |
| Split five members | In X–Y we derived each marker position from the focused record, stored offsets and visible ruler. The five distinct expected positions each matched one disk after the split. In a separate Z-only list all five disks coincided in X–Y. Turning off enlarged markers left seven centres, including two controls, and zero filled disks. |
| Move a pair | The five-member list changed state at the same zoom after each pan. In 3D we also panned and turned five times with a separate two-member list and an unrelated record between its members. The three predicted positions each matched one disk within 0.001 CSS pixel. |
| Cross the split and return | A 27 m list and two control records at Y = ±182 m give an initial fit of 1.5 px/m. After multiplication by 1.4 and its reciprocal the extent returned as 40.49999999999999 px. The old comparison rounded down. [The repair](../../../frontend/assets/places.js) rounds the extent to 10⁻⁷ px before testing the half-pixel boundary. Five consecutive round trips kept all seven disks. The Z-only test had failed at the same tie. |

The other failures concerned the explicit Visit override and an inspector
message. Panning a visited, co-located list collapsed seven disks to three
without any zoom. After repair it stays open until Overview or choosing
a record outside the list. An unlisted record now retains “No group listed”
after the inspector writes the record ID.

For the real M66 list, Find selected `pgc_34612`. Seven zoom-out and seven
zoom-in steps matched **5, 5, 5, 5, 5, 2, 2, 2, 2, 2, 5, 5, 5, 5, 5**
expected positions within 0.01 CSS pixel in each engine. The two were
the selection and `pgc_34695`, the list's first record. This sequence
also passed before the repair. It missed the tie. The final test adds a
separate identity check. Isolate the list, then click all five disks from
left to right and compare the five inspector IDs to the export in X order.

## The edge of the frame

In `116b442`, press the minus key once in the X–Y test, then press the left
arrow 26 times. The scale is 1.2 px/m. A is outside the map. E is 2.2 px
inside. The old footer said “0 / 7 centres in view” but disabling folding
showed one. The group count had depended on the first record's position.
Both engines reproduced the discrepancy.

With [the corrected counter](../../../frontend/assets/atlas.js), the same
pose has zero individually represented centres and one folded group with
one hidden member. One more pan takes E offscreen and removes the folded
count. Disabling folding at the original pose reveals E without moving the
camera. The footer counts groups with at least one hidden centre in bounds.
Its count of individual centres excludes those hidden members. The
denominator is the sample size or the isolated list size.

## Replay and limits

From a built checkout with Playwright browsers installed, run

```sh
node audit/virgo/folding/boundary.cjs
python3 -B audit/virgo/folding/check.py -v
LATTICE_ENGINE=firefox python3 -B audit/virgo/folding/check.py -v
```

[The direct check](boundary.cjs) probes list lengths 3, 5, 16, 161
and 4,096 at three world scales, exactly on each split and 10⁻⁵ px
to either side. It makes 9,000 checks through repeated zoom reversals.
The numbers are deterministic test cases. They give no user error rate.

A first instrument counted an outlined ring as a second locator. The
retained trace records only filled circles and image stamps on the main
canvas. Position matching can detect a missing disk replaced by a second
disk at another expected position. It cannot identify two completely
overlapping disks by appearance. The observations establish neither
individual clickability in a crowd nor catalogue completeness, scientific
accuracy, physical association, raster visibility or performance.
