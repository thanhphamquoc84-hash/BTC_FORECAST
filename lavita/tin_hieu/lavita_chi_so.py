# -*- coding: utf-8 -*-
"""D0 (21/11/2026) - CHI SO NAO DOAN DUNG XU HUONG: xac suat dung cua tung chi so ky thuat, theo coin x khung x giai doan.
Chi DOC data\\btc.sqlite, khong goi mang. Tham khao, khong phai khuyen nghi dau tu.

  .venv\\Scripts\\python.exe lavita_chi_so.py                 # do lai top 50 (vai phut den vai chuc phut) -> reports\\chi_so\\
  .venv\\Scripts\\python.exe lavita_chi_so.py --coin BTCUSDT,ETHUSDT
  .venv\\Scripts\\python.exe lavita_chi_so.py --hien-tai      # chi so dang bao gi luc nay (nhe, chay moi gio)

Cach cham (khong nhin truoc):
  - Moi chi so tai moi nen DA DONG cho 1 tin hieu: +1 bao tang / -1 bao giam / 0 khong bao. Tham so co dinh, khong do.
  - Mau khong chong lan: moi N nen 1 mau; ket qua = gia dong N nen sau so voi gia dong nen hien tai. N = 1 nen va N = tam dai hon cua khung.
  - DUNG = bao tang roi gia tang, hoac bao giam roi gia giam. So voi KY VONG NEU DOAN MO: bao tang n1 lan, bao giam n2 lan thi doan mo dung
    (n1 x ty le nen tang + n2 x ty le nen giam) / (n1 + n2). "Hon nen" = dung - ky vong (diem %).
  - Giai doan: tung nam; va boi canh BTC luc do (loi nhuan 90 ngay cua BTC > +20% / < -20% / con lai) - trong moi giai doan dung ty le nen CUA giai doan do.
  - Nhan: CO GIA TRI khi >= 100 lan bao, hon nen co y nghia sau hieu chinh Benjamini-Hochberg 10% tren TOAN BO phep thu (moi coin, khung, chi so),
    va ca 2 nua lich su cung hon nen. NGUOC = co y nghia nhung nguoc chieu. Con lai: chua du bang chung / khong hon may rui / it mau.
Phan doc ket qua (nhan, nhan_dinh, van_ban) chi dung thu vien chuan de trang giao dien va bot goi duoc.
"""
import json
import math
import os
import sys
import time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # goc repo (file nay nam trong lavita\<nhom>\)
sys.path.insert(0, GOC)
PHIEN_BAN = 1
KHUNG = ('1h', '4h', '8h', '1d', '1w')
KHUNG_TEN = {'1h': '1 giờ', '4h': '4 giờ', '8h': '8 giờ', '1d': '1 ngày', '1w': '1 tuần'}
MAU_TOI_THIEU = 100          # so lan bao toi thieu de xet nhan
MAU_GD = 30                  # so lan bao toi thieu trong 1 giai doan
FDR = 0.10
BTC_NGUONG = 0.20            # loi nhuan 90 ngay cua BTC
NHOM = [('xu_huong', 'Theo xu hướng'), ('dong_luong', 'Động lượng'), ('dao_chieu', 'Đảo chiều'), ('khoi_luong', 'Khối lượng'),
        ('phai_sinh', 'Phái sinh'), ('tong_hop', 'Tổng hợp')]
NHOM_TEN = dict(NHOM)
# (ma, nhom, ten, khi nao bao tang, khi nao bao giam)
CHI_SO = [
    ('gia_ma50', 'xu_huong', 'Giá so với MA50', 'giá đóng trên MA50', 'giá đóng dưới MA50'),
    ('ma20_ma50', 'xu_huong', 'MA20 so với MA50', 'MA20 trên MA50', 'MA20 dưới MA50'),
    ('macd', 'xu_huong', 'MACD (12, 26, 9)', 'MACD trên đường tín hiệu', 'MACD dưới đường tín hiệu'),
    ('pha_20', 'xu_huong', 'Phá đỉnh / đáy 20 nến', 'đóng trên đỉnh 20 nến trước', 'đóng dưới đáy 20 nến trước'),
    ('cau_truc', 'xu_huong', 'Cấu trúc đỉnh – đáy', 'đỉnh cao dần, đáy cao dần', 'đỉnh thấp dần, đáy thấp dần'),
    ('adx', 'xu_huong', 'ADX + DI (14)', 'ADX > 25 và +DI trên −DI', 'ADX > 25 và −DI trên +DI'),
    ('dong_luong', 'dong_luong', 'Lợi nhuận 25 nến', 'tăng vượt vùng nhiễu', 'giảm vượt vùng nhiễu'),
    ('rsi_50', 'dong_luong', 'RSI trên / dưới 50', 'RSI > 55', 'RSI < 45'),
    ('stoch', 'dong_luong', 'Stochastic (14, 3)', '%K trên %D', '%K dưới %D'),
    ('rsi_qua', 'dao_chieu', 'RSI quá bán / quá mua', 'RSI < 30 (quá bán)', 'RSI > 70 (quá mua)'),
    ('bollinger', 'dao_chieu', 'Dải Bollinger (20, 2)', 'đóng dưới dải dưới', 'đóng trên dải trên'),
    ('xa_ma', 'dao_chieu', 'Giá xa MA bất thường', 'thấp xa dưới MA50', 'cao xa trên MA50'),
    ('phan_ky', 'dao_chieu', 'Phân kỳ RSI', 'đáy giá thấp hơn nhưng RSI cao hơn', 'đỉnh giá cao hơn nhưng RSI thấp hơn'),
    ('obv', 'khoi_luong', 'OBV so với trung bình 20', 'OBV trên trung bình', 'OBV dưới trung bình'),
    ('kl_lon', 'khoi_luong', 'Nến khối lượng lớn', 'khối lượng > 2 lần TB, nến tăng', 'khối lượng > 2 lần TB, nến giảm'),
    ('mua_chu_dong', 'khoi_luong', 'Tỷ lệ mua chủ động', 'mua chủ động cao bất thường', 'bán chủ động cao bất thường'),
    ('funding', 'phai_sinh', 'Funding bất thường (ngược đám đông)', 'funding thấp nhất 10% của 90 ngày', 'funding cao nhất 10% của 90 ngày'),
    ('trang_thai', 'tong_hop', 'Trạng thái xu hướng 3 tiêu chí', 'trạng thái TĂNG', 'trạng thái GIẢM'),
]
CS = {c[0]: dict(ma=c[0], nhom=c[1], ten=c[2], tang=c[3], giam=c[4]) for c in CHI_SO}
CHE_DO = [('btc_tang', 'BTC tăng mạnh'), ('btc_ngang', 'BTC đi ngang'), ('btc_giam', 'BTC giảm mạnh')]
CHE_DO_TEN = dict(CHE_DO)
NHAN = {'co_gia_tri': 'CÓ GIÁ TRỊ', 'nguoc': 'NGƯỢC', 'chua_du': 'CHƯA ĐỦ BẰNG CHỨNG', 'khong': 'KHÔNG HƠN MAY RỦI', 'it_mau': 'ÍT MẪU'}
GHI_CHU = ('Đo trên dữ liệu quá khứ; quá khứ không bảo đảm tương lai, chỉ số CÓ GIÁ TRỊ vẫn có thể thôi hiệu quả. '
           'Xác suất đúng cao hơn nền vài điểm % chưa chắc đủ bù phí giao dịch. Tham khảo, không phải khuyến nghị đầu tư.')


# ====================== TINH (can numpy / pandas - nap khi goi) ======================
def tin_hieu(b, a, funding=None):
    """b: nen cua khung (open, high, low, close, volume[, taker]); a: btcf.trend.analyze cung khung (cung so dong).
    -> dict ma chi so -> mang int8 (+1 / 0 / -1), chi dung du lieu toi nen do."""
    import numpy as np
    import pandas as pd
    if len(a) != len(b):
        raise ValueError('nen va phan tich xu huong lech so dong')
    o, h, l, c, v = (b[x].astype(float) for x in ('open', 'high', 'low', 'close', 'volume'))
    o, h, l, c, v = (x.reset_index(drop=True) for x in (o, h, l, c, v))

    def dau(tang, giam):
        return (np.where(np.asarray(tang, dtype=bool), 1, 0) - np.where(np.asarray(giam, dtype=bool), 1, 0)).astype(np.int8)
    ra = {}
    ma20, ma50 = c.rolling(20).mean(), c.rolling(50).mean()
    ra['gia_ma50'] = dau(c > ma50, c < ma50)
    ra['ma20_ma50'] = dau(ma20 > ma50, ma20 < ma50)
    macd = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    hist = macd - macd.ewm(span=9, adjust=False).mean()
    du = pd.Series(np.arange(len(c)) >= 35)                           # bo doan khoi dong EMA
    ra['macd'] = dau((hist > 0) & du, (hist < 0) & du)
    ra['pha_20'] = dau(c > h.rolling(20).max().shift(1), c < l.rolling(20).min().shift(1))
    ra['cau_truc'] = a['s_struct'].values.astype(np.int8)
    pc = c.shift(1)
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    len_, xuong = h.diff(), -l.diff()
    dmp = len_.where((len_ > xuong) & (len_ > 0), 0.0)
    dmm = xuong.where((xuong > len_) & (xuong > 0), 0.0)
    w = dict(alpha=1 / 14, adjust=False, min_periods=14)
    atr = tr.ewm(**w).mean()
    dip, dim = 100 * dmp.ewm(**w).mean() / atr, 100 * dmm.ewm(**w).mean() / atr
    adx = (100 * (dip - dim).abs() / (dip + dim).replace(0, np.nan)).ewm(**w).mean()
    ra['adx'] = dau((adx > 25) & (dip > dim), (adx > 25) & (dim > dip))
    ra['dong_luong'] = a['s_mom'].values.astype(np.int8)
    rsi = pd.Series(a['rsi'].values)
    du = pd.Series(np.arange(len(c)) >= 30)
    ra['rsi_50'] = dau((rsi > 55) & du, (rsi < 45) & du)
    ll, hh = l.rolling(14).min(), h.rolling(14).max()
    k = (100 * (c - ll) / (hh - ll).replace(0, np.nan)).rolling(3).mean()
    d = k.rolling(3).mean()
    ra['stoch'] = dau(k > d, k < d)
    ra['rsi_qua'] = dau((rsi < 30) & du, (rsi > 70) & du)
    sd = c.rolling(20).std(ddof=0)
    ra['bollinger'] = dau(c < ma20 - 2 * sd, c > ma20 + 2 * sd)
    ra['xa_ma'] = (-a['overext'].values).astype(np.int8)
    ra['phan_ky'] = a['div'].values.astype(np.int8)
    obv = (np.sign(c.diff().fillna(0)) * v).cumsum()
    obv20 = obv.rolling(20).mean()
    ra['obv'] = dau(obv > obv20, obv < obv20)
    lon = v > 2 * v.rolling(20).mean().shift(1)
    ra['kl_lon'] = dau(lon & (c > o), lon & (c < o))
    if 'taker' in b and b['taker'].notna().sum() > 300:
        tk = b['taker'].astype(float).reset_index(drop=True)
        tl = tk.rolling(20).sum() / v.rolling(20).sum().replace(0, np.nan)
        tb, ts = tl.rolling(200, min_periods=100).mean().shift(1), tl.rolling(200, min_periods=100).std().shift(1)
        ra['mua_chu_dong'] = dau(tl > tb + ts, tl < tb - ts)
    if funding is not None and len(funding) > 120:
        q = funding.rolling(270, min_periods=90)
        cao, thap = funding > q.quantile(0.9).shift(1), funding < q.quantile(0.1).shift(1)
        f = (thap.astype(int) - cao.astype(int)).reindex(a.index, method='ffill')     # funding da biet toi gio dong nen
        co = funding.rolling(270, min_periods=90).count().shift(1).reindex(a.index, method='ffill')
        ra['funding'] = np.where(co.notna().values, f.fillna(0).values, 0).astype(np.int8)
    ra['trang_thai'] = a['state'].values.astype(np.int8)
    return ra


def che_do_btc(kl_btc):
    """Chuoi 'btc_tang' / 'btc_ngang' / 'btc_giam' theo GIO DONG nen 1h cua BTC (loi nhuan 90 ngay, chi dung qua khu)."""
    import numpy as np
    import pandas as pd
    c = kl_btc['close'].astype(float)
    r = c / c.shift(24 * 90) - 1
    s = pd.Series(np.where(r > BTC_NGUONG, 'btc_tang', np.where(r < -BTC_NGUONG, 'btc_giam', 'btc_ngang')), index=c.index, dtype=object)
    s[r.isna()] = None
    s.index = s.index + pd.Timedelta(hours=1)
    return s


def wilson(k, n, z=1.96):
    if not n:
        return None, None
    p = k / n
    m = z * z / n
    g = (p + m / 2) / (1 + m)
    e = z * math.sqrt(p * (1 - p) / n + m / (4 * n)) / (1 + m)
    return max(0.0, g - e), min(1.0, g + e)


def _dem(sig, tang, giam):
    """-> (so lan bao tang, bao giam, dung khi bao tang, dung khi bao giam, ky vong doan mo, phuong sai)"""
    n = len(sig)
    if not n:
        return 0, 0, 0, 0, 0.0, 0.0
    pt, pg = float(tang.mean()), float(giam.mean())
    T, G = sig == 1, sig == -1
    nt, ng = int(T.sum()), int(G.sum())
    return nt, ng, int((tang & T).sum()), int((giam & G).sum()), nt * pt + ng * pg, nt * pt * (1 - pt) + ng * pg * (1 - pg)


def _hon(sig, tang, giam, toi_thieu=1):
    """-> (so lan bao, hon nen, z); hon nen = None khi it hon toi_thieu lan bao."""
    nt, ng, ht, hg, kv, var = _dem(sig, tang, giam)
    n = nt + ng
    if n < toi_thieu or not n:
        return n, None, None
    return n, round((ht + hg - kv) / n, 4), (round((ht + hg - kv) / math.sqrt(var), 2) if var > 0 else 0.0)


def cham(sig, fwd, nam, cd):
    """Thong ke 1 chi so tren cac diem mau (da lay khong chong lan). sig, fwd, nam, cd: mang cung do dai."""
    import numpy as np
    tang, giam = fwd > 0, fwd < 0
    nt, ng, ht, hg, kv, var = _dem(sig, tang, giam)
    n = nt + ng
    if not n:
        return dict(nt=0, ng=0, n=0)
    lo, hi = wilson(ht + hg, n)
    z = (ht + hg - kv) / math.sqrt(var) if var > 0 else 0.0
    m = len(sig) // 2
    gd = {}
    for ten, mask in [(str(y), nam == y) for y in sorted(set(nam.tolist()))] + [(k, cd == k) for k, _ in CHE_DO]:
        k, hgd, zgd = _hon(sig[mask], tang[mask], giam[mask], MAU_GD)
        if hgd is not None:
            gd[ten] = [k, hgd, zgd]
    return dict(nt=nt, ng=ng, n=n, z=round(z, 2), dt=round(ht / nt, 4) if nt else None, dg=round(hg / ng, 4) if ng else None,
                dung=round((ht + hg) / n, 4), kv=round(kv / n, 4), hon=round((ht + hg - kv) / n, 4), lo=round(lo, 4), hi=round(hi, 4),
                p=float(math.erfc(abs(z) / math.sqrt(2))),
                nua=[_hon(sig[:m], tang[:m], giam[:m], 20)[1], _hon(sig[m:], tang[m:], giam[m:], 20)[1]],     # nua dau / nua sau lich su
                lt=round(float(np.mean(fwd[sig == 1])), 5) if nt else None, lg=round(float(np.mean(fwd[sig == -1])), 5) if ng else None, gd=gd)


def _nhom_diem(cs):
    """Diem nhom theo giai doan = trung binh 'hon nen' va trung binh z cua cac chi so trong nhom (chi so du mau trong giai doan do).
    -> {nhom: {giai doan: [so chi so, hon nen TB, z TB]}}. z TB >= 2 moi goi la hon doan mo ro (than trong: chi so cung nhom tuong quan nhau)."""
    ra = {}
    for ma, x in cs.items():
        nh = ra.setdefault(CS[ma]['nhom'], {})
        if x.get('n', 0) >= MAU_GD:
            nh.setdefault('tat_ca', []).append((x['hon'], x['z']))
        for g, (k, h, z) in (x.get('gd') or {}).items():
            nh.setdefault(g, []).append((h, z))
    return {nh: {g: [len(v), round(sum(h for h, _ in v) / len(v), 4), round(sum(z for _, z in v) / len(v), 2)] for g, v in d.items()}
            for nh, d in ra.items()}


def cham_khung(b, a, cd_gio, funding=None, tam_dai=None):
    """1 coin x 1 khung -> dict(so_nen, tu, den, N1, Ne). cd_gio: chuoi che do BTC theo gio dong nen (hoac None)."""
    import numpy as np
    sig = tin_hieu(b, a, funding)
    n = len(a)
    khoi_dong = 200 if n > 1000 else 60
    c = a['close'].values.astype(float)
    nam = a.index.year.values
    cd = cd_gio.reindex(a.index, method='ffill').values if cd_gio is not None else np.full(n, None, dtype=object)
    ra = dict(so_nen=n, tu=int(a.index[min(khoi_dong, n - 1)].value // 1_000_000), den=int(a.index[-1].value // 1_000_000))
    for khoa, N in (('N1', 1), ('Ne', tam_dai)):
        if not N:
            continue
        ix = np.arange(khoi_dong, n - N, N)
        if ix.size < 60:
            continue
        fwd = np.log(c[ix + N] / c[ix])
        cs = {ma: cham(s[ix], fwd, nam[ix], cd[ix]) for ma, s in sig.items()}
        ra[khoa] = dict(N=int(N), n_mau=int(ix.size), nen_tang=round(float((fwd > 0).mean()), 4), nen_giam=round(float((fwd < 0).mean()), 4),
                        cs=cs, nhom=_nhom_diem(cs))
    return ra


def _nen_khung(kl, tf):
    from btcf import trend
    b = trend.bars(kl, tf)
    if 'taker_buy_base' in kl:
        if tf.rule == '1h':
            tk = kl['taker_buy_base']
        else:
            kw = dict(label='left', closed='left')
            if tf.rule in ('4h', '8h'):
                kw['origin'] = 'epoch'
            tk = kl['taker_buy_base'].resample(tf.rule, **kw).sum(min_count=1)
        b['taker'] = tk.reindex(b.index)
    return b


def cham_coin(kl, coin, kl_btc=None, funding=None, khung=KHUNG):
    from btcf import trend
    cd = che_do_btc(kl_btc if kl_btc is not None else kl) if (kl_btc is not None or coin == 'BTCUSDT') else None
    ra = dict(coin=coin, tao_luc=int(time.time() * 1000), khung={})
    for key in khung:
        tf = trend.FRAME_BY_KEY[key]
        a = trend.analyze(kl, tf)
        if a.empty or len(a) < 300:
            continue
        ra['khung'][key] = cham_khung(_nen_khung(kl, tf), a, cd, funding, tf.eval_bars)
    return ra


def hien_tai_coin(kl, funding=None, khung=KHUNG):
    """Chi so dang bao gi o nen DA DONG gan nhat (chi tinh phan duoi)."""
    from btcf import trend
    ra = {}
    for key in khung:
        tf = trend.FRAME_BY_KEY[key]
        duoi = trend.tail_for(kl, tf)
        a = trend.analyze(duoi, tf)
        if a.empty:
            continue
        sig = tin_hieu(_nen_khung(duoi, tf), a, funding)
        ra[key] = dict(luc=int(a.index[-1].value // 1_000_000), cs={ma: int(s[-1]) for ma, s in sig.items()})
    return ra


# ====================== LUU / DOC (thu vien chuan) ======================
def _thu_muc(goc=None):
    return os.path.join(goc or GOC, 'reports', 'chi_so')


def _ghi(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tam', 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(p + '.tam', p)


def _doc(p):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def doc_coin(goc, coin):
    return _doc(os.path.join(_thu_muc(goc), 'coin', coin + '.json'))


def doc_tong_hop(goc=None):
    return _doc(os.path.join(_thu_muc(goc), 'tong_hop.json'))


def doc_hien_tai(goc=None):
    return _doc(os.path.join(_thu_muc(goc), 'hien_tai.json'))


def nguong_bh(ps, q=FDR):
    """Nguong p cua Benjamini-Hochberg: p <= nguong thi qua. Khong co phep thu nao qua -> 0."""
    ps = sorted(ps)
    m, ng = len(ps), 0.0
    for i, p in enumerate(ps, 1):
        if p <= q * i / m:
            ng = p
    return ng


def nhan(x, nguong_p):
    """Nhan cua 1 chi so (dict thong ke cua cham)."""
    if not x or x.get('n', 0) < MAU_TOI_THIEU:
        return 'it_mau'
    nua = x.get('nua') or [None, None]
    cung = lambda dau: all(h is not None and h * dau > 0 for h in nua)   # noqa: E731
    if x['p'] <= nguong_p:
        if x['hon'] > 0 and cung(1):
            return 'co_gia_tri'
        if x['hon'] < 0 and cung(-1):
            return 'nguoc'
    if x['p'] < 0.05 and (cung(1) or cung(-1)):
        return 'chua_du'
    return 'khong'


def _trung_vi(v):
    v = sorted(v)
    n = len(v)
    return None if not n else (v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2)


def tong_hop(goc=None, dang_chay=None):
    """Doc moi file coin -> nguong BH toan cuc, bang dem theo chi so, bang nhom x giai doan, nhan dinh chung. Ghi tong_hop.json."""
    tm = os.path.join(_thu_muc(goc), 'coin')
    ds = {}
    for f in sorted(os.listdir(tm)) if os.path.isdir(tm) else []:
        d = _doc(os.path.join(tm, f)) if f.endswith('.json') else None
        if d and d.get('khung'):
            ds[d['coin']] = d
    ps = [x['p'] for d in ds.values() for k in d['khung'].values() for nk in ('N1', 'Ne') if nk in k
          for x in k[nk]['cs'].values() if x.get('n', 0) >= MAU_TOI_THIEU]
    ng = nguong_bh(ps) if ps else 0.0
    bang, nhom_gd, dem, gd_co, coin_tt = {}, {}, {k: 0 for k in NHAN}, set(), []
    for coin, d in ds.items():
        co = 0
        for key, k in d['khung'].items():
            for nk in ('N1', 'Ne'):
                if nk not in k:
                    continue
                for ma, x in k[nk]['cs'].items():
                    nh = nhan(x, ng)
                    dem[nh] += 1
                    co += nh == 'co_gia_tri'
                    if nh == 'it_mau':
                        continue
                    o = bang.setdefault(key, {}).setdefault(nk, {}).setdefault(ma, dict(so_coin=0, co_gia_tri=0, nguoc=0, _hon=[], _dung=[]))
                    o['so_coin'] += 1
                    o['co_gia_tri'] += nh == 'co_gia_tri'
                    o['nguoc'] += nh == 'nguoc'
                    o['_hon'].append(x['hon'])
                    o['_dung'].append(x['dung'])
                for nhm, gds in k[nk]['nhom'].items():
                    for g, (_, h, _z) in gds.items():
                        gd_co.add(g)
                        nhom_gd.setdefault(key, {}).setdefault(nk, {}).setdefault(nhm, {}).setdefault(g, []).append(h)
        coin_tt.append(dict(coin=coin, co_gia_tri=co, tao_luc=d.get('tao_luc')))
    for key in bang:
        for nk in bang[key]:
            for o in bang[key][nk].values():
                o['hon'], o['dung'] = round(_trung_vi(o.pop('_hon')), 4), round(_trung_vi(o.pop('_dung')), 4)
    for key in nhom_gd:
        for nk in nhom_gd[key]:
            for nhm in nhom_gd[key][nk]:
                nhom_gd[key][nk][nhm] = {g: [len(v), sum(1 for h in v if h > 0), round(_trung_vi(v), 4)] for g, v in nhom_gd[key][nk][nhm].items()}
    gd = sorted(g for g in gd_co if g.isdigit()) + [k for k, _ in CHE_DO if k in gd_co]
    th = dict(phien_ban=PHIEN_BAN, tao_luc=int(time.time() * 1000), dang_chay=dang_chay, nguong_p=ng, so_phep_thu=len(ps), dem=dem, giai_doan=gd,
              bang=bang, nhom_gd=nhom_gd, coin=sorted(coin_tt, key=lambda x: x['coin']), ghi_chu=GHI_CHU,
              tham_so=dict(mau_toi_thieu=MAU_TOI_THIEU, mau_gd=MAU_GD, fdr=FDR, btc_nguong=BTC_NGUONG))
    th['nhan_dinh'] = nhan_dinh_chung(th)
    _ghi(os.path.join(_thu_muc(goc), 'tong_hop.json'), th)
    return th


# ====================== NHAN DINH BANG CAU THUONG (thu vien chuan) ======================
def _pt(v, dau=False, so=1):
    if v is None:
        return '–'
    return (('+' if v >= 0 else '−') if dau else '') + ('%.*f' % (so, abs(v) * 100 if dau else v * 100)).replace('.', ',')


def _ten_gd(g):
    return CHE_DO_TEN.get(g) or ('năm ' + g if g.isdigit() else 'cả giai đoạn')


Z_NHOM = 2.0             # 1 coin: z trung binh cua nhom >= 2 moi goi la "hon doan mo ro"
TY_LE_COIN = 2 / 3       # chung: nhom hon nen o >= 2/3 so coin


def nhom_ro(nhom, g, chung=False):
    """Nhom nao khac doan mo RO trong giai doan g. -> (ds hon, ds nguoc), moi phan tu (ma nhom, gia tri).
    1 coin: nhom = {nhom: {g: [so chi so, hon TB, z TB]}}; chung: {nhom: {g: [so coin, so coin hon nen, trung vi]}}."""
    hon, nguoc = [], []
    for nhm, _ in NHOM:
        v = (nhom.get(nhm) or {}).get(g)
        if not v:
            continue
        if chung:
            if v[0] >= 5 and v[1] / v[0] >= TY_LE_COIN and v[2] > 0:
                hon.append((nhm, v))
            elif v[0] >= 5 and (v[0] - v[1]) / v[0] >= TY_LE_COIN and v[2] < 0:
                nguoc.append((nhm, v))
        elif v[2] >= Z_NHOM:
            hon.append((nhm, v))
        elif v[2] <= -Z_NHOM:
            nguoc.append((nhm, v))
    i = 2 if chung else 1
    return sorted(hon, key=lambda r: -r[1][i]), sorted(nguoc, key=lambda r: r[1][i])


def _cau_nhom(nhom, g, chung=False):
    hon, nguoc = nhom_ro(nhom, g, chung)
    if chung:
        mt = lambda r: '%s (%d/%d coin, trung vị %s điểm %%)' % (  # noqa: E731
            NHOM_TEN[r[0]], r[1][1] if r[1][2] > 0 else r[1][0] - r[1][1], r[1][0], _pt(r[1][2], True))
    else:
        mt = lambda r: '%s (%s điểm %%)' % (NHOM_TEN[r[0]], _pt(r[1][1], True))  # noqa: E731
    phan = []
    if hon:
        phan.append('hơn đoán mò: ' + ', '.join(mt(r) for r in hon))
    if nguoc:
        phan.append('hay NGƯỢC: ' + ', '.join(mt(r) for r in nguoc))
    return '; '.join(phan) if phan else 'không nhóm nào khác đoán mò rõ ràng'


def nhan_dinh_chung(th, tam='N1'):
    """Nhan dinh toan thi truong: moi khung, trong tung boi canh BTC nhom nao hon nen / nguoc o >= 2/3 so coin; nhom on dinh qua cac nam."""
    ra = []
    for key in KHUNG:
        nhom = ((th.get('nhom_gd') or {}).get(key) or {}).get(tam)
        if not nhom:
            continue
        cau = ['%s – %s' % (_ten_gd(g)[0].upper() + _ten_gd(g)[1:], _cau_nhom(nhom, g, True)) for g in ['tat_ca'] + [k for k, _ in CHE_DO]]
        nam = [g for g in th.get('giai_doan', []) if g.isdigit()]
        on = {}
        for nhm, gds in nhom.items():
            co = [g for g in nam if gds.get(g) and gds[g][0] >= 5]
            dat = [g for g in co if gds[g][1] / gds[g][0] >= TY_LE_COIN and gds[g][2] > 0]
            if len(co) >= 3:
                on[nhm] = (len(dat), len(co), dat)
        if on:
            nhm = max(on, key=lambda k: on[k][0] / on[k][1])
            cau.append('Ổn định nhất qua các năm – nhóm %s: hơn đoán mò ở ≥ 2/3 số coin trong %d/%d năm (%s)' % (
                NHOM_TEN[nhm], on[nhm][0], on[nhm][1], ', '.join(on[nhm][2])) if on[nhm][0] else 'Không nhóm nào hơn đoán mò ổn định qua các năm')
        ra.append(dict(khung=key, ten=KHUNG_TEN[key], cau=cau))
    return ra


def nhan_dinh_coin(d, key, tam, nguong_p, hien_tai=None):
    """Nhan dinh cho 1 coin x khung x tam: chi so dang tin, nhom theo boi canh, chi so dang bao gi. -> list cau."""
    k = ((d or {}).get('khung') or {}).get(key) or {}
    t = k.get(tam)
    if not t:
        return ['Chưa đủ dữ liệu cho khung này.']
    ten, cau = d['coin'].replace('USDT', ''), []
    xep = sorted(((ma, x, nhan(x, nguong_p)) for ma, x in t['cs'].items() if x.get('n')), key=lambda r: -r[1]['hon'])
    tot = [r for r in xep if r[2] == 'co_gia_tri']
    nguoc = [r for r in xep if r[2] == 'nguoc'][::-1]
    cau.append('Nền: trong %d mẫu, giá %s tăng %s%% số lần, giảm %s%%.' % (t['n_mau'], ten, _pt(t['nen_tang']), _pt(t['nen_giam'])))
    if tot:
        cau.append('Chỉ số CÓ GIÁ TRỊ: ' + '; '.join('%s (đúng %s%%, đoán mò %s%%, %d lần báo)' % (CS[ma]['ten'], _pt(x['dung']), _pt(x['kv']), x['n'])
                                                    for ma, x, _ in tot[:4]) + '.')
    else:
        cau.append('Không chỉ số nào hơn đoán mò một cách chắc chắn ở khung này.')
    if nguoc:
        cau.append('Chỉ số hay NGƯỢC (báo tăng thì sau đó giá hay giảm, và ngược lại): ' + '; '.join(
            '%s (đúng %s%%, đoán mò %s%%)' % (CS[ma]['ten'], _pt(x['dung']), _pt(x['kv'])) for ma, x, _ in nguoc[:3]) +
            ('; và %d chỉ số khác' % (len(nguoc) - 3) if len(nguoc) > 3 else '') + '.')
    cau.append('Nhóm chỉ số, cả giai đoạn – %s.' % _cau_nhom(t['nhom'], 'tat_ca'))
    for g, tg in CHE_DO:
        if any(g in gds for gds in t['nhom'].values()):
            cau.append('Khi %s – %s.' % (tg, _cau_nhom(t['nhom'], g)))
    ht = ((hien_tai or {}).get(key) or {}).get('cs')
    if ht and (tot or nguoc):
        dang = [(ma, x, ht[ma], nh) for ma, x, nh in tot + nguoc if ht.get(ma)]
        if dang:
            cau.append('Lúc này: ' + '; '.join('%s đang báo %s (quá khứ: sau khi báo %s, giá %s %s%% số lần%s)' % (
                CS[ma]['ten'], 'TĂNG' if s > 0 else 'GIẢM', 'tăng' if s > 0 else 'giảm', 'tăng' if s > 0 else 'giảm',
                _pt(x['dt'] if s > 0 else x['dg']), ' – chỉ số hay NGƯỢC' if nh == 'nguoc' else '') for ma, x, s, nh in dang[:4]) + '.')
        else:
            cau.append('Lúc này: các chỉ số có giá trị / hay ngược đều không phát tín hiệu.')
    return cau


def van_ban(goc=None, coin=None, key='1d', tam='N1'):
    """Tin ngan cho bot Telegram. coin=None -> nhan dinh chung toan thi truong."""
    th = doc_tong_hop(goc)
    if not th:
        return 'Chưa có kết quả đo chỉ số. Mở trang "Chỉ số & xác suất đúng" bấm "Đo lại" (chạy nền).'
    MT = 'Số liệu tham khảo, không phải khuyến nghị đầu tư.'
    do = time.strftime('%d/%m', time.localtime((th.get('tao_luc') or time.time() * 1000) / 1000))
    cuoi = ['Đo trên quá khứ; hơn nền vài điểm % chưa chắc đủ bù phí, chỉ số có giá trị vẫn có thể thôi hiệu quả.', 'Số liệu đo %s · %s' % (do, MT)]
    if not coin:                                         # B4 (19/12/2026) mau chung
        dm = th['dem']
        tong = sum(dm[k] for k in ('co_gia_tri', 'nguoc', 'chua_du', 'khong')) or 1
        dong, ro = [], []
        for k in KHUNG:                                  # gon cho dien thoai: moi khung 1 dong, chi "ca giai doan"
            nhom = ((th.get('nhom_gd') or {}).get(k) or {}).get(tam)
            if not nhom:
                continue
            hon, nguoc = nhom_ro(nhom, 'tat_ca', True)
            ro += [NHOM_TEN[n] for n, _ in hon if NHOM_TEN[n] not in ro]
            phan = (['hơn đoán mò – ' + ', '.join('%s (%d/%d coin, %s)' % (NHOM_TEN[n], v[1], v[0], _pt(v[2], True)) for n, v in hon)] if hon else []) + \
                   (['hay ngược – ' + ', '.join(NHOM_TEN[n] for n, _ in nguoc)] if nguoc else [])
            dong.append('   • KHUNG %s: %s' % (KHUNG_TEN[k].upper(), '; '.join(phan) if phan else 'không nhóm nào khác đoán mò rõ ràng'))
        ra = ['CHỈ SỐ NÀO ĐOÁN ĐÚNG XU HƯỚNG – %d coin – đo %s' % (len(th['coin']), do),
              'KẾT LUẬN: %d/%d phép đo có giá trị (%d%%), %d hay ngược; %s.' % (
                  dm['co_gia_tri'], tong, round(dm['co_gia_tri'] * 100 / tong), dm['nguoc'],
                  ('nhóm hơn đoán mò nhiều khung: ' + ', '.join(ro)) if ro else 'không nhóm nào hơn đoán mò rõ ràng'),
              '', '1) THEO KHUNG (tầm 1 nến tới; ngoặc = số coin hơn đoán mò, điểm % hơn – trung vị)'] + dong + \
             ['', '2) SỐ PHÉP ĐO', '   • Có giá trị %d · ngược %d · chưa đủ bằng chứng %d · không hơn may rủi %d' % (
                 dm['co_gia_tri'], dm['nguoc'], dm['chua_du'], dm['khong'])]
        return '\n'.join(ra + ['', 'Chi tiết 1 coin: /chiso btc hoặc /chiso eth 4h'] + cuoi)
    d = doc_coin(goc, coin)
    if not d:
        return 'Chưa có kết quả đo chỉ số cho %s.' % coin.replace('USDT', '')
    if key not in KHUNG:
        return 'Không có khung "%s". Các khung: %s.' % (key, ', '.join(KHUNG))
    ht = ((doc_hien_tai(goc) or {}).get('coin') or {}).get(coin)
    cau = nhan_dinh_coin(d, key, tam, th['nguong_p'], ht)
    kl = next((c for c in cau if c.startswith(('Không chỉ số nào hơn', 'Chỉ số CÓ GIÁ TRỊ', 'Có giá trị'))), cau[1] if len(cau) > 1 else cau[0])
    nen = [c for c in cau if c.startswith('Nền')]
    luc = [c for c in cau if c.startswith('Lúc này')]
    con = [c for c in cau if c not in nen + luc + [kl]]
    ra = ['%s – CHỈ SỐ & XÁC SUẤT ĐÚNG – khung %s – đo %s' % (coin.replace('USDT', ''), KHUNG_TEN[key], do), 'KẾT LUẬN: ' + kl.rstrip('.') + '.']
    n = 0
    for ten, ds in (('CHỈ SỐ VÀ NHÓM (tầm 1 nến tới)', nen + con), ('LÚC NÀY', luc)):
        if ds:
            n += 1
            ra += ['', '%d) %s' % (n, ten)] + ['   • ' + c for c in ds]
    return '\n'.join(ra + ['', 'Khung khác: /chiso %s %s' % (coin.replace('USDT', '').lower(), '4h' if key != '4h' else '1h')] + cuoi)


# ====================== CHAY ======================
def _db(db_path):
    import lavita_xu_huong as XH
    return XH._db_chi_doc(db_path)


def _funding(db, coin):
    try:
        f = db.load_series(coin + ':funding')
        return f if len(f) > 120 else None
    except Exception:
        return None


def chay(coins, goc=None, db_path=None, in_ra=print):
    goc = goc or GOC
    db = _db(db_path or os.path.join(goc, 'data', 'btc.sqlite'))
    kl_btc = db.load_klines('BTCUSDT', '1h')
    kl_btc = kl_btc if len(kl_btc) > 24 * 120 else None
    for i, s in enumerate(coins, 1):
        t0 = time.time()
        kl = db.load_klines(s, '1h')
        if len(kl) < 24 * 200:
            in_ra('%d/%d %s: thiếu dữ liệu, bỏ qua' % (i, len(coins), s))
            continue
        d = cham_coin(kl, s, kl_btc, _funding(db, s))
        _ghi(os.path.join(_thu_muc(goc), 'coin', s + '.json'), d)
        in_ra('%d/%d %s: %d nến 1h, %d khung (%.0f giây)' % (i, len(coins), s, len(kl), len(d['khung']), time.time() - t0))
        if i % 5 == 0 and i < len(coins):
            tong_hop(goc, dang_chay='%d/%d' % (i, len(coins)))
    th = tong_hop(goc)
    chay_hien_tai([c['coin'] for c in th['coin']], goc, db_path)
    return th


def chay_hien_tai(coins, goc=None, db_path=None, log=None):
    goc = goc or GOC
    db = _db(db_path or os.path.join(goc, 'data', 'btc.sqlite'))
    kq = {}
    for s in coins:
        try:
            kl = db.load_klines(s, '1h')
            if len(kl) >= 24 * 60:
                kq[s] = hien_tai_coin(kl, _funding(db, s))
        except Exception as e:                       # 1 coin loi khong lam hong ca bang
            if log:
                log('%s: lỗi %s' % (s, e))
    obj = dict(tao_luc=int(time.time() * 1000), coin=kq)
    _ghi(os.path.join(_thu_muc(goc), 'hien_tai.json'), obj)
    return obj


def moi_gio(goc=None, db_path=None, log=None):
    """Goi tu lich moi gio: chi so dang bao gi (chi coin da co ket qua do). Khong bao gio nem loi."""
    try:
        th = doc_tong_hop(goc)
        if th and th.get('coin'):
            chay_hien_tai([c['coin'] for c in th['coin']], goc, db_path, log)
    except Exception as e:
        if log:
            log('Chi so hien tai loi: %s' % e)


def _ds_top(goc):
    try:
        with open(os.path.join(goc, 'data', 'universe.json'), encoding='utf-8') as f:
            uni = [c['symbol'] for c in json.load(f).get('coins', [])]
    except (OSError, ValueError):
        uni = []
    return ['BTCUSDT'] + [s for s in uni if s != 'BTCUSDT']


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description='Xac suat dung cua cac chi so xu huong')
    ap.add_argument('--coin', help='danh sach coin, cach nhau dau phay (mac dinh: top 50)')
    ap.add_argument('--hien-tai', action='store_true', help='chi tinh chi so dang bao gi')
    ap.add_argument('--goc', default=GOC)
    ap.add_argument('--db')
    a = ap.parse_args(argv)
    coins = [s.strip().upper() for s in a.coin.split(',')] if a.coin else _ds_top(a.goc)
    if a.hien_tai:
        print('Hien tai: %d coin' % len(chay_hien_tai(coins, a.goc, a.db, print)['coin']))
        return 0
    th = chay(coins, a.goc, a.db)
    print('Xong: %d coin · nguong p = %.2g · %s' % (len(th['coin']), th['nguong_p'], th['dem']))
    for x in th['nhan_dinh']:
        print('KHUNG', x['ten'])
        for c in x['cau']:
            print('  -', c)
    return 0


if __name__ == '__main__':
    sys.exit(main())
