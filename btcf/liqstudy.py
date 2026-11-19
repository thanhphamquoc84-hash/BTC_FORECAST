"""Kiểm định: giá có bị "hút" về vùng tập trung thanh lý Long/Short hay không.

Giả thuyết và cách đo (đều trên dữ liệu chưa dùng để chọn tham số, mẫu lấy thưa, CI bootstrap khối):

  H1 — Hướng (nam châm):
    T1  Lợi nhuận tương lai 4h / 24h / 72h có tương quan với độ mất cân bằng thanh lý trong ±5%
        (imb > 0: nhiều Short bị thanh lý phía trên hơn Long phía dưới)?
    T2  "Cuộc đua rào": giá chạm +d% trước hay −d% trước (d = 2%, 4%, tối đa 7 ngày).
        So tỷ lệ chạm phía trên trước giữa nhóm imb cao nhất (Q5) và thấp nhất (Q1).
    T3  Nam châm trực tiếp: khi một phía có cụm thanh lý lớn hơn hẳn (≥ 1,5 lần) trong 0,5–8%,
        giá chạm cụm đó trước, hay chạm điểm đối xứng cùng khoảng cách phía bên kia trước?
        Không có hiệu ứng → 50%.
  H2 — Biên độ (dây chuyền):
    T4  Mật độ thanh lý quanh giá cao → biên độ 24h tới (chuẩn hóa theo biến động hiện tại) lớn hơn?

Kết luận chỉ được ghi "Có bằng chứng" khi khoảng tin cậy 99% loại trừ mức "không hiệu ứng"
VÀ hai nửa thời gian cho cùng dấu. Báo cáo ghi rõ số phép thử để tránh "ăn may".
"""
from __future__ import annotations

import base64
import io
import json
import logging
import math
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from . import liqmap
from .config import ROOT, Config, coin
from .db import DB
from .sources.binance_archive import load_oi_hourly, load_taker_share

log = logging.getLogger("btcf.liqstudy")
WARMUP_H = 720
RNG = np.random.default_rng(2026)


# ======================= thống kê =======================
def block_boot(n: int, stat, b: int = 10, reps: int = 2000) -> np.ndarray:
    """Bootstrap khối trên chỉ số 0..n-1 (giữ phụ thuộc thời gian)."""
    if n < 2 * b:
        return np.array([])
    nb = math.ceil(n / b)
    starts = np.arange(0, n - b + 1)
    out = []
    for _ in range(reps):
        s = RNG.choice(starts, nb)
        ix = (s[:, None] + np.arange(b)[None, :]).ravel()[:n]
        v = stat(ix)
        if v is not None and np.isfinite(v):
            out.append(v)
    return np.array(out)


def spearman(x, y) -> float:
    if len(x) < 10:
        return np.nan
    rx, ry = pd.Series(x).rank().values, pd.Series(y).rank().values
    return float(np.corrcoef(rx, ry)[0, 1])


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def summarize(name: str, est: float, boots: np.ndarray, null: float, halves: tuple, n: int,
              direction: str) -> dict:
    if boots.size:
        lo99, hi99 = np.percentile(boots, [0.5, 99.5])
        lo95, hi95 = np.percentile(boots, [2.5, 97.5])
    else:
        lo99 = hi99 = lo95 = hi95 = np.nan
    excl99 = np.isfinite(lo99) and (lo99 > null or hi99 < null)
    excl95 = np.isfinite(lo95) and (lo95 > null or hi95 < null)
    sgn = np.sign(est - null)
    same = all(np.isfinite(h) and np.sign(h - null) == sgn for h in halves) and sgn != 0
    if excl99 and same:
        verdict = "Có bằng chứng"
    elif excl95 or excl99:
        verdict = "Có dấu hiệu, chưa chắc"
    else:
        verdict = "Không có bằng chứng"
    return {"test": name, "estimate": est, "null": null, "ci95": [lo95, hi95], "ci99": [lo99, hi99],
            "half1": halves[0], "half2": halves[1], "n": n, "verdict": verdict, "direction": direction}


# ======================= tính đường đi tương lai =======================
def first_touch(H, L, t, up_px, dn_px, T):
    """Trả 1 nếu chạm up_px trước, 0 nếu chạm dn_px trước, nan nếu không/cùng nến."""
    h = H[t + 1:t + 1 + T]
    l = L[t + 1:t + 1 + T]
    iu = np.argmax(h >= up_px) if (h >= up_px).any() else None
    idn = np.argmax(l <= dn_px) if (l <= dn_px).any() else None
    if iu is None and idn is None:
        return np.nan
    if idn is None:
        return 1.0
    if iu is None:
        return 0.0
    if iu == idn:
        return np.nan
    return 1.0 if iu < idn else 0.0


# ======================= các phép thử =======================
def _quint(x: np.ndarray) -> np.ndarray:
    q = np.nanquantile(x, [0.2, 0.4, 0.6, 0.8])
    return np.searchsorted(q, x, side="right")          # 0..4


def run_tests(kl: pd.DataFrame, f: pd.DataFrame) -> dict:
    H, L, C = kl["high"].values, kl["low"].values, kl["close"].values
    n = len(C)
    lr = np.r_[np.nan, np.diff(np.log(C))]
    rv24 = pd.Series(lr).rolling(24).std().values
    valid = f["liq_imb_5"].notna().values
    first = int(np.argmax(valid)) + WARMUP_H if valid.any() else n
    res = {"tests": [], "charts": {}}

    def idx_range(stride, horizon):
        return np.arange(first, n - horizon - 1, stride)

    # ---- T1: tương quan lợi nhuận tương lai
    imb5 = f["liq_imb_5"].values
    for h in (4, 24, 72):
        ix = idx_range(h, h)
        ix = ix[np.isfinite(imb5[ix])]
        x, y = imb5[ix], np.log(C[ix + h] / C[ix])
        est = spearman(x, y)
        boots = block_boot(len(ix), lambda s: spearman(x[s], y[s]))
        m = len(ix) // 2
        res["tests"].append(summarize(f"T1 · IC mất cân bằng ±5% → lợi nhuận {h}h", est, boots, 0.0,
                                      (spearman(x[:m], y[:m]), spearman(x[m:], y[m:])), len(ix),
                                      "dương = giá đi về phía nhiều thanh lý"))
        if h == 24:
            q = _quint(x)
            res["charts"]["t1"] = [float(np.mean(y[q == k]) * 100) if (q == k).any() else np.nan for k in range(5)]

    # ---- T2: cuộc đua rào ±d
    for d in (0.02, 0.04):
        ix = idx_range(12, 168)
        ix = ix[np.isfinite(imb5[ix])]
        out = np.array([first_touch(H, L, t, C[t] * (1 + d), C[t] * (1 - d), 168) for t in ix])
        ok = np.isfinite(out)
        x, y = imb5[ix][ok], out[ok]
        q = _quint(x)

        def stat(s, x=x, y=y, q=q):
            a, b = y[s][q[s] == 4], y[s][q[s] == 0]
            return a.mean() - b.mean() if a.size and b.size else None
        est = stat(np.arange(len(y)))
        m = len(y) // 2
        halves = (stat(np.arange(m)), stat(np.arange(m, len(y))))
        res["tests"].append(summarize(f"T2 · Chạm +{d:.0%} trước −{d:.0%}: nhóm Q5 − Q1", est,
                                      block_boot(len(y), stat), 0.0, halves, len(y),
                                      "dương = giá đi về phía nhiều thanh lý"))
        if d == 0.02:
            res["charts"]["t2"] = []
            for k in range(5):
                yy = y[q == k]
                lo, hi = wilson(int(yy.sum()), len(yy))
                res["charts"]["t2"].append((float(yy.mean()) if yy.size else np.nan, lo, hi, len(yy)))

    # ---- T3: nam châm trực tiếp
    plr = f["liq_peak_lr"].values
    upx, dpx = f["liq_up_peak_px"].values, f["liq_dn_peak_px"].values
    ix = idx_range(12, 168)
    rec = []
    for t in ix:
        if not (np.isfinite(plr[t]) and np.isfinite(upx[t]) and np.isfinite(dpx[t])):
            continue
        if plr[t] >= math.log(1.5):
            dd = math.log(upx[t] / C[t])
            o = first_touch(H, L, t, upx[t], C[t] * math.exp(-dd), 168)
        elif plr[t] <= -math.log(1.5):
            dd = math.log(C[t] / dpx[t])
            o = first_touch(H, L, t, C[t] * math.exp(dd), dpx[t], 168)
            o = 1 - o if np.isfinite(o) else o
        else:
            continue
        if np.isfinite(o):
            rec.append((o, dd))
    if rec:
        y = np.array([r[0] for r in rec])
        dist = np.array([r[1] for r in rec])
        m = len(y) // 2
        res["tests"].append(summarize("T3 · Chạm cụm thanh lý lớn trước điểm đối xứng", float(y.mean()),
                                      block_boot(len(y), lambda s: y[s].mean()), 0.5,
                                      (y[:m].mean(), y[m:].mean()), len(y), "trên 50% = có lực hút"))
        res["charts"]["t3"] = []
        for lab, mk in (("0,5–3%", dist < math.log(1.03)), ("3–8%", dist >= math.log(1.03)), ("tất cả", dist > -1)):
            yy = y[mk]
            lo, hi = wilson(int(yy.sum()), len(yy))
            res["charts"]["t3"].append((lab, float(yy.mean()) if yy.size else np.nan, lo, hi, len(yy)))

    # ---- T4: biên độ — PHÂN TẦNG theo trạng thái biến động.
    # Lý do: vị thế tích tụ sát giá khi thị trường yên (ít bị quét), và sau giai đoạn yên biến động
    # thường tăng trở lại. Không phân tầng sẽ ra "mật độ cao → biên độ lớn" giả tạo.
    dens = f["liq_dens_5"].values
    rv720 = pd.Series(lr).rolling(720).std().values
    ix = idx_range(24, 24)
    ix = ix[np.isfinite(dens[ix]) & np.isfinite(rv24[ix]) & (rv24[ix] > 0) & np.isfinite(rv720[ix])]
    amp = np.array([math.log(H[t + 1:t + 25].max() / L[t + 1:t + 25].min()) for t in ix]) / (rv24[ix] * math.sqrt(24))
    x = dens[ix]
    regime = _quint(np.log(rv24[ix] / rv720[ix]))
    qs = np.zeros(len(ix), dtype=int)
    for g in range(5):
        mk = regime == g
        if mk.sum() >= 25:
            qs[mk] = _quint(x[mk])

    def stat4(s, q=qs, a=amp, g=regime):
        vals, wts = [], []
        for k in range(5):
            mk = g[s] == k
            hi_, lo_ = a[s][mk & (q[s] == 4)], a[s][mk & (q[s] == 0)]
            if hi_.size >= 3 and lo_.size >= 3:
                vals.append(hi_.mean() / lo_.mean() - 1)
                wts.append(mk.sum())
        return float(np.average(vals, weights=wts)) if vals else None
    m = len(ix) // 2
    res["tests"].append(summarize("T4 · Biên độ 24h: mật độ cao / thấp − 1 (cùng trạng thái biến động)",
                                  stat4(np.arange(len(ix))), block_boot(len(ix), stat4), 0.0,
                                  (stat4(np.arange(m)), stat4(np.arange(m, len(ix)))), len(ix),
                                  "dương = nhiều thanh lý gần giá → biến động mạnh hơn"))
    res["charts"]["t4"] = [float(amp[qs == k].mean()) if (qs == k).any() else np.nan for k in range(5)]
    res["period"] = [str(kl.index[min(first, n - 1)]), str(kl.index[-1])]
    return res


# ======================= biểu đồ =======================
def _png(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight", facecolor="white")
    import matplotlib.pyplot as plt
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


def charts(kl, f, m, hm, res, symbol) -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LogNorm
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                         "axes.spines.right": False})
    out = {}
    blue, orange, grey = "#2f7be0", "#ef8a2a", "#8b95a1"

    if hm and len(hm["t"]):
        t = pd.DatetimeIndex(hm["t"])
        seg = kl.loc[t - pd.Timedelta(hours=1)]
        lo, hi = seg["low"].min() * 0.9, seg["high"].max() * 1.1
        i0 = int((math.log(lo) - hm["base"]) / hm["w"])
        i1 = int((math.log(hi) - hm["base"]) / hm["w"])
        z = hm["mass"][:, i0:i1].T + 1e-9
        fig, ax = plt.subplots(figsize=(11, 4.6))
        ext = [0, len(t), hm["base"] + i0 * hm["w"], hm["base"] + i1 * hm["w"]]   # trục dọc = ln(giá)
        nz = z[z > 1e-8]
        vmax = np.quantile(nz, 0.995) if nz.size else 1.0
        vmin = np.quantile(nz, 0.5) if nz.size else vmax / 1e3
        ax.imshow(np.clip(z, vmin, None), aspect="auto", origin="lower", extent=ext, cmap="viridis",
                  norm=LogNorm(vmin=vmin, vmax=vmax))
        ax.plot(np.arange(len(t)) + 0.5, np.log(seg["close"].values), color="white", lw=1.4)
        yt = np.linspace(ext[2], ext[3], 6)
        ax.set_yticks(yt)
        ax.set_yticklabels([f"{math.exp(v):,.0f}".replace(",", ".") for v in yt])
        ticks = np.linspace(0, len(t) - 1, 6).astype(int)
        ax.set_xticks(ticks)
        ax.set_xticklabels([t[i].strftime("%d/%m") for i in ticks])
        ax.set_title(f"{coin(symbol)} — bản đồ thanh lý ước lượng {len(t) // 24} ngày gần nhất (sáng = nhiều lệnh)",
                     loc="left", fontsize=11)
        out["heat"] = _png(fig)

    if m is not None:
        c = float(kl["close"].iloc[-1])
        snap = m.snapshot(c, 0.12)
        fig, ax = plt.subplots(figsize=(6.2, 5.2))
        ax.barh(snap["price"], -snap["long"], height=snap["price"] * 0.0024, color=orange, label="Long bị thanh lý (giá giảm tới)")
        ax.barh(snap["price"], snap["short"], height=snap["price"] * 0.0024, color=blue, label="Short bị thanh lý (giá tăng tới)")
        ax.axhline(c, color="black", lw=1.2, ls="--")
        ax.text(ax.get_xlim()[1], c, f" {c:,.0f}".replace(",", "."), va="center", fontsize=9)
        ax.set_xticks([])
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}".replace(",", ".")))
        ax.legend(loc="lower right", fontsize=8, frameon=False)
        ax.set_title("Hiện tại: ±12% quanh giá", loc="left", fontsize=11)
        out["snap"] = _png(fig)

    if "t2" in res["charts"]:
        d = res["charts"]["t2"]
        fig, ax = plt.subplots(figsize=(6.2, 3.8))
        xs = np.arange(5)
        p = [v[0] * 100 for v in d]
        err = [[(v[0] - v[1]) * 100 for v in d], [(v[2] - v[0]) * 100 for v in d]]
        ax.bar(xs, p, color=[grey, grey, grey, grey, grey], width=0.6)
        ax.bar([0, 4], [p[0], p[4]], color=[orange, blue], width=0.6)
        ax.errorbar(xs, p, yerr=err, fmt="none", ecolor="black", capsize=4, lw=1)
        ax.axhline(50, color="black", lw=1, ls="--")
        ax.set_xticks(xs)
        ax.set_xticklabels(["Q1\nnhiều Long\nphía dưới", "Q2", "Q3", "Q4", "Q5\nnhiều Short\nphía trên"])
        ax.set_ylabel("% lần chạm +2% trước −2%")
        ax.set_ylim(min(30, min(p) - 8), max(70, max(p) + 8))
        ax.set_title("T2 · Cuộc đua ±2% theo nhóm mất cân bằng", loc="left", fontsize=11)
        out["t2"] = _png(fig)

    if "t3" in res["charts"]:
        d = res["charts"]["t3"]
        fig, ax = plt.subplots(figsize=(6.2, 3.8))
        xs = np.arange(len(d))
        p = [v[1] * 100 for v in d]
        err = [[(v[1] - v[2]) * 100 for v in d], [(v[3] - v[1]) * 100 for v in d]]
        ax.bar(xs, p, color=[grey, grey, blue], width=0.55)
        ax.errorbar(xs, p, yerr=err, fmt="none", ecolor="black", capsize=4, lw=1)
        ax.axhline(50, color="black", lw=1, ls="--")
        ax.set_xticks(xs)
        ax.set_xticklabels([f"cụm cách {v[0]}\n(n = {v[4]})" for v in d])
        ax.set_ylabel("% lần chạm cụm lớn trước")
        ax.set_ylim(min(30, min(p) - 8), max(70, max(p) + 8))
        ax.set_title("T3 · Nam châm: chạm cụm lớn trước điểm đối xứng?", loc="left", fontsize=11)
        out["t3"] = _png(fig)

    if "t4" in res["charts"]:
        d = res["charts"]["t4"]
        fig, ax = plt.subplots(figsize=(6.2, 3.8))
        ax.bar(np.arange(5), d, color=[grey] * 4 + [blue], width=0.6)
        ax.set_xticks(np.arange(5))
        ax.set_xticklabels(["Q1\nít", "Q2", "Q3", "Q4", "Q5\nnhiều"])
        ax.set_ylabel("Biên độ 24h / biến động kỳ vọng")
        ax.set_title("T4 · Mật độ thanh lý quanh giá và biên độ sau đó\n(nhóm chia trong từng trạng thái biến động)", loc="left", fontsize=11)
        out["t4"] = _png(fig)
    return out


# ======================= chạy & báo cáo =======================
def _fmt(v, pct=False):
    if v is None or not np.isfinite(v):
        return "–"
    if pct == "rel":
        return f"{v * 100:+.1f}%".replace(".", ",")
    return (f"{v * 100:+.1f} điểm %" if pct else f"{v:+.3f}").replace(".", ",")


def _fmt_test(t):
    pct = "rel" if t["test"].startswith("T4") else t["test"].startswith(("T2", "T3"))
    est = t["estimate"] - (t["null"] if t["test"].startswith("T3") else 0)
    lo, hi = (np.array(t["ci99"]) - (t["null"] if t["test"].startswith("T3") else 0))
    return _fmt(est, pct), f"[{_fmt(lo, pct)}; {_fmt(hi, pct)}]", _fmt(t["half1"] - (0.5 if t["test"].startswith("T3") else 0), pct), \
        _fmt(t["half2"] - (0.5 if t["test"].startswith("T3") else 0), pct)


def sensitivity(kl, oi, taker, base_res) -> list:
    """Bản đồ là mô hình → kiểm tra kết luận T2 (±2%) có đổi khi đổi giả định không."""
    variants = [
        ("Mặc định: bán rã 7 ngày, 5x–100x", None, 168),
        ("Bán rã 3 ngày", None, 72),
        ("Bán rã 14 ngày", None, 336),
        ("Đòn bẩy cao hơn (nhiều 50x–100x)", {10: 0.15, 25: 0.25, 50: 0.30, 100: 0.30}, 168),
        ("Đòn bẩy thấp hơn (nhiều 3x–10x)", {3: 0.30, 5: 0.30, 10: 0.30, 25: 0.10}, 168),
    ]
    out = []
    for name, lev, hl in variants:
        if lev is None and hl == 168:
            t = next(x for x in base_res["tests"] if x["test"].startswith("T2") and "2%" in x["test"])
        else:
            f, _, _ = liqmap.compute(kl, oi, taker, lev, half_life_h=hl)
            t = next(x for x in run_tests(kl, f)["tests"] if x["test"].startswith("T2") and "2%" in x["test"])
        out.append((name, t["estimate"], t["ci99"], t["verdict"]))
    return out


def run_study(cfg: Config, db: DB, symbol: str, with_sensitivity: bool = True, out_dir=None) -> dict:
    kl = db.load_klines(symbol, "1h")
    oi = load_oi_hourly(db, symbol)
    if kl.empty or oi.empty:
        raise RuntimeError(f"{symbol}: thiếu nến hoặc OI — chạy `python run.py liqdata --only {symbol}` trước")
    taker = load_taker_share(db, symbol)
    f, m, hm = liqmap.compute(kl, oi, taker, cfg.liq_leverage, cfg.liq_mm, cfg.liq_half_life_h, keep_heatmap_h=24 * 30)
    days = f["liq_imb_5"].notna().sum() / 24
    if days < 120:
        raise RuntimeError(f"{symbol}: OI chỉ có {days:.0f} ngày — cần ≥ 120 ngày để kiểm định")
    res = run_tests(kl, f)
    res["symbol"] = symbol
    res["oi_days"] = float(days)
    res["sens"] = sensitivity(kl, oi, taker, res) if with_sensitivity else []
    pics = charts(kl, f, m, hm, res, symbol)
    from pathlib import Path
    out_dir = Path(out_dir) if out_dir else ROOT / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    html_path = out_dir / f"liq_study_{symbol}.html"
    html_path.write_text(render_html(res, pics), encoding="utf-8")
    json_path = out_dir / f"liq_study_{symbol}.json"
    json_path.write_text(json.dumps({k: v for k, v in res.items() if k != "charts"}, ensure_ascii=False, indent=1,
                                    default=lambda o: None if isinstance(o, float) and not np.isfinite(o) else str(o)),
                         encoding="utf-8")
    res["html"] = str(html_path)
    return res


VERDICT_COLOR = {"Có bằng chứng": "#2fa36b", "Có dấu hiệu, chưa chắc": "#ef8a2a", "Không có bằng chứng": "#8b95a1"}


def render_html(res: dict, pics: dict) -> str:
    sym = coin(res["symbol"])
    rows = ""
    for t in res["tests"]:
        est, ci, h1, h2 = _fmt_test(t)
        col = VERDICT_COLOR[t["verdict"]]
        rows += (f"<tr><td>{t['test']}</td><td class=num>{est}</td><td class=num>{ci}</td>"
                 f"<td class=num>{h1}</td><td class=num>{h2}</td><td class=num>{t['n']}</td>"
                 f"<td><span class=pill style='background:{col}'>{t['verdict']}</span><div class=sub>{t['direction']}</div></td></tr>")
    sens = "".join(f"<tr><td>{n}</td><td class=num>{_fmt(e, True)}</td><td class=num>[{_fmt(c[0], True)}; {_fmt(c[1], True)}]</td>"
                   f"<td><span class=pill style='background:{VERDICT_COLOR[v]}'>{v}</span></td></tr>"
                   for n, e, c, v in res.get("sens", []))
    sens_block = ("<h2>Độ nhạy với giả định của bản đồ (T2, ±2%)</h2><div class='card wrap'><table><tr><th>Giả định</th>"
                  "<th>Q5 − Q1</th><th>CI 99%</th><th>Kết luận</th></tr>" + sens + "</table><p class=sub>Nếu kết luận đổi khi "
                  "đổi giả định đòn bẩy hay thời gian giữ lệnh, hiệu ứng không đáng tin.</p></div>") if sens else ""
    main = [t for t in res["tests"] if t["test"].startswith(("T2", "T3"))]
    strong = [t for t in main if t["verdict"] == "Có bằng chứng"]
    if strong:
        sign = np.sign(strong[0]["estimate"] - strong[0]["null"])
        lead = ("Có bằng chứng giá <b>đi về phía</b> vùng tập trung thanh lý." if sign > 0
                else "Có bằng chứng giá <b>đi ngược</b> vùng tập trung thanh lý (bật ra, không bị hút).")
    elif any(t["verdict"] != "Không có bằng chứng" for t in main):
        lead = "Có dấu hiệu nhưng chưa đủ chắc để kết luận giá bị hút về vùng thanh lý."
    else:
        lead = "Không tìm thấy bằng chứng giá bị hút về vùng tập trung thanh lý, khi so với mức ngẫu nhiên."
    t4 = next((t for t in res["tests"] if t["test"].startswith("T4")), None)
    lead2 = ""
    if t4 and t4["verdict"] == "Có bằng chứng":
        lead2 = (f" Mật độ thanh lý gần giá <b>có liên hệ với biên độ</b> 24h sau đó "
                 f"(biên độ nhóm cao hơn nhóm thấp {_fmt(t4['estimate'], 'rel')}).")
    img = lambda k: f"<img src='data:image/png;base64,{pics[k]}'>" if k in pics else ""  # noqa: E731
    now = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")
    return f"""<!doctype html><html lang=vi><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>
<title>Vùng thanh lý {sym}</title><style>
:root{{--ink:#1b2330;--quiet:#6b7480;--line:#e3e7ec;--bg:#f6f7f9;--navy:#0f2747}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 Inter,system-ui,sans-serif}}
main{{max-width:1080px;margin:0 auto;padding:28px 16px 60px}}
h1{{color:var(--navy);font-size:28px;margin:0 0 4px}} h2{{color:var(--navy);margin:34px 0 10px;font-size:20px}}
.sub{{color:var(--quiet);font-size:12.5px}} .card{{background:#fff;border:1px solid var(--line);border-radius:14px;padding:18px;margin:14px 0}}
.lead{{font-size:18px}} img{{max-width:100%;display:block;margin:6px auto}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:14px}}
table{{width:100%;border-collapse:collapse;font-size:13.5px}} th{{text-align:left;background:var(--navy);color:#fff;padding:8px}}
td{{border-bottom:1px solid var(--line);padding:8px;vertical-align:top}} td.num{{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}}
.pill{{color:#fff;border-radius:20px;padding:2px 10px;font-size:12px;white-space:nowrap}}
.wrap{{overflow-x:auto}} li{{margin:4px 0}}
</style></head><body><main>
<div class=sub>Kiểm định giả thuyết · {now}</div>
<h1>Giá có bị hút về vùng nhiều lệnh Long/Short? — {sym}</h1>
<div class=sub>Giai đoạn {res['period'][0][:10]} → {res['period'][1][:10]} · {res['oi_days']:.0f} ngày có OI · mẫu lấy thưa, khoảng tin cậy bootstrap khối</div>
<div class="card lead">{lead}{lead2}</div>
<h2>Bản đồ thanh lý ước lượng</h2>
<div class=card>{img('heat')}<div class=sub>Ước lượng từ thay đổi OI Binance USDⓈ-M, đòn bẩy giả định, không phải dữ liệu vị thế thật.</div></div>
<div class=grid><div class=card>{img('snap')}</div><div class=card>{img('t2')}</div></div>
<div class=grid><div class=card>{img('t3')}</div><div class=card>{img('t4')}</div></div>
<h2>Kết quả {len(res['tests'])} phép thử</h2>
<div class="card wrap"><table><tr><th>Phép thử</th><th>Ước lượng</th><th>CI 99%</th><th>Nửa đầu</th><th>Nửa sau</th><th>n</th><th>Kết luận</th></tr>{rows}</table>
<p class=sub>T1: hệ số Spearman. T2, T4: chênh lệch giữa nhóm cao nhất và thấp nhất. T3: chênh so với 50%. “Có bằng chứng” = CI 99% loại trừ 0 và hai nửa cùng dấu.
Với {len(res['tests'])} phép thử, xác suất ít nhất một phép “có dấu hiệu” do ngẫu nhiên ở mức 95% là khoảng {(1 - 0.95 ** len(res['tests'])) * 100:.0f}%.</p></div>
{sens_block}
<h2>Cách đọc và giới hạn</h2><div class=card><ul>
<li><b>Bản đồ là ước lượng.</b> Sàn không công bố vị thế; mức thanh lý suy ra từ ΔOI, giá vào lệnh xấp xỉ, đòn bẩy giả định và tỷ phần mua chủ động. Chỉ dùng OI Binance.</li>
<li><b>Vì sao cần so với mức ngẫu nhiên.</b> Cụm thanh lý luôn nằm sát giá ở cả hai phía, nên giá “chạm cụm” rất thường xuyên. Câu hỏi đúng là: giá có chạm phía nhiều lệnh <i>trước</i> phía ít lệnh hơn mức 50/50 không.</li>
<li><b>Tương quan không phải lợi nhuận giao dịch.</b> Chưa trừ phí, trượt giá, funding; một lợi thế vài điểm phần trăm có thể biến mất sau chi phí.</li>
<li><b>Mẫu chồng lấn.</b> Cửa sổ 7 ngày của các mẫu cách nhau 12 giờ chồng lên nhau; bootstrap khối đã tính đến điều này nhưng CI vẫn có thể hơi hẹp.</li>
<li><b>Kiểm tra lại định kỳ.</b> Chạy lại mỗi quý; hiệu ứng thị trường có thể xuất hiện rồi biến mất.</li>
</ul></div>
</main></body></html>"""


def telegram_summary(res: dict) -> str:
    lines = [f"🧲 <b>Kiểm định vùng thanh lý — {coin(res['symbol'])}</b>",
             f"{res['period'][0][:10]} → {res['period'][1][:10]}"]
    for t in res["tests"]:
        mark = {"Có bằng chứng": "✅", "Có dấu hiệu, chưa chắc": "🟠", "Không có bằng chứng": "⚪"}[t["verdict"]]
        lines.append(f"{mark} {t['test']}: {_fmt_test(t)[0]}")
    lines.append(f"Báo cáo: {res['html']}")
    return "\n".join(lines)
