# -*- coding: utf-8 -*-
"""P1 (20/11/2026) - Xu huong 6 khung (1h, 4h, 8h, 1 ngay, 1 tuan, 1 thang). Chi DOC data\\btc.sqlite, khong goi mang.

  .venv\\Scripts\\python.exe lavita_xu_huong.py              # kiem chung (coin theo doi) + trang thai hien tai -> reports\\xu_huong*.json
  .venv\\Scripts\\python.exe lavita_xu_huong.py --hien-tai   # chi trang thai hien tai (watchlist + top 50) - nhe, chay moi gio
  .venv\\Scripts\\python.exe lavita_xu_huong.py --tat-ca     # kiem chung ca top 50 (lau hon)
  .venv\\Scripts\\python.exe lavita_xu_huong.py --coin ETHUSDT,SOLUSDT

Moc vao lich moi gio (lavita_cap_nhat.py): moi_gio(db_path) - tu bat loi, kiem chung lai khi file cu hon 7 ngay.
Tham khao, khong phai khuyen nghi dau tu.
"""
import argparse
import json
import logging
import os
import sys
import time
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]      # goc repo (file nay nam trong lavita\<nhom>\)
sys.path.insert(0, str(GOC))
KIEM_CHUNG_LAI_NGAY = 7


def _ds_coin(cfg, tat_ca=False):
    w = ['BTCUSDT'] + [s for s in cfg.watchlist if s != 'BTCUSDT']
    if not tat_ca:
        return w
    try:
        uni = [c['symbol'] for c in json.loads((GOC / 'data' / 'universe.json').read_text(encoding='utf-8')).get('coins', [])]
    except (OSError, ValueError):
        uni = []
    return w + [s for s in uni if s not in w]


def _db_chi_doc(path):
    """DB cua btcf nhung mo che do chi doc (khong ghi, khong tao bang)."""
    import sqlite3
    from contextlib import contextmanager
    from btcf.db import DB

    class DBDoc(DB):
        def __init__(self, p):
            self.path = Path(p)

        @contextmanager
        def conn(self):
            c = sqlite3.connect('file:%s?mode=ro' % str(self.path).replace('\\', '/'), uri=True, timeout=30)
            try:
                yield c
            finally:
                c.close()
    return DBDoc(path)


def moi_gio(db_path=None, out_dir=None, log=None):
    """Goi tu lich moi gio: trang thai hien tai; kiem chung lai neu chua co / cu hon 7 ngay. Khong bao gio nem loi."""
    log = log or logging.getLogger('lavita.xu_huong').info
    try:
        from btcf import xuhuong
        from btcf.config import load_config
        cfg = load_config()
        db = _db_chi_doc(db_path or cfg.db_path)
        out = Path(out_dir or GOC / 'reports')
        t0 = time.time()
        xuhuong.chay_hien_tai(db, _ds_coin(cfg, True), out_dir=out)
        log('Xu huong hien tai: %.0f giay' % (time.time() - t0))
        f = out / 'xu_huong.json'
        if not f.exists() or time.time() - f.stat().st_mtime > KIEM_CHUNG_LAI_NGAY * 86400:
            t0 = time.time()
            xuhuong.chay_kiem_chung(db, _ds_coin(cfg), out_dir=out, log=log)
            log('Kiem chung xu huong: %.0f giay' % (time.time() - t0))
    except Exception:
        logging.getLogger('lavita.xu_huong').exception('Xu huong loi')


def main(argv=None):
    ap = argparse.ArgumentParser(description='Xu huong 6 khung + kiem chung (chi doc sqlite)')
    ap.add_argument('--hien-tai', action='store_true', help='chi tinh trang thai hien tai')
    ap.add_argument('--tat-ca', action='store_true', help='kiem chung ca top 50')
    ap.add_argument('--coin', default='', help='danh sach coin kiem chung, cach nhau dau phay')
    ap.add_argument('--db', default='', help='duong dan sqlite (mac dinh theo config)')
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    from btcf import xuhuong
    from btcf.config import load_config
    cfg = load_config()
    db = _db_chi_doc(a.db or cfg.db_path)
    t0 = time.time()
    r = xuhuong.chay_hien_tai(db, _ds_coin(cfg, True), log=print)
    print('Trang thai hien tai: %d coin (%.0f giay)' % (len(r['coin']), time.time() - t0))
    if a.hien_tai:
        return 0
    ds = [s.strip().upper() for s in a.coin.split(',') if s.strip()] or _ds_coin(cfg, a.tat_ca)
    print('Kiem chung %d coin x 6 khung ...' % len(ds))
    kq = xuhuong.chay_kiem_chung(db, ds)
    print('Tieu chi: ' + kq['tieu_chi'])
    for k in kq['khung']:
        for nk, ten in (('N1', '1 nen sau'), ('Ne', '%d nen sau' % k['eval'])):
            x = kq['tong_hop'][k['key']][nk]
            print('  %-8s %-11s: sau TANG nghieng tang %d/%d coin · sau GIAM nghieng giam %d/%d · dao chieu %d'
                  % (k['ten'], ten, x['tang_dat'], x['so_coin'], x['giam_dat'], x['so_coin'], x['nguoc']))
    print('Ghi: reports/xu_huong.json, reports/xu_huong_hien_tai.json (%.0f giay)' % (time.time() - t0))
    return 0


if __name__ == '__main__':
    sys.exit(main())
