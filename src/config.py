from pathlib import Path
import requests
import pandas as pd

root = Path(__file__).resolve().parents[1]
raw = root / 'data' / 'raw'
clean = root / 'data' / 'clean'

#pick 30 coins with most quotevolume, not stable or wrapped, and ends with USDT
#check if all 12 months available
t = requests.get("https://api.binance.com/api/v3/ticker/24hr", timeout=30).json()
usdt = [x for x in t if x["symbol"].endswith("USDT")]
usdt.sort(key=lambda x: float(x["quoteVolume"]), reverse=True)

skip = {"USDC","FDUSD","TUSD","USDP","DAI","EUR","WBTC","WETH"}   # stablecoins, wrapped
cands = [x["symbol"] for x in usdt if x["symbol"][:-4] not in skip][:45]

keep0 = ['BTCUSDT',
 'ETHUSDT',
 'SOLUSDT',
 'ZECUSDT',
 'XRPUSDT',
 'USD1USDT',
 'BNBUSDT',
 'ATUSDT',
 'TRXUSDT',
 'NEARUSDT',
 'EDENUSDT',
 'LTCUSDT',
 'PEPEUSDT',
 'ENAUSDT',
 'DOGEUSDT',
 'KITEUSDT',
 'BARDUSDT',
 'STRKUSDT',
 'XLMUSDT',
 'UNIUSDT',
 'LINKUSDT',
 'SUIUSDT',
 'ALGOUSDT',
 'AVAXUSDT',
 'GIGGLEUSDT',
 'ZKCUSDT',
 'ADAUSDT',
 'XPLUSDT',
 'TAOUSDT',
 'AAVEUSDT']

keep1 = ['BTCUSDT',
 'ETHUSDT',
 'SOLUSDT',
 'ZECUSDT',
 'XRPUSDT',
 'BNBUSDT',
 'TRXUSDT',
 'NEARUSDT',
 'LTCUSDT',
 'PEPEUSDT',
 'ENAUSDT',
 'DOGEUSDT',
 'XLMUSDT',
 'UNIUSDT',
 'LINKUSDT',
 'SUIUSDT',
 'AVAXUSDT',
 'ADAUSDT',
 'XPLUSDT',
 'TAOUSDT',
 'AAVEUSDT',
 'ARBUSDT',
 'WLDUSDT',
 'TIAUSDT',
 'TRUMPUSDT',
 'ARBUSDT',
 'WLDUSDT',
 'TIAUSDT',
 'TRUMPUSDT',
 'FETUSDT']

keep = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'ZECUSDT', 'XRPUSDT', 'BNBUSDT', 'TRXUSDT', 'NEARUSDT', 'LTCUSDT', 'PEPEUSDT', 'ENAUSDT', 'DOGEUSDT', 'XLMUSDT', 'UNIUSDT', 'LINKUSDT', 'SUIUSDT', 'AVAXUSDT', 'ADAUSDT', 'XPLUSDT', 'TAOUSDT', 'AAVEUSDT', 'ARBUSDT', 'WLDUSDT', 'TIAUSDT', 'TRUMPUSDT', 'FETUSDT', 'BCHUSDT', 'PUMPUSDT', 'INJUSDT', 'ONDOUSDT']
symbols = keep

start = (2025, 12)
end = (2026, 11)
interval = '1m'


# split plan, as written in LOG.md before any model was fit
t1 = pd.Timestamp("2026-06-01", tz="UTC")   
t2 = pd.Timestamp("2026-09-01", tz="UTC")
gap = pd.Timedelta(hours=24)
