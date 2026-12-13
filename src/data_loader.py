import io, zipfile
import requests
from .config import raw, clean, symbols, start, end, interval
from binance.client import Client as bnb_client
from datetime import datetime
import pandas as pd
import numpy as np

client = bnb_client()

base = "https://data.binance.vision/data/spot/monthly/klines"
columns = ["open_time", "open", "high", "low", "close", "volume", "close_time",
        "quote_volume", "trades", "taker_buy_base", "taker_buy_quote", "ignore"]


def format_binance(data):
    columns = ['open_time', 'open', 'high', 'low', 'close', 'volume', 'close_time', 'quote_volume',
               'num_trades', 'taker_base_volume', 'taker_quote_volume', 'ignore']

    data = pd.DataFrame(data, columns=columns)

    # Convert from POSIX timestamp (number of millisecond since jan 1, 1970)
    data['open_time'] = data['open_time'].map(lambda x: datetime.fromtimestamp(x / 1000))
    data['close_time'] = data['close_time'].map(lambda x: datetime.fromtimestamp(x / 1000))
    return data

def months(start, end):
    y, m = start
    while (y, m) <= end:
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)

def download_month(symbol, y, m):
    """Download one monthly zip into data/raw if not already there. Returns path or None."""
    name = f"{symbol}-{interval}-{y}-{m:02d}.zip"
    path = raw / symbol / name
    if path.exists():
        return path
    url = f"{base}/{symbol}/{interval}/{name}"
    r = requests.get(url, timeout=60)
    if r.status_code != 200:
        print("MISSING:", url, r.status_code)      # TODO: log these in LOG.md
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(r.content)
    return path

def read_zip(path):
    with zipfile.ZipFile(path) as z:
        with z.open(z.namelist()[0]) as f:
            df = pd.read_csv(f, header=None, names=columns)
    # TODO: Binance spot timestamps are in microseconds in some files (from 2025),
    # milliseconds in others. Detect per file instead of assuming.
    unit = "us" if df["open_time"].iloc[0] > 1e14 else "ms"
    df["open_time"] = pd.to_datetime(df["open_time"], unit=unit, utc=True)
    price_cols = ["open", "high", "low", "close", "volume"]
    df[price_cols] = df[price_cols].astype(float)

    return df[["open_time"] + price_cols + ["trades"]]

def build_symbol(symbol):
    parts = [read_zip(p) for y, m in months(start, end)
             if (p := download_month(symbol, y, m)) is not None]
    df = pd.concat(parts).drop_duplicates("open_time").sort_values("open_time")
    df["symbol"] = symbol
    clean.mkdir(parents=True, exist_ok=True)
    df.to_parquet(clean / f"{symbol}.parquet")
    return df

def check_symbol(df):
    df = df.sort_values('open_time') #sort the open_time column according to the values across timestamps
    out = {'rows': len(df)}

    #check for duplicate timestamps
    out['duplicates'] = int(df['open_time'].duplicated().sum()) #recording the number of duplicates removed
    d = df.drop_duplicates('open_time').set_index('open_time')

    #check for minute gaps
    full = pd.date_range(d.index.min(), d.index.max(), freq= '1 min')
    out['missing_minutes'] = len(full.difference(d.index))
    step = d.index.to_series().diff().dropna() #drop NaN values
    out['longest_gap_min'] = int(step.max() / pd.Timedelta(minutes=1)) - 1 if len(step) else 0

    #zero volume bars
    out['zero_volume'] = int((d['volume'] == 0).sum()) #boolean sum counting the number of bars where volume == 0

    #zero or negative price

    prices = d[['open', 'high', 'low', 'close']]
    out['nonpositive_price'] = int((prices <= 0).any(axis=1).sum())
    out['high_below_low'] = int((d['high'] < d['low']).sum())

    #large single-bar jumps between close prices
    r = np.log(d['close']).diff()
    out['jumps_over_20pct'] = int((r.abs() > 0.20).sum())
    out['max_abs_1m_return'] = float(r.abs().max())
    return out


