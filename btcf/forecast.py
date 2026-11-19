"""Tạo dự báo mới nhất cho mọi khung của một coin và chấm điểm các dự báo đã đến hạn."""
from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from .config import HORIZONS, Config
from .db import DB
from .models import QS, base_sigma, garch_h_var, garch_next_var, load_model

log = logging.getLogger("btcf.forecast")


def run_forecast(cfg: Config, db: DB, symbol: str, feat: pd.DataFrame) -> list[dict]:
    last = feat.iloc[[-1]]
    t_now = feat.index[-1]
    price = float(last["close"].iloc[0])
    out = []
    for hz, h in HORIZONS.items():
        m = load_model(cfg, symbol, hz)
        if m is None:
            continue
        nv = garch_next_var(feat["r1"].iloc[-5000:], m.garch)      # 5000 giờ đủ để GARCH ổn định
        sig = float(base_sigma(last, garch_h_var(nv.iloc[[-1]], m.garch, h), h, cfg).iloc[0])
        zq = m.z_quantiles(last.reindex(columns=m.features))[0]
        pq = price * np.exp(zq * sig)
        row = {
            "symbol": symbol,
            "created_ts": int(t_now.value // 1_000_000),
            "horizon": hz,
            "target_ts": int((t_now + pd.Timedelta(hours=h)).value // 1_000_000),
            "price_now": price,
            **{f"q{int(q * 100):02d}": float(v) for q, v in zip(QS, pq)},
            "p_up": float(m.p_up(last.reindex(columns=m.features))[0]),
            "sigma_base": sig,
            "model": ("ml" if m.use_ml_bands else "base") + ("+p" if m.k_up > 0 else ""),
        }
        db.save_forecast(row)
        out.append(row)
    return out


def score_forecasts(db: DB) -> int:
    pend = db.load_forecasts(scored=False)
    if pend.empty:
        return 0
    n = 0
    for sym, grp in pend.groupby("symbol"):
        kl = db.load_klines(sym, "1h")
        close_at = pd.Series(kl["close"].values, index=kl["open_time"].values + 3_600_000)  # theo giờ đóng nến
        for r in grp.itertuples():
            if r.target_ts not in close_at.index:
                continue
            y = float(close_at[r.target_ts])
            qs = {0.05: r.q05, 0.15: r.q15, 0.5: r.q50, 0.85: r.q85, 0.95: r.q95}
            pin = np.mean([max(q * (y - v), (q - 1) * (y - v)) for q, v in qs.items()]) / r.price_now
            db.update_score(r.id, {
                "actual": y,
                "hit70": int(r.q15 <= y <= r.q85),
                "hit90": int(r.q05 <= y <= r.q95),
                "up_correct": int((r.p_up >= 0.5) == (y > r.price_now)),
                "pinball": float(pin),
                "scored_ts": int(pd.Timestamp.utcnow().value // 1_000_000),
            })
            n += 1
    log.info("Đã chấm điểm %d dự báo", n)
    return n


def score_summary(db: DB, symbol: str | None = None, last_n: int = 60) -> dict:
    """Độ tin cậy theo khung. symbol=None -> gộp mọi coin (mỗi coin lấy last_n lần gần nhất)."""
    df = db.load_forecasts(scored=True, symbol=symbol)
    out = {}
    for hz in HORIZONS:
        d = df[df.horizon == hz].groupby("symbol").tail(last_n)
        if d.empty:
            continue
        y_up = (d.actual > d.price_now).astype(float)
        out[hz] = {
            "n": len(d),
            "hit70": float(d.hit70.mean()),
            "hit90": float(d.hit90.mean()),
            "dir_acc": float(d.up_correct.mean()),
            "brier": float(np.mean((d.p_up - y_up) ** 2)),
        }
    return out
