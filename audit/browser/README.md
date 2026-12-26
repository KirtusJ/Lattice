# Browser review · 26 December 2026

**B4.5 passed 20 browser tests on the archived tree.** The first B4 implementation failed 12 of 19. The [relayed commission](../commission.md), [design checks C3–C5](../plan.md) and [exchange contract](../../docs/contract.md) set the scope. The [test runner](../../test/browser.py) drives Chromium against the real loopback service. [Results by method](results.json) include Git tree IDs, observed run times and test digests.

## What failed

| Reproduction | Observed failure | First recheck that passed |
| --- | --- | --- |
| Open Camera → Review pins → Revise with inputs | Gauge lost its checked update. The resulting decision could still cite the old measurement. | B4.1 |
| Inspect Camera v1 after repairing to v2 | Actions included the live canon choice. Separate inspection returned v2 in the trace and copied command. | B4.1 |
| Create a note beginning with a newline, then revise | The first newline vanished. A separate isolated revision left the SVG tooltip and accessible name at v1 after the CLI showed v2. | B4.1 |
| Edit structured data with duplicate keys, overflow or underflow | One input committed the final duplicate value, null and zero. The CLI rejects these malformed inputs. | B4.1 |
| Create the sixth protocol template in Glass Bay | Its proposed ID collided with the existing handoff record. | B4.1 |
| Hold the request for Tide gauge after leaving Camera | Eleven Camera controls stayed active. Clicking Revise opened the gauge editor. | B4.3 |
| Filter Records by Observation, attempt duplicate Camera creation, dismiss and click a row | The sidebar selected Mesh while Records remained on screen. | B4.3 |
| Link Loop v2 to itself at v1, then revise with updated pins | Loop v3 cited v2. Ordinary repair later aligned v4 with v4. | B4.3 |
| At 320 × 568, open a 159-character baseline name. At 568 × 320, inspect a long title. | B4.1 overflowed the stage by 373 CSS pixels in portrait. In landscape the edit button ended at y=374 inside a clipped panel. | B4.3 |
| Delay a Camera packet, then select Tide gauge | The file contained Camera v1 but was named `gauge-v1.packet.json`. | B4.5 |
| Delay the workspace list, then start a new record | The returning dialog discarded the draft. | B4.5 |
| Change only t in a payload containing offset 1.0 | The offset became an integer 1. Numeric equality would have missed this. | B4.5 |

## Checks and scope

The decision test changes Camera to Dune for 103 cm, preserving Catalyst and Camera v1. It checks the full revised snapshot except the generated timestamp. Crew and Shots acquire direct warnings. Repairing just the Shots pin on Field pack leaves Crew outstanding. Other tests cover simultaneous group repair, withdrawing and restoring canon, read-only baselines, a fork, rollback in the opposite direction, and explicit guidance forwarding.

The transfer test compares **every byte** of the workspace exported by browser and CLI, including after import through both SQLite and JSON. The packet comparison accounts for the CLI query's one trailing newline. It rejects a packet as a workspace. A stale form retains its draft while the CLI edit survives. During three delay tests Playwright holds one genuine request and releases it after a second action. It supplies no substitute response.

Eighteen methods and their helpers are byte-identical across B4, B4.1, B4.3 and B4.5. They passed 6/18, 11/18, 16/18 and 18/18 respectively. A failed method stops at its first failed assertion. Separate exploratory observations in the table are outside those counts. B4.4 was checked on the delayed cases and edited fraction only, with one of four passing.

The nineteenth test changed when the dense view changed. Both versions seed 68 mutually linked points plus 17 sample records. The early check saw 44 points and 1,892 directed links after selecting point 67. B4.5 identifies a center-only projection, shows 14 points and 26 directed links, and exposes all 67 inputs over three inspector pages. Both versions check all 85 IDs over two list pages. The B4.5 suite also adds the fraction check.

For the tested browser behaviors in C3–C5, the B4 finding is REFUTED_IN_SCOPE and B4.5 is SUPPORTED_IN_SCOPE. Unexpected writes, dropped content, wrong snapshot identity, mismatched bytes or inaccessible tested controls would defeat that finding. CLI and browser share backend code. Cases used to correct defects are regression evidence. Timing on the shared host describes test executions only. This review covers one Chromium build with synthetic workspaces, keyboard, pointer and emulated touch. Physical devices, other engines, assistive technology, all request orderings and production readiness remain outside the finding. The director decides release.

## Replay

Build a disposable Linux x86-64 checkout. Use Python with Playwright and its Chromium installed, or set `LATTICE_CHROMIUM` to a trusted Chromium executable. Each method gets a temporary folder, browser context and ephemeral loopback port. This headless test environment disables the Chromium sandbox and GPU. Use isolated test data. No credentials, downloads or screenshots belong in the checkout.

```sh
make all
python3 test/browser.py -v
```

To replay just the common 18 methods, copy the current test file into the chosen archived tree, build there, then run the following from its root.

```sh
python3 test/browser.py -v $(sed -n '/^    def test_bounded_mesh_and_list/q; s/^    def \(test_[a-z_]*\)(self):$/Browser.\1/p' test/browser.py)
```

Early harness corrections scoped the warning selector to the inspector so hidden dialog text could not match and released requests before unregistering the route. The recorded comparison runs use the corrected harness. SHA-256 identifies accidental drift only. The component versions and scope are recorded in [components.csv](../components.csv) and the commission. This review used the supplied project materials and observed executions. No external study or publication claim was checked.

### B5.3 · paging in both directions

On the B5.3 archive, 19/20 tests passed. The dense test expected 67 inputs. Its selector collected 142 rows. The inspector had gained a list of users citing a different revision. The first 25 such users were captured three times by an unscoped selector. The renderer now marks each section. A focused recheck separately read all 67 current input citations and all 67 incoming citations to v1 in order, and checked that none cited v2. This amended test is a new criterion and is excluded from the unchanged-test series above.

### B7 · paths and comparison

The local build passed 22/22 browser tests. Additions include following a dependency path one step at a time, stepping backwards and returning to the complete mesh, reverse impact from a gauge through a Camera, and comparing two revisions forked from the same baseline by their editable fields and common ancestor. The copied terminal command now binds to the open database path, including a shell-quoted filename. A version comparison can show editable fields identical even when revisions have different publication times or parents.
