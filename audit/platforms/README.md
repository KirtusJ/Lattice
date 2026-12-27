# Platform compatibility review

**Finding · Supported within the tested roles.** Linux x86-64 and Windows x64 run the workbench, including the CLI, local HTTP service, MCP and both stores. Tailorbird OS 1.0.0 runs an offline review client. It can trace pins and return a note for explicit application on a desktop. Full editor or database parity on all three systems remains unestablished.

[Build and run](../../docs/platforms.md) · [Linux results](linux.txt) · [Windows results](windows.txt) · [Guest transcript](guest.txt) · [Exchange digests](interchange.sha256) · [File manifest](SHA256SUMS)

## G1 · Commission and boundary

On 2026-12-27 UTC the repository owner requested a fresh adversarial review of cross-compatibility, with Linux, Tailorbird OS and Windows as the primary targets, corrections to the software and catalogue, and publication to main. The scratch volume was E per the owner's correction. Local checkouts and disposable guest images used public examples. No private workspace was required.

The [starting tree](https://github.com/KirtusJ/Lattice/tree/30266c225bb2e6f2dd9a13ea39033b642180e806) supported the Linux host. The native binding rejected Windows. JSON publication required POSIX mechanisms. Earlier Tailorbird work demonstrated individual programs and packet review. None established a portable workbench.

The acceptance questions were whether a clean build could run real graph and interface code, whether storage preserved revisions during conflicting writes, whether a complete export survived a round trip, and what a booted Tailorbird guest could actually do. A native guest workflow required execution in the guest and a usable result back on the host. Booting an image or running its source in desktop Humboldt alone was insufficient.

This was a focused, tool-assisted ACR by the implementing reviewer, with ordered gates G1, G5 and G6. The method was acr.core 1.0, PCP ACR OS 1.0.18, specification SHA-256 `39efd83b4122545455124f20420f212590a06064f391b259e93ea968449e6b7f`. Evidence came from inspected source, external upstream revisions, direct execution and retained results. This is a self-review.

## G5 · Challenges and observations

The suite ran against [f646502](https://github.com/KirtusJ/Lattice/tree/f646502ceb9a5648baa4a2bd9b01bf106a214040) from a clean checkout. Subsequent changes concern help text, guides, receipts and verification tools. Linux and Tailorbird OS booted separately in QEMU 11.2.0. The Windows tests ran directly on the host.

| Environment | Execution | Outcome |
| --- | --- | --- |
| Debian 13 x86-64 guest, Linux 6.12.117+deb13-amd64, Python 3.13.5, GCC 14.2.0 | Q35 with WHPX, offline build in RAM, native and application suites | 13 native checks passed. Application suite ran 204 tests with three Windows-only skips. |
| Windows 11 Pro x64, Python 3.15.3, Clang 19.1.2 and LLD | Native build in a path containing a space, clean runtime fetch, NTFS | 13 native checks passed. Application suite ran 204 tests with 13 skip reports. A second NTFS volume passed a 25-test subset covering storage and views, with six skips. |
| Chrome 159.0.8154.113 on Windows, Playwright 1.66.1 | Local service and real browser | 32 tests passed, including delayed responses, editor state and concurrent CLI changes. |
| Tailorbird OS 1.0.0 x86-64 | UEFI Q35, two CPUs, 1 GiB RAM, network disabled | Six successful actions and two expected rejections. All eight outputs and statuses agreed with desktop Humboldt. The captured note was applied and read back. |

**Native calls.** Both linkers preserved 1,923 instruction bytes across seven Canary functions. The [Windows bridge](../../backend/windows.c) changes the calling convention. Byte identity covers the original functions only. The independent native tests exercise the call boundary, including concurrent multigraphs. All nine compiled Humboldt programs had matching SHA-256 values across desktops. Windows accepted the [pinned executable](../../runtime/README.md) locally and by download. Supplying a text file for the runtime stopped the build at the checksum check.

**Storage.** The initial Windows port trial reported 16 failures and 10 errors among 195 tests. Some tests assumed Unix filenames, direct script execution or POSIX APIs. After those corrections, holding a JSON reader open still made replacement fail with access denied. The first Win32 rename path then produced a second filename for some path lengths. A new checkout exposed nine failures and two errors. The [fix](../../core/winfiles.py) supplies a trailing wide NUL independently of alignment. [Regression checks](../../test/test_document_lock.py) compare exact directory entries across 12 Unicode names, hold an old reader across replacement and exercise lock release after failed commits. Both systems exercised multiprocess writers and process exit on either side of publication.

The Windows skips include five POSIX lock tests, three other Unix-specific checks and five symlink creation cases or subcases denied by the account. The operator test also confines its signal-delivery branch to POSIX. Skip reports include subtests. No system settings were weakened. File replacement does not establish power-loss durability. Windows lacks the Linux directory flush in this implementation.

**Transfer.** A Windows SQLite observatory export crossed into the Linux guest. Linux imported it, generated the same 1,150-byte sheet, renamed the workspace to `Linux return`, exported it and returned the bytes over the serial channel. Windows imported the result into a fresh Unicode path on E, verified eight records, nine revisions and one baseline, and produced a byte-identical export. Only the name and generation changed on the trip. [Replay the comparison](check.py) locally with `python audit/platforms/check.py` after building. It compares the local desktop against the recorded [digests](interchange.sha256).

**Guest execution.** The [pinned OS](https://github.com/KirtusJ/Tailorbird-OS/tree/de30a906f7a8c10b287fd8694709ee9cd7250bb7) compiled and translated [the reader](../../ports/tailorbird/Lattice.txt) from guest storage. An early call without a revision key exposed a missing-input comparison. The final list and issues probes run without that argument. The negative controls truncate the sheet and request an unknown revision. Desktop tests also cover cycles, a baseline, malformed notes, refusal to overwrite and a concurrent edit before apply. See the [boot procedure](../../ports/tailorbird/README.md#repeat-the-guest-test) for the replacement serial console and host comparison. No physical installation, removable-media transfer or interactive terminal session was tested.

## G6 · Release and limits

Publish the two desktop paths and the bounded guest workflow. The [platform guide](../../docs/platforms.md), [operator guide](../../docs/operator.md), [integration guide](../../docs/integration.md), [overview](../../docs/Lattice-Overview.pdf) and [specification](../../docs/Lattice-Specification.pdf) describe their respective roles. Historical reviews remain attached to their own trees in the [index](../README.md).

Verify a complete checkout from its root with `python audit/platforms/verify.py` or `sha256sum -c audit/platforms/SHA256SUMS`. The manifest excludes itself. The test logs retain outcomes and skip reasons. Serial boot chatter and machine-specific paths are omitted.

Keep one trusted operator, a local filesystem and a separate full export. Reopen the review for other filesystems, architectures, Windows releases or guest builds, and after any change to the ABI, save protocol or review format. Browser automation here covers Chrome on Windows. Linux exercised the HTTP service and rendering pipeline. Optional proof replays, MongoDB, other browsers and human usability testing fall outside this review.
