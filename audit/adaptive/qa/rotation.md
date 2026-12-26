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

## A23 and alpha.2

The scheduled browser suites had finished. This remains a shared virtual host.

| Order | Build | Setting | Records | Boot s | Turn at fit | Interval at fit | Turn at 931% | Interval at 931% |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | alpha.2 | original | 1024 | 0.52 | 4.5 | 16.7 | 1.6 | 16.7 |
| 1 | alpha.2 | original | 25000 | 4.92 | 24.25 | 66.7 | 10.85 | 16.7 |
| 1 | alpha.2 | original | 1000 | 4.06 | 2.9 | 16.7 | 2.1 | 16.7 |
| 2 | A23 | auto | 1024 | 0.38 | 2.55 | 16.7 | 1.95 | 16.7 |
| 2 | A23 | off | 1024 | 0.32 | 2.3 | 16.7 | 1.7 | 16.7 |
| 2 | A23 | auto | 25000 | 3.57 | 8.3 | 16.7 | 8.3 | 16.7 |
| 2 | A23 | off | 25000 | 4.17 | 31.5 | 83.3 | 7.45 | 16.7 |
| 2 | A23 | auto | 1000 | 4.58 | 3.35 | 33.3 | 2.9 | 16.7 |
| 2 | A23 | off | 1000 | 5.99 | 5.05 | 33.3 | 2.6 | 16.7 |
| 3 | A23 | off | 1024 | 1.01 | 2.55 | 16.7 | 2.1 | 16.7 |
| 3 | A23 | auto | 1024 | 0.35 | 3.9 | 16.7 | 2.0 | 16.7 |
| 3 | A23 | off | 25000 | 4.74 | 21.2 | 58.35 | 6.4 | 16.7 |
| 3 | A23 | auto | 25000 | 4.14 | 7.35 | 16.7 | 8.35 | 16.7 |
| 3 | A23 | off | 1000 | 4.13 | 2.95 | 16.7 | 2.95 | 16.7 |
| 3 | A23 | auto | 1000 | 3.49 | 2.55 | 16.7 | 2.1 | 16.7 |
| 4 | alpha.2 | original | 1024 | 0.99 | 4.25 | 16.7 | 1.7 | 16.7 |
| 4 | alpha.2 | original | 25000 | 3.6 | 19.25 | 50.05 | 8.95 | 16.7 |
| 4 | alpha.2 | original | 1000 | 4.04 | 3.1 | 16.7 | 2.4 | 16.8 |

The A21 whole-field comparison showed 12.70 and 14.05 ms with Auto, versus 50.80 and 39.70 ms with Off. At close range the second pair reversed, 10.20 versus 7.95 ms. At the 200,000-link ceiling one A21 Automatic overview had a 50.0 ms median interval compared with 33.3 ms with Off. The initial state response at this ceiling fell from 22,394,405 to 2,550,480 decoded bytes in these runs. This does not measure native loading time or the browser's retained memory.

To repeat, use the same driver in each built checkout. Run `python3 -B audit/adaptive/bench.py auto` on alpha.2, then `auto off` and `off auto` on the candidate, then `auto` on alpha.2. Repeat on actual target hardware and include task success, memory growth, cold starts and display latency before setting production thresholds.

## How to interpret the A23 timings

At fit with 25,000 centers, A23 Automatic used 8.30 and 7.35 ms of median synchronous turn work, compared with 31.50 and 21.20 ms for Off. In the same order, median callback intervals were 16.7 and 16.7 ms with Automatic, 83.3 and 58.35 ms with Off. The two Automatic 95th-percentile intervals were **66.7 and 83.3 ms**, and one gap measured 316.7 ms. These observations do not support a sustained 60 Hz claim.

At 931%, median synchronous work was **higher** with Automatic in both A23 pairs, 8.30 versus 7.45 ms and 8.35 versus 6.40 ms. At this magnification only a few groups remain and their planning still costs time. All four close-view median callback intervals were 16.7 ms. No controlled user trial has shown whether that additional work affects investigation speed.

Keep Automatic for the dense opening and preserve the individual-points setting. Measure end-to-end interactions and tail costs before using this on critical work. Neither a promise of universally smooth zoom nor a recommendation to use grouping at all sizes follows.
