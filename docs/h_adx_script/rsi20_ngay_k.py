# -*- coding: utf-8 -*-
"""Dot qua ban KEO DAI (nen ngay): ket qua tinh tu ngay thu 1, 2, 3, 4, 5+ LIEN TIEP co RSI duoi nguong (20 va 30).
Them: ngay thu k ma RSI da nhich len / van giam; lan qua ban THU HAI trong vong 10 ngay; tach BTC qua ban / khong."""
import sys
import warnings
import numpy as np
import pandas as pd
warnings.filterwarnings('ignore')
WT, DB = sys.argv[1], sys.argv[2]
sys.path.insert(0, WT)
from lavita.nghien_cuu import lavita_so_xu_huong as SX
from btcf import trend
exec(open(sys.argv[3], encoding='utf-8').read().split('btc_kl = ')[0].split('def cac_dot')[0])      # lay ham rsi(), bang() cua rsi20.py

SAU = (1, 3, 7, 14, 30)
btc_kl = SX.doc_nen(DB, 'BTCUSDT')
btc_rsi = bang(btc_kl, '1d').set_index('luc').rsi
ds = []
for s in SX.ds_coin(DB.replace('/data/btc.sqlite', '')):
    kl = btc_kl if s == 'BTCUSDT' else SX.doc_nen(DB, s)
    if len(kl) < 24 * 400:
        continue
    d = bang(kl, '1d')
    d['coin'] = s
    for N in SAU:
        d['s%d' % N] = d.gia.shift(-N) / d.gia - 1
    d['day7'] = pd.Series(d.lo.values).shift(-1)[::-1].rolling(7, min_periods=1).min()[::-1].values / d.gia - 1
    d['rsi_truoc'] = d.rsi.shift(1)
    for T in (20, 30):
        m = (d.rsi < T).values
        k = np.zeros(len(d), int)
        for i in range(len(d)):
            k[i] = (k[i - 1] + 1 if i else 1) if m[i] else 0
        d['k%d' % T] = k
        # lan thu hai: ngay dau 1 chuoi moi, chuoi truoc ket thuc trong vong 10 ngay
        dau = (k == 1)
        gan = pd.Series(m.astype(float)).shift(2).rolling(9, min_periods=1).sum().fillna(0).values > 0
        d['lan2_%d' % T] = dau & gan
    ds.append(d.iloc[70:])
t = pd.concat(ds, ignore_index=True).dropna(subset=['rsi'])
t['btc_rsi'] = btc_rsi.reindex(t.luc).values
t['nam'] = t.luc.dt.year


def tom(ten, z):
    if len(z) < 8:
        print('   %-46s %4d lan - qua it' % (ten, len(z)))
        return
    def o(N):
        x = z['s%d' % N].dropna()
        g = z.dropna(subset=['s%d' % N]).groupby('luc')['s%d' % N].mean()
        return '%2.0f%% %+5.1f%% (td %2.0f%% %+5.1f%%)' % ((x > 0).mean() * 100, x.median() * 100, (g > 0).mean() * 100, g.mean() * 100)
    print('   %-46s %4d lan %3d ngay | ' % (ten, len(z), z.luc.nunique()) + ' | '.join(o(N) for N in (1, 7, 30)) + ' | day 7 ngay giua %+5.1f%%' % (z.day7.median() * 100))


for T in (20, 30):
    kc = 'k%d' % T
    for ten_ng, d in (('45 COIN (khong tinh BTC)', t[t.coin != 'BTCUSDT']), ('RIENG BTC', t[t.coin == 'BTCUSDT'])):
        print('\n' + '=' * 130 + '\nRSI NEN NGAY DUOI %d | %s | moi o: %% tang, loi GIUA theo lan (td = theo thoi diem: %% tang, loi tb) sau 1 / 7 / 30 ngay' % (T, ten_ng))
        print('-- theo NGAY THU MAY LIEN TIEP duoi %d' % T)
        for k in (1, 2, 3, 4):
            tom('ngay thu %d' % k, d[d[kc] == k])
        tom('ngay thu 5 tro di', d[d[kc] >= 5])
        tom('(so sanh) moi ngay', d)
        print('-- ngay thu 2 tro di: RSI da nhich len hay van giam')
        tom('ngay >= 2, RSI nhich LEN so voi hom truoc', d[(d[kc] >= 2) & (d.rsi > d.rsi_truoc)])
        tom('ngay >= 2, RSI van GIAM', d[(d[kc] >= 2) & (d.rsi <= d.rsi_truoc)])
        print('-- lan qua ban thu hai trong vong 10 ngay (vua thoat len roi roi lai)')
        tom('lan dau (10 ngay truoc khong qua ban)', d[(d[kc] == 1) & ~d['lan2_%d' % T]])
        tom('lan thu hai', d[d['lan2_%d' % T]])
        if ten_ng.startswith('45'):
            print('-- theo BTC')
            for k in (1, 2, 3):
                tom('ngay thu %d, BTC RSI < 30' % k, d[(d[kc] == k) & (d.btc_rsi < 30)])
                tom('ngay thu %d, BTC RSI >= 30' % k, d[(d[kc] == k) & (d.btc_rsi >= 30)])
            print('-- ngay thu 3 tro di, theo giai doan')
            tom('ngay >= 3, truoc 2024', d[(d[kc] >= 3) & (d.nam < 2024)])
            tom('ngay >= 3, tu 2024', d[(d[kc] >= 3) & (d.nam >= 2024)])
b = t[t.coin == 'BTCUSDT']
print('\n' + '=' * 130 + '\nBTC HIEN TAI: 12 nen ngay gan nhat (ngay dong, gia, RSI, ngay thu may duoi 30 / duoi 20)')
for _, x in b.tail(12).iterrows():
    print('   %s  %7.0f  RSI %4.1f  duoi 30: ngay thu %d | duoi 20: ngay thu %d%s' % (x.luc.date(), x.gia, x.rsi, x.k30, x.k20, '  <- lan thu hai duoi 20' if x.lan2_20 else ''))
print('\nBTC: cac lan "lan thu hai duoi 20" va "ngay thu >= 7 lien tiep duoi 30" trong lich su')
for _, x in b[b.lan2_20 | (b.k30 == 7)].iterrows():
    print('   %s  %7.0f  RSI %4.1f  k30=%d %s | sau 7 ngay %s | 30 ngay %s | day 7 ngay %+5.1f%%' % (
        x.luc.date(), x.gia, x.rsi, x.k30, 'lan 2 duoi 20' if x.lan2_20 else 'ngay thu 7 duoi 30', '  –  ' if pd.isna(x.s7) else '%+5.1f%%' % (x.s7 * 100), '  –  ' if pd.isna(x.s30) else '%+5.1f%%' % (x.s30 * 100), x.day7 * 100 if not pd.isna(x.day7) else float('nan')))
