# -*- coding: utf-8 -*-
"""Trong cac lan ADX bao TANG: nen ke tiep TANG khac nen ke tiep GIAM o diem nao? Chia 5 nhom theo tung dac diem (moc nhom hoc truoc 2024),
xem ty le nen ke tiep tang o nhom thap nhat / cao nhat, ca phan hoc va phan kiem (tu 2024), t theo thang."""
import math
import sys
import numpy as np
import pandas as pd
WT, DB = sys.argv[1], sys.argv[2]
sys.path.insert(0, WT)
from lavita.nghien_cuu import lavita_so_xu_huong as SX
import lavita_adx as AD
from btcf import trend

KH = ['1h', '4h', '8h', '1d']
DD = [('adx', 'ADX (muc manh)'), ('adx_doi', 'ADX doi sau 5 nen'), ('di_lech', '+DI tru -DI'), ('tu', 'so nen da o TANG'), ('rsi', 'RSI 14'),
      ('nen_cuoi', 'nen vua dong tang/giam (theo sigma)'), ('lien_tang', 'so nen tang lien tiep'), ('ma50', 'gia cach MA50 (theo sigma)'),
      ('kl', 'khoi luong / TB 20 nen'), ('rau_tren', 'rau tren / than nen vua dong'), ('dao_dong', 'dao dong 14 nen / TB 100 nen'),
      ('cach_dinh', 'cach dinh 20 nen (theo sigma)'), ('btc', 'BTC cung khung: ADX tang(1)/khong ro(0)/giam(-1)'), ('gio', 'gio trong ngay (UTC)')]


def rsi(c, n=14):
    d = np.diff(c, prepend=c[0])
    up = pd.Series(np.clip(d, 0, None)).ewm(alpha=1 / n, adjust=False).mean().values
    dn = pd.Series(np.clip(-d, 0, None)).ewm(alpha=1 / n, adjust=False).mean().values
    with np.errstate(divide='ignore', invalid='ignore'):
        return np.nan_to_num(100 - 100 / (1 + up / dn), nan=50.0)


def dac_diem(b):
    o, h, l, c, v = (b[x].values for x in ('open', 'high', 'low', 'close', 'volume'))
    a, p, m = (np.array(x) for x in AD.adx_day(list(h), list(l), list(c)))
    st = np.where((a > 25) & (p > m), 1, np.where((a > 25) & (m > p), -1, 0))
    st[:42] = 0
    r = np.r_[0.0, np.diff(np.log(c))]
    sig = pd.Series(r).rolling(50, min_periods=30).std().values
    tu = np.zeros(len(c))
    lt = np.zeros(len(c))
    for i in range(1, len(c)):
        tu[i] = tu[i - 1] + 1 if st[i] == st[i - 1] else 0
        lt[i] = lt[i - 1] + 1 if r[i] > 0 else 0
    ma = pd.Series(c).rolling(50).mean().values
    tr = np.r_[h[0] - l[0], np.maximum(h[1:] - l[1:], np.maximum(abs(h[1:] - c[:-1]), abs(l[1:] - c[:-1])))] / c
    with np.errstate(divide='ignore', invalid='ignore'):
        f = dict(adx=a, adx_doi=a - np.r_[np.full(5, np.nan), a[:-5]], di_lech=p - m, tu=tu, rsi=rsi(c), nen_cuoi=r / sig, lien_tang=lt, ma50=np.log(c / ma) / sig,
                 kl=v / pd.Series(v).rolling(20).mean().values, rau_tren=(h - np.maximum(o, c)) / (h - l),
                 dao_dong=pd.Series(tr).rolling(14).mean().values / pd.Series(tr).rolling(100).mean().values,
                 cach_dinh=np.log(pd.Series(h).rolling(20).max().values / c) / sig)
    return st, f, r


coins = SX.ds_coin(DB.replace('/data/btc.sqlite', ''))
gom = {k: [] for k in KH}
btc_st = {}
for s in coins:
    kl = SX.doc_nen(DB, s)
    if len(kl) < 24 * 400:
        continue
    for key in KH:
        tf = trend.FRAME_BY_KEY[key]
        b = trend.bars(kl, tf)
        if len(b) < 300:
            continue
        st, f, r = dac_diem(b)
        ket = trend.bar_end(b.index, tf)
        if s == 'BTCUSDT':
            btc_st[key] = pd.Series(st, index=ket)
        f['btc'] = btc_st[key].reindex(ket).values.astype(float)
        f['gio'] = np.asarray(b.index.hour, float) if key != '1d' else np.asarray(b.index.dayofweek, float)
        i = np.where(st[:-1] == 1)[0]
        i = i[i >= 120]
        d = pd.DataFrame({k: f[k][i] for k, _ in DD})
        d['sau'] = r[i + 1]
        d['thang'] = np.asarray(ket.year * 12 + ket.month)[i]
        d['kiem'] = np.asarray(ket.year >= 2024)[i]
        gom[key].append(d.replace([np.inf, -np.inf], np.nan))
    print(s, flush=True, file=sys.stderr)

for key in KH:
    d = pd.concat(gom[key], ignore_index=True)
    hoc, kiem = d[~d.kiem], d[d.kiem]
    print('\n===== KHUNG %s: %d lan ADX bao TANG (hoc %d, kiem %d) | nen ke tiep tang: hoc %.1f%%, kiem %.1f%%' % (
        key, len(d), len(hoc), len(kiem), (hoc.sau > 0).mean() * 100, (kiem.sau > 0).mean() * 100))
    print('%-46s | %-27s | %-27s | %7s | %s' % ('dac diem', 'HOC: thap nhat -> cao nhat', 'KIEM: thap nhat -> cao nhat', 't thang', 'loi TB nen sau (kiem): thap / cao'))
    for ma, ten in DD:
        x = hoc[ma].dropna()
        if ma in ('btc',):
            cat = [-0.5, 0.5]
        elif ma == 'gio':
            cat = None
        else:
            cat = np.unique(np.quantile(x, [0.2, 0.4, 0.6, 0.8]))
        if cat is None:
            for ten_p, p in (('hoc', hoc), ('kiem', kiem)):
                g = p.groupby(ma).sau.apply(lambda z: (z > 0).mean() * 100)
                print('   %s %s: thap nhat %s=%.1f%%, cao nhat %s=%.1f%%' % (ten[:24], ten_p, int(g.idxmin()), g.min(), int(g.idxmax()), g.max()))
            continue

        def nhom(p):
            return np.searchsorted(cat, p[ma].values, side='right').astype(float) + np.where(p[ma].isna().values, np.nan, 0)
        ra = []
        for p in (hoc, kiem):
            n = nhom(p)
            ra.append([(p.sau.values[n == k] > 0).mean() * 100 if (n == k).sum() > 50 else float('nan') for k in range(len(cat) + 1)])
        n = nhom(kiem)
        top, bot = n == len(cat), n == 0
        th = kiem.thang.values
        lech = []
        for t in np.unique(th):
            a, b_ = top & (th == t), bot & (th == t)
            if a.sum() >= 20 and b_.sum() >= 20:
                lech.append((kiem.sau.values[a] > 0).mean() - (kiem.sau.values[b_] > 0).mean())
        t = np.mean(lech) / (np.std(lech, ddof=1) / math.sqrt(len(lech))) if len(lech) >= 6 else float('nan')
        fm = lambda ds: ' '.join('%.1f' % v for v in ds)      # noqa: E731
        print('%-46s | %-27s | %-27s | %+7.1f | %+.3f%% / %+.3f%%' % (ten, fm(ra[0]), fm(ra[1]), t, kiem.sau.values[bot].mean() * 100, kiem.sau.values[top].mean() * 100))
