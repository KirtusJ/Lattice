# What travels with a judgment?

On 27 December 2026 UTC we tested whether Review could separate past
judgments from current work while still disclosing a disagreement on a
cited input. The two views deliberately ask different questions.

* **Review** looks at the selected subject. A bound assessment becomes
  historical when its subject has another selected revision and both
  records have canon. A rollback can reverse that classification. Missing
  canon keeps the judgment pending. A broken binding remains an open
  check. The raw pin verdicts and the topology survive these labels.
* **Review handoff** follows the exact versions cited by the output,
  including the output itself. A historical disagreement can matter here.
  The separate `review-context` read matches selected assessments against
  those pairs. A baseline chooses its own assessment versions. As with
  `packet`, explicitly requesting another output revision can reach beyond
  that baseline. Locks preserve selections, not a history cutoff.

The [binding check](../../../core/review.py) inspects every parent on the
selected branch. The [read](../../../core/query.py) joins the matching
judgments to the packet receipt. The receipt covers the packet only.
Two workspaces could agree on the entire packet and still have different
judgments. The separate response has its own digest. Reasons and author
names are untrusted record text. Neither digest authenticates a person.

## Adverse checks

Temporary copies of the two supplied workspaces had different histories.
The following are aggregate observations. The inputs remain private.

| Store | Selected records | Revisions | Baselines | Output packets checked across live and saved selections | Historical judgments in live |
| --- | ---: | ---: | ---: | ---: | ---: |
| JSON | 10 | 10 | 1 | 20 | 0 |
| SQLite | 13 | 22 | 2 | 35 | 2 |

For every selected ID in each view we compared canonical packet bytes
before and after the query change against the incoming implementation.
All 55 matched, including the receipt. All five diagnostics responses
also matched byte for byte. The live SQLite judgments marked
the same revision Reviewed and Disagree. We counted both. Each remained
a direct warning in diagnostics. The JSON workspace contained neither.
The histories provide two test cases, with no inference about how often
the issue arises.

[Replay](replay.py) varies the output pin, the selected subject,
four assessment branches and three independent withdrawals of canon.
Each of 128 cases runs live and again through a lock after a new
judgment and a new subject revision. The expected outcome follows from
the constructed cases, without calling the binding helper. A repaired
assessment stays detached even after a later edit restores the original
pin. A fork from an intact ancestor still counts. In 256 checks we saw
192 returned judgments and 48 historical flags, as expected.

One additional synthetic import used the 25,000-revision ceiling. Its
24,998 judgments all target one superseded version. The default budget
refused the complete read. At 16 MiB the read returned all 24,998.
The resulting 4,813,953 bytes exceed the 2 MiB MCP read limit. Use the
CLI for this case. One local run measured 0.451 s for the small matrix,
0.280 s for the large graph and 0.271 s for the raised-budget read. The
large timings cover in-process queries on an already validated document.
Other build and browser jobs shared this Linux host. These observations
give no latency guarantee.

## Reproduction

From a built checkout with the browser prerequisites installed, run

```sh
make all
PYTHONPATH=. python3 audit/workbench/judgments/replay.py
python3 -m unittest -v test.test_query_ownership test.test_ports test.test_handoff \
  test.test_judgments test.test_workspace test.test_temporal test.test_review_context
python3 test/review_context_browser.py -v
LATTICE_ENGINE=firefox python3 test/review_context_browser.py -v
```

The [focused cases](../../../test/test_review_context.py) also exercise
parallel links, two pinned versions, a self-cycle, reason attribution,
the exact UTF-8 budget and stale selections. All 48 focused and regression
tests passed in 16.139 s. The initial CLI check expected exit 2 on a stale
snapshot. Both stores correctly returned conflict exit 3. We corrected
the test and kept the invalid-input check at exit 2.

The [browser suite](../../../test/review_context_browser.py) passed six
cases on each of Chromium 158 and Firefox 153 with Playwright 1.62.0
(8.547 s and 14.645 s). During integration one run encountered a missing
board stylesheet and another still showed isolated records among open
checks. Both ran again after the UI changes. The baseline path uses
Payload because editing controls disappear there. The final checks cover
queue switching, group repair exclusions, mixed structural and drift
warnings, a detached judgment, escaped reasons, an over-budget warning
and the absence of a local judgment lookup on packet import.

These are local automated checks. Whether readers understand a
historical disagreement on a still-cited input needs human observation.
