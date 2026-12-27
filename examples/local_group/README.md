# Local Group · 106 galaxy centres

This is a historical selection for exploring distance, perspective and scale.
The map stops at galaxies. Each record supplies a physical point, a reported
size, a definition of that size, and sources. There are no invented dependency
edges, stars, trajectories or simulated members. Use the **Atlas** for
distances. Regions shows a diagram of the lists. Its spacing has no
astronomical meaning.

## Three ways into the sample

1. Find **Milky Way** and **Andromeda**. The latter lies about 776 kpc from
   the Sun, but the distance between the two plotted centres is about 780 kpc.
   One kiloparsec (kpc) is 1,000 parsecs (pc).
2. Follow **M 32** near Andromeda. Its nominal position is close to M31,
   but the distances along the line of sight have appreciable uncertainties.
   A precise-looking arrangement on the screen does not settle orbital history.
3. Compare the **Large Magellanic Cloud (LMC)** and **Small Magellanic Cloud
   (SMC)** with the Milky Way centred. Their nominal separation is about
   24 kpc. Rotate the map and compare apparent spacing with physical distance.

## Exactly what is included

The Local Volume Database (LVDB) snapshot is
[Andrew B. Pace, v1.0.2](https://github.com/apace7/local_volume_database/tree/24fe36ac7e6576055c165df551d58b68912f52cd).
The [project overview](https://arxiv.org/abs/2411.07424) first appeared in
2024. The [column definitions](https://github.com/apace7/local_volume_database/blob/24fe36ac7e6576055c165df551d58b68912f52cd/data/readme.md)
describe the two confirmation flags, uncertainty conventions and size fields.
The [source repository](https://github.com/apace7/local_volume_database/blob/24fe36ac7e6576055c165df551d58b68912f52cd/LICENSE)
dedicates its contents under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
Please credit Pace, LVDB and the observers whose distance and structure
references travel with each record.

| Source | Selection | Kept |
|---|---|---:|
| dwarf_mw.csv | Both confirmation flags equal 1 | 51 of 65 |
| dwarf_m31.csv | Both confirmation flags equal 1 | 39 of 40 |
| dwarf_local_field.csv | Both flags equal 1 and nominal distance from Sun ≤ 1,000 kpc | 13 of 63 |
| mw.yaml, m_031.yaml, m_033.yaml | Three explicit anchors | 3 of 3 |

This selection is neither a census of all discoveries nor a test of
gravitational membership. It retains **Andromeda XVIII** beyond 1,000 kpc
because the cut applies only to the field list. **Aquarius** qualifies by
its central value although its upper quoted distance crosses the cut.
Astronomical classifications can change. The nearest anchor in a description
refers only to these three centres at the nominal distances.

The three source lists are named sections. The anchors sit at the root.
All records start as Seeds. Display priority reserves 100, 99, 98 for
the three anchors in table order and 95, 94 for LMC, SMC. The rest rank
by descending tabulated size, then key, with integer values from 89 to 1
including ties. These are navigation choices. The single baseline records
the assembled selection. The timestamp marks the example date, with no
claim about observation time.

## Coordinates and sizes

Use ICRS right ascension α and declination δ in degrees, converted to
radians for trigonometry. For a heliocentric distance d in kpc, compute

```text
p = d (cos δ cos α, cos δ sin α, sin δ)
xyz = p − p(Milky Way)
```

The axes point toward (RA 0°, Dec 0°), (RA 90°, Dec 0°) and the north
celestial pole. The scale is identical along all axes. Only the origin
moves. This is not a conventional Galactic rotation, a comoving
reconstruction or a common-epoch simulation. See the
[Astropy frame discussion](https://docs.astropy.org/en/stable/coordinates/galactocentric.html)
for the extra choices involved in a Galactic frame. The Sun is not a node.

LVDB supplies the directions of the three anchors. For M31 and M33
use its distance moduli μ and convert each central and endpoint value via
`d = 10^((μ − 10)/5)` kpc. For other galaxies retain the table distances
and errors. For the Galactic centre take 8.178 kpc with statistical 0.013
and systematic 0.022 kpc from the [GRAVITY Collaboration, 2019](https://arxiv.org/abs/1904.05721).
Separate fields preserve these two errors.

A size sphere is a visual reference. A galaxy has no sharp spherical edge.
The published lengths below retain their original distance assumptions.

| ID | Size carried in the component | Interpretation |
|---|---|---|
| mw | 5.75 ± 0.38 kpc | [Lian et al. 2024](https://arxiv.org/abs/2406.05604), half-light radius |
| m_031 | 5.3 ± 0.5 kpc | [Courteau et al. 2011](https://arxiv.org/abs/1106.3564), exponential disk scale length, fit spread at an assumed 785 kpc |
| m_033 | 1.8 ± 0.1 kpc | [Williams et al. 2009](https://arxiv.org/abs/0902.3460), inner disk scale length at 0.6 Gyr lookback in Fig. 4, assuming 800 kpc |
| Other 103 | LVDB rhalf_physical in pc divided by 1,000 | Reported half-light or Plummer radius, without applying the additional circularization of rhalf_sph_physical |

The sphere can compare these lengths geometrically. They represent different
properties. Do not infer equal mass, enclosed light or physical boundary
from equal glyph radii. Three tabulated sizes lack errors (IC 10, NGC 147,
NGC 185). Their uncertainty fields are null. Minus and plus fields are
positive error widths, following LVDB's 1σ or percentile convention where
applicable. There is no full covariance model, sky-coordinate error model,
or propagated error bar for the 3D pair distances. Extra decimal places
serve reconstruction, not measurement precision.

## Reproduce

Run from the repository root with Python 3.11+. The offline builder uses
the standard library and Lattice's own validation and transition functions.
It never calls a web service. The CSV retains all candidate rows so
exclusions are auditable. Blank cells represent absent values.

```sh
python3 -B examples/local_group/build.py | cmp - examples/Local-Group.json
```

To verify the projection against a separate checkout of upstream LVDB
at the commit above, use LF line endings and run

```sh
python3 -B examples/local_group/extract.py /path/to/local_volume_database | cmp - examples/local_group/lvdb.csv
```

The extractor checks each original file's bytes before reading it.
No generic YAML parser or LVDB installation is needed. For independent
geometry checks, alternate assumptions and failure controls, see the
[science review](../../audit/atlas/science/README.md).
