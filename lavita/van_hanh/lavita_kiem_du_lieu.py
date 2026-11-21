# -*- coding: utf-8 -*-
r"""P3 (20/11/2026) - kiem du lieu nen 1 gio moi lan chay lich (CHI DOC data\btc.sqlite, mo che do ro).

Theo tung coin, trong cua so N gio gan nhat (mac dinh 168 = 7 ngay):
  thieu      : so gio trong ma khong co nen (khoang trong giua 2 nen lien tiep > 1 gio)
  lech_gio   : nen co open_time khong tron gio (du lieu hong / lap lech)
  lap        : nen giong het nen truoc (O,H,L,C,V) -> nguon dung cap nhat / lap du lieu
  bat_thuong : gia <= 0, high < low, close ngoai [low, high], hoac 1 gio bien dong > NGUONG_BIEN_DONG
  cu_gio     : so gio tu nen dong cuoi den bay gio (> GIO_CU -> 'cu')
Muc: 'ok' / 'canh_bao' (thieu, lap, bat thuong) / 'loi' (khong co du lieu hoac du lieu cu qua GIO_CU).
Ket qua: dict JSON (ghi data\kiem_du_lieu.json + 1 dong logs\van_hanh.jsonl qua lavita_van_hanh).
Chay tay: python lavita_kiem_du_lieu.py [--gio 168] [--cu 3]
"""
import datetime
import json
import math
import os
import re
import sqlite3
import sys
import time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # goc repo (file nay nam trong lavita\<nhom>\)
GIO_MS = 3_600_000
CUA_SO_GIO = 168
GIO_CU = 3                 # nen moi nhat cu hon 3 gio -> loi (lich chay moi gio phut 05)
NGUONG_BIEN_DONG = 0.30    # |log(close/close_truoc)| > 0.30 (~ +35% / -26%) trong 1 gio -> bat thuong


def _ds_coin(goc=None):
    goc = goc or GOC
    """Watchlist (config.yaml) + top coin (data\\universe.json); khong co -> rong (dung DISTINCT trong DB)."""
    ds = []
    try:
        with open(os.path.join(goc, 'config.yaml'), encoding='utf-8') as f:
            m = re.search(r'^watchlist:\s*\[([^\]]*)\]', f.read(), re.M)
        if m:
            ds += [s.strip().strip('\'"') for s in m.group(1).split(',') if s.strip()]
    except OSError:
        pass
    try:
        with open(os.path.join(goc, 'data', 'universe.json'), encoding='utf-8') as f:
            ds += [c['symbol'] for c in json.load(f).get('coins', [])]
    except (OSError, ValueError, KeyError, TypeError):
        pass
    if 'BTCUSDT' not in ds:
        ds.insert(0, 'BTCUSDT')
    return list(dict.fromkeys(ds))


def _mo_ro(db_path):
    return sqlite3.connect('file:%s?mode=ro' % db_path.replace('\\', '/'), uri=True, timeout=30)


def kiem_coin(rows, bay_gio_ms, gio_cu=GIO_CU, nguong=NGUONG_BIEN_DONG):
    """rows: [(open_time, open, high, low, close, volume)] tang dan. Tra ve dict ket qua 1 coin."""
    kq = dict(so_nen=len(rows), thieu=0, lech_gio=0, lap=0, bat_thuong=0, cu_gio=None, chi_tiet=[])
    if not rows:
        kq.update(muc='loi', chi_tiet=['không có nến 1 giờ trong cửa sổ kiểm'])
        return kq
    truoc = None
    for r in rows:
        t, o, h, l, c, v = r
        if t % GIO_MS:
            kq['lech_gio'] += 1
        if None in (o, h, l, c) or min(o, h, l, c) <= 0 or h < l or not (l - 1e-12 <= c <= h + 1e-12):
            kq['bat_thuong'] += 1
            if len(kq['chi_tiet']) < 5:
                kq['chi_tiet'].append('nến %s giá lỗi (O %s H %s L %s C %s)' % (_gio(t), o, h, l, c))
        if truoc is not None:
            buoc = (t - truoc[0]) // GIO_MS
            if buoc > 1:
                kq['thieu'] += int(buoc - 1)
                if len(kq['chi_tiet']) < 5:
                    kq['chi_tiet'].append('thiếu %d nến sau %s' % (buoc - 1, _gio(truoc[0])))
            if tuple(r[1:]) == tuple(truoc[1:]) and (v or 0) > 0:
                kq['lap'] += 1
            if truoc[4] and c and truoc[4] > 0 and c > 0 and abs(math.log(c / truoc[4])) > nguong:
                kq['bat_thuong'] += 1
                if len(kq['chi_tiet']) < 5:
                    kq['chi_tiet'].append('nến %s biến động %+.0f%% trong 1 giờ' % (_gio(t), (c / truoc[4] - 1) * 100))
        truoc = r
    kq['cu_gio'] = round(max(0.0, (bay_gio_ms - (rows[-1][0] + GIO_MS)) / GIO_MS), 1)
    if kq['cu_gio'] > gio_cu:
        kq['muc'] = 'loi'
        kq['chi_tiet'].insert(0, 'dữ liệu cũ %.1f giờ (nến cuối %s)' % (kq['cu_gio'], _gio(rows[-1][0])))
    elif kq['thieu'] or kq['lech_gio'] or kq['lap'] or kq['bat_thuong']:
        kq['muc'] = 'canh_bao'
    else:
        kq['muc'] = 'ok'
    return kq


def _gio(ms):
    return datetime.datetime.fromtimestamp(ms / 1000).strftime('%d/%m %H:%M')


def kiem(db_path=None, coins=None, cua_so_gio=CUA_SO_GIO, gio_cu=GIO_CU, bay_gio=None, goc=None):
    """Kiem toan bo; khong ghi gi vao DB. bay_gio: giay epoch (test)."""
    goc = goc or GOC
    db_path = db_path or os.path.join(goc, 'data', 'btc.sqlite')
    bay_gio = time.time() if bay_gio is None else bay_gio
    now_ms = int(bay_gio * 1000)
    t0 = time.time()
    out = dict(luc=datetime.datetime.fromtimestamp(bay_gio).isoformat(timespec='seconds'), cua_so_gio=cua_so_gio,
               gio_cu=gio_cu, coin={}, muc='ok', tom_tat='')
    if not os.path.isfile(db_path):
        out.update(muc='loi', tom_tat='Không có CSDL ' + db_path)
        return out
    c = _mo_ro(db_path)
    try:
        coins = coins or _ds_coin(goc) or [r[0] for r in c.execute("SELECT DISTINCT symbol FROM klines WHERE interval='1h'")]
        tu = now_ms - cua_so_gio * GIO_MS
        for s in coins:
            rows = c.execute("SELECT open_time, open, high, low, close, volume FROM klines "
                             "WHERE symbol=? AND interval='1h' AND open_time>=? ORDER BY open_time", (s, tu)).fetchall()
            if not rows:              # coin moi / ngung giao dich: phan biet "chua tung co" va "cu"
                cuoi = c.execute("SELECT MAX(open_time) FROM klines WHERE symbol=? AND interval='1h'", (s,)).fetchone()[0]
                kq = kiem_coin([], now_ms, gio_cu)
                if cuoi:
                    kq['cu_gio'] = round((now_ms - cuoi - GIO_MS) / GIO_MS, 1)
                    kq['chi_tiet'] = ['dữ liệu cũ %.0f giờ (nến cuối %s)' % (kq['cu_gio'], _gio(cuoi))]
                else:
                    kq['chi_tiet'] = ['chưa có nến 1 giờ nào']
            else:
                kq = kiem_coin(rows, now_ms, gio_cu)
            out['coin'][s] = kq
    finally:
        c.close()
    dem = {m: [s for s, k in out['coin'].items() if k['muc'] == m] for m in ('ok', 'canh_bao', 'loi')}
    btc = out['coin'].get('BTCUSDT', {})
    out['muc'] = 'loi' if btc.get('muc') == 'loi' or (dem['loi'] and len(dem['loi']) * 2 >= len(out['coin'])) else (
        'canh_bao' if dem['loi'] or dem['canh_bao'] else 'ok')
    out['dem'] = {m: len(v) for m, v in dem.items()}
    out['tom_tat'] = '%d coin: %d ổn, %d cảnh báo, %d lỗi%s%s' % (
        len(out['coin']), len(dem['ok']), len(dem['canh_bao']), len(dem['loi']),
        (' · lỗi: ' + ', '.join(dem['loi'][:8])) if dem['loi'] else '',
        (' · cảnh báo: ' + ', '.join(dem['canh_bao'][:8])) if dem['canh_bao'] else '')
    out['btc_cu_gio'] = btc.get('cu_gio')
    out['giay'] = round(time.time() - t0, 2)
    return out


def luu(kq, goc=None):
    """Ghi data\\kiem_du_lieu.json (de trang doc nhanh)."""
    goc = goc or GOC
    p = os.path.join(goc, 'data', 'kiem_du_lieu.json')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tam = p + '.tam'
    with open(tam, 'w', encoding='utf-8') as f:
        json.dump(kq, f, ensure_ascii=False, indent=1)
    os.replace(tam, p)
    return p


if __name__ == '__main__':
    a = sys.argv[1:]
    k = kiem(cua_so_gio=int(a[a.index('--gio') + 1]) if '--gio' in a else CUA_SO_GIO,
             gio_cu=float(a[a.index('--cu') + 1]) if '--cu' in a else GIO_CU)
    print(json.dumps({x: k[x] for x in ('luc', 'muc', 'tom_tat', 'giay')}, ensure_ascii=False))
    for s, v in k['coin'].items():
        if v['muc'] != 'ok':
            print(s, v['muc'], '; '.join(v['chi_tiet']))
