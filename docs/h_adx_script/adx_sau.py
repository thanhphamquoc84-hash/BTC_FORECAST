# -*- coding: utf-8 -*-
"""Sau khi ADX bao TANG / GIAM, gia thuc te tang hay giam? Gop moi coin, mau khong chong lan."""
import sys
import numpy as np
WT, DB = sys.argv[1], sys.argv[2]
sys.path.insert(0, WT)
from lavita.nghien_cuu import lavita_so_xu_huong as SX
from btcf import trend

coins = SX.ds_coin(DB.replace('/data/btc.sqlite', ''))
kq = {}
btc = {}
for s in coins:
    kl = SX.doc_nen(DB, s)
    if len(kl) < 24 * 400:
        continue
    for tf in trend.FRAMES[:5]:
        b = trend.bars(kl, tf)
        if len(b) < 120:
            continue
        h, l, c = b.high.values, b.low.values, b.close.values
        st = SX.adx(h, l, c)
        nam = np.asarray(trend.bar_end(b.index, tf).year)
        N = tf.eval_bars
        ix = np.arange(50, len(c) - N, N)
        f = np.log(c[ix + N] / c[ix])
        for ky, chon in (('tat', np.ones(len(ix), bool)), ('kiem', nam[ix] >= 2024)):
            for ten, m in (('tang', st[ix] == 1), ('giam', st[ix] == -1), ('khong', st[ix] == 0), ('nen', np.ones(len(ix), bool))):
                kq.setdefault((tf.key, ky, ten), []).append(f[m & chon])
                if s == 'BTCUSDT':
                    btc[(tf.key, ky, ten)] = f[m & chon]
print('so coin', len({1 for _ in kq}) and len(coins))
for nguon, ten_nguon in ((kq, 'GOP MOI COIN'), (btc, 'RIENG BTC')):
    for ky in ('tat', 'kiem'):
        print('\n== %s - %s' % (ten_nguon, 'toan bo lich su' if ky == 'tat' else 'tu 2024'))
        for tf in trend.FRAMES[:5]:
            dong = '%-3s (%d nen toi)' % (tf.key, tf.eval_bars)
            for ten in ('tang', 'giam', 'khong', 'nen'):
                x = nguon[(tf.key, ky, ten)]
                x = np.concatenate(x) if isinstance(x, list) else x
                dong += ' | %s n=%d tang %.1f%% tb %+.2f%% giua %+.2f%%' % (ten, len(x), (x > 0).mean() * 100 if len(x) else float('nan'),
                                                                          (np.exp(x).mean() - 1) * 100 if len(x) else float('nan'), (np.exp(np.median(x)) - 1) * 100 if len(x) else float('nan'))
            print(dong)
