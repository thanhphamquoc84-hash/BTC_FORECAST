"""Kiểm thử module sức mạnh so với BTC bằng dữ liệu giả.

1. Bẫy beta: BTC tăng 40% trong 30 ngày cuối. Coin beta cao "hơn BTC" rất nhiều về lợi nhuận thô, nhưng
   không có sức mạnh riêng → thứ hạng (theo alpha) không được thiên về coin beta cao.
2. Phát hiện động lượng thật: thị trường giả có alpha bền (coin mạnh mạnh tiếp) → kiểm định phải thấy.
3. Không báo nhầm: thị trường giả không có alpha → không khung nào được kết luận chắc chắn.
4. Không nhìn trước: bảng tính tại t trên dữ liệu bị cắt = bảng tại t trên dữ liệu đầy đủ.
"""
from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from . import rs, rsstudy
from .db import DB


def simulate(db: DB, n_coins: int, hours: int, momentum: bool, seed: int, btc_rally: bool = False,
             idio: float = 0.007):
    rng = np.random.default_rng(seed)
    end = pd.Timestamp.utcnow().floor("h") - pd.Timedelta(hours=1)
    idx = pd.date_range(end=end, periods=hours, freq="h", tz="UTC").as_unit("ns")
    s2, w, a, b = 3e-5, 2e-7, 0.06, 0.92
    s2 = w / (1 - a - b)
    rb = np.empty(hours)
    for t in range(hours):
        sig = np.sqrt(s2)
        e = rng.standard_t(5) / np.sqrt(5 / 3)
        rb[t] = sig * e
        s2 = w + a * (sig * e) ** 2 + b * s2
    if btc_rally:
        rb[-720:] += np.log(1.4) / 720                       # BTC +40% trong 30 ngày cuối
    series = {"BTCUSDT": rb}
    betas = {}
    for i in range(n_coins):
        beta = rng.uniform(0.6, 2.0)
        alpha = np.zeros(hours)
        if momentum:
            phi = 0.9995                                    # alpha bền ~ vài tuần
            x = 0.0
            for t in range(hours):
                x = phi * x + rng.normal(0, 0.000005)
                alpha[t] = x
        r = beta * rb + alpha + rng.normal(0, idio, hours)
        s = f"C{i:02d}USDT"
        series[s] = r
        betas[s] = beta
    for s, r in series.items():
        c = 100 * np.exp(np.cumsum(r))
        vol = np.exp(rng.normal(8, 0.3)) * np.ones(hours)
        db.upsert_klines(s, "1h", pd.DataFrame({
            "open_time": idx.asi8 // 1_000_000, "open": c, "high": c, "low": c, "close": c,
            "volume": vol, "quote_volume": vol * c, "taker_buy_base": vol / 2}))
    return [s for s in series if s != "BTCUSDT"], betas


def run_rs_selftest() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="btcf_rs_"))

    print("   1) Bẫy beta: BTC +40% trong 30 ngày, không coin nào có sức mạnh riêng …")
    db = DB(tmp / "beta.sqlite")
    syms, betas = simulate(db, 30, 24 * 120, momentum=False, seed=1, btc_rally=True, idio=0.003)
    P, V = rs.load_panel(db, syms)
    snap = rs.snapshot(P, V, 50)
    b = snap["symbol"].map(betas)
    c_raw = pd.Series(b).corr(snap["raw_1m"], method="spearman")
    c_pct = pd.Series(b).corr(snap["pct_1m"], method="spearman")
    print(f"      tương quan beta với lợi nhuận thô so với BTC: {c_raw:+.2f} · với thứ hạng sức mạnh: {c_pct:+.2f}")
    assert c_raw > 0.6 and abs(c_pct) < 0.4, "Thứ hạng bị beta chi phối"

    print("   2) Không nhìn trước …")
    m_full = rs.compute(P, V, 50)
    for cut in (24 * 60, 24 * 90):
        part = rs.snapshot(P.iloc[:cut], V.iloc[:cut], 50)
        t = P.index[cut - 1]
        for _, r in part.head(5).iterrows():
            for k in ("1d", "1w"):
                x, y = r[f"pct_{k}"], m_full[k]["pct"].at[t, r["symbol"]]
                assert abs(x - y) < 1e-9, f"Nhìn trước tại {t} {r['symbol']} {k}: {x} ≠ {y}"
    print("      đạt")

    out = {}
    for name, mom, seed in (("có động lượng", True, 2), ("không có alpha", False, 3)):
        print(f"   3) Kiểm định trên thị trường giả {name} …")
        db = DB(tmp / f"{seed}.sqlite")
        syms, _ = simulate(db, 30, 24 * 365 * 2, momentum=mom, seed=seed)
        res = rsstudy.run(db, syms, 50, out_dir=tmp / name.replace(" ", "_"))
        out[name] = res
        for k, v in res["bt"].items():
            print(f"      {rs.NAMES[k]:<8} Q5−Q1 {v['spread'] * 100:+.3f}%/kỳ [{v['ci'][0] * 100:+.3f}; {v['ci'][1] * 100:+.3f}] "
                  f"IC {v['ic']:+.3f} · {v['verdict']}")
    mom_v = [v["verdict"] for k, v in out["có động lượng"]["bt"].items() if k in ("1w", "1m")]
    assert any(v.startswith("Động lượng") for v in mom_v), "Không phát hiện được động lượng thật"
    null_v = [v["verdict"] for v in out["không có alpha"]["bt"].values()]
    assert sum(v != "Không ổn định" for v in null_v) <= 1, f"Báo nhầm trên thị trường không có alpha: {null_v}"
    print(f"   báo cáo mẫu: {out['có động lượng']['html']}")
