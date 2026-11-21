# -*- coding: utf-8 -*-
"""Luat co dinh, thay 'nen sau tang' bang 'DINH nen sau cao hon gia hien tai >= 1% (2%, 3%)'. Dat san lenh ban o muc do; khong cham thi tinh gia dong nen sau."""
import sys
import numpy as np
import pandas as pd
WT, DB = sys.argv[1], sys.argv[2]
sys.path.insert(0, WT)
from lavita.nghien_cuu import lavita_so_xu_huong as SX
import lavita_adx as AD
from btcf import trend

PHI = 0.002
coins = SX.ds_coin(DB.replace('/data/btc.sqlite', ''))
for key in sys.argv[3].split(','):
    tf = trend.FRAME_BY_KEY[key]
    ds, btc = [], None
    for s in coins:
        kl = SX.doc_nen(DB, s)
        if len(kl) < 24 * 400:
            continue
        b = trend.bars(kl, tf)
        if len(b) < 300:
            continue
        h, l, c = b.high.values, b.low.values, b.close.values
        a, p, m = (np.array(x) for x in AD.adx_day(list(h), list(l), list(c)))
        st = np.where((a > 25) & (p > m), 1, np.where((a > 25) & (m > p), -1, 0))
        st[:42] = 0
        r = np.r_[0.0, np.diff(np.log(c))]
        sig = pd.Series(r).rolling(50, min_periods=30).std().values
        ket = trend.bar_end(b.index, tf)
        if s == 'BTCUSDT':
            btc = pd.Series(st, index=ket)
            continue
        d = pd.DataFrame(dict(st=st, lui=r < 0, lui_manh=r / sig < -1.0, btc=btc.reindex(ket).values, luc=ket, nam=ket.year, coin=s,
                              hi=np.r_[h[1:] / c[:-1] - 1, np.nan], lo=np.r_[l[1:] / c[:-1] - 1, np.nan], cl=np.r_[c[1:] / c[:-1] - 1, np.nan]))
        ds.append(d.iloc[120:].dropna(subset=['hi']))
    d = pd.concat(ds, ignore_index=True)
    T = d.st == 1
    nhom = [('Mọi lúc (mọi coin, mọi nến)', d.st > -9),
            ('Coin ADX báo TĂNG', T),
            ('TĂNG + vừa lùi + BTC KHÔNG tăng', T & d.lui & (d.btc != 1)),
            ('LUẬT: TĂNG + vừa lùi + BTC TĂNG', T & d.lui & (d.btc == 1)),
            ('LUẬT chặt: lùi MẠNH + BTC TĂNG', T & d.lui_manh & (d.btc == 1))]
    print('\n' + '=' * 100 + '\nKHUNG %s | %d coin (khong tinh BTC)' % (key, d.coin.nunique()))
    for ten, m in nhom:
        x = d[m]
        print('\n%s: %d lan, %d thoi diem' % (ten, len(x), x.luc.nunique()))
        for ky, z in (('truoc 2024', x[x.nam < 2024]), ('tu 2024', x[x.nam >= 2024])):
            if len(z) < 30:
                continue
            print('   %s | day nen sau: giua %.1f%%, 10%% te nhat %.1f%%' % (ky, z.lo.median() * 100, z.lo.quantile(0.1) * 100))
            for muc in (0.01, 0.02, 0.03):
                cham = (z.hi >= muc).values
                kq = np.where(cham, muc, z.cl.values) - PHI
                g = pd.DataFrame(dict(luc=z.luc.values, cham=cham, kq=kq)).groupby('luc').mean()
                print('      dinh nen sau >= +%.0f%%: %.0f%% so lan (theo thoi diem %.0f%%) | dat ban san: tb %+.2f%%/lan sau phi (theo thoi diem %+.2f%%) | khi KHONG cham: gia dong tb %+.2f%%' % (
                    muc * 100, cham.mean() * 100, g.cham.mean() * 100, kq.mean() * 100, g.kq.mean() * 100, z.cl.values[~cham].mean() * 100))
        if ten.startswith('LUẬT:'):
            print('   theo nam, muc +1% (cham / ket qua dat ban san sau phi, theo thoi diem): ' + ' | '.join(
                '%d: %.0f%% %+.2f%%' % (n, pd.DataFrame(dict(luc=q.luc.values, c=(q.hi >= 0.01).values)).groupby('luc').c.mean().mean() * 100,
                                        pd.DataFrame(dict(luc=q.luc.values, k=np.where(q.hi >= 0.01, 0.01, q.cl) - PHI)).groupby('luc').k.mean().mean() * 100)
                for n, q in x.groupby('nam')))
