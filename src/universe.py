import pandas as pd
from .config import clean, root, t1, gap

stable_wrapped = {"USDC","USD1","FDUSD","TUSD","USDP","DAI","RLUSD","USDG","WBTC","WETH"}   # add any others you removed

def training_stats(path, cutoff):
    df = pd.read_parquet(path, columns=["open_time", "close", "volume"])
    df = df[df["open_time"] < cutoff].sort_values("open_time")
    if len(df) == 0:
        return dict(symbol=path.stem, rows=0, first=pd.NaT, zero_vol=float("nan"), adv=float("nan"))
    days = len(df) / 1440
    return dict(symbol=path.stem, rows=len(df), first=df["open_time"].min(),
                zero_vol=float((df["volume"] == 0).mean()),
                adv=float((df["close"] * df["volume"]).sum() / days))

def pit_universe(n=30, max_zero_vol=0.05, min_coverage=0.98):
    cutoff = t1 - gap
    paths = list(clean.glob("*.parquet")) + list((clean / "excluded").glob("*.parquet"))
    stats = pd.DataFrame([training_stats(p, cutoff) for p in paths]).set_index("symbol")
    expected = stats["rows"].max()
    ok = stats[(stats["rows"] >= min_coverage * expected)
               & (stats["zero_vol"] <= max_zero_vol)
               & (~stats.index.str[:-4].isin(stable_wrapped))]
    return ok.sort_values("adv", ascending=False).head(n), stats