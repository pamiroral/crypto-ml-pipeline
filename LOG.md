# Project log: decisions, data findings, tests, results, and AI use
Chronological record for the crypto cross-sectional ML project. Each entry notes what I did, what I found, how I checked it, and where an AI assistant (Claude Sonnet 5.5) helped.

## 2026-12-11: Setup
- Explored libraries for pulling large crypto data (python-binance vs bulk files). Timing decides the choice.
- Folder structure: src/ for reusable code, notebooks/ for testing, data/ excluded from Git. AI helped with setup and Git; I chose the structure.
- Known limitation: the coin universe is picked with hindsight (survivorship bias).

## 2026-12-12: Data collection and cleaning
- python-binance minute pulls were too slow even for one coin, so I switched to the monthly zip files from data.binance.vision. AI proposed the month-generator loop and the bulk-file approach; I wrote and ran the downloads.
- Missing months in the first list: first 6 months of SOXLB, entirety of PREDICT, first 8 months of HYPE, first 5 of NVDAB, first month of RLUSD, first 6 of SPCXB, first month of U, first 6 of MSTRB, first 7 of GOOGLB, entirety of ANT. I added a check that keeps only coins with all 12 months, re-downloaded for the new list, and deleted the old ones by hand.
- Saved cleaned data as Parquet, not pickle: pickle files can execute arbitrary code when loaded, which matters on any machine holding company data.
- AI drafted check_symbol; I verified it and commented each line.
- QUALITY CHECK (30 coins, 1-minute, Dec 2025 to Nov 2026): all coins 525,600 rows; 0 duplicates, 0 missing minutes, 0 non-positive prices, 0 bars with high < low (outputs/data_quality_report_initial.csv). Zero-volume minutes: ZKC 253,267 (~48%), AT 173,320 (~33%), EDEN 168,870 (~32%); only BTC, ETH, SOL, XRP, BNB had none. Jumps over 20%: EDEN (30.9%), BARD (26.9%), XPL (23.3%).
- XPL, 2026-04-02 21:10 UTC: 1-min log return -0.2327. Volume 15.7M vs ~1-2M in prior bars, price stayed low afterwards, bars internally consistent. At the same minute BTC -0.0003, ETH -0.0007, SOL -0.0019, so the move was specific to XPL, not market-wide. Classified as a real move and kept. EDEN and BARD were excluded by the liquidity rule before inspection.
- DECISION (before modeling): exclude stablecoins and wrapped tokens; exclude coins with more than 5% zero-volume minutes or any missing minute; require 12 months of history; replace with next-ranked candidates and rerun the checks.
- First-pass removals under the rule: USD1 (stablecoin); ZKC, AT, EDEN, BARD, ALGO, STRK, GIGGLE, KITE (zero-volume above 5%).
- Replacement screening: added BCH (2.8% zero-volume), PUMP (1.8%), INJ (2.8%), ONDO (0.9%), and others to refill to 30. Excluded for incomplete history: HYPE, U, PREDICT, SOXLB, NVDAB, SPCXB, RWUSD, MSTRB, ANTB, CRCLB, SOXSB, XAUT, MARSCOIN, MON, GOOGLB, GRAM. Excluded for zero-volume: ASTER 10.7%, JUV 18.0%, QNT 17.4%, BAR 35.0%.
- DUPLICATES: the heatmap showed repeated rows for ARC, WLD, TIA, and TRUMP. Cause: the replacement loop was run more than once and appended to the existing list. Deduplicated (list(dict.fromkeys(...))), added a guard against repeats to the loop, rebuilt the heatmap, and refilled to 30.
- HEATMAP: USD1 (stablecoin), AT (thin trading, 33% zero-volume), and TRX looked independent of the rest; USD1 and AT were removed by the rules above.
- Final universe: 30 coins in outputs/universe.json:['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'ZECUSDT', 'XRPUSDT', 'BNBUSDT', 'TRXUSDT', 'NEARUSDT', 'LTCUSDT', 'PEPEUSDT', 'ENAUSDT', 'DOGEUSDT', 'XLMUSDT', 'UNIUSDT', 'LINKUSDT', 'SUIUSDT', 'AVAXUSDT', 'ADAUSDT', 'XPLUSDT', 'TAOUSDT', 'AAVEUSDT', 'ARBUSDT', 'WLDUSDT', 'TIAUSDT', 'TRUMPUSDT', 'FETUSDT', 'BCHUSDT', 'PUMPUSDT', 'INJUSDT', 'ONDOUSDT']. Final report: outputs/data_quality_report_final.csv.

## 2026-12-13: Git hygiene
- The first push was canceled when it showed 525 MiB and over 22,000 objects: there was no .gitignore, so .venv, __pycache__, and data/ were being tracked. Nothing had reached GitHub. Created .gitignore, rebuilt the index (git rm -r --cached), amended the commit; the repository now tracks only code, notebooks, logs, and outputs.

## 2026-12-13: Features, validation plan, and leakage tests
- PLAN (written before modeling): label horizon 1 hour; entry at the next bar's open; target = forward return minus the cross-sectional mean (market-neutral); fee assumption 20 bps all-in (about 7 bps commission plus slippage), with a grid of 0 to 20 bps reported.
- SPLITS (chronological, UTC; 24-hour gap between blocks): train 2025-12-08 00:00 to 2026-05-30 23:00; validation 2026-06-01 00:00 to 2026-08-30 23:00; test 2026-09-01 00:00 to 2026-11-29 23:00. The minimum gap needed is 2 hours (label looks 2 bars ahead); 24 is a buffer against overlapping labels and the 168-hour lookback. Primary metric: rank IC with a 48-hour block-bootstrap interval. RULES: test block evaluated once, after model and settings are final; scalers, selection, and hyperparameters fit on training only (hyperparameters chosen on validation); changes after seeing results are logged as new variants.
- PANEL: first build = 257,730 rows (8,591 hours x 30 coins), 10 columns, label y only. Rebuilt with 4h and 24h labels: features_1h.parquet = 257,040 rows (8,568 hours x 30 coins, same count for every coin), 14 columns (8 features, fwd/fwd_4/fwd_24, y/y_4/y_24); range 2025-12-08 00:00 to 2026-11-29 23:00 UTC. The last 24 hours are lost because the longest label looks 25 bars ahead.
- LEAKAGE TEST (ETHUSDT, t = 2026-04-05 01:00 UTC): minute bars from t scaled by 1.5, then to_hourly() and add_features() rebuilt. Positive control (hourly closes after t change, closes up to t do not): PASS. Features up to t unchanged: PASS (3,001 rows compared). Label up to t unchanged: False, as expected.
- BTC hourly-level test (add_features on a perturbed hourly frame, with an assertion that the perturbation took effect): features up to t unchanged = True; label up to t unchanged = False, as expected. PASS.
- BUG FOUND AND FIXED: the first version of the minute-level test passed vacuously, because to_hourly(symbol, df=None) contained a leftover read_parquet line that overwrote the df argument. The label check returning True (it should be False) and a positive-control assertion exposed it. The assistant pointed to the extra line when I pasted the function; I deleted it, restarted the kernel, and reran the tests. Earlier "True" results from that version are void. The panel was built through the default path (reads from disk), so it was not affected.
- AI use: the assistant wrote the test scaffolding and drafted to_hourly, add_features, and build_panel; the feature set and lookbacks were its suggested defaults and were not tuned.

## 2026-12-13: Validation results (test block untouched)
- Benchmarks: momentum (ret_24h) rank IC -0.0166 (48.6% of hours > 0); reversal (-ret_1h) +0.0408; random (seed 0) -0.0079.
- Ridge alpha grid 1e-1 to 1e9 (11 values) on validation: IC plateau from 1e7 at 0.0436; chosen alpha 1e7 (start of plateau; weights roughly proportional to univariate correlations). CI [0.035, 0.053]; monthly IC 0.051/0.037/0.043. Paired vs reversal: difference CI [-0.008, +0.014], no demonstrated improvement. Scaled weights: ret_4h -1.0, ma_dist -0.99, rv_ratio +0.82, ret_72h +0.76 (collinear features, signs not interpretable individually). Per-feature IC kept its sign between train and validation for the main return features.
- Portfolio (validation, k=5, hold 1h): gross +0.46 bps/hr, turnover 1.49/hr (about 37% of the portfolio replaced per hour; a full swap counts as 4.0). Net negative at all fees tested (2-20 bps); break-even about 0.3 bps. Holds of 4h and 24h (pre-registered) had negative gross (-2.73, -4.45 bps): the signal decays within about 1 hour.
- Diagnostics: long leg +0.77 bps/hr vs market, short leg -0.31 (shorted names slightly outperformed); IC by label horizon: 1h 0.0436, 4h 0.0394, 24h -0.0050; quintile medians monotone in score at 1h and 4h, means noisy (outliers).
- LightGBM (depth 3, 8 leaves, lr 0.02, min_child_samples 500; early stopping on the last 20% of train with a 24h gap; L2 loss): best iteration 1; validation IC 0.0313, CI [0.023, 0.038]; paired vs ridge [-0.022, -0.004], worse. No detectable non-linear structure.
- Variant count at freeze: 17 (3 benchmarks + 11 alphas + 2 hold periods + 1 LightGBM).

## 2026-12-13: FINAL SPEC (frozen before test)
Ridge alpha=1e7 on ranked features, label y (1h, market-neutral), fit on train+validation. Portfolio: k=5, equal weight, hold 1h, fees {0,2,5,10,20} bps. Benchmarks: -ret_1h, ret_24h, random. Tests: rank IC with 48h block bootstrap, permutation test (1,000 within-hour shuffles), BTC beta. Test block evaluated once; results reported whatever they are.

## 2026-12-13: FINAL TEST (run once)
- Test block: 2026-09-01 00:00 to 2026-11-29 23:00 UTC; 64,800 rows (2,160 hours x 30 coins).
- Rank IC (95% CI; share of hours > 0): ridge 0.0298 [0.0197, 0.0383], 0.554; reversal 0.0271 [0.0147, 0.0398], 0.540; momentum -0.0236 [-0.0357, -0.0121], 0.470; random (seed 0) 0.0086 [0.0003, 0.0174], 0.512. Ridge minus reversal: [-0.0070, 0.0121]. Ridge monthly IC: Sep 0.0383, Oct 0.0237, Nov 0.0274.
- Permutation test: observed 0.0298; null mean 0.0000, null 95th percentile 0.0064; p = 0.001 (the minimum with 1,000 shuffles; report as p <= 0.001).
- Portfolio (1h hold, k=5; gross +0.45 bps/hr; turnover 1.91/hr): net by fee: 0 -> +0.45; 2 -> -3.37; 5 -> -9.10; 10 -> -18.66 (Sharpe -32.4); 20 -> -37.76. Break-even fee 0.24 bps per unit traded. BTC beta of gross returns -0.061.
- Flag raised and resolved: the random seed-0 IC (0.0086) looked high; a 20-seed rerun gave mean -0.0002, sd 0.0035, range [-0.0087, 0.0086], so seed 0 was the maximum draw: chance. No change to spec or results.
- CONCLUSION: a stable, statistically significant ordering signal (about 8.5 sd above the random scatter) that is not distinguishable from the simple 1h reversal rule and has no net edge after realistic costs. IC fell from validation (0.0436) to test (0.0298); reversal fell similarly (0.041 -> 0.027), consistent with some selection optimism plus period effects.
- LIMITATIONS: universe chosen with full-year hindsight; one year of data; test = three months; fees assumed; spot shorting and funding costs not modeled; the cumulative chart sums hourly returns without compounding.