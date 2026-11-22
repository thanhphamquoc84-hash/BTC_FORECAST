# -*- coding: utf-8 -*-
"""Gia tu DINH giam co NHANH hon gia tu DAY di len khong? Nen ngay (va 4h), 46 coin + rieng BTC.
Do tren thang LOG de 2 chieu can nhau: giam 20% <-> tang 25%; giam 30% <-> tang 43%; giam 50% <-> tang 100%.
1. Song zigzag: dinh / day duoc xac nhan khi gia dao chieu du nguong. Moi song: do lon, so ngay, toc do.
2. Thoi gian tu dinh den khi giam du nguong so voi thoi gian tu day den khi tang du nguong.
3. Ngay bien dong lon: so ngay giam manh so voi so ngay tang manh; cac cua so 7 / 30 ngay xau nhat va tot nhat.
4. Dao dong sau ngay giam so voi sau ngay tang."""
import sys
import warnings
import numpy as np
import pandas as pd
warnings.filterwarnings('ignore')
WT, DB = sys.argv[1], sys.argv[2]
sys.path.insert(0, WT)
from lavita.nghien_cuu import lavita_so_xu_huong as SX
from btcf import trend

NGUONG = [(0.2231, 'giảm 20% / tăng 25%'), (0.3567, 'giảm 30% / tăng 43%'), (0.6931, 'giảm 50% / tăng 100%')]


def zigzag(lc, L):
    """lc: log gia dong. -> list (vi tri cuc tri, loai 'dinh'/'day', vi tri XAC NHAN). Cuc tri xac nhan khi gia dao chieu >= L (log)."""
    ra = []
    huong = 0                       # 1 = dang tim dinh (dang len), -1 = dang tim day
    i_max = i_min = 0
    for i in range(1, len(lc)):
        if lc[i] > lc[i_max]:
            i_max = i
        if lc[i] < lc[i_min]:
            i_min = i
        if huong >= 0 and lc[i_max] - lc[i] >= L and i_max > (ra[-1][0] if ra else -1):
            ra.append((i_max, 'dinh', i))
            huong, i_min = -1, i
        elif huong <= 0 and lc[i] - lc[i_min] >= L and i_min > (ra[-1][0] if ra else -1):
            ra.append((i_min, 'day', i))
            huong, i_max = 1, i
    return ra


def song(lc, luc, L):
    z = zigzag(lc, L)
    ds = []
    for (i0, loai0, x0), (i1, loai1, x1) in zip(z[:-1], z[1:]):
        if loai0 == loai1:
            continue
        ds.append(dict(chieu='xuong' if loai0 == 'dinh' else 'len', bat_dau=luc[i0], ket_thuc=luc[i1], ngay=i1 - i0, do_lon=abs(lc[i1] - lc[i0]),
                       ngay_du_nguong=x0 - i0, nam=luc[i0].year, gia0=float(np.exp(lc[i0])), gia1=float(np.exp(lc[i1]))))
    return pd.DataFrame(ds)


def nap(key):
    tf = trend.FRAME_BY_KEY[key]
    ra = {}
    for s in SX.ds_coin(DB.replace('/data/btc.sqlite', '')):
        kl = SX.doc_nen(DB, s)
        if len(kl) < 24 * 400:
            continue
        b = trend.bars(kl, tf)
        ra[s] = (trend.bar_end(b.index, tf), np.log(b.close.values))
    return ra


def tom(ten, x, don_vi):
    if len(x) < 5:
        return '   %-22s %4d song - qua it' % (ten, len(x))
    toc = x.do_lon / x.ngay
    return '   %-22s %4d song | so %s: giua %5.0f, tb %5.0f | do lon (log) giua %.2f | toc do giua %.2f%%/%s | %s de di du nguong: giua %4.0f, tb %5.1f, 25%% nhanh nhat <= %.0f' % (
        ten, len(x), don_vi, x.ngay.median(), x.ngay.mean(), x.do_lon.median(), toc.median() * 100, don_vi, don_vi, x.ngay_du_nguong.median(), x.ngay_du_nguong.mean(), x.ngay_du_nguong.quantile(0.25))


for key, don_vi in (('1d', 'ngày'), ('4h', 'nến 4h')):
    dl = nap(key)
    print('\n' + '#' * 140 + '\nKHUNG %s | %d coin' % (key, len(dl)))
    for L, ten_L in NGUONG:
        tat = []
        for s, (luc, lc) in dl.items():
            x = song(lc, luc, L)
            if len(x):
                x['coin'] = s
                tat.append(x)
        t = pd.concat(tat, ignore_index=True)
        print('\n== 1+2. SONG voi nguong dao chieu %s' % ten_L)
        for ten_n, d in (('45 coin', t[t.coin != 'BTCUSDT']), ('BTC', t[t.coin == 'BTCUSDT'])):
            for ch, ten_c in (('xuong', 'TU DINH XUONG'), ('len', 'TU DAY LEN')):
                print(tom('%s %s' % (ten_n, ten_c), d[d.chieu == ch], don_vi))
            a, b_ = d[d.chieu == 'xuong'], d[d.chieu == 'len']
            if len(a) >= 5 and len(b_) >= 5:
                print('      => ty so (len / xuong): so %s cua ca song %.2f lan | thoi gian di du nguong %.2f lan | toc do xuong / toc do len %.2f lan' % (
                    don_vi, b_.ngay.median() / a.ngay.median(), b_.ngay_du_nguong.median() / max(a.ngay_du_nguong.median(), 1e-9),
                    (a.do_lon / a.ngay).median() / (b_.do_lon / b_.ngay).median()))
        d = t[t.coin != 'BTCUSDT']
        print('   theo giai doan (45 coin), thoi gian di du nguong giua [xuong / len]: ' + ' | '.join(
            '%s: %.0f / %.0f (%d / %d song)' % (ten_g, g[g.chieu == 'xuong'].ngay_du_nguong.median(), g[g.chieu == 'len'].ngay_du_nguong.median(), (g.chieu == 'xuong').sum(), (g.chieu == 'len').sum())
            for ten_g, g in (('truoc 2022', d[d.nam < 2022]), ('2022-2023', d[(d.nam >= 2022) & (d.nam < 2024)]), ('tu 2024', d[d.nam >= 2024]))))
        co = d.groupby('coin').apply(lambda g: g[g.chieu == 'len'].ngay_du_nguong.median() / max(g[g.chieu == 'xuong'].ngay_du_nguong.median(), 1e-9) if (g.chieu == 'len').sum() >= 3 and (g.chieu == 'xuong').sum() >= 3 else np.nan).dropna()
        print('   tung coin: %d/%d coin co "tu dinh xuong du nguong" NHANH hon "tu day len du nguong" (ty so giua %.2f)' % ((co > 1).sum(), len(co), co.median()))
        if L == NGUONG[-1][0] and key == '1d':
            print('   BTC - tung song voi nguong %s:' % ten_L)
            for _, x in t[t.coin == 'BTCUSDT'].iterrows():
                print('      %-5s %s -> %s | %7.0f -> %7.0f | %+7.1f%% | %4d ngay | %d ngay dau da di du nguong' % (
                    'XUONG' if x.chieu == 'xuong' else 'LEN', x.bat_dau.date(), x.ket_thuc.date(), x.gia0, x.gia1, (x.gia1 / x.gia0 - 1) * 100, x.ngay, x.ngay_du_nguong))
    if key != '1d':
        continue
    print('\n== 3. NGAY BIEN DONG LON (nen ngay, thang log: -10% log ~ giam 9,5%; +10% log ~ tang 10,5%)')
    for ten_n, ds in (('45 coin', [v for k, v in dl.items() if k != 'BTCUSDT']), ('BTC', [dl['BTCUSDT']])):
        r = np.concatenate([np.diff(lc) for _, lc in ds])
        r7 = np.concatenate([lc[7:] - lc[:-7] for _, lc in ds])
        r30 = np.concatenate([lc[30:] - lc[:-30] for _, lc in ds])
        print('   %-8s %d ngay | giam >5%%: %d ngay, tang >5%%: %d | giam >10%%: %d, tang >10%%: %d | giam >20%%: %d, tang >20%%: %d | ngay xau nhat %+.0f%%, tot nhat %+.0f%% | do lech (skew) %+.2f' % (
            ten_n, len(r), (r < -0.05).sum(), (r > 0.05).sum(), (r < -0.10).sum(), (r > 0.10).sum(), (r < -0.20).sum(), (r > 0.20).sum(),
            (np.exp(r.min()) - 1) * 100, (np.exp(r.max()) - 1) * 100, pd.Series(r).skew()))
        for ten_w, w in (('7 ngay', r7), ('30 ngay', r30)):
            q = np.quantile(w, [0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99])
            print('      cua so %-7s (log): 1%% xau nhat %+.2f | 5%% xau %+.2f | giua %+.3f | 5%% tot %+.2f | 1%% tot nhat %+.2f || doi sang %%: 1%% xau %+.0f%%, 5%% xau %+.0f%%, 5%% tot %+.0f%%, 1%% tot %+.0f%%' % (
                ten_w, q[0], q[1], q[3], q[5], q[6], (np.exp(q[0]) - 1) * 100, (np.exp(q[1]) - 1) * 100, (np.exp(q[5]) - 1) * 100, (np.exp(q[6]) - 1) * 100))
    print('\n== 4. DAO DONG NGAY HOM SAU (|loi| trung binh) sau ngay GIAM manh so voi sau ngay TANG manh cung co')
    for ten_n, ds in (('45 coin', [v for k, v in dl.items() if k != 'BTCUSDT']), ('BTC', [dl['BTCUSDT']])):
        a, b_ = [], []
        for _, lc in ds:
            r = np.diff(lc)
            a.append(np.c_[r[:-1], np.abs(r[1:]), r[1:]])
        x = np.concatenate(a)
        for lo, hi in ((0.03, 0.06), (0.06, 0.10), (0.10, 9)):
            g, t_ = x[(x[:, 0] <= -lo) & (x[:, 0] > -hi)], x[(x[:, 0] >= lo) & (x[:, 0] < hi)]
            print('   %-8s ngay bien dong %2.0f-%s%%: sau ngay GIAM: |loi| hom sau %.2f%%, hom sau tang %2.0f%% so lan, tb %+.2f%% (%d ngay) | sau ngay TANG: %.2f%%, %2.0f%%, %+.2f%% (%d ngay)' % (
                ten_n, lo * 100, '%.0f' % (hi * 100) if hi < 1 else '+', g[:, 1].mean() * 100, (g[:, 2] > 0).mean() * 100, g[:, 2].mean() * 100, len(g),
                t_[:, 1].mean() * 100, (t_[:, 2] > 0).mean() * 100, t_[:, 2].mean() * 100, len(t_)))
