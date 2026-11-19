"""Kiểm định: khi BTC bật lên từ đáy 24 giờ, nên chọn coin nào trong top 50?

Với mỗi tín hiệu trong lịch sử (cấp 1 và cấp 2 riêng):
  • Rổ đều      = mua đều mọi coin đủ điều kiện (top N thanh khoản tại thời điểm đó).
  • Rổ chọn     = K coin điểm cao nhất theo từng cách chọn (mặc định K = 10).
  • Đo lợi nhuận sau 24 giờ / 3 ngày / 7 ngày: rổ chọn − rổ đều (cách chọn có giá trị không?)
    và rổ đều − BTC, BTC sau tín hiệu so với BTC mọi thời điểm (bản thân tín hiệu có giá trị không?).
  • Khoảng tin cậy 99% (bootstrap theo khối 3 sự kiện liền nhau, vì kỳ 3–7 ngày có thể chồng nhau)
    — 99% chứ không phải 95% vì thử 6 cách chọn cùng lúc, dễ có một cách "đẹp" do may.
  • Hai nửa lịch sử phải cùng dấu, và chênh lệch trung bình ≥ 0,3%/kỳ.
Kết luận cho mỗi cách chọn: "Vượt rổ đều" / "Kém rổ đều" / "Không rõ".
Cách chọn được dùng (auto) = cách vượt rổ đều ở 3 ngày với chênh lệch trung bình lớn nhất, cấp 2.
"""
from __future__ import annotations

import base64
import html as _html
import io
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import rebound as rb
from . import rs
from .config import MARKET, ROOT, coin

PRIMARY = "3d"
MIN_EDGE = 0.003          # chênh lệch tối thiểu 0,3%/kỳ mới đáng kể (nhỏ hơn thì phí và trượt giá ăn hết)


def _boot(x: np.ndarray, b: int = 3, reps: int = 3000) -> tuple[float, float]:
    n = len(x)
    if n < 8:
        return (np.nan, np.nan)
    nb = math.ceil(n / b)
    starts = np.arange(0, n - b + 1)
    s = np.random.default_rng(7).choice(starts, (reps, nb))
    ix = (s[:, :, None] + np.arange(b)[None, None, :]).reshape(reps, -1)[:, :n]
    means = x[ix].mean(axis=1)
    return float(np.quantile(means, 0.005)), float(np.quantile(means, 0.995))


def _stat(x) -> dict:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n == 0:
        return {"n": 0, "mean": np.nan, "median": np.nan, "ci": [np.nan, np.nan], "win": np.nan,
                "half1": np.nan, "half2": np.nan, "verdict": "Chưa đủ dữ liệu"}
    lo, hi = _boot(x)
    h1, h2 = x[: n // 2].mean() if n >= 2 else np.nan, x[n // 2:].mean()
    if n >= 12 and lo > 0 and h1 > 0 and h2 > 0 and x.mean() >= MIN_EDGE:
        v = "Vượt"
    elif n >= 12 and hi < 0 and h1 < 0 and h2 < 0 and x.mean() <= -MIN_EDGE:
        v = "Kém"
    elif n < 12:
        v = "Chưa đủ dữ liệu"
    else:
        v = "Không rõ"
    return {"n": n, "mean": float(x.mean()), "median": float(np.median(x)), "ci": [lo, hi],
            "win": float((x > 0).mean()), "half1": float(h1), "half2": float(h2), "verdict": v}


def evaluate(P: pd.DataFrame, V: pd.DataFrame, btc_kl: pd.DataFrame, top_n: int, top_k: int, cost: float,
             prm: dict | None = None) -> dict:
    sigs = rb.detect(btc_kl, prm)
    m = rs.compute(P, V, top_n)
    pos = {t: i for i, t in enumerate(P.index)}
    lowb = pd.Series(btc_kl["low"].to_numpy(), index=btc_kl.index + pd.Timedelta(hours=1)).reindex(P.index)
    pb = P[MARKET].to_numpy()
    # BTC mọi thời điểm (để so: tín hiệu có làm BTC tốt hơn bình thường không)
    base = {hk: float(np.nanmean(pb[H:] / pb[:-H] - 1)) for hk, H in rb.HORIZONS.items()}
    events = []
    for _, sig in sigs.iterrows():
        i = pos.get(sig["time"])
        if i is None:
            continue
        f = rb.features(P, m, sig)
        if len(f) < 9:
            continue
        k = rb.k_for(len(f), top_k)
        ev = {"time": sig["time"], "level": int(sig["level"]), "dd": sig["dd"], "retr": sig["retr"],
              "low": sig["low"], "n": len(f), "k": k}
        for hk, H in rb.HORIZONS.items():
            if i + H >= len(P):
                continue
            fwd = P.iloc[i + H][f.index] / P.iloc[i][f.index] - 1
            fwd = fwd[np.isfinite(fwd)]
            if len(fwd) < 9:
                continue
            ew = float(fwd.mean())
            btc = float(pb[i + H] / pb[i] - 1)
            ev[f"btc_{hk}"] = btc
            ev[f"ew_{hk}"] = ew - cost
            ev[f"brk_{hk}"] = bool(np.nanmin(lowb.iloc[i + 1:i + H + 1].to_numpy()) < sig["low"])
            for s in rb.STRATS:
                top = rb.pick(f.loc[f.index.intersection(fwd.index)], s, k).index
                ev[f"{s}_{hk}"] = float(fwd[top].mean()) - ew
        events.append(ev)
    E = pd.DataFrame(events)
    res = {"events": E, "base": base, "levels": {}}
    for lv in (1, 2):
        e = E[E["level"] == lv] if not E.empty else E
        r = {"n": len(e), "strat": {}, "btc": {}, "ew": {}, "brk": {}}
        for hk in rb.HORIZONS:
            col = lambda c: e[c].to_numpy(float) if c in e else np.array([])  # noqa: E731
            r["btc"][hk] = _stat(col(f"btc_{hk}") - base[hk])
            r["btc"][hk]["raw_median"] = float(np.nanmedian(col(f"btc_{hk}"))) if len(e) else np.nan
            r["ew"][hk] = _stat(col(f"ew_{hk}") - (col(f"btc_{hk}")))
            r["ew"][hk]["raw_median"] = float(np.nanmedian(col(f"ew_{hk}"))) if len(e) else np.nan
            b = e[f"brk_{hk}"].dropna() if f"brk_{hk}" in e else pd.Series(dtype=float)
            r["brk"][hk] = float(b.astype(float).mean()) if len(b) else np.nan
            for s in rb.STRATS:
                r["strat"].setdefault(s, {})[hk] = _stat(col(f"{s}_{hk}"))
        win = [(s, v[PRIMARY]["mean"]) for s, v in r["strat"].items() if v[PRIMARY]["verdict"] == "Vượt"]
        r["best"] = max(win, key=lambda x: x[1])[0] if win else None
        res["levels"][lv] = r
    res["best"] = res["levels"][2]["best"] or res["levels"][1]["best"]
    return res


# ---------------------------------------------------------------- báo cáo

def _png(fig) -> str:
    import matplotlib.pyplot as plt
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


def _pct(v, signed=True, d=1):
    if v is None or not np.isfinite(v):
        return "–"
    s = f"{v * 100:+.{d}f}%" if signed else f"{v * 100:.{d}f}%"
    return s.replace(".", ",").replace("-", "−")


def charts(res: dict, btc_kl: pd.DataFrame) -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    pics = {}
    E = res["events"]
    c = pd.Series(btc_kl["close"].to_numpy(), index=btc_kl.index + pd.Timedelta(hours=1))
    c = c[c.index >= c.index[-1] - pd.Timedelta(days=365)]
    fig, ax = plt.subplots(figsize=(10.5, 3.8))
    ax.plot(c.index, c.values, color="#1b2330", lw=0.9)
    if not E.empty:
        for lv, col, mk in ((1, "#e0a030", "o"), (2, "#2fa36b", "^")):
            e = E[(E["level"] == lv) & (E["time"] >= c.index[0])]
            ax.scatter(e["time"], c.reindex(e["time"]).values, s=28, color=col, marker=mk, zorder=3,
                       label=rb.LEVEL_VN[lv], edgecolor="white", lw=0.6)
    ax.set_yscale("log")
    ax.set_title("BTC 12 tháng gần nhất và các tín hiệu hồi từ đáy 24 giờ", loc="left", fontsize=11)
    ax.legend(frameon=False, fontsize=9)
    ax.grid(alpha=0.25)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    pics["events"] = _png(fig)

    lv = res["levels"][2] if res["levels"][2]["n"] >= 12 else res["levels"][1]
    fig, ax = plt.subplots(figsize=(10.5, 3.8))
    x = np.arange(len(rb.STRATS))
    w = 0.26
    cols = {"24h": "#9db7d6", "3d": "#2f6db5", "7d": "#0f2747"}
    for j, hk in enumerate(rb.HORIZONS):
        st = [lv["strat"][s][hk] for s in rb.STRATS]
        m = np.array([v["mean"] for v in st]) * 100
        lo = np.array([v["ci"][0] for v in st]) * 100
        hi = np.array([v["ci"][1] for v in st]) * 100
        ax.bar(x + (j - 1) * w, m, w, color=cols[hk], label=rb.H_VN[hk])
        ax.errorbar(x + (j - 1) * w, m, yerr=[np.nan_to_num(m - lo), np.nan_to_num(hi - m)], fmt="none",
                    ecolor="#6b7480", lw=0.8, capsize=2)
    ax.axhline(0, color="#1b2330", lw=0.8)
    ax.set_xticks(x, [rb.STRAT_VN[s].split(" (")[0] for s in rb.STRATS], fontsize=9)
    ax.set_ylabel("% hơn rổ đều")
    ax.set_title("Rổ 10 coin chọn theo từng cách − rổ mua đều (khoảng tin cậy 99%)", loc="left", fontsize=11)
    ax.legend(frameon=False, fontsize=9)
    ax.grid(axis="y", alpha=0.25)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    pics["strat"] = _png(fig)
    return pics


def _verdict_vn(v):
    return {"Vượt": "✅ Vượt rổ đều", "Kém": "⛔ Kém rổ đều", "Không rõ": "◻ Không rõ"}.get(v, v)


def render(res: dict, pics: dict, cur: dict | None, strat: str, proven: bool, top_k: int) -> str:
    now = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")
    img = lambda k: f"<img src='data:image/png;base64,{pics[k]}'>" if k in pics else ""  # noqa: E731
    lvl_html = ""
    for lv in (2, 1):
        r = res["levels"][lv]
        rows = ""
        for s in rb.STRATS:
            cells = "".join(f"<td class=num>{_pct(r['strat'][s][hk]['mean'])}<div class=sub>[{_pct(r['strat'][s][hk]['ci'][0])}; "
                            f"{_pct(r['strat'][s][hk]['ci'][1])}]</div></td>" for hk in rb.HORIZONS)
            v = r["strat"][s][PRIMARY]
            mark = " class=best" if s == r["best"] else ""
            rows += (f"<tr{mark}><td><b>{rb.STRAT_VN[s]}</b></td>{cells}<td class=num>{_pct(v['win'], False, 0)}</td>"
                     f"<td class=num>{_pct(v['half1'])} / {_pct(v['half2'])}</td><td>{_verdict_vn(v['verdict'])}</td></tr>")
        brows = ""
        for hk in rb.HORIZONS:
            b, e = r["btc"][hk], r["ew"][hk]
            brows += (f"<tr><td>{rb.H_VN[hk]}</td><td class=num>{_pct(b.get('raw_median'))}</td>"
                      f"<td class=num>{_pct(b['mean'])}<div class=sub>[{_pct(b['ci'][0])}; {_pct(b['ci'][1])}]</div></td>"
                      f"<td class=num>{_pct(e.get('raw_median'))}</td>"
                      f"<td class=num>{_pct(e['mean'])}<div class=sub>[{_pct(e['ci'][0])}; {_pct(e['ci'][1])}]</div></td>"
                      f"<td class=num>{_pct(r['brk'][hk], False, 0)}</td></tr>")
        lvl_html += f"""<h2>{rb.LEVEL_VN[lv]} — {r['n']} lần</h2>
<div class=card><h3>Bản thân tín hiệu: sau đó BTC và rổ đều chạy thế nào?</h3>
<table><tr><th>Sau</th><th>BTC trung vị</th><th>BTC hơn bình thường</th><th>Rổ đều trung vị (đã trừ phí)</th><th>Rổ đều − BTC</th><th>BTC thủng đáy</th></tr>{brows}</table>
<p class=sub>"Hơn bình thường" = lợi nhuận BTC sau tín hiệu trừ lợi nhuận BTC trung bình mọi thời điểm cùng độ dài.
"Thủng đáy" = tỷ lệ lần giá BTC xuống dưới đáy vừa tạo trong khoảng đó (đặt cắt lỗ dưới đáy sẽ bị chạm).</p></div>
<div class=card><h3>Chọn coin nào: rổ {top_k} coin − rổ đều</h3>
<table><tr><th>Cách chọn</th>{''.join(f'<th>{rb.H_VN[h]}</th>' for h in rb.HORIZONS)}<th>Tỷ lệ thắng (3 ngày)</th><th>Nửa đầu / nửa sau</th><th>Kết luận (3 ngày)</th></tr>{rows}</table></div>"""
    E = res["events"]
    ev_rows = ""
    if not E.empty:
        for _, e in E.sort_values("time", ascending=False).head(25).iterrows():
            ev_rows += (f"<tr><td>{e['time'].strftime('%d/%m/%Y %H:%M')}</td><td>{rb.LEVEL_VN[int(e['level'])]}</td>"
                        f"<td class=num>{_pct(e['dd'])}</td><td class=num>{_pct(e['retr'], False, 0)}</td>"
                        f"<td class=num>{_pct(e.get('btc_3d'))}</td><td class=num>{_pct(e.get('ew_3d'))}</td>"
                        f"<td class=num>{_pct(e.get(f'{strat}_3d'))}</td>"
                        f"<td>{'có' if e.get('brk_3d') is True else 'không' if e.get('brk_3d') is False else '–'}</td></tr>")
    cur_html = ""
    from .notify import fmt_price
    if cur is not None:
        st = cur["state"]
        sig = cur.get("signal")
        head = (f"🟢 <b>Có tín hiệu: {rb.LEVEL_VN[int(sig['level'])]}</b>" if sig else
                "⚪ <b>Chưa có tín hiệu ở nến vừa đóng</b>")
        f = cur.get("features")
        trows = ""
        if f is not None and not f.empty:
            for n_, (s, r) in enumerate(rb.pick(f, strat, len(f)).head(15).iterrows(), 1):
                beta_s = f"{r['beta']:.2f}".replace(".", ",")
                trows += (f"<tr><td class=num>{n_}</td><td><b>{coin(s)}</b></td><td class=num>{beta_s}</td>"
                          f"<td class=num>{_pct(np.expm1(r['dd']))}</td><td class=num>{_pct(r['dip_alpha'])}</td>"
                          f"<td class=num>{_pct(np.expm1(r['bounce']))}</td><td class=num>{fmt_price(r['low'])}</td>"
                          f"<td class=num>{r['rs']:.0f}</td></tr>")
        cur_html = f"""<h2>Hiện tại</h2><div class=card><p>{head}<br>
BTC đáy 24 giờ {fmt_price(st['low'])} ({st['t_low'].strftime('%d/%m %H:%M')} UTC) · đỉnh trước đó {fmt_price(st['peak'])} · giảm {_pct(st['dd'])} ·
hiện {fmt_price(st['close'])}, đã lấy lại {_pct(st['retr'], False, 0)} nhịp giảm · đáy giữ {st['hours_since_low']} giờ</p>
<h3>Xếp hạng theo: {rb.STRAT_VN[strat]} {'(đã kiểm định vượt rổ đều)' if proven else '(CHƯA được kiểm định là vượt rổ đều — chỉ tham khảo)'}</h3>
<table><tr><th>#</th><th>Coin</th><th>Beta</th><th>Giảm (đỉnh→đáy BTC)</th><th>So với mức β dự kiến</th><th>Đã hồi</th><th>Đáy gần (cắt lỗ tham khảo)</th><th>Điểm mạnh 0–100</th></tr>{trows}</table></div>"""
    best = res["best"]
    summary = (f"Cách chọn vượt rổ đều ổn định nhất: <b>{rb.STRAT_VN[best]}</b>." if best else
               "<b>Chưa có cách chọn coin nào vượt rổ mua đều một cách ổn định.</b> Khi có tín hiệu, mua rổ đều "
               "(hoặc chỉ BTC) là lựa chọn trung thực nhất; bảng xếp hạng chỉ để tham khảo.")
    return f"""<!doctype html><html lang=vi><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>
<title>Chọn coin khi BTC hồi</title><style>
:root{{--ink:#1b2330;--quiet:#6b7480;--line:#e3e7ec;--bg:#f6f7f9;--navy:#0f2747}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 Inter,system-ui,sans-serif}}
main{{max-width:1180px;margin:0 auto;padding:24px 16px 60px}}
h1{{font-size:28px;margin:4px 0 14px;color:var(--navy)}} h2{{margin:30px 0 10px;color:var(--navy)}} h3{{margin:4px 0 10px;font-size:16px}}
.card{{background:#fff;border:1px solid var(--line);border-radius:14px;padding:16px 18px;margin:12px 0;overflow-x:auto}}
table{{border-collapse:collapse;width:100%;font-size:14px}} th{{background:var(--navy);color:#fff;text-align:left;padding:8px;font-weight:600}}
td{{padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:top}} .num{{text-align:right;font-variant-numeric:tabular-nums}}
.sub{{color:var(--quiet);font-size:12px}} img{{max-width:100%}} tr.best td{{background:#eaf6ef}}
.meta{{color:var(--quiet);font-size:13px}}
</style></head><body><main>
<div class=meta>{now} · {len(E)} tín hiệu trong lịch sử · rổ {top_k} coin · phí khứ hồi đã trừ khỏi lợi nhuận tuyệt đối</div>
<h1>Chọn coin top 50 khi BTC bật lên từ đáy 24 giờ</h1>
<div class=card>{summary}<br><span class=sub>Cấp 1 "Dấu hiệu sớm": đã lấy lại ≥ 25% nhịp giảm, đáy giữ ≥ 3 giờ. Cấp 2 "Xác nhận": ≥ 45%, trên EMA20 khung giờ, đáy giữ ≥ 4 giờ.
Nhịp giảm phải sâu ≥ max(3%, 1,5 × biến động ngày của BTC).</span></div>
{cur_html}
<div class=card>{img('events')}</div>
<div class=card>{img('strat')}</div>
{lvl_html}
<h2>25 tín hiệu gần nhất</h2><div class=card><table><tr><th>Giờ (UTC)</th><th>Cấp</th><th>BTC giảm</th><th>Đã hồi</th><th>BTC 3 ngày sau</th>
<th>Rổ đều 3 ngày</th><th>{rb.STRAT_VN[strat]} − rổ đều</th><th>Thủng đáy trong 3 ngày</th></tr>{ev_rows}</table></div>
<div class=card><h3>Đọc đúng</h3><ul>
<li>Danh sách top 50 là danh sách hiện tại: coin đã rớt hạng/hủy niêm yết không có trong kiểm định → kết quả có thể đẹp hơn thực tế.</li>
<li>Số lần tín hiệu ít (vài chục), nên khoảng tin cậy rộng. Một cách chọn "Không rõ" nghĩa là chưa đủ bằng chứng, không phải chắc chắn vô dụng.</li>
<li>Bắt nhịp hồi là bắt dao rơi: xem cột "BTC thủng đáy" để biết bao nhiêu lần cắt lỗ dưới đáy bị chạm.</li>
<li>Đây là kết quả thống kê trên lịch sử, không phải lời khuyên đầu tư.</li></ul></div>
</main></body></html>"""


def run(cfg, db, symbols: list[str], out_dir=None) -> dict:
    top_n = cfg.rs_top_n or cfg.universe_size or len(symbols)
    top_k = getattr(cfg, "rebound_top_k", 10)
    cost = getattr(cfg, "rebound_cost", 0.002)
    P, V = rs.load_panel(db, symbols)
    btc = db.load_klines(MARKET, "1h")
    res = evaluate(P, V, btc, top_n, top_k, cost, rb.params(cfg))
    summary = {"time": datetime.now(timezone.utc).isoformat(), "best": res["best"], "n_events": len(res["events"]),
               "levels": {str(lv): {"n": r["n"], "best": r["best"],
                                    "btc_median_3d": r["btc"]["3d"].get("raw_median"),
                                    "ew_median_3d": r["ew"]["3d"].get("raw_median"),
                                    "brk_3d": r["brk"]["3d"],
                                    "strat_3d": {s: {"mean": v["3d"]["mean"], "verdict": v["3d"]["verdict"]}
                                                 for s, v in r["strat"].items()}}
                          for lv, r in res["levels"].items()}}
    rb.study_path(db).write_text(json.dumps(summary, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    strat, proven = rb.choose_strategy(cfg, db)
    try:
        cur = rb.current(db, symbols, cfg, top_n)
    except Exception:
        cur = None
    pics = charts(res, btc)
    out_dir = Path(out_dir) if out_dir else ROOT / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "rebound_study.html"
    path.write_text(render(res, pics, cur, strat, proven, top_k), encoding="utf-8")
    if not res["events"].empty:
        res["events"].to_csv(out_dir / "rebound_events.csv", index=False)
    res.update(html=str(path), summary=summary, strat=strat, proven=proven, current=cur)
    return res


def telegram_summary(res: dict) -> str:
    lines = ["📚 <b>Kiểm định: chọn coin khi BTC hồi từ đáy 24 giờ</b>"]
    for lv in (2, 1):
        r = res["levels"][lv]
        lines.append(f"\n<b>{rb.LEVEL_VN[lv]}</b> · {r['n']} lần · 3 ngày sau: BTC trung vị {_pct(r['btc']['3d'].get('raw_median'))}, "
                     f"thủng đáy {_pct(r['brk']['3d'], False, 0)}")
        for s in rb.STRATS:
            v = r["strat"][s]["3d"]
            lines.append(f"• {rb.STRAT_VN[s]}: {_pct(v['mean'])} so với rổ đều · {_verdict_vn(v['verdict'])}")
    b = res["best"]
    lines.append("\n" + (f"➡️ Dùng: <b>{rb.STRAT_VN[b]}</b>" if b else
                         "➡️ Chưa cách nào vượt rổ đều ổn định — khi có tín hiệu nên mua rổ đều hoặc chỉ BTC."))
    return "\n".join(lines)
