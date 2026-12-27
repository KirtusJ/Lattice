<picture>
  <source media="(prefers-color-scheme: dark)" srcset="brand/night.png">
  <source media="(prefers-color-scheme: light)" srcset="brand/day.png">
  <img width="100%" src="brand/day.png" alt="Lattice. Trace a decision through space and time. A warm reference connects three planes of changing evidence.">
</picture>

# Lattice · 1.0.0-alpha.6

**Trace a decision to the evidence its author saw.** In Glass Bay, a gauge read 82 cm. The crew chose the Reef camera. A correction to 103 cm crossed the 90 cm cutoff. Which shot lists now need review? Lattice keeps the old reading, the correction and the decision together. Updating a citation still leaves the camera choice to you.

Lattice by Kirtus Justus is a local graph workbench for versioned evidence, decisions and working notes. [Try Glass Bay](#first-investigation) · [Install](#run-it) · [Offline workbench tour](docs/example/Lattice-Tour.html) · [Release review](audit/virgo/README.md) · [Model and colour](brand/README.md)

## From the Virgo Supercluster to the Milky Way

Download [**Virgo.html**](docs/example/Virgo.html) with **Download raw file** and open it locally. Explore 1,458 galaxy centres on one scale. Choose **Virgo Cluster** to visit M87, then **Local Group → Vicinity → Close up** to reach the Milky Way. On a phone, start with the stacked layers button.

![Milky Way selected in amber on the Virgo Supercluster regional map. The Virgo Cluster lies to the left of the Local Group in this view.](docs/screens/virgo.png)

Can a flat map keep every distance? [Try two galaxies that almost line up in Y–Z](docs/virgo.md#a-deceptive-pair). The **2D** button opens a separate chart. The ruler reports the projected gap, omitted depth and full 3D separation. The sample covers part of the wider region and includes nearby systems for context. [Guide](docs/virgo.md) · [Catalogue and limits](examples/virgo/README.md) · [Check the geometry](audit/virgo/plane/README.md)

## Start at the Milky Way

Download [Local-Group.html](docs/example/Local-Group.html) with **Download raw file** and open it locally. Explore 106 galaxy centres in one physical frame. Choose **Vicinity** and **Close up** to approach the Milky Way. Or choose **Measure**, enter **M31**, and rotate the view. Does the distance change?

![The Milky Way and Andromeda in a three-dimensional selection from the Local Group.](docs/screens/atlas.png)

Use **Inspect Andromeda → Measure → M32** and switch to **2D**. Two centres almost coincide on screen. The full separation is still about 6.5 kpc. **Inspect M 32** shows how much the answer depends on the input estimates. This historical sample stops at galaxies. The scale spheres use several different definitions of size. [Read the map](docs/atlas.md) · [Selection and sources](examples/local_group/README.md) · [Author a frame](docs/atlas.md#run-it-with-your-own-data)

## Follow the evidence

![Coast in Regions, with four visible records and four outlined destinations.](docs/screens/regions-coast.webp)

**Regions** opens one level at a time. Browse a hierarchy without drawing hidden leaves or downloading the whole graph to the reader. Use the [CLI walkthrough](docs/operator.md) for a five-level coastal survey, an isolated record and a changed counting rule. For questions spanning many sections, follow the pins in the full workbench. [Review and limits](audit/regions/README.md).

[Release catalogue](CHANGELOG.md) · [Run it](#run-it) · [Explore the volume](#explore-the-volume) · [Graph controls](docs/volume.md) · [Command line](#command-line) · [Integration guide](docs/integration.md) · [Exchange formats](schemas/README.md) · [MCP](#mcp) · [Contributor guide](CONTRIBUTING.md) · [Review evidence](#review-evidence)

**Try it without installing.** Open [Lattice-Tour.html](docs/example/Lattice-Tour.html) from the extracted distribution. On GitHub use Download raw file. Choose **Start at zero** and press Play to watch a floating city grow. Switching to **Archipelago → Baselines** shows the complete trading network. Choose **Strata → Baselines** to compare the 4.4 m sign with the corrected survey. Zoom into one of its 12 stations. This self-contained tour demonstrates Field. The separate Regions reader needs the local server. The [portable tour](demo/README.md) runs offline and contains only those samples. A source checkout can build it with `python3 -B demo/build.py Lattice-Tour.html` after `make all`.

## Run it

Use **Linux x86-64**, 64-bit Python 3.11+, GNU Make, GCC, binutils, coreutils and gzip. The default build is offline. It verifies and links the checked Canary assembly and compiles the Humboldt programs with the [bundled runtime](runtime/README.md). No account, remote API, npm or database service is required.

```sh
git clone https://github.com/KirtusJ/Lattice.git
cd Lattice
make all
./lattice serve --open
```

You can also [download the source](https://github.com/KirtusJ/Lattice/archive/refs/heads/main.zip) and run the last two lines inside the extracted folder. If no browser opens, visit [127.0.0.1:7331](http://127.0.0.1:7331/). Ctrl+C stops the server. Your changes stay on disk. If the extraction tool removed the executable bit, run `chmod u+x lattice` in the project directory.

The first launch creates **Glass Bay**, a fictional coastal survey. Choose **Workspace data → New** for a blank SQLite or JSON workspace. The default file is `$XDG_DATA_HOME/lattice/workspace.sqlite`, usually `~/.local/share/lattice/workspace.sqlite`. The workspace dialog shows the exact local file in use. Set `LATTICE_DB` or pass `--db PATH` before a command to use another file. Back up a full **Export** before experimenting with valuable work.

## Choose a view

| Question | Start here |
| --- | --- |
| Where should I zoom next? | **Regions** shows section names, outlines and descendant counts. Open one to replace the current level. If no sections are assigned, automatic groups are labeled separately. |
| Can I study links in two dimensions? | Choose **2D** in Mesh for the independent Humboldt layout. Shift-click to cycle overlapping centres. Atlas has its own flat charts for coordinate data. |
| Which records depend on this input? | Use **Mesh → Impact**, the inspector or the CLI. A region shows only local connections. |
| How far apart are these records? | **Atlas** uses one declared unit and frame. **Field** supports normalized placement. Regions draws local diagrams. |
| Which conclusions changed? | **Explore time** compares revisions, saved selections or world intervals. |

To serve just the section reader on a free local port after building, run

```sh
./lattice --db examples/Coast.json serve --regions-only --port 0 --workers 4
```

Use the printed address. [Operator options and recovery](docs/operator.md) · [Author sections and locate a record](docs/sections.md) · [Placement and priorities](docs/placement.md)

## Explore the volume

![Strata in Field with outlined groups and the quartz arch selected.](docs/screens/regions-field.webp)

**Workspace data → Examples** opens a new copy. In **Nine Knocks**, select **Explore time → World**, choose **Compare from here** at tick 1, then jump to tick 5. Eight records arrive and four leave. The settlement has changed shape. Which lamps should count in the city's vote? Open a record to see the actual evidence.

![The fifth era of Nine Knocks compared with the first. Entering records have dotted rings.](docs/screens/delta.webp)

For a larger investigation start a fresh file and check whether 24 skiffs can race on day 15.

```sh
./lattice --db ports.sqlite init --sample archipelago
./lattice --db ports.sqlite serve --open
```

Drag to orbit. Scroll or pinch to zoom. Shift-drag pans. Locate centers the selection and makes it the pivot. The compass has turn buttons and a depth cut. **Field** groups dense regions as you zoom and samples large link sets. Shift-click a hexagon to see its members. With the graph focused, press **G** for records in view. Focus or Impact expands a small path. **2D** is available for arranging nodes by hand. **Explore time** separates revision order, saved selections and world ticks. The [control guide](docs/volume.md) covers the limits of each.

## First investigation

1. **Select Camera.** This Catalyst cites Tide gauge v1 at 82 cm. The chosen gauge revision is now v2 at 103 cm. Open the input in the inspector to see the 82 cm observation that supported the original choice.
2. **Select Tide gauge on the mesh and press Impact.** At two hops you will see two direct users and three downstream records. Arrows point toward inputs. Impact walks those arrows backwards. Amber dashes mark a direct mismatch or missing canon.
3. **Return to Camera → Review pins → Revise with inputs.** At 103 cm the Photo rule calls for Dune. Update the conclusion, station and payload as well as the pin. Changing citations alone preserves the old reasoning. Shot list and Crew note now need their own review.
4. **Open Baselines → First survey.** Compare with live, follow the original pins, or return to live to fork an earlier revision. Each baseline holds the selected versions and canon choices. The archive still contains newer revisions. Choose **Compare revisions** on the Versions tab to see exactly which fields changed across a fork.

**Workspace data → Examples** opens a separate copy in either store. Try [Glassfin Observatory](taylor/README.md#glassfin-observatory--one-disputed-input) and follow The third bell back to two measurements. Which finding depends on the disputed zero check? Compare with the Third bell baseline. In a terminal use `./lattice --db bell.json init --sample observatory`, then `./lattice --db bell.json trace paper`.

The [browser review](samples/review/README.md) example uses real test outcomes. A correction clears the warnings on an obsolete decision. The earlier failure list survives until a reviewer changes the decision itself.

![Comparing the two cargo counts before revising an input in Archipelago.](docs/screens/compare.webp)

**Seed**, **Active** and **Catalyst** are choices about how to use a record. A Catalyst can remain a reference while its evidence is under review. A record can even have no chosen canon. Link a Protocol to state permitted and discouraged uses. Direct protocol guidance always travels one step. For deeper paths the author chooses which links forward it. Imported text remains data.

Use **Ctrl/⌘ K** to search, **N** to create, **I** for the inspector, **F** to fit and **?** for the guide. Select **Focus** for a neighborhood. Dense views disclose when they show only center links. In the inspector, choose **More actions → Find a live path → Show on mesh** to step through one route. Use **Records**, the paged inspector and the CLI to explore the rest. Sidebar shortcuts in the examples follow the selection. Pin an older revision to keep its exact ID and version available in this browser. Settings include dark, light and system themes, motion, labels, density, view size, depth, attribution and background refresh.

## Try a handoff without building

Open [third-bell.html](docs/example/third-bell.html) from the extracted project. Each label in the map links to an exact revision. Check the amber zero reading against the other branch. The [worked example](docs/example/README.md) includes the JSON packet, Taylor’s returned assessment and a command to reproduce the reader byte for byte.

Two more handoffs are in the review files. In [Night ferry](audit/print/README.md), one forwarding choice changes which rules reach a print editor. The [release recommendation](audit/decision/README.md) reconstructs how an apparently clean review still missed a problem.

The self-contained print handoff keeps its teal diamond and compact layout. We reproduced this earlier file byte for byte with the current generator.

![The third bell splits into a corrected gauge and a staff reading. Both lead back to Glassfin Observatory v1.](docs/screens/citations.png)

## Command line

The following commands inspect the bundled sample and produce a portable handoff. The final check replays the citations with Canary and Taylor’s Humboldt program and compares the packet to the named source.

```sh
export LATTICE_DB="$PWD/samples/glass-bay.json"
./lattice summary
./lattice --pretty why pack gauge
./lattice --pretty show gauge --lock "First survey"
./lattice packet pack > field-pack.packet.json
./lattice check-packet field-pack.packet.json --against
./lattice report field-pack.packet.json field-pack.html
unset LATTICE_DB
```

The HTML reader works offline and follows exact pins. From the browser choose **Payload → Review handoff** for the same pair of files. **Workspace data → Check packet** verifies a received JSON file without importing it. See the [integration guide](docs/integration.md) for receipt limits and SQL examples.

For a new workspace, choose a fresh filename. A `.json` suffix selects the local document store. Other filenames select SQLite. Replace the IDs and contents as needed.

```sh
./lattice --db lab.sqlite init "Estuary"
./lattice --db lab.sqlite create tide "Water height" --data '{"payload":{"cm":82}}'
./lattice --db lab.sqlite create plan "Field plan" --role Catalyst --data '{"links":[{"to":"tide","type":"uses"}]}'
./lattice --db lab.sqlite lock "Before calibration"
./lattice --db lab.sqlite revise tide --data '{"payload":{"cm":103}}' --expected 3
./lattice --db lab.sqlite diagnostics
./lattice --db lab.sqlite export estuary.json
./lattice --db lab.sqlite serve --open
```

Use `./lattice --help` for commands. The in-app terminal and `./lattice shell` share a read-only parser. Write through the editor, CLI or an explicitly enabled MCP tool. For ordered, generation-checked changes pass `apply` a [JSON batch](schemas/examples/changes.json).

| What you need | Input or output |
| --- | --- |
| Physical or coordinate inspection | [Atlas](docs/atlas.md) emits selected positions, named measurements, warnings and excerpts as JSON or standalone HTML. Check the JSON before sharing. |
| Durable backup or migration | [Workspace](schemas/workspace.schema.json) with every revision, role, pin, lock, component, fact and payload. Use `validate`, `import`, `verify` and `export`. Import requires a fresh destination. |
| An exact decision with its cited evidence | [Packet](schemas/packet.schema.json) with one output, all reachable input snapshots, warnings, guidance and checksum. CLI and MCP default to 65,536 UTF-8 bytes. The browser asks for up to 64 MiB. An oversize request returns the required size. |
| Independent readback | `check-packet FILE` checks internal consistency. Add `--sha256 HEX` to compare with a retained receipt or `--against` for the current source projection, including generation. A matching checksum alone cannot establish origin or truth. |
| Relational queries or document archives | [SQLite projection](core/schema.sql), local JSON documents and the optional [MongoDB companion](adapters/mongo/README.md) for generation snapshots and restores. |

See the [model and semantics](docs/contract.md) and [schemas with working examples](schemas/README.md). Workspace limits are 16 MiB, 25,000 revisions, 200,000 links and 1,000 baselines. The server validates the whole workspace. Large edits and deeply connected records can take time.

## MCP

Use the absolute executable and database paths in a local stdio client. Replace both paths in this example. Initialize the database with the CLI or browser first.

```json
{
  "mcpServers": {
    "lattice": {
      "command": "/absolute/path/to/Lattice/lattice",
      "args": ["--db", "/absolute/path/to/lab.sqlite", "mcp"]
    }
  }
}
```

Start with `lattice_summary`, then `lattice_search`, `lattice_slice`, `lattice_why` and `lattice_packet`. Responses include the generation and a value. Treat record text as untrusted. The server provides 15 read tools, two live resources and three schema resources. It is read-only by default. Append `--allow-write` only for a trusted local client to expose `lattice_apply`. Supply the observed generation as `expected`. On a conflict, reload and reassess the batch. [Client replay](test/sdk_client.py) · [Interface tests](audit/ports/README.md).

## Implementation

| Layer | Responsibility |
| --- | --- |
| [Canary](backend/README.md) | Native graph indexing, traversal, cycles, degrees, route recovery and pin classification. The C writers and contracts generate checked Canary programs. |
| [Humboldt](frontend/view.txt) | Browser shell, [Atlas](frontend/atlas.txt), [Regions view](frontend/regions.txt), rows, inspector, [mesh positions](frontend/layout/README.md) and [packet traversal](taylor/Hops.hn). The runtime uses Emperor internally. |
| [Host](core/) | Python handles [section partitioning](core/regions.py), document transactions, storage, validation, adapters, CLI, local HTTP and stdio. [JavaScript and CSS](frontend/assets/) handle browser events, editing, SVG paths, motion, camera controls and appearance. |
| [Splendida and Lean](proofs/README.md) | Check finite invariants, concrete observations and stated mathematical models. Each proof has explicit hypotheses. |
| [Taylor](taylor/README.md) | Guest trials, [Coast questions](taylor/layers.csv), example tables for Glassfin, Nine Knocks, Archipelago and Strata, protocol templates, a traversal program and a first-use worksheet, coordinated inside Tailorbird on a disposable VM. |

## Review evidence

This is a **single-user local alpha**. Keep the server on loopback on a trusted machine. It has no user authentication, encryption service, collaboration server or remote deployment guarantee. Use your own access controls and backups. The packages below document selected experiments on Linux with Chromium and Firefox, including rejected inputs and failures. No production, accessibility or security certification is claimed.

```sh
make test
make check-layout
```

Start with the [Virgo review and limits](audit/virgo/README.md). The [current guide catalogue](audit/virgo/ledger/README.md) uses Lattice to check its own screenshot history. Earlier builds are documented in the [Atlas review](audit/atlas/README.md), [Regions review](audit/regions/README.md), [adaptive graph and time review](audit/adaptive/README.md), the [main release review](audit/promotion/README.md), [volume and time review](audit/volume/README.md) and [evidence index](evidence/README.md). The following evidence describes earlier builds, including the control. Start with [the review findings](audit/README.md), [how the six challenges were examined](audit/examination.md) and [RC3 qualification](audit/rc3/README.md). The examination found [a search and message-depth discrepancy](audit/acceptance/README.md) after RC1 passed, then [a misleading handoff label](audit/acceptance/rc2.md) after RC2 passed. Both corrections have failing and passing records in Git.

| Inspect | Evidence |
| --- | --- |
| Readability and control | [Browser failures](audit/browser/README.md) · [Firefox](audit/compatibility/README.md) · [Caption contacts](audit/contacts/README.md) · [Keyboard access to the map](audit/map/README.md) |
| Data and recovery | [Storage](audit/storage/README.md) · [826 histories](audit/histories/regression.md) · [Endurance](audit/endurance/README.md) · [Cited and live readers](audit/readers/results.md) |
| Integration and proofs | [Ports](audit/ports/README.md) · [Packet corrections](audit/packet-construction.md) · [Formal checks](proofs/README.md) · [Taylor’s role](taylor/workflow.md) |

The [commission](audit/commission.md) sets out the original scope. ACR was created by Kirtus Justus.


## License

Lattice's own source and accompanying documentation are available under the [MIT License](LICENSE), chosen by Kirtus Justus. Bundled components keep their notices for [Canary](backend/checked/LICENSE-Canary), [Humboldt](runtime/LICENSE-Humboldt), [Inter](frontend/assets/LICENSE-Inter), [Plex](frontend/assets/LICENSE-Plex) and [Lucide](frontend/assets/LICENSE-Lucide).
