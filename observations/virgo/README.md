# What a millimetre changes

This supplement preserves [the tested main tree](https://github.com/KirtusJ/Lattice/commit/7f98dd890679a2821f530504dc7498c224c17eca)
and adds the post-publication evidence in this directory. The [parent
review](../../audit/virgo/README.md) governs the release. The final
delivery also includes these materials under Delivery. The text files
use the delivery paths. For this checkout run the commands below from
the root of a built tree.

## Try the gauge

Open the raw [original](Plane/In-plane.html) and [raised](Plane/Raised.html)
files in a browser. Measure from A to C. Compare X–Y and U–V in 2D.
Only one of the two measurements admits a plane that keeps all six
distances. The [same four markers](Plane/Gauge.json) appear in both
locks. See [the drawing](Plane/README.txt) for the arithmetic.

## Replay

```sh
make all
python3 -B observations/virgo/Plane/verify.py
python3 -B observations/virgo/main/switch.py.txt
python3 -B observations/virgo/main/checkout.py.txt 7f98dd890679a2821f530504dc7498c224c17eca
```

[Thirty commands](main/Read-me.txt) completed on the fetched release.
The [motion trial](main/switch.txt) adds 600 round trips on two pairs
with motion enabled, checking full separation and axis direction.
[Eleven comparisons](main/history.txt) link the commits on main to
the finer-grained construction bundle.
