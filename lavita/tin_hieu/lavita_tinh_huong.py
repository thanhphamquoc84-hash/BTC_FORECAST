# -*- coding: utf-8 -*-
"""LAVITA D7 (21/11/2026) - SO TAY TINH HUONG khung ngan: khi 1 tinh huong xay ra tren nen 1 gio thi sau do gia thuong di the nao.

Moi tinh huong la 1 dieu kien CO DINH tinh tai nen DA DONG (khong nhin truoc, khong do tham so cho dep).
Voi moi tinh huong x tam giu (1, 2, 4, 8, 24 nen) do thay doi gia tu gia dong nen do, mau khong chong lan.
Chia doi lich su: HOC (truoc NAM_KIEM) de chon chieu + tam giu co loi trung binh SAU PHI cao nhat;
KIEM (tu NAM_KIEM) de xem lua chon do con dung khong - chi tinh huong qua duoc phan KIEM moi ghi DAT.
Phi gia dinh PHI (ca vao lan ra). Chieu "giam" chi co y nghia voi nguoi co cong cu ban khong / de tranh mua.
Chi doc CSDL (sqlite chi doc), khong goi mang. Ket qua: reports\\tinh_huong\\tong_hop.json.
Tham khao, khong phai khuyen nghi dau tu.
"""
import json
import os
import sys

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # goc repo (file nay nam trong lavita\<nhom>\)
PHI = 0.002                   # 0,1% moi chieu x 2
KHUNG = {'1h': 60, '15m': 15, '5m': 5}                    # khung -> so phut 1 nen
TAM_KHUNG = {'1h': (1, 2, 4, 8, 24), '15m': (1, 2, 4, 8, 16, 96), '5m': (1, 3, 6, 12, 48, 288)}   # so nen giu (tam dai nhat = 24 gio)
TAM = TAM_KHUNG['1h']
NAM_KIEM = 2024               # tu nam nay tro di la phan KIEM (khong dung de chon)
MAU_KIEM = 300                # so lan toi thieu o phan KIEM (gop moi coin)
TY_LE_COIN = 0.6              # ty le coin co loi sau phi o phan KIEM de ghi DAT
GHI_CHU = ('Đo trên quá khứ, giá vào giả định là giá đóng nến, phí giả định %.1f%% cả vào lẫn ra; chưa tính trượt giá. '
           'Quá khứ không bảo đảm tương lai. Tham khảo, không phải khuyến nghị đầu tư.' % (PHI * 100))

TINH_HUONG = [
    ('rsi_30', 'RSI(14) dưới 30 (quá bán)'),
    ('rsi_20', 'RSI(14) dưới 20 (quá bán sâu)'),
    ('rsi_70', 'RSI(14) trên 70 (quá mua)'),
    ('rsi_80', 'RSI(14) trên 80 (quá mua mạnh)'),
    ('bb_duoi', 'Đóng dưới dải Bollinger dưới'),
    ('bb_tren', 'Đóng trên dải Bollinger trên'),
    ('bb_duoi_xh_tang', 'Đóng dưới Bollinger dưới, xu hướng ngày đang TĂNG'),
    ('bb_duoi_xh_giam', 'Đóng dưới Bollinger dưới, xu hướng ngày đang GIẢM'),
    ('bb_tren_xh_tang', 'Đóng trên Bollinger trên, xu hướng ngày đang TĂNG'),
    ('bb_tren_xh_giam', 'Đóng trên Bollinger trên, xu hướng ngày đang GIẢM'),
    ('nen_giam_manh', 'Nến giảm rất mạnh (quá 3 lần mức dao động thường)'),
    ('nen_tang_manh', 'Nến tăng rất mạnh (quá 3 lần mức dao động thường)'),
    ('do_5', '5 nến giảm liên tiếp'),
    ('xanh_5', '5 nến tăng liên tiếp'),
    ('kl_lon_do', 'Khối lượng gấp 3 lần thường, nến giảm'),
    ('kl_lon_xanh', 'Khối lượng gấp 3 lần thường, nến tăng'),
    ('pha_dinh_20', 'Đóng trên đỉnh 20 nến trước'),
    ('pha_day_20', 'Đóng dưới đáy 20 nến trước'),
    ('btc_roi_2', 'BTC rơi từ 2% trở lên trong 1 giờ'),
    ('btc_tang_2', 'BTC tăng từ 2% trở lên trong 1 giờ'),
    ('rau_duoi', 'Nến rút chân dài (râu dưới) khi giá đang dưới MA20'),
    ('rau_tren', 'Nến râu trên dài khi giá đang trên MA20'),
]
TEN = dict(TINH_HUONG)


# ====================== TINH ======================
def dieu_kien(kl, btc_ret=None, nen_gio=1):
    """kl: nen 1h (open, high, low, close, volume), chi so thoi gian tang dan. btc_ret: Series thay doi 1 gio cua BTC (cung chi so thoi gian) hoac None.
    -> dict ma -> mang bool; chi dung du lieu toi nen do."""
    import numpy as np
    import pandas as pd
    o, h, l, c, v = (kl[x].astype(float) for x in ('open', 'high', 'low', 'close', 'volume'))
    ret = c.pct_change()
    d = c.diff()
    w = dict(alpha=1 / 14, adjust=False, min_periods=14)
    len_, xuong = d.clip(lower=0).ewm(**w).mean(), (-d).clip(lower=0).ewm(**w).mean()
    rsi = 100 - 100 / (1 + len_ / xuong.replace(0, np.nan))
    rsi = rsi.where(xuong > 0, 100.0).where(len_.notna())
    ma20, sd = c.rolling(20).mean(), c.rolling(20).std(ddof=0)
    ma_ngay = c.rolling(1200 * nen_gio).mean()                       # MA 50 ngay tinh tren nen gio
    tang, giam = c > ma_ngay, c < ma_ngay
    bbd, bbt = c < ma20 - 2 * sd, c > ma20 + 2 * sd
    sig = ret.rolling(100).std().shift(1)                  # muc dao dong thuong (khong gom nen dang xet)
    do, xanh = (c < o).astype(int), (c > o).astype(int)
    kl_lon = v > 3 * v.rolling(20).mean().shift(1)
    be = (h - l).replace(0, np.nan)
    tr = pd.concat([h - l, (h - c.shift(1)).abs(), (l - c.shift(1)).abs()], axis=1).max(axis=1)
    atr = tr.ewm(**w).mean().shift(1)
    rong = (h - l) >= 1.5 * atr
    ra = {
        'rsi_30': rsi < 30, 'rsi_20': rsi < 20, 'rsi_70': rsi > 70, 'rsi_80': rsi > 80,
        'bb_duoi': bbd, 'bb_tren': bbt,
        'bb_duoi_xh_tang': bbd & tang, 'bb_duoi_xh_giam': bbd & giam, 'bb_tren_xh_tang': bbt & tang, 'bb_tren_xh_giam': bbt & giam,
        'nen_giam_manh': ret < -3 * sig, 'nen_tang_manh': ret > 3 * sig,
        'do_5': do.rolling(5).sum() == 5, 'xanh_5': xanh.rolling(5).sum() == 5,
        'kl_lon_do': kl_lon & (c < o), 'kl_lon_xanh': kl_lon & (c > o),
        'pha_dinh_20': c > h.rolling(20).max().shift(1), 'pha_day_20': c < l.rolling(20).min().shift(1),
        'rau_duoi': ((np.minimum(o, c) - l) / be >= 0.6) & rong & (c < ma20),
        'rau_tren': ((h - np.maximum(o, c)) / be >= 0.6) & rong & (c > ma20),
    }
    if btc_ret is not None:
        b = btc_ret.reindex(kl.index)
        ra['btc_roi_2'], ra['btc_tang_2'] = b <= -0.02, b >= 0.02
    return {k: np.asarray(x.fillna(False), dtype=bool) for k, x in ra.items()}


def khong_chong(vi_tri, cach):
    """Chon cac vi tri cach nhau it nhat `cach` nen (lay tu trai sang) -> mau khong chong lan."""
    if cach <= 1:
        return list(vi_tri)
    ra, moc = [], -10 ** 9
    for i in vi_tri:
        if i >= moc + cach:
            ra.append(int(i))
            moc = i
    return ra


def _gom(f, ym):
    """-> {yyyymm: [n, tong, so_tang, so_giam]}"""
    import numpy as np
    ra = {}
    for m in np.unique(ym):
        g = f[ym == m]
        ra[int(m)] = [int(len(g)), float(g.sum()), int((g > 0).sum()), int((g < 0).sum())]
    return ra


def cham_coin(kl, btc_ret=None, khung='1h'):
    """-> {'_nen': {H: {yyyymm: [n, tong, so_tang, so_giam]}} (MOI nen - muc so sanh "vao bat ky luc nao"), ma: {H: {yyyymm: [...]}}}.
    tong = tong thay doi gia sau H nen; su kien cua tinh huong lay khong chong lan."""
    import numpy as np
    dk = dieu_kien(kl, btc_ret, 60 // KHUNG[khung])
    TAM = TAM_KHUNG[khung]
    c = kl['close'].astype(float).values
    ym = (kl.index.year * 100 + kl.index.month).values
    ra = {'_nen': {}}
    for H in TAM:
        tat = np.arange(len(c) - H)
        ra['_nen'][H] = _gom(c[tat + H] / c[tat] - 1, ym[tat])
    for ma, m in dk.items():
        vt = np.flatnonzero(m)
        ra[ma] = {}
        for H in TAM:
            chon = vt[np.diff(vt, prepend=-10 ** 9) >= H] if H > 1 else vt      # lan dau xuat hien sau it nhat H nen yen -> khong chong lan
            chon = chon[chon + H < len(c)]
            ra[ma][H] = _gom(c[chon + H] / c[chon] - 1, ym[chon]) if len(chon) else {}
    return ra


def _cong(thang, kiem):
    """Gop cac thang thuoc phan hoc (kiem=False) / kiem (True) -> [n, tong, so_tang, so_giam]."""
    ra = [0, 0.0, 0, 0]
    for m, x in thang.items():
        if (m // 100 >= NAM_KIEM) == kiem:
            ra = [a + b for a, b in zip(ra, x)]
    return ra


def _gop_coin(coin_kq, ma, H):
    ra = {}
    for kq in coin_kq.values():
        for m, x in kq.get(ma, {}).get(H, {}).items():
            ra[m] = [a + b for a, b in zip(ra.get(m, [0, 0.0, 0, 0]), x)]
    return ra


def tong_hop(coin_kq, khung='1h', tam=None, chieu_ds=(1, -1)):
    """coin_kq: {coin: cham_coin(...)} -> danh sach tinh huong da xep.
    Chon chieu + tam giu o phan HOC theo muc HON so voi "vao bat ky luc nao" tru phi; bao ket qua cua lua chon do o phan KIEM."""
    ra = []
    TAM = tam or TAM_KHUNG[khung]
    nen = {H: _gop_coin(coin_kq, '_nen', H) for H in TAM}
    for ma, ten in TINH_HUONG:
        sk = {H: _gop_coin(coin_kq, ma, H) for H in TAM}
        chon = None
        for H in TAM:
            e, b = _cong(sk[H], False), _cong(nen[H], False)
            if e[0] >= MAU_KIEM and b[0]:
                for chieu in chieu_ds:
                    hon = chieu * (e[1] / e[0] - b[1] / b[0]) - PHI
                    if chon is None or hon > chon[2]:
                        chon = (H, chieu, hon)
        d = dict(ma=ma, ten=ten, khung=khung, n_hoc=_cong(sk[TAM[0]], False)[0], n_kiem=_cong(sk[TAM[0]], True)[0], nhan='it_mau')
        if chon:
            H, chieu, hon_hoc = chon
            e, b = _cong(sk[H], True), _cong(nen[H], True)
            n = e[0]
            d.update(tam=H, chieu=chieu, hon_hoc=round(hon_hoc, 5), n=n)
            if n and b[0]:
                tb_e, tb_b = e[1] / n, b[1] / b[0]
                so_coin = co_loi = 0
                for kq in coin_kq.values():
                    x = _cong(kq.get(ma, {}).get(H, {}), True)
                    if x[0] >= 20:
                        so_coin += 1
                        co_loi += chieu * x[1] / x[0] - PHI > 0
                lech = []                                   # tung thang: su kien - nen thuong (nhieu coin cung gio la 1 dot -> dem theo thang)
                for m, x in sk[H].items():
                    y = nen[H].get(m)
                    if m // 100 >= NAM_KIEM and x[0] >= 10 and y and y[0]:
                        lech.append(chieu * (x[1] / x[0] - y[1] / y[0]))
                M = len(lech)
                tb = sum(lech) / M if M else 0.0
                sd = (sum((v - tb) ** 2 for v in lech) / (M - 1)) ** 0.5 if M > 1 else 0.0
                d.update(truoc_phi=round(chieu * tb_e, 5), loi_kiem=round(chieu * tb_e - PHI, 5), nen_thuong=round(chieu * tb_b, 5),
                         hon_nen=round(chieu * (tb_e - tb_b), 5), dung=round((e[2] if chieu > 0 else e[3]) / n, 4),
                         dung_nen=round((b[2] if chieu > 0 else b[3]) / b[0], 4), cham=round(e[3] / n, 4), cham_nen=round(b[3] / b[0], 4), so_coin=so_coin, coin_co_loi=int(co_loi),
                         so_thang=M, thang_hon=sum(v > 0 for v in lech), t=round(tb / (sd / M ** 0.5), 2) if sd > 0 else 0.0)
            if hon_hoc <= 0:
                d['nhan'] = 'khong'                 # ngay o phan HOC cung khong hon "vao bat ky luc nao" du de bu phi
            elif n < MAU_KIEM or d.get('so_thang', 0) < 6:
                d['nhan'] = 'it_mau'
            elif d['loi_kiem'] > 0 and d['hon_nen'] > 0 and d['t'] >= 2 and so_coin and co_loi / so_coin >= TY_LE_COIN:
                d['nhan'] = 'dat'
            elif d['loi_kiem'] > 0 and d['hon_nen'] > 0:
                d['nhan'] = 'yeu'                   # co loi nhung chua chac khac "vao bat ky luc nao" / khong deu giua cac coin
            else:
                d['nhan'] = 'mat'                   # phan HOC hon, phan KIEM khong con
        ra.append(d)
    thu_tu = dict(dat=0, yeu=1, mat=2, khong=3, it_mau=4)
    ra.sort(key=lambda d: (thu_tu[d['nhan']], -(d.get('hon_nen') or -9)))
    return ra


# ====================== CHOT LOI THEO GIA CAO NHAT TRONG 24 GIO ======================
CUA_SO = 24                                   # so nen 1 gio sau khi mua
MUC_LOI = (0.01, 0.02, 0.03)                  # muc loi SAU PHI muon chot (dat lenh ban san o gia mua x (1 + muc + PHI))
MUC_CAT = (None, 0.03, 0.05)                  # cat lo: khong / -3% / -5% (cham la ban, van mat phi)
PHUONG_AN = [(L, C) for L in MUC_LOI for C in MUC_CAT]


def ten_pa(pa):
    L, C = pa
    return 'chốt lời %+.0f%%, %s' % (L * 100, 'không cắt lỗ' if C is None else 'cắt lỗ −%.0f%%' % (C * 100))


def ket_qua_chot(c, h, l, vt, pa):
    """Mua o gia dong nen vt; trong CUA_SO nen sau: gia CAO NHAT cham muc chot -> loi L; gia THAP NHAT cham muc cat truoc (hoac cung nen) -> lo C + phi;
    khong cham gi -> ban o gia dong nen cuoi. -> (loi sau phi cua tung lan, co cham muc chot khong)."""
    import numpy as np
    L, C = pa
    k = vt[:, None] + 1 + np.arange(CUA_SO)[None, :]
    gia = c[vt]
    ch = h[k] >= (gia * (1 + L + PHI))[:, None]
    t_chot = np.where(ch.any(axis=1), ch.argmax(axis=1), CUA_SO + 1)
    if C is None:
        t_cat = np.full(len(vt), CUA_SO + 2)
    else:
        ct = l[k] <= (gia * (1 - C))[:, None]
        t_cat = np.where(ct.any(axis=1), ct.argmax(axis=1), CUA_SO + 2)
    cuoi = c[vt + CUA_SO] / gia - 1 - PHI
    duoc = (t_chot < t_cat) & (t_chot <= CUA_SO)                                   # cung nen: tinh la cat lo truoc (than trong)
    loi = np.where(duoc, L, np.where(t_cat <= CUA_SO, -(C or 0) - PHI, cuoi))
    return loi, duoc


def _gom_chot(loi, duoc, ym):
    import numpy as np
    ra = {}
    for m in np.unique(ym):
        g = ym == m
        x = loi[g]
        ra[int(m)] = [int(len(x)), float(x.sum()) + PHI * len(x), int((x > 0).sum()), int(duoc[g].sum())]   # tong + PHI: tong_hop tru PHI lai
    return ra


def cham_coin_chot(kl, btc_ret=None):
    """Nhu cham_coin nhung khoa la PHUONG_AN; moi o [n, tong loi (+phi), so lan CO LOI, so lan cham muc chot]. Nen 1 gio."""
    import numpy as np
    dk = dieu_kien(kl, btc_ret)
    c, h, l = (kl[x].astype(float).values for x in ('close', 'high', 'low'))
    ym = (kl.index.year * 100 + kl.index.month).values
    tat = np.arange(len(c) - CUA_SO)
    ra = {'_nen': {}}
    for pa in PHUONG_AN:
        ra['_nen'][pa] = _gom_chot(*ket_qua_chot(c, h, l, tat, pa), ym[tat]) if len(tat) else {}
    for ma, m in dk.items():
        vt = np.flatnonzero(m)
        vt = vt[np.diff(vt, prepend=-10 ** 9) >= CUA_SO]
        vt = vt[vt + CUA_SO < len(c)]
        ra[ma] = {pa: (_gom_chot(*ket_qua_chot(c, h, l, vt, pa), ym[vt]) if len(vt) else {}) for pa in PHUONG_AN}
    return ra


def van_ban_chot(ds):
    dong = ['MUA KHI CÓ TÌNH HUỐNG, ĐẶT SẴN GIÁ CHỐT LỜI TRONG 24 GIỜ – nến 1 giờ (chọn trước %d, kiểm từ %d)' % (NAM_KIEM, NAM_KIEM)]
    for i, d in enumerate(ds, 1):
        if 'loi_kiem' not in d:
            dong.append('%d. %s: ÍT MẪU (%d lần)' % (i, d['ten'], d['n_hoc'] + d['n_kiem']))
            continue
        dong.append('%d. %s → %s' % (i, d['ten'], NHAN[d['nhan']]))
        dong.append('   Phương án tốt nhất ở phần học: %s. Phần kiểm: %d lần; chạm mức chốt %s (lúc thường %s); có lời %s (lúc thường %s); '
                    'trung bình mỗi lần sau phí %s (lúc thường %s); %d/%d coin có lời; hơn lúc thường ở %d/%d tháng (t = %s).'
                    % (ten_pa(d['tam']), d['n'], _pt(d['cham'], 1).lstrip('+'), _pt(d['cham_nen'], 1).lstrip('+'), _pt(d['dung'], 1).lstrip('+'),
                       _pt(d['dung_nen'], 1).lstrip('+'), _pt(d['loi_kiem']), _pt(d['nen_thuong'] - PHI),
                       d['coin_co_loi'], d['so_coin'], d['thang_hon'], d['so_thang'], ('%.1f' % d['t']).replace('.', ',')))
    dong.append(GHI_CHU)
    return chr(10).join(dong)


def bang_nen_chot(coin_kq):
    """Luc thuong (mua bat ky luc nao), phan KIEM: moi phuong an -> (ty le cham muc chot, ty le co loi, loi trung binh sau phi)."""
    ra = []
    for pa in PHUONG_AN:
        b = _cong(_gop_coin(coin_kq, '_nen', pa), True)
        if b[0]:
            ra.append((ten_pa(pa), b[3] / b[0], b[2] / b[0], b[1] / b[0] - PHI))
    return ra


NHAN = {'dat': 'ĐẠT', 'yeu': 'YẾU', 'mat': 'MẤT TÁC DỤNG', 'khong': 'KHÔNG BÙ ĐƯỢC PHÍ', 'it_mau': 'ÍT MẪU'}


def _pt(v, so=2):
    return '—' if v is None else ('%+.*f%%' % (so, v * 100)).replace('.', ',')


def _tg(d):
    p = d['tam'] * KHUNG[d.get('khung', '1h')]
    return '%d phút' % p if p < 60 else '%d giờ' % (p // 60)


def van_ban(ds):
    dong = ['SỔ TAY TÌNH HUỐNG – khung %s (chọn trên dữ liệu trước %d, kiểm trên dữ liệu từ %d)' % (ds[0].get('khung', '1h') if ds else '1h', NAM_KIEM, NAM_KIEM)]
    for i, d in enumerate(ds, 1):
        if 'loi_kiem' not in d:
            dong.append('%d. %s: ÍT MẪU (%d lần)' % (i, d['ten'], d['n_hoc'] + d['n_kiem']))
            continue
        dong.append('%d. %s → %s' % (i, d['ten'], NHAN[d['nhan']]))
        dong.append('   Lịch sử nghiêng về: giá %s trong %s tới. Phần kiểm: %d lần, đúng chiều %s (lúc thường %s); mỗi lần trước phí %s, '
                    'sau phí %s, lúc thường %s → hơn lúc thường %s; %d/%d coin có lời sau phí; hơn lúc thường ở %d/%d tháng (t = %s).'
                    % ('TĂNG' if d['chieu'] > 0 else 'GIẢM', _tg(d), d['n'], _pt(d['dung'], 1).lstrip('+'), _pt(d['dung_nen'], 1).lstrip('+'),
                       _pt(d['truoc_phi']), _pt(d['loi_kiem']), _pt(d['nen_thuong']), _pt(d['hon_nen']),
                       d['coin_co_loi'], d['so_coin'], d['thang_hon'], d['so_thang'], ('%.1f' % d['t']).replace('.', ',')))
    dong.append(GHI_CHU)
    return '\n'.join(dong)


# ====================== LUU THONG KE DE TRA CUU (file trong Git: thong_ke\\tinh_huong.json) ======================
def _file_tk(goc=None):
    return os.path.join(goc or GOC, 'thong_ke', 'tinh_huong.json')


def luu_thong_ke(goc=None, nguon=None):
    """Gop cac file ket qua trong reports\\tinh_huong (khong vao Git) thanh 1 file thong_ke\\tinh_huong.json (vao Git) de tra cuu ve sau."""
    import time
    goc = goc or GOC
    nguon = nguon or os.path.join(goc, 'reports', 'tinh_huong')

    def lay(ten):
        try:
            with open(os.path.join(nguon, ten + '.json'), encoding='utf-8') as f:
                return json.load(f)
        except (OSError, ValueError):
            return None
    ra = dict(lap_luc=int(time.time() * 1000), phi=PHI, nam_kiem=NAM_KIEM, ghi_chu=GHI_CHU, khung={})
    for k in KHUNG:
        d = lay('tong_hop_%s' % k)
        if d:
            ra['khung'][k] = dict(so_coin=d.get('so_coin'), do_luc=d.get('tao_luc'), tinh_huong=d['tinh_huong'])
    d = lay('chot_loi')
    if d:
        ra['chot_loi'] = dict(so_coin=d.get('so_coin'), do_luc=d.get('tao_luc'), tinh_huong=d['tinh_huong'], luc_thuong=d.get('luc_thuong'))
    d = lay('mua_dan')
    if d:
        ra['mua_dan'] = d['ket_qua']
    p = _file_tk(goc)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(ra, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)
    return ra


def doc_thong_ke(goc=None):
    try:
        with open(_file_tk(goc), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _so(v, so=1):
    return '–' if v is None else ('%.*f' % (so, v * 100)).replace('.', ',')


def the_tra_cuu(goc=None, tk=None):
    """Bang tra nhanh (bot /tinhhuong): tinh huong nao da qua kiem chung, giu bao lau, ty le co loi, loi trung binh, lan xau nhat."""
    import time
    tk = tk or doc_thong_ke(goc)
    if not tk or '1h' not in tk.get('khung', {}):
        return 'Chưa có thống kê tình huống (chạy lavita_tinh_huong.py rồi lưu thống kê).'
    ngay = time.strftime('%d/%m/%Y', time.localtime(tk['lap_luc'] / 1000))
    ds = tk['khung']['1h']['tinh_huong']
    chot = {d['ma']: d for d in (tk.get('chot_loi') or {}).get('tinh_huong', [])}
    co = []
    for d in ds:
        c = chot.get(d['ma'], {})
        if d['nhan'] in ('dat', 'yeu') or c.get('nhan') == 'dat':
            co.append((d, c))
    khong = [d['ten'] for d in ds if (d, chot.get(d['ma'], {})) not in co]
    lt = [x for x in tk.get('mua_dan') or [] if x['nhom'] == 'thuong' and x['pa'][0] == 1 and x['pa'][2] is None and x['pa'][3] == 24]
    # B3 (19/12/2026) mau chung
    dat = [d['ten'] for d, _ in co if d['nhan'] == 'dat']
    kl = '%d/%d tình huống có lợi thế sau phí: %d ĐẠT%s, %d YẾU' % (len(co), len(ds), len(dat), (' (' + '; '.join(dat) + ')') if dat else '',
                                                                   sum(d['nhan'] == 'yeu' for d, _ in co))
    if lt:
        kl += '; mua bất kỳ lúc nào giữ 24 giờ: có lời %s%%, TB %s%% mỗi lần' % (_so(lt[0]['co_loi']), _pt(lt[0]['tb']).rstrip('%'))
    ra = ['BẢNG TRA TÌNH HUỐNG – nến 1 giờ – đo %s' % ngay[:5], 'KẾT LUẬN: ' + kl + '.', '',
          '1) TÌNH HUỐNG CÓ LỢI THẾ (kiểm %d–nay, đã trừ phí %s%%)' % (tk['nam_kiem'], _so(tk['phi']))]
    for d, c in co:
        ra.append('   • %s – %s' % (d['ten'], NHAN[d['nhan']] if d['nhan'] in ('dat', 'yeu') else 'chỉ ĐẠT khi đặt sẵn giá bán'))
        if 'loi_kiem' in d:
            ra.append('     Giữ %s (%s): %d lần, đúng chiều %s%% (lúc thường %s%%), TB %s%% mỗi lần, %d/%d coin có lời.' % (
                _tg(d), 'nghiêng TĂNG' if d['chieu'] > 0 else 'nghiêng GIẢM', d['n'], _so(d['dung']), _so(d['dung_nen']), _pt(d['loi_kiem']).rstrip('%'),
                d['coin_co_loi'], d['so_coin']))
        if c.get('nhan') in ('dat', 'yeu') and 'loi_kiem' in c:
            ra.append('     Đặt sẵn giá bán (%s, tối đa 24 giờ): chạm %s%%, có lời %s%% (lúc thường %s%%), TB %s%% mỗi lần.' % (
                ten_pa(tuple(c['tam'])), _so(c['cham']), _so(c['dung']), _so(c['dung_nen']), _pt(c['loi_kiem']).rstrip('%')))
    n = 1
    md = [x for x in tk.get('mua_dan') or [] if x['nhom'] == 'rsi_20' and x['pa'][2] is None and x['pa'][3] == 24]
    if md:
        n += 1
        ra += ['', '%d) RSI DƯỚI 20 – CÁCH BỎ VỐN (bán sau 24 giờ, trên toàn bộ vốn dự định)' % n]
        for x in md:
            ra.append('   • %s: có lời %s%%, TB %s%%, dùng %s%% vốn, 5%% lần xấu nhất %s%%, 1%% lần xấu nhất %s%%.' % (
                'Mua 1 lần' if x['pa'][0] == 1 else 'Chia 3, mỗi nấc thấp hơn %s%%' % _so(x['pa'][1], 0), _so(x['co_loi']), _pt(x['tb']).rstrip('%'),
                _so(x['von'], 0), _pt(x['xau_5'], 1).rstrip('%'), _pt(x['xau_1'], 1).rstrip('%')))
    n += 1
    ra += ['', '%d) CÒN LẠI VÀ KHUNG NGẮN' % n]
    if khong:
        ra.append('   • %d tình huống KHÔNG có lợi thế sau phí (RSI, Bollinger, nến liên tiếp, khối lượng…)' % len(khong))
    for k in ('15m', '5m'):
        x = tk['khung'].get(k)
        if x:
            dat_ = [d['ten'] + ' (giữ %s)' % _tg(d) for d in x['tinh_huong'] if d['nhan'] == 'dat']
            ra.append('   • Khung %s: %s' % ('15 phút' if k == '15m' else '5 phút', ('chỉ ĐẠT: ' + '; '.join(dat_)) if dat_ else 'không tình huống nào đạt'))
    ra += ['', 'Có lời nhiều lần chưa chắc có lãi – xem TB mỗi lần và lần xấu nhất. Giá vào = giá đóng nến, chưa tính trượt giá.',
           'Số liệu đo %s · %s' % (ngay[:5], 'Số liệu tham khảo, không phải khuyến nghị đầu tư.')]
    return '\n'.join(ra)


# ====================== CHAY ======================
def _doc_nen(db_path, coin, khung='1h'):
    import sqlite3
    import pandas as pd
    c = sqlite3.connect('file:%s?mode=ro' % str(db_path).replace('\\', '/'), uri=True)
    try:
        df = pd.read_sql_query("SELECT open_time, open, high, low, close, volume FROM klines WHERE symbol=? AND interval=? ORDER BY open_time",
                               c, params=(coin, khung))
    finally:
        c.close()
    df.index = pd.to_datetime(df.pop('open_time'), unit='ms')
    return df


def chay(coins, db_path, goc=None, in_ra=print, khung='1h', chot=False):
    import time
    goc = goc or GOC
    btc = _doc_nen(db_path, 'BTCUSDT', khung)
    btc_ret = btc['close'].astype(float).pct_change(60 // KHUNG[khung])          # thay doi trong 1 gio qua
    kq = {}
    for i, coin in enumerate(coins, 1):
        kl = btc if coin == 'BTCUSDT' else _doc_nen(db_path, coin, khung)
        if len(kl) < 3000 * (60 // KHUNG[khung]):
            in_ra('%s: bo qua (chi %d nen)' % (coin, len(kl)))
            continue
        kq[coin] = cham_coin_chot(kl, btc_ret) if chot else cham_coin(kl, btc_ret, khung)
        in_ra('%d/%d %s (%d nen)' % (i, len(coins), coin, len(kl)))
    ds = tong_hop(kq, khung, PHUONG_AN, (1,)) if chot else tong_hop(kq, khung)
    ten_file = 'chot_loi' if chot else 'tong_hop_%s' % khung
    tm = os.path.join(goc, 'reports', 'tinh_huong')
    os.makedirs(tm, exist_ok=True)
    ra = dict(tao_luc=int(time.time() * 1000), khung=khung, so_coin=len(kq), phi=PHI, nam_kiem=NAM_KIEM, tinh_huong=ds, ghi_chu=GHI_CHU)
    if chot:
        ra['luc_thuong'] = bang_nen_chot(kq)
    tam = os.path.join(tm, ten_file + '.json.tmp')
    with open(tam, 'w', encoding='utf-8') as f:
        json.dump(ra, f, ensure_ascii=False)
    os.replace(tam, os.path.join(tm, ten_file + '.json'))
    return ra


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description='So tay tinh huong khung 1 gio (chi doc CSDL)')
    ap.add_argument('--coin', nargs='*')
    ap.add_argument('--goc', default=GOC)
    ap.add_argument('--db')
    ap.add_argument('--khung', default='1h', choices=list(KHUNG))
    ap.add_argument('--universe')
    ap.add_argument('--luu-thong-ke', action='store_true', help='gop reports\\tinh_huong -> thong_ke\\tinh_huong.json (vao Git) roi in bang tra')
    ap.add_argument('--chot', action='store_true', help='do phuong an chot loi theo gia cao nhat trong 24 gio (nen 1h)')
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    if a.luu_thong_ke:
        print(the_tra_cuu(tk=luu_thong_ke(a.goc)))
        return 0
    db = a.db or os.path.join(a.goc, 'data', 'btc.sqlite')
    coins = a.coin
    if not coins:
        with open(a.universe or os.path.join(os.path.dirname(db), 'universe.json'), encoding='utf-8') as f:
            coins = [c['symbol'] for c in json.load(f)['coins']]
    ra = chay(coins, db, a.goc, khung=a.khung, chot=a.chot)
    if a.chot:
        for ten, cham, co_loi, tb in ra['luc_thuong']:
            print('LUC THUONG | %s | cham %.1f%% | co loi %.1f%% | trung binh %+.2f%%' % (ten, cham * 100, co_loi * 100, tb * 100))
    print(van_ban_chot(ra['tinh_huong']) if a.chot else van_ban(ra['tinh_huong']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
