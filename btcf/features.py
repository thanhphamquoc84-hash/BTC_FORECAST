"""Xây bảng đặc trưng theo giờ từ nến + dữ liệu phụ.

Nguyên tắc chống "nhìn trước tương lai": mọi đặc trưng tại giờ t chỉ dùng dữ liệu
đã biết khi nến t đóng (open_time + 1h). Dữ liệu phụ được ghép bằng merge_asof lùi.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import events
from .db import DB

HOURS_PER_YEAR = 24 * 365


def _rsi(close: pd.Series, n: int) -> pd.Series:
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def _asof(index: pd.DatetimeIndex, s: pd.Series, max_age_h: float | None = None) -> pd.Series:
    """Giá trị mới nhất đã biết tại từng mốc index (ghép lùi)."""
    if s is None or s.empty:
        return pd.Series(np.nan, index=index)
    left = pd.DataFrame({"t": pd.DatetimeIndex(index).as_unit("ns")})
    right = pd.DataFrame({"t": pd.DatetimeIndex(s.index).as_unit("ns"), "v": s.values}).sort_values("t")
    tol = pd.Timedelta(hours=max_age_h) if max_age_h else None
    m = pd.merge_asof(left, right, on="t", direction="backward", tolerance=tol)
    return pd.Series(m["v"].values, index=index)


def build_features(db: DB, symbol: str, kl: pd.DataFrame | None = None,
                   market: pd.DataFrame | None = None) -> pd.DataFrame:
    """market = bảng đặc trưng của BTC; truyền vào khi dựng cho altcoin để thêm đặc trưng liên coin."""
    kl = db.load_klines(symbol, "1h") if kl is None else kl
    if kl.empty:
        raise RuntimeError(f"Chưa có dữ liệu nến {symbol} — chạy `python run.py init` trước.")
    S = lambda name: db.load_series(f"{symbol}:{name}")   # noqa: E731
    # Mốc thời gian của mỗi dòng = lúc nến đóng
    df = pd.DataFrame(index=(kl.index + pd.Timedelta(hours=1)).as_unit("ns"))
    c = pd.Series(kl["close"].values, index=df.index)
    df["close"] = c
    r = np.log(c).diff()
    df["r1"] = r

    for h in (4, 24, 168, 720):
        df[f"ret_{h}"] = np.log(c / c.shift(h))
    for h in (24, 168, 720):
        df[f"rv_{h}"] = r.rolling(h).std() * np.sqrt(HOURS_PER_YEAR)
    df["rv_ratio"] = df["rv_24"] / df["rv_720"]

    df["rsi_14h"] = _rsi(c, 14)
    df["rsi_14d"] = _rsi(c, 14 * 24)
    for d in (7, 25, 99):                       # giống MA trên biểu đồ ngày
        df[f"dist_ma{d}d"] = c / c.rolling(d * 24).mean() - 1
    hi, lo = c.rolling(168).max(), c.rolling(168).min()
    df["range_pos_7d"] = (c - lo) / (hi - lo)
    df["dd_from_30d_high"] = c / c.rolling(720).max() - 1

    v = pd.Series(kl["quote_volume"].values, index=df.index)
    lv = np.log(v.replace(0, np.nan))
    df["vol_z_7d"] = (lv - lv.rolling(168).mean()) / lv.rolling(168).std()
    tb = pd.Series(kl["taker_buy_base"].values / kl["volume"].replace(0, np.nan).values, index=df.index)
    df["taker_buy_24h"] = tb.rolling(24).mean() - 0.5
    rng = pd.Series((kl["high"] - kl["low"]).values / kl["close"].values, index=df.index)
    df["hl_range_24h"] = rng.rolling(24).mean()

    hod = df.index.hour
    df["hod_sin"], df["hod_cos"] = np.sin(2 * np.pi * hod / 24), np.cos(2 * np.pi * hod / 24)
    df["dow"] = df.index.dayofweek

    # ---------- phái sinh ----------
    f = S("funding")
    df["funding"] = _asof(df.index, f, 12)
    df["funding_7d"] = _asof(df.index, f.rolling(21).mean() if not f.empty else f, 12)
    oi = S("oi")
    oi_h = _asof(df.index, oi, 3)
    df["oi_chg_24h"] = np.log(oi_h / oi_h.shift(24))
    df["ls_ratio"] = _asof(df.index, S("ls_ratio"), 3)

    dvol = _asof(df.index, S("dvol"), 3)
    df["dvol"] = dvol
    df["iv_premium"] = dvol / 100 - df["rv_720"]
    df["dvol_chg_7d"] = dvol - dvol.shift(168)
    df["pcr_all"] = _asof(df.index, S("pcr_all"), 6)
    mp = _asof(df.index, S("major_maxpain"), 6)
    df["maxpain_dist"] = mp / c - 1

    # ---------- ETF + on-chain (theo ngày, đã trễ 1 ngày khi lưu) ----------
    etf = S("etf_flow")
    if not etf.empty:
        df["etf_flow_1d"] = _asof(df.index, etf, 96)
        df["etf_flow_5d"] = _asof(df.index, etf.rolling(5).sum(), 96)
    for name in ("oc_hashrate", "oc_tx", "oc_addr"):
        s = S(name)
        if not s.empty:
            ls = np.log(s.replace(0, np.nan))
            df[f"{name}_chg30"] = _asof(df.index, ls - ls.shift(30), 72)

    # ---------- liên coin: altcoin đi theo BTC ----------
    if market is not None and symbol != "BTCUSDT":
        mk = market.reindex(df.index)
        df["btc_ret_24"] = mk["ret_24"]
        df["btc_ret_168"] = mk["ret_168"]
        df["btc_rv_24"] = mk["rv_24"]
        df["btc_dvol"] = mk["dvol"]
        cov = r.rolling(720, min_periods=240).cov(mk["r1"])
        var = mk["r1"].rolling(720, min_periods=240).var()
        df["beta_btc_30d"] = cov / var
        df["corr_btc_30d"] = r.rolling(720, min_periods=240).corr(mk["r1"])
        df["rel_strength_7d"] = df["ret_168"] - mk["ret_168"]

    # ---------- sự kiện ----------
    ev = events.load_events()
    df["h_to_fomc"] = events.hours_to_next(df.index, ev["fomc"])
    df["h_to_cpi"] = events.hours_to_next(df.index, ev["cpi"])
    df["h_to_expiry"] = events.hours_to_next(df.index, ev["expiry"])

    return df.replace([np.inf, -np.inf], np.nan)


FEATURE_EXCLUDE = {"close", "r1"}


def feature_columns(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c not in FEATURE_EXCLUDE]
