# Evaluation and case study

All values here come from synthetic runs. See the [forecast, optimizer and simulation report](results.json) and [GRU report](sequence.json) for raw numbers, dates, seeds, timing, group slices and paired distributions. Regenerate with the README commands. The browser demo is smaller.

## Forecast benchmark

The input contained 84,256 sales and matching availability rows across 160 product-location pairs, 123 open order lines and 160 stock counts. The forecast cutoff was 30 June 2026. The three held-out 28-day windows yielded 12,953 observed sales cells. Lower point errors are better.

| Model | MAE in units | WAPE |
|---|---:|---:|
| Last | 8.813 | 67.45% |
| Seasonal | 7.460 | 57.09% |
| Mean 7 | 5.451 | 41.71% |
| Mean 28 | 5.353 | 40.96% |
| Squared-loss boosting | 5.240 | 40.10% |
| GRU, offline | 5.181 | 39.65% |
| Median boosting | 5.117 | 39.16% |

Development MAE selected median boosting. The 976-parameter sequence model selected a 56-day input. It had lower positive bias (2.47% versus 7.49%) but higher absolute error. The selected modelâ€™s 80% residual interval covered 78.48% of eligible daily observations with mean width 15.69 units. Coverage was 75.95% over lead time and 81.29% over protection periods. Direct sorted quantiles covered 82.52% with width 17.62. Four recent launches lacked sufficient history. These scores measure observed sales under generated stock constraints. They cannot establish latent demand accuracy or transfer to other businesses.

## Draft order example

On 1 July the 90% service plan used â‚¹18,000 of â‚¹18,000 and 518 of 800 volume units. HiGHS reported a zero gap on the restricted grid. Independent checks accepted the output. S002/South had 26 physical units and one reserved unit. The four-day empirical target of 50 less position of 25 required 25 units. A 12-unit case and minimum of 24 raised the rounded request to 36. The cost objective suggested 24 at â‚¹21 each. A shortfall before arrival remained possible.

## Simulated cost comparison

For the first positive line S002/South, seed 701, each mean is over 200 common paths. Values are simulated rupees over 28 days. Holding was â‚¹0.25 per unit-day, shortage penalty â‚¹15 per unit and order fee â‚¹5. The report repeats these stresses with seed 902.

| Sales multiplier and added delay | Fixed cover | Seasonal | Selected | Seasonal + cost | Selected + cost |
|---|---:|---:|---:|---:|---:|
| 1.0, none | 238.00 | 503.21 | 227.43 | 628.62 | 232.00 |
| 1.2, 0â€“2 days | 1,000.10 | 1,313.60 | 944.80 | 1,616.06 | 1,156.41 |
| 0.8, 0â€“1 day | 245.85 | 303.15 | 240.94 | 411.10 | 237.73 |

The cost-aware policy trades inventory against shortages over a short window. That can worsen longer-run cost under delays. Selected service achieved 98.40% mean path fill in the base case versus 97.96% for its cost-aware variant. The test paths are drawn from the selected modelâ€™s residual distribution, which can favor the selected policy. This is a sensitivity exercise for one product, not an independent demand trial.

## Verification scope

Local Python checks cover date leakage, zeros and censoring, seasonal indexing, interval abstention, correlated sums, GRU gradients, import mapping, idempotency, private session separation, repeated review conflicts, purge, job restart, lot expiry, evidence abstention and paired replay. The numerical example yields position 90, target 130, raw 40, rounded 42 and feasible 36 under â‚¹1,800. Tiny integer allocations are checked against enumeration. The Chromium smoke test imports stationery, inspects evidence, compares policies, rejects an invalid quantity, reviews, downloads, checks mobile width and purges a fresh browser workspace.

The [local load check](load.json) used disposable SQLite storage, a single in-process TestClient, 20 warm reads per size and synthetic imports. With 1,073, 10,794 and 105,828 sales rows, warm response p95 was 13.7, 43.7 and 336.9 ms respectively. At the largest size, preview plus commit took 4.37 seconds and queue submission through first ready response took 15.62 seconds. This excludes browser rendering and real network traffic.

No interviews, moderator sessions, real pilot, real sales benchmark, production load qualification or independent security review were conducted. A future consented study should compare matched spreadsheet and app tasks, counterbalance order, record completion time, invalid decisions and understanding of uncertainty, then run shadow purchasing before considering real use.
