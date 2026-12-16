# -*- coding: utf-8 -*-
"""LAVITA L3 (16/12/2026) - XEM KY "PHA BIEN DAU PHIEN" (ORB) tren nen 15 phut THAT (data\\nen_ngan.sqlite): tach phien London / New York,
chieu mua / ban, so voi danh NGUOC CHIEU va VAO NGAU NHIEN, thu 1.296 bien the, kiem tren coin khac, va muc phi hoa von.

ORB (gio dia phuong, co doi gio mua he, chi ngay lam viec): khung `cua_so` phut dau phien -> bien tren / duoi.
  vao='mo'  : nen DONG ngoai bien (+ khoi luong nen do > vol x TB20) -> vao o gia MO nen sau.
  vao='dung': lenh dung dat san o bien, khop ngay khi gia cham bien (gia mo nhay qua -> khop o gia mo). Khoi luong / ATR lay o nen TRUOC
              (nen pha bien chua dong thi chua biet) ; nen pha cham ca 2 bien -> bo phien do.
  Cat lo: 'mid' = 0,55 x bien do (bien do >= 0,6 ATR) ; 'opp' = bien doi dien (1 x bien do) ; 'atr' = 1,5 ATR(14).
  Chot loi: rr x khoang cat lo (None = khong dat) ; het `giu_h` gio -> dong o gia dong. Moi phien toi da 1 lenh.
Mo phong dung lavita_trong_ngay.mo_phong (cat lo truoc chot loi trong cung nen; nen vao cua lenh dung tinh ca phan truoc luc khop -> nghieng ve bat loi).
Thong ke theo TUNG LENH (giu 24 gio co the de len phien hom sau). Chi doc CSDL. Tham khao, khong phai khuyen nghi dau tu.
"""
import itertools
import sqlite3

import numpy as np
import pandas as pd

from lavita.nghien_cuu import lavita_trong_ngay as TN

NAM_KIEM = 2024
PHI = 0.0012
MAC_DINH = dict(cua_so=30, cho=120, vol=1.2, sl='mid', rr=2.0, giu_h=24, vao='mo')            # tham so cua trang goc
V2 = dict(cua_so=30, cho=120, vol=1.2, sl='opp', rr=3.0, giu_h=4, vao='mo')                    # bien the "cat lo bien doi dien" (chon SAU khi xem luoi)
LUOI = dict(cua_so=[15, 30, 60], cho=[60, 120, 240], vol=[0, 1.2], sl=['mid', 'opp', 'atr'], rr=[1.5, 2.0, 3.0, None], giu_h=[4, 8, 24], vao=['mo', 'dung'])
PHIEN = {'L': ('Europe/London', 8, 0), 'N': ('America/New_York', 9, 30)}
COT = ['t', 'vao', 'ch', 'gia', 'kc', 'tp', 'loi', 'ly', 'phien', 'nam']


def orb(d, cb, phien=('N',), cua_so=30, cho=120, vol=1.2, sl='mid', rr=2.0, giu_h=24, vao='mo', kms=900000):
    """-> DataFrame lenh: t (ms vao), vao (vi tri nen vao), ch, gia (vao), kc / tp (% gia), loi (truoc phi), ly (SL / TP / GIO), phien, nam."""
    t, o, h, l, c, v = d.t.values, d.o.values, d.h.values, d.l.values, d.c.values, d.v.values
    mo = sorted((s, p) for p in phien for s in TN._mo_phien(cb['ngay'][0], cb['ngay'][-1], *PHIEN[p]))
    giu = int(giu_h * 3600000 // kms)
    can = cua_so * 60000 // kms
    rows = []
    for s, p in mo:
        a, b = np.searchsorted(t, s), np.searchsorted(t, s + cua_so * 60000)
        if b - a != can or a < 200:
            continue
        hi, lo = h[a:b].max(), l[a:b].min()
        e = np.searchsorted(t, s + (cua_so + cho) * 60000)
        for i in range(b, min(e, len(t) - giu - 2)):
            j = i if vao == 'mo' else i - 1
            if vol and v[j] < vol * cb['vma'][j]:
                continue
            rng = max(cb['atr'][j] * 0.6, hi - lo)
            kc = {'mid': rng * 0.55, 'opp': rng, 'atr': cb['atr'][j] * 1.5}[sl]
            if vao == 'mo':
                ch = 1 if c[i] > hi else -1 if c[i] < lo else 0
                if ch:
                    rows.append((i + 1, ch, o[i + 1], kc, p))
                    break
            else:
                if h[i] > hi and l[i] < lo:
                    break
                if h[i] > hi:
                    rows.append((i, 1, max(hi, o[i]), kc, p))
                    break
                if l[i] < lo:
                    rows.append((i, -1, min(lo, o[i]), kc, p))
                    break
    if not rows:
        return pd.DataFrame(columns=COT)
    vi = np.array([r[0] for r in rows], dtype=np.int64)
    ch = np.array([r[1] for r in rows], dtype=float)
    e = np.array([r[2] for r in rows])
    kc = np.array([r[3] for r in rows])
    slp = e - ch * kc
    tpp = e + ch * kc * rr if rr else np.full(len(e), np.nan)
    oo = o.copy()
    if vao == 'dung':
        oo[vi] = e                                                                      # nen vao: gia "mo" = gia khop (cho quy tac nhay qua cat lo)
    ri, rp = TN.mo_phong(oo, h, l, c, vi, ch, slp, tpp, giu)
    tol = 1e-9 * e
    ly = np.where(np.abs(rp - slp) < tol, 'SL', np.where(np.abs(rp - np.nan_to_num(tpp)) < tol, 'TP', 'GIO'))
    return pd.DataFrame(dict(t=t[vi], vao=vi, ch=ch, gia=e, kc=kc / e, tp=(kc * rr / e) if rr else np.full(len(e), np.nan), loi=ch * (rp / e - 1), ly=ly,
                             phien=np.array([r[4] for r in rows]), nam=pd.to_datetime(t[vi], unit='ms').year.values))


def nguoc_chieu(d, L, rr, giu_h, kms=900000):
    """Cung luc vao, NGUOC chieu, cung khoang cat lo / chot (%) -> loi TB truoc phi (chi cho vao='mo')."""
    if not len(L):
        return float('nan')
    o, h, l, c = d.o.values, d.h.values, d.l.values, d.c.values
    e, ch, kc = L.gia.values, -L.ch.values, L.kc.values
    tp = e * (1 + ch * kc * rr) if rr else np.full(len(e), np.nan)
    _, rp = TN.mo_phong(o, h, l, c, L.vao.values, ch, e * (1 - ch * kc), tp, int(giu_h * 3600000 // kms))
    return float(np.mean(ch * (rp / e - 1)))


def ngau_nhien(d, L, rr, giu_h, ky, lap=40, kms=900000, hat=3):
    """Vao o nen ngau nhien trong giai doan `ky`, cung chieu / cat lo / chot (%) -> mang `lap` loi TB."""
    if not len(L):
        return np.array([])
    tmp = pd.DataFrame(dict(chieu=L.ch.values, kc_pct=L.kc.values, tp_pct=(L.kc.values * rr) if rr else np.full(len(L), np.nan)))
    o, h, l, c = d.o.values, d.h.values, d.l.values, d.c.values
    giu = int(giu_h * 3600000 // kms)
    cho = np.where(ky)[0]
    cho = cho[(cho > 200) & (cho < len(c) - giu - 2)]
    rg = np.random.default_rng(hat)
    ra = []
    for _ in range(lap):
        vi = rg.choice(cho, len(tmp))
        e = o[vi]
        ch = tmp.chieu.values
        tp = e * (1 + ch * tmp.tp_pct.values)
        _, rp = TN.mo_phong(o, h, l, c, vi, ch, e * (1 - ch * tmp.kc_pct.values), tp, giu)
        ra.append(float(np.mean(ch * (rp / e - 1))))
    return np.array(ra)


def luoi(d, cb, phien=('N',)):
    """Moi bien the trong LUOI -> loi TB truoc phi truoc / tu NAM_KIEM."""
    out = []
    for combo in itertools.product(*LUOI.values()):
        p = dict(zip(LUOI, combo))
        L = orb(d, cb, phien, **p)
        if not len(L):
            continue
        a, b = L[L.nam < NAM_KIEM], L[L.nam >= NAM_KIEM]
        out.append(dict(p, n1=len(a), g1=a.loi.mean() if len(a) else np.nan, n2=len(b), g2=b.loi.mean() if len(b) else np.nan))
    return pd.DataFrame(out)


def phi_thuc(L, cach):
    """Phi tung lenh: '0,12' / '0,10' (taker 0,045% x2 + truot) / 'maker' (vao taker 0,05%, chot loi bang lenh gioi han 0,018%, con lai taker 0,05%)."""
    if cach == 'maker':
        return 0.0005 + np.where(L.ly.values == 'TP', 0.00018, 0.0005)
    return np.full(len(L), {'0,12': 0.0012, '0,10': 0.0010}[cach])


def theo_R(L, phi):
    """-> (loi TB/lenh sau phi theo %, tong R, sut sau nhat R, so quy co loi, so quy)."""
    net = L.loi.values - phi
    nR = net / L.kc.values
    cum = np.cumsum(nR)
    sut = float((np.maximum.accumulate(np.r_[0, cum])[1:] - cum).max()) if len(cum) else float('nan')
    q = pd.Series(nR, index=pd.to_datetime(L.t.values, unit='ms')).resample('QS').sum()
    return float(net.mean()), float(cum[-1]) if len(cum) else float('nan'), sut, int((q > 0).sum()), len(q)


def coin_co_lich_su(db_ngan, truoc_ms=1640995200000):
    c = sqlite3.connect('file:%s?mode=ro' % str(db_ngan).replace(chr(92), '/'), uri=True, timeout=30)
    try:
        return [r[0] for r in c.execute("SELECT symbol FROM klines WHERE interval='15m' GROUP BY symbol HAVING MIN(open_time) < ?", (truoc_ms,))]
    finally:
        c.close()
