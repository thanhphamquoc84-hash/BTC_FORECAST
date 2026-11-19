"""Bảng sức mạnh hiện tại + kiểm định: coin đang mạnh hơn BTC có tiếp tục mạnh không?

Kiểm định xếp hạng chéo (cross-sectional), cho từng khung W = 1h / 24h / 7 ngày / 30 ngày:
  Mỗi W giờ (không chồng lấn): xếp các coin theo điểm z của W giờ vừa qua → chia 5 nhóm.
  Đo chênh lệch lợi nhuận so với BTC trong W giờ TIẾP THEO của nhóm mạnh nhất (Q5) trừ yếu nhất (Q1).
    > 0 và ổn định: ĐỘNG LƯỢNG (mạnh thường mạnh tiếp)
    < 0 và ổn định: ĐẢO CHIỀU (mạnh thường hụt hơi)
  Kèm hệ số tương quan thứ hạng (IC) trung bình mỗi kỳ.
Nhóm coin mỗi kỳ = N coin thanh khoản lớn nhất (khối lượng 30 ngày) tại thời điểm đó.
"""
from __future__ import annotations

import base64
import html as _html
import io
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import rs
from .config import MARKET, ROOT, coin
from .liqstudy import block_boot


def backtest(m: dict, P: pd.DataFrame) -> dict:
    lp = np.log(P)
    res = {}
    start = rs.BETA_H + 24
    for k, W in rs.WINDOWS.items():
        z = m[k]["z"].where(m["eligible"]).values
        fwd_raw = ((lp.shift(-W) - lp).sub((lp.shift(-W) - lp)[MARKET], axis=0)).values
        dates = np.arange(start + W, len(P) - W, W)
        spreads, ics, ts = [], [], []
        for t in dates:
            x, y = z[t], fwd_raw[t]
            ok = np.isfinite(x) & np.isfinite(y)
            if ok.sum() < 15:
                continue
            x, y = x[ok], y[ok]
            q = np.quantile(x, [0.2, 0.8])
            hi, lo = y[x >= q[1]], y[x <= q[0]]
            spreads.append(hi.mean() - lo.mean())
            rx, ry = pd.Series(x).rank().values, pd.Series(y).rank().values
            ics.append(np.corrcoef(rx, ry)[0, 1])
            ts.append(P.index[t])
        sp, ic = np.array(spreads), np.array(ics)
        if len(sp) < 20:
            continue
        boots = block_boot(len(sp), lambda s: sp[s].mean(), b=max(3, min(20, len(sp) // 20)))
        lo95, hi95 = np.percentile(boots, [2.5, 97.5]) if boots.size else (np.nan, np.nan)
        h = len(sp) // 2
        h1, h2 = sp[:h].mean(), sp[h:].mean()
        if lo95 > 0 and h1 > 0 and h2 > 0:
            verdict = "Động lượng: mạnh thường mạnh tiếp"
        elif hi95 < 0 and h1 < 0 and h2 < 0:
            verdict = "Đảo chiều: mạnh thường hụt hơi"
        else:
            verdict = "Không ổn định"
        res[k] = {"n": len(sp), "spread": float(sp.mean()), "ci": [float(lo95), float(hi95)],
                  "half1": float(h1), "half2": float(h2), "ic": float(np.nanmean(ic)),
                  "hit": float((sp > 0).mean()), "verdict": verdict,
                  "cum": pd.Series(np.cumsum(sp), index=pd.DatetimeIndex(ts))}
    return res


def _png(fig) -> str:
    import matplotlib.pyplot as plt
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


def _pct(v, signed=True):
    if v is None or not np.isfinite(v):
        return "–"
    return (f"{v * 100:+.1f}%" if signed else f"{v * 100:.0f}%").replace(".", ",").replace("-", "−")


def _cell_color(p):
    """Thứ hạng 0–100 → màu nền (đỏ – xám – xanh)."""
    if p is None or not np.isfinite(p):
        return "#f1f3f5"
    t = (p - 50) / 50
    if t >= 0:
        return f"rgba(47,163,107,{0.10 + 0.55 * t:.2f})"
    return f"rgba(217,83,79,{0.10 + 0.55 * -t:.2f})"


def charts(snap: pd.DataFrame, bt: dict) -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    pics = {}
    if not snap.empty:
        fig, ax = plt.subplots(figsize=(10, 5.2))
        x, y = snap["beta"].values, snap["alpha_1m"].values * 100
        col = np.where(y >= 0, "#2fa36b", "#d9534f")
        ax.scatter(x, y, c=col, s=36, alpha=0.85)
        placed = []
        for i in range(len(snap)):
            if i < 6 or i >= len(snap) - 6 or abs(x[i] - np.nanmedian(x)) > 0.6:
                if any(abs(x[i] - a) < 0.06 and abs(y[i] - b) < 3 for a, b in placed):
                    continue
                placed.append((x[i], y[i]))
                ax.annotate(coin(snap["symbol"].iat[i]), (x[i], y[i]), xytext=(4, 3), textcoords="offset points", fontsize=8.5)
        ax.axhline(0, color="black", lw=0.8)
        ax.axvline(1, color="#8b95a1", lw=0.8, ls="--")
        ax.set_xlabel("Beta với BTC (30 ngày) — > 1: biến động mạnh hơn BTC")
        ax.set_ylabel("Alpha 30 ngày (%, đã trừ beta)")
        ax.set_title("Sức mạnh riêng 30 ngày so với độ nhạy theo BTC", loc="left", fontsize=11)
        pics["scatter"] = _png(fig)
    if bt:
        fig, ax = plt.subplots(figsize=(10, 3.6))
        ks = [k for k in rs.WINDOWS if k in bt]
        v = [bt[k]["spread"] * 100 for k in ks]
        err = [[(bt[k]["spread"] - bt[k]["ci"][0]) * 100 for k in ks], [(bt[k]["ci"][1] - bt[k]["spread"]) * 100 for k in ks]]
        col = ["#2fa36b" if "Động" in bt[k]["verdict"] else "#d9534f" if "Đảo" in bt[k]["verdict"] else "#8b95a1" for k in ks]
        ax.bar(range(len(ks)), v, color=col, width=0.55)
        ax.errorbar(range(len(ks)), v, yerr=err, fmt="none", ecolor="black", capsize=4, lw=1)
        ax.axhline(0, color="black", lw=0.8)
        ax.set_xticks(range(len(ks)))
        ax.set_xticklabels([f"xếp hạng theo {rs.NAMES[k]}\n→ {rs.NAMES[k]} tiếp theo" for k in ks])
        ax.set_ylabel("Q5 − Q1, so với BTC (%/kỳ)")
        ax.set_title("Nhóm mạnh nhất có tiếp tục hơn nhóm yếu nhất? (thanh = CI 95%)", loc="left", fontsize=11)
        pics["bt"] = _png(fig)
    return pics


def render(snap: pd.DataFrame, bt: dict, pics: dict, ratio: dict, universe_n: int) -> str:
    t = snap.attrs.get("time")
    btc = snap.attrs.get("btc", {})
    head = "".join(f"<th>{rs.NAMES[k]}</th>" for k in rs.WINDOWS)
    rows = ""
    for _, r in snap.iterrows():
        cells = "".join(f"<td class=num style='background:{_cell_color(r[f'pct_{k}'])}'>{_pct(r[f'raw_{k}'])}"
                        f"<div class=sub>α {_pct(r[f'alpha_{k}'])}</div></td>" for k in rs.WINDOWS)
        rt = ratio.get(r["symbol"], {})
        arrows = " ".join(f"{'▲' if rt.get(k) == 1 else '▼' if rt.get(k) == -1 else '◆'}" for k in ("1d", "1w")) if rt else "–"
        bar = f"<div class=bar><span style='width:{r['score']:.0f}%'></span></div>"
        beta_s = f"{r['beta']:.2f}".replace(".", ",")
        rows += (f"<tr><td class=num>{int(r['rank'])}</td><td><b>{coin(r['symbol'])}</b></td>{cells}"
                 f"<td class=num>{beta_s}</td><td class=num>{arrows}</td>"
                 f"<td>{bar}<div class=sub>{r['score']:.0f}/100 · {_html.escape(rs.label(r))}</div></td></tr>")
    bt_rows = "".join(f"<tr><td>{rs.NAMES[k]}</td><td class=num>{v['n']}</td><td class=num>{_pct(v['spread'])}</td>"
                      f"<td class=num>[{_pct(v['ci'][0])}; {_pct(v['ci'][1])}]</td><td class=num>{_pct(v['half1'])} / {_pct(v['half2'])}</td>"
                      f"<td class=num>{v['ic']:+.3f}</td><td>{v['verdict']}</td></tr>".replace("+0.", "+0,").replace("-0.", "−0,")
                      for k, v in bt.items())
    img = lambda k: f"<img src='data:image/png;base64,{pics[k]}'>" if k in pics else ""  # noqa: E731
    now = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")
    strong = ", ".join(coin(s) for s in snap["symbol"].head(5))
    weak = ", ".join(coin(s) for s in snap["symbol"].tail(5)[::-1])
    btc_line = " · ".join(f"{rs.NAMES[k]} {_pct(v)}" for k, v in btc.items())
    return f"""<!doctype html><html lang=vi><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>
<title>Sức mạnh so với BTC</title><style>
:root{{--ink:#1b2330;--quiet:#6b7480;--line:#e3e7ec;--bg:#f6f7f9;--navy:#0f2747}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 Inter,system-ui,sans-serif}}
main{{max-width:1180px;margin:0 auto;padding:28px 16px 60px}} h1{{color:var(--navy);font-size:28px;margin:0 0 4px}}
h2{{color:var(--navy);margin:32px 0 10px;font-size:20px}} .sub{{color:var(--quiet);font-size:11.5px}}
.card{{background:#fff;border:1px solid var(--line);border-radius:14px;padding:16px;margin:14px 0}} img{{max-width:100%;display:block;margin:6px auto}}
table{{width:100%;border-collapse:collapse;font-size:13px}} th{{text-align:left;background:var(--navy);color:#fff;padding:7px;position:sticky;top:0}}
td{{border-bottom:1px solid var(--line);padding:6px 7px;vertical-align:top}} td.num{{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}}
.wrap{{overflow-x:auto}} .bar{{background:#eef1f4;border-radius:6px;height:8px;width:120px;margin-top:4px}}
.bar span{{display:block;height:8px;border-radius:6px;background:#2f7be0}} .lead{{font-size:17px}}
</style></head><body><main>
<div class=sub>{now} · số liệu tới {str(t)[:16]} UTC · {universe_n} coin thanh khoản lớn nhất</div>
<h1>Sức mạnh so với BTC — 1 giờ · 24 giờ · 7 ngày · 30 ngày</h1>
<div class="card lead">Mạnh nhất: <b>{strong}</b><br>Yếu nhất: <b>{weak}</b><div class=sub>BTC: {btc_line}</div></div>
<h2>Bảng xếp hạng</h2>
<div class="card wrap"><table><tr><th>#</th><th>Coin</th>{head}<th>Beta</th><th>COIN/BTC<br>ngày · tuần</th><th>Điểm</th></tr>{rows}</table>
<p class=sub>Số lớn = chênh lệch lợi nhuận so với BTC (như biểu đồ COIN/BTC). α = sau khi trừ beta. Màu ô = thứ hạng trong nhóm theo α đã chuẩn hóa
(xanh đậm = mạnh nhất nhóm, đỏ đậm = yếu nhất). Điểm = trung bình có trọng số 4 khung (30 ngày nặng nhất). Nhãn so trực tiếp với BTC.</p></div>
<div class=card>{img('scatter')}<div class=sub>Góc trên bên trái: biến động ít hơn BTC mà vẫn hơn BTC — sức mạnh "thật". Góc trên bên phải: hơn BTC phần lớn nhờ beta cao.</div></div>
<h2>Kiểm định: mạnh có mạnh tiếp không?</h2>
<div class=card>{img('bt')}</div>
<div class="card wrap"><table><tr><th>Khung</th><th>Số kỳ</th><th>Q5 − Q1 / kỳ</th><th>CI 95%</th><th>Nửa đầu / sau</th><th>IC</th><th>Kết luận</th></tr>{bt_rows}</table>
<p class=sub>Mỗi kỳ dài bằng khung, không chồng lấn. Chưa trừ phí; với khung 1 giờ, phí và trượt giá gần như chắc chắn lớn hơn mọi chênh lệch.</p></div>
<h2>Giới hạn</h2><div class=card><ul>
<li><b>Thiên lệch sống sót:</b> chỉ có các coin còn niêm yết trên Binance hôm nay. Coin đã bị hủy niêm yết (thường là coin yếu) không có trong lịch sử, nên kiểm định có thể đẹp hơn thực tế.</li>
<li><b>Nhóm coin mỗi kỳ</b> là các coin thanh khoản lớn nhất tại thời điểm đó, không phải top vốn hóa lịch sử (không có dữ liệu miễn phí).</li>
<li><b>Beta thay đổi theo thời gian.</b> Beta 30 ngày phản ứng chậm khi một coin đột ngột tách khỏi BTC (tin riêng, niêm yết, mở khóa token).</li>
<li>Đây là bảng đọc thị trường, không phải tín hiệu mua bán.</li></ul></div>
</main></body></html>"""


def run(db, symbols: list[str], top_n: int = 50, out_dir=None, with_backtest: bool = True) -> dict:
    P, V = rs.load_panel(db, symbols)
    m = rs.compute(P, V, top_n)
    snap = rs.snapshot(P, V, top_n)
    if snap.empty:
        raise RuntimeError("Chưa đủ dữ liệu (cần ≥ 10 ngày lịch sử cho mỗi coin)")
    ratio = {}
    for s in snap["symbol"]:
        try:
            ratio[s] = rs.ratio_trend(P, s)
        except Exception:
            ratio[s] = {}
    bt = backtest(m, P) if with_backtest else {}
    pics = charts(snap, bt)
    out_dir = Path(out_dir) if out_dir else ROOT / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "rs_vs_btc.html"
    path.write_text(render(snap, bt, pics, ratio, len(snap)), encoding="utf-8")
    snap.drop(columns=[], errors="ignore").to_csv(out_dir / "rs_vs_btc.csv", index=False)
    return {"snap": snap, "bt": bt, "html": str(path), "ratio": ratio}


def telegram_message(res: dict, n: int = 8) -> str:
    snap = res["snap"]
    lines = ["💪 <b>Mạnh / yếu so với BTC</b> (điểm 0–100 theo nhóm · α 7 ngày)", "<pre>",
             f"{'':<3}{'Coin':<7}{'1h':>4}{'24h':>4}{'7n':>4}{'30n':>4} {'Điểm':>4} {'α7n':>7}"]

    def row(r):
        p = lambda k: f"{r[f'pct_{k}']:.0f}" if np.isfinite(r[f"pct_{k}"]) else "–"  # noqa: E731
        return (f"{int(r['rank']):<3}{coin(r['symbol'])[:6]:<7}{p('1h'):>4}{p('1d'):>4}{p('1w'):>4}{p('1m'):>4} "
                f"{r['score']:>4.0f} {_pct(r['alpha_1w']):>7}")
    for _, r in snap.head(n).iterrows():
        lines.append(row(r))
    lines.append("…")
    for _, r in snap.tail(n).iterrows():
        lines.append(row(r))
    lines.append("</pre>")
    bt = res.get("bt") or {}
    if bt:
        lines.append("Kiểm định: " + " · ".join(f"{rs.NAMES[k]}: {v['verdict'].split(':')[0]}" for k, v in bt.items()))
    return "\n".join(lines)


def coin_line(snap: pd.DataFrame, symbol: str) -> str | None:
    r = snap[snap["symbol"] == symbol]
    if r.empty:
        return None
    r = r.iloc[0]
    parts = " · ".join(f"{rs.NAMES[k]} {_pct(r[f'raw_{k}'])}" for k in rs.WINDOWS)
    return f"💪 So với BTC: {parts} · {rs.label(r)} · hạng {int(r['rank'])}/{len(snap)}"
