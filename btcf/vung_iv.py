"""P2 "hướng 3" (21/11/2026) – Vùng giá dựng từ biến động ngầm định (IV) quyền chọn Deribit (chỉ số DVOL, BTC / ETH).

Hiện trạng: `models.base_sigma` ĐÃ trộn GARCH với DVOL theo tỷ lệ cố định 50 / 50 (config weight_garch / weight_iv).
Ở đây thử các tỷ lệ khác (0 = chỉ GARCH ... 1 = chỉ IV) và vùng thuần IV:
    phương sai IV khung h giờ = (DVOL / 100)^2 * h / 8760        (DVOL = IV 30 ngày, quy năm, %)
    sigma_w = sqrt((1 - w) * phương sai GARCH + w * phương sai IV)
    vùng = giá * exp(phân vị z * sigma_w), phân vị z lấy từ lịch sử ĐÃ ĐẾN HẠN (không nhìn trước).
IV thường cao hơn biến động thực (phần bù rủi ro) -> phân vị z thực nghiệm (hoặc hệ số c) tự kéo vùng về đúng tỷ lệ.
Hàm thuần numpy / pandas: không gọi mạng, không ghi CSDL.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

QS = [0.05, 0.15, 0.5, 0.85, 0.95]
Z_CHUAN = np.array([-1.6449, -1.0364, 0.0, 1.0364, 1.6449])     # phân vị chuẩn tắc 5/15/50/85/95%
GIO_NAM = 24 * 365
TRONG_SO = {"w0": 0.0, "w25": 0.25, "w50": 0.5, "w75": 0.75, "w100": 1.0}   # w50 ~ mô hình nền hiện tại


def phuong_sai_iv(dvol, h: int):
    """Phương sai log-return h giờ suy từ DVOL (% / năm)."""
    return (dvol / 100.0) ** 2 * h / GIO_NAM


def sigma_tron(gvar_h, iv_var, w: float):
    """sigma trộn; chỗ thiếu IV dùng GARCH 100% (giống models.base_sigma)."""
    g, iv = np.asarray(gvar_h, dtype=float), np.asarray(iv_var, dtype=float)
    var = np.where(np.isfinite(iv), (1 - w) * g + w * iv, g)
    return np.sqrt(var)


def phan_vi_z(z) -> np.ndarray:
    """Phân vị thực nghiệm của z = lợi nhuận / sigma trên lịch sử đã đến hạn."""
    z = np.asarray(z, dtype=float)
    z = z[np.isfinite(z)]
    return np.quantile(z, QS) if len(z) else Z_CHUAN.copy()


def he_so_iv(r, iv_var) -> float:
    """Hệ số c: biến động thực / biến động ngầm định (c < 1 = IV cao hơn thực tế)."""
    r, iv = np.asarray(r, dtype=float), np.asarray(iv_var, dtype=float)
    k = np.isfinite(r) & np.isfinite(iv) & (iv > 0)
    if k.sum() < 30:
        return 1.0
    return float(np.sqrt(np.mean(r[k] ** 2) / np.mean(iv[k])))


def interval_score_tong(d: pd.DataFrame) -> float:
    """interval score 70 + 90 trên log(giá / giá hiện tại) – dùng để tự chọn trọng số."""
    y = np.log(d["y"].values / d["gia"].values)
    q = np.log(d[["q05", "q15", "q85", "q95"]].values / d["gia"].values[:, None])

    def _is(lo, hi, a):
        return np.mean((hi - lo) + 2 / a * np.clip(lo - y, 0, None) + 2 / a * np.clip(y - hi, 0, None))
    return float(_is(q[:, 1], q[:, 2], 0.30) + _is(q[:, 0], q[:, 3], 0.10))


def tu_chon(d: pd.DataFrame, h: int, cua_so_ngay: int = 365, n_toi_thieu: int = 100, mac_dinh: str = "w50") -> pd.DataFrame:
    """Biến thể 'tu_chon': tại mỗi mốc huấn luyện t_hl chọn trọng số có interval score thấp nhất trên các dự báo
    CŨ ĐÃ ĐẾN HẠN (t + h <= t_hl) trong cửa sổ gần nhất; chưa đủ mẫu -> giữ w50 (như hiện tại).
    d: bảng dài 1 coin, 1 khung, cột bien_the, t, t_hl, gia, y, q.."""
    ms = 3_600_000
    theo = {b: g for b, g in d[d.bien_the.isin(TRONG_SO)].groupby("bien_the")}
    ra = []
    for T in sorted(d["t_hl"].unique()):
        tot, diem = mac_dinh, None
        for b, g in theo.items():
            k = (g["t"].values + h * ms <= T) & (g["t"].values > T - cua_so_ngay * 24 * ms)
            if k.sum() < n_toi_thieu:
                continue
            s = interval_score_tong(g[k])
            if diem is None or s < diem:
                tot, diem = b, s
        x = theo[tot][theo[tot]["t_hl"] == T].copy()
        x["w_chon"] = TRONG_SO[tot]
        ra.append(x)
    out = pd.concat(ra) if ra else d.iloc[0:0].copy()
    out["bien_the"] = "tu_chon"
    return out
