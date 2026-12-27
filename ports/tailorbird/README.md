# Review a Lattice result in Tailorbird OS

For full workspace editing open **Lattice** from the desk on the [current default image](https://github.com/KirtusJ/Tailorbird-OS/blob/main/docs/Lattice.md). This guide covers the separate, smaller review reader and its original OS baseline.

The observatory used a gauge reading to correct a water level. Which conclusion depends on that correction? Try the supplied [review sheet](review.txt) with [Lattice.txt](Lattice.txt). The program runs inside Tailorbird OS using its own Humboldt tools. It needs no network, model, Python installation or live database.

## In the guest

Copy both files unchanged into one folder. Tailorbird OS 1.0.0 exposes a second FAT disk under `/disks`. Keep the original on the host. In a terminal in the folder, try these commands. An equals sign passes literal text.

```text
run Lattice.txt review.txt =list
run Lattice.txt review.txt =issues
run Lattice.txt review.txt =show =cal@1
run Lattice.txt review.txt =trace =paper@1
run Lattice.txt review.txt =impact =cal@1
run Lattice.txt review.txt =note =cal@1 =Recheck --output note.txt
```

The live sheet flags **cal@1** as unsettled. The gauge correction feeds **level@1** and reaches **paper@1** two steps away. Trace follows exact inputs. Impact goes the other way, within this sheet only. Each revision appears once at its shortest distance. These walks include every citation regardless of forwarding policy. A one-line note can contain up to 1,024 UTF-8 bytes. Copy the returned file back to the desktop.

## On either desktop

From a built checkout use fresh paths. Substitute `python3` for `python` on Linux. To reproduce the included sheet, or compare it with the saved selection, run

```sh
python lattice --db bell.sqlite init --sample observatory
python lattice --db bell.sqlite bird-pack paper review.txt
python lattice --db bell.sqlite bird-pack paper earlier.txt --lock "Third bell"
```

In the saved baseline **cal@1** is aligned. The resolution of a pin depends on which selection you inspect. Both sheets carry the digest of the whole source workspace. The return path checks that digest and the cited revision, then writes a proposed change to a new file.

```sh
python lattice --db bell.sqlite bird-note note.txt recheck "Review the gauge" changes.json
```

Inspect `changes.json`. If the ID, title, body and exact pin are right, commit the draft.

```sh
python lattice --db bell.sqlite apply changes.json
python lattice --db bell.sqlite show recheck
```

This creates one Active record citing **cal@1**. It leaves the original revision and its unsettled status intact. If the source changed, export a new sheet and repeat the review. The host chooses the ID and title. A note supplies no executable operations.

## What crosses the boundary

[The exporter](../../core/bird.py) writes UTF-8 with LF line endings. A `LATTICE/1` header, workspace digest and row count precede the output and its exact transitive inputs. Each row has an ID and version, selection status, role, JSON-quoted title and body, then a link count and zero-based target indexes, one field per line. The sheet limit is 2 MiB. Prefer small reviews. Output and memory budgets also depend on the guest.

A `LATTICE-NOTE/1` return has three further lines containing digest, revision key and text. Treat the channel as trusted. The digest detects a stale workspace. It authenticates neither the author nor the sheet, and a revision may exist outside the sheet. Inspect the actual content and protect private records. This is a review client. The full editor, storage, MCP and conflict checks run on Linux or Windows.

## Repeat the guest test

Build Lattice first. Use a clean checkout of [Tailorbird OS 1.0.0](https://github.com/KirtusJ/Tailorbird-OS/tree/de30a906f7a8c10b287fd8694709ee9cd7250bb7), Git, QEMU x86-64 on PATH, matching x86 UEFI code and variable flash images, and an existing scratch directory. For example, with the firmware files beside the two checkouts, run from the Lattice root.

```sh
python ports/tailorbird/guest.py --source ../Tailorbird-OS --code ../edk2-x86_64-code.fd --vars ../edk2-i386-vars.fd --scratch ..
```

Add `--qemu` and the full executable path if needed. Use standard Python with assertions enabled. The [runner](guest.py) builds a private Q35 boot image without network hardware or a model configuration. [GuestTest.txt](GuestTest.txt) replaces the test console. It reads the actual sheet and reader from guest storage, invokes the guest compiler and translator, and runs eight cases through the receiver. The host compares every result and exit code with desktop Humboldt, drafts the captured note and applies it to a disposable workspace. This exercises the program directly. It does not automate typing in the terminal or physical disk transfer.
