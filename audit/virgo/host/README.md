# Workspace history byte budget

Alpha.5 (`66209d1`) rejected an oversized batch only after building and
validating its entire draft. Each revision can share the previous body
in Python, but the canonical document repeats its bytes.

[`apply`](../../../core/workspace.py) now counts the two append-only arrays
at the first append, one entry at a time. Each subsequent append adds
the canonical UTF-8 length of the new entry and its comma when needed.
The arrays alone give a lower bound on the final size. A rename, selection
or canon decision can still reduce other fields. The final whole-document
validator retains the 16 MiB limit and the receipt uses the existing encoder.
Non-encodable Python values remain subject to the usual validation faults.
If the two arrays alone exceed the limit, the size fault can precede errors
that would have surfaced later in the rejected batch.

## Local checks

The [tests](../../../test/test_history_budget.py) set small byte budgets
in memory. A fixed clock counts entries attempted, including the one that
crosses the budget. All three stopping checks failed on the original
`workspace.py`. All six tests pass with the change.

| Batch | Alpha.5 calls | Revised calls |
| --- | ---: | ---: |
| Edits inheriting a body | 12 | 3 |
| Locks capturing unsettled status | 6 | 3 |
| Members of one reconciliation | 3 | 2 |

For all 11 prefixes of a batch covering every operation, canonical results
matched the control at the exact document size, one byte above and one
byte below. The test retains the digest of those 33 documents with receipts
or faults. A separate batch temporarily reached 4,747 bytes and finished
at its allowed 4,279 bytes. Tests also cover malformed values and unchanged
inputs after rejection.

The [allocation check](measure.py) uses a 1,024-byte body, 12 title edits
and a 4,096-byte test limit. On CPython 3.12.16, median peak traced Python
allocations during `apply` fell from 70,974 to 13,941 bytes. Each version
ran once before seven measured runs. These numbers exclude fixture creation
and do not measure process memory or predict savings on other batches.
Successful appends incur an extra encoding pass over history. Metadata-only
batches skip that pass.

Run at the repository root. For the control use the same two files with
alpha.5's `core/workspace.py`.

```sh
python3 -B -m unittest test.test_history_budget -v
python3 -B -m audit.virgo.host.measure
```
