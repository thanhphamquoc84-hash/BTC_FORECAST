"""Kiểm thử module xu hướng bằng dữ liệu giả.

1. Không nhìn trước: trạng thái tính trên dữ liệu bị cắt tại thời điểm t phải trùng với trạng thái
   tại t khi tính trên toàn bộ dữ liệu (nếu sai, kiểm định lịch sử sẽ đẹp giả tạo).
2. Nhận diện đúng: dữ liệu giả có các giai đoạn tăng / giảm / ngang thật; trạng thái khung tuần phải
   khớp giai đoạn thật nhiều hơn hẳn mức ngẫu nhiên.
3. Không ảo tưởng: trên bước ngẫu nhiên thuần, trạng thái không được "báo trước" lợi nhuận một cách
   có ý nghĩa.
"""
from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from . import trend, trendstudy, xuhuong
from .db import DB


def make(hours: int, regimes: bool, seed: int):
    rng = np.random.default_rng(seed)
    end = pd.Timestamp.utcnow().floor("h") - pd.Timedelta(hours=1)
    idx = pd.date_range(end=end, periods=hours, freq="h", tz="UTC").as_unit("ns")
    sig = 0.006
    reg = np.zeros(hours, dtype=int)
    if regimes:
        r, t = 1, 0
        while t < hours:
            dur = int(rng.uniform(40, 120) * 24)           # mỗi giai đoạn 40–120 ngày
            reg[t:t + dur] = r
            t += dur
            r = rng.choice([x for x in (-1, 0, 1) if x != r])
    drift = reg * 0.0006                                    # ±0,06%/giờ ≈ ±1,4%/ngày khi có xu hướng
    lr = drift + sig * rng.standard_t(5, hours) / np.sqrt(5 / 3)
    c = 30000 * np.exp(np.cumsum(lr))
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) * np.exp(np.abs(rng.normal(0, sig * 0.5, hours)))
    l = np.minimum(o, c) * np.exp(-np.abs(rng.normal(0, sig * 0.5, hours)))
    kl = pd.DataFrame({"open_time": idx.asi8 // 1_000_000, "open": o, "high": h, "low": l, "close": c,
                       "volume": 1.0, "quote_volume": c, "taker_buy_base": 0.5}, index=idx)
    return kl, pd.Series(reg, index=idx)


def run_trend_selftest() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="btcf_trend_"))
    kl, reg = make(24 * 365 * 5, True, 3)

    print("   1) Không nhìn trước: so trạng thái trên dữ liệu bị cắt và dữ liệu đầy đủ …")
    full = {tf.key: trend.analyze(kl, tf) for tf in trend.TFS}
    full6 = {tf.key: trend.analyze(kl, tf) for tf in trend.FRAMES}           # 6 khung P1 (nến 1h…tháng)
    rng = np.random.default_rng(0)
    for cut in rng.integers(24 * 400, len(kl) - 24 * 20, 6):
        part = kl.iloc[:cut]
        for tf, ful in [(t, full) for t in trend.TFS] + [(t, full6) for t in trend.FRAMES]:
            a = trend.analyze(part, tf)
            if a.empty:
                continue
            t = a.index[-1]
            assert t <= part.index[-1] + pd.Timedelta(hours=1), f"Nến chưa đóng ở {tf.key}"
            row_full, row_part = ful[tf.key].loc[t], a.iloc[-1]
            for col in ("state", "score", "break", "swing_hi", "swing_lo"):
                x, y = row_full[col], row_part[col]
                assert (np.isnan(x) and np.isnan(y)) or x == y, f"Nhìn trước ở {tf.key} {col} tại {t}: {x} ≠ {y}"
    print("      đạt (4 khung cũ + 6 khung mới)")

    print("   1b) Trạng thái hiện tại tính nhanh (phần đuôi) khớp tính đủ lịch sử …")
    fast = trend.current(kl, trend.FRAMES, fast=True)
    for tf in trend.FRAMES:
        a = full6[tf.key]
        assert tf.key in fast, f"Thiếu khung {tf.key}"
        assert fast[tf.key]["state"] == int(a.state.iat[-1]) and fast[tf.key]["time"] == a.index[-1], f"Lệch ở {tf.key}"
    print("      đạt: " + " · ".join(f"{k} {trend.ARROW[v['state']]}" for k, v in fast.items()))

    print("   2) Nhận diện giai đoạn thật (khung tuần) …")
    a = full["1w"].iloc[120:]
    true = reg.reindex(a.index - pd.Timedelta(hours=1), method="ffill").values
    st = a["state"].values
    trending = st != 0
    agree = (st[trending] == true[trending]).mean()
    wrong = ((st == 1) & (true == -1) | (st == -1) & (true == 1)).mean()
    print(f"      khi báo TĂNG/GIẢM: khớp giai đoạn thật {agree:.0%} · báo ngược hẳn {wrong:.0%}")
    assert agree > 0.6 and wrong < 0.15

    db = DB(tmp / "t.sqlite")
    for name, (k, _) in (("SIMTRENDUSDT", (kl, reg)), ("SIMRANDOMUSDT", make(24 * 365 * 5, False, 4))):
        db.upsert_klines(name, "1h", k.reset_index(drop=True))
    print("   3) Kiểm định lịch sử: có xu hướng thật / bước ngẫu nhiên …")
    res_t = trendstudy.run_trend_study(db, "SIMTRENDUSDT", out_dir=tmp)
    res_r = trendstudy.run_trend_study(db, "SIMRANDOMUSDT", out_dir=tmp)
    for name, res in (("có xu hướng", res_t), ("ngẫu nhiên", res_r)):
        for k, s in res["stats"].items():
            st_ = s["state"]
            print(f"      {name:<12} {k}: TĂNG−GIẢM {st_['diff'] * 100:+.2f}% "
                  f"[{st_['ci'][0] * 100:+.2f}; {st_['ci'][1] * 100:+.2f}] · gãy cấu trúc đúng {s['ev2'].get('hit', np.nan):.0%} "
                  f"(gốc {s['ev2'].get('base', np.nan):.0%}), muộn {s['ev2'].get('lag_med', np.nan):.1%}")
    s1w = res_t["stats"]["1w"]["state"]
    assert s1w["diff"] > 0 and s1w["ci"][0] > 0, "Không phát hiện được xu hướng thật ở khung tuần"
    false_pos = [k for k, s in res_r["stats"].items()
                 if s["state"]["ci"][0] > 0 and all(h is not None and h > 0 for h in s["state"]["halves"])]
    assert len(false_pos) <= 1, f"Bước ngẫu nhiên mà nhiều khung 'có giá trị': {false_pos}"
    print(f"   báo cáo mẫu: {res_t['html']}")

    print("   4) Kiểm chứng 6 khung (P1): bước ngẫu nhiên không được 'có giá trị'; có xu hướng thật thì phải thấy …")
    kc_r = xuhuong.kiem_chung_coin(db.load_klines("SIMRANDOMUSDT", "1h"))
    kc_t = xuhuong.kiem_chung_coin(db.load_klines("SIMTRENDUSDT", "1h"))
    nhan = lambda kc: [(k, nk, s) for k, v in kc.items() for nk in ("N1", "Ne") for s in ("tang", "giam")  # noqa: E731
                       if v[nk].get(s, {}).get("ket_luan") not in (None, "khong", "it_mau")]
    gia_r = nhan(kc_r)
    that_t = [x for x in nhan(kc_t) if kc_t[x[0]][x[1]][x[2]]["ket_luan"] == x[2]]   # nghiêng đúng chiều trạng thái
    print(f"      ngẫu nhiên: {len(gia_r)}/24 phép thử báo có ý nghĩa {gia_r}")
    print(f"      có xu hướng: {len(that_t)} phép thử nghiêng đúng chiều {that_t}")
    assert len(gia_r) <= 2, "Bước ngẫu nhiên mà nhiều khung 'có giá trị' – tiêu chí quá lỏng"
    assert that_t, "Dữ liệu có xu hướng thật mà kiểm chứng không thấy khung nào"
    obj = xuhuong.chay_kiem_chung(db, ["SIMTRENDUSDT"], out_dir=tmp, log=lambda *_: None)
    ht = xuhuong.chay_hien_tai(db, ["SIMTRENDUSDT", "SIMRANDOMUSDT"], out_dir=tmp)
    import json
    for f in ("xu_huong.json", "xu_huong_hien_tai.json"):
        json.loads((tmp / f).read_text(encoding="utf-8"))                 # JSON hợp lệ (không NaN)
    assert set(ht["coin"]["SIMTRENDUSDT"]) == {t.key for t in trend.FRAMES} and obj["tong_hop"]
    print("      đạt")
