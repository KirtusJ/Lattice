# Lattice review index

Start with the [current assessment](delivery/README.md) and
[manifest](delivery/SHA256SUMS). Those identify the source under examination.
Use the root of a complete checkout when verifying file digests.

Earlier directories preserve the results of earlier examinations. Their
claims, timings, screenshots and checksum lists belong to the commits
that produced them. A changed file on the current branch should differ.
Use the linked tree when reproducing historical results.

| Subject | Evidence |
| --- | --- |
| Windows MSI and native Tailorbird preload | [Current review](delivery/README.md) |
| Linux, Windows and standalone Tailorbird review | [Platforms tree](https://github.com/KirtusJ/Lattice/tree/34635b6a3031f0f67ad4cb188a69eb492d1e5bc6/audit/platforms) |
| Workflow, baselines, input changes and judgments | [Workbench tree](https://github.com/KirtusJ/Lattice/tree/30266c225bb2e6f2dd9a13ea39033b642180e806/audit/workbench) |
| Distance measurements, projections and gallery checks | [Virgo tree](https://github.com/KirtusJ/Lattice/tree/7f98dd890679a2821f530504dc7498c224c17eca/audit/virgo) |
| Metric frames and visual identity | [Atlas tree](https://github.com/KirtusJ/Lattice/tree/66209d162ecd09458e5706e6e7d16e1e1da49858/audit/atlas) |
| Regions and adaptive rendering | [Regions](regions/README.md) and [adaptive views](adaptive/README.md) |
| Early release decisions | [Original index](https://github.com/KirtusJ/Lattice/blob/7f98dd890679a2821f530504dc7498c224c17eca/audit/README.md) |

A test passing on one checkout cannot establish usability or operational
safety for another installation. Keep the source, procedure and outcome
together when reporting a result.
