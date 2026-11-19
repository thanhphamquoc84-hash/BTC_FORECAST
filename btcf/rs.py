"""Sức mạnh tương đối của từng coin so với BTC, theo 4 khung: 1 giờ, 24 giờ, 7 ngày, 30 ngày.

Ba thước đo cho mỗi khung (cửa sổ W giờ, tính tại giờ đóng nến gần nhất):
  • Chênh lệch thô     = lợi nhuận coin − lợi nhuận BTC     (đúng như biểu đồ COIN/BTC)
  • Alpha              = lợi nhuận coin − β · lợi nhuận BTC  (β: hồi quy 30 ngày theo giờ)
      Coin β cao luôn "mạnh hơn BTC" khi thị trường tăng và "yếu hơn" khi giảm — đó là đòn bẩy
      với thị trường, không phải sức mạnh riêng. Alpha khử phần này.
  • Điểm z             = alpha / (biến động riêng của coin × √W)   — so được giữa các coin
Hai cách đọc kết quả:
  • So với BTC   : z tổng hợp (trung bình có trọng số 4 khung, 1h 10% · 24h 20% · 7 ngày 30% · 30 ngày 40%)
                   > 0 là mạnh hơn BTC sau khi trừ beta, < 0 là yếu hơn.
  • So với nhóm  : điểm 0–100 = thứ hạng phần trăm của z trong nhóm coin (50 = ngang nhóm).
                   Một coin có thể đứng hạng cao trong nhóm mà vẫn yếu hơn BTC nếu cả nhóm cùng yếu.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import MARKET

WINDOWS = {"1h": 1, "1d": 24, "1w": 168, "1m": 720}
NAMES = {"1h": "1 giờ", "1d": "24 giờ", "1w": "7 ngày", "1m": "30 ngày"}
WEIGHTS = {"1h": 0.1, "1d": 0.2, "1w": 0.3, "1m": 0.4}
BETA_H = 720
MIN_H = 240


def load_panel(db, symbols: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Giá đóng và khối lượng USDT theo giờ (index = giờ đóng nến), mỗi cột một coin."""
    closes, qv = {}, {}
    for s in dict.fromkeys([MARKET] + list(symbols)):
        kl = db.load_klines(s, "1h")
        if kl.empty:
            continue
        idx = kl.index + pd.Timedelta(hours=1)
        closes[s] = pd.Series(kl["close"].values, index=idx)
        qv[s] = pd.Series(kl["quote_volume"].values, index=idx)
    if MARKET not in closes:
        raise RuntimeError("Cần dữ liệu BTCUSDT")
    P = pd.DataFrame(closes).sort_index()
    V = pd.DataFrame(qv).reindex(P.index)
    P = P[P[MARKET].notna()]
    return P, V.reindex(P.index)


def compute(P: pd.DataFrame, V: pd.DataFrame | None = None, top_n: int | None = None) -> dict:
    """Toàn bộ chuỗi thước đo theo thời gian (dùng cho cả hiện tại và kiểm định)."""
    lp = np.log(P)
    r = lp.diff()
    rb = r[MARKET]
    mx = r.rolling(BETA_H, min_periods=MIN_H).mean()
    my = rb.rolling(BETA_H, min_periods=MIN_H).mean()
    mxy = r.mul(rb, axis=0).rolling(BETA_H, min_periods=MIN_H).mean()
    vb = rb.rolling(BETA_H, min_periods=MIN_H).var(ddof=0)
    vx = r.rolling(BETA_H, min_periods=MIN_H).var(ddof=0)
    cov = mxy.sub(mx.mul(my, axis=0))
    beta = cov.div(vb, axis=0)
    resid_sd = np.sqrt((vx - cov.pow(2).div(vb, axis=0)).clip(lower=1e-12))
    corr = cov.div(np.sqrt(vx).mul(np.sqrt(vb), axis=0))
    eligible = beta.notna()
    if V is not None and top_n:
        liq = V.rolling(BETA_H, min_periods=MIN_H).sum()
        rank = liq.rank(axis=1, ascending=False)
        eligible &= rank <= top_n + 1                   # +1 vì có BTC
    eligible[MARKET] = False
    out = {"beta": beta, "corr": corr, "resid_sd": resid_sd, "eligible": eligible}
    for k, W in WINDOWS.items():
        rc = lp - lp.shift(W)
        rbw = rc[MARKET]
        raw = rc.sub(rbw, axis=0)
        alpha = rc - beta.mul(rbw, axis=0)
        z = alpha / (resid_sd * np.sqrt(W))
        zs = z.where(eligible)
        out[k] = {"raw": raw, "alpha": alpha, "z": z, "pct": zs.rank(axis=1, pct=True) * 100}
    comp = sum(out[k]["pct"].fillna(50) * WEIGHTS[k] for k in WINDOWS)
    out["composite"] = comp.where(eligible)
    out["comp_z"] = sum(out[k]["z"].clip(-3, 3).fillna(0) * WEIGHTS[k] for k in WINDOWS).where(eligible)
    return out


def snapshot(P: pd.DataFrame, V: pd.DataFrame | None = None, top_n: int | None = None, at=None) -> pd.DataFrame:
    """Bảng hiện tại: mỗi dòng một coin."""
    m = compute(P, V, top_n)
    t = P.index[-1] if at is None else at
    rows = []
    for s in P.columns:
        if s == MARKET or not bool(m["eligible"].at[t, s]):
            continue
        row = {"symbol": s, "price": P.at[t, s], "beta": m["beta"].at[t, s], "corr": m["corr"].at[t, s],
               "score": m["composite"].at[t, s], "comp_z": m["comp_z"].at[t, s]}
        for k in WINDOWS:
            row[f"raw_{k}"] = m[k]["raw"].at[t, s]
            row[f"alpha_{k}"] = m[k]["alpha"].at[t, s]
            row[f"pct_{k}"] = m[k]["pct"].at[t, s]
        rows.append(row)
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df = df.sort_values("score", ascending=False).reset_index(drop=True)
    df["rank"] = np.arange(1, len(df) + 1)
    df.attrs["time"] = t
    df.attrs["btc"] = {k: float(np.log(P[MARKET].iat[-1] / P[MARKET].iat[-1 - W])) if len(P) > W else np.nan
                       for k, W in WINDOWS.items()}
    return df


def ratio_trend(P: pd.DataFrame, symbol: str, keys=("1d", "1w")) -> dict:
    """Xu hướng của cặp COIN/BTC (dùng module xu hướng trên chuỗi tỷ giá)."""
    from . import trend
    ratio = (P[symbol] / P[MARKET]).dropna().iloc[-24 * 900:]
    if len(ratio) < 24 * 120:
        return {}
    idx = ratio.index - pd.Timedelta(hours=1)
    kl = pd.DataFrame({"open": ratio.values, "high": ratio.values, "low": ratio.values,
                       "close": ratio.values, "volume": 1.0}, index=idx)
    out = {}
    for k in keys:
        a = trend.analyze(kl, trend.TF_BY_KEY[k])
        if not a.empty:
            out[k] = int(a["state"].iat[-1])
    return out


def label(row) -> str:
    """So trực tiếp với BTC (sau khi trừ beta), không phải so với nhóm."""
    z = row["comp_z"]
    return ("Mạnh hơn BTC rõ" if z >= 1 else "Mạnh hơn BTC" if z >= 0.3 else
            "Yếu hơn BTC rõ" if z <= -1 else "Yếu hơn BTC" if z <= -0.3 else "Ngang BTC")
