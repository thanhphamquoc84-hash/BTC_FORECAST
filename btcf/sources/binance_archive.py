"""Lịch sử Open Interest, tỷ lệ Long/Short, taker buy/sell nhiều năm từ kho dữ liệu công khai
data.binance.vision (file metrics hằng ngày của hợp đồng USDⓈ-M).

API thường của Binance chỉ giữ 30 ngày Open Interest; kho này giữ từ khi Binance bắt đầu công bố
(khoảng cuối 2021 với BTCUSDT). Mỗi ngày một file zip chứa CSV, các cột gồm:
create_time, symbol, sum_open_interest, sum_open_interest_value,
count_toptrader_long_short_ratio, sum_toptrader_long_short_ratio,
count_long_short_ratio, sum_taker_long_short_vol_ratio

Dữ liệu được gộp theo giờ, mốc = giờ đóng nến (làm tròn lên), để khớp với bảng đặc trưng.
"""
from __future__ import annotations

import io
import logging
import time
import zipfile
from datetime import date, timedelta

import pandas as pd

from ..config import Config
from ..db import DB
from .http import get_bytes

log = logging.getLogger("btcf.archive")
BASE = "https://data.binance.vision/data/futures/um/daily/metrics/{s}/{s}-metrics-{d}.zip"
SERIES = {  # cột CSV -> (tên chuỗi, cách gộp theo giờ)
    "sum_open_interest": ("oi_arc", "last"),
    "sum_open_interest_value": ("oi_usd_arc", "last"),
    "sum_taker_long_short_vol_ratio": ("taker_ratio_arc", "mean"),
    "count_long_short_ratio": ("ls_ratio_arc", "mean"),
    "sum_toptrader_long_short_ratio": ("top_ls_arc", "mean"),
}


def _download_day(symbol: str, d: date) -> pd.DataFrame | None:
    raw = get_bytes(BASE.format(s=symbol, d=d.isoformat()))
    if raw is None:
        return None
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        name = z.namelist()[0]
        df = pd.read_csv(z.open(name))
    return df


def parse_metrics(df: pd.DataFrame) -> dict[str, list[tuple[int, float]]]:
    """CSV metrics (mọi tần suất) -> {tên chuỗi: [(ms giờ đóng nến, giá trị)]}"""
    t = pd.to_datetime(df["create_time"], utc=True, errors="coerce")
    df = df.assign(_h=t.dt.ceil("h")).dropna(subset=["_h"]).sort_values("_h")
    out = {}
    for col, (name, how) in SERIES.items():
        if col not in df:
            continue
        v = pd.to_numeric(df[col], errors="coerce")
        g = v.groupby(df["_h"]).agg(how).dropna()
        out[name] = [(int(ts.value // 1_000_000), float(x)) for ts, x in g.items()]
    return out


def _first_available(symbol: str, start: date, end: date) -> date | None:
    """Dò theo tháng để không phải gọi hàng trăm ngày 404 trước khi có dữ liệu."""
    m = date(start.year, start.month, 1)
    prev = None
    while m <= end:
        if _download_day(symbol, m) is not None:
            if prev is None:
                return m
            d = prev                       # tìm chính xác trong tháng trước
            while d < m:
                if _download_day(symbol, d) is not None:
                    return d
                d += timedelta(days=1)
            return m
        prev = m
        m = date(m.year + (m.month == 12), m.month % 12 + 1, 1)
        time.sleep(0.1)
    return None


def fetch_metrics_archive(cfg: Config, db: DB, symbol: str, max_days: int | None = None) -> int:
    """Tải tăng dần các ngày còn thiếu. Kho thường trễ 1–2 ngày."""
    name0 = f"{symbol}:oi_arc"
    last = db.last_series_time(name0)
    end = date.today() - timedelta(days=1)
    if last:
        d = (pd.Timestamp(last, unit="ms", tz="UTC") - pd.Timedelta(hours=1)).date() + timedelta(days=1)
    else:
        d = _first_available(symbol, pd.Timestamp(cfg.history_start).date(), end)
        if d is None:
            log.info("%s: không có dữ liệu metrics trên data.binance.vision", symbol)
            return 0
        log.info("%s: metrics bắt đầu từ %s", symbol, d)
    n_days, n_pts, misses = 0, 0, 0
    while d <= end and (max_days is None or n_days < max_days):
        try:
            df = _download_day(symbol, d)
        except Exception as e:
            log.warning("%s %s: %s", symbol, d, e)
            df = None
        if df is None:
            misses += 1
            if misses > 5 and d >= end - timedelta(days=3):
                break                       # ngày gần nhất chưa được công bố
        else:
            for name, pts in parse_metrics(df).items():
                n_pts += db.upsert_series(f"{symbol}:{name}", pts)
            n_days += 1
        d += timedelta(days=1)
        time.sleep(0.05)
    log.info("%s metrics: +%d ngày (%d điểm)", symbol, n_days, n_pts)
    return n_days


def load_oi_hourly(db: DB, symbol: str) -> pd.Series:
    """OI (đơn vị coin) theo giờ: kho lưu trữ, nối thêm phần gần nhất từ API 30 ngày."""
    arc = db.load_series(f"{symbol}:oi_arc")
    api = db.load_series(f"{symbol}:oi")
    if not api.empty:
        api = api.copy()
        api.index = api.index.ceil("h")
        api = api[~api.index.duplicated(keep="last")]
    if arc.empty:
        return api
    if api.empty:
        return arc
    return pd.concat([arc, api[api.index > arc.index.max()]]).sort_index()


def load_taker_share(db: DB, symbol: str) -> pd.Series:
    """Tỷ phần mua chủ động trên futures = r / (1 + r), r = taker buy/sell volume ratio."""
    r = db.load_series(f"{symbol}:taker_ratio_arc")
    return (r / (1 + r)).clip(0.05, 0.95) if not r.empty else r

