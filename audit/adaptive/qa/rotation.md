# Turning a fixed cube

**Finding.** At 25,000 points, grouping reduces the typical synchronous cost of turning the entire field on this host. Gains are not uniform at close range. Turning grouping off can cost more than the older release. Even the fast cases show late callbacks. An overview count is not a frame rate.

The [driver](../bench.py) exercises a local JSON workspace with Chromium 158.0.8127.0, reduced motion, a 1,480 × 950 viewport and GPU disabled. At each scale, 37 successive keyboard turns are bracketed by animation callbacks. We omit five warmups. Each cell is the median of 32 observations in milliseconds. **Turn** ends when the key handler returns. **Interval** measures the time between animation callback timestamps. It includes scheduling and display cadence. Neither observes when a monitor showed a picture. Boot is navigation until the boot overlay hides, in seconds. Construction of the fixture is excluded.

Each round runs the control, then the candidate with Automatic before Off, then the candidate with Off before Automatic, then the control. For each launch the opening must be intact after reset, the file must be byte-identical and browser errors must be absent. The driver was identical on both trees. [Collected runs](rotation.jsonl) include the median, empirical 95th percentile (31st sorted observation) and maximum, start/end readouts, zoom, API decoded sizes, ordering and times. The driver records summary statistics and does not retain each keyboard event.

Three synthetic workloads use 1,024 records with 4,096 links, 25,000 with 75,000 links and 1,000 with 200,000 links. Auto on the two smaller fixtures leaves points separate. The candidate starts with 1,029 groups and 398 singles on the 25,000-record view. The control has different camera framing, e.g. 2,111 versus 1,826 in-view centers on the large close view. For the effect of grouping, compare Automatic and Off on the same build and same framing. Other application changes and host load confound the cross-version comparison. Repeated observations are correlated.

## A21 and alpha.2

Other browser suites were running concurrently. A21 precedes the stale-coordinate and canvas retirement fixes.

| Order | Build | Setting | Records | Boot s | Turn at fit | Interval at fit | Turn at 931% | Interval at 931% |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | alpha.2 | original | 1024 | 0.66 | 9.85 | 33.3 | 1.85 | 16.7 |
| 1 | alpha.2 | original | 25000 | 6.99 | 24.35 | 83.45 | 10.4 | 33.4 |
| 1 | alpha.2 | original | 1000 | 6.46 | 4.1 | 33.4 | 2.5 | 41.65 |
| 2 | A21 | auto | 1024 | 0.84 | 3.25 | 16.7 | 2.4 | 16.7 |
| 2 | A21 | off | 1024 | 0.58 | 3.65 | 16.7 | 2.4 | 16.7 |
| 2 | A21 | auto | 25000 | 6.61 | 12.7 | 33.4 | 12.15 | 33.3 |
| 2 | A21 | off | 25000 | 8.69 | 50.8 | 116.6 | 15.25 | 50.0 |
| 2 | A21 | auto | 1000 | 6.47 | 3.55 | 50.0 | 2.5 | 16.7 |
| 2 | A21 | off | 1000 | 6.06 | 3.45 | 33.3 | 2.8 | 16.7 |
| 3 | A21 | off | 1024 | 0.53 | 3.65 | 16.7 | 2.2 | 16.7 |
| 3 | A21 | auto | 1024 | 0.57 | 4.15 | 16.7 | 2.1 | 16.7 |
| 3 | A21 | off | 25000 | 4.7 | 39.7 | 83.3 | 7.95 | 16.7 |
| 3 | A21 | auto | 25000 | 4.73 | 14.05 | 49.9 | 10.2 | 16.7 |
| 3 | A21 | off | 1000 | 5.29 | 3.2 | 33.3 | 2.45 | 16.7 |
| 3 | A21 | auto | 1000 | 5.26 | 3.1 | 33.3 | 2.6 | 16.7 |
| 4 | alpha.2 | original | 1024 | 0.41 | 6.6 | 16.7 | 1.9 | 16.7 |
| 4 | alpha.2 | original | 25000 | 4.06 | 21.9 | 66.7 | 7.9 | 16.7 |
| 4 | alpha.2 | original | 1000 | 4.69 | 2.7 | 16.7 | 2.4 | 33.3 |

The A21 whole-field comparison showed 12.70 and 14.05 ms with Auto, versus 50.80 and 39.70 ms with Off. At close range the second pair reversed, 10.20 versus 7.95 ms. At the 200,000-link ceiling one A21 Automatic overview had a 50.0 ms median interval compared with 33.3 ms with Off. The initial state response at this ceiling fell from 22,394,405 to 2,550,480 decoded bytes in these runs. This does not measure native loading time or the browser's retained memory.

To repeat, use the same driver in each built checkout. Run `python3 -B audit/adaptive/bench.py auto` on alpha.2, then `auto off` and `off auto` on the candidate, then `auto` on alpha.2. Repeat on actual target hardware and include task success, memory growth, cold starts and display latency before setting production thresholds.
