# -*- coding: utf-8 -*-
"""DIEN BIEN THEO NGAY quanh cac dot BTC co RSI(14) nen ngay < 20: ngay 0 = ngay dau dot. Moi ngay: gia + RSI cua BTC, 5 coin lon, trung binh top 10, so coin qua ban."""
import sys
import warnings
import numpy as np
import pandas as pd
warnings.filterwarnings('ignore')
WT, DB = sys.argv[1], sys.argv[2]
sys.path.insert(0, WT)
from lavita.nghien_cuu import lavita_so_xu_huong as SX
from btcf import trend
exec(open(sys.argv[3], encoding='utf-8').read().split('def cac_dot')[0])      # rsi(), bang()

LON = ['ETHUSDT', 'BNBUSDT', 'SOLUSDT', 'XRPUSDT', 'DOGEUSDT']
coins = SX.ds_coin(DB.replace('/data/btc.sqlite', ''))
gia, rs = {}, {}
for s in coins:
    kl = SX.doc_nen(DB, s)
    if len(kl) < 24 * 200:
        continue
    d = bang(kl, '1d').set_index('luc')
    gia[s], rs[s] = d.gia, d.rsi
G, R = pd.DataFrame(gia), pd.DataFrame(rs)
top10 = [c for c in coins if c != 'BTCUSDT' and c in G][:10]
print('top 10 (theo thu tu danh sach):', ' '.join(c[:-4] for c in top10), '| tong', G.shape[1], 'coin')
b = R['BTCUSDT']
m = (b < 20).values
dau, cuoi = [], -99
for i in np.where(m)[0]:
    if i - cuoi > 7:
        dau.append(i)
    cuoi = i
NGAY = list(range(-5, 0)) + list(range(0, 15)) + [21, 30]
tb = {}
for i0 in dau:
    d0 = G.index[i0]
    print('\n' + '=' * 150 + '\nDOT %s | gia BTC ngay 0: %.0f | RSI %.1f' % (d0.date(), G['BTCUSDT'].iloc[i0], b.iloc[i0]))
    print(' ngay |   ngay dong  | BTC gia | BTC %%  | BTC RSI | ' + ' | '.join('%-4s %%   RSI' % c[:-4] for c in LON) + ' | top10 tb % | top10 RSI tb | so coin RSI<20 | RSI<30 | /tong')
    for k in NGAY:
        i = i0 + k
        if i < 0 or i >= len(G):
            continue
        co = [c for c in top10 if not np.isnan(G[c].iloc[i0]) and not np.isnan(G[c].iloc[i])]
        r_ngay = R.iloc[i].dropna()
        dong = ' %+4d | %s   | %7.0f | %+6.1f%% |  %5.1f  | ' % (k, G.index[i].date(), G['BTCUSDT'].iloc[i], (G['BTCUSDT'].iloc[i] / G['BTCUSDT'].iloc[i0] - 1) * 100, b.iloc[i])
        dong += ' | '.join(('%+6.1f%% %4.0f' % ((G[c].iloc[i] / G[c].iloc[i0] - 1) * 100, R[c].iloc[i])) if c in G and not np.isnan(G[c].iloc[i0]) and not np.isnan(G[c].iloc[i]) else '    –      –' for c in LON)
        t10 = np.mean([G[c].iloc[i] / G[c].iloc[i0] - 1 for c in co]) * 100 if co else np.nan
        dong += ' |   %+6.1f%%  |    %5.1f     |      %2d        |   %2d   | %d' % (t10, np.mean([R[c].iloc[i] for c in co]) if co else np.nan, (r_ngay < 20).sum(), (r_ngay < 30).sum(), len(r_ngay))
        print(dong + ('   <== ngay 0' if k == 0 else ''))
        if i0 + 30 < len(G):
            tb.setdefault(k, []).append(((G['BTCUSDT'].iloc[i] / G['BTCUSDT'].iloc[i0] - 1) * 100, b.iloc[i], t10, (r_ngay < 30).mean() * 100))
    w = G['BTCUSDT'].iloc[i0:i0 + 31]
    print(' -> day cua BTC trong 30 ngay: %.0f (%+.1f%%) vao ngay +%d | dinh: %.0f (%+.1f%%) vao ngay +%d | RSI BTC tro lai >= 30 vao ngay +%s, >= 50 vao ngay +%s' % (
        w.min(), (w.min() / w.iloc[0] - 1) * 100, int(w.values.argmin()), w.max(), (w.max() / w.iloc[0] - 1) * 100, int(w.values.argmax()),
        next((str(k) for k in range(1, 61) if i0 + k < len(b) and b.iloc[i0 + k] >= 30), '–'), next((str(k) for k in range(1, 91) if i0 + k < len(b) and b.iloc[i0 + k] >= 50), '–')))
print('\n' + '=' * 150 + '\nTRUNG BINH %d DOT DA DU 30 NGAY (theo gia DONG nen ngay)' % len(tb[0]))
print(' ngay | BTC % tb | BTC % thap nhat .. cao nhat | BTC RSI tb | top10 % tb | % so coin RSI<30')
for k in NGAY:
    x = np.array(tb[k])
    print(' %+4d |  %+6.1f%% |     %+6.1f%% .. %+6.1f%%      |   %5.1f    |  %+6.1f%%   |   %3.0f%%' % (k, x[:, 0].mean(), x[:, 0].min(), x[:, 0].max(), x[:, 1].mean(), np.nanmean(x[:, 2]), x[:, 3].mean()))
