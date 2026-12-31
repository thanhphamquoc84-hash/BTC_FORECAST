"""Soạn báo cáo tiếng Việt và gửi Telegram; kiểm tra điều kiện cảnh báo."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pandas as pd
import requests

from . import events
from .config import HORIZON_VN, HORIZONS, Config, coin
from .db import DB
from .forecast import score_summary

log = logging.getLogger("btcf.notify")
TG_LIMIT = 3800


def fmt_price(x: float) -> str:
    """Kiểu Việt Nam: 80.710 · 185,23 · 0,6512 · 0,00001234"""
    if x >= 1000:
        s = f"{x:,.0f}"
    elif x >= 10:
        s = f"{x:,.2f}"
    elif x >= 1:
        s = f"{x:,.3f}"
    else:
        s = f"{x:.4g}" if x >= 1e-4 else f"{x:.3e}"
        if "e" not in s:
            s = f"{x:.{max(4, len(s.split('.')[-1]))}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def _countdown(dt: datetime, now: datetime) -> str:
    s = (dt - now).total_seconds()
    d, h = int(s // 86400), int(s % 86400 // 3600)
    return f"{d} ngày {h} giờ" if d else f"{h} giờ {int(s % 3600 // 60)} phút"


def _split(text: str) -> list[str]:
    parts, cur = [], ""
    for line in text.split("\n"):
        if len(cur) + len(line) + 1 > TG_LIMIT and cur:
            parts.append(cur)
            cur = ""
        cur += line + "\n"
    return parts + ([cur] if cur.strip() else [])


def send_telegram(cfg: Config, text: str) -> bool:
    try:
        from lavita_bi_mat import tg_tat
        tat = tg_tat()
    except ImportError:
        tat = False
    if tat:                                  # công tắc chung data/telegram.json
        log.info("Telegram đang tắt - không gửi")
        return False
    if not cfg.telegram_enabled:
        print("\n----- [Telegram chưa cấu hình — in ra màn hình] -----\n" + text + "\n-----")
        return False
    ok = True
    for part in _split(text):
        try:
            r = requests.post(f"https://api.telegram.org/bot{cfg.telegram_token}/sendMessage",
                              json={"chat_id": cfg.telegram_chat_id, "text": part,
                                    "parse_mode": "HTML", "disable_web_page_preview": True}, timeout=20)
            r.raise_for_status()
        except Exception as e:
            log.error("Gửi Telegram lỗi: %s", e)
            ok = False
    return ok


def _has_skill(model: str) -> bool:
    return model.endswith("+p")


# ======================= báo cáo =======================
def header_message(cfg: Config, db: DB) -> str:
    tz = ZoneInfo(cfg.timezone)
    now = datetime.now(timezone.utc)
    lines = [f"📊 <b>DỰ BÁO CRYPTO</b> — {now.astimezone(tz):%H:%M %d/%m/%Y}"]
    up = events.upcoming(now, 24 * 10)
    if up:
        lines += ["", "🗓 <b>Sự kiện 10 ngày tới</b>"]
        lines += [f"• {n}: {t.astimezone(tz):%H:%M %d/%m} (còn {_countdown(t, now)})" for n, t in up[:5]]
    sm = {k: v for k, v in score_summary(db).items() if v["n"] >= 10}
    if sm:
        lines += ["", "🎯 <b>Độ tin cậy gần đây, mọi coin</b> (vùng 70% / 90% / đoán hướng)"]
        for hz, s in sm.items():
            lines.append(f"• {HORIZON_VN[hz]}: {s['hit70']:.0%} / {s['hit90']:.0%} / {s['dir_acc']:.0%} "
                         f"<i>({s['n']} lần)</i>")
    return "\n".join(lines)


def coin_message(cfg: Config, db: DB, symbol: str, rs_snap=None) -> str | None:
    fc = db.latest_forecasts(symbol)
    if fc.empty:
        return None
    price = fc.price_now.iloc[0]
    lines = [f"<b>{coin(symbol)}</b> · {fmt_price(price)}"]
    for hz in HORIZONS:
        r = fc[fc.horizon == hz]
        if r.empty:
            continue
        r = r.iloc[0]
        tag = "" if r.model.startswith("ml") else " · <i>vùng: mô hình nền</i>"
        if _has_skill(r.model):
            arrow = "🟢" if r.p_up >= 0.55 else "🔴" if r.p_up <= 0.45 else "⚪"
            prob = f"{arrow} tăng {r.p_up:.0%}"
        else:      # bộ phân loại không có ích -> chỉ là tần suất tăng trong lịch sử, không phải tín hiệu
            prob = f"⚪ tăng ~{r.p_up:.0%} <i>(tần suất lịch sử)</i>"
        lines.append(
            f"<b>{HORIZON_VN[hz]}</b>: {fmt_price(r.q15)} – {fmt_price(r.q85)} <i>(70%)</i>\n"
            f"   {fmt_price(r.q05)} – {fmt_price(r.q95)} <i>(90%)</i>\n"
            f"   {prob}{tag}")
    try:
        from . import trend
        cur = trend.current(db.load_klines(symbol, "1h"))
        if cur:
            lines += trend.describe(cur, fmt_price)
    except Exception as e:
        log.warning("%s: không tính được xu hướng (%s)", symbol, e)
    if rs_snap is not None and symbol != "BTCUSDT":
        try:
            from .rsstudy import coin_line
            ln = coin_line(rs_snap, symbol)
            if ln:
                lines.append(ln)
        except Exception as e:
            log.warning("%s: không tính được sức mạnh so với BTC (%s)", symbol, e)
    liq = liq_line(db, symbol, price)
    if liq:
        lines.append(liq)
    missing = [HORIZON_VN[h] for h in HORIZONS if fc[fc.horizon == h].empty]
    if missing:
        lines.append(f"<i>Chưa đủ lịch sử cho: {', '.join(missing)}</i>")
    sm = {k: v for k, v in score_summary(db, symbol).items() if v["n"] >= 10}
    if sm:
        lines.append("🎯 " + " · ".join(f"{hz} {s['hit70']:.0%}/{s['hit90']:.0%}" for hz, s in sm.items()))
    return "\n".join(lines)


def liq_line(db: DB, symbol: str, price: float) -> str | None:
    """Cụm thanh lý ước lượng lớn nhất trong ±8% (nếu dữ liệu còn mới, < 3 giờ)."""
    vals = {}
    for k in ("liq_up_peak_px", "liq_dn_peak_px"):
        s = db.load_series(f"{symbol}:{k}")
        if s.empty or (pd.Timestamp.utcnow() - s.index[-1]).total_seconds() > 3 * 3600:
            return None
        vals[k] = float(s.iloc[-1])
    parts = []
    if vals["liq_up_peak_px"] == vals["liq_up_peak_px"]:
        parts.append(f"Short {fmt_price(vals['liq_up_peak_px'])} ({_pct(vals['liq_up_peak_px'] / price - 1)})")
    if vals["liq_dn_peak_px"] == vals["liq_dn_peak_px"]:
        parts.append(f"Long {fmt_price(vals['liq_dn_peak_px'])} ({_pct(vals['liq_dn_peak_px'] / price - 1)})")
    if not parts:
        return None
    return "🧲 Cụm thanh lý ước lượng: " + " · ".join(parts)


def _pct(x: float) -> str:
    return f"{x * 100:+.1f}%".replace(".", ",").replace("-", "−")


def universe_message(cfg: Config, db: DB, universe: list[dict]) -> str | None:
    """Bảng gọn cho top N + danh sách đáng chú ý."""
    fc = db.latest_forecasts()
    if fc.empty:
        return None
    rows = []
    for u in universe:
        f = fc[fc.symbol == u["symbol"]]
        if f.empty:
            continue
        get = lambda hz: f[f.horizon == hz].iloc[0] if not f[f.horizon == hz].empty else None  # noqa: E731
        d, w = get("1d"), get("1w")
        p = f.price_now.iloc[0]
        rows.append({
            "coin": coin(u["symbol"]), "price": p,
            "d70": (d.q85 - d.q15) / 2 / p if d is not None else None,
            "w70": (w.q85 - w.q15) / 2 / p if w is not None else None,
            "pw": w.p_up if w is not None else None,
            "skill": w is not None and _has_skill(w.model),
        })
    if not rows:
        return None
    pct = lambda x: f"±{x:.1%}".replace(".", ",") if x is not None else "  –"  # noqa: E731
    lines = [f"📋 <b>{len(rows)} coin</b> — biên độ vùng 70% và xác suất tăng 1 tuần", "<pre>",
             f"{'Coin':<7}{'Giá':>11} {'1 ngày':>7} {'1 tuần':>7} {'↑1T':>4}"]
    for r in rows:
        pw = f"{r['pw']:.0%}" if (r["pw"] is not None and r["skill"]) else "–"
        lines.append(f"{r['coin'][:6]:<7}{fmt_price(r['price'])[:11]:>11} {pct(r['d70']):>7} "
                     f"{pct(r['w70']):>7} {pw:>4}")
    lines.append("</pre>")

    vol = sorted([r for r in rows if r["d70"] is not None], key=lambda r: -r["d70"])[:5]
    sk = [r for r in rows if r["skill"] and r["pw"] is not None]
    hi = sorted([r for r in sk if r["pw"] >= 0.55], key=lambda r: -r["pw"])[:5]
    lo = sorted([r for r in sk if r["pw"] <= 0.45], key=lambda r: r["pw"])[:5]
    if vol:
        lines.append("⚡ <b>Biến động dự kiến lớn nhất (1 ngày)</b>: "
                     + ", ".join(f"{r['coin']} {pct(r['d70'])}" for r in vol))
    if hi:
        lines.append("🟢 <b>Nghiêng tăng 1 tuần</b>: " + ", ".join(f"{r['coin']} {r['pw']:.0%}" for r in hi))
    if lo:
        lines.append("🔴 <b>Nghiêng giảm 1 tuần</b>: " + ", ".join(f"{r['coin']} {r['pw']:.0%}" for r in lo))
    lines.append("<i>↑1T chỉ hiện khi mô hình xác suất đã chứng minh có ích trên dữ liệu ngoài mẫu; "
                 "“–” nghĩa là coi như 50/50.</i>")
    return "\n".join(lines)


def rs_snapshot(cfg: Config, db: DB, universe: list[dict]):
    """Bảng mạnh/yếu so với BTC, tính một lần cho cả báo cáo. None nếu chưa đủ dữ liệu."""
    try:
        from . import rs
        syms = [u["symbol"] for u in universe]
        P, V = rs.load_panel(db, syms)
        snap = rs.snapshot(P, V, cfg.rs_top_n or cfg.universe_size or len(syms))
        return None if snap.empty else snap
    except Exception as e:
        log.warning("Không tính được bảng mạnh/yếu so với BTC (%s)", e)
        return None


def daily_report(cfg: Config, db: DB, universe: list[dict]) -> list[str]:
    msgs = [header_message(cfg, db)]
    snap = rs_snapshot(cfg, db, universe) if cfg.rs_daily else None
    for u in universe:
        if u.get("watch"):
            m = coin_message(cfg, db, u["symbol"], snap)
            if m:
                msgs.append(m)
    others = [u for u in universe if not u.get("watch")]
    if others:
        m = universe_message(cfg, db, universe)
        if m:
            msgs.append(m)
    if snap is not None and len(snap) >= 4:
        from .rsstudy import telegram_message
        msgs.append(telegram_message({"snap": snap}, n=min(8, len(snap) // 2)))
    msgs.append("<i>Dự báo xác suất, không phải lời khuyên đầu tư.</i>")
    return msgs


def forecast_message(cfg: Config, db: DB, universe: list[dict]) -> str:
    """Toàn bộ báo cáo thành một chuỗi (send_telegram tự chia nếu quá dài)."""
    return "\n\n".join(daily_report(cfg, db, universe))


# ======================= cảnh báo =======================
def check_trend_alerts(cfg: Config, db: DB) -> list[str]:
    """Báo khi một khung đổi trạng thái hoặc gãy cấu trúc (chỉ coin watchlist, mỗi sự kiện 1 lần)."""
    from . import trend
    sent = []
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    for sym in cfg.watchlist:
        kl = db.load_klines(sym, "1h")
        if kl.empty:
            continue
        cur = trend.current(kl)
        for key, v in cur.items():
            if key not in cfg.trend_alert_tfs:
                continue
            t = int(v["time"].value // 1_000_000)
            msgs = []
            if v["state"] != v["prev_state"]:
                msgs.append(("state", f"{trend.ARROW[v['state']]} <b>{coin(sym)} khung {v['tf'].name}: "
                                      f"{trend.STATE_VN[v['prev_state']]} → {trend.STATE_VN[v['state']]}</b>"))
            if v["break"] != 0:
                lvl = v["swing_hi"] if v["break"] > 0 else v["swing_lo"]
                msgs.append(("break", f"🔀 <b>{coin(sym)} khung {v['tf'].name}: gãy cấu trúc "
                                      f"{'giảm (đóng nến trên đỉnh gần nhất)' if v['break'] > 0 else 'tăng (đóng nến dưới đáy gần nhất)'}</b>"))
            for kind, text in msgs:
                k = f"trend:{sym}:{key}:{kind}:{t}"
                if db.alert_sent(k):
                    continue
                text += f"\nGiá {fmt_price(v['close'])} · MA {fmt_price(v['ma'])} · đỉnh gần {fmt_price(v['swing_hi'])} · đáy gần {fmt_price(v['swing_lo'])}"
                text += "\n<i>Tín hiệu luôn đến sau đỉnh/đáy; xem tỷ lệ đúng trong báo cáo trendstudy.</i>"
                send_telegram(cfg, text)
                db.log_alert(k, now_ms, "trend", text)
                sent.append(text)
    return sent


def check_rebound_alerts(cfg: Config, db: DB, symbols: list[str]) -> list[str]:
    """BTC vừa có tín hiệu hồi từ đáy 24 giờ ở nến vừa đóng → gửi danh sách coin nên xem (mỗi tín hiệu 1 lần)."""
    if not cfg.rebound_alert:
        return []
    from . import rebound as rb
    cur = rb.current(db, symbols, cfg, cfg.rs_top_n or cfg.universe_size or len(symbols))
    sig = cur.get("signal")
    if not sig or int(sig["level"]) not in [int(x) for x in cfg.rebound_levels]:
        return []
    key = f"rebound:{int(sig['level'])}:{int(sig['time'].value // 1_000_000)}"
    if db.alert_sent(key):
        return []
    strat, proven = rb.choose_strategy(cfg, db)
    text = rb.alert_message(cur, strat, proven, rb.load_study(db), cfg.rebound_top_k)
    send_telegram(cfg, text)
    db.log_alert(key, int(datetime.now(timezone.utc).timestamp() * 1000), "rebound", text)
    return [text]


def check_alerts(cfg: Config, db: DB, prices: dict[str, float]) -> list[str]:
    """Cảnh báo khi giá coin trong watchlist phá vùng dự báo, và nhắc trước sự kiện. Mỗi cảnh báo gửi 1 lần."""
    sent = []
    now = datetime.now(timezone.utc)
    now_ms = int(now.timestamp() * 1000)
    fc = db.latest_forecasts()
    lo_col, hi_col = ("q05", "q95") if cfg.alert_band == "90" else ("q15", "q85")
    for r in fc.itertuples():
        price = prices.get(r.symbol)
        if (price is None or r.symbol not in cfg.watchlist or r.horizon not in cfg.alert_horizons
                or now_ms > r.target_ts):
            continue
        side = "trên" if price > getattr(r, hi_col) else "dưới" if price < getattr(r, lo_col) else None
        if not side:
            continue
        key = f"break:{r.symbol}:{r.horizon}:{r.created_ts}:{side}"
        if db.alert_sent(key):
            continue
        edge = getattr(r, hi_col) if side == "trên" else getattr(r, lo_col)
        msg = (f"⚠️ <b>{coin(r.symbol)} phá vùng {cfg.alert_band}%</b> khung {HORIZON_VN[r.horizon]}\n"
               f"Giá {fmt_price(price)} — {'vượt lên' if side == 'trên' else 'thủng xuống'} {fmt_price(edge)}\n"
               f"Biến động bất thường so với dự báo, kiểm tra lại vị thế.")
        send_telegram(cfg, msg)
        db.log_alert(key, now_ms, "break", msg)
        sent.append(msg)

    tz = ZoneInfo(cfg.timezone)
    for name, t in events.upcoming(now, max(cfg.event_reminder_hours) + 1):
        hrs = (t - now).total_seconds() / 3600
        for rh in cfg.event_reminder_hours:
            if hrs <= rh:
                key = f"event:{name}:{t.isoformat()}:{rh}"
                if db.alert_sent(key):
                    continue
                msg = f"⏰ <b>{name}</b> lúc {t.astimezone(tz):%H:%M %d/%m} (còn {_countdown(t, now)}). " \
                      f"Biến động có thể tăng mạnh."
                send_telegram(cfg, msg)
                db.log_alert(key, now_ms, "event", msg)
                sent.append(msg)
                break
    return sent
