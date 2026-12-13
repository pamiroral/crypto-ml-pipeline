This is a chronological log of my AI use throughout the project. (Claude Sonnet 5.5)

11th December:
Gathering information on the repositories I may use in order to use ML on large data sets on cryptocurrencies. I am inclined to use  binance.client, but I will have to see the time required to individually download different frequency data for a large number of cryptocurrencies.
Organizational help (which folders to set, and how to directly add project to git). I think most importantly the addition of src to utilize Jupyter throughout the project, which from my previous project I know will be useful as the project requires constant testing of new functions.
Noting that the coins picked are subject to survivorship bias.

12th December:
Pulling coin tickers according to a rule from the binance library (not important, just for sample data)
I tried using the python-binance function to pull minute data, but it takes too long even for a single coin, so I'll use the monthly zip files from data.vision.binance.
Looping over months using a generating function (AI proposal), and the symbol list, I downloaded the raw data of each crypto into a single file.
NOTE: Missing data for: first 6 months of SOXLBUSDT, entirety of PREDICTUSDT,  first 8 months of HYPEUSDT, first 5 of NVDABUSDT, first month of RLUSDUSDT, first 6 months of SPCXBUSDT, first month of UUSDT, first 6 months of MSTRBUSDT, First 7 months of GOOGLBUSDT, entirety of ANTBUSDT.
Had to add a code inside jupyter to check for each coin, and make sure that it has all months of the past year, and add it to a list only if it does. Then, re-ran the downloading code on the new list, and manually deleted the old ones (I could have kept them and not used them, or written code to find and delete folders that didn't have 12 items in them, I did it manually simply because there were so few in the first place and I logged them)
I looped over a clean data builder function over the checked symbol/ticker list, saving the new data into another folder as parquet files (I was debating if I should use pickle to compress, but mainly due to safe downloading practice that can especially be useful when downloading things on a computer with company data, I used parquet as pickle can download all kinds of files, including malware).
I got AI to help me with the check symbol function, and verified myself, commentating on the code the functionality of certain lines.
Running the check symbol over all symbols, looking at mistakes in the data, such as duplicates, missing minutes, non-positive prices, highs that are below lows, but I've found that none of the data that I've pulled contains such faulty data. I have also counted the number of zero-volume candles, and it appears that ZKCUSDT, ATUSDT, and EDENUSDT have the most such candles from our list, given as 253267, 173320, and 168870, or in percentages from the total number of rows, around 48%, 33%, and 32%. Only five of the coins had no zero-volume candles, namely BNBUSDT, ETHUSDT, BTCUSDT, SOLUSDT, and XRPUSDT.
Sorting the data, 3 of the cryptos have jumps over 20pct.

2026-12-12: Data quality check (30 coins, Dec 2025 to Nov 2026, 1-minute)
FINDINGS: All coins have 525,600 rows, 0 duplicates, 0 gaps, 0 nonpositive prices,
0 bars with high < low. Full table: outputs/data_quality_report.csv.
Zero-volume minutes range from <0.1% (BTC, ETH) to 48% (ZKC); AT, EDEN, BARD, ALGO, STRK,
GIGGLE, KITE all above 5%.
Jumps >20%: EDEN (30.9%), BARD (26.9%), XPL (23.3%). Inspected: [real / error, why].
DECISIONS (made before modeling): Exclude stablecoin USD1. Exclude coins with >5% zero-volume
minutes. Replace with next-ranked candidates and rerun checks.(Need to remove 8 of the cryptos, and add from the list, re-writing the data completeness check code to impose the zero_vol_pct limit)
DATA: XPLUSDT 2026-04-02 21:10 UTC, 1-min log return -0.233 (about -20.8%). Inspected: volume 15.7M vs ~1-2M
in prior bars, price stays low for following bars, bars internally consistent. Classified as a real move,
not an error. Kept. [Market-wide? BTC/ETH/SOL moved X/Y/Z.] Extreme returns will be handled at the
modeling stage (winsorizing/rank labels), decided before viewing results.

Exclusions: ('HYPEUSDT', 'excluded: incomplete history')
('UUSDT', 'excluded: incomplete history')
('PREDICTUSDT', 'excluded: incomplete history')
('SOXLBUSDT', 'excluded: incomplete history')
('NVDABUSDT', 'excluded: incomplete history')
('SPCXBUSDT', 'excluded: incomplete history')
('RWUSDUSDT', 'excluded: incomplete history')
('MSTRBUSDT', 'excluded: incomplete history')
('ANTBUSDT', 'excluded: incomplete history')
('CRCLBUSDT', 'excluded: incomplete history')
('SOXSBUSDT', 'excluded: incomplete history')
('XAUTUSDT', 'excluded: incomplete history')
('MARSCOINUSDT', 'excluded: incomplete history')
('BCHUSDT', 'added (zero-vol 2.8%)')
('MONUSDT', 'excluded: incomplete history')
('PUMPUSDT', 'added (zero-vol 1.8%)')
('GOOGLBUSDT', 'excluded: incomplete history')
('GRAMUSDT', 'excluded: incomplete history')
('INJUSDT', 'added (zero-vol 2.8%)')
('ASTERUSDT', 'excluded: zero-vol 10.7%, gaps 0')
('JUVUSDT', 'excluded: zero-vol 18.0%, gaps 0')
('QNTUSDT', 'excluded: zero-vol 17.4%, gaps 0')
('BARUSDT', 'excluded: zero-vol 35.0%, gaps 0')
('ONDOUSDT', 'added (zero-vol 0.9%)')

13th Dec:
Label horizon: 1 hour
Entry timing: assume you trade at the next bar's open after the signal, not the signal bar's close.
Target: the coin's forward return minus the average across the 30 coins at that time (or its rank).
Fee assumption: 20bps due to commisions of around 7bps, and an unknown total slippage dependent on tradere's volume, so around 20bps for total all-in execution costs.
Splits: Months 1 to 6 train, 7 to 9 validation, 10 to 12 final test, with a gap of at least the label horizon between them. Don't touch the test period until the model is finished.
## 2026-12-13 | Leakage testing (features)

TEST: Full-chain future-perturbation test on ETHUSDT. All minute bars from t = 2026-04-05 01:00 UTC
onward were scaled by 1.5, then to_hourly() and add_features() were rebuilt from the altered data.
  - Positive control (assertion): hourly closes after t changed, closes up to t did not -> PASS
  - Features up to t unchanged -> PASS (True) [rows compared: 3,001]
  - Label (fwd) up to t unchanged -> False, as expected (label looks forward)

BUG FOUND AND FIXED: The first version of this test passed vacuously. to_hourly(symbol, df=None)
contained a leftover line that re-read the parquet file, so the df argument was ignored and both
runs used identical unaltered data. Caught when the label check returned True (it should be False)
and a positive-control assertion fired ("perturbation did not reach to_hourly"). Deleted the
extra read_parquet line, restarted the kernel, re-ran. Earlier "True" results on the minute-level
test are void; earlier BTC hourly-level test [rerun with assertion: PASS/FAIL].

DATA/PANEL: features_1h.parquet = 257,730 rows (8,591 hours x 30 coins), 10 columns. The panel was built
through the default path (reads from disk), so it was not affected by the bug and does not need rebuilding.

NEXT: define train/validation/test splits and the embargo gap before fitting any model.
AI: Assistant wrote the test scaffolding; I identified the extra read_parquet line in my own code
and verified the fix by re-running with the positive control.