# Changes to the workbench

## Desktop and offline review

* [Windows x64](docs/platforms.md#windows-x64) builds the same graph kernels and nine interface programs as Linux. Use local NTFS for the new Windows document lock and replacement path.
* [Tailorbird OS](ports/tailorbird/README.md) can inspect exact citations and return a note. The desktop commands `bird-pack` and `bird-note` export a sheet and draft a snapshot-bound change for explicit approval.
* The CLI build label remains `workbench` and the workspace format remains `lattice/v1`. See the [current review](audit/platforms/README.md) and [active manifest](audit/platforms/SHA256SUMS).

## Workbench edition

* A new workspace opens on First Light. Board shows work items, owners,
  exact inputs and status changes. Save a baseline and compare it with
  live work. Other workspaces keep their existing records.
* Review separates open checks, historical judgments and graph structure.
  The new review-context query finds incoming judgments while preserving
  the outgoing packet format.
* CLI and MCP batches accept the snapshot from summary alongside the
  expected generation. Existing generation-only calls keep their original
  limits. See [write guidance](docs/integration.md#write-deliberately).
* The local host preserves active workspaces during menu scans. The
  offline tour checks its script hash. A separate interpreter can now
  [rebuild the distributed runtime](runtime/README.md).
* The overview and specification describe the same product as the
  refreshed [visual guides](docs/work.md). The workspace format remains
  `lattice/v1`. The CLI build label is `workbench`. For reproducibility
  identify the source by commit and the [workbench manifest](https://github.com/KirtusJ/Lattice/blob/30266c225bb2e6f2dd9a13ea39033b642180e806/audit/workbench/SHA256SUMS).

[Historical changes at their original commit](https://github.com/KirtusJ/Lattice/blob/7f98dd890679a2821f530504dc7498c224c17eca/CHANGELOG.md)
