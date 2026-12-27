# Lattice review index

Start with the [current assessment](platforms/README.md) and
[manifest](platforms/SHA256SUMS). Those identify the source under examination.
Use the root of a complete checkout when verifying file digests.

Earlier directories preserve the results of earlier examinations. Their
claims, timings, screenshots and checksum lists belong to the commits
that produced them. A changed file on the current branch should differ.
Use the linked tree when reproducing historical results.

| Subject | Evidence |
| --- | --- |
| Linux, Windows and Tailorbird OS | [Current review](platforms/README.md) |
| Workflow, baselines, input changes and judgments | [Workbench tree](https://github.com/KirtusJ/Lattice/tree/30266c225bb2e6f2dd9a13ea39033b642180e806/audit/workbench) |
| Distance measurements, projections and gallery checks | [Virgo tree](https://github.com/KirtusJ/Lattice/tree/7f98dd890679a2821f530504dc7498c224c17eca/audit/virgo) |
| Metric frames and visual identity | [Atlas tree](https://github.com/KirtusJ/Lattice/tree/66209d162ecd09458e5706e6e7d16e1e1da49858/audit/atlas) |
| Regions and adaptive rendering | [Regions](regions/README.md) and [adaptive views](adaptive/README.md) |
| Early release decisions | [Original index](https://github.com/KirtusJ/Lattice/blob/7f98dd890679a2821f530504dc7498c224c17eca/audit/README.md) |

A test passing on one checkout cannot establish usability or operational
safety for another installation. Keep the source, procedure and outcome
together when reporting a result.
