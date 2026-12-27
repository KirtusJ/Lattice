# A name can stay visible and still jump

Post-publication check against [alpha.5 on main](https://github.com/KirtusJ/Lattice/commit/66209d162ecd09458e5706e6e7d16e1e1da49858). The application and its 726-entry release manifest stay frozen. This evidence supplements the [parent review](https://github.com/KirtusJ/Lattice/blob/66209d162ecd09458e5706e6e7d16e1e1da49858/audit/atlas/README.md).

**Keep the reader for local evaluation. Reopen the stronger claim of steady label placement.** The ruler was consistent, and the selected title was drawn throughout the long trial. Yet even small wheel steps can switch the label to a distant free anchor.

## Questions and results

* **Can we read the published example?** Both engines visited all 106 centres. Each paired a record with the one 37 places ahead in sorted ID order, wrapping at the end. Four readings per pair exercised 3D, 2D, reversing the pair and fitting it again in 3D. All 848 displayed results were within 0.0051% of a separate calculation on the same input. This cannot test the catalogue itself. The walk also varied theme, viewport, zoom presets and marker enlargement. No observed browser errors or HTTP requests.
* **Can the camera return to the starting state?** The longer Chromium 3D run comprised 56 round trips over 13,440 animation callbacks. Each of the twelve blocks ended with its original zoom, centre-count text and displayed radius. This does not establish equality of every camera bit or label. The Milky Way text was drawn in every sample. A callback gap reached 219.7 ms on this shared machine. The trace itself adds cost.
* **Can a smaller wheel step eliminate title jumps?** No. In the adaptive 3D case with enlargement, making steps five times smaller still left four large Milky Way movements on Chromium and three on Firefox over one return trip. The largest residual for this title reached 198 CSS pixels. Our threshold for inspection was 30 pixels. It is a diagnostic choice, with no human detection study.
* **Can a setting fix it?** Switching from Adaptive to Sparse in 3D with enlargement cut large movements across all names from 50 to 28 on Chromium and 49 to 28 on Firefox. Fewer names were on screen. The selected title still moved four times in all four runs. The label solver places the selection first. Reducing the number of lower-priority labels does little to clear a collision with a sphere. Disabling enlargement changes the physical display and does not guarantee a steadier caption.
* **Does flattening solve it?** In 2D with Adaptive and enlargement, the Milky Way title moved more than the threshold 10 times in Chromium and 13 in Firefox. Both views kept the title present. No display combination in the table eliminated all large movements.

## What to try next

Use Sparse to reduce the total activity. Use the persistent inspector to track identity while zooming. A candidate improvement would reserve a nearby label position along a continuous arc around the selected sphere. Challenge it with this same trace and the earlier crowded-selection tests. Reject any gain paid for with ambiguous identity, overlaps, misleading leader lines or stale hit areas. A repeatable challenge is useful even without a validated replacement.

## Reading the controls

[Summary table](summary.txt) · [Two step sizes](anchors.txt) · [24 display combinations](compare.txt) · [Long run](zoom.txt) · [Reader in Chromium](walk-chromium.txt) · [Reader in Firefox](walk-firefox.txt)

Trials used the shipped HTML without changing it. The motion tests instrument canvas calls with Playwright and send synthetic wheel events near the centre of the focused Milky Way. The viewport is 1480 × 950, reduced motion on. The zoom multiplier per event is exp(−0.0025 × delta). Each sweep covers a factor of roughly 20 up and back. The shorter tests subtract the predicted motion of the preceding text origin about the fixed pointer. A text box stays at a fixed pixel size, so small residuals are expected. The long run instead records raw displacements, including ordinary movement. Do not pool the two counts.

In the summary, the consecutive column counts repeated names on adjacent samples. The over30 column counts how many of these exceeded the residual threshold. MWover30 and MWmax apply to the Milky Way alone. The missing column counts samples without that text. Entries and exits count changes in the set of displayed strings. This strategy can confuse duplicate or truncated names and cannot establish legibility. The 2D and 3D fit differ. Timings are headless callback gaps. No hardware frame rate, human performance or universal bound follows.

## Replay

Use the tested Linux checkout and Playwright browsers. Run from the repository root with the observation files together. In the distribution, set D to the extracted Delivery/main directory instead. The comparison script builds its test from the adjacent anchor script. Keep those sources together and run only trusted copies.

```sh
D=observations/atlas-zoom
python3 "$D/summary.py.txt" | diff -u "$D/summary.txt" -
python3 "$D/reader-walk.py.txt"
python3 "$D/zoom-trial.py.txt"
python3 "$D/anchor-trial.py.txt"
python3 "$D/compare.py.txt"
```

The first command checks the captured rows. The remaining commands rerun the experiments. Exact timings, frame counts and anchor choices can change with the browser and host.
