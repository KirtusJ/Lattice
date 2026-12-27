# Lattice on three systems

| System | What runs there | Where the data lives |
| --- | --- | --- |
| [Linux x86-64](#linux-x86-64) | Editor, CLI, local server, MCP, Canary and Humboldt | Local SQLite or JSON |
| [Windows x64](#windows-x64) | Same desktop tools with a native DLL and Windows Humboldt | Local NTFS, SQLite or JSON |
| [Tailorbird OS with Lattice](#tailorbird-os) | Native desk editor, baselines, work board, exact walks and assessments | Complete JSON workspaces |

The [delivery review](../audit/delivery/README.md) covers the installer and native app. The [earlier platform review](../audit/platforms/README.md) covers desktop builds and the standalone reader. Use a trusted local directory and one operator. Source builds start at the repository root with 64-bit Python 3.11 or later. Stop the server before rebuilding.

## Linux x86-64

Install GNU Make, GCC, binutils, coreutils and gzip. A complete checkout includes the Linux runtime.

```sh
make all
./lattice --db light.sqlite serve --open
```

The default location follows `XDG_DATA_HOME`, normally `~/.local/share/lattice/workspace.sqlite`. Use local storage with hard links, atomic rename, file locking and directory sync.

## Windows x64

[Download the installer](../downloads/README.md) for a self-contained per-user installation. Keep workspaces on local NTFS. The installer launches a loopback server on a free port.

### Build from source

Only developers building the Windows program need 64-bit Python and LLVM with Clang and LLD. Run in PowerShell.

```powershell
python ports/windows.py
python lattice --db light.sqlite serve --open
```

The builder looks beside Clang on PATH, then in the standard LLVM folder. For a custom installation or a fully offline build, specify the LLVM bin directory and a local copy of [the pinned runtime](../runtime/README.md).

```powershell
python ports/windows.py --llvm "C:\Program Files\LLVM\bin" --runtime "C:\Tools\humboldt.exe"
```

With no local input, the builder uses the cached executable in `build` or downloads the pinned revision from GitHub. A checksum mismatch stops the build. The [bridge](../backend/windows.c) adapts Windows calls to the checked Canary machine code. Each desktop builds its own native library. Keep the build directories separate.

Use `python lattice` in place of `./lattice` in other guides. For MCP hosts configure the Python executable as the command and the absolute path to `lattice` as the first argument. The default database is `%LOCALAPPDATA%\lattice\workspace.sqlite` unless `XDG_DATA_HOME` is set. On either desktop `--db` overrides `LATTICE_DB`, which overrides those defaults.

JSON writers lock a byte in the stable companion file. NTFS replacement lets an existing Lattice reader finish on the old file. An unrelated program can still deny access. A long wait for another writer can time out. Reopen and verify before retrying a failed save. Staged data is flushed, but Linux directory sync and power-loss guarantees do not carry over. Protect the workspace folder with your account permissions.

## Tailorbird OS

The [Tailorbird OS 1.1.0 default image on main](https://github.com/KirtusJ/Tailorbird-OS/raw/main/tailorbird.iso) preloads the [native workbench](https://github.com/KirtusJ/Tailorbird-OS/blob/main/docs/Lattice.md). Press Super, type Lattice and press Enter. Use **New file** for a blank project. On first save the example goes to `/notes/Lattice.json`. **Save copy** writes and opens a new full copy. The app runs offline. SQLite, MCP, browser views, 3D rendering and desktop reporting stay on the desktop. Use one writer and a separate full backup.

## Move a workspace

Use file arguments to preserve UTF-8 bytes across shells. Stop edits, export to a fresh name, transfer the export, then import into a fresh destination. For example, start on Windows.

```powershell
python lattice --db light.sqlite export move.json
python lattice --db light.sqlite verify
```

On Linux, compare the verified SHA-256 with the one from Windows.

```sh
./lattice --db restored.sqlite import move.json
./lattice --db restored.sqlite verify
```

The reverse direction works the same way. Never move a live database by copying its main file alone. For Tailorbird OS transfer the complete JSON to a second FAT volume and use **Open** on the desk. On return, validate and import the saved JSON into a fresh destination. For a deliberately limited exchange, [a review sheet](../ports/tailorbird/README.md) omits unrelated records and cannot restore a database.

## Repeat the checks

Build first. On Windows run the following commands. Use `python3` on Linux.

```powershell
python -m unittest discover -s backend/qa -v
python -m unittest discover -s test -v
python test/browser.py -v
```

The last command requires [Playwright and a browser](../CONTRIBUTING.md). On Linux, `make -C backend test` also checks the linked instruction streams. For the native app, use the [OS checks](https://github.com/KirtusJ/Tailorbird-OS/blob/main/docs/Lattice.md#scope-and-evidence). For the standalone reader use the [older boot procedure](../ports/tailorbird/README.md#repeat-the-guest-test). The release [manifest and receipts](../audit/delivery/README.md) cover specific sources and outputs. Optional proofs, MongoDB, hardware, other processor architectures and network filesystems require separate qualification.
