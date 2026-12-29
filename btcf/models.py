"""Mô hình dự báo vùng giá.

Cho mỗi khung h (1h, 1d, 1w, 1m):
  1. Độ biến động nền sigma_h = trộn GARCH(1,1)-Student-t (trên lợi nhuận theo giờ) với IV ngầm định (DVOL).
  2. Chuẩn hóa lợi nhuận tương lai: z = log(P[t+h]/P[t]) / sigma_h.
  3. Gradient boosting phân vị dự báo các phân vị 5/15/50/85/95% của z từ đặc trưng thị trường.
  4. Hiệu chỉnh conformal (CQR) trên giai đoạn gần nhất để vùng 70%/90% trúng đúng tỷ lệ.
  5. So với mô hình nền (phân vị cố định của z). Nếu học máy không tốt hơn -> dùng mô hình nền.
  6. Xác suất tăng: bộ phân loại + co về tỷ lệ gốc theo hệ số k chọn trên giai đoạn kiểm định.
"""
from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass, field

import joblib
import numpy as np
import pandas as pd
from arch import arch_model
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor

from .config import HORIZONS, Config
from .features import HOURS_PER_YEAR, feature_columns

log = logging.getLogger("btcf.models")
QS = [0.05, 0.15, 0.5, 0.85, 0.95]
STRIDE = {"1h": 1, "4h": 1, "8h": 1, "1d": 2, "1w": 6, "1m": 24}
# Khung chỉ dùng vùng NỀN, không dùng vùng học máy (17/12/2026). Giai đoạn hiệu chỉnh 1 năm chỉ có ~52 tuần độc lập nên
# phép chọn "học máy tốt hơn 1%" dễ do may; vùng học máy 1 tuần lệch tâm lên ~+0,25 sigma, trúng kém vùng nền
# (kiểm định lùi 1 năm: 66/86 so với 68/86; dự báo thật 27/11–17/12/2026: 44/70 so với ~62/78).
KHUNG_CHI_NEN = ("1w",)


def so_luong() -> int:
    """So luong OpenMP cho gradient boosting (bien moi truong BTCF_SO_LUONG, mac dinh 1).

    29/12/2026: khi may ban (OCR, prevhost... chiem het CPU), sklearn chay da luong mac dinh bi cac luong cho nhau:
    tu kiem kiem dinh lui 1 luong mat 92 giay, 2 luong va mac dinh (6 luong) qua 10-15 phut. Mac dinh 1 luong de on dinh;
    may ranh muon nhanh hon thi dat BTCF_SO_LUONG=2..6."""
    try:
        return max(1, int(os.environ.get("BTCF_SO_LUONG", "1")))
    except ValueError:
        return 1


def gioi_han_luong():
    """Ngu canh gioi han luong OpenMP cua sklearn trong khoi lenh (khong anh huong BLAS cua numpy)."""
    from threadpoolctl import threadpool_limits
    return threadpool_limits(limits=so_luong(), user_api="openmp")


def chon_vung_hoc_may(horizon: str, s_ml: float, s_base: float) -> bool:
    """Dùng vùng học máy khi interval score tốt hơn vùng nền ít nhất 1% và khung không nằm trong KHUNG_CHI_NEN."""
    return horizon not in KHUNG_CHI_NEN and s_ml < s_base * 0.99


GB_PARAMS = dict(max_iter=300, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=200,
                 l2_regularization=1.0, random_state=42)


# ======================= GARCH =======================
def fit_garch(r: pd.Series) -> dict:
    x = (r.dropna() * 100).clip(-15, 15)          # % theo giờ, cắt đuôi cực đoan
    am = arch_model(x, mean="Constant", vol="GARCH", p=1, q=1, dist="t", rescale=False)
    res = am.fit(disp="off", show_warning=False)
    p = res.params
    return {"mu": float(p["mu"]), "omega": float(p["omega"]), "alpha": float(p["alpha[1]"]),
            "beta": float(p["beta[1]"]), "nu": float(p["nu"])}


def garch_next_var(r: pd.Series, g: dict) -> pd.Series:
    """sigma^2_{t+1|t} (đơn vị %^2) cho từng t."""
    x = ((r.fillna(0) * 100).clip(-15, 15) - g["mu"]).values
    w, a, b = g["omega"], g["alpha"], g["beta"]
    v = np.empty(len(x))
    s2 = np.var(x[:min(len(x), 2000)]) if len(x) else 1.0
    for i, e in enumerate(x):
        s2 = w + a * e * e + b * s2
        v[i] = s2
    return pd.Series(v, index=r.index)


def garch_h_var(next_var: pd.Series, g: dict, h: int) -> pd.Series:
    """Tổng phương sai h bước tới, đổi sang đơn vị log-return^2."""
    p = g["alpha"] + g["beta"]
    if 1 - p < 1e-4:
        tot = next_var * h
    else:
        vbar = g["omega"] / (1 - p)
        tot = h * vbar + (next_var - vbar) * (1 - p ** h) / (1 - p)
    return tot / 1e4


def base_sigma(feat: pd.DataFrame, gvar_h: pd.Series, h: int, cfg: Config) -> pd.Series:
    iv_var = (feat["dvol"] / 100) ** 2 * h / HOURS_PER_YEAR
    wg, wi = cfg.weight_garch, cfg.weight_iv
    has_iv = iv_var.notna()
    var = gvar_h.copy()
    var[has_iv] = (wg * gvar_h[has_iv] + wi * iv_var[has_iv]) / (wg + wi)
    return np.sqrt(var)


# ======================= HAR-RV (R5, 21/11/2026) =======================
HAR_CUA_SO = 730 * 24          # học trên tối đa 2 năm gần nhất
HAR_EPS = 1e-10


def _har_cum(r: pd.Series) -> np.ndarray:
    x = r.fillna(0).to_numpy(float)
    return np.cumsum(x * x)                       # cum[i] = tổng r^2 đến hết nến i


def _har_x(cum: np.ndarray, i: np.ndarray) -> np.ndarray:
    """log biến động thực tế / ngày của 1, 7, 30 ngày kết thúc tại i (chỉ dùng dữ liệu <= i; cần i >= 720)."""
    f = lambda n: np.log(np.maximum((cum[i] - cum[i - n]) / (n / 24.0), HAR_EPS))     # noqa: E731
    return np.column_stack([np.ones(len(i)), f(24), f(168), f(720)])


def fit_har(r: pd.Series, h: int, den: int | None = None) -> dict | None:
    """Hồi quy log(RV h giờ tới) theo 3 đặc trưng; chỉ dùng mẫu có ĐÍCH (i + h) < den. None nếu quá ít mẫu."""
    cum = _har_cum(r)
    den = len(cum) if den is None else min(den, len(cum))
    j = np.arange(max(720, den - HAR_CUA_SO), den - h, 6)
    if len(j) < 200:
        return None
    X = _har_x(cum, j)
    y = np.log(np.maximum(cum[j + h] - cum[j], HAR_EPS))
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    return {"b": [float(v) for v in b], "s2": float(np.var(y - X @ b))}


def har_h_var(r: pd.Series, har: dict, h: int) -> pd.Series:
    """Phương sai log-return h giờ tới dự báo tại từng t (NaN ở 720 dòng đầu)."""
    cum = _har_cum(r)
    v = np.full(len(cum), np.nan)
    if len(cum) > 720:
        i = np.arange(720, len(cum))
        v[i] = np.exp(_har_x(cum, i) @ np.asarray(har["b"]) + 0.5 * har["s2"])
    return pd.Series(v, index=r.index)


def sigma_h(feat: pd.DataFrame, g: dict, h: int, cfg: Config, har: dict | None = None) -> pd.Series:
    """sigma nền cho mọi dòng của `feat`: GARCH (hoặc HAR-RV nếu mô hình có `har`), rồi trộn IV như base_sigma."""
    var = garch_h_var(garch_next_var(feat["r1"], g), g, h)
    if har:
        vh = har_h_var(feat["r1"], har, h)
        var = vh.where(vh.notna(), var)
    return base_sigma(feat, var, h, cfg)


def sigma_cuoi(m, feat: pd.DataFrame, cfg: Config) -> float:
    """sigma tại dòng cuối của `feat` (dùng cho dự báo thật và kiểm định lùi); 5000 giờ đủ để GARCH ổn định."""
    return float(sigma_h(feat.iloc[-5000:], m.garch, m.h, cfg, getattr(m, "har", None)).iloc[-1])


# ======================= tiện ích =======================
def interval_score(lo, hi, y, alpha):
    return np.mean((hi - lo) + 2 / alpha * np.clip(lo - y, 0, None) + 2 / alpha * np.clip(y - hi, 0, None))


def cqr_adjust(lo, hi, y, alpha):
    e = np.maximum(lo - y, y - hi)
    n = len(e)
    level = min(1.0, (1 - alpha) * (1 + 1 / n))
    return float(np.quantile(e, level))


def _monotone(q: np.ndarray) -> np.ndarray:
    return np.sort(q, axis=-1)


@dataclass
class HorizonModel:
    horizon: str
    h: int
    features: list
    garch: dict
    qmodels: dict | None
    clf: HistGradientBoostingClassifier | None
    base_q: list                   # phân vị cố định của z (mô hình nền)
    adj: dict                      # {"ml": {"90": Q, "70": Q}, "base": {...}}
    use_ml_bands: bool
    k_up: float
    base_rate: float
    metrics: dict = field(default_factory=dict)
    trained_at: float = field(default_factory=time.time)
    har: dict | None = None        # hệ số HAR-RV (None = sigma GARCH); mô hình cũ không có thuộc tính này -> getattr

    # ---------- dự báo ----------
    def z_quantiles(self, X: pd.DataFrame) -> np.ndarray:
        if self.use_ml_bands:
            with gioi_han_luong():
                raw = np.column_stack([self.qmodels[q].predict(X[self.features]) for q in QS])
            a = self.adj["ml"]
        else:
            raw = np.tile(self.base_q, (len(X), 1))
            a = self.adj["base"]
        raw = _monotone(raw)
        out = raw.copy()
        out[:, 0] -= a["90"]; out[:, 4] += a["90"]
        out[:, 1] -= a["70"]; out[:, 3] += a["70"]
        out[:, 0] = np.minimum(out[:, 0], out[:, 1])
        out[:, 4] = np.maximum(out[:, 4], out[:, 3])
        return out

    def p_up(self, X: pd.DataFrame) -> np.ndarray:
        if self.clf is None or self.k_up == 0:
            return np.full(len(X), self.base_rate)
        with gioi_han_luong():
            p = self.clf.predict_proba(X[self.features])[:, 1]
        return np.clip(self.base_rate + self.k_up * (p - self.base_rate), 0.01, 0.99)


# ======================= huấn luyện =======================
def train_horizon(feat: pd.DataFrame, horizon: str, cfg: Config) -> HorizonModel:
    with gioi_han_luong():
        return _train_horizon(feat, horizon, cfg)


def _train_horizon(feat: pd.DataFrame, horizon: str, cfg: Config) -> HorizonModel:
    h = HORIZONS[horizon]
    cols = feature_columns(feat)
    t0 = time.time()

    n = len(feat)
    # Giai đoạn hiệu chỉnh: theo cấu hình, nhưng co lại với coin lịch sử ngắn (tối đa 30% dữ liệu);
    # luôn giữ ít nhất 8 cửa sổ độc lập của khung và 30 ngày.
    cal_hours = max(min(cfg.calib_days[horizon] * 24, int(0.3 * n)), 8 * h, 24 * 30)
    cal_start = n - cal_hours - h               # các dòng còn biết được giá trị tương lai
    train_end = cal_start - h                    # khoảng trống h giờ chống rò rỉ
    if train_end < 2000:
        need = (2000 + cal_hours + 2 * h) / 24
        raise RuntimeError(f"chưa đủ lịch sử cho khung {horizon} (có {n / 24:.0f} ngày, cần ~{need:.0f})")

    g = fit_garch(feat["r1"].iloc[:train_end])
    har = fit_har(feat["r1"], h, train_end) if getattr(cfg, "sigma_kieu", "garch") == "har" else None
    sig = sigma_h(feat, g, h, cfg, har)
    fwd = np.log(feat["close"].shift(-h) / feat["close"])
    z = fwd / sig

    X = feat[cols]
    tr = np.arange(0, train_end, STRIDE[horizon])
    tr = tr[np.isfinite(z.iloc[tr].values)]
    ca = np.arange(cal_start, n - h)
    ca = ca[np.isfinite(z.iloc[ca].values)]
    Xtr, ztr = X.iloc[tr], z.iloc[tr].values
    Xca, zca = X.iloc[ca], z.iloc[ca].values

    # bỏ đặc trưng gần như trống trong tập huấn luyện
    keep = [c for c in cols if Xtr[c].notna().mean() > 0.05]
    Xtr, Xca = Xtr[keep], Xca[keep]

    # --- mô hình nền
    base_q = np.quantile(ztr, QS).tolist()
    bq = np.tile(base_q, (len(zca), 1))
    adj_base = {"90": cqr_adjust(bq[:, 0], bq[:, 4], zca, 0.10),
                "70": cqr_adjust(bq[:, 1], bq[:, 3], zca, 0.30)}

    # --- học máy phân vị
    qmodels = {q: HistGradientBoostingRegressor(loss="quantile", quantile=q, **GB_PARAMS).fit(Xtr, ztr)
               for q in QS}
    mq = _monotone(np.column_stack([qmodels[q].predict(Xca) for q in QS]))
    adj_ml = {"90": cqr_adjust(mq[:, 0], mq[:, 4], zca, 0.10),
              "70": cqr_adjust(mq[:, 1], mq[:, 3], zca, 0.30)}

    def score(q, a):
        return (interval_score(q[:, 0] - a["90"], q[:, 4] + a["90"], zca, 0.10)
                + interval_score(q[:, 1] - a["70"], q[:, 3] + a["70"], zca, 0.30))

    s_ml, s_base = score(mq, adj_ml), score(bq, adj_base)
    use_ml = chon_vung_hoc_may(horizon, s_ml, s_base)

    # --- xác suất tăng
    ytr = (ztr > 0).astype(int)
    yca = (zca > 0).astype(int)
    base_rate = float(ytr.mean())
    clf = HistGradientBoostingClassifier(**GB_PARAMS).fit(Xtr, ytr)
    pca = clf.predict_proba(Xca)[:, 1]
    best_k, best_b = 0.0, np.mean((base_rate - yca) ** 2)
    brier_base = best_b
    for k in np.linspace(0.1, 1.0, 10):
        b = np.mean((base_rate + k * (pca - base_rate) - yca) ** 2)
        if b < best_b:
            best_k, best_b = float(k), b

    metrics = {
        "rows_train": int(len(tr)), "rows_cal": int(len(ca)),
        "cal_from": str(feat.index[cal_start]), "cal_to": str(feat.index[n - h - 1]),
        "interval_score_ml": round(float(s_ml), 4), "interval_score_base": round(float(s_base), 4),
        "bands_model": "ml" if use_ml else "base",
        "brier_base": round(float(brier_base), 4), "brier_model": round(float(best_b), 4), "k_up": best_k,
        "garch": {k: round(v, 5) for k, v in g.items()},
        "sigma": "har" if har else "garch",
        "seconds": round(time.time() - t0, 1),
    }
    log.debug("Khung %s: %s", horizon, json.dumps(metrics, ensure_ascii=False))
    return HorizonModel(horizon, h, keep, g, qmodels, clf, base_q,
                        {"ml": adj_ml, "base": adj_base}, use_ml, best_k, base_rate, metrics, har=har)


def train_all(feat: pd.DataFrame, cfg: Config, symbol: str, horizons=None) -> dict:
    d = cfg.model_dir / symbol
    d.mkdir(parents=True, exist_ok=True)
    out = {}
    for hz in horizons or HORIZONS:
        p = d / f"model_{hz}.joblib"
        try:
            m = train_horizon(feat, hz, cfg)
            luu_an_toan(m, p)
            out[hz] = m.metrics
        except Exception as e:
            log.warning("%s khung %s: %s", symbol, hz, e)
            out[hz] = {"error": str(e)}
            if p.exists():
                p.unlink()          # không giữ mô hình cũ khi không huấn luyện lại được
    if horizons:                    # huan luyen 1 so khung -> giu chi so cac khung khac
        try:
            out = {**json.loads((d / "metrics.json").read_text(encoding="utf-8")), **out}
        except (OSError, ValueError):
            pass
    (d / "metrics.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def luu_an_toan(m, p) -> None:
    """Ghi file tạm → nạp thử → đổi tên. Bị ngắt giữa chừng thì file mô hình cũ còn nguyên (lỗi ADA 20/11: file ghi dở)."""
    tam = p.with_name(p.name + ".tam")
    try:
        joblib.dump(m, tam)
        joblib.load(tam)                                # ghi hỏng thì lỗi ở đây, chưa đụng file thật
        os.replace(tam, p)
    finally:
        if tam.exists():
            tam.unlink()


def load_model(cfg: Config, symbol: str, horizon: str) -> HorizonModel | None:
    p = cfg.model_dir / symbol / f"model_{horizon}.joblib"
    if not p.exists() and symbol == "BTCUSDT":          # mô hình v1.0 nằm ngay trong models/
        p = cfg.model_dir / f"model_{horizon}.joblib"
    if not p.exists():
        return None
    try:
        m = joblib.load(p)
    except Exception as e:                              # 1 file hỏng không làm mất dự báo các khung khác của coin
        log.error("%s khung %s: file mô hình hỏng (%s) – bỏ qua khung này, cần huấn luyện lại", symbol, horizon, type(e).__name__)
        return None
    if horizon in KHUNG_CHI_NEN:                       # mô hình huấn luyện trước 17/12/2026 có thể còn chọn vùng học máy
        m.use_ml_bands = False
    return m
