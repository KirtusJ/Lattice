# Strata · Does the quartz arch label still hold?

Open **Examples → Strata** and select **Quartz arch exhibit**. The plaque reads “4.4 m above Crown Rim.” Three points matter. The plaque has its own location, the floor is **Crown Rim**, and the top of the opening is **Quartz crown**. Compare their depths in **Survey draft** and **Depth correction**. Use the inspector to read exact values. In Field, use **Locate** for a closer look and **Fit** to return to the whole cave.

This is a fictional museum survey for testing. [Taylor’s table](../../taylor/strata.csv) supplies twelve control points in four chambers on three levels. The [generator](../../core/strata.py) adds the traverses, explanatory labels, revision history and illustrative timestamps. Each shift adds four traverses of 24 marks. Marks 1–10 follow the main traverse. Two provisional spurs branch from marks 4 and 7. A cross section references the corresponding mark on the previous traverse. The links express measurement dependencies, with no claim about passable routes.

## Read the axes

The position component on each revision stores a point in the fixed cube. The 12 stations have a featured flag to keep them visible outside spatial groups. Other marks can be grouped on screen. The facts store integer centimetres. This example's inverse map gives metres.

| Axis | Recover from the normalized value | Direction |
| --- | --- | --- |
| X | 80 × X | East |
| Y | 80 × Y | South |
| Z | 45 × Z + 45 | Depth below the datum |

A given distance in depth occupies more of the cube than the same distance east. Use the conversion before measuring. At Crown Rim the floor and crown share X = −0.65 and Y = −0.4875. In 2D the two centers coincide at every zoom. Search for `cu` and `arch-tip`, or follow the two plaque inputs to inspect them individually. Grouping, label choices and sampled lines can hide details in a crowded view.

## Reconstruct the discrepancy

* In **Survey draft**, the floor lies 15 m below the datum. The crown is 10.6 m below it. The label agrees with the difference of 4.4 m.
* In **Depth correction**, adding the 40 cm offset to 11 m gives 11.4 m. The revised clearance is **3.6 m**. The plaque still cites `arch-tip` v1 and carries the sole direct warning. The selected crown is v2. Updating that citation alone leaves the printed height wrong.
* **World** uses the current measurement even at shift 1. **Revisions** shows the original crown through step 2,318 and its correction at 2,319. Only the saved baselines also preserve the selections at those two captures.

| World shift | Records | Visible links | Direct warnings | Milestone |
| ---: | ---: | ---: | ---: | --- |
| 1 | 109 | 117 | 0 | First four traverses |
| 8 | 782 | 1,463 | 1 | Plaque appears as the rim survey closes |
| 16 | 1,550 | 2,903 | 1 | Gallery complete |
| 24 | 2,318 | 4,343 | 1 | All three levels present |

## Reproduce from a built checkout

Use a fresh database path. The CLI packet for the plaque preserves the two cited v1 revisions. The selected v2 measurement can be inspected separately.

```sh
export LATTICE_DB="$PWD/cave.sqlite"
./lattice init --sample strata
./lattice --pretty diff "Survey draft" --after "Depth correction"
./lattice --pretty compare arch-tip 1
./lattice packet arch-card | ./lattice check-packet - --against
./lattice export | sha256sum
unset LATTICE_DB
python3 -B -m unittest test.test_strata -v
```

The [five tests](../../test/test_strata.py) at local generator commit `4b31f4e` passed. Fresh CLI SQLite and JSON exports each contained 1,542,688 bytes with SHA-256 `c64ade6becf1a19ba077fe2912624e9fd1f56751ceb0b045981a0cabe7748820`. They checked the 12 table rows, 2,319 distinct revision positions and inverse transforms, 2,304 mark predecessors, 2,016 cross sections, exact membership and exposure across all 24 shifts, two outside ticks, both locks, source-backed packet checks and a mechanical pin repair.

## Adverse controls

On a disposable build of local commit `6f97e50` the fixture author varied one field per copy before supplying it to the corresponding test. Each altered document passed generic workspace validation. All four violated specific expectations about this fixture.

| Alteration | Check that caught it |
| --- | --- |
| Negate normalized Y on `lm-b-11` | Inverse transform yielded +4,340 cm instead of −4,340 cm |
| Change that spur’s predecessor to `lm-b-5` | The expected fork was `lm-b-4` |
| Delay its start one shift | The first active set missed a mark |
| Move the draft selection for `arch-tip` to v2 | The expected baseline difference vanished |

## Browser replay

The same build ran under Playwright 1.62.0 on Linux with Chromium 158.0.8127.0 and SQLite, then Firefox 153.0 and JSON. Both opened on the plaque at tick 8, showed the expected counts through 30 seeks, restored the original normalized crown position on returning to the first baseline and preserved the export byte for byte. The probe below uses the existing [stream harness](../../test/stream.py). Choose the installed engine through `LATTICE_ENGINE` and the corresponding store through `TIME_STORE`. These are scripted checks on a constructed example. They leave task speed, depth perception and human interpretation unresolved.

```sh
PYTHONPATH=test python3 -B - <<'PY'
import unittest
from stream import Stream
from playwright.sync_api import expect

class Traverse(Stream):
    def test_profile(self):
        self.begin('strata')
        expect(self.find('#frameName')).to_have_text('World tick 8')
        expect(self.find('#reelList')).to_have_value('arch-card')
        steps = [*range(1, 25), 23, 22, 23, 24, 21, 8]
        for row in self.seek(steps):
            tick = row['tick']
            n = 13 + 96*tick + (tick >= 8)
            m = 21 + 96*tick + 96*(tick - (tick+7)//8) + 2*(tick >= 8)
            self.assertEqual(row['label'], f'{n} records · {m} links')
        state = self.p.evaluate('''() => {
            const s=readback()
            return [s.frames,s.units,s.details,s.pending,s.frame.nodes.filter(n=>n.risk).map(n=>n.id)]
        }''')
        print('Cache / warnings', state, flush=True)
        self.assertLessEqual(state[0], 40)
        self.assertLessEqual(state[1], 24000)
        self.assertLessEqual(state[2], 64)
        self.assertLessEqual(state[3], 2)
        self.assertEqual(state[4], ['arch-card'])
        self.click('[data-axis=lock]')
        expect(self.find('#reelBody')).to_have_attribute('aria-busy','false')
        self.find('#reelList').select_option('arch-tip')
        for i, text in ((0, '10.6 m'), (1, '11.4 m'), (0, '10.6 m')):
            self.find('#frame').evaluate("(s,i)=>{s.value=i;s.dispatchEvent(new Event('input'))}",i)
            expect(self.find('#frameText')).to_contain_text(text)
            print('baseline',i,self.find('#axisLegend').text_content(),flush=True)
        self.click('#leaveTime')
        expect(self.find('#fieldReadout')).to_contain_text('2318 / 2318')
        self.panel('Quartz arch exhibit',1)
        self.click('#locate')
        expect(self.find('#fieldReadout')).not_to_contain_text('2318 / 2318')
        self.click('#scale')
        expect(self.find('#fieldReadout')).to_contain_text('2318 / 2318')
        self.assertEqual(self.raw('export'),self.before)

runner=unittest.TextTestRunner(verbosity=2)
raise SystemExit(not runner.run(unittest.TestSuite([Traverse('test_profile')])).wasSuccessful())
PY
```
