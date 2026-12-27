# From Virgo to the Local Group

[Open Virgo.html](example/Virgo.html) · [Workspace](../examples/Virgo.json) · [Data and sources](../examples/virgo/README.md) · [Geometry test](../audit/virgo/plane/README.md)

Download the raw HTML file and open it in a browser. No installation or server
is needed. The map starts at the Milky Way in a sample of **1,458 galaxies**.
The bright crosshair marks your selection. A small locator makes a distant
or unresolved object easy to find. Check the inspector for its actual size.

## Visit two neighbourhoods

1. Choose **Virgo Cluster**. On a small screen, use the stacked layers
   button in the top bar and type Virgo. The opening landmark is **M87**.
   Choose **Isolate** to show the 161 galaxies in this sample with
   catalogue nest 41220. Drag to see the strong dependence on viewpoint.
2. Open **Measure**, type **Milky Way** and press Enter. Atlas now shows
   records from both lists. **16,519 kpc** is the nominal 3D distance.
   It uses the individual catalogue measurements. M87 alone has a
   reported fractional distance error of 13%. The readout's final
   digits are useful for checking a calculation, not for estimating precision.
3. Clear the ruler with **×**. Choose **Local Group** to visit the
   106-record [local selection](../examples/local_group/README.md).
   Try **Vicinity**, then **Close up**. The sphere shows the Milky Way's
   adopted 5.75 kpc half-light radius. The example stops at galaxies.
   **Overview** returns to the regional sample.

![M87 highlighted in an isolated selection of 161 Virgo Cluster galaxies. The dotted outline follows the outermost projected centres.](screens/m87.png)

The **Virgo Supercluster** is the traditional name of the wider region in
[this NASA overview](https://imagine.gsfc.nasa.gov/features/cosmic/local_supercluster_info.html).
The Local Group and the Virgo Cluster are separate systems within that
picture. The map includes other nearby galaxies as context. It does not
assign supercluster membership, trace a gravitational boundary, estimate
orbits or provide a complete census. The selection cuts and the difference
from a flow-based definition are [documented with the sample](../examples/virgo/README.md).

## A deceptive pair

**Find** `pgc_39718` (NGC 4270). **Measure** to `pgc_41729` (NGC 4522).
Select **2D**, then choose **Y–Z** in the inspector. Read the scale bar
as well as the angle of the ruler. Fit pair magnifies the short projected
gap to fill the available space.

![Flat light-theme Y–Z chart for NGC 4270 and NGC 4522. A 6.68 kpc projected gap hides almost 9,757 kpc of depth.](screens/projection.png)

The centres appear **6.68 kpc** apart after dropping X. Their stored
positions are **9,756.67 kpc** apart. Try **X–Z** or **3D**. The view
changes, and the full separation stays fixed. This is the most compressed
pair in Y–Z among the 1,062,153 pairs we checked. The selection is deliberate.
It illustrates information loss, not the typical size of that loss.

## When the measurements disagree with the sky

Try **Find** `pgc_37967` (NGC 4038) and **Measure** to `pgc_37969` (NGC 4039).
[NASA's Hubble observations](https://science.nasa.gov/mission/hubble/science/explore-the-night-sky/hubble-caldwell-catalog/caldwell-60-61/)
show the Antennae galaxies interacting. Why does the ruler put them
**1,470 kpc apart**?

Their directions are only 67 arcseconds apart. The catalogue's individual
distances are 22.08 and 20.61 Mpc, with fractional errors of 9% and 6%.
That difference along the line of sight dominates the result. Give them
the same catalogue group distance of 21.60 Mpc in a
[separate calculation](../audit/virgo/science/antennae.py) and the
separation shrinks to about 7 kpc. That second value illustrates
sensitivity to an assumption. Neither calculation establishes their
true separation. The map keeps both original measurements.

## Why does the Fornax group look stretched?

Find NGC 1399 and rotate the view. Across its 49 sampled group members
the individual distance estimates span 8.59 to 23.12 Mpc. The median
fractional error is 13%. The group distance field gives 18.09 Mpc
for every member. Substituting that value would flatten much of the
depth and would silently change the question.

A radial streak can resemble the “fingers of God” seen when velocities
are converted to distances. Atlas uses the catalogue’s individual
distance field directly. Shape alone cannot establish the cause or the
true depth of this group. The [pair check](../audit/workbench/fornax.py)
reconstructs all 1,176 separations from the catalogue directions and
distances. NGC 1792 belongs to a different catalogue group.

## What the outlines mean

* **Groups** uses the exact nonblank text in `facts.list`, up to 160
  characters. The first landmark is the highest priority member, with ID
  breaking ties. A count refers to the whole list, including members
  outside the viewport. Some lists have only one representative here.
  460 galaxies in the regional selection have no group assigned.
  The older standalone Local Group file uses its original source lists
  such as `anchor`. Those list names describe how the data was prepared.
* The guides trace the convex outline of projected member centres.
  A foreground or background point can fall inside another list's outline.
  Only **Isolate** selects by list. No line implies a citation.
* On large samples, automatic grouping can keep just the landmark and
  selected endpoints of a compact list visible. A count label visits the
  list. Selecting a sphere inspects a record. Zooming in reveals more.
  A visited list stays expanded as you pan and zoom until you leave it
  or choose **Overview**. Selecting a different list can cancel isolation.
* **Display settings** controls outlines and grouping independently.
  Turning off **Enlarge small markers** disables grouping and hides
  locators for records of unknown size. The selection reticle remains.
  The footer counts individual centres, including those too small to resolve.
  The hidden count covers folded members in the viewport, including
  those whose landmark is outside it.
  This file retains all selected points in memory. Use [Regions](operator.md)
  for server-side loading of individual levels.
* **Find** can reach an overlapping or collapsed record by exact ID.
  **Measure** needs a second record. Entering the current ID or an
  ambiguous substring requires an explicit choice.

## Use the same records locally

With a [built checkout](../README.md#run-it), choose **Workspace data →
Examples → Virgo Supercluster region → Open copy**, then **Atlas** in the sidebar.
Use **Regions** to inspect paths and counts. The dependency mesh has no
physical scale and the sample invents no links between galaxies.

Or run these commands with fresh output paths.

```sh
./lattice --db sky.sqlite init --sample virgo
./lattice --db sky.sqlite verify
./lattice --db sky.sqlite atlas --output sky.html
./lattice --db sky.sqlite serve --open
```

The smaller example is `--sample local-group`. Both readers use the
[metric component](atlas.md#run-it-with-your-own-data) and include all
selected metric records. Review the export before sharing it.
