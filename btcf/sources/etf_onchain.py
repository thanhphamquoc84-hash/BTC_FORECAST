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


NGAY_CHO = 5      # phiên trong 5 ngày gần nhất phải đủ số của các quỹ mới được lưu


def loc_phien(t: pd.DataFrame, now: pd.Timestamp) -> tuple[list[tuple[int, float]], list[int]]:
    """Bảng Farside -> (điểm đủ số, mốc phiên chưa đủ số). Mốc = 00:00 UTC ngày hôm sau (tránh dùng sớm).

    Farside điền dần từng quỹ trong nhiều giờ sau phiên và vẫn cộng "Total" của phần đã có (hoặc ghi 0.0 khi chưa quỹ nào
    báo). Phiên gần đây còn quỹ ghi "-" trong khi phiên đủ số liền trước quỹ đó có số -> chưa đủ, chờ lần lấy sau.
    Phiên cũ hơn NGAY_CHO ngày: nhận nguyên Total (quỹ chưa ra mắt / đã đóng, ngày lễ Mỹ ghi "-" vĩnh viễn).
    """
    quy = [c for c in t.columns[1:] if c != "Total"]
    du, thieu, co_so = [], [], set()
    for _, r in t.iterrows():
        d = pd.to_datetime(str(r[t.columns[0]]), format="%d %b %Y", errors="coerce", utc=True)
        v = _num(r["Total"])
        if pd.isna(d) or v is None:
            continue
        moc = int((d + pd.Timedelta(days=1)).timestamp() * 1000)
        nay = {c for c in quy if _num(r[c]) is not None}
        if now - d <= pd.Timedelta(days=NGAY_CHO) and (not nay or co_so - nay):
            thieu.append(moc)
            continue
        du.append((moc, v))
        if nay:
            co_so = nay
    return du, thieu


def etf_da_cu(db: DB, symbol: str, now: pd.Timestamp | None = None) -> bool:
    """True nếu phiên Mỹ gần nhất đã kết thúc (thứ 2–6, tính đến 00:00 UTC hôm sau) mà chưa có số."""
    now = now or pd.Timestamp.now(tz="UTC")
    d = now.normalize() - pd.Timedelta(days=1)
    while d.dayofweek >= 5:
        d -= pd.Timedelta(days=1)
    cuoi = db.last_series_time(f"{symbol}:etf_flow")
    return cuoi is None or cuoi < int((d + pd.Timedelta(days=1)).timestamp() * 1000)


def fetch_etf_flows(cfg: Config, db: DB, symbol: str) -> int:
    """Tổng dòng tiền ròng ETF (triệu USD/ngày); chỉ lưu phiên đã đủ số, xem loc_phien."""
    url = FARSIDE.get(symbol)
    if not url:
        return 0
    try:
        tables = pd.read_html(io.StringIO(get_text(url)))
    except Exception as e:
        log.warning("Không lấy được dữ liệu ETF %s (%s) — bỏ qua", symbol, e)
        return 0
    pts, thieu = [], []
    for t in tables:
        t.columns = [str(c[-1] if isinstance(c, tuple) else c).strip() for c in t.columns]
        if "Total" not in t.columns:
            continue
        a, b = loc_phien(t, pd.Timestamp.now(tz="UTC"))
        pts += a
        thieu += b
    n = db.upsert_series(f"{symbol}:etf_flow", pts)
    if pts and thieu:                               # bỏ số dở dang bản cũ đã lưu
        with db.conn() as c:
            c.executemany("DELETE FROM series WHERE name=? AND ts=?", [(f"{symbol}:etf_flow", m) for m in thieu])
    log.info("ETF %s: %d ngày%s", symbol, n, f", {len(thieu)} phiên chưa đủ số" if thieu else "")
    return n


ONCHAIN = {"hash-rate": "oc_hashrate", "n-transactions": "oc_tx", "n-unique-addresses": "oc_addr"}
# Dự phòng khi blockchain.info ngừng cập nhật (từ 09/12/2026). Đối chiếu 1.070 ngày: hashrate lệch < 1%, số giao dịch lệch ~1%.
# Số địa chỉ KHÔNG ghép: Coin Metrics đếm theo định nghĩa khác (cao hơn ~37%), nối vào sẽ tạo bước nhảy giả.
DU_PHONG = {"HashRate": "oc_hashrate", "TxCnt": "oc_tx"}
COINMETRICS = "https://community-api.coinmetrics.io/v4/timeseries/asset-metrics"
KHOA_THU, THU_LAI_GIO = "onchain_lan_thu", 6


def onchain_can_lay(db: DB, now: pd.Timestamp | None = None) -> bool:
    """True nếu còn chuỗi thiếu ngày UTC vừa đóng và lần thử trước đã quá THU_LAI_GIO giờ."""
    now = now or pd.Timestamp.now(tz="UTC")
    can = int(now.normalize().timestamp() * 1000)
    if all((db.last_series_time(f"BTCUSDT:{n}") or 0) >= can for n in DU_PHONG.values()):
        return False
    with db.conn() as c:
        r = c.execute("SELECT value FROM meta WHERE key=?", (KHOA_THU,)).fetchone()
    return not r or now.timestamp() - float(r[0]) >= THU_LAI_GIO * 3600


def _du_phong(db: DB, cuoi: dict[str, int]) -> int:
    """Điền các ngày SAU điểm cuối của blockchain.info bằng Coin Metrics (không ghi đè số gốc)."""
    tu = pd.Timestamp(min(cuoi.values()), unit="ms") - pd.Timedelta(days=1)
    res = get_json(COINMETRICS, {"assets": "btc", "metrics": ",".join(DU_PHONG), "frequency": "1d",
                                 "start_time": tu.strftime("%Y-%m-%d"), "page_size": 10000}, retries=2)
    n = 0
    for ma, ten in DU_PHONG.items():
        pts = []
        for r in res.get("data", []):
            t = int((pd.Timestamp(r["time"]) + pd.Timedelta(days=1)).timestamp() * 1000)
            if r.get(ma) is not None and t > cuoi[ten]:
                pts.append((t, float(r[ma])))
        n += db.upsert_series(f"BTCUSDT:{ten}", pts)
    return n


def fetch_onchain(cfg: Config, db: DB) -> int:
    """Chỉ cho BTC. Nguồn chính blockchain.info; thiếu ngày mới nhất thì điền bằng Coin Metrics."""
    with db.conn() as c:
        c.execute("INSERT OR REPLACE INTO meta VALUES (?,?)", (KHOA_THU, str(pd.Timestamp.now(tz="UTC").timestamp())))
    total, cuoi = 0, {}
    for chart, name in ONCHAIN.items():
        try:
            res = get_json(f"https://api.blockchain.info/charts/{chart}",
                           {"timespan": "all", "format": "json", "sampled": "false"}, retries=2)
            pts = [(int((v["x"] + 86400) * 1000), float(v["y"])) for v in res.get("values", [])]
            total += db.upsert_series(f"BTCUSDT:{name}", pts)
            if pts:
                cuoi[name] = max(t for t, _ in pts)
        except Exception as e:
            log.warning("On-chain %s lỗi (%s) — bỏ qua", chart, e)
    for name in DU_PHONG.values():                  # nguồn chính lỗi hẳn: nối tiếp từ điểm cuối đã lưu
        cuoi.setdefault(name, db.last_series_time(f"BTCUSDT:{name}") or 0)
    han = int(pd.Timestamp.now(tz="UTC").normalize().timestamp() * 1000)
    if 0 < min(cuoi[n] for n in DU_PHONG.values()) < han:
        try:
            n = _du_phong(db, {k: cuoi[k] for k in DU_PHONG.values()})
            total += n
            log.info("On-chain: nguồn chính chậm, điền %d điểm từ Coin Metrics", n)
        except Exception as e:
            log.warning("On-chain dự phòng lỗi (%s) — bỏ qua", e)
    log.info("On-chain: +%d", total)
    return total
