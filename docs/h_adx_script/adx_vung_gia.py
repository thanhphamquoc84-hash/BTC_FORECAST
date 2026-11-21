# -*- coding: utf-8 -*-
"""ADX x VUNG GIA: o moi nen khung (ngay / 4 gio) vua dong, biet ADX cua coin + ADX cua BTC + vung gia thong ke 70% cua khung toi.
Thu cac cach vao (mua ngay / dat mua san o can duoi vung) x cach ra (ban cuoi khung / dat ban san o giua, can tren vung), mo phong bang nen 1 gio.
Phi 0,2% moi vong. Dem theo THOI DIEM (nhieu coin cung luc = 1 phieu). Chon tren phan truoc 2024, bao ket qua phan tu 2024."""
import json
import sys
import numpy as np
import pandas as pd
WT, DB = sys.argv[1], sys.argv[2]
sys.path.insert(0, WT)
from lavita.nghien_cuu import lavita_so_xu_huong as SX
import lavita_adx as AD
import lavita_bien_do as BD
from btcf import trend

PHI = 0.002
GIO = 3600 * 1000
TK = json.load(open(WT + '/thong_ke/bien_do.json', encoding='utf-8'))
TEN_ST = {1: 'TĂNG', -1: 'GIẢM', 0: 'KHÔNG RÕ', 9: 'bất kỳ'}
VAO = [('ngay', 'mua ngay ở giá đóng'), ('d70', 'đặt mua ở cận dưới vùng giá đóng 70%'), ('b50', 'đặt mua ở cận dưới biên độ 50%'), ('b70', 'đặt mua ở cận dưới biên độ 70%')]
RA = [('cuoi', 'bán cuối khung'), ('giua', 'đặt bán ở giá đóng cũ (giữa vùng)'), ('t70', 'đặt bán ở cận trên vùng giá đóng 70%'), ('bt70', 'đặt bán ở cận trên biên độ 70%')]


def mo_phong(hi, lo, cl, c0, gia_vao, gia_ra):
    """hi/lo/cl: [n, H] cac nen 1 gio cua khung toi. gia_vao None = mua ngay o c0. gia_ra None = ban cuoi khung. -> (khop, loi sau phi)."""
    n, H = hi.shape
    gio = np.arange(H)[None, :]
    if gia_vao is None:
        khop, k, vao = np.ones(n, bool), np.full(n, -1), c0
    else:
        m = lo <= gia_vao[:, None]
        khop, k, vao = m.any(1), m.argmax(1), gia_vao
    ban = cl[:, -1].copy()
    if gia_ra is not None:
        t = (hi >= gia_ra[:, None]) & (gio > k[:, None])          # chi tinh chot loi tu nen SAU nen khop (than trong)
        ban = np.where(t.any(1), gia_ra, ban)
    return khop, ban / vao - 1 - PHI


coins = SX.ds_coin(DB.replace('/data/btc.sqlite', ''))
for key in sys.argv[3].split(','):
    tf = trend.FRAME_BY_KEY[key]
    H = tf.bar_h
    hs70, hs50, g = TK['he_so'][key]['70'], TK['he_so'][key]['50'], BD.g_cua(TK, key)
    dong, btc = [], None
    for s in coins:
        kl = SX.doc_nen(DB, s)
        if len(kl) < 24 * 400:
            continue
        b = trend.bars(kl, tf)
        if len(b) < 300:
            continue
        a, p, m = (np.array(x) for x in AD.adx_day(list(b.high.values), list(b.low.values), list(b.close.values)))
        st = np.where((a > 25) & (p > m), 1, np.where((a > 25) & (m > p), -1, 0))
        st[:42] = 0
        ket = trend.bar_end(b.index, tf).as_unit('ms').astype('int64')
        st = pd.Series(st[60:], index=ket[60:])
        if s == 'BTCUSDT':
            btc = st
            continue
        t = kl.index.as_unit('ms').astype('int64').values
        h, l, c = kl.high.values, kl.low.values, kl.close.values
        sg = BD.sigma_hc_np(c, g) * np.sqrt(H)
        vt = pd.Series(np.arange(len(t)), index=t + GIO)                        # gio DONG nen 1 gio -> vi tri
        i = vt.reindex(st.index).values
        ok = np.isfinite(i)
        i, stc, luc = i[ok].astype(int), st.values[ok], st.index.values[ok]
        ok = (i >= BD.CUA_SO_TV) & (i + H < len(t))
        i, stc, luc = i[ok], stc[ok], luc[ok]
        ok = (t[i + H] - t[i] == H * GIO) & np.isfinite(sg[i]) & (sg[i] > 0)   # khung toi khong thieu nen
        i, stc, luc = i[ok], stc[ok], luc[ok]
        w = i[:, None] + 1 + np.arange(H)[None, :]
        hi, lo, cl, c0, s0 = h[w], l[w], c[w], c[i], sg[i]
        muc = dict(d70=c0 * (1 + hs70['Zd'] * s0), b50=c0 * (1 - hs50['B'] * s0), b70=c0 * (1 - hs70['B'] * s0),
                   giua=c0, t70=c0 * (1 + hs70['Zt'] * s0), bt70=c0 * (1 + hs70['A'] * s0))
        sb = btc.reindex(luc).values
        for v, _ in VAO:
            for r, _ in RA:
                if v == 'ngay' and r == 'giua':
                    continue
                khop, loi = mo_phong(hi, lo, cl, c0, None if v == 'ngay' else muc[v], None if r == 'cuoi' else muc[r])
                dong.append(pd.DataFrame(dict(cl='%s|%s' % (v, r), st=stc, btc=sb, luc=luc, khop=khop, loi=np.where(khop, loi, np.nan))))
        print(s, flush=True, file=sys.stderr)
    d = pd.concat(dong, ignore_index=True).dropna(subset=['btc'])
    d['nam'] = pd.to_datetime(d.luc, unit='ms').dt.year
    d['kiem'] = d.nam >= 2024
    print('\n' + '=' * 110 + '\nKHUNG %s (%d gio) | %d quyet dinh x coin | vung gia: g=%.2f, he so 70%%: dong %.2f..%.2f, bien do -%.2f..+%.2f (lan sigma)' % (
        key, H, len(d) // (len(VAO) * len(RA) - 1), g, hs70['Zd'], hs70['Zt'], hs70['B'], hs70['A']))

    def do(x):
        """-> (so thoi diem co lenh khop, ty le khop, thang %, loi tb theo thoi diem, loi tb theo lan)"""
        k = x[x.khop]
        if len(k) < 30:
            return None
        gm = k.groupby('luc').loi.mean()
        return len(gm), x.khop.mean(), (gm > 0).mean(), gm.mean(), k.loi.mean()

    kq = []
    for cl, x in d.groupby('cl'):
        for sc in (9, 1, 0, -1):
            for sb_ in (9, 1, 0, -1):
                y = x[((x.st == sc) | (sc == 9)) & ((x.btc == sb_) | (sb_ == 9))]
                a, b_ = do(y[~y.kiem]), do(y[y.kiem])
                if a and b_:
                    kq.append((cl, sc, sb_, a, b_))
    ten = lambda cl: '%s -> %s' % (dict(VAO)[cl.split('|')[0]], dict(RA)[cl.split('|')[1]])      # noqa: E731
    fm = lambda z: '%4d td, khop %3.0f%%, thang %2.0f%%, tb %+.2f%% (theo lan %+.2f%%)' % (z[0], z[1] * 100, z[2] * 100, z[3] * 100, z[4] * 100)   # noqa: E731
    print('\n-- 1. KHONG LOC (moi coin, moi luc): hoc | kiem')
    for cl, sc, sb_, a, b_ in kq:
        if sc == 9 and sb_ == 9:
            print('   %-78s | %s | %s' % (ten(cl), fm(a), fm(b_)))
    print('\n-- 2. THEO ADX CUA COIN (BTC bat ky), 4 cach tieu bieu: loi tb theo thoi diem, hoc / kiem')
    for cl in ('ngay|cuoi', 'd70|cuoi', 'd70|giua', 'b70|giua', 'b70|cuoi', 'd70|t70'):
        print('   %-78s | ' % ten(cl) + ' | '.join('%s: %+.2f%% / %+.2f%%' % (TEN_ST[sc], a[3] * 100, b_[3] * 100) for c2, sc, sb_, a, b_ in kq if c2 == cl and sb_ == 9))
    print('\n-- 3. THEO ADX CUA BTC (coin bat ky), cung 4 cach')
    for cl in ('ngay|cuoi', 'd70|cuoi', 'd70|giua', 'b70|giua', 'b70|cuoi', 'd70|t70'):
        print('   %-78s | ' % ten(cl) + ' | '.join('%s: %+.2f%% / %+.2f%%' % (TEN_ST[sb_], a[3] * 100, b_[3] * 100) for c2, sc, sb_, a, b_ in kq if c2 == cl and sc == 9))
    tot = sorted([r for r in kq if r[3][0] >= 150 and r[4][0] >= 60], key=lambda r: -r[3][3])
    print('\n-- 4. 12 TO HOP TOT NHAT TREN PHAN HOC (>=150 thoi diem hoc) -> ket qua phan kiem')
    for cl, sc, sb_, a, b_ in tot[:12]:
        print('   [coin %s, BTC %s] %s\n        hoc : %s\n        kiem: %s' % (TEN_ST[sc], TEN_ST[sb_], ten(cl), fm(a), fm(b_)))
    duong = [r for r in tot if r[3][3] > 0]
    print('\n   Trong %d to hop co loi o phan hoc: %d con loi o phan kiem; trung binh hoc %+.2f%% -> kiem %+.2f%%' % (
        len(duong), sum(r[4][3] > 0 for r in duong), np.mean([r[3][3] for r in duong]) * 100 if duong else 0, np.mean([r[4][3] for r in duong]) * 100 if duong else 0))
    print('\n-- 5. THEO NAM cho 3 to hop dau bang (loi tb theo thoi diem, so thoi diem)')
    for cl, sc, sb_, a, b_ in tot[:3]:
        y = d[(d.cl == cl) & ((d.st == sc) | (sc == 9)) & ((d.btc == sb_) | (sb_ == 9)) & d.khop]
        print('   [coin %s, BTC %s] %s: ' % (TEN_ST[sc], TEN_ST[sb_], ten(cl)) + ' | '.join('%d: %+.2f%% (%d)' % (n, z.groupby('luc').loi.mean().mean() * 100, z.luc.nunique()) for n, z in y.groupby('nam')))
    print('\n-- 6. KIEM KY 5 UNG VIEN: theo nam (so lan / thang / tb THEO LAN / tb theo thoi diem) + rui ro o phan kiem')
    for cl, sc, sb_ in (('b70|cuoi', 9, 9), ('b70|cuoi', 9, 1), ('b70|giua', 1, 1), ('b70|cuoi', 9, 0), ('b50|cuoi', 9, 9), ('d70|cuoi', 9, 9)):
        y = d[(d.cl == cl) & ((d.st == sc) | (sc == 9)) & ((d.btc == sb_) | (sb_ == 9)) & d.khop]
        print('   [coin %s, BTC %s] %s' % (TEN_ST[sc], TEN_ST[sb_], ten(cl)))
        print('      ' + ' | '.join('%d: %d lan, %.0f%%, %+.2f%%, %+.2f%%' % (n, len(z), (z.loi > 0).mean() * 100, z.loi.mean() * 100, z.groupby('luc').loi.mean().mean() * 100) for n, z in y.groupby('nam')))
        k = y[y.kiem]
        dem = k.groupby('luc').loi.agg(['size', 'mean'])
        dong_ = dem[dem['size'] >= 10]
        print('      kiem: %d lan trong %d ngay | giua %+.2f%% | 5%% te nhat <= %+.1f%% | te nhat %+.1f%% | ngay co >=10 coin khop: %d ngay, tb %+.2f%%, ngay te nhat %+.1f%% | ngay 1-3 coin khop: %d ngay, tb %+.2f%%' % (
            len(k), len(dem), k.loi.median() * 100, k.loi.quantile(0.05) * 100, k.loi.min() * 100, len(dong_), dong_['mean'].mean() * 100 if len(dong_) else 0,
            dong_['mean'].min() * 100 if len(dong_) else 0, (dem['size'] <= 3).sum(), dem[dem['size'] <= 3]['mean'].mean() * 100))
