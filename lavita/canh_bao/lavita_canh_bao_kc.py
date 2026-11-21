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
D2 (dot 4, 21/11/2026) - them 2 loai canh bao ve xu huong, dung lai dung cach tinh cua canh bao that (btcf.trend, khong nhin truoc):
  gay_moc_<khung>_len / _xuong : khung 4h / 1 ngay / 1 tuan vua dong nen PHA DINH / THUNG DAY gan nhat (cot 'break' cua trend.analyze)
  doi_nhieu_len / doi_nhieu_xuong : >= 3 trong 6 khung doi trang thai xu huong cung chieu trong 24 gio (tinh lai tung gio trong qua khu)
  -> gia 24 gio / 3 ngay / 7 ngay SAU do so voi binh thuong. Moi tam chi lay cac su kien cach nhau >= tam do (khong chong lan).
Chi doc data\btc.sqlite. Chay: .venv\Scripts\python.exe lavita_canh_bao_kc.py [--coin BTCUSDT,...]  -> reports\canh_bao_kiem_chung.json
"""
import json, math, os, sys, time

import numpy as np
import pandas as pd

import lavita_mo_phong as MP

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # goc repo (file nay nam trong lavita\<nhom>\)
H, GIAN_CACH, NGAY = 24, 12, 1460
TEN = {'ngoai_vung_duoi': 'Ra DƯỚI vùng 90%', 'ngoai_vung_tren': 'Ra TRÊN vùng 90%', 'vung_rong': 'Vùng rộng bất thường'}
KHUNG_GAY = (('4h', '4 giờ'), ('1d', '1 ngày'), ('1w', '1 tuần'))
TAM = ((24, '24 giờ'), (72, '3 ngày'), (168, '7 ngày'))
SO_KHUNG_DOI, Z_RO, MAU_IT = 3, 2.6, 30
for _k, _t in KHUNG_GAY:
    TEN['gay_moc_%s_len' % _k] = 'Phá đỉnh khung %s' % _t
    TEN['gay_moc_%s_xuong' % _k] = 'Thủng đáy khung %s' % _t
TEN.update(doi_nhieu_len='Nhiều khung đổi xu hướng LÊN', doi_nhieu_xuong='Nhiều khung đổi xu hướng XUỐNG')


def so_sanh_tam(c, mat_na):
    """c: gia dong tung gio; mat_na: gio nao co su kien. -> dict(n, tam, khac_nen, ket_luan): gia sau 24 gio / 3 ngay / 7 ngay so voi moi gio."""
    c = np.asarray(c, dtype=float)
    f = lambda v: '%.0f%%' % (v * 100)                                            # noqa: E731
    tam, n24 = {}, 0
    for h, _ in TAM:
        vt = np.array([i for i in su_kien_cach(mat_na, h) if i + h < len(c)], dtype=int)
        if h == 24:
            n24 = len(vt)
        if len(c) <= h or not len(vt):
            continue
        sau, nen = c[vt + h] / c[vt] - 1, c[h:] / c[:-h] - 1
        p, p0 = float((sau > 0).mean()), float((nen > 0).mean())
        z = (p - p0) / math.sqrt(p0 * (1 - p0) / len(vt)) if 0 < p0 < 1 else 0.0
        tam[str(h)] = dict(n=int(len(vt)), ty_le_tang=p, nen_tang=p0, tb=float(sau.mean()), nen_tb=float(nen.mean()), z=z)
    out = dict(n=n24, tam=tam, khac_nen=False)
    if not n24:
        out['ket_luan'] = 'chưa có sự kiện nào trong lịch sử'
    elif n24 < MAU_IT:
        out['ket_luan'] = 'mới %d lần trong lịch sử – chưa đủ để kết luận' % n24
    else:
        du = [(h, ten, tam[str(h)]) for h, ten in TAM if str(h) in tam and tam[str(h)]['n'] >= MAU_IT]
        mo_ta = 'sau %s giá tăng %s số lần (bình thường %s)' % (' / '.join(ten for _, ten, _ in du), ' / '.join(f(x['ty_le_tang']) for _, _, x in du),
                                                                 ' / '.join(f(x['nen_tang']) for _, _, x in du))
        ro = [(ten, x) for _, ten, x in du if abs(x['z']) >= Z_RO]
        out['khac_nen'] = bool(ro)
        out['ket_luan'] = mo_ta + (' – KHÁC bình thường rõ: ' + ', '.join('%s nghiêng %s' % (ten, 'tăng' if x['z'] > 0 else 'giảm') for ten, x in ro) if ro
                                   else ' – không khác bình thường: cảnh báo mô tả thay đổi vừa xảy ra, KHÔNG cho biết giá đi tiếp hay quay lại')
    return out


def kiem_xu_huong(kl):
    """kl: nen 1 gio dang btcf (index = gio mo nen, cot open/high/low/close/volume). -> {loai: thong ke} cho gay moc va doi nhieu khung."""
    from btcf import trend
    luoi = kl.index + pd.Timedelta(hours=1)                              # gio DONG cua tung nen 1 gio
    c, n = kl['close'].to_numpy(float), len(kl)
    ra, vt_doi, chieu_doi = {}, [], []
    gay = dict(KHUNG_GAY)
    for tf in trend.FRAMES:
        a = trend.analyze(kl, tf)
        if a.empty:
            continue
        vt = luoi.get_indexer(a.index)                                   # nen khung dong luc nao tren luoi gio
        ok = vt >= 0
        vt, st, br = vt[ok], a['state'].to_numpy(int)[ok], a['break'].to_numpy(int)[ok]
        if tf.key in gay:
            for dau, ten in ((1, 'len'), (-1, 'xuong')):
                m = np.zeros(n, bool)
                m[vt[br == dau]] = True
                ra['gay_moc_%s_%s' % (tf.key, ten)] = so_sanh_tam(c, m)
        doi = np.flatnonzero(np.diff(st) != 0) + 1                       # nen ma trang thai khac nen truoc
        p, d = np.full(n, -1, dtype=np.int64), np.zeros(n, dtype=np.int8)
        p[vt[doi]] = vt[doi]
        d[vt[doi]] = np.sign(st[doi] - st[doi - 1])
        p = np.maximum.accumulate(p)                                     # lan doi GAN NHAT cua khung tinh toi tung gio
        vt_doi.append(p)
        chieu_doi.append(np.where(p >= 0, d[np.maximum(p, 0)], 0))
    if vt_doi:
        P, D, t = np.array(vt_doi), np.array(chieu_doi), np.arange(n)
        for dau, ten in ((1, 'len'), (-1, 'xuong')):
            cung = (P >= 0) & (D == dau) & (t - P <= 24)
            ra['doi_nhieu_%s' % ten] = so_sanh_tam(c, (cung.sum(axis=0) >= SO_KHUNG_DOI) & (cung & (P == t)).any(axis=0))
    return ra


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


def _nen_btcf(db_path, sym):
    import lavita_xu_huong as XH
    return XH._db_chi_doc(db_path).load_klines(sym, '1h')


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
            continue
        try:                                             # D2: gay moc + doi nhieu khung (loi phan nay khong lam mat phan tren)
            kq[s]['loai'].update(kiem_xu_huong(_nen_btcf(db_path, s)))
        except Exception as e:
            kq[s]['loi_xu_huong'] = '%s: %s' % (type(e).__name__, str(e)[:120])
    d = dict(tao_luc=int(time.time() * 1000), ten=TEN, coin=kq,
             ghi_chu='Vùng dùng để kiểm chứng là vùng thay thế tính từ biến động 90 ngày (lịch sử dự báo thật còn quá ngắn). '
                     'Phá đỉnh / thủng đáy và nhiều khung đổi xu hướng: tính lại đúng cách của cảnh báo thật trên toàn bộ lịch sử, so giá 24 giờ / 3 ngày / 7 ngày sau với bình thường. '
                     'Kết quả quá khứ, không phải khuyến nghị đầu tư.')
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
