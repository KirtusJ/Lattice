# Delivery review · Windows and Tailorbird OS

**Finding.** The Windows x64 installer passed installation, upgrade, repair, removal and application tests on Windows 11. The default Tailorbird OS image booted with an editable Lattice application. It retained a new assessment through a reboot and produced a workspace desktop Lattice could read. This establishes a native local workflow. Complete desktop parity remains open.

[Windows download and digest](../../downloads/README.md) · [Native source and image](https://github.com/KirtusJ/Tailorbird-OS/tree/cb269496096fc30b97993efab3ea14d5721df196) · [Test output](results.txt) · [Checkout manifest](SHA256SUMS)

## G1 · What needed proving

The maintainer commissioned a focused adversarial claim review covering the installer and native preload, including publication to both main branches and replacement of the default OS image. This is a tool-assisted self-review by the implementer. The starting [Lattice tree](https://github.com/KirtusJ/Lattice/tree/34635b6a3031f0f67ad4cb188a69eb492d1e5bc6) required Windows build tools and supplied a separate, read-only Tailorbird review sheet. Existing workspaces use `lattice/v1`. They must survive the packaging change.

* **Windows.** Can a user run the editor and graph engine without fetching a compiler or installing Python? An MSI that merely unpacked a source checkout would fail. A successful run that relied on the developer's PATH would also fail.
* **Tailorbird.** Does a fresh default desk contain a real application? Can someone create a project, change a dependency, record a judgment, compare baselines and reopen the result offline? A launcher pointing to another computer or a screenshot would fail. Check the stronger claim of feature parity separately.

## G5 · Windows evidence

The [build recipe](../../ports/msi/README.md) pins its inputs. The [embedded distribution](https://docs.python.org/3.15/using/windows.html#the-embeddable-package) allows a private interpreter with a restricted search path. The MSI carries 129 files in an embedded cabinet, including the compiled graph library, Humboldt, SQLite, browser assets, licenses and guides. The tested installer is 13,194,894 bytes. Its SHA-256 is `47def5d7b1be6013d42f5a4abfed82940287de7b0dd3fd82a73fd2d4e2ec030c`.

* The first OS check rejected Windows 11 Pro x64 build 26300. Windows Installer reported version 603 and build 9600. Microsoft's [compatibility note](https://learn.microsoft.com/en-us/troubleshoot/windows-client/application-management/versionnt-value-for-windows-10-server) explains the version mismatch. The package now checks the host build from the registry and requires a 64-bit system.
* The package uses [per-user installation](https://learn.microsoft.com/en-us/windows/win32/msi/installation-context), rejects a forced machine install on first installation and uses [HKCU component keys](https://learn.microsoft.com/en-us/windows/win32/msi/ice38). WiX reported [ICE91](https://learn.microsoft.com/en-us/windows/win32/msi/ice91) warnings about user directories. These are intentional in this single-user package. A first removal left Python caches. Disabling bytecode writes in the installed launcher fixed the observed residue.
* Installed test version 0.9.9, upgraded to 1.0.0, then tried installing 0.9.9 again. Only the downgrade failed, with error 1603 and “A newer Lattice is installed.” Moved the installed `depth.hb` aside. Repair restored the matching digest. Removed, installed fresh and removed again. The application directory, component entries and Start shortcut were gone. An external SQLite project created on the preview reopened and retained digest `5e7287cc1a166944503c4da54dc228138be3bf560990c65974673c63eec46f8d`.
* The [installed smoke test](../../ports/msi/smoke.py) restricted PATH to System32, supplied invalid Python home and module paths, and verified that the interpreter only searched the package. It created JSON and SQLite workspaces in Unicode paths, followed three records from Send invitations, renamed, verified and exported both stores, generated every sample and fetched the workbench HTML on loopback. The Start shortcut target and arguments were inspected.

The [package replay](package_check.py) extracted the same installer to a disposable directory. The loaded Python, SQLite, Visual C++ runtime, SSL, crypto and graph DLLs came from that directory. Of 30 tests covering sample projects, revision integrity, review, time and storage, 29 passed. The symlink guard case skipped because this Windows account lacked the permission to create symlinks. Early harness attempts failed to import spawned worker functions or omitted a fixture. The replay now copies the six test modules and that fixture into the disposable directory after checking the application.

The [browser suite](../../test/browser.py) ran against a second administrative extraction. All 32 cases passed with Playwright 1.66.1 and Chrome 159.0.8154.113. A local request printed an exception header during the baseline comparison without a traceback. The case completed and three isolated reruns passed without that message. Its cause remains unknown. The full run redirected the harness to the package paths. The committed environment switch was then exercised with that case and the concurrent CLI case.

This was a developer machine. A system-only PATH reduces accidental dependency on build tools but cannot exclude a machine-wide DLL. The tests used silent installation. The interactive wizard, the shortcut opening the default browser, other Windows builds and a pristine Windows VM remain untested. The package is unsigned. A checksum identifies bytes against a trusted digest and supplies no publisher or antivirus verdict.

## G5 · Native evidence

The [desk application](https://github.com/KirtusJ/Tailorbird-OS/blob/cb269496096fc30b97993efab3ea14d5721df196/programs/lattice.txt) runs in Humboldt with the OS drawing, file and input services. Its [document engine](https://github.com/KirtusJ/Tailorbird-OS/blob/cb269496096fc30b97993efab3ea14d5721df196/lib/lattice.txt) uses complete workspace JSON. The launcher, First Light and the program are in the boot image.

### Current image

Use [Tailorbird OS 1.1.0](https://github.com/KirtusJ/Tailorbird-OS/blob/cb269496096fc30b97993efab3ea14d5721df196/docs/integration.md). The previous preload used the 1.0.0 release tree and missed the new desktop in PR 13. The combined image retains the newer kernel, Surfbird, Mockingbird and the other desktop fixes alongside Lattice. Its SHA-256 is `5b178fb25a585c72bb4ea0cff87d6b9310c54e753808ee01e460a12beb569533`.

The 1.1.0 QEMU session produced [this complete workspace](combined.json). Its Revisit assessment on `proof@1` survived reboot, and desktop JSON and SQLite returned the same digest. The [exchange replay](exchange.py) now checks 13 workspaces against the combined system, including both generations of guest fixtures.

### Earlier tests on the 1.0.0 baseline

These results describe [the previous preload](https://github.com/KirtusJ/Tailorbird-OS/tree/a770c37a49beb858b5be1b15c80bba01b244e038). The following digest identifies that historical build only.

1. Reproduced the old default image on Windows before modifying the contents. Built the new image on Windows and rebuilt it from pinned compiler sources in Debian Linux 6.12.117, with Python 3.13.5 and GCC 14.2. Both builds and the downloaded default ISO matched at 93,343,744 bytes and SHA-256 `d01d3cb455790ede85b06957d592ac0a50ca4d553ebb3c1ff0fd245dd76269b9`.
2. A [rebuild of the first publication](https://github.com/KirtusJ/Tailorbird-OS/actions/runs/52091673174) caught a real discrepancy. The image had been assembled before the last change to `NOTICES.md`, which is embedded on disk. A local rebuild produced the same different digest as GitHub. Rebuilt with the final notices and the complete MIT license, then checked the final image from a separate checkout. The [correction](https://github.com/KirtusJ/Tailorbird-OS/commit/a770c37a49beb858b5be1b15c80bba01b244e038) leaves the application code and example unchanged.
3. On the original build, booted a writable copy in QEMU 11.2 with UEFI, q35, two cores, 1536 MiB, 1280 × 800, no model and no network. Used the launcher, mouse and keyboard, both themes and the native file picker. Revised the invitation to 7 pm, pinned the current booking, recorded Revisit on `proof@2`, saved a second baseline and [traced the dependencies](trace.png). Created a separate field book with a work item. Rebooted and [compared the saved selections](reopened.png). Reopened the new file too.
4. On the corrected image, opened First Light from the launcher, attached Revisit to `proof@1` with reason “check booking”, rebooted the same writable copy and [reopened that assessment](persisted.png). Extracted [the saved workspace](persisted.json) and checked its exact subject in the desktop CLI.
5. Read [First Light after editing](guest.json) and [the new project](blank-start.json) back from the guest disk. Desktop verification of the former found 10 records, 12 revisions, two baselines and generation 4. SQLite and JSON produced the same canonical digest for each workspace. The CLI returned the assessment on the correct revision.
6. The host engine tests on Linux and Windows exercised exact walks, edits, forks, rollback, judgments, selection and baselines, with 16 malformed cases rejected. The [exchange test](exchange.py) then echoed 12 documents byte for byte after stripping outer whitespace and appended a revision while preserving all preceding revisions. The largest example had 1,458 revisions. This was an engine test. It does not measure rendering that example in the guest.

Use one writer and trusted data. A pre-write comparison can detect an earlier edit but cannot lock out a simultaneous writer. Keep a separate backup. The native views include local links, a board, time, sections and metric records. SQLite, MCP, HTTP serving, 3D rendering, measured spatial comparisons and full validation of arbitrary nested fields remain desktop capabilities. Physical hardware, very large guest files and exhaustive UI paths were outside this test.

## Replay

From a complete Lattice checkout with [desktop binaries built](../../docs/platforms.md), use a clean sibling checkout for the OS. On Linux use `python3`.

```sh
python audit/delivery/verify.py
git clone https://github.com/KirtusJ/Tailorbird-OS ../bird
git -C ../bird checkout --detach cb269496096fc30b97993efab3ea14d5721df196
python audit/delivery/exchange.py ../bird
```

For a separate Linux image build, start in that OS checkout with fresh sibling directories available.

```sh
git clone https://github.com/KirtusJ/Humboldt ../humboldt
git -C ../humboldt checkout --detach 32e42db79d6a222f8ee434e8cf417022855d6b6c
git clone https://github.com/KirtusJ/Canary ../canary
git -C ../canary checkout --detach 40454ed08d8c0da3f647e7894f0ff05c27acad36
sh tools/make.sh ../humboldt ../canary
cmp made.iso tailorbird.iso
python3 tests/lattice.py ../humboldt/humboldt
```

For the guest exercise, follow the [native walkthrough](https://github.com/KirtusJ/Tailorbird-OS/blob/cb269496096fc30b97993efab3ea14d5721df196/docs/Lattice.md) on a disposable writable copy. On a Windows test machine, run `python audit/delivery/package_check.py` to exercise the packaged modules without registering the app. Add `--browser` in a host Python environment with Playwright and Chromium, or set `LATTICE_CHROMIUM` to an installed Chrome executable. The driver runs outside the package. The server and CLI both use its private interpreter. To check registration, upgrades and removal, use the [installer tests](../../ports/msi/README.md#test-the-package) and inspect [Windows Installer exit codes and logs](https://learn.microsoft.com/en-us/windows/win32/msi/command-line-options).

## G6 · Release boundary

The delivery is a per-user offline MSI and a native editor in the default OS image. Existing tagged OS downloads and the separate review sheet retain their original scope. The desktop format is unchanged. Keep the Windows package version distinct from the CLI build label. The [manifest](SHA256SUMS) covers the Lattice checkout except itself. The [current image](#current-image) identifies the OS commit and ISO digest for this delivery.
