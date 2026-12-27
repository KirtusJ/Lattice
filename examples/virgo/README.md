# Virgo Supercluster region · 1,458 galaxy centres

Start with the **Milky Way** and measure to **M87** (NGC 4486). The
nominal separation is about 16.5 megaparsecs (Mpc). Now measure to
**Andromeda** (M31), inside the Local Group. The centres are about
780 kiloparsecs (kpc) apart. One Mpc equals 1,000 kpc. Both measurements
use the same axes, origin and scale.

[Workspace](../Virgo.json) · [Atlas guide](../../docs/atlas.md) ·
[Local sample](../local_group/README.md) ·
[Measurement checks](../../audit/virgo/science/README.md)

**The Virgo Cluster and Local Group are separate destinations.**
The [traditional Virgo or Local Supercluster](https://imagine.gsfc.nasa.gov/features/cosmic/local_supercluster_info.html)
names the wider region. The example includes surrounding galaxies too.
It makes no membership claim for the supercluster and draws no boundary.
The [Laniakea analysis](https://arxiv.org/abs/1409.0880) uses a different
definition based on flows.

## Follow a galaxy through the map

* **M87** is our landmark for the Virgo Cluster. **M49** (NGC 4472)
  supplies the catalogue group identifier, or “nest”, 41220. Neither
  defines a unique geometric centre. Measuring between the two gives
  about 1.33 Mpc at these nominal distances.
* **NGC 4486B** is a different galaxy from M87. Their directions on the
  sky are close. At their individual distances the centres are about
  382 kpc apart. Forcing both onto the group mean would reduce that to
  33 kpc. A small separation in projection can hide a large depth difference.
* **M81** and **M82** give another change of scale at about 89 kpc apart.
  Then return to **Local Group** and compare the Magellanic Clouds.
  Only the 106 local records carry size measures. Their definitions
  differ. Every external galaxy has a null radius. A locator's screen
  width conveys no physical diameter.

Use Atlas for distances. Regions arranges sections for browsing and has
no physical scale. Its **Other nests** section collects 340 source groups.
**Ungrouped** collects 460 records with no group assignment in this file.
A section does not create dependency edges or establish gravitational binding.

## Selection and provenance

The inner sample uses the [existing Local Group recipe](../local_group/build.py)
and its pinned [LVDB inputs](../local_group/README.md). All 106 IDs, positions,
sizes, definitions and source descriptions survive. The outer sample comes
from Ehsan Kourkchi's
[all.iter.2.v40.group](https://github.com/ekourkchi/GalaxyGroups/blob/19e98da0015b0462133133a23915e6d633614ad3/all.iter.2.v40.group)
at commit `19e98da0015b0462133133a23915e6d633614ad3`. Credit Ehsan
Kourkchi and R. Brent Tully, [ApJ 843, 16 (2017)](https://doi.org/10.3847/1538-4357/aa76db),
and the observers behind their compilations. See the
[author's notice](https://github.com/ekourkchi/GalaxyGroups/blob/19e98da0015b0462133133a23915e6d633614ad3/README.md).
The file has 14,990 rows with flags 0 or 1. The
[published table](https://vizier.cds.unistra.fr/viz-bin/w/VizieR-3?-source=J%2FApJ%2F843%2F16%2Ftable3)
lists 15,004 galaxies. Use the pinned file to reproduce this example.

Keep **every row with flag 0 or 1 and 2 < dcf2 ≤ 25 Mpc**. Each row
appears once. Filter on the nominal distance before shifting the origin.

| Decision on the 16,535 data rows | Rows |
|---|---:|
| Exclude group headers (flag 2) and four flag −1 rows | 1,545 |
| Exclude absent individual distance (zero) | 11,993 |
| Exclude positive distances up to and including 2 Mpc | 78 |
| Exclude distances above 25 Mpc | 1,567 |
| Keep grouped galaxies (flag 1) | 892 |
| Keep galaxies without a group assignment (flag 0) | 460 |

This leaves a deliberate gap between the farthest local entry at about
1.18 Mpc and the first external entry at 2.13 Mpc. A gap in this sample
does not establish a void. Seven included distances equal 25 Mpc.
Only 161 of the source's 713 flag 1 rows in nest 41220 pass the cut.
Distance availability, the source's velocity selection and the sky coverage
all affect the apparent density. A streak or edge can reflect these choices
or distance errors.

[groups.csv](groups.csv) preserves selected source fields and one-based file
line numbers including the header. The integer `pgc` produces the stable
ID `pgc_<number>`. `objname` preserves the raw name. At
[line 11723](https://github.com/ekourkchi/GalaxyGroups/blob/19e98da0015b0462133133a23915e6d633614ad3/all.iter.2.v40.group#L11723),
PGC 44536 and the string `PGC044532` conflict. The record uses the
numeric key and flags that unresolved identity for the reader.

The navigation label `list` groups the local records together and keeps
each of 353 external nests separate. The original local table appears
in `lvdb_table`. Thirteen external nests have short labels using a cluster
name or a landmark galaxy. Other grouped rows use `Nest` and its number.
Flag 0 rows have no navigation list. Labels and display priority help
readers find objects. They carry no mass or confidence estimate.
Sources for labels include the
[Messier cross-index](https://assets.cambridge.org/97811070/18372/index/9781107018372_index.pdf#page=2),
[NASA on Centaurus A](https://science.nasa.gov/mission/hubble/science/explore-the-night-sky/hubble-caldwell-catalog/caldwell-77/),
[ESO on Fornax](https://www.eso.org/public/images/eso0949c/) and
[Kourkchi & Tully, §7](https://arxiv.org/pdf/1705.08068#page=8).

## Distances, axes and precision

`dcf2` is the file's individual distance field in Mpc. The field name
alone cannot establish which observations supplied a particular distance.
The [catalogue preparation code](https://github.com/ekourkchi/GalaxyGroups/blob/19e98da0015b0462133133a23915e6d633614ad3/catal.maker.v8.py#L687-L746)
shows several inputs. [Cosmicflows-2](https://arxiv.org/abs/1307.7213) and
[Cosmicflows-3](https://arxiv.org/abs/1605.01765) describe the variety of
methods. The map uses the file values directly. It neither infers distance
from velocity nor substitutes the group field `mDist`.

The [grouping code](https://github.com/ekourkchi/GalaxyGroups/blob/19e98da0015b0462133133a23915e6d633614ad3/grouping_v27.py#L494-L498)
uses `ed` as fractional distance error. It ranges from 5% to 25% here.
M87 has `dcf2 = 16.52` and `ed = 0.13`, an error scale of about 2.15 Mpc.
`DM` and `eDM` give distance modulus and its error in magnitudes.
No joint error model, uncertainty on a pair separation or common
observation date is implied.

All outer directions are tagged LEDA. Treat the reported J2000 equatorial
directions as aligned with the local ICRS axes for this illustration.
The author reads [J2000 columns](https://github.com/ekourkchi/GalaxyGroups/blob/19e98da0015b0462133133a23915e6d633614ad3/catal.maker.v8.py#L318-L319)
and [converts right ascension to degrees](https://github.com/ekourkchi/GalaxyGroups/blob/19e98da0015b0462133133a23915e6d633614ad3/catal.maker.v8.py#L1010-L1025).
Convert `ra` and `dec` to radians for α and δ. Model the distance as
heliocentric for this nearby Euclidean reconstruction.

```text
d = 1,000 × dcf2                         (kpc)
p = d × (cos δ cos α, cos δ sin α, sin δ)
xyz = p − p(Milky Way)
```

Use the [local origin](../local_group/README.md#coordinates-and-sizes)
at 8.178 kpc from the Sun. The axes point to RA 0° and 90° on the
equator and to the north celestial pole. Store each component to eight
decimal places in kpc for repeatable reconstruction. That numerical
resolution far exceeds the precision of the input distances.

## Reproduce

Run from the project root using Python 3.11+. The first two commands
work offline. After `make all`, the last command saves a portable reader
to a new file.

```sh
python3 -B examples/virgo/build.py | cmp - examples/Virgo.json
./lattice --db examples/Virgo.json --pretty show pgc_41361
./lattice --db examples/Virgo.json atlas --output Virgo.html
```

To re-extract, use an LF checkout at the pinned commit above.
[extract.py](extract.py) checks SHA-256
`af8d213d4b19318d116f6115b7015eefc5f8fd06c2699e7ab5f745363d631056`
before parsing the source. [build.py](build.py) checks both reduced
inputs through its own and the Local Group recipe's digest guards.
The single lock captures all 1,458 first revisions after two batches.
The creation date records this example's assembly.

```sh
python3 -B examples/virgo/extract.py /path/to/all.iter.2.v40.group | cmp - examples/virgo/groups.csv
```
