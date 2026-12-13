import pandas as pd
from src.config import clean, symbols, start, end
from src.data_loader import check_symbol, build_symbol, months, base, interval
import requests

for s in symbols:
    build_symbol(s)


rows = []

for s in symbols:
    p = clean / f"{s}.parquet"
    if p.exists():
        rows.append({"symbol": s, **check_symbol(pd.read_parquet(p))})
report = pd.DataFrame(rows).set_index("symbol")



t = requests.get("https://api.binance.com/api/v3/ticker/24hr", timeout=30).json()
usdt = sorted((x for x in t if x["symbol"].endswith("USDT")),
              key=lambda x: float(x["quoteVolume"]), reverse=True)
cands = [x["symbol"] for x in usdt
         if x["symbol"][:-4] not in EXCLUDE
         and x["symbol"] not in keep and x["symbol"] not in dropped][:80]
cands

def has_full_history(symbol):
    for y, m in months(start, end):
        url = f"{base}/{symbol}/{interval}/{symbol}-{interval}-{y}-{m:02d}.zip"
        if requests.head(url, timeout=30).status_code != 200:
            return False
    return True

log_rows = []
for s in cands:
    print('cand is ' + s)
    if len(keep) >= 30:
        break
    if not has_full_history(s):
        log_rows.append((s, "excluded: incomplete history")); continue
    df = build_symbol(s)
    res = check_symbol(df)
    zv = res["zero_volume"] / res["rows"]
    if zv > MAX_ZERO_VOL or res["missing_minutes"] > 0 or res["nonpositive_price"] > 0:
        log_rows.append((s, f"excluded: zero-vol {zv:.1%}, gaps {res['missing_minutes']}"))
    else:
        keep.append(s)
        log_rows.append((s, f"added (zero-vol {zv:.1%})"))

print(len(keep)); print(keep)
for r in log_rows: print(r)