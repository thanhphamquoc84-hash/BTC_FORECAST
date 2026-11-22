# -*- coding: utf-8 -*-
"""NGHIEN CUU RSI (22/11/2026). 45 coin (khong tinh BTC) + rieng BTC, khung 1h / 4h / 8h / 1 ngay, chi nen da dong.
A. Theo MUC RSI(14): 8 nhom -> nen ke tiep / N nen sau tang bao nhieu % so lan, loi tb.
B. Theo SU KIEN (lan dau sau quang yen): RSI xuong duoi 30 / 20, len tren 70 / 80, thoat len khoi 30, roi xuong khoi 70, cat len / cat xuong 50.
C. Su kien x XU HUONG (ADX cua coin, ADX cua BTC).
D. Chu ky RSI 7 / 14 / 21.
Dem theo THOI DIEM (nhieu coin cung luc = 1 phieu) va theo LAN. Hoc truoc 2024 / kiem tu 2024. Phi 0,2% cho cot 'sau phi'."""
import sys
import numpy as np
import pandas as pd
WT, DB = sys.argv[1], sys.argv[2]
sys.path.insert(0, WT)
from lavita.nghien_cuu import lavita_so_xu_huong as SX
import lavita_adx as AD
from btcf import trend

PHI = 0.002
KH = sys.argv[3].split(',') if len(sys.argv) > 3 else ['1h', '4h', '8h', '1d']
SAU = {'1h': (1, 4, 24), '4h': (1, 6, 18), '8h': (1, 3, 9), '1d': (1, 3, 7)}
YEN = {'1h': 24, '4h': 12, '8h': 9, '1d': 7}
NHOM = [0, 20, 30, 40, 50, 60, 70, 80, 100.01]
TEN_NHOM = ['<20', '20-30', '30-40', '40-50', '50-60', '60-70', '70-80', '>80']
TEN_ST = {1: 'TĂNG', 0: 'KHÔNG RÕ', -1: 'GIẢM'}


def rsi(c, n=14):
    d = np.diff(c, prepend=c[0])
    up = pd.Series(np.clip(d, 0, None)).ewm(alpha=1 / n, adjust=False).mean().values
    dn = pd.Series(np.clip(-d, 0, None)).ewm(alpha=1 / n, adjust=False).mean().values
    with np.errstate(divide='ignore', invalid='ignore'):
        r = np.nan_to_num(100 - 100 / (1 + up / dn), nan=50.0)
    r[:5 * n] = np.nan
    return r


def lan_dau(m, yen):
    """m: mang bool. -> True o vi tri m dung va `yen` nen truoc do khong dung."""
    truoc = pd.Series(m.astype(float)).rolling(yen).sum().shift(1).fillna(1).values
    return m & (truoc == 0)


def su_kien(r, yen):
    p = np.r_[np.nan, r[:-1]]
    return dict(xuong_30=lan_dau(r < 30, yen), xuong_20=lan_dau(r < 20, yen), len_70=lan_dau(r > 70, yen), len_80=lan_dau(r > 80, yen),
                thoat_30=(p < 30) & (r >= 30), roi_70=(p > 70) & (r <= 70), cat_len_50=lan_dau((p < 50) & (r >= 50), yen), cat_xuong_50=lan_dau((p > 50) & (r <= 50), yen))


TEN_SK = dict(xuong_30='RSI xuống dưới 30', xuong_20='RSI xuống dưới 20', len_70='RSI lên trên 70', len_80='RSI lên trên 80', thoat_30='RSI thoát lên khỏi 30',
              roi_70='RSI rơi xuống khỏi 70', cat_len_50='RSI cắt lên 50', cat_xuong_50='RSI cắt xuống 50')

coins = SX.ds_coin(DB.replace('/data/btc.sqlite', ''))
for key in KH:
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
        ket = trend.bar_end(b.index, tf)
        r14 = rsi(c)
        d = pd.DataFrame(dict(coin=s, luc=ket, nam=ket.year, rsi=r14, r7=rsi(c, 7), r21=rsi(c, 21), st=st))
        for N in SAU[key]:
            d['s%d' % N] = np.r_[np.log(c[N:] / c[:-N]), np.full(N, np.nan)]
        for k, v in su_kien(r14, YEN[key]).items():
            d[k] = v
        for n in (7, 21):
            d['x30_%d' % n] = su_kien(d['r%d' % n].values, YEN[key])['xuong_30']
        if s == 'BTCUSDT':
            btc = d.set_index('luc')[['st', 'rsi']].rename(columns=dict(st='btc', rsi='btc_rsi'))
        d = d.join(btc, on='luc')
        ds.append(d.iloc[120:])
        print(s, flush=True, file=sys.stderr)
    tat = pd.concat(ds, ignore_index=True).dropna(subset=['rsi'])
    N1, N2, N3 = SAU[key]

    def do(x, N, phi=False):
        """-> (so lan, so thoi diem, % tang theo thoi diem, loi tb theo thoi diem, loi tb theo lan)"""
        x = x.dropna(subset=['s%d' % N])
        if len(x) < 30:
            return None
        g = x.groupby('luc')['s%d' % N].mean()
        tru = PHI if phi else 0.0
        return len(x), len(g), (g > 0).mean() * 100, (np.exp(g).mean() - 1 - tru) * 100, (np.exp(x['s%d' % N]).mean() - 1 - tru) * 100

    fm = lambda z: '–' if z is None else '%.0f%% %+.2f%%' % (z[2], z[3])      # noqa: E731
    for ten_nguon, d in (('45 COIN (khong tinh BTC)', tat[tat.coin != 'BTCUSDT']), ('RIENG BTC', tat[tat.coin == 'BTCUSDT'])):
        hoc, kiem = d[d.nam < 2024], d[d.nam >= 2024]
        print('\n' + '=' * 120 + '\nKHUNG %s | %s | %d nen | moi o: %% thoi diem gia tang, loi tb (chua tru phi) | hoc / kiem' % (key, ten_nguon, len(d)))
        print('\nA. THEO MUC RSI(14)                |   so lan (kiem) |  %d nen sau            |  %d nen sau            |  %d nen sau' % (N1, N2, N3))
        for i, ten in enumerate(TEN_NHOM):
            mh, mk = (hoc.rsi >= NHOM[i]) & (hoc.rsi < NHOM[i + 1]), (kiem.rsi >= NHOM[i]) & (kiem.rsi < NHOM[i + 1])
            print('   RSI %-6s                      | %8d        | ' % (ten, mk.sum()) + ' | '.join('%s / %s' % (fm(do(hoc[mh], N)), fm(do(kiem[mk], N))) for N in (N1, N2, N3)))
        print('   moi luc                         | %8d        | ' % len(kiem) + ' | '.join('%s / %s' % (fm(do(hoc, N)), fm(do(kiem, N))) for N in (N1, N2, N3)))
        print('\nB. THEO SU KIEN (lan dau sau %d nen yen) | so lan / thoi diem (kiem) | %d nen sau | %d nen sau | %d nen sau | %d nen sau: loi tb THEO LAN sau phi (hoc / kiem)' % (YEN[key], N1, N2, N3, N3))
        for k, ten in TEN_SK.items():
            z = do(kiem[kiem[k]], N3, True)
            zh = do(hoc[hoc[k]], N3, True)
            print('   %-26s | %6d / %5d | ' % (ten, kiem[k].sum(), kiem[kiem[k]].luc.nunique()) + ' | '.join('%s / %s' % (fm(do(hoc[hoc[k]], N)), fm(do(kiem[kiem[k]], N))) for N in (N1, N2, N3))
                  + ' | %s / %s' % ('–' if zh is None else '%+.2f%%' % zh[4], '–' if z is None else '%+.2f%%' % z[4]))
        if ten_nguon.startswith('45'):
            print('\nC. SU KIEN x XU HUONG - %d nen sau, hoc / kiem (%% thoi diem tang, loi tb chua phi; so thoi diem kiem)' % N3)
            for k in ('xuong_30', 'xuong_20', 'thoat_30', 'len_70', 'len_80', 'roi_70'):
                for cot, ten_cot in (('st', 'ADX coin'), ('btc', 'ADX BTC')):
                    print('   %-24s theo %-8s | ' % (TEN_SK[k], ten_cot) + ' | '.join(
                        '%s: %s / %s (%d)' % (TEN_ST[v], fm(do(hoc[hoc[k] & (hoc[cot] == v)], N3)), fm(do(kiem[kiem[k] & (kiem[cot] == v)], N3)), kiem[kiem[k] & (kiem[cot] == v)].luc.nunique())
                        for v in (1, 0, -1)))
            print('\nD. CHU KY RSI - "RSI xuong duoi 30" voi chu ky 7 / 14 / 21, %d nen sau, hoc / kiem' % N3)
            for cot, ten_cot in (('x30_7', 'RSI 7'), ('xuong_30', 'RSI 14'), ('x30_21', 'RSI 21')):
                print('   %-8s | so lan kiem %6d | %s / %s' % (ten_cot, kiem[cot].sum(), fm(do(hoc[hoc[cot]], N3)), fm(do(kiem[kiem[cot]], N3))))
            print('\nE. THEO NAM - "RSI xuong duoi 30" va "RSI xuong duoi 20", %d nen sau: loi tb THEO LAN sau phi (so lan)' % N3)
            for k in ('xuong_30', 'xuong_20'):
                print('   %-20s | ' % TEN_SK[k] + ' | '.join('%d: %+.2f%% (%d)' % (n, (np.exp(z['s%d' % N3].dropna()).mean() - 1 - PHI) * 100, len(z)) for n, z in d[d[k]].groupby('nam') if len(z) >= 20))
