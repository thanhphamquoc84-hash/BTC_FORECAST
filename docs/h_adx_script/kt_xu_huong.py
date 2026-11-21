# -*- coding: utf-8 -*-
"""Kiem tra doc lap phan xu huong (chi doc)."""
import json, sqlite3, sys, time
import numpy as np, pandas as pd
GOC = sys.argv[1]
sys.path.insert(0, GOC)
from btcf import trend

c = sqlite3.connect('file:%s/data/btc.sqlite?mode=ro' % GOC.replace('\\', '/'), uri=True)
ht = json.load(open(GOC + '/reports/xu_huong_hien_tai.json', encoding='utf-8'))
print('bay gio', time.strftime('%d/%m %H:%M'), '| file tao luc', pd.Timestamp(ht['tao_luc'], unit='ms'), '| du lieu den', pd.Timestamp(ht['du_lieu_den'], unit='ms'))


def nen(sym):
    d = pd.read_sql_query("SELECT open_time, open, high, low, close, volume FROM klines WHERE symbol=? AND interval='1h' ORDER BY open_time", c, params=(sym,))
    d.index = pd.to_datetime(d.pop('open_time'), unit='ms')
    return d


kl = nen('BTCUSDT')
print('BTC nen 1h:', len(kl), kl.index[0], '->', kl.index[-1], '| thieu gio:', int((kl.index[-1] - kl.index[0]) / pd.Timedelta(hours=1)) + 1 - len(kl), '| trung:', int(kl.index.duplicated().sum()))
# cat du lieu den dung thoi diem file duoc tao
kl0 = kl[kl.index < pd.Timestamp(ht['du_lieu_den'], unit='ms')] if kl.index[-1] >= pd.Timestamp(ht['du_lieu_den'], unit='ms') else kl
print('nen cuoi dung de so:', kl0.index[-1], 'dong', kl0.close.iloc[-1])

# ---- 1. tinh lai DOC LAP (khong dung btcf.trend) MA + dong luong + gop nen ----
QT = {'1h': None, '4h': '4h', '8h': '8h', '1d': '1D', '1w': 'W-MON', '1m': 'MS'}
MA = {'1h': 50, '4h': 50, '8h': 50, '1d': 50, '1w': 50, '1m': 12}
GIO = {'1h': 1, '4h': 4, '8h': 8, '1d': 24, '1w': 168}
print('\n1) TINH LAI DOC LAP cho BTC (gop nen bang groupby, khong dung resample cua phan mem)')
for k in QT:
    t = kl0.index
    if k == '1m':
        nhom = t.to_period('M').to_timestamp()
    elif k == '1w':
        nhom = (t - pd.to_timedelta(t.dayofweek, unit='D')).normalize()
    else:
        nhom = t.floor('%dh' % GIO[k])
    g = kl0.groupby(nhom).agg(open=('open', 'first'), high=('high', 'max'), low=('low', 'min'), close=('close', 'last'), n=('close', 'size'))
    # bo nen chua dong
    if k == '1m':
        ket = g.index + pd.offsets.MonthBegin(1)
    else:
        ket = g.index + pd.Timedelta(hours=GIO[k])
    g = g[ket <= kl0.index[-1] + pd.Timedelta(hours=1)]
    cl = g.close.values
    m = MA[k]
    ma = cl[-m:].mean()
    sl = max(3, m // 10)
    ma_truoc = cl[-m - sl:-sl].mean()
    look = max(2, m // 2)
    mom = np.log(cl[-1] / cl[-1 - look])
    lr = np.diff(np.log(cl))
    sig = lr[-m:].std(ddof=1)
    dz = 0.25 * sig * np.sqrt(look)
    s_ma = 1 if cl[-1] > ma and ma > ma_truoc else -1 if cl[-1] < ma and ma < ma_truoc else 0
    s_mom = 1 if mom > dz else -1 if mom < -dz else 0
    p = ht['coin']['BTCUSDT'][k]
    ok = abs(p['close'] - cl[-1]) < 1e-6 and abs(p['ma'] - ma) < 1e-6 * ma and p['parts'][1] == s_ma and p['parts'][2] == s_mom and abs(p['mom'] - mom) < 1e-9
    print(' %-2s nen cuoi mo %s (%d gio) | dong %.2f/%.2f | MA %.1f/%.1f | MA %+d/%+d | dong luong %+.4f nguong %.4f -> %+d/%+d | %s' % (
        k, g.index[-1], g.n.iloc[-1], cl[-1], p['close'], ma, p['ma'], s_ma, p['parts'][1], mom, dz, s_mom, p['parts'][2], 'KHOP' if ok else 'LECH'))

# ---- 2. cau truc dinh day: in 3 dinh / 3 day gan nhat cho BTC de doc bang mat ----
print('\n2) CAU TRUC DINH-DAY BTC')
for tf in trend.FRAMES:
    a = trend.analyze(trend.tail_for(kl0, tf), tf)
    b = trend.bars(trend.tail_for(kl0, tf), tf)
    ph, pl = trend._pivots(b.high.values, b.low.values, tf.k)
    n = len(b)
    ph = [i for i in ph if i + tf.k <= n - 1][-3:]
    pl = [i for i in pl if i + tf.k <= n - 1][-3:]
    print(' %-2s dong %.0f | dinh: %s | day: %s | cau truc %+d' % (tf.key, b.close.iloc[-1],
          ', '.join('%.0f(%s)' % (b.high.iloc[i], b.index[i].strftime('%d/%m %Hh')) for i in ph),
          ', '.join('%.0f(%s)' % (b.low.iloc[i], b.index[i].strftime('%d/%m %Hh')) for i in pl), int(a.s_struct.iloc[-1])))

# ---- 3. ban nhanh (cat lich su) co khac ban day du khong; va file co khop tinh lai khong ----
print('\n3) BAN NHANH (dang chay moi gio) so voi BAN DAY DU lich su, 9 coin x 6 khung')
syms = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'XRPUSDT', 'ZECUSDT', 'LINKUSDT', 'STXUSDT', 'DOGEUSDT']
lech = []
tong = 0
for s in syms:
    k1 = nen(s)
    nhanh = trend.current(k1, trend.FRAMES, fast=True)
    day = trend.current(k1, trend.FRAMES, fast=False)
    for k in nhanh:
        tong += 1
        if nhanh[k]['state'] != day[k]['state'] or nhanh[k]['parts'] != day[k]['parts']:
            lech.append((s, k, nhanh[k]['parts'], day[k]['parts']))
print(' so o:', tong, '| lech:', len(lech), lech)

# ---- 4. khong nhin truoc: trang thai tai nen j co doi khi them du lieu sau do khong ----
print('\n4) KHONG NHIN TRUOC (BTC): cat du lieu tai 40 thoi diem ngau nhien, so voi ban tinh tren ca lich su')
r = np.random.default_rng(3)
for tf in trend.FRAMES[:5]:
    kk = trend.tail_for(kl0, tf, 900)
    full = trend.analyze(kk, tf)
    sai = 0
    for cut in r.integers(len(kk) // 2, len(kk) - 1, 40):
        a = trend.analyze(kk.iloc[:cut], tf)
        if a.empty:
            continue
        t = a.index[-1]
        if int(a.state.iloc[-1]) != int(full.state.loc[t]):
            sai += 1
    print(' %-2s sai %d/40' % (tf.key, sai))

# ---- 5. nen cuoi trong DB da dong chua ----
print('\n5) Nen 1h cuoi trong DB mo luc', kl.index[-1], 'UTC; bay gio UTC', pd.Timestamp.utcnow().strftime('%Y-%m-%d %H:%M'))
