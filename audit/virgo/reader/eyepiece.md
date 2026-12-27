# A measurement endpoint in a crowded view

Start at Virgo Cluster, isolate its 161 records, show all, then measure
from M87 to the Milky Way. Switch to 2D and try X–Y, X–Z and Y–Z. At
1366 × 768 CSS pixels the violet Milky Way reticle in Y–Z is centred near
(647, 626). Aquarius III projects within a pixel of that centre. The small
symbol on top could take the click and silently replace M87 in the pair.
The reader now gives a reticle's centre priority. Search by ID remains
useful for overlapping points, including `aquarius_3`.

Run from the repository root with Playwright installed. An optional second
argument selects a standalone export in place of `docs/example/Virgo.html`.

```sh
python3 -B audit/virgo/reader/eyepiece.py chromium
python3 -B audit/virgo/reader/eyepiece.py firefox
```

Both engines ran the same script on two development exports. The test
uses a 390 × 844 touch viewport for the group chooser and a fresh desktop
viewport for the ruler. Both use reduced motion. These are emulated
interactions at fixed sizes. A layout change may require locating the
reticle again.

| Engine | First export, exit 1 | Revised export, exit 0 |
| --- | --- | --- |
| Chromium 158.0.8127.0 | AssertionError: Aquarius III | Milky Way, reversed pair, 16,519 kpc |
| Firefox 153.0 | AssertionError: Aquarius III | Milky Way, reversed pair, 16,519 kpc |

All four runs reached these observations before the click. The summary
omits local paths and tracebacks.

```text
touch Virgo Cluster -> M87 (NGC 4486)
touch Local Group -> Milky Way
X–Y 16,134 kpc, 3D 16,519 kpc
X–Z 16,378 kpc, 3D 16,519 kpc
Y–Z 4,152.7 kpc, 3D 16,519 kpc
```

The first export had SHA-256 prefix `6b17f271e859a9c7` and the revised
export had prefix `8338fd07a9fd363d`. These identify the two trial files
only. The script checks displayed values and the two selected identities.
It does not independently validate catalogue distances.
