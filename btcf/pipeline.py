"""Các bước chạy: cập nhật dữ liệu, huấn luyện, dự báo, cảnh báo, và bộ lập lịch 24/7."""
from __future__ import annotations

import logging
import time

from .config import HORIZONS, MARKET, Config, coin
from .db import DB
from .features import build_features
from .forecast import run_forecast, score_forecasts
from .models import train_all
from .notify import check_alerts, check_rebound_alerts, check_trend_alerts, daily_report, send_telegram
from . import liqmap
from .sources import binance, binance_archive, deribit, etf_onchain
from .sources.universe import get_universe

log = logging.getLogger("btcf.pipeline")


def _safe(fn, *a):
    try:
        return fn(*a)
    except Exception as e:
        log.warning("%s%s lỗi: %s", getattr(fn, "__name__", fn), a[2:3], e)


def symbols(cfg: Config, refresh: bool = False) -> list[dict]:
    try:
        return get_universe(cfg, refresh)
    except Exception as e:
        log.warning("Không lấy được danh sách coin (%s) — chỉ dùng watchlist", e)
        return [{"symbol": s, "name": coin(s), "rank": None, "watch": True} for s in cfg.watchlist]


def update_data(cfg: Config, db: DB, universe: list[dict], daily_sources: bool = False) -> None:
    for u in universe:
        s = u["symbol"]
        try:
            binance.fetch_klines(cfg, db, s, "1h")
        except Exception as e:
            log.warning("%s: không tải được nến (%s)", s, e)
            continue
        _safe(binance.fetch_funding, cfg, db, s)
        _safe(binance.fetch_futures_stats, cfg, db, s)
        if cfg.use_deribit and s in deribit.SUPPORTED:
            _safe(deribit.fetch_dvol, cfg, db, s)
            _safe(deribit.fetch_options_snapshot, cfg, db, s)
        # mỗi giờ: chỉ gọi khi thiếu phiên gần nhất (hiện chỉ BTC có chuỗi ETF)
        if cfg.use_etf and (daily_sources or (s == MARKET and etf_onchain.etf_da_cu(db, s))):
            _safe(etf_onchain.fetch_etf_flows, cfg, db, s)
        if daily_sources and cfg.use_liq_map and s in cfg.liq_set:
            _safe(binance_archive.fetch_metrics_archive, cfg, db, s)
    if cfg.use_onchain and (daily_sources or etf_onchain.onchain_can_lay(db)):
        _safe(etf_onchain.fetch_onchain, cfg, db)


def add_liq_features(cfg: Config, db: DB, s: str, feat):
    """Ghép đặc trưng bản đồ thanh lý (nếu có OI) và lưu cụm gần nhất để báo cáo."""
    if not (cfg.use_liq_map and s in cfg.liq_set):
        return feat
    oi = binance_archive.load_oi_hourly(db, s)
    if oi.empty:
        return feat
    kl = db.load_klines(s, "1h")
    f, _, _ = liqmap.compute(kl, oi, binance_archive.load_taker_share(db, s), cfg.liq_leverage,
                             cfg.liq_mm, cfg.liq_half_life_h)
    if f.empty:
        return feat
    last = f.iloc[-1]
    ts = int(f.index[-1].value // 1_000_000)
    for k in ("liq_up_peak_px", "liq_up_peak_m", "liq_dn_peak_px", "liq_dn_peak_m", "liq_imb_5"):
        db.upsert_series(f"{s}:{k}", [(ts, last[k])])
    return feat.join(f[liqmap.MODEL_COLS], how="left")


def _features_iter(db: DB, universe: list[dict], cfg: Config | None = None):
    """Dựng đặc trưng BTC trước, rồi dùng nó làm đặc trưng thị trường cho các coin khác."""
    market = None
    order = sorted(universe, key=lambda u: u["symbol"] != MARKET)
    for u in order:
        s = u["symbol"]
        try:
            feat = build_features(db, s, market=market)
            if cfg is not None:
                try:
                    feat = add_liq_features(cfg, db, s, feat)
                except Exception as e:
                    log.warning("%s: bỏ qua bản đồ thanh lý (%s)", s, e)
        except Exception as e:
            log.warning("%s: không dựng được đặc trưng (%s)", s, e)
            continue
        if s == MARKET:
            market = feat
        yield s, feat


def train(cfg: Config, db: DB, universe: list[dict], only: list[str] | None = None) -> dict:
    out = {}
    t0 = time.time()
    for s, feat in _features_iter(db, universe, cfg):
        if only and s not in only:
            continue
        out[s] = train_all(feat, cfg, s)
        ok = sum("error" not in v for v in out[s].values())
        log.info("Huấn luyện %s: %d/%d khung (%.0fs)", s, ok, len(HORIZONS), time.time() - t0)
    return out


def forecast_all(cfg: Config, db: DB, universe: list[dict]) -> int:
    n = 0
    for s, feat in _features_iter(db, universe, cfg):
        try:
            n += len(run_forecast(cfg, db, s, feat))
        except Exception as e:
            log.warning("%s: dự báo lỗi (%s)", s, e)
    log.info("Đã dự báo %d (coin × khung)", n)
    return n


def hourly_job(cfg: Config, db: DB) -> None:
    uni = symbols(cfg)
    update_data(cfg, db, uni)
    score_forecasts(db)
    forecast_all(cfg, db, uni)
    _safe(check_trend_alerts, cfg, db)
    _safe(check_rebound_alerts, cfg, db, [u["symbol"] for u in uni])
    if cfg.notify_hourly:
        for m in daily_report(cfg, db, [u for u in uni if u.get("watch")]):
            send_telegram(cfg, m)
    watch_job(cfg, db)


def watch_job(cfg: Config, db: DB) -> None:
    try:
        prices = binance.latest_prices(cfg)
    except Exception as e:
        log.warning("Không lấy được giá hiện tại: %s", e)
        return
    check_alerts(cfg, db, prices)


def daily_job(cfg: Config, db: DB, gui: bool = True) -> None:
    """Cập nhật dữ liệu đầy đủ mỗi ngày; gui=False -> không gửi báo cáo dự báo chi tiết (đã gộp vào bản tin sáng, N2)."""
    uni = symbols(cfg)
    _safe(update_data, cfg, db, uni, True)
    if not gui:
        return
    for m in daily_report(cfg, db, uni):
        send_telegram(cfg, m)


def weekly_job(cfg: Config, db: DB) -> None:
    uni = symbols(cfg, refresh=True)
    _safe(update_data, cfg, db, uni)
    res = train(cfg, db, uni)
    lines = [f"🔧 <b>Đã huấn luyện lại {len(res)} coin</b>"]
    for hz in HORIZONS:
        ok = [v[hz] for v in res.values() if "error" not in v.get(hz, {"error": 1})]
        ml = sum(m["bands_model"] == "ml" for m in ok)
        sk = sum(m["k_up"] > 0 for m in ok)
        lines.append(f"• {hz}: {len(ok)} coin có mô hình · vùng giá dùng học máy {ml} · xác suất có ích {sk}")
    for s in [u["symbol"] for u in uni if u.get("watch")]:
        v = res.get(s, {})
        parts = [f"{hz}:{m['bands_model']}" + ("+p" if m.get("k_up", 0) > 0 else "")
                 for hz, m in v.items() if "error" not in m]
        lines.append(f"• {coin(s)}: {' '.join(parts) or 'lỗi'}")
    if cfg.notify_weekly:
        send_telegram(cfg, "\n".join(lines))
    if cfg.rebound_alert:                        # làm mới kiểm định chọn coin khi BTC hồi (v1.5)
        try:
            from . import reboundstudy
            r = reboundstudy.run(cfg, db, [u["symbol"] for u in uni])
            if cfg.notify_weekly:
                send_telegram(cfg, reboundstudy.telegram_summary(r))
        except Exception as e:
            log.warning("Kiểm định chọn coin khi BTC hồi lỗi: %s", e)


def run_daemon(cfg: Config, db: DB) -> None:
    from apscheduler.schedulers.blocking import BlockingScheduler

    hh, mm = map(int, cfg.daily_report_time.split(":"))
    s = BlockingScheduler(timezone=cfg.timezone)
    kw = dict(max_instances=1, coalesce=True, misfire_grace_time=600)
    s.add_job(hourly_job, "cron", minute=2, args=[cfg, db], id="hourly", **kw)
    s.add_job(watch_job, "cron", minute="*/5", args=[cfg, db], id="watch", **kw)
    s.add_job(daily_job, "cron", hour=hh, minute=mm, args=[cfg, db], id="daily", **kw)
    s.add_job(weekly_job, "cron", day_of_week="sun", hour=3, minute=15, args=[cfg, db], id="weekly", **kw)
    n = len(symbols(cfg))
    log.info("Đang chạy 24/7 cho %d coin: dự báo hằng giờ (phút 02), canh giá mỗi 5 phút, "
             "báo cáo %s, huấn luyện lại 03:15 Chủ nhật. Ctrl+C để dừng.", n, cfg.daily_report_time)
    send_telegram(cfg, f"✅ Hệ thống dự báo đã khởi động — {n} coin.")
    s.start()
