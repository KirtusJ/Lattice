# Lattice releases

## 1.0.0-alpha.6 · Virgo · 26 December 2026

* [Explore the Virgo region](docs/virgo.md) and the Local Group. Navigate authored lists in Atlas, isolate a selection, compare depth with projected length and inspect the source for each position. Both sky workspaces open as examples in the UI and CLI.
* Keep Mesh and Atlas planes separate from the cube through delayed loads. Cycle coincident flat records, retain camera state through playback and verify when one plane can preserve all stored centre distances.
* Keep the projection controls reachable on short screens, protect the scale rule over bright surfaces, refuse implicit measurement substitutions and check the images actually rendered in the guide.
* Bound history growth during batch construction. Keep the existing v1 schema, storage formats and local Linux x86-64 scope. [Review and limitations](audit/virgo/README.md).

## 1.0.0-alpha.5 · Atlas · 26 December 2026

* [Explore 106 galaxy centres](docs/example/Local-Group.html), compare a 3D separation with its 2D projection and inspect either source. Store a [physical or coordinate frame](docs/atlas.md) in ordinary v1 components. The CLI produces JSON or offline HTML. No workspace migration.
* Shade small spherical marks in 3D and retain horizontal labels through camera motion. Retain larger hit areas, stable keyboard order and depth-aware picking. Ease the last step of dense Field refinement. The [visual trials](audit/atlas/visual/README.md) include the cost of disabling grouping.
* Bind composite CLI edits to the document they opened. Check publication paths before writing. Separate caller-owned results from internal snapshots. Compare [host behavior](audit/atlas/hardening/README.md) and [selection latency](audit/atlas/finalhost/README.md).
* Introduce the [Lattice mark](brand/README.md), refresh the [guide images](audit/atlas/gallery/README.md) from one application lock and use a [Lattice workspace](audit/atlas/ledger/gallery.json) to track them.
* [Adversarial review](audit/atlas/README.md) covers the full application, including the parts unchanged by Atlas. This is a local evaluation build.

## 1.0.0-alpha.4 · Regions review · 26 December 2026

* Navigate named, explicitly unnamed and unassigned sections in 2D or 3D. Each [frame](docs/sections.md) carries at most 16 records and outlines together. Cross-frame pins still matter.
* Start an existing workspace with [`serve --regions-only`](docs/operator.md). Set a worker cap, use JSON startup announcements and drain accepted work on normal shutdown. Locate an exact ID with `regions --locate`.
* See outlined spatial groups in Field. Hidden members no longer supply sample dots, group titles or individual link strokes. Use the group list for deliberate inspection.
* Refuse incomplete transfers. Close staged files before publishing them. Detect stale record links, retain keyboard focus through section changes and reserve space for the mobile list.
* Existing lattice/v1 workspaces need no migration. Section metadata is optional. The local reader holds the workspace on its host. [Evidence and exclusions](audit/regions/README.md).

## 1.0.0-alpha.3 · adaptive review · 26 December 2026

* Explore a larger fitted cube. Set label priority, zoom into nested Field groups, inspect their membership and return to the flat plane. [Controls and data format](docs/placement.md).
* Save coordinates and featured status per revision. The [Strata survey](audit/adaptive/strata.md) includes 2,318 records and two incompatible claims about one arch. [Offline tour](docs/example/Lattice-Tour.html).
* Reuse confirmed time intervals and bounded recent results. Old results remain explicitly identified while loading. [Timing evidence](audit/adaptive/stream.md).
* Refuse stale editor, packet, export and time reads or writes across workspace replacement. Preserve the draft on conflict. [Host checks](audit/adaptive/host.md).
* Restore invalid review warnings to temporal detail, reduce label collisions in both projections and update light and dark controls. [Review decision](audit/adaptive/README.md).

## 1.0.0-alpha.2 · 26 December 2026

Local Linux x86-64 application. The [offline tour](docs/example/Lattice-Tour.html) is a read-only demonstration. [Installation](README.md#run-it) · [Main release review](audit/promotion/README.md) · [Evidence and construction history](evidence/README.md)

| Area | Change | Try it |
| --- | --- | --- |
| Spatial graph | Orbit a 3D field, locate a point, cut by depth or return to 2D. Dense fields sample links. | [Camera controls](docs/volume.md) |
| Time | Inspect revision order, saved selections or inclusive world intervals and compare two states. Unrecorded selections cannot be recovered. | [Nine Knocks](audit/volume/city.md) |
| Review | Inspect changed pins, exact historical warnings, assessment lineage and recipients of forwarded guidance. Cited inputs remain visible in packets. | [Archipelago](audit/volume/archipelago.md) |
| Authoring | Preserve multiline instructions and pending drafts, compare the intended revisions and detect concurrent edits. | [Editor controls](audit/volume/editor.md) |
| Integration | CLI slice and MCP lattice_slice, bounded resource payloads, tool schemas, timeout handling and shell recovery. | [Integration guide](docs/integration.md) |
| Storage | Refresh SQLite views after WAL commits and reject redirected JSON lock files. Use a local filesystem with hard links. | [Storage checks](audit/volume/store-fixes.md) |
| Evaluation | Investigate 292 real project records across two saved states. | [Four questions](audit/volume/notebook/exercise.md) |

The workspace format remains lattice/v1. Keep an export before editing. Lattice source now carries the [MIT license](LICENSE). Bundled third-party materials retain their notices.

## 1.0.0-alpha · previous baseline

[Previous main](https://github.com/KirtusJ/Lattice/tree/abe0b7947e25aa411afb83e2fb9f76bb871bfefe) · [RC3 qualification](audit/rc3/README.md) · [Original release decision](audit/release.md). Its test receipts describe that baseline.
