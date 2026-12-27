# Virgo · can a flat map preserve what matters?

**1.0.0-alpha.6 · supported for local evaluation on Linux x86-64.**
Use the [Virgo reader](../../docs/example/Virgo.html) for the stored
geometry and the [guide](../../docs/virgo.md) to see where its meaning
breaks down. It is possible to draw the graph on a plane. It is
impossible to preserve **all** the distances of this particular sample
on a plane. Four measured centres already give a counterexample.

[Opening record](intake.md) · [Taylor](taylor.md) · [QA record](qa/README.md) ·
[Gallery on Lattice](ledger/README.md) · [Release history](../../CHANGELOG.md)

## Who tested what

Kirtus Justus commissioned this review under his ACR 1.0. The
[opening record](intake.md) covers G1–G3, including the strongest case
and the challenges chosen before construction. External study began
at 01:14:01 UTC on 27 December 2026. After six minutes of grounding and
additional preparation, the one-hour window ran from the first Taylor
dispatch at 01:21:23.538288 to 02:21:23.538288 UTC. Both endpoints
fall on 26 December in Vancouver. The deadline covers engineering.
The delivery receipt records the host alarm separately.

The director retained integration and release authority. Taylor
contributed two accepted tables of challenges. Separate AI participants
examined astronomy, geometry, workbench behavior, transfer, readers,
folding and publication. Some built repairs after reproducing failures.
Other examiners then tested the shipped reader and ledger. They could
read shared work. This was an exposed review, with shared runtimes,
model family and source material. No claim depends on a blind trial
or on counting agreement among participants.

## G4 · What broke and what changed

[Issue 1](https://github.com/KirtusJ/Lattice/issues/1#issuecomment-8107932775)
was correct on all four points. The original 80 scheduled jobs passed
on the old tree. We therefore kept these counterexamples separately.

| Reproduction on alpha.5 | Correction and current check |
| --- | --- |
| At 844 × 240 selecting 2D changed zoom. At 400 × 350 two presets clipped. | Separate controls and use a shorter header when space runs out. [Hit testing](reader/README.md) checks the action as well as the location. |
| A commented-out line hid a different reference-style image from the guide checker. | Compare ordered, rendered page, destination and description. [Browser passes](guide/README.md) checked 18 occurrences of 17 images. |
| The scale stroke nearly disappeared over a bright sphere. | The opaque substrate gave 18.30 to 1 in dark and 15.98 to 1 in light on the [sampled strokes](qa/v16-firefox.txt). This is a local contrast check. |
| Enter on Andromeda during a measurement could silently choose Andromeda XIX. | A self match or ambiguous text requires a choice. [Search trials](qa/v16-chromium.txt) include exact ID, near matches and an ambiguous substring. |

We separately found stale marks under the wrong mode during delayed
loads, overlapping picks, an incorrect return after reciprocal zoom,
a folded member missing from the count, a selection lost behind a
foreground marker and fitted endpoints underneath controls. We repaired
these on the way to [V16](https://github.com/KirtusJ/Lattice/commit/d6dde463908d5a802ad9c5961a0132121d529c59).
A late check found an older clean lock could be substituted without
changing live packet bytes. The [catalogue](ledger/README.md) now
requires each expected lock and its complete head map.

## G5 · What the evidence supports

1. **Regional atlas · supported for nominal coordinates.** [Source
   selection](../../examples/virgo/README.md) retains all 106 local
   entries and adds 1,352 with individual catalogue distances above 2
   and at most 25 Mpc. The 161 entries in nest 41220 are separately
   accessible. No physical radii were invented for the outer sample.
   [Scientific checks](science/README.md) test extraction and all
   1,062,153 pairs. An examiner independently counted every pair from
   the embedded export. Membership, completeness and true separations
   remain open. Try the [Antennae experiment](../../docs/virgo.md#when-the-measurements-disagree-with-the-sky).
2. **Flat display · supported. Universal flat isometry · refuted.**
   [Mesh](workbench/README.md) uses a separate Humboldt plane. Atlas
   offers independent charts, with omitted depth and the full gap in
   the ruler. A coplanar set can have a distance-preserving chart.
   The [rank and projection tests](plane/README.md) distinguish stored
   coordinates from the integer-grid result in Lean. The same 3D
   sample loses at least half the gap in 140,020 X–Y, 55,689 X–Z and
   276,712 Y–Z pairs. These counts concern projected length. They do
   not measure task success. A [survey of combined views](https://pubmed.ncbi.nlm.nih.gov/38648152/)
   motivates explicit switching. It cannot rank these designs for users.
3. **Readable interaction · conditional.** [List behavior](folding/README.md)
   passed 9,000 threshold checks. [Both engines](reader/README.md)
   cleared all 720 tested endpoint positions each. The selected
   Milky Way's [motion residual](motion/README.md) improved, but
   secondary labels still jumped. For the default-view wheel trial
   family the largest all-name jump worsened. Three Chromium page
   crashes under concurrent testing remain unexplained. Atlas keeps
   the exported catalogue in memory. Folding changes what is drawn.
   Regions has its own paged interface. No evidence here establishes
   unbounded streaming or a preference for 3D.
4. **Local integrity and recovery · supported on tested histories.**
   [Transfer](transfer/README.md) compares CLI, MCP, JSON, SQLite,
   history and the exported readers. [The host repair](host/README.md)
   rejects oversized append-only arrays earlier while retaining whole
   document validation. [Writer trials](qa/README.md) gave exactly one
   winner and refused stale roots in 1,310 rounds. This is finite
   coverage without a guarantee against data loss.

The [QA schedule](qa/README.md) records 306 executions, including
three nonzero rows and their successful follow-ups. It includes
Canary regeneration and seven native functions, Humboldt layout and
readers, Splendida and Lean checks, 250,000-vertex kernel fixtures,
25,000-record region workloads and a 4,096-point offline reader.
These exercise different limits. No 250,000-record interactive session
is implied. The last complete 80-command replay was V14. V15 and V16
focused on changes to Atlas and its exports. The V16 application is
bound by [120 file digests](ledger/product.sha256). Historical commits
in local notes use the more granular construction history supplied
in the delivery bundle.

## G6 · Decision and release conditions

Retain the **local alpha** designation. The release includes the
[workspace](../../examples/Virgo.json), two sky readers, the
[offline workbench tour](../../docs/example/Lattice-Tour.html),
CLI, tests, proof sources and earlier failed trials. Preserve the old
[alpha.5 control](https://github.com/KirtusJ/Lattice/commit/66209d162ecd09458e5706e6e7d16e1e1da49858).
Check the delivered tree after publication. A readback discrepancy
reopens this decision. A SHA-256 match shows agreement with the reference
bytes. It cannot establish authorship, execution or scientific accuracy.

Use copies of data on a trusted local host. Review exports for content
before sharing. This is neither a mission-critical deployment decision
nor an accessibility certification. The next discriminating study is
a human trial using the same questions in Mesh, Atlas and a table,
including an overlapping pair, an uncertain measurement and returning
to the same revision. Track wrong-object choices separately from time.

From a fresh source tree, follow the [build instructions](../../README.md#run-it).
Check the manifest before building. Pandoc is required for guide checks.

```sh
sha256sum --quiet -c audit/virgo/SHA256SUMS
make all
make test
python3 -B audit/virgo/qa/check.py
python3 -B audit/virgo/ledger/catalogue.py
python3 -B audit/virgo/science/antennae.py
node audit/virgo/plane/check.cjs
python3 -B audit/virgo/motion/summarize.py
```
