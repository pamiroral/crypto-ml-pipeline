import numpy as np
import pandas as pd
from .config import t1, t2, gap
from scipy.stats import rankdata

feats = ["ret_1h", "ret_4h", "ret_24h", "ret_72h", "rv_ratio", "vol_ratio", "ma_dist", "drawdown"]

def make_splits(panel):
    tt = panel.index.get_level_values("time")
    train = panel[tt < t1 - gap]
    valid = panel[(tt >= t1) & (tt < t2 - gap)]
    test = panel[tt >= t2]          # do not look at this until the model is final
    return train, valid, test

def xs_rank(df, cols=feats):
    # rank each feature across the coins within the same hour, centered at 0
    # lets the model see only a ranking value given -0.5 - 0.5, so outliers can't dominate the model
    return df.groupby(level="time")[cols].rank(pct=True) - 0.5

def rank_ic(pred, y):
    #checks the correlation between predicted value, and actual future value (in terms of ranking)
    #since the model's made to decide which coin to buy, which to sell, it only needs compare relative efficiencies of coins in the list
    #note -- ic doesn't decide profitability, since it doesn't take trading costs into account
    d = pd.DataFrame({"pred": pred, "y": y})
    return d.groupby(level="time").apply(lambda g: g["pred"].corr(g["y"], method="spearman"))

def block_boot_mean(x, block=48, n=2000, seed=0):
    x = x.dropna().values
    rng = np.random.default_rng(seed)
    nb = int(np.ceil(len(x) / block))
    starts = rng.integers(0, len(x) - block, size=(n, nb))
    means = np.array([np.concatenate([x[s:s + block] for s in row])[:len(x)].mean() for row in starts])
    return np.percentile(means, [2.5, 97.5])

def time_holdout(train, frac=0.2, gap_hours=24):
    t = train.index.get_level_values("time")
    cut = t.min() + (t.max() - t.min()) * (1 - frac)
    fit = train[t < cut - pd.Timedelta(hours=gap_hours)]
    hold = train[t >= cut]
    return fit, hold

def ic_rows(P, Y):
    # row-wise Spearman correlation of two (hours x coins) arrays
    rp, ry = rankdata(P, axis=1), rankdata(Y, axis=1)
    rp = rp - rp.mean(1, keepdims=True); ry = ry - ry.mean(1, keepdims=True)
    return (rp * ry).sum(1) / np.sqrt((rp**2).sum(1) * (ry**2).sum(1))

def perm_test(pred, y, n=1000, seed=0):
    P, Y = pred.unstack("symbol"), y.unstack("symbol")
    keep = P.notna().all(axis=1) & Y.notna().all(axis=1)
    P, Y = P[keep].values, Y[keep].values
    obs = ic_rows(P, Y).mean()
    rng = np.random.default_rng(seed)
    null = np.array([ic_rows(rng.permuted(P, axis=1), Y).mean() for _ in range(n)])
    return obs, null, (1 + (null >= obs).sum()) / (n + 1)

def long_short_hold(df, score, ret_col, hold, k=5, fee_bps=10):
    s = score.unstack("symbol"); r = df[ret_col].unstack("symbol")
    times = s.index[::hold]; s, r = s.loc[times], r.loc[times]
    rk = s.rank(axis=1, ascending=False)
    w = pd.DataFrame(0.0, index=s.index, columns=s.columns)
    w[rk <= k] = 1.0 / k
    w[rk > s.shape[1] - k] = -1.0 / k
    gross = (w * r).sum(axis=1)
    turnover = w.diff().abs().sum(axis=1).fillna(w.abs().sum(axis=1))
    return gross, gross - turnover * fee_bps / 1e4, turnover

def long_short_band(df, score, ret_col, k=5, band=3, fee_bps=10):
    s = score.unstack("symbol"); r = df[ret_col].unstack("symbol")
    rk = s.rank(axis=1, ascending=False)
    n = s.shape[1]
    w = pd.DataFrame(0.0, index=s.index, columns=s.columns)
    prev = pd.Series(0.0, index=s.columns)

    i = 0
    for t in s.index:
        cur = prev.copy()

        #Buy the first k, sell the last k regardless of previous ranking
        longs = (rk.loc[t] <= k)
        shorts = (rk.loc[t] > n - k)
        #If previously long, and still in long band, keep, if previously short, but still in short band, short
        keep_l = (prev > 0) & (rk.loc[t] <= k + band)
        keep_s = (prev < 0) & (rk.loc[t] > n - k - band)

        cur[:] = 0.0
        cur[longs | keep_l] = 1.0
        cur[shorts | keep_s] = -1.0
        # normalize each leg to sum to +1 / -1
        if (cur > 0).any(): cur[cur > 0] = 1.0 / (cur > 0).sum()
        if (cur < 0).any(): cur[cur < 0] = -1.0 / (cur < 0).sum()
        w.loc[t] = cur; prev = cur
    gross = (w * r).sum(axis=1)
    turnover = w.diff().abs().sum(axis=1).fillna(w.abs().sum(axis=1))

    #temporary to check normalization -- needs to give 1 and -1 respectively
    #print(w.loc[t][w.loc[t] > 0].sum(), w.loc[t][w.loc[t] < 0].sum())

    return gross, gross - turnover * fee_bps / 1e4, turnover