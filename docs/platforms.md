# Lattice on three systems

| System | What runs there | Where the data lives |
| --- | --- | --- |
| [Linux x86-64](#linux-x86-64) | Editor, CLI, local server, MCP, Canary and Humboldt | Local SQLite or JSON |
| [Windows x64](#windows-x64) | Same desktop tools with a native DLL and Windows Humboldt | Local NTFS, SQLite or JSON |
| [Tailorbird OS 1.0.0](../ports/tailorbird/README.md) | Native Humboldt reader with list, warnings, exact traversal and a return note | A bounded offline copy of one output and its inputs |

The [platform review](../audit/platforms/README.md) lists the particular machines, exclusions and tests. Use a trusted local directory and one operator. Desktop instructions start at the repository root with 64-bit Python 3.11 or later. Stop the server before rebuilding.

## Linux x86-64

Install GNU Make, GCC, binutils, coreutils and gzip. A complete checkout includes the Linux runtime.

```sh
make all
./lattice --db light.sqlite serve --open
```

The default location follows `XDG_DATA_HOME`, normally `~/.local/share/lattice/workspace.sqlite`. Use local storage with hard links, atomic rename, file locking and directory sync.

## Windows x64

Use 64-bit Python and LLVM with Clang and LLD. Keep workspaces on local NTFS. Run in PowerShell.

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

The reverse direction works the same way. Never move a live database by copying its main file alone. For Tailorbird OS, use [a review sheet](../ports/tailorbird/README.md) and retain the full workspace on the desktop. Review sheets omit unrelated records and cannot restore a database.

## Repeat the checks

Build first. On Windows run the following commands. Use `python3` on Linux.

```powershell
python -m unittest discover -s backend/qa -v
python -m unittest discover -s test -v
python test/browser.py -v
```

The last command requires [Playwright and a browser](../CONTRIBUTING.md). On Linux, `make -C backend test` also checks the linked instruction streams. For the guest, follow the [boot procedure](../ports/tailorbird/README.md#repeat-the-guest-test). The release [manifest and receipts](../audit/platforms/README.md) cover specific sources and outputs. Optional proofs, MongoDB, hardware, other processor architectures and network filesystems require separate qualification.
