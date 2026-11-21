# -*- coding: utf-8 -*-
"""Luat co dinh (khong do tim): coin ADX bao TANG + nen vua dong GIAM (lui 1 nhip) + BTC ADX bao TANG. Xem 1 / 3 / 7 nen sau, theo nam, theo THOI DIEM."""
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
            continue                                   # luat ap cho coin KHAC BTC
        d = pd.DataFrame(dict(st=st, lui=r < 0, lui_manh=r / sig < -1.0, btc=btc.reindex(ket).values, luc=ket, nam=ket.year, coin=s))
        for N in (1, 3, 7):
            d['s%d' % N] = np.r_[np.log(c[N:] / c[:-N]), np.full(N, np.nan)]
        ds.append(d.iloc[120:])
    d = pd.concat(ds, ignore_index=True)
    T = d.st == 1
    nhom = [('Mọi lúc (mọi coin, mọi nến)', d.st > -9),
            ('Coin ADX báo TĂNG', T),
            ('TĂNG + BTC cũng TĂNG (chưa lùi)', T & (d.btc == 1) & ~d.lui),
            ('TĂNG + vừa lùi 1 nến (BTC bất kỳ)', T & d.lui),
            ('TĂNG + vừa lùi + BTC KHÔNG tăng', T & d.lui & (d.btc != 1)),
            ('LUẬT: TĂNG + vừa lùi + BTC TĂNG', T & d.lui & (d.btc == 1)),
            ('LUẬT chặt: lùi MẠNH (>1 sigma) + BTC TĂNG', T & d.lui_manh & (d.btc == 1))]
    print('\n' + '=' * 100 + '\nKHUNG %s | %d coin (khong tinh BTC)' % (key, d.coin.nunique()))
    for ten, m in nhom:
        x = d[m]
        print('\n%s: %d lan, %d thoi diem' % (ten, len(x), x.luc.nunique()))
        for N in (1, 3, 7):
            y = x.dropna(subset=['s%d' % N])
            g = y.groupby('luc')['s%d' % N].mean()                    # moi thoi diem 1 phieu (trung binh cac coin bao cung luc)
            gk = y[y.nam >= 2024].groupby('luc')['s%d' % N].mean()
            gh = y[y.nam < 2024].groupby('luc')['s%d' % N].mean()
            f = lambda z: ('%.0f%% / %+.2f%%' % ((z > 0).mean() * 100, (np.exp(z).mean() - 1) * 100)) if len(z) else '-'      # noqa: E731
            print('   %d nen sau | theo LAN: tang %.1f%%, tb %+.2f%% | theo THOI DIEM: truoc 2024 %s (%d) ; tu 2024 %s (%d)' % (
                N, (y['s%d' % N] > 0).mean() * 100, (np.exp(y['s%d' % N]).mean() - 1) * 100, f(gh), len(gh), f(gk), len(gk)))
        if ten.startswith('LUẬT'):
            y = x.dropna(subset=['s1'])
            print('   theo nam (1 nen sau / 7 nen sau, theo THOI DIEM): ' + ' | '.join(
                '%d: %d td, %.0f%% %+.2f%% / %.0f%% %+.2f%%' % (n, z.luc.nunique(), (z.groupby('luc').s1.mean() > 0).mean() * 100, (np.exp(z.groupby('luc').s1.mean()).mean() - 1) * 100,
                                                               (z.dropna(subset=['s7']).groupby('luc').s7.mean() > 0).mean() * 100 if z.s7.notna().any() else float('nan'),
                                                               (np.exp(z.dropna(subset=['s7']).groupby('luc').s7.mean()).mean() - 1) * 100 if z.s7.notna().any() else float('nan'))
                for n, z in y.groupby('nam')))
