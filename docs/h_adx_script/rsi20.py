# -*- coding: utf-8 -*-
"""Cac DOT RSI(14) duoi 20: (1) BTC nen ngay - tung ngay; (2) BTC khung 4h / 8h / 1h - tung dot; (3) 46 coin nen ngay - tung dot, co / khong kem BTC qua ban."""
import sys
import warnings
import numpy as np
import pandas as pd
warnings.filterwarnings('ignore')
WT, DB = sys.argv[1], sys.argv[2]
sys.path.insert(0, WT)
from lavita.nghien_cuu import lavita_so_xu_huong as SX
from btcf import trend


def rsi(c, n=14):
    d = np.diff(c, prepend=c[0])
    up = pd.Series(np.clip(d, 0, None)).ewm(alpha=1 / n, adjust=False).mean().values
    dn = pd.Series(np.clip(-d, 0, None)).ewm(alpha=1 / n, adjust=False).mean().values
    with np.errstate(divide='ignore', invalid='ignore'):
        r = np.nan_to_num(100 - 100 / (1 + up / dn), nan=50.0)
    r[:70] = np.nan
    return r


def bang(kl, key):
    tf = trend.FRAME_BY_KEY[key]
    b = trend.bars(kl, tf)
    d = pd.DataFrame(dict(luc=trend.bar_end(b.index, tf), gia=b.close.values, lo=b.low.values, hi=b.high.values, rsi=rsi(b.close.values)))
    return d


def cac_dot(d, nguong=20, cach=None, sau=(1, 3, 7, 14, 30)):
    """Dot = chuoi nen RSI < nguong, 2 dot cach nhau > `cach` nen. -> DataFrame moi dot 1 dong (tinh tu nen DAU dot)."""
    cach = cach or max(sau[2], 5)
    i = np.where((d.rsi < nguong).values)[0]
    ds, cuoi = [], -10**9
    for j in i:
        if j - cuoi > cach:
            ds.append(j)
        cuoi = j
    ra = []
    g, lo, r = d.gia.values, d.lo.values, d.rsi.values
    for j in ds:
        k = j
        while k + 1 < len(d) and (r[k + 1] < nguong or (k + 1 - j) < 1):
            k += 1
        x = dict(luc=d.luc.iloc[j], gia=g[j], rsi=r[j], so_nen=int((r[j:j + cach + 1] < nguong).sum()), rsi_min=float(np.nanmin(r[j:j + cach + 1])))
        for N in sau:
            x['s%d' % N] = g[j + N] / g[j] - 1 if j + N < len(d) else np.nan
        N3 = sau[2]
        x['day'] = lo[j + 1:j + 1 + N3].min() / g[j] - 1 if j + 1 < len(d) else np.nan
        N5 = sau[-1]
        w = lo[j + 1:j + 1 + N5]
        x['day_xa'] = w.min() / g[j] - 1 if len(w) else np.nan
        x['nen_toi_day'] = int(w.argmin()) + 1 if len(w) else np.nan
        tro = np.where(r[j + 1:] >= 30)[0]
        x['nen_ve_30'] = int(tro[0]) + 1 if len(tro) else np.nan
        ra.append(x)
    return pd.DataFrame(ra)


def pt(v, so=1):
    return '   –  ' if pd.isna(v) else ('%+6.' + str(so) + 'f%%') % (v * 100)


btc_kl = SX.doc_nen(DB, 'BTCUSDT')
print('=' * 110 + '\n1. BTC NEN NGAY - tat ca cac NGAY co RSI < 20')
d = bang(btc_kl, '1d')
for N in (1, 3, 7, 14, 30):
    d['s%d' % N] = d.gia.shift(-N) / d.gia - 1
print('   ngay dong nen |   gia  |  RSI | sau 1 ngay | 3 ngay | 7 ngay | 14 ngay | 30 ngay')
for _, x in d[d.rsi < 20].iterrows():
    print('   %s    | %6.0f | %4.1f | %s | %s | %s | %s | %s' % (x.luc.date(), x.gia, x.rsi, pt(x.s1), pt(x.s3), pt(x.s7), pt(x.s14), pt(x.s30)))
print('   RSI thap nhat lich su: %.1f ngay %s' % (d.rsi.min(), d.luc[d.rsi.idxmin()].date()))

for key, sau, ten in (('1d', (1, 3, 7, 14, 30), 'ngay'), ('8h', (1, 3, 9, 21, 42), 'nen 8h'), ('4h', (1, 6, 18, 42, 84), 'nen 4h'), ('1h', (1, 6, 24, 72, 168), 'gio')):
    d = bang(btc_kl, key)
    k = cac_dot(d, 20, sau=sau)
    print('\n' + '=' * 110 + '\n2. BTC KHUNG %s - cac DOT RSI < 20: %d dot' % (key, len(k)))
    if key in ('1d', '8h', '4h'):
        print('   bat dau          |   gia  |  RSI | RSI min | so nen <20 | ' + ' | '.join('sau %d' % n for n in sau) + ' | day sau nhat (%d %s) | sau bao nhieu nen | RSI ve >=30 sau' % (sau[-1], ten))
        for _, x in k.iterrows():
            print('   %s | %6.0f | %4.1f |  %4.1f   |    %2d      | ' % (x.luc.strftime('%Y-%m-%d %Hh'), x.gia, x.rsi, x.rsi_min, x.so_nen) + ' | '.join(pt(x['s%d' % n]) for n in sau)
                  + ' |   %s           |      %s          |   %s' % (pt(x.day_xa), '–' if pd.isna(x.nen_toi_day) else '%d' % x.nen_toi_day, '–' if pd.isna(x.nen_ve_30) else '%d nen' % x.nen_ve_30))
    k['nam'] = k.luc.dt.year
    for ten_n, z in [('tat ca', k)] + [(str(n), z) for n, z in k.groupby('nam')]:
        print('   %-7s %3d dot | ' % (ten_n, len(z)) + ' | '.join('sau %d %s: %2.0f%% tang, tb %s, giua %s' % (n, ten, (z['s%d' % n].dropna() > 0).mean() * 100, pt(z['s%d' % n].mean()), pt(z['s%d' % n].median())) for n in sau[2:])
              + ' | day sau nhat giua %s' % pt(z.day_xa.median()))

print('\n' + '=' * 110 + '\n3. 46 COIN NEN NGAY - cac DOT RSI < 20')
btc_d = bang(btc_kl, '1d').set_index('luc').rsi
ds = []
for s in SX.ds_coin(DB.replace('/data/btc.sqlite', '')):
    kl = btc_kl if s == 'BTCUSDT' else SX.doc_nen(DB, s)
    if len(kl) < 24 * 400:
        continue
    k = cac_dot(bang(kl, '1d'), 20)
    if len(k):
        k['coin'] = s
        ds.append(k)
k = pd.concat(ds, ignore_index=True)
k['btc_rsi'] = btc_d.reindex(k.luc).values
k['nam'] = k.luc.dt.year
print('   tong %d dot o %d coin, %d ngay khac nhau' % (len(k), k.coin.nunique(), k.luc.nunique()))


def tom(ten, z):
    if len(z) < 5:
        print('   %-34s %3d dot - qua it' % (ten, len(z)))
        return
    print('   %-34s %3d dot, %3d ngay | ' % (ten, len(z), z.luc.nunique()) + ' | '.join('%d ngay: %2.0f%% tang, tb %s, giua %s' % (n, (z['s%d' % n].dropna() > 0).mean() * 100, pt(z['s%d' % n].mean()), pt(z['s%d' % n].median())) for n in (1, 7, 14, 30))
          + ' | day 30 ngay giua %s, sau %.0f ngay | RSI ve 30 sau (giua) %.0f ngay' % (pt(z.day_xa.median()), z.nen_toi_day.median(), z.nen_ve_30.median()))


tom('tat ca', k)
for n, z in k.groupby('nam'):
    tom('nam %d' % n, z)
tom('BTC cung qua ban (RSI BTC < 30)', k[k.btc_rsi < 30])
tom('BTC khong qua ban (RSI BTC >= 30)', k[k.btc_rsi >= 30])
tom('BTC RSI >= 40 (coin sut rieng)', k[k.btc_rsi >= 40])
tom('RSI coin < 15 ngay dau dot', k[k.rsi < 15])
tom('dot keo dai >= 3 ngay duoi 20', k[k.so_nen >= 3])
tom('dot chi 1 ngay duoi 20', k[k.so_nen == 1])
print('\n   Cac NGAY nhieu coin cung vao dot RSI < 20 (>= 4 coin):')
g = k.groupby('luc').agg(so=('coin', 'size'), s7=('s7', 'mean'), s30=('s30', 'mean'), btc=('btc_rsi', 'first'), ten=('coin', lambda x: ' '.join(c[:-4] for c in list(x)[:8])))
for luc, x in g[g.so >= 4].iterrows():
    print('   %s | %2d coin | BTC RSI %4.1f | 7 ngay tb %s | 30 ngay tb %s | %s' % (luc.date(), x.so, x.btc, pt(x.s7), pt(x.s30), x.ten))
print('\n   Dang trong dot (chua du 30 ngay): ' + ', '.join('%s %s RSI %.0f (%s)' % (x.coin[:-4], x.luc.date(), x.rsi, pt(x.s7 if not pd.isna(x.s7) else x.s3 if not pd.isna(x.s3) else x.s1).strip()) for _, x in k[k.s30.isna()].iterrows()))
