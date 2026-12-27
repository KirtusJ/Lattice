# Local Group Atlas · Reader walkthrough

**The clearest route is Andromeda → Measure → M32 → Inspect M 32.** The Milky Way starts selected at the origin. Two concentrations of galaxies stand out among 106 centres. Clicking the Andromeda label saves having to pick a tiny dot. At 1440 × 900 the pair fills the 3D view and the ruler changes from 200 kpc to 2 kpc. Inspect switches the selected end while keeping both galaxies in view.

## Reading the picture

The panel identifies three different scales. The Milky Way has a 5.75 kpc half-light radius, Andromeda a 5.3 kpc disk scale length and M 32 a 0.1052 kpc half-light or Plummer radius. Help explains that the spheres represent scales and that small markers can be enlarged. The shading and surface grid make the spheres look solid. Their edges cannot establish where a galaxy ends or whether two galaxies touch.

The pair card gives **6.4842 kpc** as a nominal 3D separation and explicitly excludes source uncertainty. In the 2D view M 32 lies inside Andromeda’s projected circle. Both labels remain legible in light and dark themes. From the visible X and Y coordinates I get **0.8735 kpc** in projection. Most of their offset lies along Z.

Recomputing from the sky directions and distances in Source & values gives **6.48416 kpc** in 3D. Holding the directions fixed, taking Andromeda’s upper distance estimate and M 32’s lower one gives **46.69 kpc**. This reproduces the example in M 32’s description. It is one scenario with no probability attached. Reading that description matters more than the last few digits of the nominal result.

## Changes checked on replay

The first export missed unspaced names, hid M 32 behind the 2D disk and retained a 4,740× close-up when jumping from M 32 to the Milky Way. The revised export accepts M31 and M32 in Find and M32 in Measure. The inner marker selects M 32 directly. The same jump now frames the Milky Way at 86.8×.

At 390 × 844 and 320 × 568, the magnifier now has an accessible name and the pair card brings the number and uncertainty warning into view. Inspect worked at both sizes. At 320 × 568 the record panel needs scrolling to read the full sensitivity example. The lower edges of the pair controls extend below the fold and the two locator rings overlap at the larger sphere’s edge. Both names remain readable.

## Scope and replay

This was an AI walkthrough of local HTML, using headless Chromium 158.0.8127.0 and Playwright 1.62.0. It covered simulated desktop and touch interactions, with no human participants, physical devices or screen reader sessions. The arithmetic checks internal consistency only. Catalogue accuracy was outside the review.

Run `python replay.py sky.html --out captures` on a Local Group Atlas export. Set `LATTICE_CHROMIUM` to use a local Chromium executable. The script prints observations and optionally saves screenshots. Label clicks depend on viewport and fonts.

| Export | HTML SHA-256 |
| --- | --- |
| First | `b08e0ba0f6cccce4015ae164e66c7c44f21253b742087eecb7c17ec865206235` |
| Revised | `675dd68fa164308307691a2f42bcec863bbf225b3e53258073b20d70b4fb32da` |
