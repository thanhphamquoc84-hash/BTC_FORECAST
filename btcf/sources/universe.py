"""Chọn danh sách coin: watchlist + top N vốn hóa (CoinGecko), chỉ giữ coin có cặp USDT trên Binance Spot.

Loại stablecoin, vàng token hóa, token bọc/staking (WBTC, stETH...) vì giá của chúng chỉ đi theo tài sản gốc.
Danh sách được lưu vào data/universe.json và làm mới mỗi 7 ngày.
"""
from __future__ import annotations

import json
import logging
import time

from ..config import Config
from .binance import spot_symbols, top_by_volume
from .http import get_json

log = logging.getLogger("btcf.universe")

EXCLUDE = {
    # stablecoin
    "USDT", "USDC", "DAI", "FDUSD", "TUSD", "USDE", "USDS", "PYUSD", "USD1", "BUSD", "USDD", "FRAX",
    "EURC", "RLUSD", "USDG", "USDTB", "USD0", "GHO", "CRVUSD", "LUSD", "SUSDE", "SUSDS", "BFUSD", "USDF", "USDP",
    "EUR", "AEUR", "EURI", "XUSD", "USDX",
    # vàng token hóa
    "PAXG", "XAUT",
    # token bọc / staking / LST
    "WBTC", "WETH", "STETH", "WSTETH", "WEETH", "EETH", "CBBTC", "BTCB", "RETH", "JITOSOL", "MSOL",
    "BNSOL", "LSETH", "METH", "WBETH", "SOLVBTC", "LBTC", "CBETH", "OSETH", "RSETH", "EZETH", "WBNB",
    "WTRX", "STSOL", "BBSOL", "TBTC", "SAVAX", "STKAITO", "WHYPE", "KHYPE",
}


def _from_coingecko(n: int, tradable: set[str]) -> list[dict]:
    out = []
    for page in (1, 2):
        data = get_json("https://api.coingecko.com/api/v3/coins/markets",
                        {"vs_currency": "usd", "order": "market_cap_desc", "per_page": 100, "page": page})
        for c in data or []:
            sym = c["symbol"].upper()
            pair = f"{sym}USDT"
            if sym in EXCLUDE or pair not in tradable or any(o["symbol"] == pair for o in out):
                continue
            out.append({"symbol": pair, "name": c.get("name", sym), "rank": c.get("market_cap_rank")})
            if len(out) >= n:
                return out
        time.sleep(2)
    return out


def get_universe(cfg: Config, refresh: bool = False) -> list[dict]:
    """Trả về danh sách [{symbol, name, rank}], watchlist đứng đầu."""
    path = cfg.db_path.parent / "universe.json"
    if path.exists() and not refresh:
        d = json.loads(path.read_text(encoding="utf-8"))
        if time.time() - d.get("ts", 0) < 7 * 86400 and d.get("size") == cfg.universe_size:
            return _merge(cfg, d["coins"])
    coins = []
    if cfg.universe_size > 0:
        tradable = spot_symbols(cfg)
        try:
            coins = _from_coingecko(cfg.universe_size, tradable)
            log.info("Top %d vốn hóa (CoinGecko): %s", len(coins), ", ".join(c["symbol"][:-4] for c in coins))
        except Exception as e:
            log.warning("CoinGecko lỗi (%s) — dùng top khối lượng Binance thay thế", e)
            syms = [s for s in top_by_volume(cfg, cfg.universe_size)
                    if s in tradable and s[:-4] not in EXCLUDE][: cfg.universe_size]
            coins = [{"symbol": s, "name": s[:-4], "rank": None} for s in syms]
        path.write_text(json.dumps({"ts": time.time(), "size": cfg.universe_size, "coins": coins},
                                   ensure_ascii=False, indent=1), encoding="utf-8")
    return _merge(cfg, coins)


def _merge(cfg: Config, coins: list[dict]) -> list[dict]:
    seen, out = set(), []
    for s in cfg.watchlist:
        info = next((c for c in coins if c["symbol"] == s), {"symbol": s, "name": s[:-4], "rank": None})
        out.append({**info, "watch": True})
        seen.add(s)
    out += [{**c, "watch": False} for c in coins if c["symbol"] not in seen]
    return out
