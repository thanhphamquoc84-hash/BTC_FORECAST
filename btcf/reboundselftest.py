"""Kiểm thử module chọn coin khi BTC hồi bằng dữ liệu giả.

Thị trường giả: BTC biến động kiểu GARCH, cứ ~9 ngày có một cú sập 5–9% trong 12 giờ rồi bật lại.
  • Thế giới "có hiệu ứng": coin nào bền trong cú sập (giảm ít hơn β dự kiến) thì 3 ngày sau tiếp tục
    hơn rổ đều → kiểm định phải chọn được "Bền khi giảm" (hoặc "Tổng hợp", có chứa nó).
  • Thế giới "không có hiệu ứng": độ bền trong cú sập là ngẫu nhiên, không kéo dài → kiểm định không được
    kết luận cách chọn dựa trên độ bền/dẫn đầu/giảm sâu là vượt rổ đều.
  • Không nhìn trước: tín hiệu tính trên dữ liệu bị cắt = tín hiệu tính trên dữ liệu đầy đủ.
"""
from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from . import rebound as rb
from . import reboundstudy as rbs
from . import rs
from .db import DB


def simulate(db: DB, n_coins: int, hours: int, effect: float, seed: int, idio: float = 0.006):
    rng = np.random.default_rng(seed)
    end = pd.Timestamp.utcnow().floor("h") - pd.Timedelta(hours=1)
    idx = pd.date_range(end=end, periods=hours, freq="h", tz="UTC").as_unit("ns")
    w, a, b = 2e-7, 0.06, 0.92
    s2 = w / (1 - a - b)
    rb_ = np.empty(hours)
    for t in range(hours):
        sig = np.sqrt(s2)
        e = rng.standard_t(5) / np.sqrt(5 / 3)
        rb_[t] = sig * e
        s2 = w + a * (sig * e) ** 2 + b * s2
    crashes = []
    t = 24 * 40
    while t < hours - 24 * 10:
        depth = rng.uniform(0.05, 0.09)
        rb_[t:t + 12] -= depth / 12
        rb_[t + 12:t + 18] += depth * 0.6 / 6               # bật lại 60% trong 6 giờ
        crashes.append(t)
        t += int(rng.uniform(7, 11) * 24)
    series = {"BTCUSDT": rb_}
    for i in range(n_coins):
        beta = rng.uniform(0.7, 1.8)
        r = beta * rb_ + rng.normal(0, idio, hours)
        for c0 in crashes:
            e = rng.normal(0, 0.03)                          # độ bền riêng trong cú sập
            r[c0:c0 + 12] += e / 12
            if effect:
                r[c0 + 16:c0 + 88] += effect * e / 72        # bền thì tiếp tục mạnh 3 ngày sau
        series[f"C{i:02d}USDT"] = r
    for s, r in series.items():
        c = 100 * np.exp(np.cumsum(r))
        wig = np.abs(rng.normal(0, 0.002, hours))
        vol = np.exp(rng.normal(8, 0.3)) * np.ones(hours)
        db.upsert_klines(s, "1h", pd.DataFrame({
            "open_time": idx.asi8 // 1_000_000, "open": np.r_[c[0], c[:-1]], "high": c * (1 + wig),
            "low": c * (1 - wig), "close": c, "volume": vol, "quote_volume": vol * c, "taker_buy_base": vol / 2}))
    return [s for s in series if s != "BTCUSDT"], len(crashes)


class _Cfg:
    rs_top_n = 50
    universe_size = 50
    rebound_top_k = 10
    rebound_cost = 0.002
    rebound_strategy = "auto"


def run_rebound_selftest() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="btcf_rebound_"))
    out = {}
    for name, eff, seed in (("có hiệu ứng", 0.6, 11), ("không có hiệu ứng", 0.0, 12)):
        print(f"   Thị trường giả {name} …")
        (tmp / str(seed)).mkdir()
        db = DB(tmp / str(seed) / "db.sqlite")
        syms, nc = simulate(db, 30, 24 * 365 * 2, eff, seed)
        res = rbs.run(_Cfg(), db, syms, out_dir=tmp / name.replace(" ", "_"))
        out[name] = (db, syms, res)
        E = res["events"]
        print(f"      {nc} cú sập giả · {len(E)} tín hiệu (cấp 1: {(E.level == 1).sum()}, cấp 2: {(E.level == 2).sum()})")
        for s in rb.STRATS:
            v = res["levels"][2]["strat"][s]["3d"]
            print(f"      {rb.STRAT_VN[s]:<34} {v['mean'] * 100:+.2f}% [{v['ci'][0] * 100:+.2f}; {v['ci'][1] * 100:+.2f}] · {v['verdict']}")
        print(f"      → chọn: {rb.STRAT_VN.get(res['best'], 'không có')}")
        assert len(E) >= 40, "Bỏ sót quá nhiều cú sập"
    best = out["có hiệu ứng"][2]["best"]
    assert best in ("ben", "tonghop"), f"Không tìm ra cách chọn đúng (được {best})"
    null = out["không có hiệu ứng"][2]["levels"]
    for lv in (1, 2):
        bad = [s for s in ("ben", "dau", "sau", "rs", "tonghop") if null[lv]["strat"][s]["3d"]["verdict"] == "Vượt"]
        assert not bad, f"Báo nhầm cấp {lv}: {bad}"

    print("   Không nhìn trước …")
    db, syms, _ = out["có hiệu ứng"]
    btc = db.load_klines("BTCUSDT", "1h")
    full = rb.detect(btc)
    P, V = rs.load_panel(db, syms)
    m_full = rs.compute(P, V, 50)
    for cut in (24 * 300, 24 * 500):
        part = rb.detect(btc.iloc[:cut])
        tcut = btc.index[cut - 1] + pd.Timedelta(hours=1)
        a = full[full["time"] <= tcut][["time", "level"]].reset_index(drop=True)
        assert a.equals(part[["time", "level"]].reset_index(drop=True)), f"Tín hiệu khác nhau khi cắt tại {tcut}"
        sig = part.iloc[-1]
        Pc, Vc = P.loc[:tcut], V.loc[:tcut]
        f1 = rb.features(Pc, rs.compute(Pc, Vc, 50), sig)
        f2 = rb.features(P, m_full, sig)
        d = (f1["ben"] - f2.loc[f1.index, "ben"]).abs().max()
        assert d < 1e-9, f"Đặc trưng nhìn trước ({d})"
    print("      đạt")

    print("   Cảnh báo Telegram tại nến có tín hiệu, không gửi trùng …")
    from .config import Config
    from .notify import check_rebound_alerts
    sig = full[full["level"] == 2].iloc[-3]
    cut_ms = int((sig["time"] - pd.Timedelta(hours=1)).value // 1_000_000)
    (tmp / "live").mkdir()
    db2 = DB(tmp / "live" / "db.sqlite")
    for s in ["BTCUSDT"] + syms:
        kl = db.load_klines(s, "1h")
        db2.upsert_klines(s, "1h", kl[kl["open_time"] <= cut_ms].reset_index(drop=True))
    import shutil
    shutil.copy(rb.study_path(db), rb.study_path(db2))
    cfg = Config()
    cfg.universe_size = 50
    sent = check_rebound_alerts(cfg, db2, syms)
    assert len(sent) == 1, "Không gửi cảnh báo tại nến có tín hiệu"
    assert not check_rebound_alerts(cfg, db2, syms), "Cảnh báo bị gửi trùng"
    print("      " + sent[0].replace("\n", "\n      "))
    print(f"   báo cáo mẫu: {out['có hiệu ứng'][2]['html']}")
