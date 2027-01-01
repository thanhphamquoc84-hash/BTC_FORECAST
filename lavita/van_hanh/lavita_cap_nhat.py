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
import subprocess
import sys
import threading
import time
from pathlib import Path


def _dang_test():
    """Dang chay kiem thu (da nap module tests.test_* / test_*)? KHONG dung "unittest in sys.modules": numpy / pandas tu nap unittest ca khi chay that."""
    return any(m.startswith(("tests.", "test_")) for m in list(sys.modules))

GOC = Path(__file__).resolve().parents[2]      # goc repo (file nay nam trong lavita\<nhom>\)
sys.path.insert(0, str(GOC))


def _buoc(log, loi, ten, fn, *a):
    """Chay 1 buoc phu: loi -> ghi nhat ky + them vao danh sach loi, khong lam dung lan chay."""
    try:
        return fn(*a)
    except Exception as e:
        log.exception('%s loi', ten)
        loi.append('%s: %s' % (ten, type(e).__name__))


# I1: cac ham cua btcf.pipeline duoc bam gio trong hourly_job (2 dong dau '-' la phan nam TRONG buoc du bao)
BUOC_PIPELINE = {'update_data': 'tai gia', 'score_forecasts': 'cham diem', 'forecast_all': 'du bao (tong)',
                 'run_forecast': '- du bao: mo hinh', 'add_liq_features': '- du bao: ban do thanh ly'}

GIOI_HAN_PHUT = 170        # < 3 gio (han cua khoa lich.khoa): lan chay qua lau tu dung truoc khi lan khac duoc phep chay chong


def _het_gio(khoa, log, VH, t0, thoat=os._exit):
    """Lan cap nhat qua GIOI_HAN_PHUT: ghi loi (-> Telegram khi hong 2 lan lien tiep), go khoa, dung tien trinh."""
    phut = round((time.time() - t0) / 60)
    try:
        log.error('QUA GIOI HAN %d phut (da chay %d phut) - dung lan cap nhat nay', GIOI_HAN_PHUT, phut)
        VH.ket_thuc_lan(False, ['Quá giới hạn %d phút (máy quá tải hoặc treo)' % GIOI_HAN_PHUT], round(time.time() - t0))
    except Exception:
        pass
    finally:
        try:
            khoa.unlink()
        except OSError:
            pass
        logging.shutdown()
        thoat(3)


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
    import lavita_do_tai as DO                 # I1: thoi gian tung buoc + tai may -> logs\\van_hanh.jsonl (chi doc so do cua Windows)
    dh, dau = DO.DongHo(), DO.chup()
    canh = threading.Timer(GIOI_HAN_PHUT * 60, _het_gio, (khoa, log, VH, t0))     # R4: qua gio -> tu dung, khong treo nhieu gio / chay chong
    canh.daemon = True
    canh.start()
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
            if not _dang_test():                    # truoc du bao de so lieu gan dau gio; tien trinh rieng, loi khong lam hong lan cap nhat
                for ten, tep in (('Doan nen 4 gio', 'doan_nen_4h.py'), ('OI 100 coin', 'top_100.py')):
                    try:
                        r = subprocess.run([sys.executable, '-X', 'utf8', str(GOC / 'giao_dien' / tep), '--gio'], capture_output=True, stdin=subprocess.DEVNULL, timeout=600,
                                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                        log.info('%s: %s', ten, 'xong' if r.returncode == 0 else 'LOI ' + r.stderr.decode('utf-8', 'replace')[-300:])
                    except Exception:
                        log.exception('%s loi', ten)
            id_tu = VH.id_du_bao_cuoi(str(cfg.db_path))
            with dh.boc(pipeline, BUOC_PIPELINE), dh.buoc('hourly_job (tong)'):
                VH.thu_lai(lambda: pipeline.hourly_job(cfg, db), ten='hourly_job')
            dh.moc()
            _buoc(log, loi, 'Phien ban mo hinh', VH.ghi_phien_ban, str(cfg.db_path), id_tu, str(cfg.model_dir))
            __import__('lavita_xu_huong').moi_gio(cfg.db_path)   # P1: xu huong 6 khung (tu bat loi; kiem chung lai moi 7 ngay)
            dh.moc('phien ban + xu huong')
            __import__('lavita_chi_so').moi_gio(str(GOC), str(cfg.db_path), log.info)   # D0: chi so dang bao gi (tu bat loi)
            __import__('lavita_bien_do').moi_gio(str(GOC), str(cfg.db_path), log.info)  # F1: bien do dao dong hien tai (tu bat loi, chi doc)
            __import__('lavita_moc_gia').moi_gio(str(GOC), str(cfg.db_path), log.info)  # F3: moc ho tro / khang cu + xac suat cham (tu bat loi, chi doc)
            __import__('lavita_adx').moi_gio(str(GOC), str(cfg.db_path), log.info)      # H2: ADX + DI 5 khung (tu bat loi, chi doc)
            dh.moc('chi so, bien do, moc gia, ADX')
            if not _dang_test():
                __import__('lavita_theo_doi').moi_gio(str(GOC), str(cfg.db_path), log.info)   # D1: ghi tin hieu moi + cham tin den han (tu bat loi)
            dh.moc('so theo doi')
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
            dh.moc('canh bao')
            if not _dang_test():       # R3: 2 chi so boi canh ngoai (toi da 6 gio 1 lan); khong goi mang khi dang chay test
                try:
                    kq = __import__('lavita_boi_canh').tai(str(GOC))
                    if kq['tai']:
                        log.info('Boi canh: da tai%s', (' - loi: ' + '; '.join(kq['loi'])) if kq['loi'] else '')
                except Exception:
                    log.exception('Boi canh loi')
                __import__('lavita_ban_tin').moi_gio(str(GOC), log=log.info)   # D4: ban tin sang / tuan qua Telegram (moi ngay 1 lan, tu bat loi)
                try:                                # bao cao gio + bao cao ngay (sau du bao de co vung gia moi); tien trinh rieng, khong gui Telegram
                    r = subprocess.run([sys.executable, '-X', 'utf8', str(GOC / 'giao_dien' / 'bao_cao_dinh_ky.py'), '--lich'], capture_output=True, stdin=subprocess.DEVNULL, timeout=600,
                                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                    log.info('Bao cao gio / ngay: %s', 'xong' if r.returncode == 0 else 'LOI ' + r.stderr.decode('utf-8', 'replace')[-300:])
                except Exception:
                    log.exception('Bao cao gio / ngay loi')
        dh.moc('boi canh, ban tin')
        import lavita_kiem_du_lieu as KD
        kiem = _buoc(log, loi, 'Kiem du lieu', KD.kiem, str(cfg.db_path))
        if kiem:
            KD.luu(kiem)
            VH.ghi('kiem_du_lieu', muc=kiem['muc'], tom_tat=kiem['tom_tat'], btc_cu_gio=kiem.get('btc_cu_gio'), giay=kiem.get('giay'))
            log.info('Kiem du lieu: %s - %s', kiem['muc'], kiem['tom_tat'])
            if kiem['muc'] == 'loi':
                loi.append('Dữ liệu lỗi/cũ: ' + kiem['tom_tat'])
        dh.moc('kiem du lieu')
        if mang:
            if now.hour == int(cfg.daily_report_time.split(':')[0]):
                gui_bc = __import__('lavita_ban_tin').doc(str(GOC)).get('kieu') != 'gop'     # N2: ban gop da thay bao cao chi tiet
                VH.thu_lai(lambda: pipeline.daily_job(cfg, db, gui=gui_bc), ten='daily_job')
            if now.weekday() == 6 and now.hour == 3:
                pipeline.weekly_job(cfg, db)
            if now.weekday() == 6 and now.hour == 5 and not _dang_test():      # R1: kiem thu lai chien luoc moi tuan (CN 05 gio)
                def _chien_luoc():
                    import json as _json
                    import lavita_chien_luoc as CL
                    with open(GOC / 'data' / 'universe.json', encoding='utf-8') as f:
                        coins = [c['symbol'] for c in _json.load(f)['coins']]
                    log.info('Chien luoc: %s', CL.chay(coins, str(GOC), in_ra=lambda *a: None)['dem'])
                    __import__('lavita_canh_bao_kc').chay(coins, str(GOC))          # R2: do lai "sau canh bao gia di the nao"
                    log.info('Chi so: %s', __import__('lavita_chi_so').chay(coins, str(GOC), str(cfg.db_path), in_ra=lambda *a: None)['dem'])   # D0
                _buoc(log, loi, 'Kiem thu chien luoc', _chien_luoc)
                try:                                # L2: tai nen 5 / 15 phut thang moi (data\\nen_ngan.sqlite) cho nghien cuu "trong ngay" - loi mang khong tinh la loi
                    __import__('lavita_tai_nen_ngan').chay(str(GOC), in_ra=log.info)
                except Exception:
                    log.exception('Tai nen ngan loi')
                try:                                # H8: do lai kho nghien cuu moi tuan (loi rieng khong tinh la loi cua lan cap nhat)
                    __import__('lavita_nghien_cuu').chay_tat_ca(str(GOC), str(cfg.db_path), log=log.info)
                except Exception:
                    log.exception('Nghien cuu loi')
                try:                                # N4: chien luoc BTC thang / thua theo giai doan (cho bot /chienluoc <so>)
                    from lavita.nghien_cuu import lavita_chien_luoc_giai_doan as GD
                    log.info('Chien luoc theo giai doan: %d chien luoc', len(GD.chay(str(GOC), str(cfg.db_path))['ds']))
                    from lavita.nghien_cuu import lavita_quy_luat_lenh as QL      # N6: quy luat dung / sai cho bao cao PDF
                    QL.chay(str(GOC), str(cfg.db_path))
                except Exception:
                    log.exception('Chien luoc theo giai doan loi')
        dh.moc('viec hang ngay / hang tuan')
        sl = VH.sao_luu(str(cfg.db_path))
        dh.moc('sao luu')
        if sl.get('loi'):
            loi.append('Sao lưu: ' + sl['loi'])
        log.info('=== Xong (%.0f giay)%s', time.time() - t0, (' - LOI: ' + '; '.join(loi)) if loi else '')
    except Exception as e:
        log.exception('LOI cap nhat theo lich')
        loi.append('%s: %s' % (type(e).__name__, str(e)[:200]))
    finally:
        canh.cancel()
        try:
            khoa.unlink()
        except OSError:
            pass
        DO.ket_thuc(dh, dau, VH, log)
        VH.ket_thuc_lan(not loi, loi, round(time.time() - t0), kiem_muc=kiem['muc'] if kiem else None,
                        sao_luu=sl['ten'] if sl and sl.get('lam') and not sl.get('loi') else None)
    return 1 if loi else 0


if __name__ == '__main__':
    sys.exit(main())
