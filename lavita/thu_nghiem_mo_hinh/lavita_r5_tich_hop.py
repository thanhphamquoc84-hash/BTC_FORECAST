# -*- coding: utf-8 -*-
"""R5b (21/11/2026) - KIEM DINH THAT cho 2 ung vien cua R5, tren du bao cua CHINH mo hinh dang dung (kiem dinh lui walk-forward).

A. Hieu chuan CHUNG moi coin: lop phu sau mo hinh, tinh tren reports\\kiem_dinh_lui_<COIN>.csv (du bao that da mo phong).
   Tai moi moc T (30 ngay / lan) chi dung du bao DA DEN HAN truoc T:
     A1 "phan_vi_chung": thay 4 phan vi z cua mo hinh bang phan vi z gop moi coin (cach cua R5);
     A2 "conformal_chung": giu phan vi cua mo hinh, noi / thu bang delta conformal gop moi coin (btcf.hieu_chuan);
     doi chung "conformal_rieng": nhu A2 nhung rieng tung coin.
B. sigma HAR-RV thay GARCH trong mo hinh (cfg.sigma_kieu = 'har'): so 2 lan kiem dinh lui cung moc
   (reports\\r5b\\garch va reports\\r5b\\har, tao bang lavita_kiem_dinh_lui.py --sigma ...).
Quyet dinh theo btcf.phien_ban.quyet_dinh (champion = mo hinh dang dung). Chi doc CSV, khong goi mang, KHONG doi mo hinh dang chay.
Ket qua: reports\\r5b\\ket_qua.json. So lieu tham khao, khong phai khuyen nghi dau tu.

Chay:  .venv\\Scripts\\python.exe lavita_r5_tich_hop.py [--goc thu_muc_goc]
"""
import argparse, glob, json, os, sys, time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # goc repo (file nay nam trong lavita\<nhom>\)
sys.path.insert(0, GOC)
import numpy as np                                    # noqa: E402
import pandas as pd                                   # noqa: E402
from btcf import hieu_chuan as HC                     # noqa: E402
from btcf.models import interval_score                # noqa: E402
from btcf.phien_ban import quyet_dinh                 # noqa: E402

GIO, NGAY = 3600000, 86400000
KHUNG = {'1h': 1, '4h': 4, '8h': 8, '1d': 24, '1w': 168, '1m': 720}
CUA_SO = {'1h': 60, '4h': 60, '8h': 90, '1d': 120, '1w': 365, '1m': 540}      # ngay, nhu calib_days
BUOC_HC = 30                                                                  # ngay giua 2 lan hieu chuan lai
QZ = ['q05', 'q15', 'q85', 'q95']
TEN = dict(phan_vi_chung='Phân vị z chung mọi coin (R5)', conformal_chung='Conformal chung mọi coin', conformal_rieng='Conformal riêng từng coin',
           har='sigma HAR-RV thay GARCH')


def doc(thu_muc):
    ds = []
    for p in sorted(glob.glob(os.path.join(thu_muc, 'kiem_dinh_lui_*USDT.csv'))):
        try:
            d = pd.read_csv(p)
        except (pd.errors.EmptyDataError, OSError):
            continue
        if len(d) and 'khung' in d:
            ds.append(d)
    return pd.concat(ds, ignore_index=True) if ds else pd.DataFrame()


def do(d, cot=QZ):
    """Chi so vung tren log-loi nhuan (nhu kiem dinh lui): d co gia, y va 4 cot gia phan vi."""
    y = np.log(d['y'].to_numpy() / d['gia'].to_numpy())
    q = [np.log(d[c].to_numpy() / d['gia'].to_numpy()) for c in cot]
    return dict(n=int(len(d)), hit70=float(((y >= q[1]) & (y <= q[2])).mean()), hit90=float(((y >= q[0]) & (y <= q[3])).mean()),
                is70=float(interval_score(q[1], q[2], y, 0.30)), is90=float(interval_score(q[0], q[3], y, 0.10)))


def phu(d, khung, n_toi_thieu=60):
    """Them cot c05..c95 (phan vi z chung), g05.. (conformal chung), r05.. (conformal rieng). Dong chua du mau lich su -> NaN."""
    h, W = KHUNG[khung], CUA_SO[khung] * NGAY
    d = HC.them_z(d).sort_values('t').reset_index(drop=True)
    for c in ('c', 'g', 'r'):
        for q in QZ:
            d[c + q[1:]] = np.nan
    zc = ['z' + c for c in HC.COT_Q]
    T = d['t'].min()
    while T <= d['t'].max():
        moi = (d['t'] >= T) & (d['t'] < T + BUOC_HC * NGAY)
        cu = d[(d['t'] + h * GIO <= T) & (d['t'] >= T - W) & np.isfinite(d['z'])]         # CHI du bao da den han truoc T
        if len(cu) >= n_toi_thieu and moi.any():
            gia, sig = d.loc[moi, 'gia'].to_numpy(), d.loc[moi, 'sigma'].to_numpy()
            for q, v in zip(QZ, np.quantile(cu['z'].to_numpy(), [0.05, 0.15, 0.85, 0.95])):
                d.loc[moi, 'c' + q[1:]] = gia * np.exp(v * sig)
            a = HC.ap_dung(d.loc[moi, zc].to_numpy(), HC.tinh_delta(cu, int(T), h, cua_so_ngay=CUA_SO[khung], n_toi_thieu=n_toi_thieu))
            for q, j in zip(QZ, (0, 1, 3, 4)):
                d.loc[moi, 'g' + q[1:]] = gia * np.exp(a[:, j] * sig)
            for s in d.loc[moi, 'symbol'].unique():
                ms = moi & (d['symbol'] == s)
                de = HC.tinh_delta(cu[cu['symbol'] == s], int(T), h, cua_so_ngay=CUA_SO[khung], n_toi_thieu=n_toi_thieu)
                if de['n'] < n_toi_thieu:
                    continue
                a = HC.ap_dung(d.loc[ms, zc].to_numpy(), de)
                for q, j in zip(QZ, (0, 1, 3, 4)):
                    d.loc[ms, 'r' + q[1:]] = d.loc[ms, 'gia'].to_numpy() * np.exp(a[:, j] * d.loc[ms, 'sigma'].to_numpy())
        T += BUOC_HC * NGAY
    return d


def so(d, bien_the):
    """bien_the = {ten: [4 cot]} -> {ten: dict(coin_thang, so_coin, gop_thang, is_ty, ly_do, champion, challenger)}; cham tren CUNG cac dong."""
    ra = {}
    for ten, cot in bien_the.items():
        x = d.dropna(subset=cot + QZ)
        if not len(x):
            continue
        thang, tong = [], 0
        for s, g in x.groupby('symbol'):
            if len(g) < 100:
                continue
            tong += 1
            if quyet_dinh(do(g), do(g, cot))['thang']:
                thang.append(s)
        c, n = do(x), do(x, cot)
        qd = quyet_dinh(c, n)
        ra[ten] = dict(ten=TEN.get(ten, ten), coin_thang=len(thang), so_coin=tong, ds_thang=thang, gop_thang=qd['thang'], ly_do=qd['ly_do'],
                       is_ty=(n['is70'] + n['is90']) / (c['is70'] + c['is90']), champion=c, challenger=n)
    return ra


def phan_a(thu_muc):
    tat = doc(thu_muc)
    out = {}
    for khung in KHUNG:
        d = tat[tat['khung'] == khung] if len(tat) else tat
        if len(d) < 300 or d['symbol'].nunique() < 3:
            continue
        p = phu(d, khung)
        out[khung] = so(p, dict(phan_vi_chung=['c05', 'c15', 'c85', 'c95'], conformal_chung=['g05', 'g15', 'g85', 'g95'],
                                conformal_rieng=['r05', 'r15', 'r85', 'r95']))
    return out


def phan_b(tm_garch, tm_har):
    a, b = doc(tm_garch), doc(tm_har)
    out = {}
    if not len(a) or not len(b):
        return out
    m = a.merge(b[['symbol', 'khung', 't'] + QZ + ['mo_hinh']], on=['symbol', 'khung', 't'], suffixes=('', '_har'))     # CUNG moc
    for khung, d in m.groupby('khung'):
        r = so(d, dict(har=[q + '_har' for q in QZ]))
        if r:
            r['har']['dung_ml'] = dict(garch=float((d['mo_hinh'] == 'ml').mean()), har=float((d['mo_hinh_har'] == 'ml').mean()))
            out[khung] = r
    return out


def chay(goc=None, in_ra=print):
    goc = goc or GOC
    rp = os.path.join(goc, 'reports')
    kq = dict(tao_luc=int(time.time() * 1000), hieu_chuan_chung=phan_a(rp), har=phan_b(os.path.join(rp, 'r5b', 'garch'), os.path.join(rp, 'r5b', 'har')),
              ghi_chu='Kiểm định lùi 1 năm trên dự báo của chính mô hình đang dùng. Ứng viên chỉ được đưa vào khi thắng theo quy tắc champion / challenger. '
                      'Tham khảo, không phải khuyến nghị đầu tư.')
    os.makedirs(os.path.join(rp, 'r5b'), exist_ok=True)
    with open(os.path.join(rp, 'r5b', 'ket_qua.json'), 'w', encoding='utf-8') as f:
        json.dump(kq, f, ensure_ascii=False, indent=1)
    for nhom in ('hieu_chuan_chung', 'har'):
        in_ra('== %s ==' % nhom)
        for khung, r in kq[nhom].items():
            for ten, x in r.items():
                c, n = x['champion'], x['challenger']
                in_ra('%-3s %-16s IS x%.3f | trung 70/90: %.1f/%.1f%% (dang dung %.1f/%.1f%%) | thang %d/%d coin | gop: %s | n=%d' % (
                    khung, ten, x['is_ty'], n['hit70'] * 100, n['hit90'] * 100, c['hit70'] * 100, c['hit90'] * 100, x['coin_thang'], x['so_coin'],
                    'THANG' if x['gop_thang'] else 'khong', n['n']))
    return kq


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('--goc', default=GOC)
    chay(ap.parse_args().goc)
