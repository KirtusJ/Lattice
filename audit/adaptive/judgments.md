# Review warnings in Explore time

A review can lose its binding even when the pin returns to the original subject. In the [synthetic swatch history](../../test/time_judgments.json) the full inspector warned on the changed pin (v2), restored pin (v3) and incomplete review tag (v5). The time inspector omitted all three warnings. The [regression](../../test/test_time_judgments.py) at `ec24f26` records the discrepancy.

At `c373301` the detail request checks the displayed revision with the same [ancestry rule](../../core/review.py) as the full inspector. The original (v1) and a fork from it (v4) show no binding warning. An absent warning confers no approval. The time inspector never imports current judgments onto a historical subject. Checks run on demand and may traverse the full parent chain of a tagged review. They add no work to slice construction.

The JSON regression and [SQLite browser check](../../test/time_judgments_browser.py) passed. Chromium 158 and Firefox 153 covered a world tick with an absent subject, revision playback, two baselines and reopening v3 in the full inspector. Exports remained byte-identical. These tests check presentation against the existing rule. Both inspectors share its implementation.

```sh
make all
python3 -B -m unittest test.test_time_judgments test.test_judgments test.test_temporal
python3 -B test/time_judgments_browser.py -v
LATTICE_ENGINE=firefox python3 -B test/time_judgments_browser.py -v
```
