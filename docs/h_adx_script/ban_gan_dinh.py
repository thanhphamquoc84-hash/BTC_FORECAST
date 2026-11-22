# -*- coding: utf-8 -*-
"""BAN GAN DINH - BTC nen ngay. Thu cac cach BAO BAN (chi dung du lieu toi luc do), cham moi lan bao:
  cach_dinh : gia luc bao so voi gia DONG cao nhat trong 90 ngay truoc + 90 ngay sau (0% = dung dinh).
  bo_lo     : sau khi bao, gia con len them toi da bao nhieu truoc khi roi 20% duoi gia bao ("ban ho").
  ne_duoc   : gia thap nhat trong 90 ngay sau so voi gia bao.
  GAN DINH  : cach_dinh >= -10% VA bo_lo <= +10%.
Va voi tung DINH LON (gia giam >= 20% sau do): cach bao nao bao trong vong 21 ngay quanh dinh, o gia cach dinh bao nhieu."""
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

kl = SX.doc_nen(DB, COIN)
tf = trend.FRAME_BY_KEY['1d']
b = trend.bars(kl, tf)
luc = trend.bar_end(b.index, tf)
o, h, l, c, v = (b[x].values for x in ('open', 'high', 'low', 'close', 'volume'))
n = len(c)
S = pd.Series


def rsi(c, k=14):
    d = np.diff(c, prepend=c[0])
    up = S(np.clip(d, 0, None)).ewm(alpha=1 / k, adjust=False).mean().values
    dn = S(np.clip(-d, 0, None)).ewm(alpha=1 / k, adjust=False).mean().values
    return np.nan_to_num(100 - 100 / (1 + up / dn), nan=50.0)


r = rsi(c)
r_truoc = np.r_[np.nan, r[:-1]]
ma20, ma50, ma200 = (S(c).rolling(k).mean().values for k in (20, 50, 200))
adx, pdi, mdi = (np.array(x) for x in AD.adx_day(list(h), list(l), list(c)))
cao90 = S(c).rolling(90).max().values
cao30 = S(c).rolling(30).max().values
ngay_tu_dinh90 = np.array([i - int(np.argmax(c[max(0, i - 89):i + 1])) - max(0, i - 89) for i in range(n)])     # so ngay tu ngay co gia dong cao nhat 90 ngay
ret = np.r_[0.0, c[1:] / c[:-1] - 1]
# tuan: RSI tren nen tuan (chi dung tuan DA DONG) -> gan cho ngay
wk = trend.bars(kl, trend.FRAME_BY_KEY['1w'])
rw = S(rsi(wk.close.values), index=trend.bar_end(wk.index, trend.FRAME_BY_KEY['1w'])).reindex(luc, method='ffill').values
rw_truoc = np.r_[np.nan, rw[:-1]]

DK = {}
DK['RSI ngày lên trên 70'] = (r > 70) & (r_truoc <= 70)
DK['RSI ngày lên trên 80'] = (r > 80) & (r_truoc <= 80)
DK['RSI ngày rơi xuống khỏi 70'] = (r <= 70) & (r_truoc > 70)
DK['RSI ngày rơi xuống khỏi 80'] = (r <= 80) & (r_truoc > 80)
DK['RSI tuần lên trên 80'] = (rw > 80) & (rw_truoc <= 80)
DK['RSI tuần rơi xuống khỏi 80'] = (rw <= 80) & (rw_truoc > 80)
DK['RSI tuần rơi xuống khỏi 70'] = (rw <= 70) & (rw_truoc > 70)
for x in (0.05, 0.08, 0.10, 0.15):
    DK['Giảm %d%% từ đỉnh 90 ngày (đỉnh mới trong 30 ngày qua)' % (x * 100)] = (c <= cao90 * (1 - x)) & (np.r_[np.inf, c[:-1]] > np.r_[np.nan, cao90[:-1]] * (1 - x)) & (ngay_tu_dinh90 <= 30)
DK['Đóng dưới MA20 sau khi lập đỉnh 90 ngày (trong 20 ngày)'] = (c < ma20) & (np.r_[np.nan, c[:-1]] >= np.r_[np.nan, ma20[:-1]]) & (ngay_tu_dinh90 <= 20)
DK['Đóng dưới MA50 sau khi lập đỉnh 90 ngày (trong 45 ngày)'] = (c < ma50) & (np.r_[np.nan, c[:-1]] >= np.r_[np.nan, ma50[:-1]]) & (ngay_tu_dinh90 <= 45)
DK['MA20 cắt xuống MA50'] = (ma20 < ma50) & (np.r_[np.nan, ma20[:-1]] >= np.r_[np.nan, ma50[:-1]])
DK['+DI cắt xuống dưới −DI khi ADX trên 25'] = (pdi < mdi) & (np.r_[np.nan, pdi[:-1]] >= np.r_[np.nan, mdi[:-1]]) & (adx > 25)
DK['ADX quay đầu giảm từ trên 40 (đang TĂNG)'] = (adx < np.r_[np.nan, adx[:-1]]) & (np.r_[np.nan, adx[:-1]] >= np.r_[np.nan, np.nan, adx[:-2]]) & (np.r_[np.nan, adx[:-1]] > 40) & (pdi > mdi)
for x in (1.3, 1.5):
    q = c / ma200
    DK['Giá cao hơn MA200 từ %d%%' % ((x - 1) * 100)] = (q > x) & (np.r_[np.nan, q[:-1]] <= x)
q50 = c / ma50
DK['Giá cao hơn MA50 từ 25%'] = (q50 > 1.25) & (np.r_[np.nan, q50[:-1]] <= 1.25)
# phan ky am: gia dong lap dinh 30 ngay moi nhung RSI thap hon RSI tai dinh 30 ngay truoc do (cach >= 5 ngay)
pk = np.zeros(n, bool)
for i in range(60, n):
    if c[i] >= cao30[i] and r[i] > 55:
        w = c[i - 30:i - 4]
        j = i - 30 + int(np.argmax(w))
        if c[j] >= c[max(0, j - 10):j + 1].max() and r[i] < r[j] - 5 and c[i] > c[j]:
            pk[i] = True
DK['Phân kỳ âm RSI (đỉnh giá mới, RSI thấp hơn 5 điểm)'] = pk
DK['Ngày giảm từ 7% trong 10 ngày sau đỉnh 90 ngày'] = (ret <= -0.07) & (ngay_tu_dinh90 <= 10)
# ket hop
da_nong = S((r > 75).astype(float)).rolling(20, min_periods=1).max().values > 0            # trong 20 ngay qua RSI tung > 75
DK['RSI từng trên 75 (20 ngày) + đóng dưới MA20'] = da_nong & (c < ma20) & (np.r_[np.nan, c[:-1]] >= np.r_[np.nan, ma20[:-1]])
DK['RSI từng trên 75 (20 ngày) + giảm 8% từ đỉnh 90 ngày'] = da_nong & DK['Giảm 8% từ đỉnh 90 ngày (đỉnh mới trong 30 ngày qua)']
DK['RSI tuần từng trên 80 (8 tuần) + giảm 10% từ đỉnh 90 ngày'] = (S((rw > 80).astype(float)).rolling(56, min_periods=1).max().values > 0) & DK['Giảm 10% từ đỉnh 90 ngày (đỉnh mới trong 30 ngày qua)']
DK['Phân kỳ âm RSI + giảm 5% từ đỉnh 90 ngày (trong 20 ngày)'] = (S(pk.astype(float)).rolling(20, min_periods=1).max().values > 0) & DK['Giảm 5% từ đỉnh 90 ngày (đỉnh mới trong 30 ngày qua)']


def cham(i):
    cd = c[i] / c[max(0, i - 90):min(n, i + 91)].max() - 1
    j = i + 1
    dinh_sau = c[i]
    while j < n and c[j] > c[i] * 0.8:
        dinh_sau = max(dinh_sau, c[j])
        j += 1
    bl = dinh_sau / c[i] - 1
    nd = c[i + 1:i + 91].min() / c[i] - 1 if i + 1 < n else np.nan
    return cd, bl, nd, (j - i if j < n else np.nan)


# dinh lon: zigzag 20%
z = []
i_max, i_min, huong = 0, 0, 0
lc = np.log(c)
for i in range(1, n):
    if lc[i] > lc[i_max]:
        i_max = i
    if lc[i] < lc[i_min]:
        i_min = i
    if huong >= 0 and lc[i_max] - lc[i] >= 0.2231 and i_max > (z[-1][0] if z else -1):
        z.append((i_max, 'dinh', i)); huong, i_min = -1, i
    elif huong <= 0 and lc[i] - lc[i_min] >= 0.2231 and i_min > (z[-1][0] if z else -1):
        z.append((i_min, 'day', i)); huong, i_max = 1, i
dinh = [(i, x) for i, t, x in z if t == 'dinh' and i > 200]
day_sau = {i: next((j for j, t, _ in z if t == 'day' and j > i), n - 1) for i, _ in dinh}
print('%s nen ngay: %d nen %s -> %s | %d DINH LON (sau do gia giam >= 20%%):' % (COIN, n, luc[0].date(), luc[-1].date(), len(dinh)))
for i, x in dinh:
    print('   dinh %s gia %7.0f | RSI ngay %4.1f, RSI tuan %4.1f, cach MA200 %+5.0f%%, ADX %2.0f | sau do giam %5.1f%% trong %3d ngay (xac nhan sau %d ngay)' % (
        luc[i].date(), c[i], r[i], rw[i], (c[i] / ma200[i] - 1) * 100 if ma200[i] == ma200[i] else float('nan'), adx[i], (c[day_sau[i]] / c[i] - 1) * 100, day_sau[i] - i, x - i))

print('\n' + '=' * 150)
print('cach bao%50s | so lan | GAN DINH | cach dinh: giua (25%%..75%%) | bo lo: giua (75%%) | ne duoc 90 ngay: giua | bao gan %d dinh lon: so dinh / gia cach dinh giua / som-muon giua' % ('', len(dinh)))
kq = []
for ten, m in DK.items():
    m = np.nan_to_num(m.astype(float)).astype(bool)
    m[:200] = False
    vt = np.where(m)[0]
    # gop cac lan bao cach nhau < 10 ngay thanh 1 (lay lan dau)
    giu, cuoi = [], -99
    for i in vt:
        if i - cuoi >= 10:
            giu.append(i)
        cuoi = i
    if len(giu) < 3:
        print('%-58s | %3d    | qua it' % (ten, len(giu)))
        continue
    x = np.array([cham(i)[:3] for i in giu if i + 30 < n])
    gan = (x[:, 0] >= -0.10) & (x[:, 1] <= 0.10)
    # voi tung dinh lon: lan bao dau tien trong [dinh-21, dinh+21]
    bat, lech, gia_cd = 0, [], []
    for i, _ in dinh:
        g = [j for j in vt if i - 21 <= j <= i + 21]
        if g:
            j = min(g, key=lambda t: abs(t - i))
            bat += 1
            lech.append(j - i)
            gia_cd.append(c[j] / c[i] - 1)
    kq.append((gan.mean(), ten))
    print('%-58s | %3d    |  %3.0f%%    | %+5.1f%% (%+5.1f%% .. %+5.1f%%)     | %+5.1f%% (%+5.1f%%) |     %+5.1f%%          | %2d/%d | %s | %s' % (
        ten, len(x), gan.mean() * 100, np.median(x[:, 0]) * 100, np.quantile(x[:, 0], 0.25) * 100, np.quantile(x[:, 0], 0.75) * 100,
        np.median(x[:, 1]) * 100, np.quantile(x[:, 1], 0.75) * 100, np.nanmedian(x[:, 2]) * 100, bat, len(dinh),
        '%+5.1f%%' % (np.median(gia_cd) * 100) if gia_cd else '  –  ', ('%+d ngay' % np.median(lech)) if lech else '–'))

print('\n== CHI TIET 4 cach co ty le GAN DINH cao nhat (ngay bao, gia, cach dinh, bo lo, ne duoc 90 ngay)')
for _, ten in sorted(kq, reverse=True)[:4]:
    m = np.nan_to_num(DK[ten].astype(float)).astype(bool)
    m[:200] = False
    giu, cuoi = [], -99
    for i in np.where(m)[0]:
        if i - cuoi >= 10:
            giu.append(i)
        cuoi = i
    print('  ' + ten)
    for i in giu:
        cd, bl, nd, _ = cham(i)
        print('     %s %7.0f | cach dinh %+5.1f%% | bo lo %+6.1f%% | ne duoc %s%s' % (luc[i].date(), c[i], cd * 100, bl * 100, '  –  ' if nd != nd else '%+5.1f%%' % (nd * 100), '  <- gan dinh' if cd >= -0.10 and bl <= 0.10 else ''))
print('\n== SO SANH: ban vao 1 ngay BAT KY: GAN DINH %.0f%% so ngay | cach dinh giua %+.1f%% | bo lo giua %+.1f%%' % tuple(
    (lambda x: (((x[:, 0] >= -0.10) & (x[:, 1] <= 0.10)).mean() * 100, np.median(x[:, 0]) * 100, np.median(x[:, 1]) * 100))(np.array([cham(i)[:2] for i in range(200, n - 30)]))))
