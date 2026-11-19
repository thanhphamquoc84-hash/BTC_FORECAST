"""Điểm chạy chính.

    python run.py init       # tải toàn bộ lịch sử (lần đầu: ~15 phút với 4 coin, ~1–2 giờ với top 50)
    python run.py train      # huấn luyện mô hình 4 khung cho mọi coin
    python run.py forecast   # cập nhật dữ liệu + dự báo + in/gửi báo cáo
    python run.py report     # gửi báo cáo từ dự báo mới nhất
    python run.py coins      # xem danh sách coin đang theo dõi
    python run.py daemon     # chạy 24/7 theo lịch
    python run.py testtg     # gửi tin thử Telegram
    python run.py selftest   # kiểm thử toàn hệ thống với dữ liệu giả (không cần mạng)
    python run.py liqdata    # tải lịch sử OI nhiều năm (data.binance.vision) cho bản đồ thanh lý
    python run.py liqstudy   # kiểm định: giá có bị hút về vùng thanh lý Long/Short không
    python run.py liqselftest  # kiểm thử phép kiểm định với dữ liệu giả có/không có hiệu ứng
    python run.py trend      # in trạng thái xu hướng 4 khung + mốc gãy cho watchlist
    python run.py trendstudy # kiểm định lịch sử: tín hiệu xu hướng / đổi chiều đúng bao nhiêu, muộn bao lâu
    python run.py trendselftest  # kiểm thử module xu hướng (chống nhìn trước) bằng dữ liệu giả
    python run.py rs         # bảng mạnh/yếu so với BTC (1h, 24h, 7 ngày, 30 ngày) cho top 50 + báo cáo HTML
    python run.py rsstudy    # như rs + kiểm định lịch sử: coin mạnh có mạnh tiếp không
    python run.py rsselftest # kiểm thử module mạnh/yếu (bẫy beta, chống nhìn trước) bằng dữ liệu giả
    python run.py rebound    # BTC có đang hồi từ đáy 24 giờ không + danh sách coin top 50 nên chọn
    python run.py reboundstudy   # kiểm định: khi BTC hồi, cách chọn coin nào thắng rổ mua đều
    python run.py reboundselftest  # kiểm thử module chọn coin khi BTC hồi bằng dữ liệu giả

Thêm --only ETHUSDT,SOLUSDT để chỉ chạy init/train/forecast cho vài coin.
"""
from __future__ import annotations

import argparse
import logging
import sys

from btcf import __version__
from btcf.config import ROOT, load_config
from btcf.db import DB


def main() -> None:
    ap = argparse.ArgumentParser(description=f"Crypto Forecast v{__version__}")
    ap.add_argument("cmd", choices=["init", "train", "forecast", "report", "coins", "daemon", "testtg", "selftest",
                                    "liqdata", "liqstudy", "liqselftest", "trend", "trendstudy", "trendselftest",
                                    "rs", "rsstudy", "rsselftest", "rebound", "reboundstudy", "reboundselftest"])
    ap.add_argument("--config", default=None)
    ap.add_argument("--only", default="", help="vd: ETHUSDT,SOLUSDT")
    a = ap.parse_args()

    (ROOT / "logs").mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.StreamHandler(sys.stdout),
                  logging.FileHandler(ROOT / "logs" / "btcf.log", encoding="utf-8")])

    if a.cmd == "selftest":
        from btcf.selftest import run_selftest
        run_selftest()
        return
    if a.cmd == "trendselftest":
        from btcf.trendselftest import run_trend_selftest
        run_trend_selftest()
        print("\n✅ TRENDSELFTEST ĐẠT")
        return
    if a.cmd == "rsselftest":
        from btcf.rsselftest import run_rs_selftest
        run_rs_selftest()
        print("\n✅ RSSELFTEST ĐẠT")
        return
    if a.cmd == "reboundselftest":
        from btcf.reboundselftest import run_rebound_selftest
        run_rebound_selftest()
        print("\n✅ REBOUNDSELFTEST ĐẠT")
        return
    if a.cmd == "liqselftest":
        from btcf.liqselftest import run_liq_selftest
        run_liq_selftest()
        print("\n✅ LIQSELFTEST ĐẠT")
        return

    cfg = load_config(a.config)
    db = DB(cfg.db_path)
    from btcf import pipeline
    from btcf.config import MARKET
    from btcf.forecast import score_forecasts
    from btcf.notify import daily_report, send_telegram

    uni = pipeline.symbols(cfg, refresh=a.cmd == "coins")
    only = [s.strip().upper() for s in a.only.split(",") if s.strip()]
    if only:
        keep = set(only) | {MARKET}                     # BTC luôn cần cho đặc trưng liên coin
        uni = [u for u in uni if u["symbol"] in keep] or \
              [{"symbol": s, "name": s[:-4], "rank": None, "watch": True} for s in keep]

    if a.cmd == "coins":
        for i, u in enumerate(uni, 1):
            print(f"{i:>3}. {u['symbol']:<12} {u['name']:<24} {'★ watchlist' if u['watch'] else ''}")
    elif a.cmd == "init":
        pipeline.update_data(cfg, db, uni, daily_sources=True)
        print("Xong. Tiếp theo: python run.py train")
    elif a.cmd == "train":
        res = pipeline.train(cfg, db, uni, only or None)
        for s, v in res.items():
            print(f"{s:<12}", "  ".join(f"{hz}:{'lỗi' if 'error' in m else m['bands_model']}" for hz, m in v.items()))
    elif a.cmd == "forecast":
        pipeline.update_data(cfg, db, uni)
        score_forecasts(db)
        pipeline.forecast_all(cfg, db, uni)
        for m in daily_report(cfg, db, uni):
            send_telegram(cfg, m)
    elif a.cmd == "report":
        for m in daily_report(cfg, db, uni):
            send_telegram(cfg, m)
    elif a.cmd == "testtg":
        ok = send_telegram(cfg, f"✅ Kết nối Telegram thành công — Crypto Forecast v{__version__}")
        print("Đã gửi." if ok else "Chưa gửi được — kiểm tra TELEGRAM_BOT_TOKEN và TELEGRAM_CHAT_ID trong .env")
    elif a.cmd == "liqdata":
        from btcf.sources.binance_archive import fetch_metrics_archive
        for s in (only or cfg.liq_set):
            fetch_metrics_archive(cfg, db, s)
        print("Xong. Tiếp theo: python run.py liqstudy")
    elif a.cmd == "liqstudy":
        from btcf.liqstudy import run_study, telegram_summary
        for s in (only or cfg.liq_set):
            try:
                res = run_study(cfg, db, s)
            except Exception as e:
                print(f"{s}: {e}")
                continue
            msg = telegram_summary(res)
            print(msg)
            send_telegram(cfg, msg)
    elif a.cmd == "trend":
        from btcf import trend
        from btcf.notify import fmt_price
        for s in (only or cfg.watchlist):
            kl = db.load_klines(s, "1h")
            if kl.empty:
                print(f"{s}: chưa có dữ liệu")
                continue
            cur = trend.current(kl)
            print(f"\n{s}  giá {fmt_price(kl.close.iloc[-1])}")
            for v in cur.values():
                st, ma, mo = v["parts"]
                print(f"  {v['tf'].name:<6} {trend.ARROW[v['state']]} {trend.STATE_VN[v['state']]:<9} điểm {v['score']:+d} "
                      f"(cấu trúc {st:+d}, MA {ma:+d}, động lượng {mo:+d}) · đỉnh gần {fmt_price(v['swing_hi'])} · "
                      f"đáy gần {fmt_price(v['swing_lo'])} · MA {fmt_price(v['ma'])}")
    elif a.cmd == "trendstudy":
        from btcf.trendstudy import run_trend_study, telegram_summary
        for s in (only or cfg.watchlist):
            try:
                res = run_trend_study(db, s)
            except Exception as e:
                print(f"{s}: {e}")
                continue
            msg = telegram_summary(res)
            print(msg)
            send_telegram(cfg, msg)
    elif a.cmd in ("rs", "rsstudy"):
        from btcf import rsstudy
        syms = [u["symbol"] for u in uni]
        try:
            res = rsstudy.run(db, syms, cfg.rs_top_n or cfg.universe_size or len(syms),
                              with_backtest=a.cmd == "rsstudy")
        except Exception as e:
            print(f"Lỗi: {e}")
            return
        msg = rsstudy.telegram_message(res, n=min(10, len(res["snap"]) // 2))
        print(msg)
        print(f"\nBáo cáo: {res['html']}")
        send_telegram(cfg, msg)
    elif a.cmd == "reboundstudy":
        from btcf import reboundstudy
        res = reboundstudy.run(cfg, db, [u["symbol"] for u in uni])
        msg = reboundstudy.telegram_summary(res)
        print(msg)
        print(f"\nBáo cáo: {res['html']}")
        send_telegram(cfg, msg)
    elif a.cmd == "rebound":
        from btcf import rebound as rb
        from btcf.notify import fmt_price
        syms = [u["symbol"] for u in uni]
        cur = rb.current(db, syms, cfg, cfg.rs_top_n or cfg.universe_size or len(syms))
        strat, proven = rb.choose_strategy(cfg, db)
        if cur["signal"]:
            msg = rb.alert_message(cur, strat, proven, rb.load_study(db), cfg.rebound_top_k)
            print(msg)
            send_telegram(cfg, msg)
        else:
            st = cur["state"]
            print(f"Chưa có tín hiệu ở nến vừa đóng. BTC đáy 24 giờ {fmt_price(st['low'])} · giảm {st['dd'] * 100:+.1f}% từ đỉnh "
                  f"{fmt_price(st['peak'])} · đã lấy lại {st['retr'] * 100:.0f}% · đáy giữ {st['hours_since_low']} giờ")
            f = cur["features"]
            if f is not None and not f.empty:
                print(f"Xếp hạng tham khảo theo {rb.STRAT_VN[strat]}{'' if proven else ' (chưa kiểm định)'}:")
                for s, r in rb.pick(f, strat, cfg.rebound_top_k).iterrows():
                    print(f"  {s:<14} β {r['beta']:.2f} · giảm {r['dd'] * 100:+.1f}% · α giảm {r['dip_alpha'] * 100:+.1f}% · hồi {r['bounce'] * 100:+.1f}%")
    elif a.cmd == "daemon":
        pipeline.run_daemon(cfg, db)


if __name__ == "__main__":
    main()
