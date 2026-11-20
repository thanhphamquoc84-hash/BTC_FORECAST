"""Kiểm thử toàn hệ thống bằng dữ liệu giả (không cần mạng).

3 coin giả: BTC 4 năm (biến động kiểu GARCH + một tín hiệu ẩn trong funding), ETH 4 năm đi theo BTC
(beta 1,2), SOL chỉ 10 tháng lịch sử. Kiểm tra:
  (1) nâng cấp CSDL từ v1.0, (2) pipeline đa coin chạy được, (3) vùng dự báo trúng đúng tỷ lệ,
  (4) mô hình phát hiện tín hiệu ẩn, (5) coin lịch sử ngắn tự bỏ khung tháng, (6) báo cáo + cảnh báo.
"""
from __future__ import annotations

import sqlite3
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from .config import HORIZONS, Config
from .db import DB

H4Y = 24 * 365 * 4


def _garch_path(rng, hours, w=2e-7, a=0.06, b=0.92):
    s2 = w / (1 - a - b)
    sig, e = np.empty(hours), np.empty(hours)
    for i in range(hours):
        sig[i] = np.sqrt(s2)
        e[i] = rng.standard_t(5) / np.sqrt(5 / 3)
        s2 = w + a * (sig[i] * e[i]) ** 2 + b * s2
    return sig, e


def _store(db, symbol, idx, r, p0, rng):
    hours = len(r)
    close = p0 * np.exp(np.cumsum(r))
    open_ = np.r_[close[0], close[:-1]]
    hi = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.002, hours)))
    lo = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.002, hours)))
    vol = np.exp(rng.normal(7, 0.4, hours)) * (1 + 50 * np.abs(r))
    db.upsert_klines(symbol, "1h", pd.DataFrame({
        "open_time": idx.asi8 // 1_000_000, "open": open_, "high": hi, "low": lo, "close": close,
        "volume": vol, "quote_volume": vol * close, "taker_buy_base": vol * rng.uniform(0.4, 0.6, hours)}))


def make_synthetic(db: DB, seed: int = 7) -> None:
    rng = np.random.default_rng(seed)
    end = pd.Timestamp.utcnow().floor("h") - pd.Timedelta(hours=1)
    idx = pd.date_range(end=end, periods=H4Y, freq="h", tz="UTC").as_unit("ns")
    close_ms = idx.asi8 // 1_000_000 + 3_600_000          # dữ liệu phụ biết được khi nến đóng

    # BTC: GARCH + tín hiệu ẩn AR(1) chậm, lộ ra qua funding
    sig, e = _garch_path(rng, H4Y)
    sgn = np.zeros(H4Y)
    for i in range(1, H4Y):
        sgn[i] = 0.995 * sgn[i - 1] + rng.normal(0, 0.1)
    drift = np.r_[0, 0.05 * sig[1:] * np.tanh(sgn[:-1])]
    r_btc = drift + sig * e
    _store(db, "BTCUSDT", idx, r_btc, 20000, rng)
    db.upsert_series("BTCUSDT:funding", list(zip(close_ms[::8], (np.tanh(sgn) * 1e-4)[::8])))
    dv = np.sqrt(sig ** 2 * 8760) * 100 * 1.1 * np.exp(rng.normal(0, 0.05, H4Y))
    db.upsert_series("BTCUSDT:dvol", list(zip(close_ms[8000:], dv[8000:])))
    db.upsert_series("BTCUSDT:oi", list(zip(close_ms[-720:], 80000 + np.cumsum(rng.normal(0, 50, 720)))))
    days = close_ms[::24] - 3_600_000
    db.upsert_series("BTCUSDT:etf_flow", list(zip(days + 86_400_000, rng.normal(50, 300, len(days)))))

    # ETH: beta 1,2 với BTC + nhiễu riêng
    s_e, e_e = _garch_path(rng, H4Y, w=3e-7)
    _store(db, "ETHUSDT", idx, 1.2 * r_btc + 0.6 * s_e * e_e, 1500, rng)
    db.upsert_series("ETHUSDT:dvol", list(zip(close_ms[8000:], dv[8000:] * 1.25)))

    # SOL: chỉ 10 tháng lịch sử
    hs = 24 * 300
    s_s, e_s = _garch_path(rng, hs, w=6e-7)
    _store(db, "SOLUSDT", idx[-hs:], 1.4 * r_btc[-hs:] + 0.8 * s_s * e_s, 150, rng)


def _make_v1_db(path: Path) -> None:
    """CSDL theo định dạng v1.0 để kiểm tra nâng cấp."""
    c = sqlite3.connect(path)
    c.executescript("""
    CREATE TABLE series (name TEXT, ts INTEGER, value REAL, PRIMARY KEY (name, ts));
    CREATE TABLE forecasts (id INTEGER PRIMARY KEY AUTOINCREMENT, created_ts INTEGER, horizon TEXT,
      target_ts INTEGER, price_now REAL, q05 REAL, q15 REAL, q50 REAL, q85 REAL, q95 REAL, p_up REAL,
      sigma_base REAL, model TEXT, actual REAL, hit70 INTEGER, hit90 INTEGER, up_correct INTEGER,
      pinball REAL, scored_ts INTEGER, UNIQUE (created_ts, horizon));
    INSERT INTO series VALUES ('funding', 1, 0.0001);
    INSERT INTO forecasts (created_ts, horizon, target_ts, price_now, q05, q15, q50, q85, q95, p_up, sigma_base, model)
      VALUES (1, '1h', 3600001, 80000, 79000, 79500, 80000, 80500, 81000, 0.5, 0.01, 'base');
    """)
    c.commit()
    c.close()


def run_selftest() -> None:
    from . import pipeline
    from .forecast import run_forecast, score_forecasts, score_summary
    from .models import base_sigma, garch_h_var, garch_next_var, load_model
    from .notify import check_alerts, daily_report, fmt_price

    tmp = Path(tempfile.mkdtemp(prefix="btcf_selftest_"))

    print("0) Nâng cấp CSDL v1.0 -> v1.1 ...")
    _make_v1_db(tmp / "old.sqlite")
    old = DB(tmp / "old.sqlite")
    assert old.load_series("BTCUSDT:funding").size == 1
    assert old.load_forecasts().symbol.iloc[0] == "BTCUSDT"
    print("   đạt")

    cfg = Config(db_path=tmp / "t.sqlite", model_dir=tmp / "models", universe_size=0,
                 watchlist=["BTCUSDT", "ETHUSDT", "SOLUSDT"])
    cfg.model_dir.mkdir()
    db = DB(cfg.db_path)
    uni = pipeline.symbols(cfg)
    assert [u["symbol"] for u in uni] == cfg.watchlist

    print("1) Tạo dữ liệu giả: BTC, ETH 4 năm; SOL 10 tháng ...")
    make_synthetic(db)

    print("2) Huấn luyện 3 coin × 4 khung ...")
    res = pipeline.train(cfg, db, uni)
    for s, v in res.items():
        print(f"   {s:<9}", "  ".join(f"{hz}:{'bỏ qua' if 'error' in m else m['bands_model']}"
                                     for hz, m in v.items()))
    assert all("error" not in m for m in res["BTCUSDT"].values())
    assert all("error" not in m for m in res["ETHUSDT"].values())
    assert "error" in res["SOLUSDT"]["1m"] and "error" not in res["SOLUSDT"]["1d"], "SOL phải bỏ khung tháng"

    print("3) Độ phủ ngoài mẫu, 90 ngày cuối ...")
    feats = dict(pipeline._features_iter(db, uni))
    assert "beta_btc_30d" in feats["ETHUSDT"] and "beta_btc_30d" not in feats["BTCUSDT"]
    beta = feats["ETHUSDT"]["beta_btc_30d"].iloc[-1]
    print(f"   beta ETH/BTC 30 ngày = {beta:.2f} (thật: ~1,2)")
    assert 0.9 < beta < 1.5
    bad = []
    for s, feat in feats.items():
        for hz, h in HORIZONS.items():
            m = load_model(cfg, s, hz)
            if m is None:
                continue
            nv = garch_next_var(feat["r1"], m.garch)
            sig = base_sigma(feat, garch_h_var(nv, m.garch, h), h, cfg)
            fwd = np.log(feat["close"].shift(-h) / feat["close"])
            test = feat.index[-(24 * 90 + h):-h]
            zq = m.z_quantiles(feat.loc[test].reindex(columns=m.features))
            z = (fwd / sig).loc[test].values
            c70 = np.mean((z >= zq[:, 1]) & (z <= zq[:, 3]))
            c90 = np.mean((z >= zq[:, 0]) & (z <= zq[:, 4]))
            if hz in ("1h", "1d"):
                print(f"   {s:<9} {hz}: phủ 70% = {c70:.0%}, 90% = {c90:.0%}, k_up = {m.k_up}")
                if not (0.55 <= c70 <= 0.85 and 0.80 <= c90 <= 0.97):
                    bad.append((s, hz, c70, c90))
    assert not bad, f"Độ phủ lệch: {bad}"
    assert res["BTCUSDT"]["1d"]["k_up"] > 0, "Không học được tín hiệu ẩn ở BTC khung 1 ngày"

    print("4) Dự báo tại thời điểm cũ + chấm điểm ...")
    for s, feat in feats.items():
        run_forecast(cfg, db, s, feat.iloc[:-800])
    n = score_forecasts(db)
    assert n >= 9, f"Chấm điểm chỉ {n}"
    rows = {}
    for s, feat in feats.items():
        rows[s] = run_forecast(cfg, db, s, feat)
        for r in rows[s]:
            assert r["q05"] <= r["q15"] <= r["q50"] <= r["q85"] <= r["q95"], r
    assert len(rows["SOLUSDT"]) == len(HORIZONS) - 1, len(rows["SOLUSDT"])      # SOL lich su ngan: khong co khung 1 thang
    print("   gộp:", {k: {kk: round(vv, 2) for kk, vv in v.items()} for k, v in score_summary(db).items()})

    print("5) Báo cáo (watchlist chi tiết + bảng top N) ...")
    uni_all = uni[:2] + [{**uni[2], "watch": False}]          # giả lập SOL nằm trong top N
    for m in daily_report(cfg, db, uni_all):
        print(m)
        print("· · ·")
    assert fmt_price(80710.4) == "80.710" and fmt_price(185.234) == "185,23" and fmt_price(0.65124) == "0,6512"

    print("6) Cảnh báo phá vùng theo coin, không gửi trùng ...")
    # Giá vượt vùng 90% của MỌI khung cảnh báo (1h, 1d). Trước P6 chỉ lấy khung 1h: dự báo 1h tạo lúc sinh dữ liệu giả
    # (mốc giờ tròn) hết hạn khi selftest chạy qua giờ tròn kế tiếp (huấn luyện 15–30 phút) → check_alerts bỏ qua → trượt.
    p_eth = max(r["q95"] for r in rows["ETHUSDT"] if r["horizon"] in cfg.alert_horizons) * 1.03
    a1 = [a for a in check_alerts(cfg, db, {"ETHUSDT": p_eth}) if "phá vùng" in a]
    a2 = [a for a in check_alerts(cfg, db, {"ETHUSDT": p_eth}) if "phá vùng" in a]
    assert a1 and "ETH" in a1[0] and not a2
    from .notify import check_trend_alerts
    check_trend_alerts(cfg, db)
    assert not check_trend_alerts(cfg, db), "Cảnh báo xu hướng bị gửi trùng"
    print("7) Kiểm định vùng thanh lý: dữ liệu giả có / không có hiệu ứng ...")
    from .liqselftest import run_liq_selftest
    run_liq_selftest()
    print("8) Xu hướng: chống nhìn trước, nhận diện, kiểm định lịch sử ...")
    from .trendselftest import run_trend_selftest
    run_trend_selftest()
    print("9) Mạnh/yếu so với BTC: bẫy beta, chống nhìn trước, kiểm định động lượng ...")
    from .rsselftest import run_rs_selftest
    run_rs_selftest()
    print("10) Chọn coin khi BTC hồi từ đáy 24 giờ: có / không có hiệu ứng, chống nhìn trước ...")
    from .reboundselftest import run_rebound_selftest
    run_rebound_selftest()
    print(f"\n✅ SELFTEST ĐẠT — thư mục tạm: {tmp}")
