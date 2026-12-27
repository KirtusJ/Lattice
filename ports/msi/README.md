# Building the Windows installer

End users need only the [MSI](../../downloads/README.md). These steps are for maintainers on Windows x64. Start with a clean checkout, build [the Windows programs](../../docs/platforms.md#build-from-source), and run the desktop tests.

Use the [WiX 3.14.1 binary archive](https://github.com/wixtoolset/wix3/releases/tag/wix3141rtm) and [Python 3.15.3 Windows embeddable package for x64](https://www.python.org/downloads/release/python-3153/). Unpack WiX. Keep the Python zip intact. The build machine needs the .NET Framework for the WiX tools. The two input hashes from this run are below.

| File | SHA-256 |
| --- | --- |
| wix314-binaries.zip | `6ac824e1642d6f7277d0ed7ea09411a508f6116ba6fae0aa5f2c7daa2ff43d31` |
| python-3.15.3-embed-amd64.zip | `7a81e95e5d28752c0a22b3eb6511738ce22749c78d58785bcd41678477b1be50` |

Example from the repository root, with WiX and the zip under an existing scratch directory.

```powershell
python ports/windows.py
python ports/msi/package.py --wix C:\scratch\wix --python C:\scratch\python-3.15.3-embed-amd64.zip --scratch C:\scratch --output C:\scratch\Lattice-1.0.0-x64.msi
```

[The packager](package.py) verifies the Python zip and stages the application, dependencies, docs and notices. It isolates module search with the embedded interpreter's path file and disables bytecode caches in the installed launcher. WiX embeds the cabinet. No downloads or compilation run during installation. File components use deterministic IDs and HKCU key paths. The MSI has a stable upgrade family and a product code per version. Increment the three-part version for a new published installer. The package code and cabinet metadata can differ across builds.

## Test the package

Run `python audit/delivery/package_check.py` to check the published MSI in a temporary directory. The optional `--browser` flag runs the browser tests there as well. See the [test requirements](../../audit/delivery/README.md#replay). Check actual installation separately.

Use a disposable account without an existing Lattice installation. Test an older package, then a newer version. Confirm Start opens the workbench. Try both a missing-file repair and a downgrade. Run the smoke test after upgrade and again after a fresh install. Confirm that uninstall removes the application and shortcut while retaining your exported data outside the program directory.

```powershell
msiexec.exe /i C:\scratch\Lattice-1.0.0-x64.msi /qn /norestart /L*v C:\scratch\install.log
python ports/msi/smoke.py
msiexec.exe /fo C:\scratch\Lattice-1.0.0-x64.msi /qn /norestart /L*v C:\scratch\repair.log
msiexec.exe /x C:\scratch\Lattice-1.0.0-x64.msi /qn /norestart /L*v C:\scratch\remove.log
```

Wait for each operation to finish and check its exit code before continuing. The [smoke test](smoke.py) invokes the installed interpreter with a system-only PATH, conflicting Python environment settings and a temporary data directory. It exercises all examples, SQLite, JSON, graph traversal, edits and the local HTML endpoint. See the [delivery review](../../audit/delivery/README.md) for evidence and limits.
