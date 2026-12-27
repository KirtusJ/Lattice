# Local Group science review

**Use the nominal separations for exploration.** Three galaxies change
their nearest landmark when just one input distance moves to a reported
endpoint. Constellations of close marks do not establish associations.

## G1 · What is being checked?

[Parent commission](../intake.md) · [Selection, sources and reproduction](../../../examples/local_group/README.md) · [Workspace](../../../examples/Local-Group.json)

The target is the projection of a pinned Local Volume Database (LVDB)
v1.0.2 selection plus three anchors, ending at galaxy centres. The
questions are whether a reader can recover the declared input set, whether
the centres preserve angular orientation and 3D separation in one physical
unit, and whether sizes and proximity claims are defensible. The June 2024
Milky Way radius and the published M31 and M33 scale lengths have different
definitions. Structural radii cannot stand in for sharp boundaries.

The source repository at 24fe36ac7e6576055c165df551d58b68912f52cd
is dated 19 December 2024. The extractor validated the bytes of six source
files at this commit before taking the needed columns. Re-extracting
against that checkout reproduced the local CSV. The LVDB source is CC0.
The [input ledger](../../../examples/local_group/lvdb.csv) includes rejected
candidates. Each retained record provides distance and structure references.
The application workspace at d542ce4 has SHA-256
`f103bfa931207c5680ce56a52b883c03344e9ed1118372718b4e5f83583245ae`.
The sample is a dated cut, with no claim of current completeness.

## G2 · Strong case and competing readings

An orthogonal Cartesian representation of sky directions and heliocentric
depths lets a user investigate projected neighbors. Translating the origin
to the Milky Way preserves vector differences. The LVDB inclusion flags
distinguish candidates from entries accepted in that edition. These are
catalogue decisions, not proof of group membership or dynamical binding.
Assigning all entries to a hand-drawn spiral or stretching each axis to
fill the view would create spurious geometric relationships.

## G3 · Discriminators

Require both source flags, the field-only distance cut, three unique
anchors and one first revision per identity. Challenge mirroring and
inconsistent units separately from pair separation. Check both a baseline
and a reversal of the input file order. Compare with an older catalogue,
then vary distance estimates instead of treating all stored digits as
physical precision. Treat absent error estimates as unknown. Refuse a
description of disk scale length as half-light radius.

## G4 · Examination

[Check script](check.py) · [Observations](observations.json) ·
[Lean model](../../../proofs/Atlas.lean) · [Observed-data bridge](grid.py) ·
[Kernel results](grid.txt)

1. Out of 168 dwarf candidates, 51 from the Milky Way list, 39 from the
   Andromeda list and 13 field entries survive. The field cut applies to
   central heliocentric distance. Among otherwise eligible field rows,
   Aquarius crosses the 1,000 kpc cut at its upper error width. One
   excluded row, AGC 749235, lacks widths. The first exploratory scan tried
   to parse that empty cell as a number. The final probe handles the
   missing case separately, without assigning zero.
2. Work from the actual Atlas projection. Reconstruct distances from the
   distance moduli using decimal powers. Recover the sky direction by
   adding back the Galactic-centre vector using 17h45m40s, −29°00′28″
   and 8.178 kpc. Compare all 5,565 distinct pair distances to spherical
   chords computed from the source angles. A haversine expression avoids
   subtracting nearly equal direction cosines. Repeat after moving the
   origin to Triangulum and changing to parsecs, including the size term.
3. The maximum pair discrepancy was 1.341 × 10⁻⁸ kpc. Rounding two
   endpoints at 10⁻⁸ kpc per axis can perturb separation by up to
   √3 × 10⁻⁸ kpc. We allowed 2 × 10⁻⁸ kpc. The maximum inverse angle
   discrepancy was 3.022 × 10⁻⁸ degrees. These numbers measure agreement
   between calculations sharing input data. Distance estimates can differ
   by tens of kpc.
4. Reversing the source rows and opening the saved selection produced
   identical projected point lists. All 106 packets checked against the
   original source. They have no links. A global X mirror passed every
   pair comparison but failed the inverse direction test. The checks
   separately rejected a 1,000-fold SMC size change, mislabelled M31 scale,
   fabricated zero uncertainty for IC 10 and zero Sun–centre distance.
5. [McConnachie 2012, Table 2](https://arxiv.org/pdf/1204.1562#page=94)
   gives another historical scale check. Several entries draw on related
   literature. This is not independent astrometry.

| From Sun | 2012 table, kpc | Atlas input, kpc |
|---|---:|---:|
| Andromeda | 783 ± 25 | 776.25 |
| Triangulum | 809 ± 22 | 859.01 |
| Large Magellanic Cloud | 51 ± 2 | 49.59 |
| Small Magellanic Cloud | 64 ± 4 | 62.81 |
| IC 1613 | 755 ± 42 | 731.14 |

The 50 kpc M33 difference is material. The Atlas uses the pinned Savino
distance modulus of 24.67 in m_033.yaml. The older table has 24.54.
No position is averaged with the older sample. M33's displayed size
retains the published 1.8 kpc scale at the original assumed distance
of 800 kpc. A proportional rescaling to 859.01 kpc would give 1.93 kpc.
For M31 the same exercise gives 5.24 kpc instead of 5.3 kpc. These are
sensitivity calculations only. Neither replaces the published fit.

## G5 · What survives?

**SUPPORTED_IN_SCOPE** for the declared nominal centre geometry, recorded
sizes with their distinct definitions, and the input set in this edition.
No estimate of catalogue completeness or user performance follows.

**REFUTED_IN_SCOPE** for the stronger reading that nearest-anchor labels
are invariant over each galaxy's quoted distance endpoints. Keep the
anchors fixed and change one distance at a time. The diagnostic is a
scenario check without a joint error distribution.

| Galaxy | Lower distance | Nominal | Upper distance |
|---|---|---|---|
| Andromeda XIII | Andromeda | Andromeda | Triangulum |
| Andromeda XIV | Andromeda | Triangulum | Triangulum |
| LGS 3 | Andromeda | Triangulum | Triangulum |

A separate joint example moves M31 farther and M 32 nearer by their quoted
widths. Separation rises from 6.48 to 46.69 kpc. The example descriptions
flag these four cases. Shared systematic errors could change the result.

**Mathematics.** Lean 4.19.0 checks translation, uniform integer scaling
of squared distances, order preservation, and a separation-to-radius
invariant along arbitrary finite sequences using Splendida.Invariant.Reach.
An explicit unequal-axis stretch reverses a nearest comparison. The
generated kernel tests compare 313 integer-grid separations from the
actual Atlas output to intervals supplied by the spherical computation.
They include each of 103 non-anchors against all three anchors, the three
anchor pairs and LMC–SMC. Dropping a digit of M31 X causes a failed
kernel decision. The model does not verify trigonometry, the choice of
catalogue, the interval generator, the browser or perception.

## G6 · Replay and limits

From a built checkout with Linux x86-64 and Python 3.11+, run

```sh
python3 -B examples/local_group/build.py | cmp - examples/Local-Group.json
python3 -B audit/atlas/science/check.py
```

For the optional geometric proof use Lean 4.19.0 on PATH and set
SPLENDIDA_DIR to the [pinned checkout](../../../proofs/README.md).
The script compiles the external model in a temporary directory and checks
its source digest. It rejects a failed proof for an unexpected reason.

```sh
python3 -B audit/atlas/science/grid.py
```

A participant responsible for construction also ran these checks. The
differential tests use separate formulas but share source files, runtime,
and helper functions with the product. Recheck the original observations
and systematic uncertainties for any scientific use beyond exploration.
