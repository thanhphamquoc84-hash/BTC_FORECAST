# -*- coding: utf-8 -*-
"""LAVITA D7 (21/11/2026) - so sanh MUA 1 LAN voi CHIA 3 PHAN MUA DAN KHI GIA GIAM (nen 1 gio, chi doc CSDL, khong goi mang).
Chia 3: 1/3 mua ngay o gia dong nen; 1/3 dat san o gia thap hon `buoc`; 1/3 o gia thap hon 2 x `buoc` (khop khi gia THAP NHAT cua nen cham).
Thoat: (a) ban het o gia dong nen cuoi cua so; (b) dat san ban khi gia len `chot` (sau phi) tren GIA VON TRUNG BINH, khong cham thi ban cuoi cua so.
Loi tinh tren TOAN BO so von du dinh (phan chua mua coi nhu loi 0) de so duoc voi mua 1 lan. Phi PHI moi phan da mua.
Nen nao vua khop mua them thi KHONG tinh chot loi trong nen do (than trong, vi khong biet thu tu trong nen).
Chi tinh phan KIEM (tu NAM_KIEM). Tham khao, khong phai khuyen nghi dau tu.
"""
import json
import os
import sys

import lavita_tinh_huong as TH

PHI = TH.PHI
CUA_SO = (24, 72)
BUOC = (0.02, 0.04)
CHOT = (None, 0.02)
PHUONG_AN = [(1, 0.0, ch, w) for w in CUA_SO for ch in CHOT] + [(3, b, ch, w) for w in CUA_SO for b in BUOC for ch in CHOT]


def ten_pa(pa):
    so, buoc, chot, w = pa
    return '%s, %s, tối đa %d giờ' % ('mua 1 lần' if so == 1 else 'chia 3, mỗi nấc thấp hơn %.0f%%' % (buoc * 100),
                                      'bán cuối kỳ' if chot is None else 'chốt +%.0f%% trên giá vốn' % (chot * 100), w)


def mo_phong(c, h, l, vt, pa):
    """-> (loi tren toan bo von du dinh, ty le von da mua) cho tung lan vao tai vt."""
    import numpy as np
    so, buoc, chot, w = pa
    gia = c[vt]
    n = len(vt)
    da_mua = np.ones(n)                       # so phan da mua (phan 1 mua ngay)
    sl = np.ones(n)                           # so luong coin (moi phan mua bang 1 don vi TIEN = gia vao ban dau) -> dung ty le
    tien = np.ones(n)                         # tien da bo (don vi: 1 phan)
    xong = np.zeros(n, bool)
    loi = np.zeros(n)
    for k in range(1, w + 1):
        hi, lo = h[vt + k] / gia, l[vt + k] / gia               # so voi gia vao ban dau
        vua_mua = np.zeros(n, bool)
        for j in range(1, so):
            muc = 1 - j * buoc
            khop = ~xong & (da_mua == j) & (lo <= muc)
            sl[khop] += 1 / muc                                  # 1 phan tien mua o gia `muc`
            tien[khop] += 1
            da_mua[khop] += 1
            vua_mua |= khop
        if chot is not None:
            von_tb = tien / sl                                   # gia von trung binh (so voi gia vao ban dau)
            ban = ~xong & ~vua_mua & (hi >= von_tb * (1 + chot + PHI))
            loi[ban] = tien[ban] * chot / so
            xong |= ban
    con = ~xong
    cuoi = c[vt + w] / gia
    loi[con] = (sl[con] * cuoi[con] - tien[con] - PHI * tien[con]) / so
    return loi, tien / so


def chay(coins, db_path, in_ra=print, buoc_nen=6):
    import numpy as np
    w_max = max(CUA_SO)
    gom = {(nh, pa): [] for nh in ('thuong', 'rsi_20') for pa in PHUONG_AN}
    for i, coin in enumerate(coins, 1):
        kl = TH._doc_nen(db_path, coin)
        if len(kl) < 3000:
            continue
        c, h, l = (kl[x].astype(float).values for x in ('close', 'high', 'low'))
        kiem = kl.index.year.values >= TH.NAM_KIEM
        hop_le = np.arange(len(c)) + w_max < len(c)
        dk = TH.dieu_kien(kl)['rsi_20']
        vt_th = np.flatnonzero(dk & kiem & hop_le)
        vt_th = vt_th[np.diff(vt_th, prepend=-10 ** 9) >= 24]
        vt_nen = np.flatnonzero(kiem & hop_le)[::buoc_nen]
        for nh, vt in (('thuong', vt_nen), ('rsi_20', vt_th)):
            if not len(vt):
                continue
            for pa in PHUONG_AN:
                gom[(nh, pa)].append(np.column_stack(mo_phong(c, h, l, vt, pa)))
        in_ra('%d/%d %s' % (i, len(coins), coin))
    ra = []
    for (nh, pa), ds in gom.items():
        if not ds:
            continue
        x = np.vstack(ds)
        loi = x[:, 0]
        ra.append(dict(nhom=nh, pa=list(pa), ten=ten_pa(pa), n=int(len(loi)), co_loi=float((loi > 0).mean()), tb=float(loi.mean()),
                       von=float(x[:, 1].mean()), xau_5=float(np.percentile(loi, 5)), xau_1=float(np.percentile(loi, 1)),
                       tb_tren_von=float(loi.sum() / x[:, 1].sum())))
    return ra


def van_ban(ra):
    dong = []
    for nh, ten in (('thuong', 'MUA BẤT KỲ LÚC NÀO'), ('rsi_20', 'MUA KHI RSI(14) NẾN 1 GIỜ DƯỚI 20')):
        dong.append('%s (phần kiểm từ %d)' % (ten, TH.NAM_KIEM))
        for x in ra:
            if x['nhom'] == nh:
                dong.append('  %-62s | %6d lần | có lời %4.1f%% | TB %+.2f%% trên vốn dự định | vốn đã dùng %3.0f%% | TB %+.2f%% trên vốn đã dùng | 5%% xấu nhất %+.1f%% | 1%% xấu nhất %+.1f%%'
                            % (x['ten'], x['n'], x['co_loi'] * 100, x['tb'] * 100, x['von'] * 100, x['tb_tren_von'] * 100, x['xau_5'] * 100, x['xau_1'] * 100))
    dong.append(TH.GHI_CHU)
    return '\n'.join(dong)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--db', required=True)
    ap.add_argument('--universe')
    ap.add_argument('--goc', default=TH.GOC)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    with open(a.universe or os.path.join(os.path.dirname(a.db), 'universe.json'), encoding='utf-8') as f:
        coins = [x['symbol'] for x in json.load(f)['coins']]
    ra = chay(coins, a.db, in_ra=lambda s: None)
    tm = os.path.join(a.goc, 'reports', 'tinh_huong')
    os.makedirs(tm, exist_ok=True)
    with open(os.path.join(tm, 'mua_dan.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(phi=PHI, nam_kiem=TH.NAM_KIEM, ket_qua=ra, ghi_chu=TH.GHI_CHU), f, ensure_ascii=False)
    print(van_ban(ra))
    return 0


if __name__ == '__main__':
    sys.exit(main())
