"""Dòng tiền ETF giao ngay BTC/ETH (Farside) và chỉ số on-chain BTC miễn phí (blockchain.info).

Cả hai là nguồn phụ: lỗi thì bỏ qua, hệ thống vẫn chạy với dữ liệu giá + phái sinh.
"""
from __future__ import annotations

import io
import logging
import re

import pandas as pd

from ..config import Config
from ..db import DB
from .http import get_json, get_text

log = logging.getLogger("btcf.etf_onchain")
FARSIDE = {
    "BTCUSDT": "https://farside.co.uk/bitcoin-etf-flow-all-data/",
    "ETHUSDT": "https://farside.co.uk/ethereum-etf-flow-all-data/",
}


def _num(x) -> float | None:
    s = str(x).strip().replace(",", "")
    if s in ("", "-", "nan", "None"):
        return None
    neg = s.startswith("(") and s.endswith(")")
    s = re.sub(r"[()$]", "", s)
    try:
        v = float(s)
    except ValueError:
        return None
    return -v if neg else v


def fetch_etf_flows(cfg: Config, db: DB, symbol: str) -> int:
    """Tổng dòng tiền ròng ETF (triệu USD/ngày), mốc = 00:00 UTC ngày hôm sau (tránh dùng sớm)."""
    url = FARSIDE.get(symbol)
    if not url:
        return 0
    try:
        tables = pd.read_html(io.StringIO(get_text(url)))
    except Exception as e:
        log.warning("Không lấy được dữ liệu ETF %s (%s) — bỏ qua", symbol, e)
        return 0
    pts = []
    for t in tables:
        cols = [str(c[-1] if isinstance(c, tuple) else c).strip() for c in t.columns]
        t.columns = cols
        if "Total" not in cols:
            continue
        for _, r in t.iterrows():
            d = pd.to_datetime(str(r[cols[0]]), format="%d %b %Y", errors="coerce", utc=True)
            v = _num(r["Total"])
            if pd.notna(d) and v is not None:
                pts.append((int((d + pd.Timedelta(days=1)).timestamp() * 1000), v))
    n = db.upsert_series(f"{symbol}:etf_flow", pts)
    log.info("ETF %s: %d ngày", symbol, n)
    return n


ONCHAIN = {"hash-rate": "oc_hashrate", "n-transactions": "oc_tx", "n-unique-addresses": "oc_addr"}


def fetch_onchain(cfg: Config, db: DB) -> int:
    """Chỉ cho BTC."""
    total = 0
    for chart, name in ONCHAIN.items():
        try:
            res = get_json(f"https://api.blockchain.info/charts/{chart}",
                           {"timespan": "all", "format": "json", "sampled": "false"})
            pts = [(int((v["x"] + 86400) * 1000), float(v["y"])) for v in res.get("values", [])]
            total += db.upsert_series(f"BTCUSDT:{name}", pts)
        except Exception as e:
            log.warning("On-chain %s lỗi (%s) — bỏ qua", chart, e)
    log.info("On-chain: +%d", total)
    return total
