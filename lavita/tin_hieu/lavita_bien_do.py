# -*- coding: utf-8 -*-
"""LAVITA F1 (21/11/2026) - BIEN DO DAO DONG: trong suot khung thoi gian toi, gia CAO NHAT va THAP NHAT nam trong khoang nao voi xac suat 50 / 70 / 80 / 90%.
Khac "vung 70%" cua mo hinh (chi noi ve GIA DONG o cuoi khung): day la vung ma gia KHONG RA KHOI trong ca khung (tinh theo gia cao / thap nhat cua nen 1 gio).

Cach tinh (khong dung mo hinh hoc may, khong doi mo hinh dang chay):
  1. Do dao dong hien tai cua coin: sigma = can cua trung binh mu (span 72 nen) cua binh phuong thay doi gia 1 gio; khung H gio -> sigma x can(H).
  2. Tren lich su, do "gia len cao nhat / xuong thap nhat bao nhieu LAN sigma" trong H gio toi -> he so A (phia tren), B (phia duoi) sao cho
     gia nam TRON trong [gia x (1 - B x sigma), gia x (1 + A x sigma)] dung P% so lan.
  3. He so hoc tren du lieu TRUOC NAM_KIEM, kiem tren du lieu tu NAM_KIEM: ty le nam tron that phai sat P%.
He so luu trong Git: thong_ke\\bien_do.json. Moi gio tinh bien do hien tai cho cac coin -> reports\\bien_do\\hien_tai.json (trang + bot doc file nay).
Chi doc CSDL, khong goi mang. Tham khao, khong phai khuyen nghi dau tu.
"""
import json
import os
import sqlite3
import sys
import time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # goc repo (file nay nam trong lavita\<nhom>\)
GIO = 3600000
SPAN = 72
KHUNG = [('1h', '1 giờ', 1), ('4h', '4 giờ', 4), ('8h', '8 giờ', 8), ('1d', '1 ngày', 24), ('1w', '1 tuần', 168)]
MUC_XS = (0.5, 0.7, 0.8, 0.9)
NAM_KIEM = 2024
GHI_CHU = ('Biên độ dao động: vùng mà giá cao nhất và thấp nhất của cả khung nằm trọn trong đó. Tính từ độ dao động hiện tại và thống kê quá khứ, không dự đoán hướng. '
           'Tin tức bất ngờ có thể phá vùng. Quá khứ không bảo đảm tương lai. Tham khảo, không phải khuyến nghị đầu tư.')


# ====================== SIGMA (2 ban: numpy cho phep do, thuan Python cho gio hien tai - co test doi chieu) ======================
def sigma_np(c):
    """sigma 1 gio tai moi nen (chi dung gia toi nen do). c: mang gia dong."""
    import numpy as np
    import pandas as pd
    r2 = pd.Series(np.diff(np.log(c), prepend=np.log(c[0])) ** 2)
    return np.sqrt(r2.ewm(span=SPAN, adjust=False).mean().values)


def sigma_thuan(dong):
    """sigma 1 gio tai nen CUOI (chi thu vien chuan). dong: danh sach gia dong, cu -> moi."""
    import math
    a, v, truoc = 2.0 / (SPAN + 1), 0.0, None
    for x in dong:
        r2 = 0.0 if truoc is None else math.log(x / truoc) ** 2
        v = r2 if truoc is None else v + a * (r2 - v)
        truoc = x
    return math.sqrt(v)


# ====================== HOC HE SO + KIEM ======================
CUA_SO_TV = 720               # so nen de lay muc dao dong "thuong" (trung vi 30 ngay)
DS_G = (0.0, 0.25, 0.5, 0.75)  # cac muc keo sigma ve muc thuong de thu (0 = khong keo)


def sigma_hc_np(c, g=0.0):
    """sigma 1 gio DA DIEU CHINH theo che do bien dong: s x (trung vi 30 ngay truoc / s) ^ g. g = 0 -> sigma goc.
    Ly do: ngay sau cu bien dong manh sigma vot len roi lui dan ve muc thuong; dung nguyen sigma thi vung qua rong (va qua hep luc yen ang)."""
    import numpy as np
    import pandas as pd
    s = sigma_np(c)
    if not g:
        return s
    tv = pd.Series(s).rolling(CUA_SO_TV, min_periods=CUA_SO_TV // 2).median().shift(1).values
    with np.errstate(divide='ignore', invalid='ignore'):
        k = np.where(np.isfinite(tv) & (tv > 0) & (s > 0), (tv / s) ** g, 1.0)
    return s * k


def sigma_hien_tai(dong, g=0.0):
    """Nhu sigma_hc_np nhung chi tai nen CUOI va chi dung thu vien chuan. dong: gia dong cu -> moi (nen co >= ~1000 nen khi g > 0)."""
    import math
    a, v, truoc, ds = 2.0 / (SPAN + 1), 0.0, None, []
    for x in dong:
        r2 = 0.0 if truoc is None else math.log(x / truoc) ** 2
        v = r2 if truoc is None else v + a * (r2 - v)
        truoc = x
        ds.append(math.sqrt(v))
    s = ds[-1]
    cu = sorted(ds[-CUA_SO_TV - 1:-1])
    n = len(cu)
    tv = None if n < CUA_SO_TV // 2 else cu[n // 2] if n % 2 else (cu[n // 2 - 1] + cu[n // 2]) / 2
    if g is None:
        return s, tv                                   # de tu keo theo tung khung (sigma_khung)
    return keo(s, tv, g)


def keo(s, tv, g):
    """Keo sigma ve muc thuong: s x (tv / s) ^ g."""
    return s * (tv / s) ** g if g and tv and tv > 0 and s > 0 else s


def g_cua(tk, key):
    """Muc keo cua khung `key` trong file he so (ban cu: 1 so chung / khong co -> 0)."""
    g = (tk or {}).get('g')
    return float(g.get(key, 0.0)) if isinstance(g, dict) else float(g or 0.0)


def sigma_khung(s, tv, tk):
    """-> {khung: sigma 1 gio da keo theo muc cua khung do}."""
    return {key: keo(s, tv, g_cua(tk, key)) for key, _, _ in KHUNG}


def chuan_hoa(h, l, c, H, g=0.0):
    """-> (a, b, hop_le): gia len cao nhat / xuong thap nhat trong H nen toi, tinh bang so LAN sigma x can(H). Chi so cung do dai voi c."""
    import numpy as np
    import pandas as pd
    s = sigma_hc_np(c, g) * np.sqrt(H)
    len_ = pd.Series(h[::-1]).rolling(H).max().values[::-1]          # max(h[t .. t+H-1])
    xuong = pd.Series(l[::-1]).rolling(H).min().values[::-1]
    len_ = np.roll(len_, -1)                                         # -> max(h[t+1 .. t+H])
    xuong = np.roll(xuong, -1)
    ok = np.zeros(len(c), bool)
    ok[SPAN * 3:len(c) - H] = True
    ok &= s > 0
    with np.errstate(divide='ignore', invalid='ignore'):
        a = np.maximum(len_ / c - 1, 0) / s
        b = np.maximum(1 - xuong / c, 0) / s
    ok &= np.isfinite(a) & np.isfinite(b)
    return a, b, ok


PV = [i / 100 for i in range(1, 100)]          # luoi phan vi 1% .. 99% cua "len / xuong toi da bao nhieu lan sigma" -> xac suat cham 1 muc gia
K_CHAM = (0.5, 1.0, 1.5, 2.0, 3.0)             # cac khoang cach (tinh bang lan sigma) dung de kiem xac suat cham


def dong_chuan_hoa(c, H, g=0.0):
    """Thay doi gia DONG sau H nen, tinh bang so lan sigma x can(H) (co dau). Cung do dai voi c; cuoi day = nan."""
    import numpy as np
    s = sigma_hc_np(c, g) * np.sqrt(H)
    z = np.full(len(c), np.nan)
    with np.errstate(divide='ignore', invalid='ignore'):
        z[:-H] = (c[H:] / c[:-H] - 1) / s[:-H]
    return z


def xs_cham(tk, key, k, phia):
    """Xac suat gia CHAM muc cach gia hien tai k lan (sigma x can(H)) ve phia 'len' / 'xuong' trong khung `key`. Chi thu vien chuan.
    Noi suy tren luoi phan vi; ngoai luoi -> 0.995 / 0.005 (khong ngoai suy)."""
    g = ((tk.get('pv') or {}).get(key) or {}).get('a' if phia == 'len' else 'b')
    if not g or k <= 0:
        return None if not g else 1.0
    if k <= g[0]:
        return 0.995
    if k >= g[-1]:
        return 0.005
    for i in range(1, len(g)):
        if k <= g[i]:
            w = (k - g[i - 1]) / (g[i] - g[i - 1]) if g[i] > g[i - 1] else 0.0
            return 1 - (PV[i - 1] + w * (PV[i] - PV[i - 1]))
    return 0.005


def tim_he_so(a, b, P):
    """Tim muc phan vi q sao cho P(a <= A_q va b <= B_q) = P. -> (A, B, q)."""
    import numpy as np
    lo, hi = P, 1.0
    for _ in range(40):
        q = (lo + hi) / 2
        A, B = np.quantile(a, q), np.quantile(b, q)
        if ((a <= A) & (b <= B)).mean() < P:
            lo = q
        else:
            hi = q
    return float(A), float(B), float(q)


def chon_g(coin_nen, H=24, in_ra=None):
    """Chon muc keo sigma ve muc thuong (g) tren phan HOC: g nao cho vung gia dong 70% co DIEM KHOANG (interval score) thap nhat o khung 1 ngay.
    Diem khoang thuong ca vung rong lan viec ra ngoai vung -> thap hon = vung vua hep vua trung."""
    import numpy as np
    diem = {}
    for g in DS_G:
        Z, S = [], []
        for kl in coin_nen.values():
            c = kl['close'].astype(float).values
            s = sigma_hc_np(c, g) * np.sqrt(H)
            z = dong_chuan_hoa(c, H, g)
            ok = np.isfinite(z) & (s > 0) & (kl.index.year.values < NAM_KIEM)
            ok[:CUA_SO_TV + SPAN * 3] = False
            vt = np.flatnonzero(ok)[::max(1, H // 4)]
            Z.append(z[vt])
            S.append(s[vt])
        Z, S = np.concatenate(Z), np.concatenate(S)
        d, t = np.quantile(Z, 0.15), np.quantile(Z, 0.85)
        y, lo, hi = Z * S, d * S, t * S
        diem[g] = float(np.mean((hi - lo) + 2 / 0.3 * np.clip(lo - y, 0, None) + 2 / 0.3 * np.clip(y - hi, 0, None)))
        if in_ra:
            in_ra('g = %.2f: diem khoang 70%% = %.5f' % (g, diem[g]))
    return min(diem, key=diem.get), diem


def hoc_va_kiem(coin_nen, in_ra=None, g=None):
    """coin_nen: {coin: DataFrame nen 1h co chi so thoi gian}. -> dict he_so[khung][P] + kiem (ty le nam tron that o phan KIEM, theo coin va theo nam)."""
    import numpy as np
    import pandas as pd
    g_co_dinh = g
    ra = dict(lap_luc=int(time.time() * 1000), span=SPAN, nam_kiem=NAM_KIEM, so_coin=len(coin_nen), g={}, diem_g={}, he_so={}, kiem={}, kiem_che_do={}, ghi_chu=GHI_CHU)
    for key, ten, H in KHUNG:
        buoc = max(1, H // 4)
        if g_co_dinh is None:                          # moi khung 1 muc keo rieng, chon tren phan HOC
            g, ra['diem_g'][key] = chon_g(coin_nen, H)
        else:
            g = g_co_dinh
        ra['g'][key] = g
        hoc_a, hoc_b, hoc_z, kiem, kz, kr = [], [], [], {}, [], []
        for coin, kl in coin_nen.items():
            h, l, c = (kl[k].astype(float).values for k in ('high', 'low', 'close'))
            a, b, ok = chuan_hoa(h, l, c, H, g)
            z = dong_chuan_hoa(c, H, g)
            nam = kl.index.year.values
            ok[:CUA_SO_TV + SPAN * 3] = False
            s0 = sigma_np(c)
            with np.errstate(divide='ignore', invalid='ignore'):
                r = s0 / pd.Series(s0).rolling(CUA_SO_TV, min_periods=CUA_SO_TV // 2).median().shift(1).values      # che do: sigma goc so voi muc thuong
            vt = np.flatnonzero(ok)[::buoc]
            m_hoc = nam[vt] < NAM_KIEM
            hoc_a.append(a[vt][m_hoc])
            hoc_b.append(b[vt][m_hoc])
            hoc_z.append(z[vt][m_hoc])
            kz.append(z[vt][~m_hoc])
            kr.append(r[vt][~m_hoc])
            kiem[coin] = (a[vt][~m_hoc], b[vt][~m_hoc], nam[vt][~m_hoc])
        A_, B_, Z_ = np.concatenate(hoc_a), np.concatenate(hoc_b), np.concatenate(hoc_z)
        KZ, KR = np.concatenate(kz), np.concatenate(kr)
        KA = np.concatenate([x[0] for x in kiem.values()])
        KB = np.concatenate([x[1] for x in kiem.values()])
        ra['he_so'][key], ra['kiem'][key] = {}, {}
        ra.setdefault('pv', {})[key] = dict(a=[round(float(x), 4) for x in np.quantile(A_, PV)], b=[round(float(x), 4) for x in np.quantile(B_, PV)])
        ra.setdefault('kiem_cham', {})[key] = [dict(k=k, len_du_bao=float((A_ >= k).mean()), len_that=float((KA >= k).mean()) if len(KA) else None,
                                                    xuong_du_bao=float((B_ >= k).mean()), xuong_that=float((KB >= k).mean()) if len(KB) else None) for k in K_CHAM]
        ra.setdefault('kiem_dong', {})[key] = {}
        for P in MUC_XS:
            A, B, q = tim_he_so(A_, B_, P)
            A1, B1 = float(np.quantile(A_, P)), float(np.quantile(B_, P))          # 1 phia: P% so lan gia khong len qua A1 / khong xuong qua B1
            Zd, Zt = float(np.quantile(Z_, (1 - P) / 2)), float(np.quantile(Z_, (1 + P) / 2))   # vung GIA DONG cuoi khung (thong ke, khong phai mo hinh)
            ra['he_so'][key]['%d' % round(P * 100)] = dict(A=round(A, 4), B=round(B, 4), A1=round(A1, 4), B1=round(B1, 4), Zd=round(Zd, 4), Zt=round(Zt, 4),
                                                         n_hoc=int(len(A_)))
            ra['kiem_dong'][key]['%d' % round(P * 100)] = float(((KZ >= Zd) & (KZ <= Zt)).mean()) if len(KZ) else None
            if P == 0.7:                                   # do trung cua vung gia dong 70% theo che do bien dong (phan kiem)
                tr = (KZ >= Zd) & (KZ <= Zt)
                ra['kiem_che_do'][key] = {ten: dict(n=int(mk.sum()), trung=float(tr[mk].mean()) if mk.any() else None) for ten, mk in (
                    ('yen', KR < 0.7), ('thuong', (KR >= 0.7) & (KR < 1.3)), ('cao', (KR >= 1.3) & (KR < 2)), ('rat_cao', KR >= 2))}
            theo_coin, tat, theo_nam = [], [], {}
            for coin, (a, b, nam) in kiem.items():
                if len(a) < 200:
                    continue
                trong = (a <= A) & (b <= B)
                theo_coin.append(float(trong.mean()))
                tat.append(trong)
                for y in np.unique(nam):
                    o = theo_nam.setdefault(int(y), [0, 0])
                    o[0] += int(len(trong[nam == y]))
                    o[1] += int(trong[nam == y].sum())
            tat = np.concatenate(tat) if tat else np.zeros(0, bool)
            ra['kiem'][key]['%d' % round(P * 100)] = dict(
                n=int(len(tat)), trong=float(tat.mean()) if len(tat) else None, so_coin=len(theo_coin),
                coin_thap=float(np.min(theo_coin)) if theo_coin else None, coin_giua=float(np.median(theo_coin)) if theo_coin else None,
                coin_cao=float(np.max(theo_coin)) if theo_coin else None, nam={str(y): round(v[1] / v[0], 4) for y, v in sorted(theo_nam.items()) if v[0]})
        if in_ra:
            in_ra('%s (g = %.2f): %s' % (key, g, {p: round(x['trong'], 3) for p, x in ra['kiem'][key].items() if x['trong'] is not None}))
    return ra


# ====================== FILE ======================
def _file_tk(goc=None):
    return os.path.join(goc or GOC, 'thong_ke', 'bien_do.json')


def _file_ht(goc=None):
    return os.path.join(goc or GOC, 'reports', 'bien_do', 'hien_tai.json')


def _doc(p):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _ghi(p, d, **kw):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, **kw)
    os.replace(p + '.tmp', p)


def doc_thong_ke(goc=None):
    return _doc(_file_tk(goc))


def doc_hien_tai(goc=None):
    return _doc(_file_ht(goc))


# ====================== HIEN TAI (chi thu vien chuan) ======================
def bien_do(gia, sigma, tk):
    """gia hien tai + sigma 1 gio + he so -> {khung: {P: dict(duoi, tren, pt_duoi, pt_tren)}}."""
    ra = {}
    for key, ten, H in KHUNG:
        s = (sigma[key] if isinstance(sigma, dict) else sigma) * H ** 0.5
        ra[key] = {}
        for P, x in (tk.get('he_so', {}).get(key) or {}).items():
            ra[key][P] = dict(duoi=gia * (1 - x['B'] * s), tren=gia * (1 + x['A'] * s), pt_duoi=-x['B'] * s, pt_tren=x['A'] * s,
                              duoi_1=gia * (1 - x['B1'] * s), tren_1=gia * (1 + x['A1'] * s))
            if 'Zd' in x:                                              # vung gia DONG cuoi khung
                ra[key][P].update(dong_duoi=gia * (1 + x['Zd'] * s), dong_tren=gia * (1 + x['Zt'] * s), pt_dong_duoi=x['Zd'] * s, pt_dong_tren=x['Zt'] * s)
    return ra


def tinh_hien_tai(goc=None, db_path=None, coins=None, bay_gio=None):
    """Bien do hien tai cua tung coin tu nen 1 gio DA DONG moi nhat. -> dict (cung ghi reports\\bien_do\\hien_tai.json)."""
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    tk = doc_thong_ke(goc)
    if not tk:
        return None
    db_path = db_path or os.path.join(goc, 'data', 'btc.sqlite')
    if not coins:
        try:
            with open(os.path.join(goc, 'data', 'universe.json'), encoding='utf-8') as f:
                coins = [x['symbol'] for x in json.load(f)['coins']]
        except (OSError, ValueError, KeyError):
            coins = ['BTCUSDT']
    c = sqlite3.connect('file:%s?mode=ro' % str(db_path).replace(chr(92), '/'), uri=True, timeout=30)
    ra = dict(tao_luc=bay_gio, coin={})
    try:
        for coin in coins:
            r = c.execute("SELECT open_time, close FROM klines WHERE symbol=? AND interval='1h' AND open_time<=? ORDER BY open_time DESC LIMIT ?",
                          (coin, bay_gio - GIO, CUA_SO_TV + SPAN * 6)).fetchall()[::-1]
            if len(r) < SPAN * 3:
                continue
            gia, (s, tv) = float(r[-1][1]), sigma_hien_tai([float(x[1]) for x in r], None)
            if s <= 0:
                continue
            ra['coin'][coin] = dict(gia=gia, luc=int(r[-1][0]) + GIO, sigma=s, sigma_thuong=tv, khung=bien_do(gia, sigma_khung(s, tv, tk), tk),
                                    khung_chua_dc=bien_do(gia, s, tk['chua_dc']) if tk.get('chua_dc') else None)
    finally:
        c.close()
    _ghi(_file_ht(goc), ra)
    return ra


def moi_gio(goc=None, db_path=None, log=None):
    """Goi tu lich moi gio. Khong bao gio nem loi."""
    try:
        ra = tinh_hien_tai(goc, db_path)
        if log and ra:
            log('Bien do dao dong: %d coin' % len(ra['coin']))
    except Exception as e:
        if log:
            log('Bien do dao dong loi: %s' % e)


def _p(v, so=1, dau=False):
    return '–' if v is None else (('%+.*f' if dau else '%.*f') % (so, v * 100)).replace('.', ',').replace('-', '−') + '%'


def _gia(v):
    so = 0 if v >= 1000 else 2 if v >= 10 else 4 if v >= 0.1 else 6
    return ('{:,.%df}' % so).format(v).replace(',', ' ').replace('.', ',').replace(' ', '.')


def van_ban(goc=None, coin='BTCUSDT', P='70'):
    """Bot /biendo [coin] [50|70|80|90]."""
    goc = goc or GOC
    ht, tk = doc_hien_tai(goc), doc_thong_ke(goc)
    x = (ht or {}).get('coin', {}).get(coin)
    if not x or not tk:
        return 'Chưa có biên độ dao động của %s (tự tính trong lần cập nhật mỗi giờ).' % coin.replace('USDT', '')
    if P not in ('50', '70', '80', '90'):
        P = '70'
    g = time.strftime('%H:%M %d/%m', time.localtime(x['luc'] / 1000))
    ten = coin.replace('USDT', '')
    ty = (x['sigma'] / x['sigma_thuong']) if x.get('sigma_thuong') else None
    muc = None if ty is None else ('CAO' if ty >= 1.3 else 'THẤP' if ty < 0.7 else 'bình thường')
    b1 = x['khung'].get('1d', {}).get(P)
    kl = 'Giá %s' % _gia(x['gia'])
    if b1:
        kl += '; 1 ngày tới %s%% số lần giá cao / thấp nhất nằm trọn trong %s – %s (%s / %s)' % (P, _gia(b1['duoi']), _gia(b1['tren']), _p(b1['pt_duoi'], 1, True), _p(b1['pt_tren'], 1, True))
    if muc:
        kl += '; mức dao động đang %s (%s lần mức thường 30 ngày)' % (muc, ('%.1f' % ty).replace('.', ','))
    # B3 (19/12/2026) mau chung
    ra = ['BIÊN ĐỘ DAO ĐỘNG %s – mức %s%% – %s' % (ten, P, g), 'KẾT LUẬN: ' + kl + '.', '', '1) THEO KHUNG (đã điều chỉnh theo mức dao động)']
    for key, ten_k, H in KHUNG:
        b = x['khung'].get(key, {}).get(P)
        k = ((tk.get('kiem') or {}).get(key) or {}).get(P) or {}
        if b:
            ra.append('   • %s tới: %s – %s (%s / %s)%s' % (ten_k, _gia(b['duoi']), _gia(b['tren']), _p(b['pt_duoi'], 1, True), _p(b['pt_tren'], 1, True),
                                                             '' if k.get('trong') is None else ' · kiểm chứng: nằm trọn %s số lần' % _p(k['trong'], 0)))
            c0 = ((x.get('khung_chua_dc') or {}).get(key) or {}).get(P)
            if c0 and abs(c0['tren'] / b['tren'] - 1) + abs(c0['duoi'] / b['duoi'] - 1) > 0.0005:
                ra.append('     chưa điều chỉnh: %s – %s (%s / %s)' % (_gia(c0['duoi']), _gia(c0['tren']), _p(c0['pt_duoi'], 1, True), _p(c0['pt_tren'], 1, True)))
    ra += ['', '%s%% số lần giá cao và thấp nhất của cả khung nằm trọn trong khoảng; không đoán hướng, tin bất ngờ có thể phá vùng. '
               '"Chưa điều chỉnh" = dùng nguyên mức dao động hiện tại.' % P,
           'Mức khác: /biendo %s 50 · 80 · 90' % ten.lower(),
           'Số liệu %s · %s' % (g[:5], 'Số liệu tham khảo, không phải khuyến nghị đầu tư.')]
    return '\n'.join(ra)


# ====================== CHAY ======================
def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description='Bien do dao dong (chi doc CSDL)')
    ap.add_argument('--goc', default=GOC)
    ap.add_argument('--db')
    ap.add_argument('--hoc', action='store_true', help='hoc he so + kiem tren toan bo lich su -> thong_ke\\bien_do.json')
    ap.add_argument('--coin', default='BTCUSDT')
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    db = a.db or os.path.join(a.goc, 'data', 'btc.sqlite')
    if a.hoc:
        import pandas as pd
        with open(os.path.join(os.path.dirname(db), 'universe.json'), encoding='utf-8') as f:
            coins = [x['symbol'] for x in json.load(f)['coins']]
        c = sqlite3.connect('file:%s?mode=ro' % db.replace(chr(92), '/'), uri=True, timeout=30)
        nen = {}
        for coin in coins:
            df = pd.read_sql_query("SELECT open_time, high, low, close FROM klines WHERE symbol=? AND interval='1h' ORDER BY open_time", c, params=(coin,))
            if len(df) >= 3000:
                df.index = pd.to_datetime(df.pop('open_time'), unit='ms')
                nen[coin] = df
        c.close()
        tk = hoc_va_kiem(nen, print)                                   # da dieu chinh theo che do bien dong (moi khung 1 muc keo)
        cd = hoc_va_kiem(nen, print, g=0.0)                            # chua dieu chinh - giu de hien CA HAI canh nhau
        tk['chua_dc'] = {k: cd[k] for k in ('g', 'he_so', 'pv', 'kiem', 'kiem_dong', 'kiem_cham', 'kiem_che_do')}
        _ghi(_file_tk(a.goc), tk, indent=1)
    tinh_hien_tai(a.goc, db)
    print(van_ban(a.goc, a.coin))
    return 0


if __name__ == '__main__':
    sys.exit(main())
