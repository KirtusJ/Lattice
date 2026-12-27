# Explore one region at a time

Use Regions when you know a useful hierarchy or want to step through a large
workspace without downloading its complete graph. A survey, for example, might
have one result at the top, a layer of reefs, then hundreds of observations
under each transect. An unconnected transect still has an entry. For a
cross-cutting question such as “Which projects depend on this instrument?”,
use the full dependency mesh or an impact query. Regions deliberately omits
links across frame boundaries.

## Try it in a fresh directory

From the repository root after `make`, these commands use a new local workspace.
Existing databases are protected. Change the filename if it already exists.

```sh
./lattice --db reef.json init 'Reef study'
./lattice --db reef.json apply - <<'JSON'
{"expected":0,"changes":[
  {"op":"create","id":"overview","title":"Recovery study",
   "components":[{"type":"lattice/section/v1","path":[]}]},
  {"op":"create","id":"reef","title":"Reef survey",
   "components":[{"type":"lattice/section/v1","path":["Coast","South reef"]}],
   "links":[{"to":"overview"}]},
  {"op":"create","id":"reading","title":"Reading 7",
   "components":[{"type":"lattice/section/v1","path":["Coast","South reef",null]}]},
  {"op":"create","id":"unfiled","title":"Instrument manual"},
  {"op":"lock","name":"First survey"}
]}
JSON
./lattice --db reef.json --pretty regions
```

The root has one record and two outlines. **Coast** holds two records and
**No section** holds one. Inside Coast is **South reef**. Enter South reef
for a direct record and an **Unnamed section** containing the other record.
The link back to the overview counts as **1 other pin** there.

For the next frame, copy a group key and the **snapshot** from that same
reply. This shell example uses Python to copy them without editing the JSON.

```sh
./lattice --db reef.json regions | python3 -c '
import json, subprocess, sys
root = json.load(sys.stdin)
coast = next(g for g in root["groups"] if g["title"] == "Coast")
subprocess.run(["./lattice", "--db", "reef.json", "--pretty", "regions",
                coast["key"], "--snapshot", root["snapshot"]], check=True)
'
```

For a saved selection, add `--lock 'First survey'` to **each** regions
command, starting at the root. A changed workspace requires a fresh root,
even if the selected baseline was unchanged. Keys are temporary and opaque.
Each child key is scoped to the snapshot, lock and partition algorithm.
Developers must bump `PARTITION` in `core/regions.py` before changing how
membership, frame ordering or keys are assigned. Old keys should fail instead
of opening unrelated contents after an upgrade. Use the record ID and
version for durable references. A standalone CLI
command reopens the workspace each time. The local server can reuse the index
while you navigate the same selection.

## Authoring rules

A section is revision metadata inside the existing **components** array.
Preserve other components when revising. In particular, time intervals,
placements and measurements need not be discarded to move a record. A
revision creates a new version and can cause pin drift in other records.
Moving a record does not rename a group for everyone else.

* Use one object containing exactly `type` and `path` as above. A path has
  zero to 256 segments. Each is `null` or a case-sensitive string of 1–48
  Unicode code points without outer whitespace, controls, formatting codes,
  line or paragraph separators. Matching is exact without normalization.
* The same path shares one section. Siblings named `null` merge into one
  unnamed section. The string `"Unnamed section"` is an authored name.
  Distinguish groups by kind and key, especially for duplicate-looking labels.
* An empty path places an item directly at the root, subject to display
  capacity. A missing component leaves it unfiled. When nobody supplies a
  section the root reads **No sections** and needs no extra click.
  A duplicate or malformed section component goes under **Invalid section**.
  The optional metadata is interpreted at display time. The generic document
  validator does not enforce this convention or rewrite malformed data.
* Long stretches without branches or direct records may share an outline
  labelled with **›** between names. Literal names containing that separator
  or a double quote, and names matching a missing-section label, appear in
  JSON quotes so that different paths remain distinguishable. Read
  the revision's components for its original path.

## Read the warning before tracing

`risk` is computed across the selected graph **before** it is divided
into frames. A record can have zero local links and still be affected.

| Value | Meaning |
| --- | --- |
| 0 | No exposure to a changed input or missing target canon was found. This does not establish that the conclusion is correct. |
| 1 | At least one direct pin differs from its selected input version or the target has no chosen canon. |
| 2 or greater | Subtract one for the shortest dependency distance to a direct warning. |

Check `unsettled` separately. It concerns this record's own canon.
Use the stable record ID and version for comparisons. Edge indices refer
only to the current `nodes` list and can change between frames or locks.

In Coast, compare the current graph with the historical chain.

```sh
./lattice --db examples/Coast.json --pretty regions --locate summary
./lattice --db examples/Coast.json --pretty show summary
./lattice --db examples/Coast.json --pretty dependencies summary
./lattice --db examples/Coast.json --pretty trace summary
./lattice --db examples/Coast.json --pretty diff 'First survey'
```

The summary's third direct input, Canopy recovery, lives outside the
root frame. It still counts. Dependencies reaches the selected counting
rule at v2. Trace follows the versions actually cited, reaching v1.
A corrected method does not supply a missing observation. Use the
[integration guide](integration.md) for the complete graph contract.

## Reading a frame

At most 16 records and outlines combined appear in one frame. Large sibling
lists are paged in label order. Automatic subdivisions are navigation aids,
never authored classifications. **Area** uses median splits along the widest
remaining coordinate when all records being split have valid XYZ and
there is some variation. Exact spatial ties use graph traversal order. **Set** packs nearby entries in a deterministic traversal of
the undirected link graph, including isolates. Neither guarantees a semantic
community. Within an overfull layer, up to four featured or warning-bearing
records can remain directly visible, with featured records ranked first,
then warning status, distinct neighbor count and ID. This never promotes a
record through an authored boundary. More than four landmarks can require
descent. A change to the workspace can change automatic subdivisions.

The XYZ in each frame is **local diagram space**. Use Field for authored
positions and the record itself for exact measurements. A directed edge
means the source has at least one pin to the target ID. It does not prove
the pinned version matches the displayed target version. Each directed
pair appears once. **Other pins** (the JSON field `omitted`) counts outgoing
pins from visible records beyond those pairs. A link to another level adds
one. If A both uses and cites B here, that gives one local link and one
other pin. Hidden sources contribute no pins. Group counts include
descendants, each selected head once.

An unopened group transmits its label, kind, total, local position and
navigation key. It sends no leaf sample. Names and counts may be sensitive,
and a client can request descendants. This is a display policy with no
access-control guarantee. The server still reads the entire workspace.

## Find a disconnected record

A section does not need a citation to be navigable. Its outline and count
provide an entry point. For an exact ID from a ticket or a handoff, use the
CLI to enter the matching frame directly. For example, from a built checkout

```sh
./lattice --db examples/Coast.json --pretty regions --locate survey-4
./lattice --db examples/Coast.json regions --locate survey-5 --lock 'First survey'
```

The first result includes the path to Quadrat 7. The second finds Meteor
watch in Desert sky without any links. This explicit lookup is local to
the CLI. It returns the same bounded frame as following its key and
snapshot. For a previous opening supply `--snapshot` as well. An unknown
or unselected ID is an error. Fuzzy search and whole-workspace triage
belong in the ordinary workbench.
