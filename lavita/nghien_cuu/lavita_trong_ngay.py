# -*- coding: utf-8 -*-
"""LAVITA L1 (16/12/2026) - DO LAI 5 MO HINH GIAO DICH TRONG NGAY (tham khao trang "BTC Intraday Quant Arena") tren nen 5 / 15 phut THAT
cua BTC (data\\nen_ngan.sqlite, 2019 -> nay), so voi VAO LENH NGAU NHIEN cung cach dat cat lo / chot loi.

Chi lay cac mo hinh CHI CAN GIA + KHOI LUONG (OI / funding / basis / tin vi mo cua trang goc la so tu sinh -> khong lay):
  orb    Pha bien dau phien (London 08:00, New York 09:30 gio dia phuong, co tinh doi gio mua he) - 30 phut dau, khoi luong > 1,2 x TB20
  mr     Hoi quy ve VWAP phien (00:00 UTC): cham VWAP -/+ 2 sigma, nen dao chieu, ADX <= 28 ; chot o VWAP
  sweep  Quet thanh khoan: rau xuyen day/dinh ngay truoc (PDH/PDL) hoac bien phien A (00-07 UTC, chi dung SAU khi phien A xong)
  sq     Nen bien dong: Bollinger nam trong Keltner >= 3 nen roi bung ra
  lop5   Bo 5 lop dong thuan (EMA 9/21/50, VWAP, Supertrend + SAR, RSI, khoi luong) - moc so sanh
  sw     Tu chuyen theo ADX(14): ADX >= 25 dung orb, ADX < 25 dung mr (KHONG chong lenh, khac trang goc)

Quy tac chung (giu dung tham so mac dinh cua trang goc, KHONG chinh tham so tren du lieu nay -> ca 2 giai doan deu la "chua thay truoc"):
  tin hieu tinh luc nen i DONG, vao lenh o gia MO nen i+1 ; nen cham ca cat lo lan chot loi -> tinh cat lo ;
  gia mo nhay qua cat lo -> khop o gia mo (khong dep hon) ; giu toi da 1 ngay roi dong o gia dong ; 1 lenh mot luc, nghi 2 nen sau khi dong.
  Phi + truot: PHI moi lenh (khu hoi). Funding khong tinh (giu duoi 1 ngay).
Ngau nhien: moi lenh cua mo hinh -> vao o 1 nen ngau nhien CUNG giai doan, CUNG chieu, CUNG khoang cat lo / chot loi (theo %), lap SO_LAP lan.
  "Hon ngau nhien" = loi TB truoc phi cua mo hinh cao hon ca SO_LAP lan ngau nhien (tuc ~ muc 1/SO_LAP).
Chi doc CSDL, khong goi mang. Tham khao, khong phai khuyen nghi dau tu.
"""
import os
import sqlite3
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

PHI = 0.0012                       # 0,06% moi chieu (phi taker ~0,05% + truot ~0,01%)
NAM_KIEM = 2024
SO_LAP = 40
COOLDOWN = 2
KHUNG_MS = {'5m': 300000, '15m': 900000}
MO_HINH = [('orb', 'Phá biên đầu phiên (ORB)'), ('mr', 'Hồi quy về VWAP'), ('sweep', 'Quét thanh khoản (PDH/PDL, phiên Á)'),
           ('sq', 'Nén biến động (BB trong Keltner)'), ('lop5', 'Bộ 5 lớp đồng thuận (mốc so sánh)'), ('sw', 'Tự chuyển theo ADX: ORB / VWAP')]
TEN = dict(MO_HINH)


# ------------------------------------------------------------------ du lieu
def doc_nen(db_ngan, sym='BTCUSDT', khung='15m'):
    """-> DataFrame(t ms UTC, o, h, l, c, v) tang dan; thieu file / thieu nen -> None."""
    if not os.path.isfile(db_ngan):
        return None
    c = sqlite3.connect('file:%s?mode=ro' % str(db_ngan).replace(chr(92), '/'), uri=True, timeout=30)
    try:
        r = c.execute('SELECT open_time, open, high, low, close, volume FROM klines WHERE symbol=? AND interval=? ORDER BY open_time', (sym, khung)).fetchall()
    finally:
        c.close()
    if len(r) < 5000:
        return None
    a = np.array(r, dtype=float)
    return pd.DataFrame(dict(t=a[:, 0].astype('int64'), o=a[:, 1], h=a[:, 2], l=a[:, 3], c=a[:, 4], v=a[:, 5]))


# ------------------------------------------------------------------ chi bao (numpy)
def _wilder(x, n):
    return pd.Series(x).ewm(alpha=1.0 / n, adjust=False).mean().values


def _tr(h, l, c):
    pc = np.r_[c[0], c[:-1]]
    return np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))


def atr(h, l, c, n=14):
    return _wilder(_tr(h, l, c), n)


def adx(h, l, c, n=14):
    up = np.r_[0.0, h[1:] - h[:-1]]
    dn = np.r_[0.0, l[:-1] - l[1:]]
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr = _wilder(_tr(h, l, c), n)
    with np.errstate(divide='ignore', invalid='ignore'):
        pdi = 100 * _wilder(pdm, n) / tr
        mdi = 100 * _wilder(mdm, n) / tr
        dx = np.nan_to_num(100 * np.abs(pdi - mdi) / (pdi + mdi))
    return _wilder(dx, n)


def rsi(c, n=14):
    d = np.diff(c, prepend=c[0])
    up, dn = _wilder(np.clip(d, 0, None), n), _wilder(np.clip(-d, 0, None), n)
    with np.errstate(divide='ignore', invalid='ignore'):
        return np.nan_to_num(100 - 100 / (1 + up / dn), nan=50.0, posinf=100.0)


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().values


def sma(x, n):
    return pd.Series(x).rolling(n, min_periods=1).mean().values


def supertrend_dir(h, l, c, n=10, k=3.0):
    a = _wilder(_tr(h, l, c), n)
    hl2 = (h + l) / 2
    bu, bl = hl2 + k * a, hl2 - k * a
    m = len(c)
    d = np.ones(m, dtype=np.int8)
    up, lo = bu[0], bl[0]
    for i in range(1, m):
        up = bu[i] if (bu[i] < up or c[i - 1] > up) else up
        lo = bl[i] if (bl[i] > lo or c[i - 1] < lo) else lo
        if d[i - 1] == 1:
            d[i] = -1 if c[i] < lo else 1
        else:
            d[i] = 1 if c[i] > up else -1
    return d


def sar(h, l, step=0.02, mx=0.2):
    m = len(h)
    s = np.empty(m)
    up = True
    ep, af, cur = h[0], step, l[0]
    s[0] = cur
    for i in range(1, m):
        nx = cur + af * (ep - cur)
        if up:
            nx = min(nx, l[i - 1], l[i - 2] if i > 1 else l[i - 1])
            if l[i] < nx:
                up, nx, ep, af = False, ep, l[i], step
            elif h[i] > ep:
                ep, af = h[i], min(mx, af + step)
        else:
            nx = max(nx, h[i - 1], h[i - 2] if i > 1 else h[i - 1])
            if h[i] > nx:
                up, nx, ep, af = True, ep, h[i], step
            elif l[i] < ep:
                ep, af = l[i], min(mx, af + step)
        cur = nx
        s[i] = cur
    return s


def chi_bao(d):
    """Moi chi bao tai nen i chi dung du lieu den het nen i (khong nhin truoc)."""
    h, l, c, v, t = d.h.values, d.l.values, d.c.values, d.v.values, d.t.values
    ngay = t // 86400000                                                           # ngay UTC
    gio = (t % 86400000) // 3600000
    tp = (h + l + c) / 3
    vv = np.maximum(v, 1e-9)
    g = pd.DataFrame(dict(n=ngay, pv=tp * vv, v=vv, p2v=tp * tp * vv))
    cs = g.groupby('n')[['pv', 'v', 'p2v']].cumsum()
    vwap = cs.pv.values / cs.v.values
    vsd = np.sqrt(np.maximum(0, cs.p2v.values / cs.v.values - vwap ** 2))
    # dinh / day ngay TRUOC va bien phien A (00-07 UTC) - phien A chi dung tu 07:00 UTC cung ngay
    nd = pd.DataFrame(dict(n=ngay, h=h, l=l))
    hl = nd.groupby('n').agg(h=('h', 'max'), l=('l', 'min'))
    pdh = pd.Series(hl.h.shift(1)).reindex(ngay).values
    pdl = pd.Series(hl.l.shift(1)).reindex(ngay).values
    a = nd[gio < 7].groupby('n').agg(h=('h', 'max'), l=('l', 'min'))
    asia_h = np.where(gio >= 7, a.h.reindex(ngay).values, np.nan)
    asia_l = np.where(gio >= 7, a.l.reindex(ngay).values, np.nan)
    # Bollinger / Keltner 20
    m20 = pd.Series(c).rolling(20).mean().values
    sd20 = pd.Series(c).rolling(20).std(ddof=0).values
    a20 = pd.Series(_tr(h, l, c)).rolling(20).mean().values
    with np.errstate(invalid='ignore'):
        nen_bd = (m20 + 2 * sd20 < m20 + 1.5 * a20) & (m20 - 2 * sd20 > m20 - 1.5 * a20)
    return dict(atr=atr(h, l, c, 14), adx=adx(h, l, c, 14), rsi=rsi(c, 14), ema9=ema(c, 9), ema20=ema(c, 20), ema21=ema(c, 21), ema50=ema(c, 50),
                vma=sma(v, 20), vwap=vwap, vsd=vsd, pdh=pdh, pdl=pdl, asia_h=asia_h, asia_l=asia_l, nen_bd=nen_bd,
                st=supertrend_dir(h, l, c), sar=sar(h, l), ngay=ngay)


# ------------------------------------------------------------------ tin hieu: -> (vi tri nen tin hieu, chieu +1/-1, khoang cat lo (gia), muc chot (gia, nan = theo R:R), R:R)
def _mo_phien(ngay_dau, ngay_cuoi, tz, gio, phut):
    """Moc mo phien (ms UTC) cua tung ngay theo gio dia phuong (tu tinh doi gio mua he)."""
    from zoneinfo import ZoneInfo
    z = ZoneInfo(tz)
    ra = []
    d = datetime(1970, 1, 1) + timedelta(days=int(ngay_dau))
    for _ in range(int(ngay_cuoi - ngay_dau) + 1):
        if d.weekday() < 5:                                                         # chi ngay lam viec (phien chung khoan)
            loc = datetime(d.year, d.month, d.day, gio, phut, tzinfo=z)
            ra.append(int(loc.astimezone(timezone.utc).timestamp() * 1000))
        d += timedelta(days=1)
    return ra


def tin_hieu_orb(d, cb, khung_ms, cua_so=30 * 60000, cho=2 * 3600000, he_so_v=1.2):
    t, h, l, c, v = d.t.values, d.h.values, d.l.values, d.c.values, d.v.values
    mo = sorted(_mo_phien(cb['ngay'][0], cb['ngay'][-1], 'Europe/London', 8, 0) + _mo_phien(cb['ngay'][0], cb['ngay'][-1], 'America/New_York', 9, 30))
    ra = []
    for s in mo:
        a, b = np.searchsorted(t, s), np.searchsorted(t, s + cua_so)
        if b - a != cua_so // khung_ms:                                             # thieu nen trong khung mo phien -> bo
            continue
        hi, lo = h[a:b].max(), l[a:b].min()
        e = np.searchsorted(t, s + cua_so + cho)
        for i in range(b, min(e, len(t) - 1)):
            if v[i] < he_so_v * cb['vma'][i]:
                continue
            rng = max(cb['atr'][i] * 0.6, hi - lo)
            if c[i] > hi:
                ra.append((i, 1, rng * 0.55, np.nan, 2.0))
                break
            if c[i] < lo:
                ra.append((i, -1, rng * 0.55, np.nan, 2.0))
                break
    return ra


def tin_hieu_mr(d, cb, sigma=2.0, max_adx=28):
    o, h, l, c = d.o.values, d.h.values, d.l.values, d.c.values
    sd = np.maximum(cb['atr'] * 0.5, cb['vsd'])
    ok = cb['adx'] <= max_adx
    lg = ok & (l <= cb['vwap'] - sigma * sd) & (c > o)
    sh = ok & (h >= cb['vwap'] + sigma * sd) & (c < o) & ~lg
    i = np.where(lg | sh)[0]
    return [(k, 1 if lg[k] else -1, cb['atr'][k] * 1.5, cb['vwap'][k], 1.8) for k in i]


def tin_hieu_sweep(d, cb, rau=0.35):
    o, h, l, c = d.o.values, d.h.values, d.l.values, d.c.values
    rg = np.maximum(h - l, 1e-9)
    lw, uw = (np.minimum(o, c) - l) / rg, (h - np.maximum(o, c)) / rg
    with np.errstate(invalid='ignore'):
        swl = ((l < cb['pdl']) & (c > cb['pdl'])) | ((l < cb['asia_l']) & (c > cb['asia_l']))
        swh = ((h > cb['pdh']) & (c < cb['pdh'])) | ((h > cb['asia_h']) & (c < cb['asia_h']))
    lg = swl & (lw >= rau)
    sh = swh & (uw >= rau) & ~lg
    i = np.where(lg | sh)[0]
    return [(k, 1, max(cb['atr'][k], c[k] - l[k]), np.nan, 2.2) if lg[k] else (k, -1, max(cb['atr'][k], h[k] - c[k]), np.nan, 2.2) for k in i]


def tin_hieu_sq(d, cb, it_nhat=3):
    o, c = d.o.values, d.c.values
    f = np.nan_to_num(cb['nen_bd']).astype(bool)
    dem = np.zeros(len(f), dtype=np.int32)                                         # so nen nen lien tiep tinh den nen i
    run = 0
    for i in range(len(f)):
        run = run + 1 if f[i] else 0
        dem[i] = run
    truoc = np.r_[0, dem[:-1]]
    bung = ~f & (truoc >= it_nhat)
    lg = bung & (c > cb['ema20']) & (c > o)
    sh = bung & (c < cb['ema20']) & (c < o)
    i = np.where(lg | sh)[0]
    return [(k, 1 if lg[k] else -1, cb['atr'][k] * 1.6, np.nan, 2.2) for k in i]


def tin_hieu_lop5(d, cb, nguong=4):
    o, c, v = d.o.values, d.c.values, d.v.values
    e9, e21, e50, r = cb['ema9'], cb['ema21'], cb['ema50'], cb['rsi']
    lv = ((e9 > e21) & (e21 > e50)).astype(int) + (c > cb['vwap']) + ((cb['st'] == 1) & (cb['sar'] < c)) + ((r > 50) & (r < 72))
    sv = ((e9 < e21) & (e21 < e50)).astype(int) + (c <= cb['vwap']) + ((cb['st'] == -1) & (cb['sar'] > c)) + ((r < 50) & (r > 28))
    vol = v > 1.15 * cb['vma']
    lv = lv + (vol & (c > o))
    sv = sv + (vol & (c <= o))
    lg = (lv >= nguong) & (sv <= 1)
    sh = (sv >= nguong) & (lv <= 1) & ~lg
    i = np.where(lg | sh)[0]
    return [(k, 1 if lg[k] else -1, cb['atr'][k] * 1.5, np.nan, 2.0) for k in i]


def tin_hieu(ma, d, cb, khung_ms):
    if ma == 'orb':
        return tin_hieu_orb(d, cb, khung_ms)
    if ma == 'mr':
        return tin_hieu_mr(d, cb)
    if ma == 'sweep':
        return tin_hieu_sweep(d, cb)
    if ma == 'sq':
        return tin_hieu_sq(d, cb)
    if ma == 'lop5':
        return tin_hieu_lop5(d, cb)
    if ma == 'sw':
        a = cb['adx']
        return sorted([x for x in tin_hieu_orb(d, cb, khung_ms) if a[x[0]] >= 25] + [x for x in tin_hieu_mr(d, cb) if a[x[0]] < 25])
    raise KeyError(ma)


# ------------------------------------------------------------------ mo phong
def mo_phong(o, h, l, c, vao, chieu, sl, tp, giu):
    """Mo phong DOC LAP tung lenh (vectorized). vao = vi tri nen VAO LENH (khop o gia mo), sl / tp = GIA cat lo / chot (tp nan = khong dat).
    -> (vi tri nen thoat, gia thoat). Cat lo truoc chot loi trong cung nen; gia mo vuot qua cat lo -> khop o gia mo; het `giu` nen -> dong o gia dong."""
    n = len(c)
    ra_i = np.empty(len(vao), dtype=np.int64)
    ra_p = np.empty(len(vao))
    for a in range(0, len(vao), 4000):
        v_, ch, s_, t_ = vao[a:a + 4000], chieu[a:a + 4000, None], sl[a:a + 4000, None], tp[a:a + 4000, None]
        idx = np.minimum(v_[:, None] + np.arange(giu)[None, :], n - 1)
        hh, ll, oo = h[idx], l[idx], o[idx]
        cham_sl = np.where(ch > 0, ll <= s_, hh >= s_)
        with np.errstate(invalid='ignore'):
            cham_tp = np.where(ch > 0, hh >= t_, ll <= t_) & ~np.isnan(t_)
        co_sl, co_tp = cham_sl.any(1), cham_tp.any(1)
        j_sl = np.where(co_sl, cham_sl.argmax(1), giu)
        j_tp = np.where(co_tp, cham_tp.argmax(1), giu)
        la_sl = co_sl & (j_sl <= j_tp)
        la_tp = co_tp & ~la_sl
        j = np.where(la_sl, j_sl, np.where(la_tp, j_tp, giu - 1))
        r = np.arange(len(v_))
        oj = oo[r, j]
        s1 = s_[:, 0]
        p_sl = np.where(ch[:, 0] > 0, np.minimum(s1, oj), np.maximum(s1, oj))
        ra_i[a:a + 4000] = idx[r, j]
        ra_p[a:a + 4000] = np.where(la_sl, p_sl, np.where(la_tp, t_[:, 0], c[idx[r, j]]))
    return ra_i, ra_p


def _gia_lenh(o, ds):
    """Tin hieu -> mang (vao, chieu, khoang sl, gia sl, gia tp)."""
    i = np.array([x[0] for x in ds], dtype=np.int64)
    ch = np.array([x[1] for x in ds], dtype=float)
    kc = np.array([x[2] for x in ds], dtype=float)
    muc = np.array([x[3] for x in ds], dtype=float)
    rr = np.array([x[4] for x in ds], dtype=float)
    vao = i + 1
    e = o[vao]
    sl = e - ch * kc
    tp = e + ch * kc * rr
    dung_muc = ~np.isnan(muc) & (ch * (muc - e) > 0)                                 # muc chot rieng (VWAP) chi dung khi nam dung phia
    tp = np.where(dung_muc, muc, tp)
    return vao, ch, kc, sl, tp


def chay_mo_hinh(d, cb, ma, khung_ms, bat_dau=200):
    """-> DataFrame cac lenh KHONG chong nhau: t_vao, vao / ra (vi tri nen), chieu, loi (truoc phi, theo gia), R (truoc phi), kc_pct, tp_pct."""
    o, h, l, c, t = d.o.values, d.h.values, d.l.values, d.c.values, d.t.values
    giu = int(86400000 // khung_ms)
    ds = [x for x in tin_hieu(ma, d, cb, khung_ms) if bat_dau <= x[0] < len(c) - giu - 1 and x[2] > 0]
    if not ds:
        return pd.DataFrame(columns=['t_vao', 'vao', 'ra', 'chieu', 'loi', 'R', 'kc_pct', 'tp_pct'])
    vao, ch, kc, sl, tp = _gia_lenh(o, ds)
    ra_i, ra_p = mo_phong(o, h, l, c, vao, ch, sl, tp, giu)
    chon, ranh = [], -1                                                             # 1 lenh mot luc: tin hieu tai nen i chi nhan khi i > nen thoat + COOLDOWN
    for k in range(len(vao)):
        if vao[k] - 1 > ranh:
            chon.append(k)
            ranh = ra_i[k] + COOLDOWN
    k = np.array(chon)
    e = o[vao[k]]
    loi = ch[k] * (ra_p[k] / e - 1)
    return pd.DataFrame(dict(t_vao=t[vao[k]], vao=vao[k], ra=ra_i[k], chieu=ch[k], loi=loi, R=loi * e / kc[k], kc_pct=kc[k] / e,
                             tp_pct=np.abs(tp[k] - e) / e))


def ngau_nhien(d, lenh, khung_ms, ky, so_lap=SO_LAP, hat=7):
    """Loi TB truoc phi cua `lenh` khi vao o nen ngau nhien cung giai doan (mask `ky` tren vi tri nen), cung chieu / cat lo / chot (%). -> mang so_lap gia tri."""
    o, h, l, c = d.o.values, d.h.values, d.l.values, d.c.values
    giu = int(86400000 // khung_ms)
    cho = np.where(ky)[0]
    cho = cho[(cho > 200) & (cho < len(c) - giu - 1)]
    if not len(lenh) or not len(cho):
        return np.array([])
    rg = np.random.default_rng(hat)
    ch, kc, tpp = lenh.chieu.values, lenh.kc_pct.values, lenh.tp_pct.values
    ra = []
    for _ in range(so_lap):
        vao = rg.choice(cho, len(lenh))
        e = o[vao]
        ri, rp = mo_phong(o, h, l, c, vao, ch, e * (1 - ch * kc), e * (1 + ch * tpp), giu)
        ra.append(float(np.mean(ch * (rp / e - 1))))
    return np.array(ra)


# ------------------------------------------------------------------ tong hop
def thong_ke(lenh, phi=PHI):
    if not len(lenh):
        return None
    net = lenh.loi.values - phi
    nR = lenh.R.values - phi / lenh.kc_pct.values
    cum = np.cumsum(nR)
    sut = float((np.maximum.accumulate(np.r_[0, cum])[1:] - cum).max())
    lai, lo_ = nR[nR > 0].sum(), -nR[nR <= 0].sum()
    thang = pd.Series(nR, index=pd.to_datetime(lenh.t_vao.values, unit='ms')).resample('MS').sum()
    return dict(so=len(lenh), thang=float((net > 0).mean()), truoc=float(lenh.loi.mean()), sau=float(net.mean()), R=float(nR.mean()),
                tong_R=float(cum[-1]), sut_R=sut, pf=float(lai / lo_) if lo_ > 0 else float('inf'), thang_loi=float((thang > 0).mean()) if len(thang) else float('nan'))


def do_tat_ca(db_ngan, khung=('15m', '5m'), sym='BTCUSDT', so_lap=SO_LAP, log=None):
    """-> {khung: dict(d, lenh={ma: DataFrame}, nn={(ma, giai doan): mang ngau nhien}, den=ms nen cuoi)}; thieu du lieu khung nao thi bo khung do."""
    ra = {}
    for k in khung:
        d = doc_nen(db_ngan, sym, k)
        if d is None:
            continue
        cb = chi_bao(d)
        nam = pd.to_datetime(d.t.values, unit='ms').year.values
        kms = KHUNG_MS[k]
        lenh, nn = {}, {}
        for ma, _ in MO_HINH:
            L = chay_mo_hinh(d, cb, ma, kms)
            lenh[ma] = L
            ny = pd.to_datetime(L.t_vao.values, unit='ms').year.values if len(L) else np.array([])
            for gd, m_nen, m_lenh in (('truoc', nam < NAM_KIEM, ny < NAM_KIEM), ('tu', nam >= NAM_KIEM, ny >= NAM_KIEM)):
                nn[(ma, gd)] = ngau_nhien(d, L[m_lenh] if len(L) else L, kms, m_nen, so_lap)
            if log:
                log('%s %s: %d lenh' % (k, ma, len(L)))
        ra[k] = dict(d=d, lenh=lenh, nn=nn, den=int(d.t.values[-1]) + kms)
    return ra
