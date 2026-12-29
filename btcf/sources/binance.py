"""Dữ liệu Binance: nến giao ngay, funding, open interest, tỷ lệ Long/Short, giá hiện tại."""
from __future__ import annotations

import logging
import time

import pandas as pd

from ..config import Config
from ..db import DB
from .http import get_json

log = logging.getLogger("btcf.binance")
INTERVAL_MS = {"1h": 3_600_000, "1d": 86_400_000}
_cache: dict = {}


def _spot_get(cfg: Config, path: str, params: dict | None = None):
    try:
        return get_json(cfg.binance_spot + path, params)
    except Exception as e:
        log.warning("api.binance.com lỗi (%s) — chuyển sang %s", e, cfg.binance_spot_fallback)
        return get_json(cfg.binance_spot_fallback + path, params)


def _cached(key: str, ttl: int, fn):
    v = _cache.get(key)
    if v and time.time() - v[0] < ttl:
        return v[1]
    val = fn()
    _cache[key] = (time.time(), val)
    return val


def spot_symbols(cfg: Config) -> set[str]:
    """Các cặp USDT đang giao dịch trên Binance Spot."""
    def load():
        info = _spot_get(cfg, "/api/v3/exchangeInfo", {"permissions": "SPOT"})
        return {s["symbol"] for s in info["symbols"]
                if s["status"] == "TRADING" and s["quoteAsset"] == "USDT"}
    return _cached("spot", 6 * 3600, load)


def futures_symbols(cfg: Config) -> set[str]:
    """Các hợp đồng vĩnh cửu USDT-M đang giao dịch."""
    def load():
        try:
            info = get_json(cfg.binance_futures + "/fapi/v1/exchangeInfo")
            return {s["symbol"] for s in info["symbols"]
                    if s.get("contractType") == "PERPETUAL" and s.get("status") == "TRADING"}
        except Exception as e:
            log.warning("Không đọc được danh sách futures: %s", e)
            return set()
    return _cached("fut", 6 * 3600, load)


def fetch_klines(cfg: Config, db: DB, symbol: str, interval: str = "1h") -> int:
    """Tải nến từ lần lưu cuối (hoặc từ history_start / ngày niêm yết) đến hiện tại."""
    step = INTERVAL_MS[interval]
    last = db.last_kline_time(symbol, interval)
    start = (last + step) if last else int(pd.Timestamp(cfg.history_start, tz="UTC").timestamp() * 1000)
    now = int(time.time() * 1000)
    total = 0
    while start < now:
        data = _spot_get(cfg, "/api/v3/klines",
                         {"symbol": symbol, "interval": interval, "startTime": start, "limit": 1000})
        if not data:
            break
        df = pd.DataFrame(data, columns=["open_time", "open", "high", "low", "close", "volume", "close_time",
                                         "quote_volume", "trades", "taker_buy_base", "taker_buy_quote", "x"])
        df = df[["open_time", "open", "high", "low", "close", "volume", "quote_volume", "taker_buy_base"]]
        df = df.astype({c: float for c in df.columns if c != "open_time"})
        df = df[df["open_time"] + step <= now]          # bỏ nến chưa đóng
        total += db.upsert_klines(symbol, interval, df)
        if len(data) < 1000:
            break
        start = int(data[-1][0]) + step
        time.sleep(0.2)
    log.info("%s nến %s: +%d", symbol, interval, total)
    return total


def fetch_funding(cfg: Config, db: DB, symbol: str) -> int:
    if symbol not in futures_symbols(cfg):
        return 0
    name = f"{symbol}:funding"
    last = db.last_series_time(name)
    start = (last + 1) if last else int(pd.Timestamp(cfg.history_start, tz="UTC").timestamp() * 1000)
    total = 0
    while True:
        data = get_json(cfg.binance_futures + "/fapi/v1/fundingRate",
                        {"symbol": symbol, "startTime": start, "limit": 1000})
        if not data:
            break
        total += db.upsert_series(name, [(d["fundingTime"], float(d["fundingRate"])) for d in data])
        if len(data) < 1000:
            break
        start = int(data[-1]["fundingTime"]) + 1
        time.sleep(0.2)
    return total


def fetch_futures_stats(cfg: Config, db: DB, symbol: str) -> int:
    """Open interest và tỷ lệ Long/Short — Binance chỉ giữ 30 ngày, nên chạy hằng giờ để tích lũy."""
    if symbol not in futures_symbols(cfg):
        return 0
    total = 0
    oi = get_json(cfg.binance_futures + "/futures/data/openInterestHist",
                  {"symbol": symbol, "period": "1h", "limit": 500})
    total += db.upsert_series(f"{symbol}:oi", [(d["timestamp"], float(d["sumOpenInterest"])) for d in oi or []])
    ls = get_json(cfg.binance_futures + "/futures/data/globalLongShortAccountRatio",
                  {"symbol": symbol, "period": "1h", "limit": 500})
    total += db.upsert_series(f"{symbol}:ls_ratio", [(d["timestamp"], float(d["longShortRatio"])) for d in ls or []])
    # Them (29/12/2026): ty le Long/Short cua top trader + luc mua/ban chu dong - cung chi giu 30 ngay tren Binance
    them = (("topLongShortPositionRatio", "ls_top_vt", "longShortRatio"),
            ("topLongShortAccountRatio", "ls_top_tk", "longShortRatio"),
            ("takerlongshortRatio", "taker_ratio", "buySellRatio"))
    for duong, ten, truong in them:
        try:
            ds = get_json(cfg.binance_futures + "/futures/data/" + duong, {"symbol": symbol, "period": "1h", "limit": 500})
            total += db.upsert_series(f"{symbol}:{ten}", [(d["timestamp"], float(d[truong])) for d in ds or []])
        except Exception:      # 1 chuoi loi khong lam hong ca lan cap nhat
            pass
    return total


def latest_prices(cfg: Config) -> dict[str, float]:
    """Giá hiện tại của mọi cặp (1 lần gọi)."""
    data = _spot_get(cfg, "/api/v3/ticker/price")
    return {d["symbol"]: float(d["price"]) for d in data}


def top_by_volume(cfg: Config, n: int) -> list[str]:
    """Dự phòng khi không lấy được vốn hóa: xếp theo khối lượng 24h (USDT)."""
    data = _spot_get(cfg, "/api/v3/ticker/24hr")
    rows = [(float(d["quoteVolume"]), d["symbol"]) for d in data if d["symbol"].endswith("USDT")]
    return [s for _, s in sorted(rows, reverse=True)][: n * 2]
