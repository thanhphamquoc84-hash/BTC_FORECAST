# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - DEM NEN NGAY / TUAN / THANG CUA BTC VA KIEM DINH QUY LUAT (29/12/2026)

Nguon: nen BTCUSDT giao ngay Binance tu 08/2017 (API cong khai), CHI nen da dong. Ngay mo nen theo UTC = 07:00 gio VN.
dem_nen(x): so nen xanh / do, TB, lon nhat, chuoi dai nhat, chuoi hien tai, theo nam.
quy_luat(D): kiem nhieu gia thuyet "nen sau xanh bao nhieu %" (mau nen truoc, chuoi, nen lon, thu, thang, MA dai...).
  p: kiem dinh 2 ty le (nhom so voi phan con lai); q: hieu chinh Benjamini-Hochberg vi thu nhieu gia thuyet.
  'dat' = q < 0,05 VA hai nua giai doan cung chieu; 'theo_doi' = p < 0,05 nhung chua dat; con lai = khong thay quy luat.
Dung chung boi thong_ke_dong_pha.py. Mo ta qua khu, khong khuyen nghi.
"""
import json, math, time, urllib.request

import numpy as np
import pandas as pd

URL = 'https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=%s&startTime=%d&limit=1000'
KHUNG = [('1d', 'ngày'), ('1w', 'tuần'), ('1M', 'tháng')]
THU = ['Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7', 'Chủ nhật']


def _get(u):
    loi = None
    for _ in range(3):
        try:
            with urllib.request.urlopen(u, timeout=30) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception as e:      # noqa: BLE001
            loi = e
            time.sleep(2)
    raise RuntimeError('Binance spot: %s' % loi)


def thanh_khung(ds, luc_ms):
    """Mang nen Binance -> DataFrame o h l c, r (%% dong / mo), xanh, bien (%%); bo nen chua dong."""
    x = pd.DataFrame([r[:7] for r in ds if r[6] < luc_ms], columns=['t', 'o', 'h', 'l', 'c', 'v', 'e']).astype(float)
    x.index = pd.to_datetime(x.pop('t'), unit='ms')
    x['r'] = (x['c'] / x['o'] - 1) * 100
    x['xanh'] = x['r'] > 0
    x['bien'] = (x['h'] / x['l'] - 1) * 100
    return x


def lay_nen(get=_get):
    luc = time.time() * 1000
    ra = {}
    for iv, _ in KHUNG:
        ds, tu = [], 0
        while True:
            d = get(URL % (iv, tu))
            ds += d
            if len(d) < 1000:
                break
            tu = d[-1][0] + 1
        ra[iv] = thanh_khung(ds, luc)
    return ra


def _chuoi(x):
    """So nen lien tiep cung mau tinh den tung nen."""
    return x['xanh'].groupby((x['xanh'] != x['xanh'].shift()).cumsum()).cumcount() + 1


def dem_nen(x):
    r, xanh, ch = x['r'], x['xanh'], _chuoi(x)
    d = dict(n=len(x), xanh=int(xanh.sum()), do=int((r < 0).sum()), tu=x.index[0], den=x.index[-1],
             tb_xanh=r[xanh].mean(), tb_do=r[r < 0].mean(), max_tang=(r.max(), r.idxmax()), max_giam=(r.min(), r.idxmin()),
             chuoi_xanh=int(ch[xanh].max()), chuoi_do=int(ch[~xanh].max()), hien_tai=(bool(xanh.iloc[-1]), int(ch.iloc[-1])))
    d['nam'] = {int(y): (int(g.sum()), int((~g).sum())) for y, g in xanh.groupby(x.index.year)}
    return d


def _so_sanh(ten, dk, y, r):
    """% xanh cua nhom dk so voi phan con lai. None neu nhom < 8 mau."""
    co = y.notna()
    dk, y, r = dk[co].astype(bool), y[co].astype(float), r[co]
    a, b = y[dk], y[~dk]
    if len(a) < 8 or len(b) < 8:
        return None
    p0 = y.mean()
    se = math.sqrt(p0 * (1 - p0) * (1 / len(a) + 1 / len(b)))
    z = (a.mean() - b.mean()) / se if se else 0.0
    m = len(y) // 2
    lech = []
    for ph in (slice(0, m), slice(m, None)):
        u, v = y.iloc[ph][dk.iloc[ph]], y.iloc[ph][~dk.iloc[ph]]
        lech.append(u.mean() - v.mean() if len(u) and len(v) else float('nan'))
    return dict(ten=ten, n=len(a), xanh=a.mean() * 100, con_lai=b.mean() * 100, tb=r[dk].mean(), tb_con_lai=r[~dk].mean(),
                on_dinh=bool(lech[0] * lech[1] > 0), p=math.erfc(abs(z) / math.sqrt(2)))


def hieu_chinh(ds):
    """Them q (Benjamini-Hochberg) + loai vao tung gia thuyet; tra ds xep theo p."""
    ds = sorted(ds, key=lambda k: k['p'])
    q = 1.0
    for i in range(len(ds) - 1, -1, -1):
        q = min(q, ds[i]['p'] * len(ds) / (i + 1))
        ds[i]['q'] = q
    for k in ds:
        k['loai'] = 'dat' if k['q'] < 0.05 and k['on_dinh'] else ('theo_doi' if k['p'] < 0.05 else 'khong')
    return ds


def dinh_day_tuan(d, so_lan=200):
    """Ty le (%%) day / dinh tuan roi vao tung thu, so voi xao ngau nhien thu tu 7 ngay cua chinh tuan do."""
    ky = d.index.to_period('W-SUN')
    g = d[pd.Series(ky).map(pd.Series(ky).value_counts()).values == 7]
    n = len(g) // 7
    if n < 20:
        return None
    lo, hi, c, o = [g[k].values.reshape(-1, 7) for k in ('l', 'h', 'c', 'o')]
    that = [np.bincount(lo.argmin(1), minlength=7) / n * 100, np.bincount(hi.argmax(1), minlength=7) / n * 100]
    rng, tong = np.random.default_rng(0), [np.zeros(7), np.zeros(7)]
    for _ in range(so_lan):
        p = rng.permuted(np.tile(np.arange(7), (n, 1)), axis=1)
        l_, h_, c_ = [np.take_along_axis(z / o, p, 1) for z in (lo, hi, c)]
        dau = np.concatenate([np.ones((n, 1)), np.cumprod(c_, 1)[:, :-1]], 1)
        tong[0] += np.bincount((dau * l_).argmin(1), minlength=7)
        tong[1] += np.bincount((dau * h_).argmax(1), minlength=7)
    nn = [t / so_lan / n * 100 for t in tong]
    z = [(a - b) / np.sqrt(np.maximum(b * (100 - b), 1e-9) / n) for a, b in zip(that, nn)]
    return dict(n=n, day=that[0], dinh=that[1], day_nn=nn[0], dinh_nn=nn[1], z_day=z[0], z_dinh=z[1])


def quy_luat(D):
    kq, cum = [], []

    def them(*a):
        k = _so_sanh(*a)
        if k:
            kq.append(k)
    for iv, ten in KHUNG:
        x = D[iv]
        sau, r = x['xanh'].astype(float).shift(-1), x['r'].shift(-1)
        ch, xanh = _chuoi(x), x['xanh']
        them('Sau 1 nến %s xanh' % ten, xanh, sau, r)
        for n in {'1d': (3, 4, 5), '1w': (2, 3, 4, 5), '1M': (2, 3)}[iv]:
            them('Sau ≥ %d nến %s xanh liên tiếp' % (n, ten), xanh & (ch >= n), sau, r)
            them('Sau ≥ %d nến %s đỏ liên tiếp' % (n, ten), ~xanh & (ch >= n), sau, r)
        ng = {'1d': 5, '1w': 10, '1M': 20}[iv]
        them('Sau nến %s tăng > %d%%' % (ten, ng), x['r'] > ng, sau, r)
        them('Sau nến %s giảm > %d%%' % (ten, ng), x['r'] < -ng, sau, r)
        n_ma = {'1d': 200, '1w': 40, '1M': 10}[iv]
        ma = x['c'].rolling(n_ma).mean()
        co = ma.notna()
        them('Đóng trên MA%d %s' % (n_ma, ten), (x['c'] > ma)[co], sau[co], r[co])
        b, b1 = x['bien'], x['bien'].shift(1)
        manh = b1 > b1.rolling(12 if iv == '1M' else 50).quantile(0.8)
        cum.append(dict(khung=ten, n=len(x), r=b.rank().corr(b1.rank()), sau_manh=b[manh].mean(), con_lai=b[~manh].mean()))
    d, m = D['1d'], D['1M']
    for i, t in enumerate(THU):
        them('Nến ngày %s' % t, pd.Series(d.index.dayofweek == i, d.index), d['xanh'].astype(float), d['r'])
    for i in range(1, 13):
        them('Nến tháng %d' % i, pd.Series(m.index.month == i, m.index), m['xanh'].astype(float), m['r'])
    w = d.groupby(d.index.to_period('W-SUN')).agg(n=('r', 'size'), r1=('r', 'first'), c1=('c', 'first'), c=('c', 'last'))
    w = w[w['n'] == 7]
    con = (w['c'] / w['c1'] - 1) * 100
    them('Thứ 2 xanh → phần còn lại của tuần', w['r1'] > 0, (con > 0).astype(float), con)
    t = d.groupby(d.index.to_period('M'))['c'].agg(n='size', giua=lambda s: s.iloc[min(14, len(s) - 1)], c='last')
    t['o'] = d.groupby(d.index.to_period('M'))['o'].first()
    t = t[t['n'] >= 28]
    con = (t['c'] / t['giua'] - 1) * 100
    them('Nửa đầu tháng xanh → nửa sau', t['giua'] > t['o'], (con > 0).astype(float), con)
    return dict(ds=hieu_chinh(kq), cum=cum, tuan=dinh_day_tuan(d))


def dang_xay_ra(D, ql):
    """Cac gia thuyet ve CHUOI dang dung voi nen vua dong (de doc cung bao cao)."""
    tim = {k['ten']: k for k in ql['ds']}
    ra = []
    for iv, ten in KHUNG:
        xanh, n = dem_nen(D[iv])['hien_tai']
        for m in range(n, 0, -1):
            k = tim.get('Sau ≥ %d nến %s %s liên tiếp' % (m, ten, 'xanh' if xanh else 'đỏ')) or (tim.get('Sau 1 nến %s xanh' % ten) if m == 1 and xanh else None)
            if k:
                ra.append((ten, xanh, n, k))
                break
    return ra


def lap(get=_get):
    D = lay_nen(get)
    ql = quy_luat(D)
    return dict(dem={iv: dem_nen(D[iv]) for iv, _ in KHUNG}, ql=ql, dang=dang_xay_ra(D, ql))
