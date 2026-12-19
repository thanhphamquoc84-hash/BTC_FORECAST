# -*- coding: utf-8 -*-
r"""
LAVITA - TU VAN CHIEN LUOC TRONG NGAY THEO COIN & CHIEN LUOC CU THE
Tinh toan tu nen 15 phut that (data\nen_ngan.sqlite) bang dung mo phong cua lavita_trong_ngay (phi + truot 0,12% / lenh):
  - 6 chien luoc trong ngay: orb, mr, sweep, sq, lop5, sw
  - Thong ke thang / thua / lai lo theo 5 moc (gio VN UTC+7):
      1) Cac ngay trong tuan nay (tung ngay T2..CN + tong tuan nay)
      2) Tuan truoc
      3) Trong thang nay
      4) Thang truoc
      5) Trong nam nay
  - Phan tich LY DO THUA cho tung lenh thua tu duong gia nen 15 phut that (MFE, quet rau SL, pha gia, nguoc EMA50, ADX yeu, het gio).
  - Luu cache JSON tai data\cache_tu_van_tn\<SYMBOL>.json de giao dien Web / Mobile doc tuc thi.
Chay: .venv\Scripts\python.exe -m lavita.nghien_cuu.lavita_tu_van_tn --coin BTCUSDT
"""
import argparse
import json
import os
import sqlite3
import sys
import time
from datetime import datetime, timedelta, timezone

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if GOC not in sys.path:
    sys.path.insert(0, GOC)

VN_TZ = timezone(timedelta(hours=7))
THU_VN = ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN']
CACHE_DIR = os.path.join(GOC, 'data', 'cache_tu_van_tn')
MO_TA = {
    'orb': 'Phá biên 30 phút đầu phiên London/New York với khối lượng > 1,2x TB20; SL 0,55 biên độ, TP 2R.',
    'mr': 'Giá chạm VWAP phiên ±2σ kèm nến đảo chiều khi ADX ≤ 28; đánh hồi về VWAP, SL 1,5 ATR.',
    'sweep': 'Râu nến quét đỉnh/đáy ngày trước (PDH/PDL) hoặc biên phiên Á rồi đóng rút chân; SL sau râu, TP 2,2R.',
    'sq': 'Bollinger nén trong Keltner ≥ 3 nến rồi bung phá biên; SL 1,6 ATR, TP 2,2R.',
    'lop5': 'Đồng thuận ≥ 4/5 lớp (EMA 9/21/50, VWAP, Supertrend+SAR, RSI, Vol); SL 1,5 ATR, TP 2R.',
    'sw': 'Tự chuyển theo ADX(14): ADX ≥ 25 dùng Phá biên ORB, ADX < 25 dùng Hồi quy VWAP.',
}


def danh_sach_coin(db_path=None):
    db = db_path or os.path.join(GOC, 'data', 'nen_ngan.sqlite')
    if not os.path.isfile(db):
        return []
    c = sqlite3.connect('file:%s?mode=ro' % db.replace('\\', '/'), uri=True, timeout=15)
    try:
        rows = c.execute("SELECT DISTINCT symbol FROM da_tai WHERE interval='15m' ORDER BY symbol").fetchall()
        if not rows:
            rows = c.execute("SELECT DISTINCT symbol FROM klines WHERE interval='15m' ORDER BY symbol").fetchall()
        syms = [r[0] for r in rows]
    except sqlite3.Error:
        syms = []
    finally:
        c.close()
    uu_tien = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'XRPUSDT', 'LINKUSDT', 'DOGEUSDT', 'AVAXUSDT', 'AAVEUSDT', 'NEARUSDT']
    dau = [s for s in uu_tien if s in syms]
    con = [s for s in syms if s not in dau]
    return dau + con


def _phien_vn(ts_ms):
    h_utc = (int(ts_ms) // 3600000) % 24
    if h_utc < 7:
        return 'Á (07–14h)'
    if h_utc < 13:
        return 'Âu (14–20h)'
    if h_utc < 21:
        return 'Mỹ (20–04h)'
    return 'Đêm (04–07h)'


def _doc_nen_gan(db_path, sym, ngay_toi_da=410):
    import numpy as np
    import pandas as pd

    if not os.path.isfile(db_path):
        return None
    c = sqlite3.connect('file:%s?mode=ro' % db_path.replace('\\', '/'), uri=True, timeout=30)
    try:
        mx = c.execute("SELECT MAX(open_time) FROM klines WHERE symbol=? AND interval='15m'", (sym,)).fetchone()[0]
        if not mx:
            return None
        tu_ms = int(mx) - int(ngay_toi_da * 86400000)
        r = c.execute(
            "SELECT open_time, open, high, low, close, volume FROM klines "
            "WHERE symbol=? AND interval='15m' AND open_time>=? ORDER BY open_time",
            (sym, tu_ms),
        ).fetchall()
    finally:
        c.close()
    if len(r) < 1000:
        return None
    a = np.array(r, dtype=float)
    return pd.DataFrame(dict(t=a[:, 0].astype('int64'), o=a[:, 1], h=a[:, 2], l=a[:, 3], c=a[:, 4], v=a[:, 5]))


def _ly_do_thua(ch, thoat, so_nen, mfe_r, sau_sl_dao_nguoc, nguoc_ema50, adx_vao):
    if thoat == 'Het_gio':
        return (
            'het_gio',
            'Thị trường đi ngang cả ngày không đủ lực chạm TP, đóng cuối ngày bị lỗ nhẹ (kèm phí 0,12%).',
        )
    if so_nen <= 2 and mfe_r < 0.25:
        return (
            'pha_gia',
            'Phá giả / vào sai nhịp: giá quay đầu chạm cắt lỗ ngay trong %d nến đầu (không hề có lãi).' % max(1, so_nen),
        )
    if sau_sl_dao_nguoc:
        return (
            'quet_rau',
            'Râu nến quét cắt lỗ: giá quét qua SL rồi ngay sau đó chạy đúng hướng kỳ vọng (SL hơi sát biên dao động).',
        )
    if mfe_r >= 0.7:
        return (
            'dao_chieu_sau_lai',
            'Đã có lãi tới +%.1fR nhưng chưa chạm TP / không dời hòa vốn, giá đảo chiều quay lại quét SL.' % mfe_r,
        )
    if nguoc_ema50:
        huong = 'dưới' if ch > 0 else 'trên'
        return (
            'nguoc_xu_huong',
            'Đánh ngược xu hướng ngắn hạn (vào %s khi giá nằm %s EMA50), lực cản kéo ngược về cắt lỗ.' % ('Long' if ch > 0 else 'Short', huong),
        )
    if adx_vao < 20:
        return (
            'adx_yeu',
            'Xu hướng yếu (ADX %.0f < 20), thị trường giằng co khiến giá trôi dần về cắt lỗ sau %d nến.' % (adx_vao, so_nen),
        )
    return (
        'mat_luc',
        'Động lượng hụt hơi sau %d nến (lãi tối đa chỉ +%.1fR), giá suy yếu chạm cắt lỗ.' % (so_nen, mfe_r),
    )


def _tong_hop_nhom(lenh_list):
    n = len(lenh_list)
    if not n:
        return {'so': 0, 'thang': 0, 'thua': 0, 'ty_le': None, 'lai_pt': 0.0, 'tb_pt': 0.0}
    thang = sum(1 for x in lenh_list if x['thang'])
    thua = n - thang
    tong = sum(x['lai_pt'] for x in lenh_list)
    return {
        'so': n,
        'thang': thang,
        'thua': thua,
        'ty_le': round(thang / n * 100.0, 1),
        'lai_pt': round(tong, 2),
        'tb_pt': round(tong / n, 3),
    }


def _phan_tich_1_chien_luoc(ma, ten, d, cb, moc_dt):
    import numpy as np
    from lavita.nghien_cuu import lavita_trong_ngay as TN

    khung_ms = TN.KHUNG_MS['15m']
    giu = int(86400000 // khung_ms)
    ds_th = [x for x in TN.tin_hieu(ma, d, cb, khung_ms) if 200 <= x[0] < len(d) - 1 and x[2] > 0]
    o, h, l, c, t = d.o.values, d.h.values, d.l.values, d.c.values, d.t.values
    e50, adx_arr = cb['ema50'], cb['adx']
    n = len(c)

    lenh_all = []
    if ds_th:
        vao, ch, kc, sl, tp = TN._gia_lenh(o, ds_th)
        hop = (vao < n - 1) & np.isfinite(sl) & (kc > 0)
        vao, ch, kc, sl, tp = vao[hop], ch[hop], kc[hop], sl[hop], tp[hop]
        if len(vao):
            ra_i, ra_p = TN.mo_phong(o, h, l, c, vao, ch, sl, tp, giu)
            chon, ranh = [], -1
            for k_i in range(len(vao)):
                if vao[k_i] - 1 > ranh:
                    chon.append(k_i)
                    ranh = int(ra_i[k_i]) + TN.COOLDOWN
            chon = np.array(chon, dtype=np.int64)
            vao, ch, kc, sl, tp, ra_i, ra_p = vao[chon], ch[chon], kc[chon], sl[chon], tp[chon], ra_i[chon], ra_p[chon]

            for idx_k in range(len(vao)):
                iv = int(vao[idx_k])
                ir = int(ra_i[idx_k])
                cc = int(ch[idx_k])
                pv = float(o[iv])
                pr = float(ra_p[idx_k])
                psl = float(sl[idx_k])
                ptp = float(tp[idx_k]) if np.isfinite(tp[idx_k]) else None
                r_dist = abs(pv - psl) or 1e-9

                lai = (cc * (pr - pv) / pv - TN.PHI) * 100.0
                thang = lai > 0
                so_nen = max(1, ir - iv + 1)

                # Xac dinh cach thoat
                if ptp is not None and abs(pr - ptp) / pv < 1e-4:
                    thoat = 'TP'
                elif (cc > 0 and l[ir] <= psl and pr <= psl + 1e-9) or (cc < 0 and h[ir] >= psl and pr >= psl - 1e-9):
                    thoat = 'SL'
                else:
                    thoat = 'Het_gio'

                # Tinh MFE (lai toi da truoc khi dong tinh theo R)
                if cc > 0:
                    max_fav = float(np.max(h[iv:ir + 1]) - pv)
                else:
                    max_fav = float(pv - np.min(l[iv:ir + 1]))
                mfe_r = max(0.0, max_fav / r_dist)

                # Kiem tra rau quet SL: trong 8 nen (2 gio) sau ir, gia co chay dung huong >= 1R khong
                sau_sl_dao_nguoc = False
                if not thang and thoat == 'SL' and ir + 1 < n:
                    end_chk = min(n, ir + 9)
                    if cc > 0:
                        sau_sl_dao_nguoc = bool(np.max(h[ir + 1:end_chk]) >= pv + r_dist)
                    else:
                        sau_sl_dao_nguoc = bool(np.min(l[ir + 1:end_chk]) <= pv - r_dist)

                nguoc_ema50 = bool((cc > 0 and pv < e50[iv]) or (cc < 0 and pv > e50[iv]))
                adx_v = float(adx_arr[iv]) if np.isfinite(adx_arr[iv]) else 25.0

                ma_ld, ly_do = ('', '')
                if not thang:
                    ma_ld, ly_do = _ly_do_thua(cc, thoat, so_nen, mfe_r, sau_sl_dao_nguoc, nguoc_ema50, adx_v)

                dt_vao = datetime.fromtimestamp(int(t[iv]) / 1000.0, tz=VN_TZ)
                lenh_all.append({
                    't_vao': int(t[iv]),
                    't_ra': int(t[ir]),
                    'ngay': dt_vao.strftime('%Y-%m-%d'),
                    'ngay_hien': dt_vao.strftime('%d/%m'),
                    'thu': THU_VN[dt_vao.weekday()],
                    'gio': dt_vao.strftime('%H:%M'),
                    'chieu': 'Long' if cc > 0 else 'Short',
                    'gia_vao': round(pv, 4 if pv < 10 else 2),
                    'gia_ra': round(pr, 4 if pr < 10 else 2),
                    'lai_pt': round(lai, 2),
                    'thang': thang,
                    'thoat': thoat,
                    'so_nen': so_nen,
                    'mfe_r': round(mfe_r, 2),
                    'phien': _phien_vn(t[iv]),
                    'ma_ly_do': ma_ld,
                    'ly_do_thua': ly_do,
                    '_dt': dt_vao,
                })

    # Xac dinh 5 moc thoi gian theo moc_dt (ngay moi nhat cua du lieu, gio VN)
    dau_tuan = (moc_dt - timedelta(days=moc_dt.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    dau_tuan_truoc = dau_tuan - timedelta(days=7)
    dau_thang = moc_dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    cuoi_thang_truoc = dau_thang - timedelta(seconds=1)
    dau_thang_truoc = cuoi_thang_truoc.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    dau_nam = moc_dt.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)

    l_tuan = [x for x in lenh_all if x['_dt'] >= dau_tuan]
    l_tuan_truoc = [x for x in lenh_all if dau_tuan_truoc <= x['_dt'] < dau_tuan]
    l_thang = [x for x in lenh_all if x['_dt'] >= dau_thang]
    l_thang_truoc = [x for x in lenh_all if dau_thang_truoc <= x['_dt'] < dau_thang]
    l_nam = [x for x in lenh_all if x['_dt'] >= dau_nam]

    # Chi tiet tung ngay trong tuan nay (T2 -> ngay hien tai)
    ngay_trong_tuan = []
    so_ngay = moc_dt.weekday() + 1
    for i in range(so_ngay):
        d_i = dau_tuan + timedelta(days=i)
        key = d_i.strftime('%Y-%m-%d')
        sub = [x for x in l_tuan if x['ngay'] == key]
        tk = _tong_hop_nhom(sub)
        tk['ngay'] = key
        tk['ngay_hien'] = '%s (%s)' % (THU_VN[i], d_i.strftime('%d/%m'))
        ngay_trong_tuan.append(tk)

    # Thong ke theo phien, chieu, ly do thua (tren du lieu nam nay)
    theo_phien = []
    for p in ('Á (07–14h)', 'Âu (14–20h)', 'Mỹ (20–04h)', 'Đêm (04–07h)'):
        sub = [x for x in l_nam if x['phien'] == p]
        if sub:
            tk = _tong_hop_nhom(sub)
            tk['ten'] = p
            theo_phien.append(tk)

    theo_chieu = []
    for ch_ten in ('Long', 'Short'):
        sub = [x for x in l_nam if x['chieu'] == ch_ten]
        if sub:
            tk = _tong_hop_nhom(sub)
            tk['ten'] = ch_ten
            theo_chieu.append(tk)

    dem_ld = {}
    ten_ld_map = {
        'pha_gia': 'Phá giả / chạm SL ngay đầu lệnh',
        'quet_rau': 'Râu nến quét SL rồi chạy đúng hướng',
        'dao_chieu_sau_lai': 'Đã có lãi nhưng đảo chiều quét SL',
        'nguoc_xu_huong': 'Đánh ngược xu hướng EMA50',
        'adx_yeu': 'Thị trường yếu (ADX < 20)',
        'het_gio': 'Đi ngang hết ngày (lỗ phí)',
        'mat_luc': 'Động lượng hụt hơi chạm SL',
    }
    thua_nam = [x for x in l_nam if not x['thang']]
    for x in thua_nam:
        k = x['ma_ly_do'] or 'mat_luc'
        dem_ld[k] = dem_ld.get(k, 0) + 1
    top_ly_do = [
        {'ma': k, 'ten': ten_ld_map.get(k, k), 'so': v, 'ty_le': round(v / len(thua_nam) * 100.0, 1)}
        for k, v in sorted(dem_ld.items(), key=lambda kv: -kv[1])
    ] if thua_nam else []

    tk_nam = _tong_hop_nhom(l_nam)
    tk_thang = _tong_hop_nhom(l_thang)
    tk_tuan = _tong_hop_nhom(l_tuan)

    # Danh gia tu van tu dong
    if tk_nam['so'] < 15:
        nhan, mau = 'ÍT MẪU', 'mu'
        kl = 'Năm nay mới có %d lệnh – chưa đủ mẫu để kết luận chắc chắn.' % tk_nam['so']
    elif tk_nam['lai_pt'] > 0 and tk_thang['lai_pt'] >= 0:
        nhan, mau = 'NÊN ƯU TIÊN', 'ok'
        kl = 'Hiệu quả tốt sau phí: năm nay %+.1f%% (%d thắng/%d thua), tháng này %+.1f%%.' % (
            tk_nam['lai_pt'], tk_nam['thang'], tk_nam['thua'], tk_thang['lai_pt']
        )
    elif tk_nam['lai_pt'] > 0:
        nhan, mau = 'THẬN TRỌNG', 'wa'
        kl = 'Cả năm vẫn dương (%+.1f%%) nhưng tháng này đang chững (%+.1f%%) – nên giảm khối lượng.' % (
            tk_nam['lai_pt'], tk_thang['lai_pt']
        )
    else:
        nhan, mau = 'HẠN CHẾ', 'er'
        kl = 'Năm nay đang lỗ sau phí (%+.1f%%, %d thắng/%d thua) – không nên dùng mặc định cho coin này.' % (
            tk_nam['lai_pt'], tk_nam['thang'], tk_nam['thua']
        )

    goi_y = []
    if theo_phien:
        tot_p = max(theo_phien, key=lambda x: x['lai_pt'])
        if tot_p['lai_pt'] > 0:
            goi_y.append('Phiên hiệu quả nhất: %s (%+.1f%%, thắng %.0f%%).' % (tot_p['ten'], tot_p['lai_pt'], tot_p['ty_le']))
    if len(theo_chieu) == 2:
        tot_c = max(theo_chieu, key=lambda x: x['lai_pt'])
        goi_y.append('Chiều tốt hơn: %s (%+.1f%% sau phí, %d lệnh).' % (tot_c['ten'], tot_c['lai_pt'], tot_c['so']))
    if top_ly_do:
        goi_y.append('Lý do thua nhiều nhất: %s (%.0f%% số lệnh thua).' % (top_ly_do[0]['ten'], top_ly_do[0]['ty_le']))

    # Gan nhan moc cho tung lenh de loc nhanh tren UI (giu toi da 120 lenh gan nhat trong nam)
    def _clean(x):
        dt = x['_dt']
        moc = 'nam'
        if dt >= dau_tuan:
            moc = 'tuan_nay'
        elif dau_tuan_truoc <= dt < dau_tuan:
            moc = 'tuan_truoc'
        elif dt >= dau_thang:
            moc = 'thang_nay'
        elif dau_thang_truoc <= dt < dau_thang:
            moc = 'thang_truoc'
        y = {k: v for k, v in x.items() if k != '_dt'}
        y['moc'] = moc
        return y

    lenh_gan = [_clean(x) for x in reversed(l_nam[-120:])]

    return {
        'ma': ma,
        'ten': ten,
        'mo_ta': MO_TA.get(ma, ''),
        'nhan': nhan,
        'mau': mau,
        'ket_luan': kl,
        'goi_y': goi_y,
        'moc': {
            'tuan_nay': tk_tuan,
            'tuan_truoc': _tong_hop_nhom(l_tuan_truoc),
            'thang_nay': tk_thang,
            'thang_truoc': _tong_hop_nhom(l_thang_truoc),
            'nam_nay': tk_nam,
        },
        'ngay_trong_tuan': ngay_trong_tuan,
        'theo_phien': theo_phien,
        'theo_chieu': theo_chieu,
        'top_ly_do_thua': top_ly_do,
        'lenh': lenh_gan,
    }


def tinh_cho_coin(sym, db_path=None, luu_cache=True):
    from lavita.nghien_cuu import lavita_trong_ngay as TN

    sym = sym.strip().upper()
    if not sym.endswith('USDT'):
        sym += 'USDT'
    db = db_path or os.path.join(GOC, 'data', 'nen_ngan.sqlite')
    d = _doc_nen_gan(db, sym)
    if d is None:
        raise ValueError('Chưa có đủ dữ liệu nến 15 phút cho %s trong data/nen_ngan.sqlite' % sym)
    cb = TN.chi_bao(d)
    moc_ms = int(d.t.values[-1])
    moc_dt = datetime.fromtimestamp(moc_ms / 1000.0, tz=VN_TZ)

    ds = []
    for ma, ten in TN.MO_HINH:
        ds.append(_phan_tich_1_chien_luoc(ma, ten, d, cb, moc_dt))
    ds.sort(key=lambda x: (x['moc']['nam_nay']['lai_pt'], x['moc']['thang_nay']['lai_pt']), reverse=True)

    kq = {
        'symbol': sym,
        'ma_coin': sym.replace('USDT', ''),
        'tao_luc': int(time.time() * 1000),
        'du_lieu_den': moc_dt.strftime('%H:%M %d/%m/%Y'),
        'du_lieu_ms': moc_ms,
        'phi_pt': round(TN.PHI * 100.0, 2),
        'chien_luoc': ds,
    }
    if luu_cache:
        os.makedirs(CACHE_DIR, exist_ok=True)
        p = os.path.join(CACHE_DIR, '%s.json' % sym)
        tmp = p + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(kq, f, ensure_ascii=False)
        os.replace(tmp, p)
    return kq


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--coin', default='BTCUSDT', help='Ma coin (vd BTCUSDT hoac BTCUSDT,ETHUSDT)')
    a = ap.parse_args(argv)
    for sym in [x.strip() for x in a.coin.split(',') if x.strip()]:
        t0 = time.time()
        kq = tinh_cho_coin(sym)
        top = kq['chien_luoc'][0]
        print('%s: OK trong %.1fs | tot nhat: %s (%+.1f%% nam nay, %d thang/%d thua)' % (
            kq['symbol'], time.time() - t0, top['ten'],
            top['moc']['nam_nay']['lai_pt'], top['moc']['nam_nay']['thang'], top['moc']['nam_nay']['thua'],
        ))


if __name__ == '__main__':
    main()
