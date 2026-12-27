# Virgo sample · reconstructing the distances

**The recorded geometry reproduces the two input catalogues.** M87 is
16.52 Mpc from the Sun in this selection. The nominal distance to its
nearest plotted neighbour is just 90 kpc. M87's own fractional distance
error corresponds to about 2,150 kpc. The nearest-neighbour result is fragile.

[Opening record](../intake.md) · [Selection and provenance](../../../examples/virgo/README.md) ·
[Check](check.py) · [Observations](observations.json)

## G1 · Question

Can readers use one physical frame to compare centres across the Virgo
Supercluster region and return to the original Local Group? Test the positions,
identities, source labels, scales and absent radii actually projected from
[Virgo.json](../../../examples/Virgo.json). Separate reproducibility of a
nominal map from evidence for a particular galaxy's group assignment.

## G2 · Strong case and alternatives

The two samples preserve the reported sky directions and line-of-sight
distances. Translation by a fixed Galactic-centre vector leaves pair
differences unchanged. A common unit permits comparisons across the
transition between samples. The [local review](../../atlas/science/README.md)
documents the original distance-modulus conversion and the different meanings
of the 106 local size measures.

A group mean could reduce the apparent radial spread for true members.
That choice also erases individual distances and embeds the grouping
decision into the geometry. [Kourkchi & Tully, §7](https://arxiv.org/pdf/1705.08068#page=8)
discuss interlopers and velocity confusion towards Virgo.
[Cantiello et al. (2024)](https://arxiv.org/abs/2403.16235) resolve
substructure with another selection of 278 surface-brightness fluctuation
distances. Both physical depth and measurement scatter can contribute to
our map. We lack a basis here to separate them or assign membership probabilities.

## G3 · Tests

The [opening record](../intake.md) fixes the sample and the failure cases.
The [offline check](check.py) reads the reduced inputs independently of
the example builders. It reuses the earlier
[spherical reference calculations](../../atlas/science/check.py).
It checks both the live and locked Atlas and the complete bytes regenerated
by the builder. The optional original-file pass applies a second selector
using integer hundredths of a Mpc and fixed column positions. It compares
all retained columns and their original line numbers, then accounts for
every excluded row.

For two heliocentric distances `r` and `s`, use half-angle differences
in right ascension and declination. Compute a spherical chord to compare
with the Euclidean distance between the rounded points.

```text
h = sin²((δ₁ − δ₂)/2) + cos δ₁ cos δ₂ sin²((α₁ − α₂)/2)
D = √((r − s)² + 4rs h)
```

Rounding both endpoints at 10⁻⁸ kpc per coordinate can change a separation
by at most √3 × 10⁻⁸ kpc in exact arithmetic. Allow 2 × 10⁻⁸ kpc including
floating-point evaluation. Pair tests alone cannot detect a reflected
frame or a common translation. Add back the Solar displacement toward
17h45m40s, −29°00′28″ at 8.178 kpc and recover both angles and depth.
Independently rotate the supplied Galactic coordinates with
[Hipparcos vol. 1, Eq. 1.5.11](https://vizier.cfa.harvard.edu/ftp/cats/more/HIP/cdroms/docs/vol1/sect1_05.pdf#page=6)
and compare to the recovered directions. This is a check of the axis
convention using two columns from the same catalogue.

## G4 · Examination

* Re-extraction from the byte-checked author file reproduced the CSV.
  All 1,352 external records have distinct PGC keys. The 106 original
  local points match in every Atlas field except list and label priority.
  All 1,458 records are Seeds without links. No outer record carries
  an invented size. The name discrepancy on PGC 44536 remains visible.
  Distinct source keys cannot by themselves rule out observational duplicates.
* The check rejects a duplicate PGC, a reflected X axis, a missing
  origin shift, a 1,000-fold distance error and a substitution of 15.76 Mpc
  for M87's 16.52 Mpc. The MW–M87 separation alone accepts the reflection.
* The first section layout hid all names behind two automatic pages.
  Nesting the 340 numbered groups beneath **Other nests** restored 16
  directly reachable sections, including **Local Group** and **Virgo Cluster**.
  The Atlas point array was identical across this change. The first test
  assumed every destination had a second ancestor. The Milky Way sits
  directly in the Local Group section. The corrected check includes the
  destination itself in the path.
* The versioned source file has 713 flag 1 rows in nest 41220, including
  170 with positive individual distances. Nine exceed the outer cut.
  The 161 retained values span 10.81–25.00 Mpc with a median of 16.14 Mpc
  and 82 distinct distances. This range is a property of the selection.
  It cannot measure the physical diameter of Virgo.

| Comparison | Maximum discrepancy |
|---|---:|
| 1,062,153 unique pairs, spherical vs Cartesian | 1.528 × 10⁻⁸ kpc |
| Heliocentric depth recovered after translation | 6.996 × 10⁻⁹ kpc |
| Inverted RA or declination vs input | 3.022 × 10⁻⁸ degrees |
| Galactic columns vs recovered directions | 0.826 arcsec |
| 25 + 5 log₁₀(dcf2) vs DM | 0.004602 mag |
| ln(10) × eDM / 5 vs ed | 0.004738 |

The last two discrepancies are below half a unit of the final tabulated
decimal place. The Galactic-coordinate check met a one-arcsecond regression
threshold chosen after inspecting this edition. None of these numerical
agreements estimates the observational error.

## G5 · What survives?

**SUPPORTED_IN_SCOPE** for the selection, coordinates, label separation
and reproducible nominal distances. As an external scale comparison,
[Event Horizon Telescope paper VI](https://arxiv.org/abs/1906.11243)
adopts 16.8 Mpc (+0.8, −0.7) for M87. Our input falls within that interval.
The estimates can share observations or calibrations. This comparison
cannot certify the source or the other distances.

**REFUTED_IN_SCOPE** for the claim that M87's nominal nearest plotted
neighbour is stable over its own error scale. Hold every other distance
and all angles fixed. Move M87 along its sightline by the tabulated
fraction `ed = 0.13`.

| M87 distance used | Nearest object in the sample | Separation |
|---|---|---:|
| 13% lower | NGC 4474 | 523 kpc |
| Nominal | NGC 4478 | 90 kpc |
| 13% higher | NGC 4486A | 469 kpc |

Replacing all individual distances with the corresponding `mDist`
would move 722 centres. The M87–NGC 4486B separation would drop from
381.58 to 33.49 kpc. At the selection boundaries, one retained object
reaches 2 Mpc or less at `d × (1 − ed)` and 212 exceed 25 Mpc at
`d × (1 + ed)`. These are sensitivity scenarios with no probability
model. The catalogue errors may be correlated. The original nominal
positions and cuts remain in force.

## G6 · Replay and limits

From the repository root in a built Linux x86-64 checkout, use Python
3.11+ without optimization. The first command is offline. For the second,
supply an LF copy of the [pinned input](../../../examples/virgo/README.md#selection-and-provenance).

```sh
python3 -B audit/virgo/science/check.py | cmp - audit/virgo/science/observations.json
python3 -B audit/virgo/science/check.py /path/to/all.iter.2.v40.group
```

The participant who constructed the data ran these checks. The two
calculations share a runtime and input tables. The original-file comparison
covers the external catalogue. For the inner selection, the
[LVDB extraction instructions](../../../examples/local_group/README.md#reproduce)
give a separate upstream check. Neither run independently measures
galaxy positions, group membership, sizes or survey completeness.
