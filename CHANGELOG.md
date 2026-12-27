# Changes to the workbench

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
  identify the source by commit and the [active manifest](audit/workbench/SHA256SUMS).

[Historical changes at their original commit](https://github.com/KirtusJ/Lattice/blob/7f98dd890679a2821f530504dc7498c224c17eca/CHANGELOG.md)
