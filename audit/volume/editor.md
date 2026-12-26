# Editor corrections · 26 December 2026

Relayed assignment within the [volume review](charter.md). Scope covers findings 1–3 in the author's latest audit. The builder wrote these checks. No blinding or independent human validation is claimed.

## Control and challenges

At abe0b79 I replayed the original three browser witnesses against temporary local workspaces. A two-part instruction became two separate instructions on append. The editor accepted more typing while the request was paused, closed on reply, and reopened with just the submitted text. Comparing Spring v2 to Summer v3 while viewing Winter v1 showed Winter, even though the correct versions opened. A further control changed Protocol to Protocool and silently lost the two rules in the next revision.

The [HTML standard on textarea](https://html.spec.whatwg.org/multipage/form-elements.html#the-textarea-element) explains LF normalization. [Disabled controls](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#enabling-and-disabling-form-controls:-the-disabled-attribute) impose user interaction limits. Capture values before disabling the controls. Check actual browser behavior and the saved data separately.

## Examination and repair

| Criterion | Correction at 437069d | Observation |
| --- | --- | --- |
| A changed list preserves untouched rules | One field per instruction. Keep original strings for unchanged fields even after moving a row. Lists above 100 entries use a JSON array. Require confirmation to drop rules while changing kind. | Checked mixed CR/LF, whitespace, removal, insertion, larger lists, new records, mistyped kind, old snapshots and CLI packet verification. |
| A pending save cannot discard later typing | Freeze enabled controls immediately after capture. Dismiss stays available. Re-enable only the captured controls after settling. | Held a real apply request. Checked keyboard submission, disabled fields, save success, conflict and failed validation followed by retry. |
| A comparison cannot borrow another revision's title | Show stable IDs and versions. Exact titles remain in pair selectors. | Checked three successive names, additions, rollback and equality with the CLI diff. |

## Result and remaining work

SUPPORTED_IN_SCOPE on the targeted browser observations. Playwright 1.62.0 with Chromium 158.0.8127.0 passed all nine tests in [revision_editor.py](../../test/revision_editor.py) on the working tree and on an isolated abe0b79 build with the repair files and editor CSS imported. The original eight-case draft caught five assertion failures and two missing-interface errors on the old code. The retry control already passed. All 31 existing browser tests passed on the first repair draft before adding the kind-conversion guard. Rerun both suites on the integrated candidate. CSS routing and application-level integration belong to the director. Tests use the existing browser harness and synthetic data. A conflict preserves the open draft for manual recovery without merging the peer edit. Past lost text is not reconstructed.

```sh
make all
python3 -B test/revision_editor.py -v
python3 -B test/browser.py -v
```
