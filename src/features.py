import json
import numpy as np
import pandas as pd
from .config import clean, root

horizon = 1        # label horizon in hours: I've chosen 1 hour

def to_hourly(symbol, df=None):
    if df is None:
        p = clean / f"{symbol}.parquet"
        if not p.exists():  # coins moved aside by the first-pass screen
            p = clean / "excluded" / f"{symbol}.parquet"
        df = pd.read_parquet(p)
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
    for k in (1, 4, 24, 72):
        f[f"ret_{k}h"] = lc.diff(k)
    f["rv_ratio"] = h["rv"].rolling(24).mean() / h["rv"].rolling(168).mean()
    f["vol_ratio"] = h["volume"] / h["volume"].rolling(24).mean()
    f["ma_dist"] = h["close"] / h["close"].rolling(24).mean() - 1
    f["drawdown"] = h["close"] / h["close"].rolling(72).max() - 1
    # labels: enter at the NEXT bar's open, exit k bars later
    f["fwd"] = np.log(h["open"].shift(-1 - horizon) / h["open"].shift(-1))
    for k in (4, 24):
        f[f"fwd_{k}"] = np.log(h["open"].shift(-1 - k) / h["open"].shift(-1))
    return f

def build_panel(save=True, universe_file="universe.json", out_name="features_1h.parquet"):
    universe = json.load(open(root / "outputs" / universe_file))["symbols"]
    frames = []
    for s in universe:
        f = add_features(to_hourly(s))
        f["symbol"] = s
        frames.append(f)
    panel = pd.concat(frames).reset_index().rename(columns={"open_time": "time"})
    panel = panel.set_index(["time", "symbol"]).sort_index()
    # market-neutral labels: each coin's forward return minus the cross-sectional mean that hour
    for c in [c for c in panel.columns if c.startswith("fwd")]:
        panel["y" + c[3:]] = panel[c] - panel.groupby(level="time")[c].transform("mean")
    panel = panel.dropna()
    if save:
        out = root / "data" / "features"
        out.mkdir(parents=True, exist_ok=True)
        panel.to_parquet(out / out_name)
    return panel