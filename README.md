# Cross-sectional ML on 30 cryptocurrencies (1-minute Binance data)

## Question
Do simple 1-hour features rank 30 cryptocurrencies' next-hour relative returns, and can that ranking be traded after costs?

## Summary
- A ridge model on cross-sectionally ranked features gives a statistically significant, stable out-of-sample ranking signal (test rank IC 0.030, 95% CI [0.020, 0.038], permutation p <= 0.001, positive in all three test months).
- The model is not distinguishable from a simple 1-hour reversal rule (difference CI [-0.007, 0.012]); gradient boosting did no better (validation IC 0.031 vs 0.044 for ridge).
- The signal is not tradable: the long/short portfolio's gross edge is +0.45 bps/hour (95% CI [-1.61, +2.02], not distinguishable from zero; computed after the test result was known, with no settings changed) against 1.91 units of hourly turnover, so the break-even fee is 0.24 bps per unit traded, far below realistic costs.

## Data and cleaning
- 30 Binance spot USDT pairs, 1-minute bars, Dec 2025 to Nov 2026 (about 15.8M rows), from Binance's public monthly files (data.binance.vision).
- Universe rules: larger 24h quote volume first; at most 5% zero-volume minutes; 12 full months of history; stablecoins, wrapped tokens, and tokenized stocks excluded.
- Quality checks on every coin: duplicates, missing minutes, zero-volume bars, non-positive prices, high < low, extreme one-minute jumps (see outputs/data_quality_report_final.csv; first-pass report in outputs/data_quality_report_initial.csv).

## Method
- Hourly bars from minute data; features: returns over 1/4/24/72 hours, volatility ratio (from minute returns), volume ratio, distance from moving average, drawdown from trailing high.
- Features ranked across the 30 coins within each hour; label is the next-hour return (entry at the next bar's open) minus that hour's cross-sectional mean.
- Chronological split with a 24-hour gap between blocks (UTC):
  - Train: 2025-12-08 00:00 to 2026-05-30 23:00
  - Validation: 2026-06-01 00:00 to 2026-08-30 23:00
  - Test: 2026-09-01 00:00 to 2026-11-29 23:00
  - The frozen specification was evaluated on the test block once. Afterward, two post-hoc additions reused the same test block without changing the specification: a bootstrap interval on the portfolio's gross return, and a robustness re-run with a training-only universe (see Limitations).
- Ridge (alpha = 1e7, chosen on validation, then refit on train + validation for the one-time test evaluation); LightGBM and simple rules as comparisons. 17 model/setting variants were tried before the test (counted in LOG.md).

## Validation
- Future-perturbation leakage test: all minute bars after a chosen time were scaled by 1.5 and the whole pipeline rebuilt; features before that time did not change. The first version of this test passed vacuously, because the hourly function ignored the altered data it was given. It was caught when the label check returned "unchanged" (it should change, since it looks forward) and a positive-control assertion failed; the assistant pointed to the leftover line that re-read the file, and I fixed it and re-ran the tests.
- Uncertainty: 48-hour block bootstrap for IC intervals; permutation test (within-hour shuffles) for significance.

## Results (test block, 2026-09-01 to 2026-11-29)
| Score | Rank IC | 95% CI |
|---|---|---|
| Ridge | 0.0298 | [0.0197, 0.0383] |
| 1h reversal (-ret_1h) | 0.0271 | [0.0147, 0.0398] |
| 24h momentum | -0.0236 | [-0.0357, -0.0121] |
| Random (20 seeds) | -0.0002 (sd 0.0035) | |

Long/short portfolio (top 5 vs bottom 5, hourly rebalance): gross +0.45 bps/hour, turnover 1.91 per hour, BTC beta -0.06.

| Fee per unit traded | Net bps/hour |
|---|---|
| 0 | +0.45 |
| 2 | -3.37 |
| 5 | -9.10 |
| 10 | -18.66 |
| 20 | -37.76 |

Rank IC fell from 0.044 (validation) to 0.030 (test), consistent with some selection optimism plus a different period.

Training-only universe check: rank IC 0.0277, permutation p = 0.001; portfolio gross +0.19 bps/hour (95% CI [−1.97, +1.71]).

### Exploratory follow-up: no-trade band (validation block only; test block untouched)
A no-trade band keeps a position until its coin ranks more than `band` places beyond the entry cutoff, which reduces turnover. On a grid of k (coins per side) and band (36 cells, run at a 10 bps fee; outputs/band_grid_validation.csv and the heatmaps in outputs/)::
- Turnover falls steadily with band (for example, k=5: 1.49 per hour at band 0, 0.65 at band 10).
- Gross return is negative for very narrow books (k=1 to 3) and about +0.7 to +1.1 bps/hour for k=7 to 15, but the differences between cells are within noise (k=5, band 3 minus band 0: +0.16 bps/hour, 95% CI [-0.66, +0.99]; k=9, band 0: 1.06, CI [-0.65, +2.66]).
- The best break-even fee on the grid is about 1.1 bps per unit traded, roughly 20 times below the assumed 20 bps all-in cost.
These are exploratory: 67 variants in total, all on the validation block, and no cell was selected. The test result was computed once, with the specification frozen on December 13 (k=5, hourly hold). This grid was run afterward, on December 17, on the validation block only; it did not change the specification. A later robustness run with a training-only universe reused the test block with the same specification (see Limitations).

## Limitations
- Survivorship and selection bias: the 30-coin universe was originally screened using full-year liquidity and same-day volume rankings (look-ahead in universe selection). As a robustness check, the universe was re-selected using training-period data only, from the 60 coins I had downloaded: 29 of 30 coins were unchanged, and the test rank IC was 0.0277 versus 0.0298 (paired difference -0.002, 95% CI [-0.0055, +0.0012]). This is not a new out-of-sample test, since the test block had already been seen, and delisted coins are absent from the data, so survivorship bias remains.
- One year of data; the test block is three months.
- Fees are assumed (20 bps all-in is used as the realistic case); execution is modeled as a flat fee, with no slippage, market impact, or funding costs. Spot coins cannot be shorted, so a real implementation would need perpetual futures.
- The ranking signal is statistically significant, but the portfolio's gross return is not distinguishable from zero because hourly returns are noisy and fat-tailed.

## Use of AI tools
An AI assistant (Claude) helped with project structure, code scaffolding, the initial feature set, and review of my results. I chose the universe rules, split dates, model settings, and the frozen test specification, ran and checked every step, and recorded what the assistant generated and how I verified it in LOG.md. A bug in one of my own tests (see Validation) was exposed by a failed control check; the assistant identified the leftover line when I pasted the function, and I fixed and re-ran it.

## Reproduce
1. Create an environment:

        python -m venv .venv
        .venv\Scripts\activate        (Windows)  |  source .venv/bin/activate  (Mac/Linux)
        pip install -r requirements.txt

2. Set the universe and split dates in src/config.py (the final universe is saved in outputs/universe.json).

3. Download and clean the data (writes data/raw and data/clean; large, not in the repository). From the project root, in a Python session or notebook cell:

        import json
        from src.config import root
        from src.data_loader import build_symbol
        for s in json.load(open(root / "outputs" / "universe.json"))["symbols"]:
            build_symbol(s)

4. Run the notebooks in order:
   - notebooks/01_data_check.ipynb: quality report and sanity plots
   - notebooks/02_features.ipynb: builds the hourly feature panel (build_panel) and runs the leakage test
   - notebooks/03_baselines.ipynb: benchmarks, ridge, gradient boosting (validation only)
   - notebooks/04_final_test.ipynb: the one-time test evaluation

## Layout
src/ (config, data loading and cleaning, features, evaluation), notebooks/, outputs/ (reports, figures, universe.json, universe_pit.json), LOG.md (decisions, findings, AI use).