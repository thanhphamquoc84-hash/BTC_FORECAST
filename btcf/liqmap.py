"""Bản đồ vùng thanh lý ước lượng (kiểu "liquidation heatmap").

Sàn không công bố vị thế từng người, nên mức thanh lý phải ƯỚC LƯỢNG. Cách làm (giống các
bản đồ thương mại, nhưng công khai từng giả định):

  Mỗi giờ t, theo thứ tự:
  1. Thanh lý: mọi mức thanh lý Long ≥ giá thấp nhất của nến bị xóa (giá đã chạm), mọi mức
     thanh lý Short ≤ giá cao nhất bị xóa. Ghi lại khối lượng bị thanh lý ước lượng.
  2. Hao mòn: vị thế cũ đóng dần theo thời gian (bán rã mặc định 7 ngày).
  3. Dòng vị thế: ΔOI_ròng = ΔOI + khối lượng vừa bị thanh lý (tức thay đổi OI không do thanh lý).
     - ΔOI_ròng > 0: vị thế mới mở ở giá trung bình nến (H+L+C)/3. Chia Long/Short theo tỷ phần
       mua chủ động. Mỗi phần rải ra các mức đòn bẩy (mặc định 5x…100x) với mức thanh lý
           Long:  P·(1 − 1/L + mm)     Short: P·(1 + 1/L − mm)     mm = ký quỹ duy trì
     - ΔOI_ròng < 0: đóng bớt mọi vị thế theo tỷ lệ.
  4. Ghi đặc trưng tại giá đóng nến.

Mọi giá trị khối lượng tính bằng đơn vị coin, đặc trưng chuẩn hóa theo OI hiện tại.
Đây là MÔ HÌNH, không phải dữ liệu thật — mức độ khớp với thanh lý thật phải tự kiểm định.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

DEFAULT_LEVERAGE = {5: 0.15, 10: 0.30, 25: 0.30, 50: 0.15, 100: 0.10}


class LiqMap:
    def __init__(self, p0: float, leverage: dict | None = None, mm: float = 0.005,
                 half_life_h: float = 168, bin_w: float = 0.0025, span: float = 3.0):
        lev = leverage or DEFAULT_LEVERAGE
        tot = sum(lev.values())
        self.w = bin_w
        self.base = math.log(p0) - span
        self.n = int(2 * span / bin_w)
        self.L = np.zeros(self.n)          # khối lượng sẽ bị thanh lý của phe Long, theo mức giá
        self.S = np.zeros(self.n)          # … của phe Short
        self.off_long = [math.log(1 - 1 / k + mm) for k in lev]
        self.off_short = [math.log(1 + 1 / k - mm) for k in lev]
        self.lw = [v / tot for v in lev.values()]
        self.decay = 0.5 ** (1 / half_life_h)
        self.prev_oi = None
        self.k = {x: max(1, int(round(math.log(1 + x) / bin_w))) for x in (0.02, 0.05, 0.08)}
        self.k_min = max(1, int(round(math.log(1.005) / bin_w)))   # bỏ cụm sát giá < 0,5%

    def _i(self, lnp: float) -> int:
        return min(max(int((lnp - self.base) / self.w), 0), self.n - 1)

    def price_of(self, i: int) -> float:
        return math.exp(self.base + (i + 0.5) * self.w)

    def step(self, h: float, l: float, c: float, oi: float, taker_share: float) -> dict:
        # 1. thanh lý
        il, ih = self._i(math.log(l)), self._i(math.log(h))
        liq_long = float(self.L[il:].sum())
        self.L[il:] = 0.0
        liq_short = float(self.S[:ih + 1].sum())
        self.S[:ih + 1] = 0.0
        # 2. hao mòn
        self.L *= self.decay
        self.S *= self.decay
        # 3. dòng vị thế
        if self.prev_oi is not None and np.isfinite(oi):
            net = oi - self.prev_oi + liq_long + liq_short
            if net > 0:
                lne = math.log((h + l + c) / 3)
                s = taker_share if np.isfinite(taker_share) else 0.5
                for ol, os_, wgt in zip(self.off_long, self.off_short, self.lw):
                    self.L[self._i(lne + ol)] += net * s * wgt
                    self.S[self._i(lne + os_)] += net * (1 - s) * wgt
            elif net < 0 and self.prev_oi > 0:
                # đóng vị thế: cùng tỷ lệ với phần OI giảm (không do thanh lý)
                f = max(0.0, 1 + net / self.prev_oi)
                self.L *= f
                self.S *= f
        if np.isfinite(oi):
            self.prev_oi = oi
        # 4. đặc trưng
        return self.features(c, oi, liq_long, liq_short)

    def features(self, c: float, oi: float, liq_long: float = 0.0, liq_short: float = 0.0) -> dict:
        ic = self._i(math.log(c))
        ref = oi if (oi and np.isfinite(oi) and oi > 0) else max(self.L.sum() + self.S.sum(), 1e-12)
        out = {"liq_long_h": liq_long / ref, "liq_short_h": liq_short / ref}
        for x, k in self.k.items():
            up = float(self.S[ic:ic + k + 1].sum())
            dn = float(self.L[max(ic - k, 0):ic + 1].sum())
            tag = int(round(x * 100))
            out[f"liq_up_{tag}"] = up / ref
            out[f"liq_dn_{tag}"] = dn / ref
            out[f"liq_imb_{tag}"] = (up - dn) / (up + dn) if up + dn > 0 else 0.0
        k8, km = self.k[0.08], self.k_min
        up_seg = self.S[ic + km:ic + k8 + 1]
        dn_seg = self.L[max(ic - k8, 0):max(ic - km + 1, 0)]
        if up_seg.size and up_seg.max() > 0:
            j = int(up_seg.argmax())
            out["liq_up_peak_px"] = self.price_of(ic + km + j)
            out["liq_up_peak_m"] = float(up_seg[j]) / ref
        else:
            out["liq_up_peak_px"], out["liq_up_peak_m"] = np.nan, 0.0
        if dn_seg.size and dn_seg.max() > 0:
            j = int(dn_seg.argmax())
            out["liq_dn_peak_px"] = self.price_of(max(ic - k8, 0) + j)
            out["liq_dn_peak_m"] = float(dn_seg[j]) / ref
        else:
            out["liq_dn_peak_px"], out["liq_dn_peak_m"] = np.nan, 0.0
        return out

    def snapshot(self, c: float, pct: float = 0.15) -> pd.DataFrame:
        """Phân bố quanh giá hiện tại (dùng để vẽ)."""
        ic = self._i(math.log(c))
        k = int(math.log(1 + pct) / self.w)
        idx = np.arange(max(ic - k, 0), min(ic + k + 1, self.n))
        return pd.DataFrame({"price": [self.price_of(i) for i in idx],
                             "long": self.L[idx], "short": self.S[idx]})


# đặc trưng đưa vào mô hình dự báo
MODEL_COLS = ["liq_imb_2", "liq_imb_5", "liq_imb_8", "liq_dens_5", "liq_up_dist", "liq_dn_dist",
              "liq_peak_lr", "liq_flush_24"]


def compute(kl: pd.DataFrame, oi: pd.Series, taker: pd.Series | None = None,
            leverage: dict | None = None, mm: float = 0.005, half_life_h: float = 168,
            keep_heatmap_h: int = 0) -> tuple[pd.DataFrame, LiqMap | None, dict]:
    """Chạy bản đồ trên toàn bộ lịch sử.

    kl: nến 1h (index = open_time). oi: OI theo giờ đóng nến. taker: tỷ phần mua chủ động.
    Trả về (bảng đặc trưng theo giờ đóng nến, trạng thái cuối, heatmap N giờ cuối nếu cần).
    """
    idx = (kl.index + pd.Timedelta(hours=1)).as_unit("ns")
    if oi is None or oi.empty:
        return pd.DataFrame(index=idx), None, {}
    oi_h = oi.reindex(oi.index.union(idx)).sort_index().ffill(limit=2).reindex(idx)
    if taker is not None and not taker.empty:
        ts = taker.reindex(taker.index.union(idx)).sort_index().ffill(limit=2).reindex(idx)
    else:
        ts = pd.Series(np.nan, index=idx)
    spot_ts = pd.Series((kl["taker_buy_base"] / kl["volume"].replace(0, np.nan)).values, index=idx)
    ts = ts.fillna(spot_ts).fillna(0.5).values

    start = int(np.argmax(oi_h.notna().values)) if oi_h.notna().any() else len(idx)
    H, Lw, C, OI = kl["high"].values, kl["low"].values, kl["close"].values, oi_h.values
    rows = [None] * len(idx)
    m = None
    heat, heat_t = [], []
    for t in range(start, len(idx)):
        if m is None:
            m = LiqMap(C[t], leverage, mm, half_life_h)
        rows[t] = m.step(H[t], Lw[t], C[t], OI[t], ts[t])
        if keep_heatmap_h and t >= len(idx) - keep_heatmap_h:
            heat.append(m.L + m.S)
            heat_t.append(idx[t])
    cols = list(rows[start].keys()) if start < len(idx) else []
    data = {c_: [r[c_] if r else np.nan for r in rows] for c_ in cols}
    f = pd.DataFrame(data, index=idx)
    if not f.empty:
        close = pd.Series(C, index=idx)
        f["liq_dens_5"] = f["liq_up_5"] + f["liq_dn_5"]
        f["liq_up_dist"] = np.log(f["liq_up_peak_px"] / close)
        f["liq_dn_dist"] = np.log(close / f["liq_dn_peak_px"])
        f["liq_peak_lr"] = np.log((f["liq_up_peak_m"] + 1e-6) / (f["liq_dn_peak_m"] + 1e-6))
        f["liq_flush_24"] = (f["liq_long_h"] - f["liq_short_h"]).rolling(24, min_periods=1).sum()
    hm = {}
    if heat:
        hm = {"t": heat_t, "mass": np.array(heat), "base": m.base, "w": m.w}
    return f, m, hm
