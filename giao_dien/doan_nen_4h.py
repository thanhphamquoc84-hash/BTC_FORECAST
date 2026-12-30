# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - NEN 4 GIO DANG CHAY SE DONG XANH HAY DO (30/12/2026)

Xac suat chi dua vao 3 thu: gia dang cach gia mo bao xa, bien do nen 15 phut gan day, con bao nhieu thoi gian.
  d = ln(gia / gia mo) / (bien do 15 phut * can(so nen 15 phut con lai));  logit P(xanh) = B*d + C*d^3
Do 30/12/2026 tren 5 coin (BTC ETH SOL BNB XRP), 3 nam, hoc 60% dau, cham 40% cuoi: noi 65 / 75 / 85 / 93% thi that 65 / 76 / 86 / 93%.
Them RSI, dong luong, EMA / MACD, khoi luong, mua chu dong, BTC (kiem dinh cuon tu 18/03/2025): ty le dung khong tang (+-0,3 diem).
Mau hinh nen chon rieng cho 20 coin: luc hoc hon moc 12,9 diem, sang giai doan cham -1,6 +-2,6 diem.
-> Cac yeu to do KHONG duoc keo xac suat; chi ghi lai va tu cham de theo doi.

Tu sua do tin cay: moi gio ghi xac suat sau 1 / 2 / 3 gio cua nen, cham khi nen dong; du SO_SUA lan thi khop lai do doc S
(logit moi = S * logit goc), keo ve 1 de khong chay theo may rui. Luu data/doan_nen_4h.sqlite.
Chay: python giao_dien\doan_nen_4h.py [MA] | --gio
"""
import json, math, os, sqlite3, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

import manh_hon_btc as M
import mau_hinh_nen as MH
import nhan_dinh_coin as N

DB = os.path.join(M.GOC, 'data', 'doan_nen_4h.sqlite')
B, C, KHOANG = 2.114, -0.0438, 0.81            # KHOANG: 70% lan, phan con lai nam trong +-0,81 do rong
P15, H4 = 900000, 4 * 3600000
COIN = ['%sUSDT' % x for x in 'BTC ETH SOL BNB XRP DOGE ADA LINK AVAX NEAR LTC ZEC DOT UNI AAVE HYPE SUI BCH TRX WLD'.split()]
SO_SUA, SD_S, TRONG = 200, 0.15, 0.25          # TRONG: cac coin chay cung nhau nen 1 lan ghi chi tinh 1/4 bang chung
YEU_TO = [('rsi15', 'RSI 15 phút'), ('rsi1h', 'RSI 1 giờ'), ('dl1h', 'Động lượng 1 giờ'), ('xh1h', 'Giá so với MA25 1 giờ'), ('mua', 'Mua/bán chủ động 1 giờ'),
          ('mau4h', 'Mẫu nến 4 giờ vừa đóng'), ('mau1h', 'Mẫu nến 1 giờ vừa đóng')]
CU = [(1, 65.1), (2, 74.1), (3, 83.6)]         # doan theo mau dang co: % dung tren du lieu cu
_DEM, _KHOA = {}, threading.Lock()


def _sig(x):
    return 1 / (1 + math.exp(-max(-30.0, min(30.0, x))))


def xac_suat(gia, mo, bien, con, s=1.0):
    """con: so nen 15 phut con lai (le duoc)."""
    rong = bien * math.sqrt(max(con, 0.02))
    d = max(-4.0, min(4.0, math.log(gia / mo) / rong)) if rong > 0 else 0.0
    return min(0.99, max(0.01, _sig(s * (B * d + C * d ** 3)))), rong


def bien_do(c, n=96):
    r = [math.log(b / a) ** 2 for a, b in zip(c, c[1:])]
    if len(r) < n:
        raise ValueError('Coin này chưa đủ lịch sử nến 15 phút')
    v = sum(r[:n]) / n
    for x in r[n:]:
        v += (x - v) / n
    return math.sqrt(v)


def rsi(c, n=14):
    a = b = 0.0
    for x, y in zip(c, c[1:]):
        a += (max(y - x, 0) - a) / n
        b += (max(x - y, 0) - b) / n
    return 100 * a / (a + b) if a + b else 50.0


def _huong(v, cao, thap):
    return 1 if v > cao else -1 if v < thap else 0


def _mau(nen):
    """Huong cua mau hinh tren nen DA DONG cuoi cung + ten cac mau."""
    ds = MH.mau_tai(nen, len(nen) - 1, MH._atr_ds(nen)) if len(nen) > 30 else []
    t = sum(MH.MAU[m][2] for m in ds)
    return _huong(t, 0, 0), ', '.join(MH.MAU[m][0] for m in ds) or 'không có mẫu'


def yeu_to(q, h, f):
    """q, h, f: nen 15 phut / 1 gio / 4 gio DA DONG -> {ma: [huong, gia tri hien thi]}."""
    cq, ch = [x['c'] for x in q], [x['c'] for x in h]
    r1, r2, dl, ma = rsi(cq), rsi(ch), (cq[-1] / cq[-5] - 1) * 100, sum(ch[-25:]) / len(ch[-25:])
    v = sum(x['v'] for x in q[-4:])
    mua = sum(x['mua'] for x in q[-4:]) / v * 100 if v else 50.0
    m4, m1 = _mau(f), _mau(h)
    return dict(rsi15=[_huong(r1, 55, 45), N.so(r1, 0)], rsi1h=[_huong(r2, 55, 45), N.so(r2, 0)], dl1h=[_huong(dl, 0, 0), N.pt(dl, 2)],
                xh1h=[_huong(ch[-1], ma, ma), 'trên' if ch[-1] > ma else 'dưới'], mua=[_huong(mua, 51, 49), 'mua ' + N.so(mua, 0) + '%'],
                mau4h=[m4[0], m4[1]], mau1h=[m1[0], m1[1]])


def tinh(sym, get=M._get, now=None, s=None):
    q, h, f = (N._nen(get, sym, k, n) for k, n in (('15m', 499), ('1h', 99), ('4h', 60)))
    now = now or int(time.time() * 1000)
    mo, gia = f[-1]['t'], q[-1]['c']
    if not mo <= now < mo + H4:
        raise RuntimeError('Nến 4 giờ vừa chuyển, thử lại sau vài giây')
    dong = lambda ds: [x for x in ds if x['dong'] < now]
    qd, con = dong(q), (mo + H4 - now) / P15
    s = he_so()['s'] if s is None else s
    bien = bien_do([x['c'] for x in qd])
    goc, rong = xac_suat(gia, f[-1]['o'], bien, con)
    p = xac_suat(gia, f[-1]['o'], bien, con, s)[0]
    return dict(sym=sym, ten=N._goc(sym), luc=now, mo=mo, gia_mo=f[-1]['o'], gia=gia, doi=(gia / f[-1]['o'] - 1) * 100, con_phut=round(con * 15), p_goc=goc, p=p,
                tu=gia * math.exp(-KHOANG * rong), den=gia * math.exp(KHOANG * rong), yeu_to=yeu_to(qd, dong(h), dong(f)))


# ------------------------------------------------------------------ ghi va tu cham
def _mo_db():
    c = sqlite3.connect(DB, timeout=30)
    c.execute('CREATE TABLE IF NOT EXISTS doan(sym TEXT, mo INTEGER, moc INTEGER, luc INTEGER, gia_mo REAL, gia REAL, p_goc REAL, p REAL, yeu_to TEXT, dong REAL, '
              'PRIMARY KEY(sym, mo, moc)) WITHOUT ROWID')
    return c


def moc_gio(now, mo):
    """Sau 1 / 2 / 3 gio (som toi da 10 phut, tre toi da 40 phut); ngoai ra -> 0 = khong ghi."""
    g, du = divmod((now - mo) / 60000 + 10, 60)
    return int(g) if 1 <= g <= 3 and du <= 50 else 0


def ghi(r):
    m = moc_gio(r['luc'], r['mo'])
    if not m:
        return False
    c = _mo_db()
    try:
        with c:
            return c.execute('INSERT OR IGNORE INTO doan VALUES(?,?,?,?,?,?,?,?,?,NULL)', (r['sym'], r['mo'], m, r['luc'], r['gia_mo'], r['gia'], r['p_goc'], r['p'],
                             json.dumps({k: v[0] for k, v in r['yeu_to'].items()}))).rowcount > 0
    finally:
        c.close()


def cham(get=M._get, now=None):
    """Dien gia dong cho cac nen da dong; loi 1 coin khong lam hong coin khac."""
    now = now or int(time.time() * 1000)
    c = _mo_db()
    try:
        n = 0
        cho = {}
        for s, mo in c.execute('SELECT DISTINCT sym, mo FROM doan WHERE dong IS NULL AND mo <= ?', (now - H4,)):
            cho.setdefault(s, []).append(mo)
        for s, ds in cho.items():
            try:
                k = {x['t']: x['c'] for x in N._nen(get, s, '4h&startTime=%d' % min(ds), 500) if x['dong'] < now}
            except Exception:       # noqa: BLE001 - coin huy niem yet / mat mang: de lan sau
                continue
            with c:
                n += sum(c.execute('UPDATE doan SET dong=? WHERE sym=? AND mo=?', (k[mo], s, mo)).rowcount for mo in ds if mo in k)
        return n
    finally:
        c.close()


def _xong():
    if not os.path.isfile(DB):
        return []
    c = _mo_db()
    try:
        return [dict(moc=m, x=gm, gia=g, p_goc=a, p=b, yt=json.loads(y), dong=d) for m, gm, g, a, b, y, d in
                c.execute('SELECT moc, gia_mo, gia, p_goc, p, yeu_to, dong FROM doan WHERE dong IS NOT NULL')]
    finally:
        c.close()


def he_so(ds=None):
    """Do doc S khop tren ket qua that, keo ve 1. Chua du SO_SUA lan -> 1."""
    ds = _xong() if ds is None else ds
    if len(ds) < SO_SUA:
        return dict(s=1.0, n=len(ds), can=SO_SUA)
    v = [(math.log(r['p_goc'] / (1 - r['p_goc'])), 1.0 if r['dong'] > r['x'] else 0.0) for r in ds]
    s = 1.0
    for _ in range(30):
        g, h = (1 - s) / SD_S ** 2, 1 / SD_S ** 2
        for x, y in v:
            p = _sig(s * x)
            g += TRONG * x * (y - p)
            h += TRONG * x * x * p * (1 - p)
        s = min(2.0, max(0.3, s + g / h))
    return dict(s=round(s, 3), n=len(ds), can=SO_SUA)


def thanh_tich(ds=None):
    ds = _xong() if ds is None else ds
    bac = []
    for a, b in ((.5, .6), (.6, .7), (.7, .8), (.8, .9), (.9, 1.01)):
        v = [r for r in ds if a <= max(r['p'], 1 - r['p']) < b]
        if v:
            bac.append(dict(tu=round(a * 100), den=min(100, round(b * 100)), n=len(v), noi=sum(max(r['p'], 1 - r['p']) for r in v) / len(v) * 100,
                            that=sum((r['p'] > .5) == (r['dong'] > r['x']) for r in v) / len(v) * 100))
    yt = {}
    for ma, _ in YEU_TO:                          # yeu to dung = phan CON LAI cua nen di dung huong no nghieng
        v = [r['yt'][ma] * (r['dong'] - r['gia']) for r in ds if r['yt'].get(ma) and r['dong'] != r['gia']]
        yt[ma] = dict(n=len(v), dung=sum(x > 0 for x in v) / len(v) * 100 if v else None)
    return dict(n=len(ds), dung=sum((r['p'] > .5) == (r['dong'] > r['x']) for r in ds) / len(ds) * 100 if ds else None, bac=bac, yeu_to=yt)


def xem(coin, get=M._get):
    """Cho trang web: so lieu giu 20 giay."""
    import nen_cap_btc as NC
    sym = NC.tim_ma(coin, get)
    r = _DEM.get(sym)
    if not r or time.time() - r[0] > 20:
        ds = _xong()
        hs = he_so(ds)
        r = (time.time(), dict(tinh(sym, get, s=hs['s']), sua=hs, tt=thanh_tich(ds), ten_yt=YEU_TO, cu=CU))
        if len(_DEM) > 200:
            _DEM.clear()
        _DEM[sym] = r
    return r[1]


def moi_gio(get=M._get, now=None):
    """Lich moi gio: cham nen da dong, ghi xac suat cho 20 coin + coin co trong nhat ky nhan dinh."""
    with _KHOA:
        n = cham(get, now)
        t = now or int(time.time() * 1000)
        if not moc_gio(t, t // H4 * H4):
            return dict(cham=n, ghi=0, loi=[])
        ds = list(dict.fromkeys(COIN + [x['sym'] for x in N.nhat_ky()['ds']]))[:40]
        co, s, loi = N.ds_ma(get), he_so()['s'], []

        def mot(x):
            try:
                return ghi(tinh(x, get, now, s))
            except Exception as e:      # noqa: BLE001
                loi.append('%s: %s' % (x, e))
        with ThreadPoolExecutor(4) as ex:
            g = sum(bool(x) for x in ex.map(mot, [x for x in ds if x in co]))
        return dict(cham=n, ghi=g, loi=loi)


if __name__ == '__main__':
    print(json.dumps(moi_gio() if '--gio' in sys.argv else xem((sys.argv[1:] or ['BTC'])[0]), ensure_ascii=False, indent=1))
