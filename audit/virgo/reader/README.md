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

## Two more ways to hide an endpoint

A tap on the selected foreground crosshair returned a different galaxy.
The [eyepiece check](eyepiece.md) follows it through an actual touch and
a comparison with reversed endpoints. A separate trial found a fit with
an endpoint underneath the header. Even after moving the mode controls,
a comparison between M87 and the Milky Way in Y–Z at 1024 × 768 hit a
shortcut at (210, 178). The fit now checks both ends against actual
overlay bounds before choosing magnification. The new centre at (230, 211)
received the map hit.

[The resize tests](fit.py) use CSS coordinates of the dashed line and
hit testing in the final document. For NGC 4270 and NGC 4522 in Y–Z,
510 sizes per engine produced zero covered centres, intercepted hits or
page errors. [The second test](pairs.py) resets its capture before each
state and requires two fresh endpoints. It checks both identities and
uses 18 viewports × 4 views × 5 pairs. Both Chromium and Firefox cleared
all 720 endpoint positions each. This checks centres, without requiring
that each whole label or hit disk is unobstructed. It cannot guarantee
that every possible window has room for every pair.

```sh
python3 -B audit/virgo/reader/fit.py chromium docs/example/Virgo.html --grid
python3 -B audit/virgo/reader/pairs.py chromium
python3 -B audit/virgo/reader/fit.py firefox docs/example/Virgo.html --grid
python3 -B audit/virgo/reader/pairs.py firefox
```

Three earlier Chromium processes [lost their page](../qa/interrupted.txt)
during parallel work. Two were exploratory multipair trials and one
a grid sweep. The same workload families completed in isolation.
[Repeating both together](../qa/overlap.py) on V16 with two Chromium
instances and then three also [completed](../qa/overlap.ndjson).
Builds, other processes and load varied. We have no established cause.
