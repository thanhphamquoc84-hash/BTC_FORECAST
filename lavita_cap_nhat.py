# -*- coding: utf-8 -*-
"""LAVITA (20/11/2026) - 1 lan cap nhat theo lich Windows (thay cho 'run.py daemon' chay 24/7).
Moi lan (moi gio): pipeline.hourly_job = tai gia moi, cham du bao den han, du bao lai, canh bao xu huong / BTC hoi / pha vung.
Dung gio bao cao (config daily_report_time, mac dinh 07): them daily_job (bao cao ngay - gui Telegram).
Token Telegram: Windows Credential Manager (lavita_bi_mat.py, nhap tren trang) truoc, .env cu sau.
Chu nhat 03 gio: them weekly_job (lam moi danh sach top 50 + huan luyen lai).
Khoa file chong chay chong (lan truoc chua xong -> bo qua lan nay). Nhat ky: logs\\lich.log
"""
import datetime
import logging
import os
import sys
import time
from pathlib import Path

GOC = Path(__file__).resolve().parent
sys.path.insert(0, str(GOC))


def main():
    import lavita_bi_mat
    lavita_bi_mat.nap_va_che()        # token Telegram tu Credential Manager (truoc load_config), che token trong nhat ky
    (GOC / 'logs').mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s',
                        handlers=[logging.FileHandler(GOC / 'logs' / 'lich.log', encoding='utf-8'), logging.StreamHandler(sys.stdout)])
    log = logging.getLogger('lavita.lich')
    khoa = GOC / 'data' / 'lich.khoa'
    if khoa.exists() and time.time() - khoa.stat().st_mtime < 3 * 3600:
        log.warning('Lan truoc chua xong (%s) - bo qua lan nay', khoa)
        return 0
    khoa.parent.mkdir(exist_ok=True)
    khoa.write_text(str(os.getpid()))
    try:
        from btcf import pipeline
        from btcf.config import load_config
        from btcf.db import DB
        cfg = load_config()
        db = DB(cfg.db_path)
        now = datetime.datetime.now()
        t0 = time.time()
        log.info('=== Cap nhat theo lich %s', now.strftime('%d/%m/%Y %H:%M'))
        pipeline.hourly_job(cfg, db)
        __import__('lavita_xu_huong').moi_gio(cfg.db_path)   # P1: xu huong 6 khung (tu bat loi; kiem chung lai moi 7 ngay)
        try:                                    # canh bao do anh tu dat tren trang (Telegram neu chon) - loi khong lam hong lan cap nhat
            import lavita_canh_bao_rieng
            for nd in lavita_canh_bao_rieng.kiem_tra_lich(str(cfg.db_path)):
                log.info('Canh bao rieng: %s', nd)
        except Exception:
            log.exception('Canh bao rieng loi')
        if now.hour == int(cfg.daily_report_time.split(':')[0]):
            pipeline.daily_job(cfg, db)
        if now.weekday() == 6 and now.hour == 3:
            pipeline.weekly_job(cfg, db)
        log.info('=== Xong (%.0f giay)', time.time() - t0)
        return 0
    except Exception:
        log.exception('LOI cap nhat theo lich')
        return 1
    finally:
        try:
            khoa.unlink()
        except OSError:
            pass


if __name__ == '__main__':
    sys.exit(main())
