"""Kiểm định lịch sử: trạng thái xu hướng và tín hiệu đổi chiều có đáng tin không.

Với mỗi khung:
  A. Trạng thái → lợi nhuận tiếp theo: khi hệ thống chấm TĂNG, giá có thường tăng tiếp hơn khi chấm GIẢM?
  B. Tín hiệu đổi chiều, 2 cấp:
       Cấp 2 — gãy cấu trúc (đóng nến qua đỉnh/đáy gần nhất): sớm hơn, hay báo nhầm hơn.
       Cấp 3 — đổi hẳn trạng thái (TĂNG → GIẢM hoặc ngược lại): muộn hơn, chắc hơn.
     Đo: tỷ lệ đúng hướng sau đó · tỷ lệ báo nhầm (giá quay lại qua mốc vừa phá) ·
         đến muộn bao nhiêu (giá đã chạy bao xa từ đỉnh/đáy khi tín hiệu xuất hiện).
Mẫu lấy thưa (không chồng lấn), CI bootstrap khối, so với tỷ lệ gốc.
"""
from __future__ import annotations

import base64
import io
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import trend
from .config import ROOT, coin
from .liqstudy import block_boot


def state_stats(a: pd.DataFrame, E: int) -> dict:
    c = a["close"].values
    st = a["state"].values
    ix = np.arange(0, len(c) - E, E)
    fwd = np.log(c[ix + E] / c[ix])
    s = st[ix]
    out = {}
    for k in (-1, 0, 1):
        y = fwd[s == k]
        out[k] = {"n": int(y.size), "mean": float(y.mean()) if y.size else np.nan,
                  "pos": float((y > 0).mean()) if y.size else np.nan}

    def diff(sel):
        u, d = fwd[sel][s[sel] == 1], fwd[sel][s[sel] == -1]
        return u.mean() - d.mean() if u.size > 2 and d.size > 2 else None
    est = diff(np.arange(len(ix)))
    boots = block_boot(len(ix), diff, b=8)
    m = len(ix) // 2
    out["diff"] = est
    out["ci"] = list(np.percentile(boots, [2.5, 97.5])) if boots.size else [np.nan, np.nan]
    out["halves"] = (diff(np.arange(m)), diff(np.arange(m, len(ix))))
    out["base_pos"] = float((fwd > 0).mean())
    return out


def event_stats(a: pd.DataFrame, E: int, level: int) -> dict:
    """level 2: gãy cấu trúc · level 3: đổi hẳn trạng thái."""
    c, h, l = a["close"].values, a["high"].values, a["low"].values
    n = len(c)
    if level == 2:
        ev = [(j, int(a["break"].iat[j]), a["swing_lo"].iat[j - 1] if a["break"].iat[j] < 0 else a["swing_hi"].iat[j - 1])
              for j in range(1, n - E) if a["break"].iat[j] != 0]
    else:
        st = a["state"].values
        ev, last = [], 0
        for j in range(1, n - E):
            if st[j] != 0 and st[j] != last and last != 0:
                ev.append((j, int(st[j]), np.nan))
            if st[j] != 0:
                last = st[j]
    rec = []
    prev_j = 0
    for j, d, lvl in ev:
        fwd = d * np.log(c[j + E] / c[j])
        seg_h, seg_l = h[prev_j:j + 1], l[prev_j:j + 1]
        if d < 0:                                    # tín hiệu giảm: đã rơi bao xa từ đỉnh
            pk = int(np.argmax(seg_h)) + prev_j
            lag = c[j] / h[pk] - 1
            false = bool(np.isfinite(lvl) and (c[j + 1:j + E + 1] > lvl).any())
        else:
            pk = int(np.argmin(seg_l)) + prev_j
            lag = c[j] / l[pk] - 1
            false = bool(np.isfinite(lvl) and (c[j + 1:j + E + 1] < lvl).any())
        rec.append((fwd, lag, j - pk, false, d))
        prev_j = j
    if not rec:
        return {"n": 0}
    fwd = np.array([r[0] for r in rec])
    lag = np.array([abs(r[1]) for r in rec])
    bars_ = np.array([r[2] for r in rec])
    false = np.array([r[3] for r in rec])
    dirs = np.array([r[4] for r in rec])
    allf = np.log(c[E:] / c[:-E])
    base = float(np.mean([(np.sign(d) * allf > 0).mean() for d in dirs]))   # tỷ lệ gốc theo đúng tỷ lệ tăng/giảm
    ok = fwd > 0
    boots = block_boot(len(ok), lambda s: ok[s].mean() - base, b=5)
    return {"n": len(rec), "hit": float(ok.mean()), "base": base,
            "ci": list(np.percentile(boots, [2.5, 97.5]) + base) if boots.size else [np.nan, np.nan],
            "false": float(false.mean()) if level == 2 else np.nan,
            "lag_med": float(np.median(lag)), "bars_med": float(np.median(bars_)),
            "gain_med": float(np.median(fwd)), "n_up": int((dirs > 0).sum()), "n_dn": int((dirs < 0).sum())}


def _png(fig) -> str:
    import matplotlib.pyplot as plt
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


def charts(kl, analyses, stats, symbol) -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    green, red, grey, blue = "#2fa36b", "#d9534f", "#c9ced6", "#2f7be0"
    pics = {}
    a = analyses.get("1w")
    if a is not None and not a.empty:
        a = a.iloc[-365:]
        fig, ax = plt.subplots(figsize=(11, 4.4))
        x = np.arange(len(a))
        col = {1: green, 0: grey, -1: red}
        for i in range(len(a)):
            ax.axvspan(i - 0.5, i + 0.5, color=col[int(a.state.iat[i])], alpha=0.16, lw=0)
        ax.plot(x, a.close.values, color="#1b2330", lw=1.4, label="Giá đóng nến ngày")
        ax.plot(x, a.ma.values, color=blue, lw=1.4, label="MA 99 ngày")
        for i in np.where(a["break"].values != 0)[0]:
            d = a["break"].iat[i]
            ax.scatter(i, a.close.iat[i], marker="v" if d < 0 else "^", s=70, color=red if d < 0 else green, zorder=5)
        ticks = np.linspace(0, len(a) - 1, 7).astype(int)
        ax.set_xticks(ticks)
        ax.set_xticklabels([a.index[i].strftime("%m/%Y") for i in ticks])
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}".replace(",", ".")))
        ax.legend(loc="upper left", frameon=False, fontsize=9)
        ax.set_title(f"{coin(symbol)} — xu hướng khung tuần 12 tháng qua (nền xanh = TĂNG, đỏ = GIẢM; ▲▼ = gãy cấu trúc)", loc="left", fontsize=11)
        pics["price"] = _png(fig)

    fig, axes = plt.subplots(1, 4, figsize=(12, 3.4), sharey=False)
    for ax, tf in zip(axes, trend.TFS):
        s = stats.get(tf.key)
        if not s:
            ax.axis("off")
            continue
        v = [s["state"][k]["mean"] * 100 for k in (-1, 0, 1)]
        ax.bar([0, 1, 2], v, color=[red, grey, green], width=0.6)
        ax.axhline(0, color="black", lw=0.8)
        ax.set_xticks([0, 1, 2])
        ax.set_xticklabels(["GIẢM", "NGANG", "TĂNG"])
        ax.set_title(f"{tf.name}: lợi nhuận TB\n{tf.eval_bars} nến {tf.rule} sau đó (%)", fontsize=10, loc="left")
    pics["state"] = _png(fig)

    fig, ax = plt.subplots(figsize=(7.5, 4))
    xs, labels = [], []
    for i, tf in enumerate(trend.TFS):
        s = stats.get(tf.key)
        if not s:
            continue
        for lv, mk, cc in ((2, "o", "#ef8a2a"), (3, "s", blue)):
            e = s[f"ev{lv}"]
            if e.get("n", 0) >= 5:
                ax.scatter(e["lag_med"] * 100, e["hit"] * 100, s=40 + min(e["n"], 300) * 0.4, marker=mk, color=cc, alpha=0.85)
                ax.annotate(f"{tf.name} · cấp {lv}", (e["lag_med"] * 100, e["hit"] * 100),
                            xytext=(8, 6) if lv == 2 else (8, -13), textcoords="offset points", fontsize=9)
    ax.axhline(50, color="black", lw=0.8, ls="--")
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}%".replace(".", ",")))
    ax.set_xlabel("Đến muộn: giá đã chạy bao xa từ đỉnh/đáy khi có tín hiệu (trung vị, thang log)")
    ax.set_ylabel("% lần giá đi đúng hướng tín hiệu")
    ax.set_title("Sớm hay chắc? (cam = gãy cấu trúc, xanh = đổi hẳn trạng thái)", loc="left", fontsize=11)
    pics["tradeoff"] = _png(fig)
    return pics


def _p(v, signed=False):
    if v is None or not np.isfinite(v):
        return "–"
    return (f"{v * 100:+.1f}%" if signed else f"{v * 100:.0f}%").replace(".", ",")


def run_trend_study(db, symbol: str, out_dir=None) -> dict:
    kl = db.load_klines(symbol, "1h")
    if kl.empty:
        raise RuntimeError(f"{symbol}: chưa có dữ liệu nến")
    analyses, stats = {}, {}
    for tf in trend.TFS:
        a = trend.analyze(kl, tf)
        a = a.iloc[tf.ma:] if not a.empty else a
        if len(a) < 6 * tf.eval_bars:
            continue
        analyses[tf.key] = a
        stats[tf.key] = {"state": state_stats(a, tf.eval_bars),
                         "ev2": event_stats(a, tf.eval_bars, 2), "ev3": event_stats(a, tf.eval_bars, 3)}
    pics = charts(kl, analyses, stats, symbol)
    out_dir = Path(out_dir) if out_dir else ROOT / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"trend_study_{symbol}.html"
    path.write_text(render(symbol, kl, stats, pics), encoding="utf-8")
    return {"symbol": symbol, "stats": stats, "html": str(path)}


def render(symbol, kl, stats, pics) -> str:
    sym = coin(symbol)
    rows_a, rows_e = "", ""
    for tf in trend.TFS:
        s = stats.get(tf.key)
        if not s:
            continue
        st = s["state"]
        sig = (np.isfinite(st["ci"][0]) and st["ci"][0] > 0 and all(h is not None and h > 0 for h in st["halves"]))
        rows_a += (f"<tr><td><b>{tf.name}</b><div class=sub>nến {tf.rule}, MA {tf.ma}, đánh giá {tf.eval_bars} nến</div></td>"
                   f"<td class=num>{_p(st[1]['mean'], True)}<div class=sub>tăng {_p(st[1]['pos'])} · n={st[1]['n']}</div></td>"
                   f"<td class=num>{_p(st[0]['mean'], True)}<div class=sub>tăng {_p(st[0]['pos'])} · n={st[0]['n']}</div></td>"
                   f"<td class=num>{_p(st[-1]['mean'], True)}<div class=sub>tăng {_p(st[-1]['pos'])} · n={st[-1]['n']}</div></td>"
                   f"<td class=num>{_p(st['diff'], True)}<div class=sub>CI95 [{_p(st['ci'][0], True)}; {_p(st['ci'][1], True)}]</div></td>"
                   f"<td>{'<span class=pill style=background:#2fa36b>có giá trị</span>' if sig else '<span class=pill style=background:#8b95a1>chưa chắc</span>'}</td></tr>")
        for lv, name in ((2, "Cấp 2 · gãy cấu trúc"), (3, "Cấp 3 · đổi hẳn trạng thái")):
            e = s[f"ev{lv}"]
            if e.get("n", 0) == 0:
                continue
            better = np.isfinite(e["ci"][0]) and e["ci"][0] > e["base"]
            rows_e += (f"<tr><td><b>{tf.name}</b> · {name}</td><td class=num>{e['n']}<div class=sub>▲{e['n_up']} ▼{e['n_dn']}</div></td>"
                       f"<td class=num>{_p(e['hit'])}<div class=sub>gốc {_p(e['base'])}</div></td>"
                       f"<td class=num>{_p(e['false']) if lv == 2 else '–'}</td>"
                       f"<td class=num>{_p(e['lag_med'])}<div class=sub>{e['bars_med']:.0f} nến</div></td>"
                       f"<td class=num>{_p(e['gain_med'], True)}</td>"
                       f"<td>{'<span class=pill style=background:#2fa36b>tốt hơn ngẫu nhiên</span>' if better else '<span class=pill style=background:#8b95a1>chưa hơn ngẫu nhiên</span>'}</td></tr>")
    img = lambda k: f"<img src='data:image/png;base64,{pics[k]}'>" if k in pics else ""  # noqa: E731
    now = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")
    return f"""<!doctype html><html lang=vi><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>
<title>Xu hướng {sym}</title><style>
:root{{--ink:#1b2330;--quiet:#6b7480;--line:#e3e7ec;--bg:#f6f7f9;--navy:#0f2747}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 Inter,system-ui,sans-serif}}
main{{max-width:1080px;margin:0 auto;padding:28px 16px 60px}} h1{{color:var(--navy);font-size:28px;margin:0 0 4px}}
h2{{color:var(--navy);margin:34px 0 10px;font-size:20px}} .sub{{color:var(--quiet);font-size:12.5px}}
.card{{background:#fff;border:1px solid var(--line);border-radius:14px;padding:18px;margin:14px 0}} img{{max-width:100%;display:block;margin:6px auto}}
table{{width:100%;border-collapse:collapse;font-size:13.5px}} th{{text-align:left;background:var(--navy);color:#fff;padding:8px}}
td{{border-bottom:1px solid var(--line);padding:8px;vertical-align:top}} td.num{{text-align:right;white-space:nowrap}}
.pill{{color:#fff;border-radius:20px;padding:2px 10px;font-size:12px;white-space:nowrap}} .wrap{{overflow-x:auto}}
</style></head><body><main>
<div class=sub>Kiểm định lịch sử · {now} · dữ liệu {str(kl.index[0])[:10]} → {str(kl.index[-1])[:10]}</div>
<h1>Xu hướng và điểm đổi chiều — {sym}</h1>
<div class=card>{img('price')}</div>
<h2>A. Trạng thái có báo trước được lợi nhuận?</h2>
<div class=card>{img('state')}</div>
<div class="card wrap"><table><tr><th>Khung</th><th>Khi TĂNG</th><th>Khi NGANG</th><th>Khi GIẢM</th><th>TĂNG − GIẢM</th><th>Đánh giá</th></tr>{rows_a}</table>
<p class=sub>Lợi nhuận log trung bình trong khoảng đánh giá. “Có giá trị” = CI 95% của chênh lệch TĂNG − GIẢM trên 0 và cả hai nửa thời gian đều dương.</p></div>
<h2>B. Tín hiệu đổi chiều: đúng bao nhiêu, muộn bao lâu</h2>
<div class=card>{img('tradeoff')}</div>
<div class="card wrap"><table><tr><th>Tín hiệu</th><th>Số lần</th><th>Đi đúng hướng</th><th>Báo nhầm*</th><th>Đến muộn**</th><th>Lời trung vị</th><th>Đánh giá</th></tr>{rows_e}</table>
<p class=sub>* Báo nhầm: trong khoảng đánh giá, giá đóng nến quay lại bên kia mốc vừa phá. ** Khoảng giá đã chạy từ đỉnh (hoặc đáy) gần nhất tới lúc có tín hiệu.
“Gốc” = tỷ lệ giá đi theo hướng đó trong mọi khoảng cùng độ dài, tức mức đoán bừa. Lời trung vị tính theo hướng tín hiệu, chưa trừ phí.</p></div>
<h2>Cách đọc</h2><div class=card><ul>
<li>Tín hiệu đổi chiều <b>luôn đến sau</b> đỉnh hoặc đáy. Cột “Đến muộn” cho biết phần đã mất trước khi có xác nhận.</li>
<li>Cấp 2 sớm hơn nhưng báo nhầm nhiều hơn; cấp 3 muộn hơn nhưng chắc hơn. Chọn cấp theo mức rủi ro bạn chịu được.</li>
<li>Khung giờ có nhiều tín hiệu nhất và cũng nhiễu nhất. Khung tuần, tháng ít tín hiệu nên con số dao động lớn.</li>
<li>Kết quả quá khứ không đảm bảo tương lai. Đây là công cụ đọc thị trường, không phải hệ thống giao dịch tự động.</li>
</ul></div></main></body></html>"""


def telegram_summary(res: dict) -> str:
    lines = [f"📊 <b>Kiểm định xu hướng — {coin(res['symbol'])}</b>"]
    for tf in trend.TFS:
        s = res["stats"].get(tf.key)
        if not s:
            continue
        e2, e3 = s["ev2"], s["ev3"]
        lines.append(f"• {tf.name}: TĂNG−GIẢM {_p(s['state']['diff'], True)} · gãy cấu trúc đúng "
                     f"{_p(e2.get('hit'))} (gốc {_p(e2.get('base'))}), muộn {_p(e2.get('lag_med'))}"
                     + (f" · đổi trạng thái đúng {_p(e3.get('hit'))}, muộn {_p(e3.get('lag_med'))}" if e3.get("n") else ""))
    lines.append(f"Báo cáo: {res['html']}")
    return "\n".join(lines)
