# -*- coding: utf-8 -*-
"""LAVITA D7 (21/11/2026) - tai nen 15 phut / 5 phut tu kho CONG KHAI data.binance.vision (file thang, giao ngay) vao FILE RIENG
data\\nen_ngan.sqlite (khong dung CSDL dang chay). Chi doc du lieu thi truong, khong tai khoan, khong dat lenh.
Chay lai duoc: file da tai xong ghi vao bang `da_tai` nen lan sau bo qua. Thang dang chay chua co file thang -> du lieu den het thang truoc.
L2: tu chay moi Chu nhat 05 gio (lavita_cap_nhat, truoc khi do lai kho nghien cuu); thang vua xong ma kho chua dang file -> khong danh dau, tuan sau thu lai.
Dung: python lavita_tai_nen_ngan.py --goc E:\\THANH\\BTC_FORECAST [--khung 15m 5m] [--coin BTCUSDT ...]
"""
import io
import json
import os
import sqlite3
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # goc repo (file nay nam trong lavita\<nhom>\)
URL = 'https://data.binance.vision/data/spot/monthly/klines/{s}/{k}/{s}-{k}-{y}-{m:02d}.zip'
KHUNG = ('15m', '5m')


def cac_thang(tu_ms, den_ms):
    """Cac (nam, thang) tu thang chua tu_ms den thang TRUOC thang chua den_ms (thang chua xong khong co file thang)."""
    a, b = time.gmtime(tu_ms / 1000), time.gmtime(den_ms / 1000)
    y, m, ra = a.tm_year, a.tm_mon, []
    while (y, m) < (b.tm_year, b.tm_mon):
        ra.append((y, m))
        y, m = (y, m + 1) if m < 12 else (y + 1, 1)
    return ra


def doc_zip(raw):
    """Noi dung zip -> danh sach (open_time_ms, open, high, low, close, volume). Tu 2025 kho ghi micro giay -> doi ve mili giay."""
    ra = []
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        with z.open(z.namelist()[0]) as f:
            for dong in io.TextIOWrapper(f, encoding='utf-8'):
                p = dong.split(',')
                if len(p) < 6 or not p[0].strip().isdigit():
                    continue                                   # dong tieu de / dong trong
                t = int(p[0])
                if t > 10 ** 14:
                    t //= 1000
                ra.append((t, float(p[1]), float(p[2]), float(p[3]), float(p[4]), float(p[5])))
    return ra


def _tai(viec, thu=3):
    s, k, y, m = viec
    url = URL.format(s=urllib.parse.quote(s), k=k, y=y, m=m)                         # ten coin co ky tu ngoai ASCII (vd 币安人生USDT)
    for lan in range(thu):
        try:
            rq = urllib.request.Request(url, headers={'User-Agent': 'python-urllib'})
            with urllib.request.urlopen(rq, timeout=60) as r:
                return viec, doc_zip(r.read()), None
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return viec, [], None                          # thang do chua niem yet
            loi = 'HTTP %d' % e.code
        except Exception as e:
            loi = type(e).__name__
        time.sleep(2 + 3 * lan)
    return viec, None, loi


def mo(p):
    c = sqlite3.connect(p)
    c.execute('CREATE TABLE IF NOT EXISTS klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, '
              'volume REAL, PRIMARY KEY (symbol, interval, open_time)) WITHOUT ROWID')
    c.execute('CREATE TABLE IF NOT EXISTS da_tai (symbol TEXT, interval TEXT, nam INTEGER, thang INTEGER, so_dong INTEGER, '
              'PRIMARY KEY (symbol, interval, nam, thang))')
    return c


def chay(goc, coins=None, khung=KHUNG, in_ra=print, luong=4):
    goc_db = os.path.join(goc, 'data', 'btc.sqlite')
    if not coins:
        with open(os.path.join(goc, 'data', 'universe.json'), encoding='utf-8') as f:
            coins = [c['symbol'] for c in json.load(f)['coins']]
    g = sqlite3.connect('file:%s?mode=ro' % goc_db.replace('\\', '/'), uri=True)
    dau = dict(g.execute("SELECT symbol, MIN(open_time) FROM klines WHERE interval='1h' GROUP BY symbol"))
    g.close()
    c = mo(os.path.join(goc, 'data', 'nen_ngan.sqlite'))
    xong = set(c.execute('SELECT symbol, interval, nam, thang FROM da_tai'))
    bay_gio = int(time.time() * 1000)
    viec = [(s, k, y, m) for k in khung for s in coins if s in dau for (y, m) in cac_thang(dau[s], bay_gio) if (s, k, y, m) not in xong]
    moi = set(cac_thang(bay_gio - 62 * 86400000, bay_gio))                         # 1-2 thang gan nhat: kho co the chua dang file thang
    in_ra('Can tai %d file (da co %d)' % (len(viec), len(xong)))
    loi = dong = 0
    with ThreadPoolExecutor(luong) as ex:
        for i, (v, ds, l) in enumerate(ex.map(_tai, viec), 1):
            if ds is None:
                loi += 1
                in_ra('LOI %s %s %d-%02d: %s' % (v + (l,)))
                continue
            if ds:
                c.executemany('INSERT OR REPLACE INTO klines VALUES (?,?,?,?,?,?,?,?)', [(v[0], v[1]) + d for d in ds])
            elif (v[2], v[3]) in moi:
                continue                                       # thang moi chua co file (404) -> KHONG danh dau da tai, lan sau thu lai
            c.execute('INSERT OR REPLACE INTO da_tai VALUES (?,?,?,?,?)', v + (len(ds),))
            dong += len(ds)
            if i % 20 == 0:
                c.commit()
            if i % 200 == 0:
                in_ra('%d/%d file, %d dong, %d loi' % (i, len(viec), dong, loi))
    c.commit()
    c.close()
    in_ra('XONG: %d file, %d dong moi, %d loi' % (len(viec), dong, loi))
    return dict(file=len(viec), dong=dong, loi=loi)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description='Tai nen 15m / 5m tu data.binance.vision vao data\\nen_ngan.sqlite')
    ap.add_argument('--goc', default=GOC)
    ap.add_argument('--khung', nargs='*', default=list(KHUNG))
    ap.add_argument('--coin', nargs='*')
    a = ap.parse_args(argv)
    return 1 if chay(a.goc, a.coin, tuple(a.khung), in_ra=lambda s: print(s, flush=True))['loi'] else 0


if __name__ == '__main__':
    sys.exit(main())
