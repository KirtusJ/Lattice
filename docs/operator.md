# Run a local section reader

**Scope.** One trusted operator on Linux x86-64 or Windows x64 with local NTFS. The command
line controls the server. There is no server administration GUI. Run from
a built checkout. The browser is the graph client.

Follow the [platform guide](platforms.md) first. With the [MSI](../downloads/README.md), use the bundled CLI. For a Windows source build, run
`python ports/windows.py` and use `python lattice` wherever a Linux example
calls `./lattice`. Tailorbird OS has a [native desk app](platforms.md#tailorbird-os).

## First walk

```sh
make all
./lattice --db examples/Coast.json serve --regions-only --port 0 --workers 4
```

Open the printed URL. Port 0 asks the operating system for a free port.
**Coast** is a fictional field notebook with 24 records, including Taylor's
six research questions. Its two baselines retain different counting rules.

![Coast with the summary selected in 3D](screens/regions-coast.webp)

1. Read **Can we compare visits?**. The summary lists three pins. Two
   targets are here. Its third citation goes to a record behind an outline.
   The footer counts **1 other pin**. In general this count also includes
   extra links from one visible record to the same visible target.
2. Open **Pacific coast**, then **Monterey Bay**. Try **2D**.
   **South reef** holds three records deeper in the survey. Follow it
   through **Transect B** to **Quadrat 7**. Winter survival needs review.
3. Choose **Level** to jump to the root. **Desert sky** has one record
   with no connections. **Unnamed section** and **No section** are also
   separate. The first is an explicit unnamed path. The second has no
   path assignment in a workspace that uses sections.

![Monterey Bay with four survey sections in the light 2D view](screens/regions-bay.webp)

Click an outline or zoom in over it. Zoom out past fit to return.
Focus the map and press Left or Right to browse the current level,
Enter to open, Backspace to ascend and 0 to fit. The list stays available
if two shapes overlap. **Link to this level → Copy link** captures the current frame.
The address bar can still refer to the entry point. A copied URL needs
the same local service address, data snapshot and compatible partition
version. Do not use a temporary key as a research citation.

Press Ctrl+C in the terminal when finished. To inspect the exact pins
from the same directory, try these separate read commands.

```sh
./lattice --db examples/Coast.json --pretty regions --locate survey-4
./lattice --db examples/Coast.json --pretty regions --locate survey-4 --lock 'First survey'
./lattice --db examples/Coast.json --pretty impact method
```

For the live editor, import a disposable copy and start the regular server.

```sh
./lattice --db trial.sqlite import examples/Coast.json
./lattice --db trial.sqlite serve --open
```

The regular workbench can write. Choose **Regions** from the live sidebar
to switch views. **Open live record** returns to the full editor and
requests the current snapshot. A mismatch requires a deliberate refresh.
The CLI also supports saved selections in [regions](sections.md).
The separate time viewer shows the revision sequence, named baselines
and world intervals. A section depth has no time meaning.

## When to leave the reader

Choose a path when following a single lead. If you need every record,
use the CLI export from the original workspace. A complete crawl repeats
breadcrumbs and frame metadata. In a [512-level example](../audit/regions/census.md)
the first response body was 451 bytes. Fetching every level once cost
70.5 MB for a 3.45 MB input. Following every outline still misses the
identities of pins that cross boundaries. Use the workbench or the
[CLI trace](sections.md#read-the-warning-before-tracing) to
check exact citations. The section reader has no export endpoint.

## Operator contract

| Option | Behavior |
| --- | --- |
| `--db PATH` | Before the command. A .json suffix selects the document driver. Other names select SQLite. |
| `serve` | Loopback only. Starts the editor and seeds a missing workspace with First Light. |
| `--regions-only` | Requires an existing valid source. Only the primary workspace, section frames, their revision excerpts and reader assets are exposed. No creation, editing, sibling browsing, report import or export endpoint. |
| `--workers N` | Between 1 and 12 active HTTP requests. Default 12. Excess demand can return 503. At most two simultaneous packet jobs in regular mode. |
| `--port N` | Default 7331. Use 0 for a disposable test. |
| `--announce` | Print one JSON line with version, URL, mode and workers on readiness. The restricted reader primes the root first. Readiness does not imply that a later read will succeed. |
| `--open` | Launch the default browser after binding. Omit for a CLI-only process. |

The restricted reader accepts JSON requests up to 8,192 bytes.
The primary root and each child are independent projections.
At most 16 records and groups share a frame. The server still validates
the whole document, and builds the selected graph and region index in
memory. The browser keeps the current level and retains camera state for
the ancestor path. Exiting a level removes its records from the active
view. JavaScript garbage collection, browser history, network logs and
physical memory reclamation are outside that claim. The workbench's
ordinary Field view and the offline tour retain structural data.

For JSON output, see [the warning legend and worked trace](sections.md#read-the-warning-before-tracing).
The region API uses the complete selection for warnings even when an
input is outside the local diagram.

## Failure and recovery

* **409** means the requested opening no longer matches. Keep any draft
  separately, return to the root and check the new revision before acting.
* **503** means capacity can be occupied. Let current work finish. Retry
  an idempotent read. If a write response was lost, verify the generation
  and exact content before deciding whether another write is necessary.
* **Stop** with Ctrl+C. Linux also accepts SIGTERM. Accepted work can finish before process
  exit. Wait for exit before replacing the source. A socket has a
  15-second inactivity timeout, not a total request deadline. External
  locks, slow clients and native operations can delay shutdown.
* **Preserve the source.** Use a canonical export for transfer and check it
  with `validate`. Do not copy an active SQLite main file without its
  journal. Do not edit internal SQLite rows directly. Verify after any
  uncertain write, recovery or storage error.

This reader limits HTTP operations. It provides no user authentication,
field-level secrecy, multi-tenant isolation, remote transport protection
or guarantee against local filesystem writes. SQLite recovery may touch
journals. Names, counts and record bodies can disclose other information.
Anyone with local access could walk the graph. Keep the service on a
trusted machine. Never forward its port to a shared network.

## Files and trust

Use a local directory that only trusted users and processes can change.
The JSON driver opens the file without following a final symbolic link.
The SQLite driver checks the database and its journal, shared memory and
WAL paths before connecting. A process with directory write access can
still replace paths between checks and use. Keep the workspace and its
sidecars together. Stop local writers and close connections before
restoring files. Prefer a complete export into a fresh destination.

The workspace menu can show cached names. A validated open determines
the content you see and the snapshot you edit. If other processes update
data, reload before making a decision. Loopback access and session
checks provide no accounts, roles for access control or remote hosting.
