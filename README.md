<picture>
  <source media="(prefers-color-scheme: dark)" srcset="brand/night.png">
  <source media="(prefers-color-scheme: light)" srcset="brand/day.png">
  <img width="100%" src="brand/day.png" alt="Lattice. Keep the work and its reasons together. A warm reference connects three planes of changing evidence.">
</picture>

# Lattice

**Lattice is a local workbench for projects whose decisions depend on changing information.** Put work on a board, link each decision to the exact evidence behind it and save a baseline before the next change. When a source changes, follow the affected work without losing the original reasoning.

[Overview · PDF](docs/Lattice-Overview.pdf) · [Specification · PDF](docs/Lattice-Specification.pdf) · [Run locally](#run-it) · [Walkthrough](docs/work.md) · [Offline examples](docs/example/README.md)

![First Light work board. A changed gallery booking affects an invitation in review and the task of sending it.](docs/screens/opening.png)

## The library moved opening night to 7 pm

The proof says 6. Jules has flagged the mistake. **Check the invitation** cites the earlier booking, and **Send invitations** still depends on that proof. The photographs are already on the wall.

1. Open **Check the invitation → Review pins**. Compare the original booking with the new time.
2. Choose **Revise with inputs**. Correct the wording and its source together. Updating the citation alone would leave the wrong time on the invitation.
3. Open **Send invitations → Review pins**. Check the new proof. Choose **Update citations** if the mailing instructions still fit or **Revise with inputs** if they need editing. Save a baseline and compare live work with **Print proof**.

A card’s status, its evidence and a reviewer’s judgment are separate. A move to Done records progress. The original disagreement stays attached to the exact proof that Jules saw.

[Follow the example or bring your own project](docs/work.md)

## Run it

On **Linux x86-64**, install 64-bit Python 3.11 or later, GNU Make, GCC, binutils, coreutils and gzip. The build works offline from a complete checkout.

```sh
git clone https://github.com/KirtusJ/Lattice.git
cd Lattice
make all
./lattice serve --open
```

On **Windows x64**, install 64-bit Python 3.11 or later and LLVM with Clang and LLD. Use local NTFS. The first build fetches and checks a pinned Humboldt runtime. Run in PowerShell.

```powershell
git clone https://github.com/KirtusJ/Lattice.git
cd Lattice
python ports/windows.py
python lattice serve --open
```

**Tailorbird OS** runs a native offline review tool. Copy [Lattice.txt](ports/tailorbird/Lattice.txt) and [review.txt](ports/tailorbird/review.txt) into one folder. In that folder run `run Lattice.txt review.txt =issues`. [Trace the example and return a note](ports/tailorbird/README.md).

See the [platform guide](docs/platforms.md) for offline builds, system requirements and tests. The following server instructions apply to Linux and Windows. On Windows use `python lattice` in place of `./lattice`.

Open [127.0.0.1:7331](http://127.0.0.1:7331/) if a browser does not launch. Stop with Ctrl+C. A missing workspace starts with **First Light**, the fictional library project. Existing files retain their data. Choose **Workspace data → New** for a blank project or **Examples** for another copy.

Data stays on disk, normally in `~/.local/share/lattice/workspace.sqlite` on Linux or `%LOCALAPPDATA%\lattice\workspace.sqlite` on Windows. Set `LATTICE_DB` or put `--db PATH` before the command to choose a file. A `.json` suffix selects document storage. Export the complete workspace for a backup.

**Deployment scope** — One local operator with a trusted directory. Author and owner names are labels. Keep the service on loopback. There is no shared login, authenticated approval or remote hosting layer. [Operations and recovery](docs/operator.md)

## Choose a view

| When you need to… | Open |
| --- | --- |
| Plan the next step or see who owns it | [Board](docs/work.md) |
| Separate current disagreements from older assessments | [Review](docs/work.md#read-review) |
| Trace the impact of a change through a project | [Mesh](docs/volume.md) |
| Compare the working plan with a saved decision | [Baselines](docs/work.md#save-the-agreement) |
| Explore sections of a large collection | [Regions](docs/sections.md) |
| Show physical relationships in a common frame | [Atlas](docs/atlas.md) |

![Strata in Field. Outlined regions surround a selected quartz arch.](docs/screens/regions-field.webp)

A board is optional. Keep a research notebook, map a production process or inspect a physical survey. Try the [Virgo Supercluster region](docs/virgo.md) in a standalone browser, or explore [a changing city](docs/example/Lattice-Tour.html). Download the raw HTML to run it locally.

## Use it with other tools

```sh
./lattice --db light.sqlite init --sample first-light
./lattice --db light.sqlite --pretty impact room
./lattice --db light.sqlite --pretty trace send
./lattice --db light.sqlite --pretty review-context send
```

Use a fresh path for the example. The first query follows downstream work. The next follows exact citations. The last finds judgments on those revisions, including disagreements that an outgoing citation packet can miss.

The [integration guide](docs/integration.md) covers CLI and MCP, SQLite reporting, JSON and the optional [MongoDB archive](adapters/mongo/README.md). MCP starts read-only. For automation that can write, bind the batch to both generation and snapshot.

## Inspect the implementation

Canary runs the graph kernels. Humboldt builds the browser shell, layouts and offline readers. Python handles storage and interfaces. JavaScript manages browser interaction. The proof suite checks selected rules with Lean and Splendida.

* [Run the platform checks](docs/platforms.md#repeat-the-checks) and [review the findings and limits](audit/platforms/README.md).
* Inspect the [workspace contract](docs/contract.md), [schemas](schemas/README.md) and [proof boundaries](proofs/README.md).
* [Reproduce the bundled runtime](runtime/README.md) or inspect the [visual system](brand/README.md).

Created by Kirtus Justus. [MIT license](LICENSE). Component licenses and astronomy data credits remain with their sources.
