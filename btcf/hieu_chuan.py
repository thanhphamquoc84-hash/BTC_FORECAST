"""P2 (20/11/2026) – Hiệu chuẩn vùng giá THÍCH NGHI kiểu conformal (lớp phủ sau mô hình).

Vấn đề: mô hình chỉnh vùng (CQR) một lần lúc huấn luyện trên giai đoạn hiệu chỉnh cố định -> khi thị trường đổi
nhịp (vd khung 1 tháng) vùng có thể hẹp / rộng hơn tỷ lệ danh nghĩa 70 / 90%.

Cách làm (không nhìn trước): tại mốc dự báo t, chỉ dùng các dự báo CŨ ĐÃ ĐẾN HẠN (t_j + h <= t), tính điểm lệch
trên thang z (z = log(giá sau / giá) / sigma):
    s_j = max(z_thấp_j - z_j, z_j - z_cao_j)     (âm = nằm trong vùng, dương = ra ngoài)
rồi nới (hoặc thu) vùng một lượng delta = phân vị (1 - alpha) của s trong cửa sổ W ngày gần nhất
(conformal tách / split conformal theo cửa sổ trượt). Có thể GỘP mọi coin cùng khung (z đã chuẩn hóa theo
biến động riêng từng coin) để có nhiều mẫu hơn – quan trọng với khung 1 tháng.
Chưa đủ mẫu -> delta = 0 (giữ nguyên mô hình).

Hàm thuần (chỉ pandas / numpy), dùng cho kiểm định lùi (lavita_hieu_chuan.py) và cho dự báo thật
(lấy dự báo cũ đã chấm điểm). Không ghi CSDL, không gọi mạng.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

COT_Q = ["q05", "q15", "q50", "q85", "q95"]
MS_GIO = 3_600_000

# Cấu hình tốt nhất trên kiểm định lùi (chỉ thắng ở khung 1h – xem docs/P2_DU_BAO_CHINH_XAC.md); riêng từng coin
MAC_DINH = dict(cua_so_ngay=90, gop_coin=False, n_toi_thieu=30, toi_da=1.5)
KHUNG_DUNG = ("1h",)     # khung nên áp (1w, 1m làm xấu đi trên kiểm định lùi 1 năm và 4 năm)


def them_z(d: pd.DataFrame, cot=COT_Q) -> pd.DataFrame:
    """Thêm cột zq05..zq95 (phân vị của mô hình trên thang z) và z (thực tế, nếu có y)."""
    d = d.copy()
    g, s = d["gia"].values, d["sigma"].values
    for c in cot:
        d["z" + c] = np.log(d[c].values / g) / s
    if "y" in d:
        d["z"] = np.log(d["y"].values / g) / s
    return d


def _phan_vi_conformal(s: np.ndarray, alpha: float) -> float:
    n = len(s)
    k = min(n, math.ceil((n + 1) * (1 - alpha)))
    return float(np.partition(s, k - 1)[k - 1])


def tinh_delta(lich_su: pd.DataFrame, t_ms: int, h: int, cua_so_ngay: float = 180, n_toi_thieu: int = 30,
               toi_da: float = 1.5) -> dict:
    """delta70 / delta90 tại mốc t từ `lich_su` (đã có zq.., z, t) – CHỈ dòng đã đến hạn trước t."""
    het = lich_su["t"].values + h * MS_GIO
    k = (het <= t_ms) & (het > t_ms - cua_so_ngay * 24 * MS_GIO) & np.isfinite(lich_su["z"].values)
    if k.sum() < n_toi_thieu:
        return {"70": 0.0, "90": 0.0, "n": int(k.sum())}
    L = lich_su[k]
    z = L["z"].values
    s70 = np.maximum(L["zq15"].values - z, z - L["zq85"].values)
    s90 = np.maximum(L["zq05"].values - z, z - L["zq95"].values)
    d70 = float(np.clip(_phan_vi_conformal(s70, 0.30), -toi_da, toi_da))
    d90 = float(np.clip(_phan_vi_conformal(s90, 0.10), -toi_da, toi_da))
    return {"70": d70, "90": d90, "n": int(k.sum())}


def ap_dung(zq: np.ndarray, delta: dict) -> np.ndarray:
    """Nới / thu 5 phân vị z theo delta; giữ thứ tự q05<=q15<=q50<=q85<=q95 (thu tối đa tới trung vị)."""
    q = np.array(zq, dtype=float).copy()
    m = q[..., 2]
    q[..., 1] = np.minimum(q[..., 1] - delta["70"], m)
    q[..., 3] = np.maximum(q[..., 3] + delta["70"], m)
    q[..., 0] = np.minimum(q[..., 0] - delta["90"], q[..., 1])
    q[..., 4] = np.maximum(q[..., 4] + delta["90"], q[..., 3])
    return q


def hieu_chuan_lui(d: pd.DataFrame, h: int, cua_so_ngay: float = 180, gop_coin: bool = True, n_toi_thieu: int = 30,
                   toi_da: float = 1.5) -> pd.DataFrame:
    """Áp hiệu chuẩn thích nghi cho bảng kiểm định lùi `d` (1 khung, 1 hoặc nhiều coin).
    Trả về bảng có thêm a05..a95 (giá sau hiệu chuẩn) + delta70 / delta90 / n_hc. Mỗi dòng chỉ dùng dòng đến hạn trước nó."""
    d = them_z(d).sort_values("t").reset_index(drop=True)
    nhom = [d] if gop_coin else [g for _, g in d.groupby("symbol")]
    ra = []
    for g in nhom:
        g = g.reset_index(drop=True)
        zq = g[["z" + c for c in COT_Q]].values
        out = np.empty_like(zq)
        dl = np.zeros((len(g), 3))
        cache = {}
        for i, t in enumerate(g["t"].values):
            if t not in cache:
                cache[t] = tinh_delta(g, int(t), h, cua_so_ngay, n_toi_thieu, toi_da)
            de = cache[t]
            out[i] = ap_dung(zq[i], de)
            dl[i] = (de["70"], de["90"], de["n"])
        g = g.copy()
        for j, c in enumerate(COT_Q):
            g["a" + c[1:]] = g["gia"].values * np.exp(out[:, j] * g["sigma"].values)
        g["delta70"], g["delta90"], g["n_hc"] = dl[:, 0], dl[:, 1], dl[:, 2].astype(int)
        ra.append(g)
    return pd.concat(ra).sort_values(["symbol", "t"]).reset_index(drop=True)


def delta_hien_tai(lich_su: pd.DataFrame, h: int, t_ms: int, **kw) -> dict:
    """Dùng cho dự báo thật: lich_su = các dự báo cũ cùng khung (cột gia, sigma, q05..q95, y, t), có thể nhiều coin."""
    cfg = {**MAC_DINH, **kw}
    cfg.pop("gop_coin", None)
    if lich_su is None or lich_su.empty:
        return {"70": 0.0, "90": 0.0, "n": 0}
    return tinh_delta(them_z(lich_su), t_ms, h, **cfg)
