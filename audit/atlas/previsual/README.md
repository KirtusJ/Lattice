# Before construction · camera and input examination

## G1–G3 · Criteria, strongest case and challenges

Target b723838 on Linux x86-64. The existing Field design bounds its caption
work, separates picking from decoration, and reduces clutter with grouping.
Regions also provides an HTML list. The live temporal viewer reuses the map
surface so input changes may affect both paths. Prior geometry checks alone
cannot establish stable visual reading or a match between depth and color.

Test repeated identical poses, narrow changes across thresholds, one-pixel
pans, coincident projections, and an active item while an excerpt is selected.
Compare event cancellation between viewers. The following are references
for test design, not claims of conformance.

* [Mapbox placement](https://docs.mapbox.com/help/dive-deeper/optimize-map-label-placement/) describes variable anchor positions and collision tests.
* [WAI keyboard patterns](https://www.w3.org/WAI/ARIA/apg/practices/keyboard-interface/) distinguishes selection from focus.
* [MDN wheel event](https://developer.mozilla.org/en-US/docs/Web/API/Element/wheel_event) explains why trackpad zoom may use Ctrl and how event cancellation matters.
* [W3C on text resizing](https://www.w3.org/WAI/WCAG22/Understanding/resize-text.html) motivates retaining browser zoom options.

## G4–G5 · Executed findings

Run from a built checkout with the normal browser test environment. Use
Python Playwright 1.62.0 with Chromium 158.0.8127.0 and Firefox 153.0.
Set LATTICE_CHROMIUM for a local executable. Replace DIR with the path to
these probes. All five use the production browser harness and synthetic
data. Successful exit records execution. The findings come from the logs.

```sh
for b in chromium firefox
do
  for name in pop input target depth seek
  do
    LATTICE_ENGINE="$b" python3 -B "$DIR/$name.py"
  done
done
```

1. **Label discontinuity.** [Chromium](pop.log) and [Firefox](pop-ff.log).
   The pop probe records distinct rendered title strings using strokeText
   at 1480 × 950 with excerpts disabled. A zoom from 1.799999 to 1.800001
   takes both Strata and Archipelago from six to 21 titles. At 2.999999
   to 3.000001, Strata loses 19 titles, gains 19 others and displaces all
   five common titles by over ten CSS pixels. Archipelago had no such swap
   at 3. Group and mark counts were unchanged. Repeating each right-hand
   pose without motion changed no title. See the hard cap and planner
   branches in field.js. The four pan entries are the number of one-pixel
   steps with title churn and jumps respectively, then maximum strings
   changed and maximum absolute visible-mark count change. Across each
   100-step sweep the maximum title churn was four per step. Truncated
   titles can alias. The synthetic camera steps do not measure human
   perception or frame rate.
2. **Depth disagrees with paint.** [Chromium](depth-chromium.log) and
   [Firefox](depth-firefox.log). With yaw and pitch fixed to zero and a
   separate selection, two centers project to one location. The nearest
   Seed at Z=0.9 wins the pick. The far Catalyst at Z=−0.9 paints after
   the opaque Seed. Both engines returned RGB (124,212,244) at the center
   where the Seed's solid fill was (206,175,255). The role-major buckets
   in field.js permit role to outrank depth. Lighting would change those
   RGB values. Check paint order independently after changing glyphs.
3. **Selection obscures keyboard navigation.** [Chromium](target-chromium.log)
   and [Firefox](target-firefox.log). In Coast, with the summary open,
   three right-arrow presses on the graph move the hot list row through
   three different regions. Both the hint and canvas pixel hash remain
   unchanged within each engine. Enter opens Pacific coast even though
   the hint still describes the summary. The list offers a valid alternative.
4. **Modifier handling differs.** [Chromium](input-chromium.log) and
   [Firefox](input-firefox.log). Synthesized Ctrl and Meta wheel, equals
   and zero events are canceled on the main and temporal map. The sequence
   zooms from 100% to 121%, 151%, then resets. The temporal slider and
   Regions leave modified events alone. These probes establish what the
   application does with delivered events. They cannot establish which
   shortcuts a desktop browser reserves before dispatch. Exports were
   identical before and after the input sequence.
5. **Temporal control.** [Chromium](seek-chromium.log) and
   [Firefox](seek-firefox.log). Six bursts of sixty synthetic slider
   changes per browser targeted all event stops across four bounded
   intervals from −1000 to 1000. Displayed and accessible time labels
   and final record counts matched their expected values, including
   empty ticks −999 and 1. Exports were unchanged. This checks settled
   frames only. It does not address every intermediate paint, and the
   singular count reads “1 records”.

## G6 · Disposition

Rework the label thresholds and paint order. Preserve a distinct cue for
the keyboard target and allow browser shortcuts. Recheck these controls
and ordinary interactions against the new lock. No blanket accessibility,
temporal correctness or human usability verdict follows. This examination
was performed by an AI critic using the shared host before construction.
