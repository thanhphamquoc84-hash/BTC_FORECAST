"""Dữ liệu quyền chọn Deribit cho BTC và ETH: chỉ số DVOL (IV 30 ngày), Put/Call, max pain."""
from __future__ import annotations

import logging
import re
import time
from collections import defaultdict
from datetime import datetime, timezone

import pandas as pd

from ..config import Config
from ..db import DB
from .http import get_json

log = logging.getLogger("btcf.deribit")
DVOL_START = "2021-03-24"   # DVOL bắt đầu có dữ liệu
SUPPORTED = {"BTCUSDT": "BTC", "ETHUSDT": "ETH"}


def fetch_dvol(cfg: Config, db: DB, symbol: str) -> int:
    cur = SUPPORTED.get(symbol)
    if not cur:
        return 0
    name = f"{symbol}:dvol"
    last = db.last_series_time(name)
    start = (last + 3_600_000) if last else int(pd.Timestamp(DVOL_START, tz="UTC").timestamp() * 1000)
    now = int(time.time() * 1000)
    chunk = 1000 * 3_600_000
    total = 0
    while start < now:
        end = min(start + chunk, now)
        res = get_json(cfg.deribit + "/api/v2/public/get_volatility_index_data",
                       {"currency": cur, "start_timestamp": start, "end_timestamp": end, "resolution": "3600"})
        pts = [(p[0], p[4]) for p in (res.get("result", {}).get("data") or [])]
        total += db.upsert_series(name, pts)
        start = end + 1
        time.sleep(0.2)
    log.info("%s DVOL: +%d", symbol, total)
    return total


_INSTR = re.compile(r"(BTC|ETH)-(\d{1,2}[A-Z]{3}\d{2})-(\d+)-([CP])")


def _parse_expiry(code: str) -> datetime:
    return datetime.strptime(code, "%d%b%y").replace(hour=8, tzinfo=timezone.utc)


def _max_pain(strikes: dict) -> float:
    """strikes: {strike: {"C": oi, "P": oi}} -> giá tất toán làm tổng giá trị nội tại nhỏ nhất."""
    best, best_k = None, None
    for s in sorted(strikes):
        pay = sum(v["C"] * max(s - k, 0) + v["P"] * max(k - s, 0) for k, v in strikes.items())
        if best is None or pay < best:
            best, best_k = pay, s
    return float(best_k)


def fetch_options_snapshot(cfg: Config, db: DB, symbol: str) -> dict:
    """Chụp nhanh quyền chọn: PCR toàn thị trường, PCR + max pain kỳ lớn nhất trong 45 ngày."""
    cur = SUPPORTED.get(symbol)
    if not cur:
        return {}
    res = get_json(cfg.deribit + "/api/v2/public/get_book_summary_by_currency",
                   {"currency": cur, "kind": "option"})
    now = datetime.now(timezone.utc)
    by_exp = defaultdict(lambda: defaultdict(lambda: {"C": 0.0, "P": 0.0}))
    tot = {"C": 0.0, "P": 0.0}
    for it in res.get("result") or []:
        m = _INSTR.match(it.get("instrument_name", ""))
        if not m:
            continue
        exp, k, cp = m.group(2), float(m.group(3)), m.group(4)
        oi = float(it.get("open_interest") or 0)
        by_exp[exp][k][cp] += oi
        tot[cp] += oi
    cands = []
    for exp, strikes in by_exp.items():
        dt = _parse_expiry(exp)
        if 0 < (dt - now).total_seconds() < 45 * 86400:
            cands.append((sum(v["C"] + v["P"] for v in strikes.values()), dt, exp))
    out = {"pcr_all": tot["P"] / tot["C"] if tot["C"] else None}
    if cands:
        oi, dt, exp = max(cands)
        st = by_exp[exp]
        c = sum(v["C"] for v in st.values())
        p = sum(v["P"] for v in st.values())
        out.update(major_expiry_ts=dt.timestamp() * 1000, major_oi=oi,
                   major_pcr=p / c if c else None, major_maxpain=_max_pain(st))
    ts = int(now.replace(minute=0, second=0, microsecond=0).timestamp() * 1000)
    for k, v in out.items():
        if v is not None:
            db.upsert_series(f"{symbol}:{k}", [(ts, v)])
    return out
