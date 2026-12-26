# Regions · browser review

This review answers questions 1–3 of the [parent commission](commission.md).
The implementer wrote these tests. They share the server, workspace and browser
tooling. No participant here represents an independent human trial.

## Grounding and strongest case

The [GraphMaps paper](https://www.microsoft.com/en-us/research/publication/graphmaps-browsing-large-graphs-interactive-maps/)
and [a request to keep context when locating a note](https://forum.obsidian.md/t/jump-to-specific-node-in-graph-view/95281)
suggest progressively revealing content with an explicit way back. An investigator
could know which survey to inspect without knowing any record ID. A disconnected
survey still deserves an outline and a local map. The whole-graph Field remains
useful for cross-section comparison and for interpreting real coordinates.

Regions uses a new local origin at each level. Its outlines encode an immediate
region and count. The server sends records only for that level, with directed
pairs among them. The client requests a revision excerpt only on selection.
The full workspace still lives at the server. An author could deliberately put
a record name in a section heading or excerpt. Zoom is not access control.

## Competing account and attempted refutations

A fast summary might still request every title, retain clickable old records,
smuggle links via excerpts, silently switch to a newer workspace, or strand the
reader in hundreds of tabs. Observing a list of visible IDs alone cannot answer
these challenges.

* In a real loopback session inspect initial API actions, response fields,
  outlines, circles, labels and side rows. Use an outgoing pin to a hidden record,
  an unlinked group, missing, invalid and unnamed sections, and markup as data.
  Descend and return. Compare the complete workspace export before and after.
* Hold the parsed result of a genuine section request and a genuine excerpt
  request, then release them after moving elsewhere. [AbortSignal](https://developer.mozilla.org/en-US/docs/Web/API/AbortSignal)
  cannot retract a result after parsing. Each request has an identity guard.
  Force a version change via CLI and require the client to clear the old level
  on HTTP 409 before a deliberate restart.
* Exercise touch, wheel and keys on the same tiny graph. Check a direct
  snapshot link, typed ancestor selection and the live editor handoff.
  [WAI dragging guidance](https://www.w3.org/WAI/WCAG22/Understanding/dragging-movements.html)
  and [target sizes](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)
  motivate the redundant list buttons. Every item has a row even if its
  projected glyph coincides with another or its label cannot fit.
* Traverse 256 real changes of level with one anchor per level and sixteen
  records at the bottom. Then jump back to level 124 and to the root. Observe
  bounded row counts, unique keys, one snapshot and no stale descendant text.
* For Strata, check browser text metrics across three levels, four viewport
  sizes (320×600 through 1440×900), two themes, one planar and six spatial
  angles. This gives 168 frames per browser. These are scripted samples,
  without a statistical independence assumption.

## What failed and what changed

1. Initial wheel QA assumed that the center of a perspective cube coincided
   with the sole glyph. The test missed it. The probe now reads the rendered
   count position. Lone glyphs also center on screen. The first race harness
   used string evaluation blocked by the content security policy. It now
   polls the instrumented promise through browser automation. No policy change.
2. An unbounded breadcrumb made 257 buttons for the deepest test. Following
   the [Carbon overflow model](https://carbondesignsystem.com/components/breadcrumb/usage/)
   and [WAI breadcrumb guidance](https://www.w3.org/WAI/ARIA/apg/patterns/breadcrumb/),
   the visible path now collapses the middle and opens a native chooser on
   demand. The deep path keeps three breadcrumb buttons plus navigation controls.
3. At the red control `bb296ab`, Chromium measured a **107 px** ink box
   for a 20 px caption. Stacked combining marks reached another record.
   A zero-width title left an empty name. The next change `693955b`
   bounds ink to the allocated box, includes stable record IDs in the list
   and uses explicit display alternatives for extreme mark stacks, bidi
   controls and blank-looking titles. The underlying data is unchanged.
4. Sparse arrows were hard to follow. Normal stroke colors against the inner
   gradient now have nominal sRGB contrast of 5.50 for dark and 5.07 for light
   (`#748db6` on `#0b1323`, `#52658a` on `#e7efff`). See
   [WCAG non-text contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html).
   Anti-aliasing, crossings and the dim context above 44 pairs limit this
   calculation. Select a record for highlighted arrows and text listing the
   local target and source IDs. The full editor handles exact pin analysis.

## Local results and limits

Run `make all`, then `python3 test/regions_browser.py -v` with Playwright
Chromium or LATTICE_CHROMIUM, and repeat with `LATTICE_ENGINE=firefox`.
Playwright 1.62.0 ran eight cases per browser for the ink fix. Both passed.
The table gives observed milliseconds from button activation to DOM update,
before presentation, over one 256-level descent each. Median is nearest-rank
p50, followed by p95 and maximum. The versions refer to the client changes,
with a concurrent evolving host and no control of other machine load.

| Client checkpoint | Chromium 158 | Firefox 153 |
| --- | ---: | ---: |
| Full breadcrumb · 75bf66c | 32 / 49.2 / 118.4 | 20 / 40 / 117 |
| Short path · 7b73890 | 20.4 / 28.9 / 156.2 | 16 / 27 / 98 |
| Caption bounds · 693955b | 15.6 / 24.7 / 110.1 | 13 / 23 / 211 |

The medians fell in this run but the tails varied. These numbers do not
establish a causal speedup, frame rate, cold-start target, or deployment SLO.
The response guard and bounded navigation pass the scripted checks.
Open questions include screen-reader usability, contrast under arbitrary
overlap, selecting the intended unnamed branch without prior knowledge,
cross-region link discoverability and performance on physical touch hardware.
The visual claim remains conditional.
