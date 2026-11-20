# -*- coding: utf-8 -*-
"""LAVITA (20/11/2026) - 1 lan cap nhat theo lich Windows (thay cho 'run.py daemon' chay 24/7).
Moi lan (moi gio): pipeline.hourly_job = tai gia moi, cham du bao den han, du bao lai, canh bao xu huong / BTC hoi / pha vung.
Dung gio bao cao (config daily_report_time, mac dinh 07): them daily_job (bao cao ngay - gui Telegram).
Token Telegram: Windows Credential Manager (lavita_bi_mat.py, nhap tren trang) truoc, .env cu sau.
Chu nhat 03 gio: them weekly_job (lam moi danh sach top 50 + huan luyen lai).
Khoa file chong chay chong (lan truoc chua xong -> bo qua lan nay). Nhat ky: logs\\lich.log
P3 van hanh (lavita_van_hanh.py): kiem mang + tu thu lai loi mang, kiem du lieu (lavita_kiem_du_lieu.py),
ghi phien ban mo hinh theo du bao, sao luu CSDL 1 lan/ngay, nhat ky logs\\van_hanh.jsonl, dem loi lien tiep ->
Telegram khi hong 2 lan lien tiep va khi hoi phuc.
"""
import datetime
import logging
import os
import sys
import time
from pathlib import Path

GOC = Path(__file__).resolve().parent
sys.path.insert(0, str(GOC))


def _buoc(log, loi, ten, fn, *a):
    """Chay 1 buoc phu: loi -> ghi nhat ky + them vao danh sach loi, khong lam dung lan chay."""
    try:
        return fn(*a)
    except Exception as e:
        log.exception('%s loi', ten)
        loi.append('%s: %s' % (ten, type(e).__name__))


def main():
    import lavita_bi_mat
    lavita_bi_mat.nap_va_che()        # token Telegram tu Credential Manager (truoc load_config), che token trong nhat ky
    (GOC / 'logs').mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s',
                        handlers=[logging.FileHandler(GOC / 'logs' / 'lich.log', encoding='utf-8'), logging.StreamHandler(sys.stdout)])
    log = logging.getLogger('lavita.lich')
    import lavita_van_hanh as VH
    khoa = GOC / 'data' / 'lich.khoa'
    if khoa.exists() and time.time() - khoa.stat().st_mtime < 3 * 3600:
        log.warning('Lan truoc chua xong (%s) - bo qua lan nay', khoa)
        VH.ghi('bo_qua', ly_do='lần trước chưa xong (khóa lich.khoa)')
        return 0
    khoa.parent.mkdir(exist_ok=True)
    khoa.write_text(str(os.getpid()))
    t0, loi, kiem, sl = time.time(), [], None, None
    try:
        from btcf import pipeline
        from btcf.config import load_config
        from btcf.db import DB
        cfg = load_config()
        db = DB(cfg.db_path)
        now = datetime.datetime.now()
        log.info('=== Cap nhat theo lich %s', now.strftime('%d/%m/%Y %H:%M'))
        mang, loi_mang = VH.mang_on()
        if not mang:
            loi.append(loi_mang)
            log.error(loi_mang)
        else:
            id_tu = VH.id_du_bao_cuoi(str(cfg.db_path))
            VH.thu_lai(lambda: pipeline.hourly_job(cfg, db), ten='hourly_job')
            _buoc(log, loi, 'Phien ban mo hinh', VH.ghi_phien_ban, str(cfg.db_path), id_tu, str(cfg.model_dir))
            __import__('lavita_xu_huong').moi_gio(cfg.db_path)   # P1: xu huong 6 khung (tu bat loi; kiem chung lai moi 7 ngay)
            try:                                    # canh bao do anh tu dat tren trang (Telegram neu chon) - loi khong lam hong lan cap nhat
                import lavita_canh_bao_rieng
                for nd in lavita_canh_bao_rieng.kiem_tra_lich(str(cfg.db_path)):
                    log.info('Canh bao rieng: %s', nd)
            except Exception:
                log.exception('Canh bao rieng loi')
            try:                                    # Q3: canh bao tu dong (chong trung, gio yen lang) - loi khong lam hong lan cap nhat
                for sk in __import__('lavita_canh_bao_tm').quet(str(GOC)):
                    log.info('Canh bao tu dong: %s (gui: %s %s)', sk['tieu_de'], sk['da_gui'], sk['ly_do'])
            except Exception:
                log.exception('Canh bao tu dong loi')
        import lavita_kiem_du_lieu as KD
        kiem = _buoc(log, loi, 'Kiem du lieu', KD.kiem, str(cfg.db_path))
        if kiem:
            KD.luu(kiem)
            VH.ghi('kiem_du_lieu', muc=kiem['muc'], tom_tat=kiem['tom_tat'], btc_cu_gio=kiem.get('btc_cu_gio'), giay=kiem.get('giay'))
            log.info('Kiem du lieu: %s - %s', kiem['muc'], kiem['tom_tat'])
            if kiem['muc'] == 'loi':
                loi.append('Dữ liệu lỗi/cũ: ' + kiem['tom_tat'])
        if mang:
            if now.hour == int(cfg.daily_report_time.split(':')[0]):
                VH.thu_lai(lambda: pipeline.daily_job(cfg, db), ten='daily_job')
            if now.weekday() == 6 and now.hour == 3:
                pipeline.weekly_job(cfg, db)
        sl = VH.sao_luu(str(cfg.db_path))
        if sl.get('loi'):
            loi.append('Sao lưu: ' + sl['loi'])
        log.info('=== Xong (%.0f giay)%s', time.time() - t0, (' - LOI: ' + '; '.join(loi)) if loi else '')
    except Exception as e:
        log.exception('LOI cap nhat theo lich')
        loi.append('%s: %s' % (type(e).__name__, str(e)[:200]))
    finally:
        try:
            khoa.unlink()
        except OSError:
            pass
        VH.ket_thuc_lan(not loi, loi, round(time.time() - t0), kiem_muc=kiem['muc'] if kiem else None,
                        sao_luu=sl['ten'] if sl and sl.get('lam') and not sl.get('loi') else None)
    return 1 if loi else 0


if __name__ == '__main__':
    sys.exit(main())
