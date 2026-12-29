"""Lưu trữ SQLite: nến, chuỗi số liệu phụ, dự báo, nhật ký cảnh báo.

Mọi mốc thời gian lưu dạng mili-giây UTC (giống Binance).
Chuỗi phụ đặt tên theo dạng "<SYMBOL>:<tên>", ví dụ "ETHUSDT:funding".
"""
from __future__ import annotations

import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path

import pandas as pd

log = logging.getLogger("btcf.db")
SCHEMA_VERSION = 2

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS klines (
    symbol TEXT, interval TEXT, open_time INTEGER,
    open REAL, high REAL, low REAL, close REAL,
    volume REAL, quote_volume REAL, taker_buy_base REAL,
    PRIMARY KEY (symbol, interval, open_time)
);
CREATE TABLE IF NOT EXISTS series (
    name TEXT, ts INTEGER, value REAL,
    PRIMARY KEY (name, ts)
);
CREATE TABLE IF NOT EXISTS forecasts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT DEFAULT 'BTCUSDT',
    created_ts INTEGER, horizon TEXT, target_ts INTEGER,
    price_now REAL, q05 REAL, q15 REAL, q50 REAL, q85 REAL, q95 REAL,
    p_up REAL, sigma_base REAL, model TEXT,
    actual REAL, hit70 INTEGER, hit90 INTEGER, up_correct INTEGER,
    pinball REAL, scored_ts INTEGER,
    UNIQUE (symbol, created_ts, horizon)
);
CREATE TABLE IF NOT EXISTS alerts_log (
    key TEXT PRIMARY KEY, ts INTEGER, kind TEXT, message TEXT
);
CREATE INDEX IF NOT EXISTS idx_forecasts_sym_hz_ts ON forecasts(symbol, horizon, created_ts);
"""

FC_COLS = ["symbol", "created_ts", "horizon", "target_ts", "price_now", "q05", "q15", "q50",
           "q85", "q95", "p_up", "sigma_base", "model", "actual", "hit70", "hit90", "up_correct",
           "pinball", "scored_ts"]


class DB:
    def __init__(self, path: str | Path):
        self.path = str(path)
        with self.conn() as c:
            c.execute("PRAGMA journal_mode=WAL")
            c.execute("PRAGMA synchronous=NORMAL")
            self._migrate(c)
            c.executescript(SCHEMA)
            c.execute("INSERT OR REPLACE INTO meta VALUES ('schema_version', ?)", (str(SCHEMA_VERSION),))

    @contextmanager
    def conn(self):
        c = sqlite3.connect(self.path, timeout=60)
        try:
            yield c
            c.commit()
        finally:
            c.close()

    # ---------- nâng cấp từ v1.0 ----------
    @staticmethod
    def _migrate(c: sqlite3.Connection) -> None:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "forecasts" not in tables:
            return
        cols = [r[1] for r in c.execute("PRAGMA table_info(forecasts)")]
        if "symbol" in cols:
            return
        log.info("Nâng cấp CSDL v1.0 -> v1.1 (thêm cột symbol, đổi tên chuỗi phụ sang BTCUSDT:...)")
        c.execute("ALTER TABLE forecasts RENAME TO forecasts_v1")
        c.executescript(SCHEMA)
        old = [x for x in FC_COLS if x != "symbol"]
        c.execute(f"INSERT INTO forecasts (symbol,{','.join(old)}) "
                  f"SELECT 'BTCUSDT',{','.join(old)} FROM forecasts_v1")
        c.execute("DROP TABLE forecasts_v1")
        c.execute("UPDATE series SET name = 'BTCUSDT:' || name WHERE instr(name, ':') = 0")

    # ---------- nến ----------
    def upsert_klines(self, symbol: str, interval: str, df: pd.DataFrame) -> int:
        if df is None or df.empty:
            return 0
        rows = [
            (symbol, interval, int(r.open_time), r.open, r.high, r.low, r.close,
             r.volume, r.quote_volume, r.taker_buy_base)
            for r in df.itertuples()
        ]
        with self.conn() as c:
            c.executemany("INSERT OR REPLACE INTO klines VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
        return len(rows)

    def last_kline_time(self, symbol: str, interval: str) -> int | None:
        with self.conn() as c:
            r = c.execute("SELECT MAX(open_time) FROM klines WHERE symbol=? AND interval=?",
                          (symbol, interval)).fetchone()
        return r[0] if r and r[0] is not None else None

    def load_klines(self, symbol: str, interval: str = "1h") -> pd.DataFrame:
        with self.conn() as c:
            df = pd.read_sql_query(
                "SELECT open_time, open, high, low, close, volume, quote_volume, taker_buy_base "
                "FROM klines WHERE symbol=? AND interval=? ORDER BY open_time",
                c, params=(symbol, interval))
        df.index = pd.DatetimeIndex(pd.to_datetime(df["open_time"], unit="ms", utc=True)).as_unit("ns")
        return df

    def kline_symbols(self) -> list[str]:
        with self.conn() as c:
            return [r[0] for r in c.execute("SELECT DISTINCT symbol FROM klines")]

    # ---------- chuỗi phụ ----------
    def upsert_series(self, name: str, points: list[tuple[int, float]]) -> int:
        pts = [(name, int(t), float(v)) for t, v in points if v is not None and v == v]
        if not pts:
            return 0
        with self.conn() as c:
            c.executemany("INSERT OR REPLACE INTO series VALUES (?,?,?)", pts)
        return len(pts)

    def last_series_time(self, name: str) -> int | None:
        with self.conn() as c:
            r = c.execute("SELECT MAX(ts) FROM series WHERE name=?", (name,)).fetchone()
        return r[0] if r and r[0] is not None else None

    def load_series(self, name: str) -> pd.Series:
        with self.conn() as c:
            df = pd.read_sql_query("SELECT ts, value FROM series WHERE name=? ORDER BY ts",
                                   c, params=(name,))
        idx = pd.DatetimeIndex(pd.to_datetime(df["ts"], unit="ms", utc=True)).as_unit("ns")
        s = pd.Series(df["value"].values, index=idx, name=name)
        return s[~s.index.duplicated(keep="last")]

    # ---------- dự báo ----------
    def save_forecast(self, row: dict) -> None:
        cols = FC_COLS[:13]
        with self.conn() as c:
            c.execute(
                f"INSERT OR REPLACE INTO forecasts ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                [row[k] for k in cols])

    def load_forecasts(self, scored: bool | None = None, symbol: str | None = None) -> pd.DataFrame:
        where, params = [], []
        if scored is True:
            where.append("actual IS NOT NULL")
        elif scored is False:
            where.append("actual IS NULL")
        if symbol:
            where.append("symbol=?")
            params.append(symbol)
        q = "SELECT * FROM forecasts" + (" WHERE " + " AND ".join(where) if where else "")
        with self.conn() as c:
            return pd.read_sql_query(q + " ORDER BY created_ts", c, params=params)

    def latest_forecasts(self, symbol: str | None = None) -> pd.DataFrame:
        q = ("SELECT f.* FROM forecasts f JOIN (SELECT symbol, horizon, MAX(created_ts) m FROM forecasts "
             "GROUP BY symbol, horizon) x ON f.symbol=x.symbol AND f.horizon=x.horizon AND f.created_ts=x.m")
        params = []
        if symbol:
            q += " WHERE f.symbol=?"
            params.append(symbol)
        with self.conn() as c:
            return pd.read_sql_query(q, c, params=params)

    def update_score(self, fid: int, vals: dict) -> None:
        sets = ",".join(f"{k}=?" for k in vals)
        with self.conn() as c:
            c.execute(f"UPDATE forecasts SET {sets} WHERE id=?", [*vals.values(), fid])

    # ---------- cảnh báo ----------
    def alert_sent(self, key: str) -> bool:
        with self.conn() as c:
            return c.execute("SELECT 1 FROM alerts_log WHERE key=?", (key,)).fetchone() is not None

    def log_alert(self, key: str, ts: int, kind: str, message: str) -> None:
        with self.conn() as c:
            c.execute("INSERT OR IGNORE INTO alerts_log VALUES (?,?,?,?)", (key, ts, kind, message))
