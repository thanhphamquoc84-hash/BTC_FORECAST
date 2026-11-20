"""P2 (20/11/2026) – Đặc trưng phái sinh nhiều năm (đã có sẵn trong CSDL, KHÔNG tải thêm).

Phát hiện: features.py dùng `oi`, `ls_ratio` (API thường – chỉ ~30 ngày) nên khi huấn luyện các cột này gần như
trống và bị bỏ. Kho data.binance.vision (binance_archive.py) đã lưu nhiều năm theo giờ cho các coin trong
bản đồ thanh lý (BTC từ 09/2020; ETH, SOL, BNB từ 12/2021):
  oi_arc (open interest), oi_usd_arc, taker_ratio_arc (mua/bán chủ động), ls_ratio_arc (tỷ lệ tài khoản long/short),
  top_ls_arc (long/short của tài khoản lớn).
Mọi đặc trưng ghép lùi (merge_asof) với tuổi tối đa 3 giờ -> không nhìn trước.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .features import _asof

COT_ARC = ["arc_oi_chg_24h", "arc_oi_chg_7d", "arc_oi_z_30d", "arc_taker_24h", "arc_ls", "arc_ls_chg_7d",
           "arc_top_ls", "arc_top_minus_all", "funding_z_90d"]


def them_dac_trung_arc(df: pd.DataFrame, db, symbol: str) -> pd.DataFrame:
    S = lambda name: db.load_series(f"{symbol}:{name}")   # noqa: E731
    df = df.copy()
    oi = _asof(df.index, S("oi_usd_arc"), 3)
    if oi.notna().mean() > 0.01:
        loi = np.log(oi.replace(0, np.nan))
        df["arc_oi_chg_24h"] = loi - loi.shift(24)
        df["arc_oi_chg_7d"] = loi - loi.shift(168)
        df["arc_oi_z_30d"] = (loi - loi.rolling(720, min_periods=240).mean()) / loi.rolling(720, min_periods=240).std()
        tk = _asof(df.index, S("taker_ratio_arc"), 3)
        df["arc_taker_24h"] = np.log(tk.clip(lower=1e-6)).rolling(24, min_periods=12).mean()
        ls = _asof(df.index, S("ls_ratio_arc"), 3)
        df["arc_ls"] = np.log(ls.clip(lower=1e-6))
        df["arc_ls_chg_7d"] = df["arc_ls"] - df["arc_ls"].shift(168)
        top = _asof(df.index, S("top_ls_arc"), 3)
        df["arc_top_ls"] = np.log(top.clip(lower=1e-6))
        df["arc_top_minus_all"] = df["arc_top_ls"] - df["arc_ls"]
    if "funding" in df:
        f = df["funding"]
        df["funding_z_90d"] = (f - f.rolling(2160, min_periods=500).mean()) / f.rolling(2160, min_periods=500).std()
    return df.replace([np.inf, -np.inf], np.nan)
