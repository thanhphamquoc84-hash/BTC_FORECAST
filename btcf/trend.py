"""Trạng thái xu hướng theo khung và các mốc đổi chiều.

Hai bộ khung:
  TFS    (cũ, 4 khung theo tầm nhìn: "Ngày" = nến 4h, "Tuần" = nến ngày, "Tháng" = nến tuần) — notify, trendstudy, rs dùng.
  FRAMES (P1, 20/11/2026, 6 khung theo nến: 1h, 4h, 8h, 1 ngày, 1 tuần, 1 tháng — khung X = nến X, MA 50 nến
          (tháng: MA 12), trùng tên khung dự báo HORIZONS để ghép với vùng giá).

Mỗi khung dùng nến riêng (chỉ nến ĐÃ ĐÓNG) và chấm 3 tiêu chí, mỗi tiêu chí −1 / 0 / +1:
  1. Cấu trúc: hai đỉnh và hai đáy gần nhất (đã xác nhận) — đỉnh cao dần + đáy cao dần = +1,
     đỉnh thấp dần + đáy thấp dần = −1. Đóng nến dưới đáy gần nhất → −1 ngay (gãy cấu trúc tăng),
     đóng nến trên đỉnh gần nhất → +1 ngay (gãy cấu trúc giảm).
  2. Đường trung bình: giá trên MA và MA dốc lên = +1; giá dưới MA và MA dốc xuống = −1.
  3. Động lượng: lợi nhuận nửa chiều dài MA, ngoài vùng nhiễu ±0,25σ.
Tổng ≥ +2: TĂNG · ≤ −2: GIẢM · còn lại: ĐI NGANG.

Đỉnh/đáy (pivot) chỉ được coi là xác nhận sau k nến bên phải, nên không nhìn trước tương lai.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class TF:
    key: str
    name: str
    rule: str           # quy tắc gộp nến
    bar_h: int          # số giờ mỗi nến
    ma: int             # chiều dài MA (số nến)
    k: int              # số nến mỗi bên để xác nhận đỉnh/đáy
    eval_bars: int      # khoảng đánh giá trong kiểm định (số nến)


TFS = [
    TF("1h", "Giờ", "1h", 1, 50, 5, 12),           # MA 50 giờ ≈ 2 ngày; đánh giá 12 giờ
    TF("1d", "Ngày", "4h", 4, 150, 3, 18),         # MA 150 nến 4h = 25 ngày; đánh giá 3 ngày
    TF("1w", "Tuần", "1D", 24, 99, 3, 14),         # MA 99 ngày; đánh giá 2 tuần
    TF("1m", "Tháng", "W-MON", 168, 50, 2, 8),     # MA 50 tuần; đánh giá 8 tuần
]
TF_BY_KEY = {t.key: t for t in TFS}
# 6 khung theo nến (P1): khung X dùng nến X; 1 nến sau = đúng tầm dự báo X; eval_bars = tầm dài hơn để kiểm chứng
FRAMES = [
    TF("1h", "1 giờ", "1h", 1, 50, 5, 24),         # đánh giá thêm 24 giờ
    TF("4h", "4 giờ", "4h", 4, 50, 4, 6),          # 1 ngày
    TF("8h", "8 giờ", "8h", 8, 50, 3, 9),          # 3 ngày
    TF("1d", "1 ngày", "1D", 24, 50, 3, 7),        # 1 tuần
    TF("1w", "1 tuần", "W-MON", 168, 50, 2, 4),    # 4 tuần
    TF("1m", "1 tháng", "MS", 720, 12, 2, 3),      # 3 tháng (nến tháng dương lịch, bar_h chỉ là xấp xỉ)
]
FRAME_BY_KEY = {t.key: t for t in FRAMES}
STATE_VN = {1: "TĂNG", 0: "ĐI NGANG", -1: "GIẢM"}
ARROW = {1: "▲", 0: "◆", -1: "▼"}


def bar_end(idx: pd.DatetimeIndex, tf: TF) -> pd.DatetimeIndex:
    """Giờ đóng nến (nến tháng dài theo lịch)."""
    if tf.rule == "MS":
        return idx + pd.offsets.MonthBegin(1)
    return idx + pd.Timedelta(hours=tf.bar_h)


def bars(kl: pd.DataFrame, tf: TF) -> pd.DataFrame:
    """Gộp nến 1h thành nến của khung, bỏ nến chưa đóng / thiếu giờ."""
    if tf.rule == "1h":
        b = kl[["open", "high", "low", "close", "volume"]].copy()
    else:
        kw = dict(label="left", closed="left")
        if tf.rule in ("4h", "8h"):
            kw["origin"] = "epoch"                          # nến 4h/8h mốc 00:00 UTC
        b = kl.resample(tf.rule, **kw).agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"})
        cnt = kl["close"].resample(tf.rule, **kw).count()
        need = (b.index.days_in_month * 24 * 0.9) if tf.rule == "MS" else tf.bar_h * 0.9
        b = b[cnt >= need]
    b = b.dropna()
    end = bar_end(b.index, tf)                              # giờ đóng nến
    last_hour = kl.index[-1] + pd.Timedelta(hours=1)
    b = b[end <= last_hour]
    b.index.name = "open_time"
    return b


def _rsi(c: np.ndarray, n: int = 14) -> np.ndarray:
    d = np.diff(c, prepend=c[0])
    up = pd.Series(np.clip(d, 0, None)).ewm(alpha=1 / n, adjust=False).mean()
    dn = pd.Series(np.clip(-d, 0, None)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn.replace(0, np.nan))).fillna(50).values


def _pivots(h: np.ndarray, l: np.ndarray, k: int):
    """Chỉ số đỉnh/đáy: đỉnh tại i nếu h[i] ≥ k nến trái và > k nến phải."""
    n = len(h)
    ph, pl = [], []
    for i in range(k, n - k):
        if h[i] >= h[i - k:i].max() and h[i] > h[i + 1:i + k + 1].max():
            ph.append(i)
        if l[i] <= l[i - k:i].min() and l[i] < l[i + 1:i + k + 1].min():
            pl.append(i)
    return np.array(ph, dtype=int), np.array(pl, dtype=int)


def analyze(kl: pd.DataFrame, tf: TF) -> pd.DataFrame:
    """Trạng thái xu hướng tại MỖI nến đã đóng của khung (không nhìn trước)."""
    b = bars(kl, tf)
    n = len(b)
    if n < tf.ma + 10:
        return pd.DataFrame()
    o, h, l, c = (b[x].values for x in ("open", "high", "low", "close"))
    ma = pd.Series(c).rolling(tf.ma).mean().values
    slope_n = max(3, tf.ma // 10)
    ma_slope = ma - np.r_[np.full(slope_n, np.nan), ma[:-slope_n]]
    lr = np.r_[np.nan, np.diff(np.log(c))]
    look = max(2, tf.ma // 2)
    sig = pd.Series(lr).rolling(tf.ma, min_periods=min(20, tf.ma)).std().values
    mom_ret = np.log(c / np.r_[np.full(look, np.nan), c[:-look]])
    rsi = _rsi(c)
    ext = np.log(c / ma)
    ext_q = pd.Series(np.abs(ext)).rolling(500, min_periods=100).quantile(0.95).shift(1).values
    ph, pl = _pivots(h, l, tf.k)

    rows = []
    hi_ptr = lo_ptr = 0
    last_h, last_l = [], []                         # (chỉ số, giá) đỉnh/đáy đã xác nhận
    struct_prev = 0
    for j in range(n):
        while hi_ptr < len(ph) and ph[hi_ptr] + tf.k <= j:
            last_h.append(ph[hi_ptr]); hi_ptr += 1
        while lo_ptr < len(pl) and pl[lo_ptr] + tf.k <= j:
            last_l.append(pl[lo_ptr]); lo_ptr += 1
        s_struct = 0
        if len(last_h) >= 2 and len(last_l) >= 2:
            hh = h[last_h[-1]] > h[last_h[-2]]
            hl = l[last_l[-1]] > l[last_l[-2]]
            if hh and hl:
                s_struct = 1
            elif not hh and not hl:
                s_struct = -1
            else:
                s_struct = struct_prev
        brk = 0
        if last_l and c[j] < l[last_l[-1]] and struct_prev >= 0:
            s_struct, brk = -1, -1                  # gãy cấu trúc tăng
        elif last_h and c[j] > h[last_h[-1]] and struct_prev <= 0:
            s_struct, brk = 1, 1                    # gãy cấu trúc giảm
        elif last_l and c[j] < l[last_l[-1]]:
            s_struct = -1
        elif last_h and c[j] > h[last_h[-1]]:
            s_struct = 1
        struct_prev = s_struct

        s_ma = 0
        if np.isfinite(ma[j]) and np.isfinite(ma_slope[j]):
            if c[j] > ma[j] and ma_slope[j] > 0:
                s_ma = 1
            elif c[j] < ma[j] and ma_slope[j] < 0:
                s_ma = -1
        s_mom = 0
        dz = np.nan
        if np.isfinite(mom_ret[j]) and np.isfinite(sig[j]):
            dz = 0.25 * sig[j] * math.sqrt(look)
            s_mom = 1 if mom_ret[j] > dz else -1 if mom_ret[j] < -dz else 0
        score = s_struct + s_ma + s_mom
        state = 1 if score >= 2 else -1 if score <= -2 else 0

        # cảnh báo sớm (cấp 1)
        div = 0
        if len(last_h) >= 2 and h[last_h[-1]] > h[last_h[-2]] and rsi[last_h[-1]] < rsi[last_h[-2]] - 3:
            div = -1                                # phân kỳ âm: đỉnh giá cao hơn, RSI thấp hơn
        if len(last_l) >= 2 and l[last_l[-1]] < l[last_l[-2]] and rsi[last_l[-1]] > rsi[last_l[-2]] + 3:
            div = 1 if div == 0 else div            # phân kỳ dương
        over = int(np.sign(ext[j])) if (np.isfinite(ext_q[j]) and np.isfinite(ext[j]) and abs(ext[j]) > ext_q[j]) else 0
        rows.append({
            "close": c[j], "high": h[j], "low": l[j], "ma": ma[j],
            "s_struct": s_struct, "s_ma": s_ma, "s_mom": s_mom, "score": score, "state": state,
            "break": brk, "div": div, "overext": over,
            "swing_hi": h[last_h[-1]] if last_h else np.nan,
            "swing_lo": l[last_l[-1]] if last_l else np.nan,
            "rsi": rsi[j], "mom": mom_ret[j], "mom_dz": dz,
        })
    out = pd.DataFrame(rows, index=bar_end(b.index, tf))   # mốc = giờ đóng nến
    out.index.name = "close_time"
    out.attrs["pivots_hi"] = b.index[ph] if len(ph) else []
    out.attrs["pivots_lo"] = b.index[pl] if len(pl) else []
    return out


# số nến khung cần giữ khi chỉ tính trạng thái hiện tại (đủ cho MA, độ lệch chuẩn, đỉnh đáy gần nhất)
TAIL_BARS = 1500


def tail_for(kl: pd.DataFrame, tf: TF, bars_: int = TAIL_BARS) -> pd.DataFrame:
    """Cắt bớt lịch sử nến 1h cho nhanh (chỉ cắt phần quá xa, không đụng nến gần)."""
    hours = bars_ * (tf.bar_h if tf.rule != "MS" else 744)
    return kl.iloc[-hours:] if len(kl) > hours else kl


def current(kl: pd.DataFrame, tfs=None, fast: bool = False) -> dict:
    """Trạng thái mới nhất của các khung (mặc định 4 khung cũ TFS) + mốc gãy và cảnh báo.
    fast=True: chỉ tính trên TAIL_BARS nến gần nhất mỗi khung (dùng cho bảng top 50 mỗi giờ)."""
    res = {}
    for tf in (tfs or TFS):
        a = analyze(tail_for(kl, tf) if fast else kl, tf)
        if a.empty:
            continue
        r = a.iloc[-1]
        st = int(r.state)
        # mốc gãy: tăng → đáy gần nhất; giảm → đỉnh gần nhất; ngang → cả hai
        res[tf.key] = {
            "tf": tf, "state": st, "score": int(r.score), "close": float(r.close), "ma": float(r.ma),
            "swing_hi": float(r.swing_hi), "swing_lo": float(r.swing_lo), "break": int(r["break"]),
            "div": int(r["div"]), "overext": int(r.overext), "time": a.index[-1],
            "parts": (int(r.s_struct), int(r.s_ma), int(r.s_mom)),
            "mom": float(r.mom) if np.isfinite(r.mom) else None, "mom_dz": float(r.mom_dz) if np.isfinite(r.mom_dz) else None,
            "prev_state": int(a.state.iloc[-2]) if len(a) > 1 else st,
        }
    return res


def describe(cur: dict, fmt) -> list[str]:
    """Dòng mô tả ngắn cho Telegram."""
    lines = ["📈 <b>Xu hướng</b>: " + " · ".join(f"{v['tf'].name} {ARROW[v['state']]}" for v in cur.values())]
    for key in ("1d", "1w"):
        v = cur.get(key)
        if not v:
            continue
        if v["state"] == 1:
            lvl = f"gãy nếu đóng nến dưới {fmt(v['swing_lo'])}"
        elif v["state"] == -1:
            lvl = f"đảo lên nếu đóng nến trên {fmt(v['swing_hi'])}"
        else:
            lvl = f"vùng {fmt(v['swing_lo'])} – {fmt(v['swing_hi'])}"
        warn = []
        if v["div"] == -1 and v["state"] >= 0:
            warn.append("phân kỳ âm")
        if v["div"] == 1 and v["state"] <= 0:
            warn.append("phân kỳ dương")
        if v["overext"]:
            warn.append("giá xa MA bất thường")
        lines.append(f"   {v['tf'].name}: {STATE_VN[v['state']]} · {lvl}" + (f" · ⚠️ {', '.join(warn)}" if warn else ""))
    return lines
