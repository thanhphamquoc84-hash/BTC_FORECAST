# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - KIEM CHUNG CANH BAO TU DONG (R2, 21/11/2026): sau moi loai canh bao, trong qua khu gia da di the nao?

Lich su du bao that moi co vai ngay -> dung vung THAY THE cung kieu mo hinh nen (nhu lavita_mo_phong.py, khong nhin truoc):
vung 24 gio lap luc t-24 = gia dong t-24 x phan vi loi suat 24 gio cua 90 ngay truoc t-24.
  ngoai_vung_duoi / ngoai_vung_tren : gia dong nen ra DUOI / TREN vung 90% -> loi suat 24 gio SAU do (ty le tang, trung binh, do lon)
  vung_rong                         : bien dong 24 gio vua qua > 1,5 lan trung vi 30 ngay (dieu lam vung du bao rong ra)
                                      -> do lon bien dong 24 gio SAU do so voi binh thuong
Su kien cach nhau >= 12 gio (nhu gian cach canh bao). So voi "nen" = moi gio trong cung giai doan.
Ket luan "khac nen" chi khi >= 30 su kien va chenh lech ro (|z| >= 2,6); khong thi ghi "khong khac binh thuong".
Gay moc / nhieu khung doi xu huong: da co kiem chung rieng o trang Xu huong (P1) - khong lam lai o day.
Chi doc data\btc.sqlite. Chay: .venv\Scripts\python.exe lavita_canh_bao_kc.py [--coin BTCUSDT,...]  -> reports\canh_bao_kiem_chung.json
"""
import json, math, os, sys, time

import numpy as np
import pandas as pd

import lavita_mo_phong as MP

GOC = os.path.dirname(os.path.abspath(__file__))
H, GIAN_CACH, NGAY = 24, 12, 1460
TEN = {'ngoai_vung_duoi': 'Ra DƯỚI vùng 90%', 'ngoai_vung_tren': 'Ra TRÊN vùng 90%', 'vung_rong': 'Vùng rộng bất thường'}


def su_kien_cach(mat_na, cach=GIAN_CACH):
    """Chi so cac su kien, moi cai cach cai truoc >= cach nen."""
    ra, cuoi = [], -10 ** 9
    for i in np.flatnonzero(mat_na):
        if i - cuoi >= cach:
            ra.append(int(i))
            cuoi = i
    return ra


def so_sanh(sau, nen_sau, loai):
    """sau: loi suat 24h sau su kien; nen_sau: loi suat 24h sau moi gio. -> dict thong ke + ket luan."""
    n = len(sau)
    if not n:
        return dict(n=0, ket_luan='chưa có sự kiện nào trong lịch sử', khac_nen=False)
    sau, nen_sau = np.asarray(sau), np.asarray(nen_sau)
    p, p0 = float((sau > 0).mean()), float((nen_sau > 0).mean())
    lon, lon0 = float(np.abs(sau).mean()), float(np.abs(nen_sau).mean())
    z = (p - p0) / math.sqrt(p0 * (1 - p0) / n) if 0 < p0 < 1 else 0.0
    out = dict(n=n, ty_le_tang=p, nen_tang=p0, tb=float(sau.mean()), nen_tb=float(nen_sau.mean()), do_lon=lon, nen_do_lon=lon0, z=z, khac_nen=False)
    f = lambda v: ('%.0f%%' % (v * 100))                                         # noqa: E731
    if n < 30:
        out['ket_luan'] = 'mới %d lần trong lịch sử – chưa đủ để kết luận' % n
    elif loai == 'vung_rong':
        ty = lon / lon0 if lon0 else 1.0
        out['khac_nen'] = ty >= 1.25
        out['ket_luan'] = ('24 giờ sau, giá dao động trung bình ±%s, gấp %s lần bình thường (±%s) – cảnh báo có giá trị về ĐỘ LỚN biến động, không nói chiều'
                           if out['khac_nen'] else '24 giờ sau, giá dao động ±%s, gần như bình thường (%s lần; bình thường ±%s) – cảnh báo này ít giá trị') % (
            ('%.1f%%' % (lon * 100)).replace('.', ','), ('%.1f' % ty).replace('.', ','), ('%.1f%%' % (lon0 * 100)).replace('.', ','))
    elif abs(z) >= 2.6:
        out['khac_nen'] = True
        out['ket_luan'] = '24 giờ sau giá tăng %s số lần (bình thường %s) – KHÁC bình thường rõ, nghiêng %s' % (f(p), f(p0), 'tăng' if z > 0 else 'giảm')
    else:
        out['ket_luan'] = '24 giờ sau giá tăng %s số lần (bình thường %s) – không khác bình thường: cảnh báo cho biết biến động đã lớn, KHÔNG cho biết giá đi tiếp hay quay lại' % (f(p), f(p0))
    return out


def kiem_coin(df):
    """df nen 1 gio (t, o, h, l, c). -> {loai: thong ke}."""
    c = df['c']
    r = np.log(c / c.shift(H))
    q = lambda a: r.rolling(MP.CUA_SO_VUNG, min_periods=MP.CUA_SO_VUNG // 3).quantile(a).shift(H)     # noqa: E731  (vung lap luc t-H)
    goc = c.shift(H)
    duoi90, tren90 = goc * np.exp(q(0.05)), goc * np.exp(q(0.95))
    rong = np.log(c / c.shift(1)).rolling(H, min_periods=H).std()          # bien dong 24 gio vua qua (vung du bao that rong ra theo no)
    rong_tv = rong.rolling(30 * 24, min_periods=10 * 24).median().shift(1)
    sau = (c.shift(-H) / c - 1)
    hop_le = sau.notna() & duoi90.notna()
    nen_sau = sau[hop_le].to_numpy()
    ra = {}
    for loai, mn in (('ngoai_vung_duoi', c < duoi90), ('ngoai_vung_tren', c > tren90), ('vung_rong', rong > 1.5 * rong_tv)):
        idx = su_kien_cach((mn & hop_le).fillna(False).to_numpy(bool), GIAN_CACH if loai != 'vung_rong' else 24)
        ra[loai] = so_sanh(sau.to_numpy()[idx], nen_sau, loai)
    return dict(so_gio=int(hop_le.sum()), loai=ra)


def _file(goc=None):
    return os.path.join(goc or GOC, 'reports', 'canh_bao_kiem_chung.json')


def doc(goc=None):
    try:
        with open(_file(goc), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def chay(coins, goc=None, db_path=None):
    goc = goc or GOC
    db_path = db_path or os.path.join(goc, 'data', 'btc.sqlite')
    kq = {}
    for s in coins:
        try:
            df = MP.doc_nen(db_path, s, NGAY, MP.CUA_SO_VUNG + 30 * 24)
            if len(df) < MP.CUA_SO_VUNG + 120 * 24:
                kq[s] = dict(loi='Chưa đủ lịch sử')
                continue
            kq[s] = kiem_coin(df)
        except ValueError as e:
            kq[s] = dict(loi=str(e))
    d = dict(tao_luc=int(time.time() * 1000), ten=TEN, coin=kq,
             ghi_chu='Vùng dùng để kiểm chứng là vùng thay thế tính từ biến động 90 ngày (lịch sử dự báo thật còn quá ngắn). Kết quả quá khứ, không phải khuyến nghị đầu tư.')
    p = _file(goc)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tam', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(p + '.tam', p)
    return d


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass
    if '--coin' in argv:
        coins = [s.strip().upper() for s in argv[argv.index('--coin') + 1].split(',') if s.strip()]
    else:
        with open(os.path.join(GOC, 'data', 'universe.json'), encoding='utf-8') as f:
            coins = [c['symbol'] for c in json.load(f)['coins']]
    d = chay(coins)
    for s, x in d['coin'].items():
        print(s, x.get('loi') or {k: (v['n'], v['ket_luan'][:60]) for k, v in x['loai'].items()})
    return 0


if __name__ == '__main__':
    sys.exit(main())
