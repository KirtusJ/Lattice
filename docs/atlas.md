# Atlas · distance with a stated meaning

Use Atlas when the gap between two centres is a quantity you could write
down. A plan of a workshop needs a scale and origin. A set of points from a
mathematical model might only have coordinate units. A dependency graph
with no common frame belongs in Mesh, Field or Regions.

[Portable Local Group](example/Local-Group.html) · [Workspace](../examples/Local-Group.json) · [Data and selection](../examples/local_group/README.md) · [Checks](../audit/atlas/science/README.md)

[Explore the Virgo Supercluster region](virgo.md) for a larger map, group navigation and a depth example.

## Start at home

Download the HTML file and open it locally in a modern browser. The Milky
Way is the origin. Use **Vicinity** to frame its neighbours, then **Close up**
to fit its reported half-light radius. The graticule turns with the sphere.
It is an orientation cue. There is no star map, simulated orbit or inferred
mass boundary. In 3D, **Overview** restores the starting orientation. In 2D it refits the current plane. The four
corners button fits the sample at the current angle.

![Milky Way, the Magellanic Clouds and other nearby galaxies at the Vicinity stop.](screens/vicinity.png)

![The Milky Way half-light radius shown by the selected scale sphere.](screens/milky-way.png)

The inspector names the size measure for each record. The half-light
radius of a spheroid and the scale length of an exponential disk describe
different properties. Even when two measurements use the same unit,
compare their definitions before comparing their values.

## A gap on the screen and a distance in space

1. With the Milky Way selected, choose **Measure**, type **M31** and press
   Enter. The separation of the stored centres is about **780 kpc**.
   The figure of about 776 kpc in Andromeda's note uses the Sun as origin.
   Rotate, zoom and switch to 2D. The numerical measurement stays fixed.
2. Choose **Inspect Andromeda**. Select **Measure** again and enter **M32**.
   Fit the pair. In 2D their projected centres are less than 1 kpc apart.
   The displayed ruler still reports roughly **6.5 kpc** in three dimensions.
3. **Inspect M 32** explains why even that value needs context. Choosing
   the upper distance estimate for M31 and the lower for M32 gives about
   **47 kpc**. This is a sensitivity example, with both values changed
   together. It is neither a confidence interval nor a membership test.
   Open **Source & values** on either end for the catalogue identifiers
   and the inputs used in the calculation.

![A dashed ruler between the Milky Way and Andromeda in the light theme.](screens/ruler.png)

![M 32 remains visible inside Andromeda’s translucent X–Y projection.](screens/overlap.png)

### Reading the marks

* In 3D, drag to orbit. Shift-drag or Pan moves across the scene. Wheel
  or pinch zooms at the pointer. With the map focused, arrows rotate,
  Shift + arrows pan, **+** and **−** zoom, **F** centres the selection and
  **0** fits the frame. Press **/** to find a name or exact ID.
* **Enlarge small markers** imposes a pixel minimum. Turn it off to compare
  projected radii. A missing radius has no surface in that mode. Search
  still works. The reticle marks selection even through occlusion. Zoom is
  finite. Extremely different scales can keep distinct centres subpixel.
* A label stays horizontal. It can move to avoid another object or disappear
  near an edge. A nameplate can keep its previous side, so different paths
  to the same view may place a title differently. Click the text to check its identity. Use Display settings
  to turn nameplates, grid, motion or surface detail down. System reduced
  motion takes precedence.
* The camera is orthographic. Its orientation changes the projection,
  never the data. 2D opens on X–Y and paints the smaller extent last.
  In 3D the renderer sorts scale symbols by centre depth. Intersections
  of solid surfaces are approximate. Select an obscured record by ID.
  A dashed line is a ruler. It is independent of citations.
* The scale bar gives a **projected** length. The separation readout always
  uses the Euclidean norm of the three original coordinate differences.
  Display precision is rounded. No model of measurement error is applied.

## Which plane should I use?

**2D** replaces the volume with a flat Cartesian chart. Pick **X–Y**,
**X–Z** or **Y–Z** in the inspector. **Projection** means some
centre distances may shrink. **True plane** means all the exported
centres have constant depth in that chart. If a tilted plane or line
can preserve every distance and none of the axis planes can, a **U–V**
chart is offered. It uses the first exported centre as origin and the
first distinct displacement for U. The orientation follows export order.

Classification uses the complete export, including folded and isolated
positions. The [test](../audit/virgo/plane/README.md) works on the stored
numbers. Even tiny scatter can make a measured sample three-dimensional.
A scene that looks flat at one scale can be much deeper at another.
**Measure** keeps the spatial answer in every view. **Fit pair** changes
the scale to suit the chosen chart. A foreground selection reticle keeps
its centre clickable when another point projects onto the same pixel.
Find a specific record by ID if centres coincide.

## Run it with your own data

After [building](../README.md#run-it), work in fresh files. To open a
writable copy of the sample and choose Atlas in the sidebar, run

```sh
./lattice --db sky.sqlite import examples/Local-Group.json
./lattice --db sky.sqlite serve --open
```

To make a two-bead calibration case from scratch, run

```sh
./lattice --db bench.sqlite init Bench
./lattice --db bench.sqlite apply schemas/examples/bench.json
./lattice --db bench.sqlite atlas --lock "As drawn"
./lattice --db bench.sqlite atlas --lock "As drawn" --output Bench.html
```

The [input](../schemas/examples/bench.json) puts the second centre at
(3, 4, 12) millimetres. The X–Y length is 5 mm. **Measure** reports 13 mm.
You can also put a component like this in a record's components array.

```json
{
  "type": "lattice/metric/v1",
  "space": "coordinates",
  "unit": "u",
  "frame": "Test grid · origin A · right, up, toward reader",
  "xyz": [3, 4, 12],
  "radius": null,
  "measure": "Point only",
  "source": "Calibration case C",
  "priority": 70
}
```

Use **physical** with exactly one of `mm`, `cm`, `m`, `km`, `au`, `ly`,
`pc`, `kpc`, `Mpc`, or **coordinates** with `u`. Define origin, orientation
and meaning in the frame description. All plotted records must use
the same space, frame and unit with the same spelling. Convert lengths
and radii together before combining datasets. The app cannot verify what
an author intended by a frame label.

Each selected record may carry one [metric component](../schemas/metric.schema.json).
The three coordinates are numbers, each zero or magnitude 10⁻¹² to 10¹².
The radius is null or a positive number in that range. Priority is an
integer from 0 to 100. Priority favors a nameplate when space permits. The highest priority
determines the initial selection, with exact IDs breaking ties. They do not affect distances.
Atlas rejects mixed frames, malformed metric components and more than
4,096 placed records. Ordinary v1 storage can preserve a custom component
that Atlas will reject. Test it with the atlas command.

## Disclosure and replay

The CLI emits [Atlas JSON](../schemas/atlas.schema.json) by default.
`--output` creates a new, self-contained HTML reader. Review the JSON
before sharing. **Every selected metric record is included**, including
records off-screen or hidden by workbench filters. Each entry includes
identity, title, kind, revision, coordinates, size definition, source,
priority, citation risk, canon state, up to 800 characters of body and the
listed scalar metadata fields in the schema. The HTML contains those data
in an encoded block readable by the recipient. Payloads, complete history,
unplaced records and their text stay out. Warnings can still originate from
unplaced inputs. A snapshot digest and current workspace name are included
even for a saved selection.

A lock selects recorded revisions. Workbench filters and time sliders do
not define an Atlas export. Opening from the live UI binds the request to
the current snapshot. Refresh from the source to pick up changes. The
return link opens the live workbench. An exported Atlas has no link to
the server. A hash can compare two copies. It supplies no signature or
authority. Retain the [workspace](../schemas/README.md) to reproduce the
selection or inspect its exact history.
