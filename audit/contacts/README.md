# Nine caption contacts in the 5,000-record star

[Chromium replay](rc3.json) · The initial view showed 40 records, 39 wires and 40 captions. **Nine unrelated caption contacts remain.** Eight different wires touch five caption boxes. Every affected wire runs from the listed source at v1 to `n00000` at v1. The caption belongs to a different record.

| Source ID | Unrelated caption ID | Reverse page at the center |
| --- | --- | --- |
| n00001 | n00005 | 1 |
| n00010 | n00011 | 1 |
| n00010 | n00012 | 1 |
| n00022 | n00028 | 1 |
| n00023 | n00028 | 1 |
| n00029 | n00028 | 2 |
| n00031 | n00036 | 2 |
| n00032 | n00036 | 2 |
| n00038 | n00036 | 2 |

**All nine inspector round trips completed.** The [probe](probe.py) clicked the source vertex at its center, followed **Inputs** to Station 00000 and used **Uses this revision** to return to the exact source. Four cases required **Next** to reach rows 26–50 of 4,999. At each stop it checked the heading, inspector record ID and version, and selected graph ID. It checked both relation buttons by name, text, direction, ID and version. On return, **Payload** matched the entire source revision, including its sole `cites-0` pin to `n00000` v1 with propagation off. It followed **Inputs** once more to restore the center. The five unrelated caption records passed the same round trip as separate controls.

The script knows the starting IDs, uses exact vertex coordinates and can scroll a named control into view. No person was asked to identify an endpoint, read a crowded caption, find the inspector or complete the task unaided. The result establishes a working alternative for known records in this view. It leaves visual ambiguity and human success rates unresolved. All records here have one revision.

## Replay

From a Linux checkout with the normal build dependencies, Python and Playwright, use a disposable environment. The inherited browser flags disable Chromium's sandbox. Use only the generated fixture on the temporary loopback server.

```sh
make all
python3 -B audit/contacts/probe.py --chromium /path/to/chromium
```

Omit `--chromium` for Playwright's installed Chromium. Use `--project /path/to/built/tree` to run the probe from outside the tree. This run used Python 3.12.16, Playwright 1.62.0 and headless Chromium 158.0.8127.0 on Linux x86-64. One session used the star defaults of 1440 × 900, dark theme, reduced motion and a 40-record limit.

The script depends on [mesh replay](../mesh/replay.py), its imports and [geometry.js](../mesh/geometry.js). It recreates the same star and runs the original checks. An in-memory extension to the geometry return value identifies each unrelated wire and caption using the original path samples and inclusive text bounds. The probe compares all original fields before and after extension. Coordinates are CSS pixels from the viewport's upper left. Each `box` gives left, top, right and bottom. Samples are at most three world pixels apart, so narrow contacts can be missed. A box contact can also lie between letterforms.

The JSON lists the observed contacts, per-case routes, failures and selected input hashes. Exit zero requires the recorded contact set and successful checks. An intentional layout improvement that changes that set will trigger review. A clean failure list does not certify visual clearance.
