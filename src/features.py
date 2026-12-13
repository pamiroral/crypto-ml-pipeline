import numpy as np
import pandas as pd
from .config import clean

horizon = 1        # label horizon in hours: I've chosen 1 hour

def to_hourly(symbol, df=None):
    if df is None:
        df = pd.read_parquet(clean / f"{symbol}.parquet")
    d = df.set_index("open_time").sort_index()   # sort the data acc to open times to put in time order
    r = np.log(d["close"]).diff()                # log returns, note the value at 0 is NaN, since there is no prior value to compare by
    h = d.resample("1h", label="left", closed="left").agg(
        open=("open", "first"), high=("high", "max"), low=("low", "min"),
        close=("close", "last"), volume=("volume", "sum"), trades=("trades", "sum"))
    h["rv"] = (r**2).resample("1h", label="left", closed="left").sum() ** 0.5   # realized vol from minutes
    h.index = h.index + pd.Timedelta(hours=1)    # stamp each bar with its CLOSE time
    return h

def add_features(h):
    f = pd.DataFrame(index=h.index)
    lc = np.log(h["close"])
    for k in (1, 4, 24, 72):                      # TODO: your lookbacks
        f[f"ret_{k}h"] = lc.diff(k)
    f["rv_ratio"] = h["rv"].rolling(24).mean() / h["rv"].rolling(168).mean()
    f["vol_ratio"] = h["volume"] / h["volume"].rolling(24).mean()
    f["ma_dist"] = h["close"] / h["close"].rolling(24).mean() - 1
    f["drawdown"] = h["close"] / h["close"].rolling(72).max() - 1
    # label: enter at the NEXT bar's open, exit `horizon` bars later
    f["fwd"] = np.log(h["open"].shift(-1 - horizon) / h["open"].shift(-1))
    return f