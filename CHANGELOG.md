# Changes to the workbench

## Windows installer and native Tailorbird application

* [Windows x64 MSI 1.0.0](downloads/README.md) installs the compiled workbench and its private runtime for one user. A Start shortcut opens the local editor.
* The [Tailorbird OS default image](https://github.com/KirtusJ/Tailorbird-OS/blob/main/docs/Lattice.md) preloads the native Humboldt editor. It reads and writes complete JSON workspaces. The standalone reader remains available.
* The CLI build label remains `workbench` and the workspace format remains `lattice/v1`. See the [delivery review](audit/delivery/README.md) and [active manifest](audit/delivery/SHA256SUMS).

## Desktop and offline review

* [Windows x64](docs/platforms.md#windows-x64) builds the same graph kernels and nine interface programs as Linux. Use local NTFS for the new Windows document lock and replacement path.
* [Tailorbird OS](ports/tailorbird/README.md) can inspect exact citations and return a note. The desktop commands `bird-pack` and `bird-note` export a sheet and draft a snapshot-bound change for explicit approval.
* The CLI build label remains `workbench` and the workspace format remains `lattice/v1`. See the [original assessment and manifest](https://github.com/KirtusJ/Lattice/tree/34635b6a3031f0f67ad4cb188a69eb492d1e5bc6/audit/platforms).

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
