# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - NEN COIN/BTC (30/12/2026): gia coin chia gia BTC, dung tu nen nho hon cua Binance Futures.

Gia mo / dong la ti so tai cung thoi diem. Rau nen (cao / thap) chi la GAN DUNG: lay theo gia mo / dong cac nen nho,
vi dinh cua coin va dinh cua BTC khong roi vao cung luc. Do 30/12/2026 voi cap that ETHBTC, SOLBTC, NEARBTC tren
Binance Spot: gia dong lech thuong gap 0,01 - 0,1%; rau nen ngay lech 0,2 - 0,7%, nen tuan toi 1,9%.
"""
import math, threading, time
from concurrent.futures import ThreadPoolExecutor

import manh_hon_btc as M
import nhan_dinh_coin as N

G = 3600000
# khung: do dai, nen nho dung de ghep, so nen nho (<= 1500), lech goc (tuan bat dau thu Hai, moc 1970 la thu Nam)
KHUNG = {'1h': (G, '5m', 1260, 0), '4h': (4 * G, '30m', 840, 0), '12h': (12 * G, '1h', 1260, 0),
         '1d': (24 * G, '2h', 1260, 0), '1w': (168 * G, '12h', 1470, 96 * G)}
HIEN, MA, GIU = 80, 25, 50          # so nen ve, trung binh dong, giay giu bo nho dem
_DEM, _MA, _KHOA = {}, dict(luc=0, ds=set()), threading.Lock()


def _tho(sym, k, get):
    _, nho, n, _ = KHUNG[k]
    return {int(r[0]): [float(x) for x in r[1:5]] for r in get('/fapi/v1/klines?symbol=%s&interval=%s&limit=%d' % (sym, nho, n))}


def ghep(ds, dai, lech):
    """[(t, mo, cao, thap, dong)] nen nho (cu -> moi) -> nen lon. Bo nen dau vi co the thieu phan dau."""
    ra = {}
    for t, o, h, l, c in ds:
        x = ra.setdefault((t - lech) // dai * dai + lech, [o, h, l, c])
        x[1], x[2], x[3] = max(x[1], h), min(x[2], l), c
    return sorted(ra.items())[1:]


def _xuat(ds):
    c = [x[1][3] for x in ds]
    tron = lambda v: float('%.7g' % v)
    return [[t] + [tron(v) for v in x] + [tron(math.fsum(c[i - MA + 1:i + 1]) / MA) if i >= MA - 1 else None] for i, (t, x) in enumerate(ds)][-HIEN:]


def dung(A, B, k):
    """A, B: {t: [mo, cao, thap, dong]} cua coin va BTC -> nen coin/USDT va coin/BTC (chi lay thoi diem ca hai cung co)."""
    dai, _, _, lech = KHUNG[k]
    ti = []
    for t in sorted(set(A) & set(B)):
        o, c = A[t][0] / B[t][0], A[t][3] / B[t][3]
        ti.append((t, o, max(o, c), min(o, c), c))
    return _xuat(ghep(ti, dai, lech)), _xuat(ghep([(t, *A[t]) for t in sorted(A)], dai, lech))


def tim_ma(coin, get=M._get):
    with _KHOA:
        if time.time() - _MA['luc'] > 3600:
            _MA.update(ds=N.ds_ma(get), luc=time.time())
    return N.chuan_ma(coin, _MA['ds'])


def lay(coin, k, get=M._get):
    if k not in KHUNG:
        raise ValueError('Khung giờ không hợp lệ')
    sym = tim_ma(coin, get)
    r = _DEM.get((sym, k))
    if r and time.time() * 1000 - r['luc'] < GIU * 1000:
        return r
    la_btc = sym == M.BTC
    with ThreadPoolExecutor(2) as ex:
        b = ex.submit(_tho, M.BTC, k, get)
        a = b if la_btc else ex.submit(_tho, sym, k, get)
        A, B = a.result(), b.result()
    cap, usdt = dung(A, B, k)
    r = dict(sym=sym, ten=sym[:-4], khung=k, luc=int(time.time() * 1000), btc=None if la_btc else cap, usdt=usdt)
    if len(_DEM) > 200:
        _DEM.clear()
    _DEM[sym, k] = r
    return r
