"""P1 (20/11/2026) – Xu hướng 6 khung: trạng thái hiện tại + kiểm chứng KHÔNG nhìn trước.

Kiểm chứng (mỗi coin × khung, trên toàn bộ lịch sử nến 1h đã tải):
  - Trạng thái ở mỗi nến chỉ dùng nến ĐÃ ĐÓNG tới lúc đó (trend.analyze, đã có kiểm thử chống nhìn trước).
  - Lấy mẫu không chồng lấn: mỗi N nến 1 mẫu; lợi nhuận N nến sau = log(giá đóng N nến sau / giá đóng nến hiện tại).
  - N = 1 nến (= đúng tầm dự báo cùng tên, vd khung 4h → 4 giờ tới) và N = tf.eval_bars (tầm dài hơn).
  - So tỷ lệ "giá tăng" sau trạng thái TĂNG / GIẢM với tỷ lệ nền (mọi mẫu), CI 95% bootstrap khối (giữ phụ thuộc thời gian).
Tiêu chí "có giá trị dự báo" (cả 3 điều kiện):
  1. ≥ 30 mẫu ở trạng thái đó;
  2. CI 95% của (tỷ lệ tăng sau trạng thái − tỷ lệ nền) nằm hẳn một phía 0;
  3. hai nửa thời gian (nửa đầu, nửa sau lịch sử) cùng dấu với kết quả chung.
  Sau TĂNG mà giá tăng nhiều hơn nền → "nghiêng tăng"; sau GIẢM mà giá tăng ít hơn nền → "nghiêng giảm";
  có ý nghĩa nhưng ngược chiều → "đảo chiều" (báo riêng, không gọi là xu hướng tiếp diễn).
  Còn lại: "trạng thái mô tả, chưa có giá trị dự báo".
"""
from __future__ import annotations

import json
import math
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import trend
from .config import ROOT

PHIEN_BAN = 1
MIN_MAU = 30
TIEU_CHI = ("Có giá trị dự báo khi đủ cả 3: ≥30 mẫu ở trạng thái đó; khoảng tin cậy 95% (bootstrap khối) của "
            "chênh lệch tỷ lệ giá tăng so với tỷ lệ nền nằm hẳn một phía 0; nửa đầu và nửa sau lịch sử cùng chiều. "
            "Mẫu lấy không chồng lấn, trạng thái chỉ dùng nến đã đóng (không nhìn trước).")
KQ_VN = {"tang": "nghiêng tăng", "giam": "nghiêng giảm", "nguoc_tang": "đảo chiều: sau đó hay tăng",
         "nguoc_giam": "đảo chiều: sau đó hay giảm", "khong": "chưa có giá trị dự báo", "it_mau": "chưa đủ mẫu"}


def _boot_ci(T: np.ndarray, up: np.ndarray, reps: int = 2000, seed: int = 7):
    """CI 95% của mean(up | T) − mean(up), bootstrap khối trượt (vector hóa bằng tổng tích lũy)."""
    n = len(T)
    b = max(8, int(round(math.sqrt(n) / 2)))
    if n < 2 * b:
        return None
    nb = math.ceil(n / b)
    st = np.random.default_rng(seed).integers(0, n - b + 1, (reps, nb))
    T = T.astype(float)
    up = up.astype(float)

    def bs(x):
        c = np.r_[0.0, np.cumsum(x)]
        return (c[st + b] - c[st]).sum(1)
    sT, sU, sTU = bs(T), bs(up), bs(T * up)
    with np.errstate(divide="ignore", invalid="ignore"):
        d = sTU / sT - sU / (nb * b)
    d = d[np.isfinite(d)]
    if d.size < reps * 0.5:
        return None
    return [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]


def _ket_luan(state: int, n: int, d, ci, halves) -> str:
    if n < MIN_MAU or d is None or ci is None:
        return "it_mau"
    h_ok = lambda sg: all(h is not None and np.sign(h) == sg for h in halves)  # noqa: E731
    if ci[0] > 0 and h_ok(1):
        chieu = 1
    elif ci[1] < 0 and h_ok(-1):
        chieu = -1
    else:
        return "khong"
    if state == chieu:
        return "tang" if chieu == 1 else "giam"
    return "nguoc_tang" if chieu == 1 else "nguoc_giam"


def kiem_chung_mau(close: np.ndarray, state: np.ndarray, N: int) -> dict:
    """Thống kê sau mỗi trạng thái với N nến tới (mẫu không chồng lấn)."""
    ix = np.arange(0, len(close) - N, N)
    if ix.size < 10:
        return {"n": int(ix.size)}
    fwd = np.log(close[ix + N] / close[ix])
    s = state[ix]
    up = fwd > 0
    out = {"N": int(N), "n": int(ix.size), "nen_tang": float(up.mean()), "nen_tb": float(fwd.mean())}
    m = ix.size // 2
    for k, ten in ((1, "tang"), (-1, "giam"), (0, "ngang")):
        T = s == k
        nk = int(T.sum())
        r = {"n": nk, "ty_le_tang": float(up[T].mean()) if nk else None, "loi_tb": float(fwd[T].mean()) if nk else None}
        if k != 0:
            d = r["ty_le_tang"] - out["nen_tang"] if nk else None
            ci = _boot_ci(T, up) if nk >= 5 else None

            def half(sl):
                Th, uh = T[sl], up[sl]
                return float(uh[Th].mean() - uh.mean()) if Th.sum() >= 5 else None
            halves = [half(slice(0, m)), half(slice(m, None))]
            r.update(chenh=d, ci=ci, nua=halves, ket_luan=_ket_luan(k, nk, d, ci, halves))
        out[ten] = r
    return out


def kiem_chung_coin(kl: pd.DataFrame, frames=None) -> dict:
    res = {}
    for tf in (frames or trend.FRAMES):
        a = trend.analyze(kl, tf)
        if a.empty:
            continue
        a = a.iloc[tf.ma:]                                   # bỏ đoạn khởi động MA
        if len(a) < 40:
            continue
        c, st = a["close"].values, a["state"].values.astype(int)
        res[tf.key] = {"tu": int(a.index[0].value // 1_000_000), "den": int(a.index[-1].value // 1_000_000), "so_nen": len(a),
                       "N1": kiem_chung_mau(c, st, 1), "Ne": kiem_chung_mau(c, st, tf.eval_bars)}
    return res


def frames_info() -> list:
    return [{"key": t.key, "ten": t.name, "nen": t.rule, "ma": t.ma, "k": t.k, "eval": t.eval_bars} for t in trend.FRAMES]


def tong_hop(ket_qua: dict) -> dict:
    """Mỗi khung × N: bao nhiêu coin đạt 'nghiêng tăng' sau TĂNG / 'nghiêng giảm' sau GIẢM."""
    out = {}
    for tf in trend.FRAMES:
        for nk in ("N1", "Ne"):
            x = {"so_coin": 0, "tang_dat": 0, "giam_dat": 0, "nguoc": 0, "tang_chenh": [], "giam_chenh": []}
            for sym, r in ket_qua.items():
                v = (r.get(tf.key) or {}).get(nk) or {}
                if "tang" not in v:
                    continue
                x["so_coin"] += 1
                x["tang_dat"] += v["tang"]["ket_luan"] == "tang"
                x["giam_dat"] += v["giam"]["ket_luan"] == "giam"
                x["nguoc"] += v["tang"]["ket_luan"].startswith("nguoc") + v["giam"]["ket_luan"].startswith("nguoc")
                if v["tang"]["chenh"] is not None:
                    x["tang_chenh"].append(v["tang"]["chenh"])
                if v["giam"]["chenh"] is not None:
                    x["giam_chenh"].append(v["giam"]["chenh"])
            for k in ("tang_chenh", "giam_chenh"):
                x[k] = float(np.median(x[k])) if x[k] else None
            out.setdefault(tf.key, {})[nk] = x
    return out


def _ghi_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, allow_nan=False, default=_nan_none), encoding="utf-8")
    os.replace(tmp, path)


def _nan_none(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o) if np.isfinite(o) else None
    raise TypeError(type(o))


def _sach(o):
    """Đổi NaN/inf → None (JSON hợp lệ cho trình duyệt)."""
    if isinstance(o, dict):
        return {k: _sach(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_sach(v) for v in o]
    if isinstance(o, (float, np.floating)):
        return float(o) if np.isfinite(o) else None
    if isinstance(o, np.integer):
        return int(o)
    return o


def chay_kiem_chung(db, symbols: list, out_dir=None, log=print) -> dict:
    kq = {}
    for s in symbols:
        t0 = time.time()
        kl = db.load_klines(s, "1h")
        if len(kl) < 24 * 60:
            log(f"   {s}: thiếu dữ liệu, bỏ qua")
            continue
        kq[s] = kiem_chung_coin(kl)
        log(f"   {s}: {len(kl)} nến 1h · {time.time() - t0:.1f} giây")
    obj = _sach({"phien_ban": PHIEN_BAN, "tao_luc": int(time.time() * 1000), "tieu_chi": TIEU_CHI, "min_mau": MIN_MAU,
                 "khung": frames_info(), "ket_qua": kq, "tong_hop": tong_hop(kq), "ket_luan_vn": KQ_VN})
    _ghi_json(Path(out_dir or ROOT / "reports") / "xu_huong.json", obj)
    return obj


def _hien_tai_coin(kl: pd.DataFrame) -> dict:
    out = {}
    for key, v in trend.current(kl, trend.FRAMES, fast=True).items():
        out[key] = {"state": v["state"], "prev_state": v["prev_state"], "score": v["score"], "parts": list(v["parts"]),
                    "close": v["close"], "ma": v["ma"], "swing_hi": v["swing_hi"], "swing_lo": v["swing_lo"],
                    "break": v["break"], "div": v["div"], "overext": v["overext"], "mom": v["mom"], "mom_dz": v["mom_dz"],
                    "time": int(v["time"].value // 1_000_000)}
    return out


def chay_hien_tai(db, symbols: list, out_dir=None, log=None) -> dict:
    """Trạng thái hiện tại 6 khung cho danh sách coin (nhẹ: chỉ tính phần đuôi lịch sử)."""
    kq, den = {}, 0
    for s in symbols:
        kl = db.load_klines(s, "1h")
        if len(kl) < 24 * 30:
            continue
        try:
            kq[s] = _hien_tai_coin(kl)
            den = max(den, int(kl["open_time"].iat[-1]) + 3_600_000)
        except Exception as e:                          # 1 coin lỗi không làm hỏng cả bảng
            if log:
                log(f"   {s}: lỗi {e}")
    obj = _sach({"phien_ban": PHIEN_BAN, "tao_luc": int(time.time() * 1000), "du_lieu_den": den, "khung": frames_info(), "coin": kq})
    _ghi_json(Path(out_dir or ROOT / "reports") / "xu_huong_hien_tai.json", obj)
    return obj
