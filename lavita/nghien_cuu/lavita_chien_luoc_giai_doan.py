# -*- coding: utf-8 -*-
r"""
LAVITA N4 (17/12/2026) - CHIEN LUOC BTC THANG / THUA O GIAI DOAN NAO: chia ket qua tung chien luoc (sau phi) theo trang thai thi truong.

Chien luoc (danh so cho bot /chienluoc <so>):
  1-6   trong ngay, nen 15 phut BTC (data\nen_ngan.sqlite) - dung nguyen mo phong cua lavita_trong_ngay (phi + truot 0,12% / lenh).
  7-33  27 quy tac mua spot vai ngay - 1 tuan, nen 1 gio BTC (data\btc.sqlite) - dung nguyen lavita_mo_phong (phi + truot nhu R1).
        Moi quy tac chay CO DINH tren toan bo lich su (khong chon lai) -> day la mo ta tung quy tac, khac R1 (di toi, chon quy tac tot nhat).
  34-36 (19/12/2026) mua giu 3 ngay theo BTC 30 ngay + ty le long/short tai khoan Binance (series ls_ratio_arc + ls_ratio), nen 1 gio, xet moi 4 gio.
        Nguong (+23%, -12%, L/S 2,24) chon tren du lieu 09/2020 - 2023 nen 15 phut, kiem lai tren 2024+ (xem LS_GHI_CHU). 36 la DOI CHUNG (mua khi dam dong long).
Giai doan cua 1 lenh = trang thai LUC VAO, chi dung du lieu den het NGAY TRUOC (khong nhin truoc):
  xu_huong  : BTC 30 ngay truoc > +10% = tang, < -10% = giam, con lai = di ngang
  bien_dong : do lech chuan loi suat ngay 30 ngay truoc, chia 3 muc theo 1/3 thap - giua - cao cua MOI ngay trong lich su (nguong co dinh)
  nam ; (trong ngay) phien theo gio vao lenh + chieu mua / ban.
Moi o: so lenh, ty le thang, loi TB / lenh SAU phi, cong don (cong don giu nguyen von moi lenh). O < 30 lenh: danh dau "it mau".
Chi doc CSDL, ghi reports\nghien_cuu\chien_luoc_giai_doan.json. So do qua khu, khong phai khuyen nghi dau tu.
Chay: .venv\Scripts\python.exe -m lavita.nghien_cuu.lavita_chien_luoc_giai_doan
"""
import json, math, os, sqlite3, sys, time

try:                           # bot co the chay bang _python (khong pandas): phan van ban chi can thu vien chuan
    import numpy as np
    import pandas as pd
except ImportError:
    np = pd = None

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)

NGUONG_XH = 0.10
SO_LAP = 20                    # so lan vao ngau nhien de so sanh
IT_MAU = 30
NGAY = 86400000
TEN_XH = {1: 'BTC đang tăng (30 ngày > +10%)', 0: 'BTC đi ngang (30 ngày trong ±10%)', -1: 'BTC đang giảm (30 ngày < −10%)'}
TEN_BD = {0: 'Biến động thấp', 1: 'Biến động vừa', 2: 'Biến động cao'}
CHUA_DO = [('Dòng lệnh (CVD, sổ lệnh)', 'cần dữ liệu từng giao dịch / sổ lệnh, máy chưa có'),
           ('Vị thế phái sinh (OI, funding)', 'máy có funding / OI theo giờ, chưa đo (tỷ lệ long/short đã đo ở 34–36)'),
           ('Chênh lệch giá (basis, Coinbase premium, lệch pha)', 'cần giá spot–futures và nhiều sàn cùng lúc, máy chưa có'),
           ('Theo tin vĩ mô (CPI, FOMC)', 'máy có lịch sự kiện + nến 5/15 phút, chưa đo')]
MO_TA_TN = {
    'orb': 'Lấy đỉnh / đáy 30 phút đầu phiên London (08:00 giờ Anh) và New York (09:30 giờ Mỹ); nến 15 phút đóng ngoài biên với khối lượng > 1,2 lần TB20 thì vào theo chiều phá, cắt lỗ 0,55 lần biên độ, chốt 2R, giữ tối đa 1 ngày.',
    'mr': 'Giá chạm VWAP phiên ±2 độ lệch chuẩn, nến đảo chiều và ADX ≤ 28 thì đánh ngược về VWAP; cắt lỗ 1,5 ATR.',
    'sweep': 'Râu nến xuyên đỉnh / đáy ngày trước hoặc biên phiên Á rồi đóng lại trong biên thì đánh đảo chiều; cắt lỗ sau râu, chốt 2,2R.',
    'sq': 'Bollinger nằm trong Keltner ≥ 3 nến rồi bung ra thì vào theo chiều bung; cắt lỗ 1,6 ATR, chốt 2,2R.',
    'lop5': 'Vào khi ≥ 4/5 lớp cùng chiều (EMA 9/21/50, VWAP, Supertrend + SAR, RSI, khối lượng); cắt lỗ 1,5 ATR, chốt 2R. Mốc so sánh.',
    'sw': 'ADX ≥ 25 dùng ORB, ADX < 25 dùng hồi quy VWAP.',
}


# ---------- giai doan (khong nhin truoc) ----------
CHI_SO = [   # (cot, ten, cach in)
    ('r30', 'BTC 30 ngày', 'pt'), ('rsi', 'RSI ngày', 'so'), ('ma50', 'cách MA50 ngày', 'pt'),
    ('vol', 'biến động ngày (30 ngày)', 'pt'), ('fund', 'funding TB 7 ngày (mỗi 8 giờ)', 'pt3'), ('dvol', 'DVOL (biến động kỳ vọng)', 'so')]


def _rsi(x, n=14):
    d = x.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)


def bang_ngay(db_path, sym='BTCUSDT'):
    """-> DataFrame theo ngay UTC (index = ms dau ngay d): xh (-1/0/1), bd (0/1/2) va cac chi so CHI_SO,
    tat ca tinh tu du lieu den het ngay TRUOC ngay d (khong nhin truoc)."""
    c = sqlite3.connect('file:%s?mode=ro' % db_path.replace('\\', '/'), uri=True, timeout=30)
    try:
        k = pd.read_sql_query("SELECT open_time t, close c FROM klines WHERE symbol=? AND interval='1h' ORDER BY open_time", c, params=(sym,))
        phu = {ten: pd.read_sql_query('SELECT ts, value v FROM series WHERE name=? ORDER BY ts', c, params=('%s:%s' % (sym, ten),))
               for ten in ('funding', 'dvol')}
    finally:
        c.close()
    k['d'] = k.t // NGAY * NGAY
    dong = k.groupby('d').c.last()                                   # gia dong ngay d (nen 23:00)
    r30 = dong / dong.shift(30) - 1
    vol = np.log(dong).diff().rolling(30).std()
    q1, q2 = vol.quantile([1 / 3, 2 / 3])
    g = pd.DataFrame(dict(xh=np.where(r30 > NGUONG_XH, 1, np.where(r30 < -NGUONG_XH, -1, 0)),
                          bd=np.where(vol <= q1, 0, np.where(vol <= q2, 1, 2)),
                          r30=r30.values, rsi=_rsi(dong).values, ma50=(dong / dong.rolling(50).mean() - 1).values, vol=vol.values),
                     index=dong.index)
    for ten, df in phu.items():
        if len(df):
            x = df.assign(d=df.ts // NGAY * NGAY).groupby('d').v.mean().reindex(dong.index)
            g['fund' if ten == 'funding' else 'dvol'] = (x.rolling(7, min_periods=3).mean() if ten == 'funding' else x).values
        else:
            g['fund' if ten == 'funding' else 'dvol'] = np.nan
    g = g[(r30.notna() & vol.notna()).values]
    g.index = g.index + NGAY                                          # trang thai biet duoc tu dau ngay HOM SAU
    return g


def gan_giai_doan(t_ms, ngay):
    """t_ms: mang thoi diem vao lenh -> DataFrame cung thu tu (xh, bd, chi so); thieu lich su -> nan."""
    d = (np.asarray(t_ms, dtype=np.int64) // NGAY) * NGAY
    return ngay.reindex(d).reset_index(drop=True)


def _phien(t_ms):
    """Phien theo gio UTC luc vao: A 00-07, Au 07-13, My 13-21, toi 21-24 (ghi kem gio Viet Nam)."""
    h = (np.asarray(t_ms, dtype=np.int64) // 3600000) % 24
    return np.where(h < 7, 'Á (07–14 giờ VN)', np.where(h < 13, 'Âu (14–20 giờ VN)', np.where(h < 21, 'Mỹ (20–04 giờ VN)', 'Đêm Mỹ (04–07 giờ VN)')))


# ---------- thong ke ----------
def o_thong_ke(lai):
    lai = np.asarray(lai, dtype=float)
    if not len(lai):
        return None
    return dict(so=int(len(lai)), thang=float((lai > 0).mean()), tb=float(lai.mean()), tong=float(lai.sum()), it_mau=bool(len(lai) < IT_MAU))


def chia(lai, nhan, thu_tu, ten):
    ra = []
    for k in thu_tu:
        m = nhan == k
        tk = o_thong_ke(lai[m])
        if tk:
            ra.append(dict(ten=ten(k), **tk))
    return ra


def _thuong(t):
    return t[:1].lower() + t[1:] if not t.startswith('BTC') else t


def danh_gia(theo, gan_12=None, tong=None):
    """Cau danh gia: giai doan nao loi / lo sau phi (chi o du mau)."""
    o = [(nhom, x) for nhom in ('xu_huong', 'bien_dong') for x in theo.get(nhom, []) if not x['it_mau']]
    if not o:
        return 'Chưa giai đoạn nào đủ %d lệnh để kết luận.' % IT_MAU
    loi = [x for _, x in o if x['tb'] > 0]
    tot = max(o, key=lambda z: z[1]['tb'])[1]
    xau = min(o, key=lambda z: z[1]['tb'])[1]
    pt = lambda v: ('%+.2f%%' % (v * 100)).replace('.', ',').replace('-', '−')      # noqa: E731
    if not loi:
        return ('Lỗ sau phí ở MỌI giai đoạn đủ mẫu. Đỡ lỗ nhất khi %s (%s/lệnh), lỗ nhất khi %s (%s/lệnh). '
                'Không có giai đoạn nào trên dữ liệu quá khứ mà chiến lược này có lời.' % (_thuong(tot['ten']), pt(tot['tb']), _thuong(xau['ten']), pt(xau['tb']))) + _cau_gan(gan_12, tong, pt)
    return ('Có lời sau phí khi: %s. Lỗ nhiều nhất khi %s (%s/lệnh). Chỉ là số đo quá khứ: giai đoạn "có lời" được chọn sau khi đã xem kết quả, '
            'nên dễ là may; cần lời ở nhiều năm khác nhau mới đáng tin.' % ('; '.join('%s (%s/lệnh, %d lệnh)' % (_thuong(x['ten']), pt(x['tb']), x['so']) for x in loi),
                                                                               _thuong(xau['ten']), pt(xau['tb']))) + _cau_gan(gan_12, tong, pt)


def chi_so_tb(gd, m):
    """Trung vi tung chi so tren cac lenh `m` (bo nan)."""
    ra = {'n': int(np.sum(m))}
    for cot, _, _ in CHI_SO:
        if cot in gd:
            v = gd[cot].values[m]
            v = v[~np.isnan(v)]
            if len(v) >= 5:
                ra[cot] = float(np.median(v))
    return ra


def theo_thoi_gian(t_vao, lai, den_ms):
    """Cang gan cang chi tiet: truoc 12 thang gan nhat -> theo nam; 12 thang gan nhat -> theo thang."""
    tg = pd.to_datetime(t_vao, unit='ms')
    moc = pd.Timestamp(den_ms, unit='ms') - pd.DateOffset(months=12)
    cu = tg < moc
    nam = chia(lai[cu], tg[cu].year.values, sorted(set(tg[cu].year)), lambda k: 'Năm %d' % k) if cu.any() else []
    th = tg[~cu].strftime('%Y-%m').values
    thang = chia(lai[~cu], th, sorted(set(th)), lambda k: 'Tháng %s/%s' % (k[5:], k[:4])) if (~cu).any() else []
    return nam, thang


def _cau_gan(g, tong, pt):
    if not g or not tong:
        return ''
    so = 'tốt hơn' if g['tb'] > tong['tb'] else 'kém hơn'
    return (' 12 tháng gần nhất: %d lệnh, thắng %.0f%%, %s/lệnh – %s mức chung (%s)%s.' % (
        g['so'], g['thang'] * 100, pt(g['tb']), so, pt(tong['tb']), ', ít mẫu' if g['it_mau'] else '')
            + (' Gần đây đang LỖ dù cả giai đoạn có lời.' if g['tb'] < 0 < tong['tb'] and not g['it_mau'] else ''))


def phan_tich(t_vao, lai, ngay, chieu=None, den_ms=None, so_gan=10):
    t_vao, lai = np.asarray(t_vao, dtype=np.int64), np.asarray(lai, dtype=float)
    gd = gan_giai_doan(t_vao, ngay)
    xh, bd = gd.xh.values, gd.bd.values
    den_ms = den_ms or (int(t_vao.max()) if len(t_vao) else 0)
    nam, thang = theo_thoi_gian(t_vao, lai, den_ms)
    theo = dict(xu_huong=chia(lai, xh, (1, 0, -1), TEN_XH.get), bien_dong=chia(lai, bd, (0, 1, 2), TEN_BD.get), nam=nam, thang=thang)
    if chieu is not None:
        ph = _phien(t_vao)
        theo['phien'] = chia(lai, ph, [p for p in ('Á (07–14 giờ VN)', 'Âu (14–20 giờ VN)', 'Mỹ (20–04 giờ VN)', 'Đêm Mỹ (04–07 giờ VN)') if p in set(ph)], str)
        theo['chieu'] = chia(lai, np.asarray(chieu), (1, -1), lambda k: 'Lệnh mua' if k > 0 else 'Lệnh bán')
    gan_12 = t_vao >= den_ms - 365 * NGAY
    so_sanh = dict(thang=chi_so_tb(gd, lai > 0), thua=chi_so_tb(gd, lai <= 0),
                   thang_12=chi_so_tb(gd, (lai > 0) & gan_12), thua_12=chi_so_tb(gd, (lai <= 0) & gan_12))
    k = np.argsort(t_vao)[-so_gan:][::-1]
    gan = [dict(t=int(t_vao[i]), lai=float(lai[i]), chieu=int(chieu[i]) if chieu is not None else 1,
                cs={cot: (None if pd.isna(gd[cot].iloc[i]) else float(gd[cot].iloc[i])) for cot, _, _ in CHI_SO if cot in gd})
           for i in k]
    o_ = np.argsort(t_vao, kind='stable')
    return dict(lenh=[[int(t_vao[i]), round(float(lai[i]), 5), int(chieu[i]) if chieu is not None else 1] for i in o_],   # day du lenh (cho bao cao quy luat)
                tong=o_thong_ke(lai), tu=int(t_vao.min()) if len(t_vao) else None, den=int(t_vao.max()) if len(t_vao) else None,
                gan_12=o_thong_ke(lai[gan_12]), theo=theo, so_sanh=so_sanh, gan=gan,
                danh_gia=danh_gia(theo, o_thong_ke(lai[gan_12]), o_thong_ke(lai)))


# ---------- chay ----------
def ds_trong_ngay(db_ngan, ngay, log=None):
    from lavita.nghien_cuu import lavita_trong_ngay as TN
    d = TN.doc_nen(db_ngan, 'BTCUSDT', '15m')
    if d is None:
        return []
    cb = TN.chi_bao(d)
    ra = []
    for vt, (ma, ten) in enumerate(TN.MO_HINH, 1):
        L = TN.chay_mo_hinh(d, cb, ma, TN.KHUNG_MS['15m'])
        if not len(L):
            continue
        x = phan_tich(L.t_vao.values, L.loi.values - TN.PHI, ngay, L.chieu.values)
        x['tong']['truoc'] = float(L.loi.mean())
        nn = TN.ngau_nhien(d, L, TN.KHUNG_MS['15m'], np.ones(len(d), dtype=bool), SO_LAP) - TN.PHI      # cung chieu / cat lo / chot, nen ngau nhien
        x['ngau_nhien'] = dict(tb=float(nn.mean()), hon=float((x['tong']['tb'] > nn).mean()), so_lap=len(nn))
        ra.append(dict(so=vt, nhom='trong_ngay', ma=ma, ten=ten, mo_ta=MO_TA_TN.get(ma, ''), khung='nến 15 phút', phi='phí + trượt 0,12%/lệnh', **x))
        if log:
            log('trong ngay %s: %d lenh' % (ma, len(L)))
    return ra


def ds_quy_tac(db_path, ngay, log=None):
    import lavita_mo_phong as MP
    from lavita.quyet_dinh import lavita_chien_luoc as CL
    them = MP.CUA_SO_VUNG + 2 * 168 + 48
    df = MP.doc_nen(db_path, 'BTCUSDT', 4000, them)
    o, h, l, c = (df[k].to_numpy(float) for k in ('o', 'h', 'l', 'c'))
    t = df['t'].to_numpy(np.int64)
    ra = []
    for vt, r in enumerate(CL.QUY_TAC, 7):     # so co dinh: 1-6 trong ngay, 7-33 quy tac (khong doi khi 1 chien luoc tam khong co lenh)
        ch = MP.chuan_hoa(dict(r, coin='BTCUSDT', ngau_nhien=0))
        sig, tin_ra = MP.chi_bao(df, ch)
        ds, _, _ = MP.chay_lenh(o, h, l, c, sig, tin_ra, them, ch)
        ds = [x for x in ds if not x['mo']]
        if not ds:
            continue
        x = phan_tich(t[[z['vao'] for z in ds]], [z['lai'] for z in ds], ngay)
        x['ngau_nhien'] = ngau_nhien_qt(o, h, l, c, sig, tin_ra, them, ch, x['tong']['tb'])
        ra.append(dict(so=vt, nhom='vai_ngay', ma='qt', ten=CL.ten_quy_tac(ch), mo_ta='Chỉ mua (spot), vào ở giá mở nến 1 giờ sau tín hiệu.',
                       khung='nến 1 giờ', phi=('phí + trượt %g%% mỗi chiều' % (ch['phi'] + ch['truot'])).replace('.', ','),
                       mua_giu=float(c[-1] / o[them] - 1), **x))
        if log:
            log('quy tac %d: %d lenh' % (len(ra), len(ds)))
    return ra


# ---------- 34-36: giu 3 ngay theo BTC 30 ngay + ty le long/short ----------
GIU_LS = 72                     # gio
PHI_LS = 0.0012                 # phi + truot ca 2 chieu (nhu nhom trong ngay)
LS_DAM_DONG = 2.24
LS_GHI_CHU = ('Ngưỡng chọn trên 09/2020–2023, kiểm lại trên 2024+ (giữ 3 ngày, lãi TB/lệnh sau phí): 34 +1,32% → +1,29%; '
              '35 +0,30% → +0,35%; 36 −1,3% → −0,9%. Từ 2024 số lệnh ít (34: 34 lệnh) nên chưa đủ chắc.')
QUY_TAC_LS = [   # (so, ma, ten, mo_ta, dieu kien(r30, ls))
    (34, 'tang_manh', 'Thuận xu hướng mạnh: BTC 30 ngày > +23% và long/short < 2,24',
     'Mỗi 4 giờ (nến 1 giờ đóng lúc 00, 04, … 20 giờ UTC) xét: BTC 30 ngày (đến hết ngày trước) > +23% và tỷ lệ long/short tài khoản Binance < 2,24 '
     '→ mua ở giá mở nến sau, giữ đúng 3 ngày rồi bán ở giá đóng. Không cắt lỗ. 1 lệnh một lúc.', lambda r, l: (r > 0.23) & (l < LS_DAM_DONG)),
    (35, 'day_sau', 'Bắt đáy sâu: BTC 30 ngày < −12% và long/short < 2,24',
     'Như 34 nhưng điều kiện: BTC 30 ngày < −12% (đã giảm sâu) và long/short < 2,24 (đám đông không long quá đông). '
     'Bắt đáy khi BTC chỉ giảm nhẹ (−12% đến −2%) là vùng tệ nhất nên không dùng.', lambda r, l: (r < -0.12) & (l < LS_DAM_DONG)),
    (36, 'dam_dong_long', 'Đối chứng: mua khi đám đông long quá đông (long/short > 2,24)',
     'Mua khi tỷ lệ long/short > 2,24, giữ 3 ngày. Dùng để thấy vùng NÊN TRÁNH, không phải để giao dịch.', lambda r, l: l > LS_DAM_DONG),
]


def doc_ls(db_path, sym='BTCUSDT'):
    """-> (ts ms tang dan, gia tri): ls_ratio_arc (lich su) noi them ls_ratio (gan day) sau moc cuoi cua arc."""
    c = sqlite3.connect('file:%s?mode=ro' % db_path.replace('\\', '/'), uri=True, timeout=30)
    try:
        a = c.execute('SELECT ts, value FROM series WHERE name=? ORDER BY ts', ('%s:ls_ratio_arc' % sym,)).fetchall()
        moc = a[-1][0] if a else -1
        b = c.execute('SELECT ts, value FROM series WHERE name=? AND ts>? ORDER BY ts', ('%s:ls_ratio' % sym, moc)).fetchall()
    finally:
        c.close()
    r = np.array(a + b, dtype=float).reshape(-1, 2)
    return r[:, 0].astype(np.int64), r[:, 1]


def tin_hieu_ls(t, ngay, ls_ts, ls_v, cu_toi_da=6 * 3600000):
    """Moc xet = nen 1 gio dong o boi so 4 gio UTC. -> (vi tri nen tin hieu, r30, ls).
    ls = gia tri co ts <= gio dong - 1 gio (bo qua diem co the chua cong bo), cu hon `cu_toi_da` -> nan. r30 = den het ngay truoc."""
    t = np.asarray(t, dtype=np.int64)
    i = np.where((t + 3600000) % (4 * 3600000) == 0)[0]
    tc = t[i] + 3600000
    j = np.searchsorted(ls_ts, tc - 3600000, side='right') - 1
    ls = np.where(j >= 0, ls_v[np.maximum(j, 0)], np.nan)
    ls = np.where((j >= 0) & (tc - ls_ts[np.maximum(j, 0)] <= cu_toi_da), ls, np.nan)
    r30 = gan_giai_doan(t[i], ngay).r30.values
    return i, r30, ls


def chay_ls(o, c, i, dk, giu=GIU_LS, phi=PHI_LS):
    """1 lenh mot luc: tin hieu o nen i -> mua gia mo nen i+1, ban gia dong nen i+giu. -> (vi tri vao, lai sau phi)."""
    vao, lai, ranh = [], [], -1
    for k in i[dk]:
        if k <= ranh or k + giu >= len(c):
            continue
        vao.append(k + 1)
        lai.append(c[k + giu] / o[k + 1] - 1 - phi)
        ranh = k + giu
    return np.array(vao, dtype=np.int64), np.array(lai)


def ds_loc_ls(db_path, ngay, log=None, so_lap=SO_LAP, hat=13):
    c_ = sqlite3.connect('file:%s?mode=ro' % db_path.replace('\\', '/'), uri=True, timeout=30)
    try:
        r = c_.execute("SELECT open_time, open, close FROM klines WHERE symbol='BTCUSDT' AND interval='1h' ORDER BY open_time").fetchall()
    finally:
        c_.close()
    ls_ts, ls_v = doc_ls(db_path)
    if len(r) < 24 * 60 or not len(ls_ts):
        return []
    a = np.array(r, dtype=float)
    t, o, c = a[:, 0].astype(np.int64), a[:, 1], a[:, 2]
    i, r30, ls = tin_hieu_ls(t, ngay, ls_ts, ls_v)
    co = ~np.isnan(r30) & ~np.isnan(ls)
    ra = []
    if not co.any():
        return ra
    with np.errstate(invalid='ignore'):
        for so, ma, ten, mo_ta, dk in QUY_TAC_LS:
            vao, lai = chay_ls(o, c, i, co & dk(r30, ls))
            # hien tai: moc xet gan nhat
            k = len(i) - 1
            hien = dict(t=int(t[i[k]] + 3600000), r30=None if np.isnan(r30[k]) else float(r30[k]), ls=None if np.isnan(ls[k]) else float(ls[k]),
                        dat=bool(co[k] and dk(r30[k], ls[k])))
            if not len(vao):
                continue
            x = phan_tich(t[vao], lai, ngay)
            rg = np.random.default_rng(hat)
            cho = i[co]
            cho = cho[cho + GIU_LS < len(c)]
            nn = np.array([np.mean(c[s + GIU_LS] / o[s + 1] - 1 - PHI_LS) for s in (rg.choice(cho, len(vao)) for _ in range(so_lap))])
            x['ngau_nhien'] = dict(tb=float(nn.mean()), hon=float((x['tong']['tb'] > nn).mean()), so_lap=len(nn))
            dau = i[co][0] + 1
            ra.append(dict(so=so, nhom='loc_ls', ma=ma, ten=ten, mo_ta=mo_ta, khung='nến 1 giờ, xét mỗi 4 giờ, giữ 3 ngày', phi='phí + trượt 0,12%/lệnh',
                           mua_giu=float(c[-1] / o[dau] - 1), hien_tai=hien, ghi_chu_nguong=LS_GHI_CHU, **x))
            if log:
                log('loc long/short %d: %d lenh' % (so, len(vao)))
    return ra


def ngau_nhien_qt(o, h, l, c, sig, tin_ra, bd, ch, tb, so_lap=SO_LAP, hat=11):
    """Mua o nen NGAU NHIEN cung tan suat tin hieu, cung cach ra lenh -> loi TB/lenh sau phi trung binh + ty le lan quy tac hon."""
    import lavita_mo_phong as MP
    rg = np.random.default_rng(hat)
    p = float(np.asarray(sig[bd:], dtype=bool).mean())
    kq = []
    for _ in range(so_lap):
        s_ = np.zeros(len(c), dtype=bool)
        s_[bd:] = rg.random(len(c) - bd) < p
        ds, _, _ = MP.chay_lenh(o, h, l, c, s_, tin_ra, bd, ch)
        ds = [z['lai'] for z in ds if not z['mo']]
        if ds:
            kq.append(float(np.mean(ds)))
    kq = np.array(kq)
    return dict(tb=float(kq.mean()) if len(kq) else None, hon=float((tb > kq).mean()) if len(kq) else None, so_lap=len(kq))


def _file(goc):
    return os.path.join(goc, 'reports', 'nghien_cuu', 'chien_luoc_giai_doan.json')


def chay(goc=None, db_path=None, log=None):
    goc = goc or GOC
    db_path = db_path or os.path.join(goc, 'data', 'btc.sqlite')
    ngay = bang_ngay(db_path)
    ds = []
    p_ngan = os.path.join(os.path.dirname(os.path.abspath(db_path)), 'nen_ngan.sqlite')
    if os.path.isfile(p_ngan):
        ds += ds_trong_ngay(p_ngan, ngay, log)
    ds += ds_quy_tac(db_path, ngay, log)
    try:                                     # 34-36: can series long/short; loi rieng khong lam hong 1-33
        ds += ds_loc_ls(db_path, ngay, log)
    except Exception as e:                   # noqa: BLE001
        if log:
            log('loc long/short loi: %s' % e)
    kq = dict(tao_luc=int(time.time() * 1000), ds=ds, chua_do=[dict(ten=a, ly_do=b) for a, b in CHUA_DO],
              ghi_chu='Số đo quá khứ, sau phí. Giai đoạn = trạng thái BTC lúc vào lệnh (chỉ dùng dữ liệu đến hết ngày trước). '
                      'Ô dưới %d lệnh: ít mẫu, chỉ để biết. Không phải khuyến nghị đầu tư.' % IT_MAU)
    p = _file(goc)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tam', 'w', encoding='utf-8') as f:
        json.dump(kq, f, ensure_ascii=False)
    os.replace(p + '.tam', p)
    return kq


def doc(goc=None):
    try:
        with open(_file(goc or GOC), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


# ---------- van ban cho bot (chi thu vien chuan) ----------
def _pt(v, so=2):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return '–'
    return ('%+.*f%%' % (so, v * 100)).replace('.', ',').replace('-', '−')


def _ngay(ms):
    return time.strftime('%m/%Y', time.localtime(ms / 1000))


def van_ban_danh_sach(kq):
    if not kq or not kq.get('ds'):
        return 'Chưa có kết quả chia giai đoạn (máy tự đo lại sáng Chủ nhật; chạy tay: python -m lavita.nghien_cuu.lavita_chien_luoc_giai_doan).'
    ra = ['CHIẾN LƯỢC BTC ĐÃ KIỂM ĐỊNH (đo %s) – gõ /chienluoc <số> để xem thắng / thua ở giai đoạn nào' % time.strftime('%d/%m/%Y', time.localtime(kq['tao_luc'] / 1000))]
    for nhom, tieu in (('trong_ngay', 'TRONG NGÀY (nến 15 phút)'), ('vai_ngay', 'VÀI NGÀY – 1 TUẦN (nến 1 giờ, chỉ mua)'),
                       ('loc_ls', 'GIỮ 3 NGÀY THEO BTC 30 NGÀY + TỶ LỆ LONG/SHORT (chỉ mua)')):
        xs = [x for x in kq['ds'] if x['nhom'] == nhom]
        if xs:
            ra += ['', tieu]
        for x in xs:
            nn = x.get('ngau_nhien') or {}
            ra.append('%d. %s · %d lệnh · sau phí %s/lệnh%s%s' % (x['so'], x['ten'], x['tong']['so'], _pt(x['tong']['tb']),
                      (' · %s' % ('HƠN vào ngẫu nhiên' if nn['hon'] >= 0.95 else 'không hơn vào ngẫu nhiên (%s)' % _pt(nn['tb']))) if nn.get('hon') is not None else '',
                      ' · lúc này: ĐANG THỎA điều kiện' if (x.get('hien_tai') or {}).get('dat') else ''))
    if kq.get('chua_do'):
        ra += ['', 'CHƯA KIỂM ĐỊNH: ' + '; '.join('%s (%s)' % (x['ten'], x['ly_do']) for x in kq['chua_do'])]
    co_loi = [x for x in kq['ds'] if x['tong']['tb'] > 0]
    that = [x for x in co_loi if ((x.get('ngau_nhien') or {}).get('hon') or 0) >= 0.95]
    if not co_loi:
        y = 'Không chiến lược nào lời sau phí tính cả giai đoạn. Xem từng số để biết giai đoạn nào đỡ / tệ hơn.'
    else:
        y = ('%d chiến lược lời sau phí tính cả giai đoạn (%s), nhưng chỉ %d hơn vào lệnh ngẫu nhiên cùng cách thoát%s. '
             'Phần còn lại lời chủ yếu vì BTC tăng giá dài hạn – mua lúc nào giữ vài ngày cũng lời tương tự. '
             'Thử %d chiến lược nên vài cái "hơn" có thể do may. Mỗi quy tắc ở đây chạy cố định trên toàn bộ lịch sử; kiểm thử chọn quy tắc theo từng giai đoạn (đi tới, /chienluoc coin) cho BTC là KHÔNG ĐẠT.' % (
                 len(co_loi), ', '.join(str(x['so']) for x in co_loi), len(that), (' (%s)' % ', '.join(str(x['so']) for x in that)) if that else '', len(kq['ds'])))
    ra += ['', '↳ ' + y,
           'Bảng kiểm thử theo coin (cách cũ): /chienluoc coin', kq['ghi_chu']]
    return '\n'.join(ra)


NGUONG_KHAC = dict(r30=0.03, rsi=5, ma50=0.03, vol=0.004, fund=0.00003, dvol=5)     # chenh lech dang ke giua lenh thang / thua


def _in_cs(cot, v):
    kieu = next(k for c, _, k in CHI_SO if c == cot)
    if v is None:
        return '–'
    if kieu == 'so':
        return ('%.0f' % v)
    return _pt(v, 3 if kieu == 'pt3' else 1)


def _dong_cs(cs):
    return ', '.join('%s %s' % (ten, _in_cs(cot, cs[cot])) for cot, ten, _ in CHI_SO if cs.get(cot) is not None)


def nhan_xet_chi_so(th, tu):
    """Cau so sanh chi so luc vao: lenh thang khac lenh thua o dau (chi neu chenh lech dang ke)."""
    ra = []
    for cot, ten, _ in CHI_SO:
        if cot in th and cot in tu and abs(th[cot] - tu[cot]) >= NGUONG_KHAC[cot]:
            ra.append('%s %s hơn (%s so với %s)' % (ten, 'cao' if th[cot] > tu[cot] else 'thấp', _in_cs(cot, th[cot]), _in_cs(cot, tu[cot])))
    return ra


def van_ban_chi_tiet(kq, so):
    x = next((z for z in (kq or {}).get('ds') or [] if z['so'] == so), None)
    if not x:
        return 'Không có chiến lược số %s. Gõ /chienluoc để xem danh sách.' % so
    tg = x['tong']
    ra = ['CHIẾN LƯỢC %d: %s' % (x['so'], x['ten']), '%s · %s · BTC %s – %s' % (
        {'trong_ngay': 'Trong ngày', 'loc_ls': 'Giữ 3 ngày'}.get(x['nhom'], 'Vài ngày – 1 tuần'), x['khung'], _ngay(x['tu']), _ngay(x['den']))]
    if x.get('mo_ta'):
        ra.append('Cách vào / ra: ' + x['mo_ta'])
    ht = x.get('hien_tai')
    if ht:
        ra.append('LÚC NÀY (%s): BTC 30 ngày %s, long/short %s → %s' % (
            time.strftime('%d/%m %H:%M', time.localtime(ht['t'] / 1000)), _pt(ht['r30'], 1), '–' if ht['ls'] is None else ('%.2f' % ht['ls']).replace('.', ','),
            'ĐANG THỎA điều kiện của chiến lược này' if ht['dat'] else 'chưa thỏa điều kiện'))
    if x.get('ghi_chu_nguong'):
        ra.append('Ngưỡng: ' + x['ghi_chu_nguong'])
    d = 'TỔNG: %d lệnh, thắng %.0f%%, %slời TB %s/lệnh sau phí, cộng dồn %s' % (
        tg['so'], tg['thang'] * 100, ('trước phí %s, ' % _pt(tg['truoc'], 3)) if 'truoc' in tg else '', _pt(tg['tb']), _pt(tg['tong'], 1))
    if x.get('mua_giu') is not None:
        d += ' (mua rồi giữ cả giai đoạn %s)' % _pt(x['mua_giu'], 1)
    ra.append(d + ' · ' + x['phi'])
    nn = x.get('ngau_nhien') or {}
    if nn.get('hon') is not None:
        ra.append('SO VỚI VÀO NGẪU NHIÊN (%d lần, cùng %s, cùng cách thoát): ngẫu nhiên %s/lệnh · chiến lược hơn %.0f%% số lần → %s' % (
            nn['so_lap'], 'chiều / cắt lỗ / chốt lời' if x['nhom'] == 'trong_ngay' else 'số lệnh', _pt(nn['tb']), nn['hon'] * 100,
            'có lợi thế thật so với chọn bừa' if nn['hon'] >= 0.95 else 'KHÔNG hơn chọn bừa – lời / lỗ chủ yếu do thị trường, không do quy tắc'))
    g12 = x.get('gan_12')
    ra += ['', '12 THÁNG GẦN NHẤT: ' + ('%d lệnh, thắng %.0f%%, %s/lệnh, cộng dồn %s%s' % (
        g12['so'], g12['thang'] * 100, _pt(g12['tb']), _pt(g12['tong'], 1), ' · ít mẫu' if g12['it_mau'] else '') if g12 else 'không có lệnh')]

    def bang(tieu, os_):
        if not os_:
            return
        ra.extend(['', tieu])
        for o in os_:
            ra.append('• %s: %d lệnh · thắng %.0f%% · %s/lệnh · cộng dồn %s%s' % (
                o['ten'], o['so'], o['thang'] * 100, _pt(o['tb']), _pt(o['tong'], 1), ' · ít mẫu' if o['it_mau'] else ''))

    bang('TỪNG THÁNG TRONG 12 THÁNG QUA (gần nhất ở dưới)', x['theo'].get('thang'))
    if x.get('gan'):
        ra += ['', '%d LỆNH GẦN NHẤT (chỉ số BTC lúc vào lệnh, tính đến hết ngày trước)' % len(x['gan'])]
        for z in x['gan']:
            ra.append('• %s · %s · %s %s · %s' % (time.strftime('%d/%m/%Y %H:%M', time.localtime(z['t'] / 1000)),
                                                   'mua' if z['chieu'] > 0 else 'bán', 'THẮNG' if z['lai'] > 0 else 'thua', _pt(z['lai']), _dong_cs(z['cs'])))
    ss = x.get('so_sanh') or {}
    if ss.get('thang') and ss.get('thua'):
        n = lambda z: (' (%d lệnh)' % z['n']) if 'n' in z else ''      # noqa: E731
        ra += ['', 'LÚC LỆNH THẮNG, CÁC CHỈ SỐ KHÁC THẾ NÀO (trung vị lúc vào lệnh)',
               '• Lệnh thắng%s: %s' % (n(ss['thang']), _dong_cs(ss['thang'])), '• Lệnh thua%s: %s' % (n(ss['thua']), _dong_cs(ss['thua']))]
        if ss.get('thang_12') and ss.get('thua_12') and len(ss['thang_12']) > 1 and len(ss['thua_12']) > 1:
            ra += ['• 12 tháng qua – thắng%s: %s' % (n(ss['thang_12']), _dong_cs(ss['thang_12'])),
                   '• 12 tháng qua – thua%s: %s' % (n(ss['thua_12']), _dong_cs(ss['thua_12']))]
        nx = nhan_xet_chi_so(ss['thang'], ss['thua'])
        it = min(ss['thang'].get('n', 0), ss['thua'].get('n', 0)) < IT_MAU
        if nx and it:
            y = ('Khác nhau ở: ' + '; '.join(nx) + '. Nhưng một bên dưới %d lệnh nên khác biệt này rất có thể do may – chỉ để biết.' % IT_MAU)
        elif nx:
            y = 'Lệnh thắng thường vào khi ' + '; '.join(nx) + '. Đây là khác biệt TRUNG BÌNH, không phải điều kiện bảo đảm thắng.'
        else:
            y = 'Lệnh thắng và lệnh thua vào ở điều kiện gần như giống nhau – các chỉ số này không giúp lọc lệnh thắng.'
        ra.append('↳ Ý nghĩa: ' + y)
    bang('THEO XU HƯỚNG BTC LÚC VÀO LỆNH', x['theo'].get('xu_huong'))
    bang('THEO ĐỘ BIẾN ĐỘNG 30 NGÀY (chia 3 mức bằng nhau)', x['theo'].get('bien_dong'))
    bang('THEO PHIÊN VÀO LỆNH', x['theo'].get('phien'))
    bang('THEO CHIỀU', x['theo'].get('chieu'))
    bang('CÁC NĂM TRƯỚC (gộp theo năm)', x['theo'].get('nam'))
    ra += ['', '↳ Đánh giá: ' + x['danh_gia'],
           '"/lệnh" = lời / lỗ trung bình mỗi lệnh theo % giá, đã trừ phí. Cộng dồn = cộng các lệnh, mỗi lệnh cùng số vốn.',
           'Số đo quá khứ, không phải khuyến nghị đầu tư.']
    return '\n'.join(ra)


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass
    t0 = time.time()
    k = chay(log=print)
    print('Xong %d chien luoc (%.0fs)' % (len(k['ds']), time.time() - t0))
