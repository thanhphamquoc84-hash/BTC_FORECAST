# -*- coding: utf-8 -*-
"""Khi ADX bao TANG: GHEP them cac chi so khac co doan duoc nen ke tiep tang / giam khong?
A) mo hinh ghep tat ca dac diem (hoc truoc 2024, kiem tu 2024): logistic + cay tang cuong.
B) luat ghep 2-3 dieu kien: chon 5 luat tot nhat tren phan hoc, xem con dung o phan kiem khong."""
import itertools
import math
import sys
import warnings
import numpy as np
import pandas as pd
warnings.filterwarnings('ignore')
WT, DB = sys.argv[1], sys.argv[2]
sys.path.insert(0, WT)
from lavita.nghien_cuu import lavita_so_xu_huong as SX
import lavita_adx as AD
from btcf import trend
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score

KH = sys.argv[3].split(',') if len(sys.argv) > 3 else ['1h', '4h', '8h', '1d']
PHI = 0.002
TEN = dict(adx='ADX', adx_doi='ADX đổi 5 nến', di_lech='+DI trừ −DI', tu='số nến đã ở TĂNG', rsi='RSI 14', nen_cuoi='nến vừa đóng', lien_tang='số nến tăng liên tiếp',
           ma50='giá cách MA50', kl='khối lượng', rau_tren='râu trên', dao_dong='dao động', cach_dinh='cách đỉnh 20 nến', btc='BTC ADX', macd='MACD histogram',
           macd_doi='MACD histogram đổi', bb='vị trí trong dải Bollinger', stoch='Stochastic %K', ma20_50='MA20 cách MA50', loi5='lợi 5 nến', btc_nen='nến BTC vừa đóng',
           btc_rsi='RSI của BTC', cach_day='cách đáy 20 nến')


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().values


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
    S = pd.Series
    sig = S(r).rolling(50, min_periods=30).std().values
    tu, lt = np.zeros(len(c)), np.zeros(len(c))
    for i in range(1, len(c)):
        tu[i] = tu[i - 1] + 1 if st[i] == st[i - 1] else 0
        lt[i] = lt[i - 1] + 1 if r[i] > 0 else 0
    ma50, ma20 = S(c).rolling(50).mean().values, S(c).rolling(20).mean().values
    sd20 = S(c).rolling(20).std().values
    tr = np.r_[h[0] - l[0], np.maximum(h[1:] - l[1:], np.maximum(abs(h[1:] - c[:-1]), abs(l[1:] - c[:-1])))] / c
    mh = ema(c, 12) - ema(c, 26)
    mh = (mh - ema(mh, 9)) / c
    hh, ll = S(h).rolling(14).max().values, S(l).rolling(14).min().values
    with np.errstate(divide='ignore', invalid='ignore'):
        f = dict(adx=a, adx_doi=a - np.r_[np.full(5, np.nan), a[:-5]], di_lech=p - m, tu=tu, rsi=rsi(c), nen_cuoi=r / sig, lien_tang=lt, ma50=np.log(c / ma50) / sig,
                 kl=v / S(v).rolling(20).mean().values, rau_tren=(h - np.maximum(o, c)) / (h - l),
                 dao_dong=S(tr).rolling(14).mean().values / S(tr).rolling(100).mean().values,
                 cach_dinh=np.log(S(h).rolling(20).max().values / c) / sig, cach_day=np.log(c / S(l).rolling(20).min().values) / sig,
                 macd=mh / sig, macd_doi=(mh - np.r_[np.nan, mh[:-1]]) / sig, bb=(c - ma20) / (2 * sd20), stoch=100 * (c - ll) / (hh - ll),
                 ma20_50=np.log(ma20 / ma50) / sig, loi5=np.log(c / np.r_[np.full(5, np.nan), c[:-5]]) / sig)
    return st, f, r


coins = SX.ds_coin(DB.replace('/data/btc.sqlite', ''))
gom = {k: [] for k in KH}
btc = {}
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
            btc[key] = pd.DataFrame(dict(btc=st.astype(float), btc_nen=f['nen_cuoi'], btc_rsi=f['rsi']), index=ket)
        for k in ('btc', 'btc_nen', 'btc_rsi'):
            f[k] = btc[key][k].reindex(ket).values
        i = np.where(st[:-1] == 1)[0]
        i = i[i >= 120]
        d = pd.DataFrame({k: f[k][i] for k in f})
        d['sau'] = r[i + 1]
        d['thang'] = np.asarray(ket.year * 12 + ket.month)[i]
        d['kiem'] = np.asarray(ket.year >= 2024)[i]
        d['la_btc'] = s == 'BTCUSDT'
        d['luc'] = np.asarray(ket.as_unit('ms').astype('int64'))[i]
        d['nam'] = np.asarray(ket.year)[i]
        gom[key].append(d.replace([np.inf, -np.inf], np.nan))
    print(s, flush=True, file=sys.stderr)


def tom(ten, chon, kiem, co_so):
    x = kiem.sau.values[chon]
    if len(x) < 30:
        return '%s: quá ít (%d)' % (ten, len(x))
    th = kiem.thang.values[chon]
    thang_hon = np.mean([(x[th == t] > 0).mean() > co_so for t in np.unique(th) if (th == t).sum() >= 10] or [np.nan])
    return '%s: n=%d, nen sau tang %.1f%%, loi TB %+.3f%% (sau phi %+.3f%%), %.0f%% so thang hon muc chung' % (
        ten, len(x), (x > 0).mean() * 100, (np.exp(x).mean() - 1) * 100, (np.exp(x).mean() - 1 - PHI) * 100, thang_hon * 100)


for key in KH:
    d = pd.concat(gom[key], ignore_index=True)
    cot = [c for c in d.columns if c not in ('sau', 'thang', 'kiem', 'la_btc', 'luc', 'nam')]
    hoc, kiem = d[~d.kiem].reset_index(drop=True), d[d.kiem].reset_index(drop=True)
    co_so = (kiem.sau > 0).mean()
    print('\n' + '=' * 110)
    print('KHUNG %s | ADX bao TANG: hoc %d lan, kiem %d lan | nen ke tiep tang: hoc %.1f%%, kiem %.1f%% | loi TB nen sau (kiem) %+.3f%%' % (
        key, len(hoc), len(kiem), (hoc.sau > 0).mean() * 100, co_so * 100, (np.exp(kiem.sau).mean() - 1) * 100))
    # ---------- A. mo hinh ghep tat ca
    tv = hoc[cot].median()
    lo, hi = hoc[cot].quantile(0.01), hoc[cot].quantile(0.99)
    def chuan(p):
        x = p[cot].fillna(tv).clip(lo, hi, axis=1)
        return ((x - hoc[cot].fillna(tv).clip(lo, hi, axis=1).mean()) / hoc[cot].fillna(tv).clip(lo, hi, axis=1).std()).values
    Xh, Xk, yh, yk = chuan(hoc), chuan(kiem), (hoc.sau > 0).values.astype(int), (kiem.sau > 0).values.astype(int)
    for ten_mh, mh in (('Ghep tuyen tinh (logistic)', LogisticRegression(C=0.1, max_iter=300)),
                       ('Ghep phi tuyen (cay tang cuong)', HistGradientBoostingClassifier(max_depth=4, max_iter=150, learning_rate=0.05, min_samples_leaf=max(200, len(hoc) // 400), random_state=1))):
        mh.fit(Xh, yh)
        pk, ph = mh.predict_proba(Xk)[:, 1], mh.predict_proba(Xh)[:, 1]
        print('\nA) %s | do phan biet (AUC, 0,50 = doan mo): hoc %.3f, kiem %.3f' % (ten_mh, roc_auc_score(yh, ph), roc_auc_score(yk, pk)))
        for ten_n, q in (('10%% lan mo hinh cham CAO nhat', 0.9), ('5%% lan cham CAO nhat', 0.95)):
            print('     ' + tom(ten_n % (), pk >= np.quantile(ph, q), kiem, co_so))
        print('     ' + tom('10% lan cham THAP nhat', pk <= np.quantile(ph, 0.1), kiem, co_so))
        if kiem.la_btc.sum() > 200:
            print('     BTC -> ' + tom('10% cao nhat', (pk >= np.quantile(ph, 0.9)) & kiem.la_btc.values, kiem, (kiem.sau[kiem.la_btc] > 0).mean()))
        if 'logistic' in ten_mh:
            hs = sorted(zip(mh.coef_[0], cot), key=lambda z: -abs(z[0]))[:6]
            print('     he so lon nhat: ' + '; '.join('%s %+.2f' % (TEN.get(c, c), w) for w, c in hs))
    # ---------- B. luat ghep 2-3 dieu kien
    dk = {}
    for c in cot:
        if c == 'btc':
            for v, t in ((1, 'BTC cũng báo TĂNG'), (-1, 'BTC báo GIẢM'), (0, 'BTC không rõ')):
                dk[t] = (hoc[c].values == v, kiem[c].values == v)
            continue
        q1, q4 = hoc[c].quantile(0.2), hoc[c].quantile(0.8)
        if q1 == q4:
            continue
        dk['%s THẤP' % TEN.get(c, c)] = (hoc[c].values <= q1, kiem[c].values <= q1)
        dk['%s CAO' % TEN.get(c, c)] = (hoc[c].values >= q4, kiem[c].values >= q4)
    ten_dk = list(dk)
    toi_thieu = max(300, len(hoc) // 150)
    ds = []
    yhb, sh = hoc.sau.values > 0, hoc.sau.values
    for k in (2, 3):
        for to in itertools.combinations(range(len(ten_dk)), k):
            if len({ten_dk[i].rsplit(' ', 1)[0] for i in to}) < k:
                continue
            m = dk[ten_dk[to[0]]][0]
            for i in to[1:]:
                m = m & dk[ten_dk[i]][0]
                if m.sum() < toi_thieu:
                    break
            n = m.sum()
            if n >= toi_thieu:
                ds.append((yhb[m].mean(), n, to))
    ds.sort(reverse=True)
    print('\nB) Luat ghep 2-3 dieu kien: da thu %d luat co >= %d lan o phan hoc. 5 luat TOT NHAT tren phan hoc -> ket qua phan kiem:' % (len(ds), toi_thieu))
    for ty, n, to in ds[:5]:
        mk = dk[ten_dk[to[0]]][1]
        for i in to[1:]:
            mk = mk & dk[ten_dk[i]][1]
        print('   [%s] hoc: n=%d tang %.1f%%' % (' + '.join(ten_dk[i] for i in to), n, ty * 100))
        print('        kiem -> ' + tom('', mk, kiem, co_so))
        g = kiem[mk].groupby('luc').sau.mean()
        print('        so thoi diem khac nhau: %d (trong %d thang) | tinh theo THOI DIEM (moi thoi diem 1 phieu): tang %.1f%%, loi TB %+.3f%% | theo nam: %s' % (
            len(g), kiem[mk].thang.nunique(), (g > 0).mean() * 100, (np.exp(g).mean() - 1) * 100,
            '; '.join('%d: n=%d tang %.0f%% tb %+.2f%%' % (y, len(z), (z.sau > 0).mean() * 100, (np.exp(z.sau).mean() - 1) * 100) for y, z in kiem[mk].groupby('nam'))))
    tb = []
    for ty, n, to in ds[:50]:
        mk = dk[ten_dk[to[0]]][1]
        for i in to[1:]:
            mk = mk & dk[ten_dk[i]][1]
        if mk.sum() >= 50:
            tb.append(((kiem.sau.values[mk] > 0).mean(), ty, np.exp(kiem.sau.values[mk]).mean() - 1))
    if tb:
        print('   50 luat tot nhat phan hoc: trung binh hoc %.1f%% -> kiem %.1f%%; loi TB nen sau o phan kiem %+.3f%%; %d/%d luat co loi sau phi' % (
            np.mean([t[1] for t in tb]) * 100, np.mean([t[0] for t in tb]) * 100, np.mean([t[2] for t in tb]) * 100, sum(t[2] > PHI for t in tb), len(tb)))
