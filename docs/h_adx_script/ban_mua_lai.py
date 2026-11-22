# -*- coding: utf-8 -*-
"""CHIEN LUOC TRON VEN cho BTC (nen ngay): dang giu -> BAN theo 1 quy tac di sau gia; dang dung ngoai -> MUA LAI theo 1 quy tac. So voi GIU SUOT.
Khop o gia DONG nen ngay co tin hieu, phi 0,1% moi lan mua / ban. Chon to hop tren phan truoc 2024, bao ket qua phan tu 2024 va ca lich su."""
import sys
import warnings
import numpy as np
import pandas as pd
warnings.filterwarnings('ignore')
WT, DB = sys.argv[1], sys.argv[2]
COIN = sys.argv[3] if len(sys.argv) > 3 else 'BTCUSDT'
sys.path.insert(0, WT)
from lavita.nghien_cuu import lavita_so_xu_huong as SX
import lavita_adx as AD
from btcf import trend

PHI = 0.001
kl = SX.doc_nen(DB, COIN)
tf = trend.FRAME_BY_KEY['1d']
b = trend.bars(kl, tf)
luc = trend.bar_end(b.index, tf)
h, l, c = b.high.values, b.low.values, b.close.values
n = len(c)
S = pd.Series
ma20, ma50, ma200 = (S(c).rolling(k).mean().values for k in (20, 50, 200))
adx, pdi, mdi = (np.array(x) for x in AD.adx_day(list(h), list(l), list(c)))
cao90 = S(c).rolling(90).max().values
cao30_truoc = S(c).rolling(30).max().shift(1).values
d = np.diff(c, prepend=c[0])
up = S(np.clip(d, 0, None)).ewm(alpha=1 / 14, adjust=False).mean().values
dn = S(np.clip(-d, 0, None)).ewm(alpha=1 / 14, adjust=False).mean().values
rsi = np.nan_to_num(100 - 100 / (1 + up / dn), nan=50.0)
BAT = 200
nam = np.asarray(luc.year)

BAN = {
    'giảm 5% từ đỉnh 90 ngày': c <= cao90 * 0.95, 'giảm 8% từ đỉnh 90 ngày': c <= cao90 * 0.92, 'giảm 10% từ đỉnh 90 ngày': c <= cao90 * 0.90,
    'giảm 15% từ đỉnh 90 ngày': c <= cao90 * 0.85, 'giảm 20% từ đỉnh 90 ngày': c <= cao90 * 0.80,
    'đóng dưới MA20': c < ma20, 'đóng dưới MA50': c < ma50, 'đóng dưới MA200': c < ma200, 'MA20 dưới MA50': ma20 < ma50, 'ADX báo GIẢM': (adx > 25) & (mdi > pdi),
}
# mua lai: (dieu kien theo mang) hoac ('hoi', y) = tang y tu gia dong thap nhat ke tu luc ban ; ('vuot_ban',) = dong tren gia da ban
MUA = {
    'đóng trên MA20': c > ma20, 'đóng trên MA50': c > ma50, 'đóng trên MA200': c > ma200, 'MA20 trên MA50': ma20 > ma50, 'ADX báo TĂNG': (adx > 25) & (pdi > mdi),
    'lập đỉnh 30 ngày mới': c > cao30_truoc, 'RSI ngày dưới 30': rsi < 30,
    'hồi 5% từ đáy sau khi bán': ('hoi', 0.05), 'hồi 10% từ đáy sau khi bán': ('hoi', 0.10), 'hồi 15% từ đáy sau khi bán': ('hoi', 0.15), 'hồi 20% từ đáy sau khi bán': ('hoi', 0.20),
    'giá vượt lại giá đã bán': ('vuot_ban',),
}


def chay(ban, mua):
    """-> (mang vi the 0/1 SAU moi ngay, danh sach lenh (vi tri ban, vi tri mua lai))."""
    ban = np.nan_to_num(ban.astype(float)).astype(bool)
    vt = np.zeros(n)
    giu, gia_ban, day = True, None, None
    lenh, i_ban = [], None
    for i in range(BAT, n):
        if giu:
            if ban[i]:
                giu, gia_ban, day, i_ban = False, c[i], c[i], i
        else:
            day = min(day, c[i])
            if isinstance(mua, tuple):
                ok = c[i] >= day * (1 + mua[1]) if mua[0] == 'hoi' else c[i] > gia_ban
            else:
                ok = bool(mua[i]) if mua[i] == mua[i] else False
            if ok and not ban[i]:
                giu = True
                lenh.append((i_ban, i))
        vt[i] = 1.0 if giu else 0.0
    if not giu:
        lenh.append((i_ban, None))
    return vt, lenh


def do(vt, tu, den):
    """Loi log trong [tu, den): vi the cuoi ngay i-1 huong loi ngay i; phi khi doi vi the."""
    r = np.diff(np.log(c))
    p = vt[tu - 1:den - 1]
    loi = p * r[tu - 1:den - 1] - np.abs(np.diff(np.r_[vt[tu - 2], p])) * PHI
    t = np.cumsum(loi)
    nam_ = (den - tu) / 365.25
    sut = float((np.maximum.accumulate(np.r_[0.0, t])[1:] - t).max())
    return dict(tong=float(np.exp(t[-1]) - 1), nam=float(np.exp(t[-1] / nam_) - 1), sut=float(1 - np.exp(-sut)), trong=float(p.mean()), doi=int(np.abs(np.diff(p)).sum()))


i24 = int(np.argmax(nam >= 2024))
suot = np.ones(n)
G = dict(hoc=do(suot, BAT + 1, i24), kiem=do(suot, i24, n), ca=do(suot, BAT + 1, n))
print('%s nen ngay %s -> %s | GIU SUOT: truoc 2024 %+.0f%%/nam, sut %.0f%% | tu 2024 %+.0f%%/nam, sut %.0f%% | ca lich su %+.0f%%/nam (tong x%.1f), sut %.0f%%' % (
    COIN, luc[BAT].date(), luc[-1].date(), G['hoc']['nam'] * 100, G['hoc']['sut'] * 100, G['kiem']['nam'] * 100, G['kiem']['sut'] * 100, G['ca']['nam'] * 100, G['ca']['tong'] + 1, G['ca']['sut'] * 100))
kq = []
for tb, mb in BAN.items():
    for tm, mm in MUA.items():
        vt, lenh = chay(mb, mm)
        kq.append(dict(ban=tb, mua=tm, hoc=do(vt, BAT + 1, i24), kiem=do(vt, i24, n), ca=do(vt, BAT + 1, n), lenh=lenh, vt=vt))


def dong(x):
    xong = [(a, z) for a, z in x['lenh'] if z is not None]
    re = [c[z] / c[a] - 1 for a, z in xong]                    # mua lai cao hon (+) hay thap hon (-) gia da ban
    return '%-26s -> %-28s | hoc %+5.0f%%/nam sut %2.0f%% | kiem %+5.0f%%/nam sut %2.0f%% | ca %+5.0f%%/nam sut %2.0f%% x%5.1f | %3d lan ban, o trong %2.0f%% | mua lai re hon %2.0f%% so lan, giua %+5.1f%%' % (
        x['ban'], x['mua'], x['hoc']['nam'] * 100, x['hoc']['sut'] * 100, x['kiem']['nam'] * 100, x['kiem']['sut'] * 100, x['ca']['nam'] * 100, x['ca']['sut'] * 100, x['ca']['tong'] + 1,
        len(x['lenh']), x['ca']['trong'] * 100, np.mean([v < 0 for v in re]) * 100 if re else float('nan'), np.median(re) * 100 if re else float('nan'))


print('\n== A. 12 TO HOP TOT NHAT THEO LOI/NAM O PHAN HOC (truoc 2024) -> xem phan kiem')
for x in sorted(kq, key=lambda x: -x['hoc']['nam'])[:12]:
    print('   ' + dong(x))
print('\n== B. 12 TO HOP TOT NHAT THEO (loi/nam chia muc sut) O PHAN HOC -> xem phan kiem')
for x in sorted(kq, key=lambda x: -x['hoc']['nam'] / max(x['hoc']['sut'], 0.01))[:12]:
    print('   ' + dong(x))
print('\n== C. TONG QUAN %d to hop: hon GIU SUOT ve loi/nam: hoc %d, kiem %d, ca hai %d | sut nho hon giu suot: hoc %d, kiem %d | vua loi hon vua sut nho hon o CA HAI giai doan: %d' % (
    len(kq), sum(x['hoc']['nam'] > G['hoc']['nam'] for x in kq), sum(x['kiem']['nam'] > G['kiem']['nam'] for x in kq),
    sum(x['hoc']['nam'] > G['hoc']['nam'] and x['kiem']['nam'] > G['kiem']['nam'] for x in kq),
    sum(x['hoc']['sut'] < G['hoc']['sut'] for x in kq), sum(x['kiem']['sut'] < G['kiem']['sut'] for x in kq),
    sum(x['hoc']['nam'] > G['hoc']['nam'] and x['kiem']['nam'] > G['kiem']['nam'] and x['hoc']['sut'] < G['hoc']['sut'] and x['kiem']['sut'] < G['kiem']['sut'] for x in kq)))
print('\n== D. THEO TUNG QUY TAC BAN (lay quy tac mua lai tot nhat phan hoc theo loi/sut) va THEO TUNG QUY TAC MUA (trung binh qua cac quy tac ban)')
for tb in BAN:
    x = max([k for k in kq if k['ban'] == tb], key=lambda k: k['hoc']['nam'] / max(k['hoc']['sut'], 0.01))
    print('   ' + dong(x))
print()
for tm in MUA:
    ds = [k for k in kq if k['mua'] == tm]
    print('   mua lai: %-28s | tb hoc %+5.0f%%/nam sut %2.0f%% | tb kiem %+5.0f%%/nam sut %2.0f%%' % (
        tm, np.mean([k['hoc']['nam'] for k in ds]) * 100, np.mean([k['hoc']['sut'] for k in ds]) * 100, np.mean([k['kiem']['nam'] for k in ds]) * 100, np.mean([k['kiem']['sut'] for k in ds]) * 100))
print('\n== E. THEO NAM: giu suot va 3 to hop dau bang B')
top = sorted(kq, key=lambda x: -x['hoc']['nam'] / max(x['hoc']['sut'], 0.01))[:3]
print('   nam   | giu suot | ' + ' | '.join('%s -> %s' % (x['ban'], x['mua']) for x in top))
for y in sorted(set(nam[BAT + 1:])):
    i0, i1 = int(np.argmax(nam >= y)), int(np.argmax(nam > y)) if (nam > y).any() else n
    i0 = max(i0, BAT + 1)
    if i1 - i0 < 20:
        continue
    print('   %d  | %+7.0f%% | ' % (y, do(suot, i0, i1)['tong'] * 100) + ' | '.join('%+7.0f%% (sut %2.0f%%)' % (do(x['vt'], i0, i1)['tong'] * 100, do(x['vt'], i0, i1)['sut'] * 100) for x in top))
print('\n== F. TUNG LAN BAN / MUA LAI cua to hop dau bang B: %s -> %s' % (top[0]['ban'], top[0]['mua']))
for a, z in top[0]['lenh']:
    print('   ban %s %7.0f | mua lai %s | %s | dung ngoai %s ngay | gia thap nhat luc dung ngoai %+5.1f%%' % (
        luc[a].date(), c[a], '%s %7.0f' % (luc[z].date(), c[z]) if z is not None else 'chua (dang dung ngoai)   ', '%+6.1f%%' % ((c[z] / c[a] - 1) * 100) if z is not None else '   –   ',
        (z - a) if z is not None else n - 1 - a, (c[a:(z if z is not None else n) + 1].min() / c[a] - 1) * 100))
print('\n   Hien tai (%s, gia %.0f): %s' % (luc[-1].date(), c[-1], ' | '.join('%s -> %s: %s' % (x['ban'], x['mua'], 'DANG GIU' if x['vt'][-1] else 'DANG DUNG NGOAI') for x in top)))
