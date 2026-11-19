"""Kiểm thử phép kiểm định vùng thanh lý bằng dữ liệu giả.

Hai thị trường giả, cùng cơ chế giá–OI, chỉ khác một điều:
  NULL   — giá không quan tâm tới vùng thanh lý (β = 0)
  MAGNET — mỗi giờ giá trôi nhẹ về phía có nhiều thanh lý hơn trong ±5% (β > 0)
Phép kiểm định phải: (1) phát hiện hiệu ứng ở MAGNET, (2) không báo nhầm ở NULL.
"""
from __future__ import annotations

import math
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from . import liqmap, liqstudy
from .config import Config
from .db import DB


def simulate(db: DB, symbol: str, beta: float, hours: int = 24 * 540, seed: int = 11) -> None:
    rng = np.random.default_rng(seed)
    end = pd.Timestamp.utcnow().floor("h") - pd.Timedelta(hours=1)
    idx = pd.date_range(end=end, periods=hours, freq="h", tz="UTC").as_unit("ns")
    w, a, b = 2e-7, 0.06, 0.92
    s2 = w / (1 - a - b)
    m = liqmap.LiqMap(30000.0)
    c, oi, oi0, imb = 30000.0, 80000.0, 80000.0, 0.0
    O, H, L, C, OI, SH = (np.empty(hours) for _ in range(6))
    for t in range(hours):
        sig = math.sqrt(s2)
        e = rng.standard_t(5) / math.sqrt(5 / 3)
        r = beta * sig * imb + sig * e
        o = c
        c = o * math.exp(r)
        h = max(o, c) * math.exp(abs(rng.normal()) * 0.5 * sig)
        l = min(o, c) * math.exp(-abs(rng.normal()) * 0.5 * sig)
        s2 = w + a * (sig * e) ** 2 + b * s2
        share = 0.5 + 0.15 * math.tanh(e)
        il, ih = m._i(math.log(l)), m._i(math.log(h))
        liq = m.L[il:].sum() + m.S[:ih + 1].sum()        # thanh lý sẽ xảy ra ở nến này
        flow = oi * (0.03 * math.log(oi0 / oi) + 0.006 * rng.normal())
        oi = max(oi + flow - liq, 1000.0)
        f = m.step(h, l, c, oi, share)
        imb = f["liq_imb_5"]
        O[t], H[t], L[t], C[t], OI[t], SH[t] = o, h, l, c, oi, share
    vol = np.exp(rng.normal(7, 0.4, hours))
    db.upsert_klines(symbol, "1h", pd.DataFrame({
        "open_time": idx.asi8 // 1_000_000, "open": O, "high": H, "low": L, "close": C,
        "volume": vol, "quote_volume": vol * C, "taker_buy_base": vol * SH}))
    close_ms = idx.asi8 // 1_000_000 + 3_600_000
    db.upsert_series(f"{symbol}:oi_arc", list(zip(close_ms, OI)))
    db.upsert_series(f"{symbol}:taker_ratio_arc", list(zip(close_ms, SH / (1 - SH))))


def run_liq_selftest() -> dict:
    tmp = Path(tempfile.mkdtemp(prefix="btcf_liq_"))
    cfg = Config(db_path=tmp / "t.sqlite", model_dir=tmp / "m")
    db = DB(cfg.db_path)
    out = {}
    for name, beta in (("SIMNULLUSDT", 0.0), ("SIMMAGNETUSDT", 0.15)):
        print(f"   mô phỏng {name} (β = {beta}) …")
        simulate(db, name, beta)
        res = liqstudy.run_study(cfg, db, name, with_sensitivity=False, out_dir=tmp)
        out[name] = res
        for t in res["tests"]:
            print(f"     {t['test']:<52} {liqstudy._fmt_test(t)[0]:>14}  {t['verdict']}")
    # tái lập: chạy lại bản đồ từ dữ liệu đã lưu phải cho đúng đặc trưng đã dùng khi mô phỏng
    kl = db.load_klines("SIMMAGNETUSDT")
    f, _, _ = liqmap.compute(kl, db.load_series("SIMMAGNETUSDT:oi_arc"),
                             liqstudy.load_taker_share(db, "SIMMAGNETUSDT"))
    assert f["liq_imb_5"].notna().mean() > 0.99, "bản đồ thiếu dữ liệu"

    key = ("T2", "T3")
    mag = [t for t in out["SIMMAGNETUSDT"]["tests"] if t["test"].startswith(key)]
    nul = [t for t in out["SIMNULLUSDT"]["tests"] if t["test"].startswith(key)]
    assert all(t["estimate"] > t["null"] for t in mag), "MAGNET: hiệu ứng sai dấu"
    assert any(t["verdict"] == "Có bằng chứng" for t in mag), "MAGNET: không phát hiện được hiệu ứng"
    assert not any(t["verdict"] == "Có bằng chứng" for t in nul), "NULL: báo nhầm có hiệu ứng"
    t4 = [t for t in out["SIMNULLUSDT"]["tests"] if t["test"].startswith("T4")]
    assert not any(t["verdict"] == "Có bằng chứng" for t in t4), "NULL: T4 báo nhầm (chưa khử ảnh hưởng của biến động)"
    print(f"   báo cáo mẫu: {out['SIMMAGNETUSDT']['html']}")
    return out
