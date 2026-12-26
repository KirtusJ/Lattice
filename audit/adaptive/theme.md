# Light and dark surfaces

The [adaptive commission](charter.md) asks for more readable dense views at both contrast polarities. A darker surface can still leave field outlines indistinct. A small screen can still occlude the focused action. A selected point can be legible while the rest of the captions fade into the background.

## Control

On 8a88aea, headless Chromium 158.0.8127.0 passed the text palette and settings traversal in [theme.py](theme.py). It failed the criterion for a field boundary against its fill. A computed 1.902 to 1 in dark and 1.498 to 1 in light falls below the chosen 3 to 1. Our standard assumes the field boundary is necessary to identify editable space. Alternative cues can affect applicability.

From a built checkout run the following with Python Playwright installed. To replay against the control, invoke the test script by absolute path from the older project root. LATTICE_CHROMIUM can identify an installed Chromium executable. LATTICE_ENGINE=firefox selects Playwright Firefox.

```sh
python3 -B audit/adaptive/theme.py -v --shots ../theme-frames
```

[WCAG 2.2 text contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) motivates 4.5 to 1 on tested text pairs. For the field edge we use [non-text contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html). [Reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html) and [focus visibility](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html) inform the 320 CSS-pixel viewport and the focus traversal check. The test uses computed sRGB colors including nominal badge fills and unrounded contrast thresholds. It compares the center of the focused control against the hit target during forward tab traversal. This limited check cannot establish full keyboard access or WCAG conformance.

## Long readout challenge

The new Field counter can contain the sampled link warning alongside point counts, groups, singles and a peeled selection. We substitute a long representative string into the rendered interface and check geometry synchronously, restoring the original DOM state. This isolates available space from the detail algorithm and the actual record count. The target is zero intersection of the readout rectangle with the navigation controls or the viewport edge. On the styles in 3d11f02, 23 of 36 layout probes found an intersection with the orientation control, including a three-way collision with the bottom toolbar in a 320 × 256 time view. Box intersection alone does not prove any specific text was obscured.

[theme_controls.py](theme_controls.py) also checks at least 24 × 24 CSS pixels and a center hit on visible toolbar buttons and transport inputs, guided by [WCAG 2.2 target size](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html). The original toolbar passed that check. The probe excludes the plotted data, other regions and secondary menus. It does not judge target spacing exceptions.

```sh
python3 -B audit/adaptive/theme_controls.py --shots ../world-frames
```

## Readout and settings corrections

The readout now reserves space for the compass, wraps text and moves up between tools when height is short. The first correction cleared Chromium while Firefox still overlapped the bottom dock at 320 × 256. Seven additional viewport sizes caught three further landscape collisions in both engines. With the next correction Chromium 158.0.8127.0 and Firefox 153.0 passed 25 sizes for live and 25 for World each. The tests below use headless Playwright 1.62.0, Linux and CSS pixels. Very small displays can leave little area for the graph itself.

A Firefox run of the settings probe also reported an aborted operation during a series of immediate reloads. The cause was not isolated. We now wait for the SVG replacement after saving, and for the live renderer after leaving time, instead of relying on the modal already being closed. The console and error gates remain in place. Both browsers passed this revision.

## Long coordinate labels

Before adding the axis legend, we inserted a temporary span of three 32-character names into the existing depth panel and checked its containing rectangle. In Chromium using the styles at 5a5bacf, all 25 live sizes needed horizontal scrolling and 12 World sizes extended past the map. This is a prospective stress input for the new axis labels, not evidence that the earlier application had those labels.

## Forced colors

With Chromium emulating a forced palette, switching to a white system canvas left the active projection almost indistinguishable from its inactive neighbor. A strong black stroke surrounded light graph labels. The probe asks specifically for a non-color selection cue on the active projection and for computed SVG label fill and stroke matching CanvasText and Canvas. Prior to the adjustment, the underline check failed with both emulated palettes in both engines. See [W3C use of color](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html) and [CSS Color Adjustment](https://www.w3.org/TR/css-color-adjust-1/). Emulation does not cover actual Windows themes, arbitrary native widgets or the pixels drawn in the canvas renderer.

## Results for the placement candidate

The revised CSS in 8842457 was tested on a disposable build of 1457714. We ran the three color and dimension checks together, the placement form check separately and the toolbar checks separately in each engine. The colors and the keyboard traversal were obtained from the live app with a fresh workspace. Target sizes and camera bounds were measured on Nine Knocks. The placement form used maximum length axis labels and actual autofilled coordinates on Glass Bay, with no save required.

| Observation | Chromium 158.0.8127.0 | Firefox 153.0 |
| --- | --- | --- |
| Minimum of 52 text pairs per theme, dark / light | 6.292 / 5.510 | 6.292 / 5.510 |
| Field edge against fill, dark / light | 4.099 / 3.437 | 4.099 / 3.437 |
| Settings keyboard traversal and width, six sizes × both themes | 12 passed | 12 passed |
| Long readout and camera panel, live and World combined | 50 passed | 50 passed |
| Placement form with long labels, width and hit checks | 5 passed | 5 passed |
| Emulated forced colors, both polarities | 2 passed | 2 passed |

The camera now sizes to the map, with internal scrolling for its depth controls and wrapped axis description. The four settings sections and the extra placement section share a scrolling body. On shorter displays more text is available by scrolling while Save stays in place. The placement rows stack on phones. The app palette uses a black volume surface in dark mode, cool neutrals, blue actions and amber warnings. Projection and time mode also carry an underline. We inspected headless screenshots of the mesh, the Field canvas, time, settings, placement and forced colors. Tiny time views still offer limited room to interpret points. These observations do not establish a human task advantage, all contrast combinations on a translucent map or behavior under simultaneous overlays.

The original control predates the axis editor and the forced color treatment. To isolate its color and keyboard checks, run the initial theme.py probe as it was in 5b90bff against 8a88aea. Use the current scripts for the candidate.
