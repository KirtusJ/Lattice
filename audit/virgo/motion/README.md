# Does the name stay attached?

At a fixed pointer near the middle of the Local Group reader we compared
each label's next text origin with the position obtained by applying
the wheel zoom to its previous origin. This measures the displacement
left over in CSS pixels. Fixed-size text can contribute even at a stable
anchor. We counted displacements greater than 30 px separately from
appearances and disappearances, using the same test and threshold as
the [earlier observation](https://github.com/KirtusJ/Lattice/tree/a5c9933c4777374a48a4b33e44e979f958a25a17/observations/atlas-zoom).
See [dynamic map labeling](https://pubmed.ncbi.nlm.nih.gov/17080799/)
for the distinction between continuity and the quality of a single frame.

## What changed

Local Group, reduced motion, 1480 × 950, synthetic wheel, Chromium and Firefox.
The 24 combinations vary browser, view, label density and marker enlargement.
Each starts on a fresh page and covers 240 frames. All returned to their
starting displayed zoom with zero missing Milky Way labels.

| Build | Worst selected residual | Over 30 px / paired origins | Entered | Exited |
| --- | ---: | ---: | ---: | ---: |
| alpha.5 | 192.54 | 1,590 / 73,505 | 1,920 | 1,920 |
| V6 | 10.53 | 1,006 / 73,844 | 1,816 | 1,816 |
| V12 | 10.53 | 527 / 74,351 | 1,616 | 1,610 |
| V16 | 10.53 | 527 / 74,351 | 1,616 | 1,610 |

The second protocol uses the default view with a normal and a small
delta in both engines. It overlaps the first protocol. In those four
runs the selected maximum fell from 198.08 to 3.82 px, yet the worst
residual **across all names rose from 253.24 to 300.46 px**. In the
24 combinations the worst remaining value is 331.88 px. Collision
avoidance still moves secondary names. A claim of seamless motion for
every label fails. Captured strings are keys, so duplicate truncated
names can confound identity. These are paired screen observations,
with correlated frames and changed visibility, fonts and rendering.
They cannot measure human comprehension, or predict other devices.

## Regional orbit and draw cost

[The orbit probe](../reader/travel.py) uses Virgo and discards the
first 12 of 108 keyboard rotations. With automatic labels each browser
submitted the Milky Way title on 60 of 96 observed frames at V7 and
96 of 96 at V9 and at closure. Turning off labels gave zero each time.
We now [reuse sphere shading](https://developer.mozilla.org/en-US/docs/Web/API/Canvas_API/Tutorial/Optimizing_canvas)
within a pose. In the final trials median instrumented draw times with
automatic labels were 6.3 ms in Chromium and 12 ms in Firefox. The
95th percentile intervals between animation callbacks were 60.7 and
25 ms. The browser, concurrent load and instrumentation all affect
these numbers. They are neither GPU timings nor a guaranteed frame rate.
See [Chromium](../qa/closure-chromium.txt) and [Firefox](../qa/closure-firefox.txt).

## Replay

From a built checkout with the Playwright browsers, run

```sh
python3 -B audit/virgo/motion/anchor-trial.py.txt
python3 -B audit/virgo/motion/compare.py.txt
python3 -B audit/virgo/reader/travel.py chromium
python3 -B audit/virgo/reader/travel.py firefox
python3 -B audit/virgo/motion/summarize.py
```

The last command checks retained results and prints the [comparison](results.txt).
The first two scripts use the same offline file path on either release.
