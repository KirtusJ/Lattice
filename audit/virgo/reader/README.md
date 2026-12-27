# What the original 80 jobs missed

We repeated issue 1 on 66209d1, using a fresh export compared to the
shipped reader. The four queries include an exact self-ID in a synthetic
3–4–12 millimetre case. The test clicks the actual screen positions.
The first probe used Escape to dismiss a nonempty search box. That can
clear the input and leave the dialog open, so the retained harness uses
the visible dismiss control. Both affected engines reproduced all three
reader findings. See first-chromium.txt and first-firefox.txt.
The separate guide review handles the hidden image.

The first repair separated control groups and provided an opaque backing
under the scale. Our first search implementation shadowed the lookup
array inside a loop and failed to open matches. The corrected build
matched all endpoint expectations. The raw contrast readings sample
the surface behind the stroke with its own ink hidden. This measures
specified ink versus the actual substrate at DPR 1, excluding endcaps,
rather than a human perception or accessibility verdict.

The first enlarged sweep still found a conflict at 320 × 240 in both
engines. The second layout uses a shorter header on the shortest screens.
The s1 and s2 tables cover 510 sizes in each headless browser, with
fixed viewport and synthetic input. Use a recent built checkout to run

```sh
python3 -B audit/virgo/reader/review.py chromium --compare
python3 -B audit/virgo/reader/viewports.py firefox docs/example/Local-Group.html
```

Use either browser for each script. To reproduce the initial failure,
run the review script from the built alpha.5 root by its absolute path
with --compare --observe. The transcript names distinguish discovery
from later tests on the finished candidate.
