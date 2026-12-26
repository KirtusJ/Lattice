# Light and dark surfaces

The [adaptive commission](charter.md) asks for more readable dense views at both contrast polarities. A darker surface can still leave field outlines indistinct. A small screen can still occlude the focused action. A selected point can be legible while the rest of the captions fade into the background.

## Control

On 8a88aea, headless Chromium 158.0.8127.0 passed the text palette and settings traversal in [theme.py](theme.py). It failed the criterion for a field boundary against its fill. A computed 1.902 to 1 in dark and 1.498 to 1 in light falls below the chosen 3 to 1. Our standard assumes the field boundary is necessary to identify editable space. Alternative cues can affect applicability.

From a built checkout run the following with Python Playwright installed. To replay against the control, invoke the test script by absolute path from the older project root. LATTICE_CHROMIUM can identify an installed Chromium executable. LATTICE_ENGINE=firefox selects Playwright Firefox.

```sh
python3 -B audit/adaptive/theme.py -v --shots ../theme-frames
```

[WCAG 2.2 text contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) motivates 4.5 to 1 on tested text pairs. For the field edge we use [non-text contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html). [Reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html) and [focus visibility](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html) inform the 320 CSS-pixel viewport and the focus traversal check. The test uses computed sRGB colors including nominal badge fills and unrounded contrast thresholds. It compares the center of the focused control against the hit target during forward tab traversal. This limited check cannot establish full keyboard access or WCAG conformance.
