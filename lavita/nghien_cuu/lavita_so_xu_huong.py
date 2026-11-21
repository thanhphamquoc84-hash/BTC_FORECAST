# -*- coding: utf-8 -*-
"""LAVITA H1 (22/11/2026) - SO 7 CACH TINH XU HUONG tren cung du lieu (nen 1 gio trong data\\btc.sqlite, CHI DOC, khong goi mang).

  .venv\\Scripts\\python.exe lavita_so_xu_huong.py                       # top 50 + coin theo doi -> thong_ke\\so_xu_huong.json
  .venv\\Scripts\\python.exe lavita_so_xu_huong.py --coin BTCUSDT,ETHUSDT --db <duong dan btc.sqlite>

Cach tinh (moi cach cho -1 GIAM / 0 KHONG RO / +1 TANG o MOI nen DA DONG, khong nhin truoc):
  hien_tai  3 tieu chi cua phan mem (btcf.trend.analyze): cau truc dinh-day + MA50 + dong luong, tong >= +2 / <= -2
  cau_truc  chi tieu chi 1 (dinh-day)
  ma50      gia so voi MA50 + do doc MA50 (tieu chi 2 dung rieng)
  dong_luong  loi nhuan 25 nen ngoai vung nhieu 0,25 sigma (tieu chi 3 dung rieng)
  ma20_50   MA20 tren / duoi MA50 (giao cat duong trung binh)
  adx       ADX(14) > 25 va +DI > -DI -> TANG; ADX > 25 va -DI > +DI -> GIAM; con lai KHONG RO
  donchian  dong tren dinh 20 nen truoc -> TANG, giu den khi dong duoi day 20 nen truoc -> GIAM (kenh Donchian)

Hai cau hoi, do tren phan KIEM (tu NAM_KIEM, phan truoc do chi de xem co cung chieu khong):
  1. DU BAO: sau TANG gia co di tot hon sau GIAM khong?  diem = trang thai x (loi N nen toi - loi trung binh cua coin do).
     Mau khong chong lan (moi N nen 1 mau). Gop moi coin theo THANG roi tinh t (coin di cung nhau nen khong dem tung mau).
     DAT khi: t >= 2 o phan kiem, phan hoc cung duong, >= 60% coin duong.
  2. MO TA: neu chi GIU khi trang thai TANG (con lai dung ngoai), tru phi PHI moi lan vao/ra, thi so voi GIU SUOT ra sao
     (loi moi nam, muc sut lon nhat), va trang thai doi bao nhieu lan moi nam (doi nhieu = nhieu).
Tham khao, khong phai khuyen nghi dau tu.
"""
import argparse
import json
import math
import os
import sqlite3
import sys
import time
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GOC))

PHI = 0.001                    # phi moi lan vao hoac ra (0,2% mot vong)
NAM_KIEM = 2024
KHUNG = ('1h', '4h', '8h', '1d', '1w')     # khung thang qua it nen de so
CACH = [('hien_tai', '3 tiêu chí (đang dùng)'), ('cau_truc', 'Chỉ cấu trúc đỉnh–đáy'), ('ma50', 'Chỉ đường trung bình 50'),
        ('dong_luong', 'Chỉ động lượng 25 nến'), ('ma20_50', 'MA20 cắt MA50'), ('adx', 'ADX + DI (14)'), ('donchian', 'Kênh Donchian 20 nến')]
TEN_CACH = dict(CACH)
MIN_NEN = 400


# ------------------------------------------------------------------ cac cach tinh
def _tb(x, n):
    import numpy as np
    c = np.cumsum(np.r_[0.0, x])
    ra = np.full(len(x), np.nan)
    ra[n - 1:] = (c[n:] - c[:-n]) / n
    return ra


def _wilder(x, n):
    import numpy as np
    ra = np.empty(len(x))
    a = 1.0 / n
    s = x[0]
    for i, v in enumerate(x):
        s = s + a * (v - s)
        ra[i] = s
    return ra


def ma50(c, n=50):
    import numpy as np
    ma = _tb(c, n)
    k = max(3, n // 10)
    doc = ma - np.r_[np.full(k, np.nan), ma[:-k]]
    return np.where((c > ma) & (doc > 0), 1, np.where((c < ma) & (doc < 0), -1, 0)).astype(int)


def ma20_50(c):
    import numpy as np
    a, b = _tb(c, 20), _tb(c, 50)
    return np.where(np.isnan(b), 0, np.where(a > b, 1, -1)).astype(int)


def adx(h, l, c, n=14, nguong=25.0):
    import numpy as np
    len_ = h[1:] - h[:-1]
    xuong = l[:-1] - l[1:]
    pdm = np.r_[0.0, np.where((len_ > xuong) & (len_ > 0), len_, 0.0)]
    mdm = np.r_[0.0, np.where((xuong > len_) & (xuong > 0), xuong, 0.0)]
    tr = np.r_[h[0] - l[0], np.maximum(h[1:] - l[1:], np.maximum(abs(h[1:] - c[:-1]), abs(l[1:] - c[:-1])))]
    atr = _wilder(tr, n)
    with np.errstate(divide='ignore', invalid='ignore'):
        pdi = 100 * _wilder(pdm, n) / atr
        mdi = 100 * _wilder(mdm, n) / atr
        dx = np.nan_to_num(100 * abs(pdi - mdi) / (pdi + mdi))
    a = _wilder(dx, n)
    ra = np.where((a > nguong) & (pdi > mdi), 1, np.where((a > nguong) & (mdi > pdi), -1, 0)).astype(int)
    ra[:3 * n] = 0                                           # doan khoi dong
    return ra


def donchian(h, l, c, n=20):
    import numpy as np
    ra = np.zeros(len(c), int)
    s = 0
    for i in range(n, len(c)):
        if c[i] > h[i - n:i].max():
            s = 1
        elif c[i] < l[i - n:i].min():
            s = -1
        ra[i] = s
    return ra


def trang_thai(kl, tf):
    """-> (nen cua khung: DataFrame co close, moc = gio DONG nen; dict cach -> mang -1/0/+1)."""
    from btcf import trend
    a = trend.analyze(kl, tf)
    if a.empty:
        return None, {}
    h, l, c = a['high'].values, a['low'].values, a['close'].values
    return a, dict(hien_tai=a['state'].values.astype(int), cau_truc=a['s_struct'].values.astype(int), ma50=ma50(c, tf.ma),
                   dong_luong=a['s_mom'].values.astype(int), ma20_50=ma20_50(c), adx=adx(h, l, c), donchian=donchian(h, l, c))


# ------------------------------------------------------------------ do
def do_du_bao(c, s, N, kiem):
    """Mau khong chong lan. -> dict(hoc=..., kiem=...) moi cai: n, n_tang, n_giam, sau_tang, sau_giam, nen, diem (list (vi tri, diem))."""
    import numpy as np
    ix = np.arange(0, len(c) - N, N)
    ra = {}
    for ten, chon in (('hoc', ~kiem[ix]), ('kiem', kiem[ix])):
        i = ix[chon]
        if len(i) < 20:
            ra[ten] = None
            continue
        f = np.log(c[i + N] / c[i])
        st = s[i]
        nen = float(f.mean())
        ra[ten] = dict(n=int(len(i)), n_tang=int((st == 1).sum()), n_giam=int((st == -1).sum()), nen=nen,
                       sau_tang=float(f[st == 1].mean()) if (st == 1).any() else None, sau_giam=float(f[st == -1].mean()) if (st == -1).any() else None,
                       tl_tang=float((f[st == 1] > 0).mean()) if (st == 1).any() else None, tl_giam=float((f[st == -1] > 0).mean()) if (st == -1).any() else None,
                       tl_nen=float((f > 0).mean()), vt=i, diem=st * (f - nen))
    return ra


def do_mo_ta(c, s, kiem, nen_nam):
    """Chi giu khi trang thai TANG (vao/ra o gia dong nen co tin hieu, tinh loi tu nen SAU). -> loi/nam, sut lon nhat, so lan doi/nam."""
    import numpy as np
    i0 = int(np.argmax(kiem)) if kiem.any() else len(c)
    if len(c) - i0 < 60:
        return None
    cc, ss = c[i0:], s[i0:]
    r = np.diff(np.log(cc))
    giu = (ss[:-1] == 1).astype(float)
    doi_vt = np.abs(np.diff(np.r_[0.0, giu]))
    loi = giu * r - doi_vt * PHI
    nam = len(r) / nen_nam

    def sut(x):
        t = np.cumsum(x)
        return float((np.maximum.accumulate(np.r_[0.0, t])[1:] - t).max())
    return dict(nam=nam, theo=float(loi.sum() / nam), suot=float(r.sum() / nam), sut_theo=sut(loi), sut_suot=sut(r),
                doi=float((np.diff(ss) != 0).sum() / nam), o_tang=float((ss == 1).mean()), o_giam=float((ss == -1).mean()))


def cham_coin(kl, khung=KHUNG):
    """kl: DataFrame nen 1h (moc = gio mo nen). -> {khung: {cach: dict(db1, dbe, mt)}}"""
    import numpy as np
    from btcf import trend
    ra = {}
    for key in khung:
        tf = trend.FRAME_BY_KEY[key]
        a, st = trang_thai(kl, tf)
        if a is None:
            continue
        a = a.iloc[tf.ma:]
        if len(a) < MIN_NEN and key != '1w' or len(a) < 60:
            continue
        c = a['close'].values
        kiem = np.asarray(a.index.year >= NAM_KIEM)
        thang = np.asarray(a.index.year * 12 + a.index.month)
        nen_nam = 24 * 365.25 / tf.bar_h
        o = {}
        for ma, _ in CACH:
            s = st[ma][tf.ma:]
            x = dict(mt=do_mo_ta(c, s, kiem, nen_nam))
            for nk, N in (('db1', 1), ('dbe', tf.eval_bars)):
                d = do_du_bao(c, s, N, kiem)
                for ph in ('hoc', 'kiem'):
                    if d[ph]:
                        d[ph]['thang'] = thang[d[ph].pop('vt')]
                x[nk] = d
            o[ma] = x
        ra[key] = o
    return ra


def _t(x):
    import numpy as np
    x = np.asarray(x, float)
    if len(x) < 6 or x.std(ddof=1) == 0:
        return None
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x))))


def tong_hop(coin_kq, khung=KHUNG):
    """Gop moi coin. -> {khung: {cach: {...}}}"""
    import numpy as np
    ra = {}
    for key in khung:
        o = {}
        for ma, _ in CACH:
            x = dict(so_coin=0)
            for nk in ('db1', 'dbe'):
                y = {}
                for ph in ('hoc', 'kiem'):
                    theo_thang, coin_duong, so, st, sg, n_t, n_g = {}, 0, 0, [], [], 0, 0
                    for kq in coin_kq.values():
                        d = ((kq.get(key) or {}).get(ma) or {}).get(nk, {}).get(ph)
                        if not d:
                            continue
                        so += 1
                        coin_duong += float(np.sum(d['diem'])) > 0
                        n_t += d['n_tang']
                        n_g += d['n_giam']
                        if d['sau_tang'] is not None:
                            st.append(d['sau_tang'] - d['nen'])
                        if d['sau_giam'] is not None:
                            sg.append(d['sau_giam'] - d['nen'])
                        for th, v in zip(d['thang'], d['diem']):
                            theo_thang.setdefault(int(th), []).append(float(v))
                    tb = [float(np.mean(v)) for _, v in sorted(theo_thang.items())]
                    y[ph] = dict(so_coin=so, coin_duong=(coin_duong / so if so else None), so_thang=len(tb), diem=(float(np.mean(tb)) if tb else None), t=_t(tb),
                                 sau_tang=(float(np.median(st)) if st else None), sau_giam=(float(np.median(sg)) if sg else None), n_tang=n_t, n_giam=n_g)
                k, h = y['kiem'], y['hoc']
                y['dat'] = bool(k['t'] is not None and k['t'] >= 2 and (h['diem'] or 0) > 0 and (k['coin_duong'] or 0) >= 0.6)
                y['nguoc'] = bool(k['t'] is not None and k['t'] <= -2 and (h['diem'] or 0) < 0)
                x[nk] = y
            mt = [((kq.get(key) or {}).get(ma) or {}).get('mt') for kq in coin_kq.values()]
            mt = [m for m in mt if m]
            x['so_coin'] = len(mt)
            if mt:
                x['mt'] = dict(theo=float(np.median([m['theo'] for m in mt])), suot=float(np.median([m['suot'] for m in mt])),
                               hon=float(np.mean([m['theo'] > m['suot'] for m in mt])),
                               sut_theo=float(np.median([m['sut_theo'] for m in mt])), sut_suot=float(np.median([m['sut_suot'] for m in mt])),
                               doi=float(np.median([m['doi'] for m in mt])), o_tang=float(np.median([m['o_tang'] for m in mt])), o_giam=float(np.median([m['o_giam'] for m in mt])))
            o[ma] = x
        ra[key] = o
    return ra


# ------------------------------------------------------------------ chay
def doc_nen(db_path, sym):
    import pandas as pd
    c = sqlite3.connect('file:%s?mode=ro' % str(db_path).replace(chr(92), '/'), uri=True, timeout=60)
    try:
        d = pd.read_sql_query("SELECT open_time, open, high, low, close, volume FROM klines WHERE symbol=? AND interval='1h' ORDER BY open_time", c, params=(sym,))
    finally:
        c.close()
    d.index = pd.to_datetime(d.pop('open_time'), unit='ms')
    return d


def ds_coin(goc):
    try:
        uni = [c['symbol'] for c in json.loads((Path(goc) / 'data' / 'universe.json').read_text(encoding='utf-8')).get('coins', [])]
    except (OSError, ValueError):
        uni = []
    return ['BTCUSDT'] + [s for s in uni if s != 'BTCUSDT']


def _pt(x, so=2):
    return '–' if x is None else ('%+.' + str(so) + 'f%%') % (x * 100)


def in_bang(th, so_coin):
    from btcf import trend
    for key, o in th.items():
        tf = trend.FRAME_BY_KEY[key]
        print('\n=== KHUNG %s (%d coin) - du bao %d nen toi | mo ta: phan kiem tu %d' % (tf.name, so_coin, tf.eval_bars, NAM_KIEM))
        print('%-26s | %8s %6s %5s %5s | %8s %6s | %8s %8s %5s | %7s %7s | %6s' % (
            'cach', 'diem/lan', 't', 'coin+', 'KQ', '1nen:diem', 't', 'theo/nam', 'suot/nam', 'hon', 'sut theo', 'sut suot', 'doi/nam'))
        for ma, ten in CACH:
            x = o[ma]
            e, k1, m = x['dbe'], x['db1'], x.get('mt') or {}
            print('%-26s | %8s %6s %5s %5s | %8s %6s | %8s %8s %5s | %7s %7s | %6s' % (
                ma, _pt(e['kiem']['diem'], 3), '–' if e['kiem']['t'] is None else '%+.1f' % e['kiem']['t'],
                '–' if e['kiem']['coin_duong'] is None else '%.0f%%' % (e['kiem']['coin_duong'] * 100), 'DAT' if e['dat'] else 'NGUOC' if e['nguoc'] else '-',
                _pt(k1['kiem']['diem'], 3), '–' if k1['kiem']['t'] is None else '%+.1f' % k1['kiem']['t'],
                _pt(m.get('theo'), 0), _pt(m.get('suot'), 0), '–' if m.get('hon') is None else '%.0f%%' % (m['hon'] * 100),
                _pt(m.get('sut_theo'), 0), _pt(m.get('sut_suot'), 0), '–' if m.get('doi') is None else '%.0f' % m['doi']))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--db')
    ap.add_argument('--coin')
    ap.add_argument('--khung')
    ap.add_argument('--ra')
    a = ap.parse_args(argv)
    db = a.db or str(GOC / 'data' / 'btc.sqlite')
    goc_dl = Path(db).resolve().parents[1]
    coins = a.coin.split(',') if a.coin else ds_coin(goc_dl)
    khung = tuple(a.khung.split(',')) if a.khung else KHUNG
    kq = {}
    for s in coins:
        t0 = time.time()
        kl = doc_nen(db, s)
        if len(kl) < 24 * 400:
            print('   %s: thieu du lieu, bo qua' % s, flush=True)
            continue
        kq[s] = cham_coin(kl, khung)
        print('   %s: %d nen 1h, %.0f giay' % (s, len(kl), time.time() - t0), flush=True)
    th = tong_hop(kq, khung)
    in_bang(th, len(kq))
    ra = Path(a.ra or GOC / 'thong_ke' / 'so_xu_huong.json')
    ra.parent.mkdir(parents=True, exist_ok=True)
    obj = dict(tao_luc=int(time.time() * 1000), nam_kiem=NAM_KIEM, phi=PHI, so_coin=len(kq), coin=sorted(kq), cach=[dict(ma=m, ten=t) for m, t in CACH], khung=th,
               ghi_chu='diem = trang thai x (loi N nen toi - loi trung binh cua coin); t tinh theo thang; mo ta = chi giu khi TANG, da tru phi. Tham khao, khong phai khuyen nghi dau tu.')
    ra.write_text(json.dumps(obj, ensure_ascii=False, indent=1, default=lambda o: None), encoding='utf-8')
    print('\nDa ghi', ra)
    return 0


if __name__ == '__main__':
    sys.exit(main())
