"""Chọn coin top 50 khi BTC bật lên từ đáy trong 24 giờ (v1.5).

1) TÍN HIỆU BTC (nến 1 giờ đã đóng, không nhìn trước)
   Tại giờ t:
     • Đáy L  = giá thấp nhất 24 giờ qua, ở nến tL; cần đã giữ được ít nhất 3 giờ (không có đáy thấp hơn sau đó).
     • Đỉnh H = giá cao nhất 72 giờ trước đáy, ở nến tP.
     • Mức giảm  dd = L / H − 1  phải đủ sâu: |dd| ≥ max(3%, 1,5 × độ biến động 24h của BTC)  (sửa trong config).
     • Mức hồi   retr = (giá đóng − L) / (H − L)  = phần của nhịp giảm đã lấy lại.
   Cấp 1 — DẤU HIỆU SỚM : retr ≥ 25%.
   Cấp 2 — XÁC NHẬN     : retr ≥ 45%, giá đóng trên EMA20 khung giờ, đáy đã giữ ≥ 4 giờ.
   Bỏ qua nếu retr > 85% (đã hồi gần hết, vào muộn). Mỗi cấp tối đa 1 tín hiệu / 24 giờ.

2) CHỌN COIN — 6 cách xếp hạng, đều tính tại giờ t:
     beta    : coin β cao (đòn bẩy theo BTC)
     ben     : BỀN khi giảm — giảm ít hơn mức β dự kiến trong nhịp H→L (alpha nhịp giảm, chuẩn hóa)
     dau     : DẪN ĐẦU nhịp hồi — hồi mạnh hơn mức β dự kiến từ L đến t
     sau     : GIẢM SÂU NHẤT — kỳ vọng hồi mạnh (bắt đáy)
     rs      : điểm sức mạnh so với BTC 4 khung (v1.4)
     tonghop : trung bình thứ hạng của ben, dau, rs
   Kiểm định lịch sử (reboundstudy) cho biết cách nào thực sự vượt rổ đều; "auto" dùng cách đó.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import rs
from .config import MARKET

STRATS = ["beta", "ben", "dau", "sau", "rs", "tonghop"]
STRAT_VN = {"beta": "Beta cao", "ben": "Bền khi giảm", "dau": "Dẫn đầu nhịp hồi", "sau": "Giảm sâu nhất",
            "rs": "Mạnh so với BTC (4 khung)", "tonghop": "Tổng hợp (bền + dẫn đầu + mạnh)"}
LEVEL_VN = {1: "Dấu hiệu sớm", 2: "Xác nhận"}
HORIZONS = {"24h": 24, "3d": 72, "7d": 168}
H_VN = {"24h": "24 giờ", "3d": "3 ngày", "7d": "7 ngày"}


def params(cfg=None) -> dict:
    g = lambda k, d: getattr(cfg, k, d) if cfg is not None else d  # noqa: E731
    return {"dd_min": g("rebound_dd_min", 0.03), "dd_sigma": g("rebound_dd_sigma", 1.5),
            "r1": g("rebound_retr_early", 0.25), "r2": g("rebound_retr_confirm", 0.45), "rmax": 0.85,
            "hold1": 3, "hold2": 4, "cooldown": 24, "lookback": 72}


def detect(btc_kl: pd.DataFrame, prm: dict | None = None, start: int = 0) -> pd.DataFrame:
    """Mọi tín hiệu trong lịch sử. btc_kl: nến 1h (index = giờ mở). Cột thời gian trả về = giờ ĐÓNG nến."""
    prm = prm or params()
    h, l, c = (btc_kl[k].to_numpy(float) for k in ("high", "low", "close"))
    n = len(c)
    close_t = btc_kl.index + pd.Timedelta(hours=1)
    ema = pd.Series(c).ewm(span=20, adjust=False).mean().to_numpy()
    lr = np.diff(np.log(c), prepend=np.nan)
    sig24 = pd.Series(lr).rolling(720, min_periods=240).std().to_numpy() * np.sqrt(24)
    last = {1: -10**9, 2: -10**9}
    rows = []
    for i in range(max(start, prm["lookback"] + 24), n):
        w0 = i - 23
        j = w0 + int(np.argmin(l[w0:i + 1]))
        hs = i - j
        if hs < prm["hold1"] or not np.isfinite(sig24[j]):
            continue
        p0 = max(0, j - prm["lookback"])
        k = p0 + int(np.argmax(h[p0:j + 1]))
        H, L = h[k], l[j]
        dd = L / H - 1
        thr = max(prm["dd_min"], prm["dd_sigma"] * sig24[j])
        if -dd < thr or H <= L:
            continue
        retr = (c[i] - L) / (H - L)
        if retr > prm["rmax"]:
            continue
        lvl = 2 if (retr >= prm["r2"] and c[i] > ema[i] and hs >= prm["hold2"]) else 1 if retr >= prm["r1"] else 0
        for lv in (1, 2):
            if lvl >= lv and i - last[lv] >= prm["cooldown"]:
                last[lv] = i
                rows.append({"time": close_t[i], "level": lv, "i": i, "t_low": close_t[j], "t_peak": close_t[k],
                             "low": L, "peak": H, "close": c[i], "dd": dd, "bounce": c[i] / L - 1,
                             "retr": retr, "thr": thr, "hours_since_low": hs})
    return pd.DataFrame(rows)


def features(P: pd.DataFrame, m: dict, sig) -> pd.DataFrame:
    """Đặc trưng từng coin tại một tín hiệu (chỉ dùng dữ liệu ≤ giờ tín hiệu)."""
    t, tL, tP = sig["time"], sig["t_low"], sig["t_peak"]
    idx = P.index
    if t not in idx or tL not in idx or tP not in idx:
        return pd.DataFrame()
    el = m["eligible"].loc[t]
    cols = [s for s in P.columns if s != MARKET and bool(el.get(s, False))]
    if not cols:
        return pd.DataFrame()
    lp = np.log(P.loc[sorted({tP, tL, t}), cols + [MARKET]])   # LAVITA 20/11: dinh/day/tin hieu trung gio -> nhan lap -> loi (2, n)
    dd = lp.loc[tL] - lp.loc[tP]
    bo = lp.loc[t] - lp.loc[tL]
    beta = m["beta"].loc[t, cols]
    rsd = m["resid_sd"].loc[t, cols]
    hd = max(1.0, (tL - tP) / pd.Timedelta(hours=1))
    hb = max(1.0, (t - tL) / pd.Timedelta(hours=1))
    f = pd.DataFrame({"beta": beta, "dd": dd[cols], "bounce": bo[cols]})
    f["dip_alpha"] = f["dd"] - beta * dd[MARKET]
    f["bounce_alpha"] = f["bounce"] - beta * bo[MARKET]
    f["ben"] = f["dip_alpha"] / (rsd * np.sqrt(hd))
    f["dau"] = f["bounce_alpha"] / (rsd * np.sqrt(hb))
    f["sau"] = -f["dd"]
    f["rs"] = m["composite"].loc[t, cols]
    f["low"] = P.loc[tP:t, cols].min()
    f["price"] = P.loc[t, cols]
    f = f.replace([np.inf, -np.inf], np.nan).dropna(subset=["beta", "ben", "dau", "dd"])
    f["rs"] = f["rs"].fillna(50)
    f["tonghop"] = f[["ben", "dau", "rs"]].rank(pct=True).mean(axis=1)
    return f


def pick(f: pd.DataFrame, strat: str, k: int) -> pd.DataFrame:
    return f.sort_values(strat, ascending=False).head(k)


def k_for(n: int, top_k: int) -> int:
    return max(3, min(top_k, n // 3))


def study_path(db) -> Path:
    return Path(db.path).parent / "rebound_study.json"


def load_study(db) -> dict:
    try:
        return json.loads(study_path(db).read_text(encoding="utf-8"))
    except Exception:
        return {}


def choose_strategy(cfg, db) -> tuple[str, bool]:
    """(cách chọn, đã được kiểm định là vượt rổ đều?)"""
    want = getattr(cfg, "rebound_strategy", "auto")
    st = load_study(db)
    if want != "auto" and want in STRATS:
        return want, bool(st.get("best") == want)
    if st.get("best") in STRATS:
        return st["best"], True
    return "tonghop", False


def current(db, symbols: list[str], cfg=None, top_n: int = 50) -> dict:
    """Trạng thái hiện tại: tín hiệu ở nến vừa đóng (nếu có) + bảng chọn coin."""
    prm = params(cfg)
    btc = db.load_klines(MARKET, "1h")
    if len(btc) < 1000:
        raise RuntimeError("Cần ≥ 1000 giờ dữ liệu BTC")
    btc = btc.iloc[-24 * 60:]
    sigs = detect(btc, prm)
    P, V = rs.load_panel(db, symbols)
    P, V = P.iloc[-24 * 70:], V.iloc[-24 * 70:]
    m = rs.compute(P, V, top_n)
    last_t = btc.index[-1] + pd.Timedelta(hours=1)
    now_sig = sigs[sigs["time"] == last_t] if not sigs.empty else sigs
    out = {"time": last_t, "signal": None, "recent": sigs, "table": None}
    # Trạng thái để in kể cả khi không có tín hiệu
    h, l, c = btc["high"].to_numpy(), btc["low"].to_numpy(), btc["close"].to_numpy()
    j = len(l) - 24 + int(np.argmin(l[-24:]))
    k = max(0, j - prm["lookback"]) + int(np.argmax(h[max(0, j - prm["lookback"]):j + 1]))
    out["state"] = {"low": l[j], "t_low": btc.index[j] + pd.Timedelta(hours=1), "peak": h[k],
                    "t_peak": btc.index[k] + pd.Timedelta(hours=1), "close": c[-1], "dd": l[j] / h[k] - 1,
                    "retr": (c[-1] - l[j]) / (h[k] - l[j]) if h[k] > l[j] else np.nan, "hours_since_low": len(l) - 1 - j}
    if not now_sig.empty:
        sig = now_sig.sort_values("level").iloc[-1]
        out["signal"] = sig.to_dict()
    else:
        st = out["state"]
        sig = {"time": last_t, "t_low": st["t_low"], "t_peak": st["t_peak"]}
    out["features"] = features(P, m, sig)
    return out


def _p(v, signed=True, d=1):
    if v is None or not np.isfinite(v):
        return "–"
    s = f"{v * 100:+.{d}f}%" if signed else f"{v * 100:.{d}f}%"
    return s.replace(".", ",").replace("-", "−")


def alert_message(cur: dict, strat: str, proven: bool, study: dict, k: int = 10) -> str:
    from .config import coin
    from .notify import fmt_price
    sig = cur["signal"]
    lv = int(sig["level"])
    icon = "🟢" if lv == 2 else "🟡"
    lines = [f"{icon} <b>BTC hồi từ đáy 24 giờ — {LEVEL_VN[lv]}</b>",
             f"Đáy {fmt_price(sig['low'])} ({sig['t_low'].strftime('%H:%M %d/%m')} UTC, {_p(sig['dd'])} từ đỉnh {fmt_price(sig['peak'])})",
             f"Hiện {fmt_price(sig['close'])} · {_p(sig['bounce'])} từ đáy · lấy lại {_p(sig['retr'], False, 0)} nhịp giảm"]
    lvs = (study.get("levels") or {}).get(str(lv))
    if lvs and lvs.get("n"):
        lines.append(f"📚 Lịch sử {lvs['n']} lần: 3 ngày sau BTC trung vị {_p(lvs.get('btc_median_3d'))}, "
                     f"thủng đáy {_p(lvs.get('brk_3d'), False, 0)} số lần")
    f = cur.get("features")
    if f is not None and not f.empty:
        top = pick(f, strat, k_for(len(f), k))
        tag = "✅ đã kiểm định vượt rổ đều" if proven else "⚠️ chưa kiểm định là vượt rổ đều — chỉ tham khảo"
        lines.append(f"\n<b>Chọn theo: {STRAT_VN[strat]}</b> ({tag})")
        lines.append("<pre>" + f"{'Coin':<7}{'β':>5}{'Giảm':>7}{'α giảm':>8}{'Hồi':>7}  Đáy gần")
        for s, r in top.iterrows():
            lines.append(f"{coin(s)[:6]:<7}{r['beta']:>5.2f}{_p(np.expm1(r['dd']), True, 0):>7}{_p(r['dip_alpha'], True, 0):>8}"
                         f"{_p(np.expm1(r['bounce']), True, 0):>7}  {fmt_price(r['low'])}".replace(".", ",", 1))
        lines.append("</pre>")
    lines.append(f"🛑 Cắt lỗ tham khảo: BTC đóng nến dưới {fmt_price(sig['low'])} = tín hiệu hỏng.")
    lines.append("<i>Thống kê lịch sử, không phải lời khuyên đầu tư.</i>")
    return "\n".join(lines)
