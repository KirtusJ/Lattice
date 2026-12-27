# Guide screenshots

The alpha.4 guides mixed images from four releases. In the checkout at
`b723838`, the nine linked files under `docs/screens` had the following
history. The version column comes from `core/document.py` at each file’s
last change. Git establishes when the images were committed. It cannot
identify the executable that produced them.

| Last change | Version in that tree | Files |
| --- | --- | --- |
| `d5f025f` | 1.0.0-alpha | `citations.png` |
| `aaabd2e` | 1.0.0-alpha.2 | `compare.webp`, `delta.webp` |
| `ff00656` | 1.0.0-alpha.3 | `archipelago-time.webp`, `empty-dark.webp`, `strata-zoom.webp` |
| `39bfd1c` | 1.0.0-alpha.4 | `regions-field.webp` |
| `d8a5529` | 1.0.0-alpha.4 | `regions-coast.webp`, `regions-bay.webp` |

To check one row in the Git history, run
`git log -1 --oneline b723838 -- docs/screens/delta.webp` and
`git show aaabd2e:core/document.py | grep '^VERSION ='`.

## Reproduce the nine views

Use a clean checkout of the release under review. Install Python Playwright
and its Chromium browser or set `LATTICE_CHROMIUM` to a trusted executable.
Run from the repository root with no concurrent source edits.

```sh
make all
out="$(mktemp -d)"
python3 -B audit/atlas/gallery/screens.py --capture "$out" > "$out/SHA256SUMS"
(cd "$out" && sha256sum -c SHA256SUMS)
```

[The capture script](screens.py) uses a fresh browser context per workspace.
It checks each server’s announced version against `./lattice --version` and
verifies the serving mode. The workbench uses temporary SQLite files.
The two Coast views use the [restricted reader](../../../docs/operator.md).
The [packet reader](../../../docs/example/README.md) opens as a local HTML
file after the CLI reproduces both the packet and HTML byte for byte.

| View | Steps and visible checks |
| --- | --- |
| Coast | Select **Can we compare visits?** in 3D. Four regions, four local records and one omitted pin remain visible. |
| Monterey Bay | Close the summary. Switch to light, open **Pacific coast → Monterey Bay** and choose **2D**. Four sections share the level with Bay survey. |
| Empty | Run `init` without a sample. The cloud appears behind **Start a mesh** with zero records. |
| Strata | Open **Field** with **Quartz arch exhibit** selected. The counter includes all 2,318 points, including groups. |
| Crown Rim | Select the pinned station. Use **Locate** and press **Zoom in** twice. Check that a subset of the survey remains in view and at least one excerpt has loaded. |
| Nine Knocks | Choose light in Settings. Open **Explore time → World**, compare tick 1 with tick 5 and expand the differences. Eight records entered and four left. Select **The Light Vote**. |
| Archipelago | Enter **Explore time** on **Moonwake regatta**. Day 15 shows 196 records, 366 links and one outside citation. |
| Cargo count | Return to live. Open **Lights for the skiffs → Review pins** and read the correction to 18 lights. Leave the edit unsubmitted. |
| The third bell | Open the packet reader. All eight citation points fit in the viewport. **Zero check** carries the warning. |

Chromium encodes the complete 1480 × 950 viewport at device scale 1 with
reduced motion. The script waits for fonts and two consecutive identical
captures before accepting each view. It writes the browser’s original
PNG or WebP bytes without cropping, compositing or conversion.

The development run used Playwright 1.62.0 and Chromium 158.0.8127.0.
Two early captures differed at six pixels on a rounded edge of the time
controls. The script requests full rasterization. Browser versions,
installed fonts and painting can still change pixels between sessions.
Use the checksums to verify the saved files. Compare the displayed states
as well when repeating the run on another machine.

## Publication capture

The application source at construction checkpoint `8da9768` added a
fallback for a selected Field nameplate. The director rebuilt the tour
and recaptured all nine guide scenes and five Atlas views. See the
[ledger](../ledger/README.md) and [application inputs](../ledger/product.sha256).
Run the nine-scene capture above in an empty directory and add the Atlas
scenes from the root of the same built checkout with

```sh
ATLAS_CAPTURE=/path/to/captures LATTICE_ENGINE=chromium python3 -B test/atlas_browser.py -v
```

The Atlas script opens the actual self-contained file. It observes canvas
calls and records the viewport without painting extra content. Its
instrumentation counts calls and labels, and wraps JavaScript methods for
those checks.

Between the first reviewed gallery and the replacement, 11 files matched
byte for byte. Three differed only at canvas edge x = 1124. Decoding both
RGB images at 1480 × 950 gave 858 differing pixels for atlas.png, 14 for
milky-way.png and 219 for vicinity.png. An independent run also encountered
this one-column variance with the same application. Preserve the original
bytes. A changed file needs inspection even if it is plausible that the
rasterizer, font loading or compositor caused it. Fixed file hashes verify
the published gallery. They do not promise pixel-identical recapture.

The Third Bell handoff is a separate print reader. Its teal diamond is
part of the archived HTML, regenerated unchanged with this release.
See the [independent catalogue checks](../catalogue/README.md).
