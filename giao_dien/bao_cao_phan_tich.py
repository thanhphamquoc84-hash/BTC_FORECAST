# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - BAO CAO PHAN TICH BTCUSDT VINH CUU (da khung, Open Interest, thanh khoan) -> PDF theo mau chung.

Quy trinh (29/12/2026, dua tu ban lam tay vao phan mem):
  1. lay_du_lieu(): API cong khai Binance Futures (+ so lenh spot), khong can key.
  2. phan_tich():   tinh xu huong 4 khung, dong luong, OI / funding, long-short, thanh khoan, gom moc gia, kich ban
                     -> chu viet tu dong theo quy tac (mo ta, khong khuyen nghi).
  3. goi_ai() (tuy chon): Google Gemini doc cung bo so lieu, viet doc lap; phan mem ra tung con so cua Gemini
                     voi so lieu goc va ghi lai so khong khop.
  4. tao_pdf():     matplotlib (.venv) -> reports\phan_tich\bao_cao_phan_tich_btc_YYMMDD_HHMM.pdf

Chay: .venv\Scripts\python.exe giao_dien\bao_cao_phan_tich.py [duong_dan.pdf] [--ai]
Trang 'Bao cao' goi file nay qua tien trinh con (server _python khong co matplotlib).
"""
import json, os, re, sys, time, urllib.request

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if GOC not in sys.path:
    sys.path.insert(0, GOC)

F = 'https://fapi.binance.com'
SPOT = 'https://api.binance.com'
SYM = 'BTCUSDT'
THU_MUC = os.path.join(GOC, 'reports', 'phan_tich')
KHUNG = (('1d', 'Ngày'), ('4h', '4 giờ'), ('1h', '1 giờ'), ('15m', '15 phút'))
TEN_KHUNG = dict(KHUNG)


# ------------------------------------------------------------------ tien ich
def _get(url):
    loi = None
    for _ in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'BTC_FORECAST/1.0'})
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception as e:      # noqa: BLE001 - thu lai 3 lan
            loi = e
            time.sleep(1.5)
    raise RuntimeError('Không lấy được số liệu Binance (%s): %s' % (url.split('?')[0], loi))


def g(v):
    """48662.3 -> '48.662' (dau cham hang nghin kieu Viet)."""
    return '{:,.0f}'.format(v).replace(',', '.')


def pt(v, so=1):
    """phan tram (da nhan 100) -> '+1,2%'."""
    return ('%+.*f%%' % (so, v)).replace('.', ',').replace('-', '−')


def so(v, n=2):
    return ('%.*f' % (n, v)).replace('.', ',')


def gio(ms, kieu='%H:%M %d/%m'):
    return time.strftime(kieu, time.localtime(ms / 1000))


def sma(a, n):
    return [None if i + 1 < n else sum(a[i + 1 - n:i + 1]) / n for i in range(len(a))]


def rma(a, n):
    out, s = [None] * len(a), None
    for i in range(len(a)):
        if i + 1 < n:
            continue
        s = sum(a[:n]) / n if s is None else (s * (n - 1) + a[i]) / n
        out[i] = s
    return out


def rsi(c, n=6):
    up = [max(c[i] - c[i - 1], 0) for i in range(1, len(c))]
    dn = [max(c[i - 1] - c[i], 0) for i in range(1, len(c))]
    au, ad = rma(up, n), rma(dn, n)
    r = [None]
    for u, d in zip(au, ad):
        r.append(None if u is None else (100.0 if d == 0 else 100 - 100 / (1 + u / d)))
    return r


def supertrend(h, l, c, n=10, k=3):
    """SuperTrend(10,3), ATR kieu RMA - da doi chieu khop app Binance (29/12/2026)."""
    tr = [h[0] - l[0]] + [max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])) for i in range(1, len(c))]
    atr = rma(tr, n)
    st, huong = [None] * len(c), [None] * len(c)
    fu = fl = None
    d = 1
    for i in range(len(c)):
        if atr[i] is None:
            continue
        m = (h[i] + l[i]) / 2
        bu, bl = m + k * atr[i], m - k * atr[i]
        if fu is None:
            fu, fl = bu, bl
        else:
            fu = bu if (bu < fu or c[i - 1] > fu) else fu
            fl = bl if (bl > fl or c[i - 1] < fl) else fl
            if d == 1 and c[i] < fl:
                d = -1
            elif d == -1 and c[i] > fu:
                d = 1
        st[i], huong[i] = (fl if d == 1 else fu), d
    return st, huong, atr


# ------------------------------------------------------------------ 1. lay so lieu
def _khung(get, iv, lim):
    k = get('%s/fapi/v1/klines?symbol=%s&interval=%s&limit=%d' % (F, SYM, iv, lim))
    t = [x[0] for x in k]
    o, h, l, c, v = ([float(x[j]) for x in k] for j in (1, 2, 3, 4, 5))
    tb = [float(x[9]) for x in k]
    st, hg, atr = supertrend(h, l, c)
    r6, r14 = rsi(c, 6), rsi(c, 14)
    ma = {n: sma(c, n) for n in (7, 25, 60, 99)}
    i = len(c) - 1
    doi = None
    for j in range(i, 0, -1):
        if hg[j] is not None and hg[j - 1] is not None and hg[j] != hg[j - 1]:
            doi = dict(luc=t[j], gia=c[j], sang='tang' if hg[j] == 1 else 'giam', so_nen_truoc=i - j)
            break
    w = min(120, len(c))
    hi = max(range(i - w + 1, i + 1), key=lambda j: h[j])
    lo = min(range(i - w + 1, i + 1), key=lambda j: l[j])
    dinh, day = [], []
    for j in range(max(2, i - 80), i - 1):          # fractal 5 nen, bo 2 nen cuoi (chua xac nhan)
        if h[j] == max(h[j - 2:j + 3]):
            dinh.append((t[j], h[j]))
        if l[j] == min(l[j - 2:j + 3]):
            day.append((t[j], l[j]))
    vm5, vm10 = sma(v, 5), sma(v, 10)
    return dict(
        khung=iv, luc_nen_cuoi=t[i], dong=c[i], mo=o[i], cao=h[i], thap=l[i],
        supertrend=st[i], st_huong='tang' if hg[i] == 1 else 'giam', st_doi_chieu_gan_nhat=doi,
        ma7=ma[7][i], ma25=ma[25][i], ma60=ma[60][i], ma99=ma[99][i],
        rsi6=r6[i], rsi6_truoc=[round(x, 1) for x in r6[-6:-1] if x is not None], rsi14=r14[i],
        atr10=atr[i], atr_pct=atr[i] / c[i] * 100,
        vol=v[i], vol_ma5=vm5[i], vol_ma10=vm10[i], vol_tb20=sum(v[-21:-1]) / 20,
        taker_buy_ratio_20=sum(tb[-20:]) / max(sum(v[-20:]), 1e-9),
        dinh_120=dict(luc=t[hi], gia=h[hi]), day_120=dict(luc=t[lo], gia=l[lo]),
        dinh_song=dinh[-5:], day_song=day[-5:],
        thay_doi_pct={str(n): (c[i] / c[i - n] - 1) * 100 for n in (1, 6, 24) if i - n >= 0},
    ), dict(t=t, o=o, h=h, l=l, c=c, v=v)


def ho_so_khoi_luong(h, l, v, so_o=40):
    """Volume profile: POC, vung gia tri 70%, nut khoi luong day (>1,4 TB) / mong (<0,5 TB)."""
    lo, hi = min(l), max(h)
    b = (hi - lo) / so_o or 1.0
    o = [0.0] * so_o
    for hh, ll, vv in zip(h, l, v):
        a, z = min(int((ll - lo) / b), so_o - 1), min(int((hh - lo) / b), so_o - 1)
        for j in range(a, z + 1):
            o[j] += vv / (z - a + 1)
    poc = max(range(so_o), key=lambda j: o[j])
    tong, ds = sum(o), {poc}
    while sum(o[j] for j in ds) < 0.7 * tong:
        cand = [j for j in (min(ds) - 1, max(ds) + 1) if 0 <= j < so_o]
        if not cand:
            break
        ds.add(max(cand, key=lambda j: o[j]))
    tb = tong / so_o
    return dict(tu=lo, den=hi, buoc=b, poc=lo + (poc + .5) * b, vah=lo + (max(ds) + 1) * b, val=lo + min(ds) * b,
                nut_cao=[round(lo + (j + .5) * b) for j in range(so_o) if o[j] > 1.4 * tb],
                nut_thap=[round(lo + (j + .5) * b) for j in range(so_o) if o[j] < 0.5 * tb],
                o=[(round(lo + (j + .5) * b), round(o[j])) for j in range(so_o)])


def so_lenh(d, gia, ten):
    bids = [(float(p), float(q)) for p, q in d['bids']]
    asks = [(float(p), float(q)) for p, q in d['asks']]
    kq = dict(nguon=ten, gia_mua_tot=bids[0][0], gia_ban_tot=asks[0][0], tang={},
              pham_vi_pct=round(min(gia / bids[-1][0] - 1, asks[-1][0] / gia - 1) * 100, 2))
    for p in (0.25, 0.5, 1.0, 2.0):
        b = sum(q for x, q in bids if x >= gia * (1 - p / 100))
        a = sum(q for x, q in asks if x <= gia * (1 + p / 100))
        kq['tang'][str(p)] = dict(mua_btc=round(b, 1), ban_btc=round(a, 1), mua_usd=round(b * gia), ban_usd=round(a * gia),
                                  lech=round((b - a) / (b + a), 3) if b + a else None)

    def gom(ds):
        gg = {}
        for x, q in ds:
            if abs(x / gia - 1) <= 0.03:
                k = int(x // 50) * 50
                gg[k] = gg.get(k, 0) + q
        top = sorted(gg.items(), key=lambda z: -z[1])[:6]
        lon = top[0][1] if top else 0
        return [dict(gia=k, btc=round(v, 1)) for k, v in top if v >= lon * 0.15]
    kq['tuong_mua'], kq['tuong_ban'] = gom(bids), gom(asks)

    def truot(ds, usd):
        """Lenh thi truong usd USD an het so lenh -> % truot gia so voi gia tot nhat (None = so lenh API khong du sau)."""
        con, tien, kl = usd, 0.0, 0.0
        for x, q in ds:
            lay = min(q, con / x)
            tien += lay * x
            kl += lay
            con -= lay * x
            if con <= 1e-6:
                return abs(tien / kl / ds[0][0] - 1) * 100
        return None
    kq['truot'] = {str(m): dict(mua=truot(asks, m * 1e6), ban=truot(bids, m * 1e6)) for m in (1, 5, 10, 25)}
    return kq


def thanh_khoan_them(db=None):
    """So lieu phan mem tu thu (data/btc.sqlite): ban do thanh ly UOC LUONG (btcf/liqmap - mo hinh, khong phai so that),
    quyen chon Deribit (max pain, put/call), DVOL, dong tien ETF. Thieu thi bo qua."""
    import sqlite3
    db = db or os.path.join(GOC, 'data', 'btc.sqlite')
    if not os.path.isfile(db):
        return {}
    c = sqlite3.connect(db)
    kq = {}
    try:
        for ten in ('liq_dn_peak_px', 'liq_up_peak_px', 'liq_imb_5', 'major_maxpain', 'major_pcr', 'major_oi', 'major_expiry_ts',
                    'pcr_all', 'dvol', 'etf_flow'):
            r = c.execute('SELECT ts, value FROM series WHERE name=? ORDER BY ts DESC LIMIT 1', (SYM + ':' + ten,)).fetchone()
            if r and r[1] is not None and r[0] > time.time() * 1000 - 3 * 86400000:
                kq[ten] = r[1]
                kq[ten + '_luc'] = r[0]
    finally:
        c.close()
    return kq


def lay_du_lieu(get=_get):
    out = dict(luc_lay=int(time.time() * 1000), ma=SYM, nguon='Binance USDⓈ-M Futures API công khai', khung={}, _ve={})
    for iv, lim in (('15m', 500), ('1h', 720), ('4h', 500), ('1d', 500)):
        out['khung'][iv], out['_ve'][iv] = _khung(get, iv, lim)
    pi = get('%s/fapi/v1/premiumIndex?symbol=%s' % (F, SYM))
    gia = float(pi['markPrice'])
    tk = get('%s/fapi/v1/ticker/24hr?symbol=%s' % (F, SYM))
    out['ticker_24h'] = {k: tk.get(k) for k in ('lastPrice', 'priceChangePercent', 'highPrice', 'lowPrice', 'volume', 'quoteVolume')}
    out['mark_index'] = dict(mark=gia, index=float(pi['indexPrice']), basis_pct=(gia / float(pi['indexPrice']) - 1) * 100,
                             funding_hien_tai=float(pi['lastFundingRate']))
    fr = get('%s/fapi/v1/fundingRate?symbol=%s&limit=30' % (F, SYM))
    out['funding_30_ky'] = [(x['fundingTime'], float(x['fundingRate'])) for x in fr]
    oi = get('%s/fapi/v1/openInterest?symbol=%s' % (F, SYM))
    out['oi_hien_tai_btc'] = float(oi['openInterest'])
    out['oi_hien_tai_usd'] = out['oi_hien_tai_btc'] * gia
    out['oi_lich_su'] = {}
    for p, lim in (('1h', 72), ('4h', 42), ('1d', 30)):
        h = get('%s/futures/data/openInterestHist?symbol=%s&period=%s&limit=%d' % (F, SYM, p, lim))
        out['oi_lich_su'][p] = [(x['timestamp'], float(x['sumOpenInterest']), float(x['sumOpenInterestValue'])) for x in h]
    out['ty_le'] = {}
    for p in ('1h', '4h'):
        def tl(path):
            return get('%s/futures/data/%s?symbol=%s&period=%s&limit=30' % (F, path, SYM, p))
        out['ty_le'][p] = dict(
            dam_dong=[(x['timestamp'], float(x['longShortRatio']), float(x['longAccount'])) for x in tl('globalLongShortAccountRatio')],
            top_tai_khoan=[(x['timestamp'], float(x['longShortRatio'])) for x in tl('topLongShortAccountRatio')],
            top_vi_the=[(x['timestamp'], float(x['longShortRatio'])) for x in tl('topLongShortPositionRatio')],
            taker=[(x['timestamp'], float(x['buySellRatio'])) for x in tl('takerlongshortRatio')],
        )
    out['so_lenh_futures'] = so_lenh(get('%s/fapi/v1/depth?symbol=%s&limit=1000' % (F, SYM)), gia, 'futures')
    try:
        out['so_lenh_spot'] = so_lenh(get('%s/api/v3/depth?symbol=%s&limit=5000' % (SPOT, SYM)), gia, 'spot')
    except Exception as e:      # noqa: BLE001 - spot chi la bo sung
        out['so_lenh_spot'] = dict(loi=str(e))
    try:
        st = get('%s/api/v3/ticker/24hr?symbol=%s' % (SPOT, SYM))
        out['spot_24h_usd'] = float(st['quoteVolume'])
    except Exception:      # noqa: BLE001
        out['spot_24h_usd'] = None
    out['thanh_khoan_them'] = thanh_khoan_them()
    v1, v15 = out['_ve']['1h'], out['_ve']['15m']
    out['vp_30_ngay'] = ho_so_khoi_luong(v1['h'][-720:], v1['l'][-720:], v1['v'][-720:])
    out['vp_3_ngay'] = ho_so_khoi_luong(v15['h'][-288:], v15['l'][-288:], v15['v'][-288:], 30)
    return out


# ------------------------------------------------------------------ 2. phan tich (quy tac, mo ta)
def _xu_huong_song(ds):
    """[(t, gia)...] -> 'cao dan' / 'thap dan' / 'lan lon'."""
    gia = [x[1] for x in ds[-3:]]
    if len(gia) < 3:
        return 'chưa đủ sóng'
    if gia[0] < gia[1] < gia[2]:
        return 'cao dần'
    if gia[0] > gia[1] > gia[2]:
        return 'thấp dần'
    return 'lẫn lộn'


def moc_gia(dl):
    """Gom moi nguon moc gia -> cum (lech <= 0,25%), sap theo gia. -> (ho_tro gan -> xa, khang_cu gan -> xa)."""
    K, gia = dl['khung'], dl['mark_index']['mark']
    c = []

    def them(v, ten):
        if v and abs(v / gia - 1) <= 0.09:
            c.append((float(v), ten))
    for iv, ten in KHUNG:
        k = K[iv]
        them(k['supertrend'], 'SuperTrend %s' % ten)
        if iv != '15m':
            for n in (25, 60, 99):
                them(k['ma%d' % n], 'MA%d %s' % (n, ten))
        if iv in ('1d', '4h', '1h'):
            for t, v in k['dinh_song'][-3:]:
                them(v, 'Đỉnh sóng %s %s' % (ten, gio(t, '%d/%m')))
            for t, v in k['day_song'][-3:]:
                them(v, 'Đáy sóng %s %s' % (ten, gio(t, '%d/%m')))
    for ma, ten in (('vp_30_ngay', '30 ngày'), ('vp_3_ngay', '3 ngày')):
        vp = dl[ma]
        them(vp['poc'], 'POC %s' % ten)
        them(vp['val'], 'VAL %s' % ten)
        them(vp['vah'], 'VAH %s' % ten)
    for ma, ten in (('so_lenh_futures', 'futures'), ('so_lenh_spot', 'spot')):
        s = dl.get(ma) or {}
        for x in (s.get('tuong_mua') or [])[:2]:
            them(x['gia'] + 25, 'Tường mua %s %s BTC' % (ten, g(x['btc'])))
        for x in (s.get('tuong_ban') or [])[:2]:
            them(x['gia'] + 25, 'Tường bán %s %s BTC' % (ten, g(x['btc'])))
    m = int(gia // 1000) * 1000
    for v in (m - 1000, m, m + 1000, m + 2000):
        them(v, 'Số tròn %s' % g(v))
    c.sort()
    cum = []
    for v, ten in c:
        if cum and v <= cum[-1]['tu'] * 1.0025:
            cum[-1]['den'] = v
            cum[-1]['nguon'].append(ten)
        else:
            cum.append(dict(tu=v, den=v, nguon=[ten]))
    for x in cum:
        x['giua'] = (x['tu'] + x['den']) / 2
        x['luc'] = len(x['nguon'])
        x['trong_so'] = sum(0.5 if n.startswith(('Tường', 'Số tròn')) else 1.0 for n in x['nguon'])
        x['ten'] = g(x['tu']) if round(x['tu']) == round(x['den']) else '%s – %s' % (g(x['tu']), g(x['den']))
    ht = sorted([x for x in cum if x['den'] < gia * 0.9995], key=lambda x: -x['giua'])
    kc = sorted([x for x in cum if x['tu'] > gia * 1.0005], key=lambda x: x['giua'])
    return ht, kc


def _moc_manh(ds, gia, bo_qua=0, nguong=2.0, cach_toi_thieu=0.1):
    """Moc then chot: dau tien (sau bo_qua) cach gia >= 0,1% va trong so >= 2 (tuong lenh / so tron tinh 0,5).
    (29/12: nguong cu 0,25% bo qua vung do day nhat 48.150-48.250 dang bi test o 48.276 -> ha xuong 0,1%.)
    Khong co thi moc dau tien cach du xa."""
    con = [x for x in ds[bo_qua:] if abs(x['giua'] / gia - 1) * 100 >= cach_toi_thieu]
    for x in con:
        if x['trong_so'] >= nguong:
            return x
    return con[0] if con else None


def phan_tich(dl):
    K, gia = dl['khung'], dl['mark_index']['mark']
    kq = dict(gia=gia)
    # --- xu huong
    trong_so = {'1d': 1.5, '4h': 1.0, '1h': 1.0, '15m': 0.5}
    diem = sum(w * (1 if K[iv]['st_huong'] == 'tang' else -1) for iv, w in trong_so.items())
    # --- OI 7 gio vs gia
    oi1 = dl['oi_lich_su']['1h']
    c1 = dl['_ve']['1h']
    gia_theo_gio = dict(zip(c1['t'], c1['c']))
    oi_7h = (oi1[-1][1] / oi1[-8][1] - 1) * 100 if len(oi1) >= 8 else 0.0
    t0 = oi1[-8][0] if len(oi1) >= 8 else c1['t'][-8]
    g0 = gia_theo_gio.get(t0 - 3600000) or gia_theo_gio.get(t0) or c1['c'][-8]
    gia_7h = (gia / g0 - 1) * 100
    if oi_7h > 0.3 and gia_7h < -0.2:
        mau_oi, d_oi = 'short_vao', -1.0
    elif oi_7h > 0.3 and gia_7h > 0.2:
        mau_oi, d_oi = 'long_vao', 1.0
    elif oi_7h < -0.3 and gia_7h > 0.2:
        mau_oi, d_oi = 'short_dong', 0.5
    elif oi_7h < -0.3 and gia_7h < -0.2:
        mau_oi, d_oi = 'long_thoat', -0.5
    else:
        mau_oi, d_oi = 'trung_tinh', 0.0
    diem += d_oi
    tk = dl['ty_le']['1h']['taker']
    taker2 = sum(x[1] for x in tk[-2:]) / 2 if len(tk) >= 2 else 1.0
    diem += -0.5 if taker2 < 0.85 else (0.5 if taker2 > 1.15 else 0)
    oi1d = dl['oi_lich_su']['1d']
    kq.update(diem=diem, nghieng='giảm' if diem <= -1.5 else ('tăng' if diem >= 1.5 else 'trung tính'),
              oi_7h=oi_7h, gia_7h=gia_7h, mau_oi=mau_oi, taker2=taker2,
              oi_30d=(oi1d[-1][1] / oi1d[0][1] - 1) * 100 if len(oi1d) > 1 else 0.0, oi_30d_tu=oi1d[0] if oi1d else None)
    fr = [x[1] * 100 for x in dl['funding_30_ky']]
    kq.update(fund_tb=sum(fr) / len(fr) if fr else 0, fund_cuoi=fr[-1] if fr else 0, fund_am=sum(1 for x in fr if x < 0),
              fund_nay=dl['mark_index']['funding_hien_tai'] * 100)
    # --- moc gia & kich ban
    ht, kc = moc_gia(dl)
    kq['ho_tro'], kq['khang_cu'] = ht, kc
    s1 = _moc_manh(ht, gia)
    s2 = _moc_manh(ht, gia, ht.index(s1) + 1) if s1 else None
    r1 = _moc_manh(kc, gia)
    r2 = _moc_manh(kc, gia, kc.index(r1) + 1) if r1 else None
    kq.update(s1=s1, s2=s2, r1=r1, r2=r2)
    kq['vung_mong'] = gop_vung([v for v in dl['vp_3_ngay']['nut_thap'] if abs(v / gia - 1) <= 0.05], dl['vp_3_ngay']['buoc'])
    kq['ket_luan'] = _ket_luan(dl, kq)
    return kq


def gop_vung(ds, buoc):
    """[47664, 47759, 47854, 50041] (buoc ~95) -> ['47.617 – 47.902', '49.994 – 50.089'] (bien = tam o +/- nua buoc)."""
    kq, cum = [], []
    for v in sorted(ds):
        if cum and v - cum[-1] > buoc * 1.5:
            kq.append(cum)
            cum = []
        cum.append(v)
    if cum:
        kq.append(cum)
    return ['%s – %s' % (g(c[0] - buoc / 2), g(c[-1] + buoc / 2)) for c in kq]


def _ten_huong(h):
    return 'tăng' if h == 'tang' else 'giảm'


def _rsi_doc(v):
    if v is None:
        return '–'
    if v <= 20:
        return 'quá bán sâu'
    if v <= 30:
        return 'quá bán'
    if v >= 80:
        return 'quá mua mạnh'
    if v >= 70:
        return 'quá mua'
    return 'trung tính'


MO_TA_OI = dict(
    short_vao='OI tăng trong khi giá giảm → vị thế mới chủ yếu phía bán (short build-up).',
    long_vao='OI tăng cùng giá → vị thế mới chủ yếu phía mua (long build-up).',
    short_dong='OI giảm khi giá tăng → phe bán đóng vị thế (short covering), lực mua mới chưa rõ.',
    long_thoat='OI giảm khi giá giảm → phe mua thoát / bị thanh lý (long liquidation).',
    trung_tinh='OI và giá chưa tạo tín hiệu rõ.',
)


def _ket_luan(dl, kq):
    from lavita.tin.lavita_mau import MAU
    K, gia = dl['khung'], kq['gia']
    d, h4, h1, m15 = K['1d'], K['4h'], K['1h'], K['15m']
    dong = []
    tren_duoi = 'trên' if gia > d['supertrend'] else 'dưới'
    dong.append(('Xu hướng ngày %s: giá %s SuperTrend ngày %s; MA60/MA99 ngày %s/%s. Đáy sóng ngày %s (%s), đỉnh sóng ngày %s (%s).'
                 % (_ten_huong(d['st_huong']).upper(), tren_duoi, g(d['supertrend']), g(d['ma60']), g(d['ma99']),
                    ' → '.join(g(v) for _, v in d['day_song'][-3:]), _xu_huong_song(d['day_song']),
                    ' → '.join(g(v) for _, v in d['dinh_song'][-3:]), _xu_huong_song(d['dinh_song'])),
                 MAU['xanh'] if d['st_huong'] == 'tang' else MAU['do']))
    dong.append('4h %s (SuperTrend %s), 1h %s (%s), 15m %s (%s). RSI6 15m = %s (%s), RSI6 1h = %s.'
                % (_ten_huong(h4['st_huong']), g(h4['supertrend']), _ten_huong(h1['st_huong']), g(h1['supertrend']),
                   _ten_huong(m15['st_huong']), g(m15['supertrend']), so(m15['rsi6'], 0), _rsi_doc(m15['rsi6']), so(h1['rsi6'], 0)))
    m = {'short_vao': MAU['do'], 'long_thoat': MAU['do'], 'long_vao': MAU['xanh'], 'short_dong': MAU['xanh']}.get(kq['mau_oi'])
    dong.append(('OI %s trong 7 giờ, giá %s. %s Taker 2 giờ gần nhất %s; funding %s/8h (TB 30 kỳ %s).'
                 % (pt(kq['oi_7h']), pt(kq['gia_7h']), MO_TA_OI[kq['mau_oi']], so(kq['taker2']),
                    pt(kq['fund_cuoi'], 4).lstrip('+'), pt(kq['fund_tb'], 4).lstrip('+')), m))
    s1, r1 = kq['s1'], kq['r1']
    if s1 and r1:
        dong.append(('Mốc then chốt: hỗ trợ %s (%s) và kháng cự %s (%s). Tổng hợp tín hiệu (điểm %s) đang nghiêng %s.'
                     % (s1['ten'], ', '.join(s1['nguon'][:3]), r1['ten'], ', '.join(r1['nguon'][:3]), so(kq['diem'], 1), kq['nghieng'].upper()),
                     MAU['nhan']))
    return dong


def kich_ban(kq):
    s1, s2, r1, r2 = kq['s1'], kq['s2'], kq['r1'], kq['r2']
    ds = []
    if s1:
        dich = ('→ %s' % s2['ten']) if s2 else ''
        ds.append(('giam', 'Giảm: nến 1h đóng dưới %s %s. Vô hiệu khi nến 1h đóng lại trên %s.'
                   % (g(s1['tu']), dich, g(r1['den']) if r1 else g(s1['den']))))
    if s1 and r1:
        ds.append(('ngang', 'Đi ngang: giá dao động trong %s – %s. Nhận biết hồi yếu: OI giảm khi giá hồi (short đóng lệnh) và taker 1h dưới 1,0.'
                   % (g(s1['tu']), g(r1['den']))))
    if r1:
        dich = ('→ %s' % r2['ten']) if r2 else ''
        ds.append(('tang', 'Tăng: nến 1h đóng trên %s %s; lành mạnh nếu OI tăng cùng giá và funding không vượt 0,01%%. Vô hiệu khi quay lại dưới %s.'
                   % (g(r1['den']), dich, g(s1['tu']) if s1 else g(r1['tu']))))
    uu = {'giảm': 'giam', 'tăng': 'tang'}.get(kq['nghieng'], 'ngang')
    ds.sort(key=lambda x: x[0] != uu)
    return ds


# ------------------------------------------------------------------ 2b. lich su: nhung lan giong the nay
DB = os.path.join(GOC, 'data', 'btc.sqlite')
GIO = 3600000


def _chuoi(c, ten):
    """Gop series luu tru (_arc, tu 2020) + series 60 ngay gan nhat -> {ts: gia tri}."""
    d = dict(c.execute("SELECT ts, value FROM series WHERE name=? ORDER BY ts", (SYM + ':' + ten + '_arc',)).fetchall())
    d.update(c.execute("SELECT ts, value FROM series WHERE name=? ORDER BY ts", (SYM + ':' + ten,)).fetchall())
    return d


def _gom_khung(t, o, h, l, c, so_gio):
    """Nen 1h -> nen so_gio (theo gio UTC). Tra ve danh sach (luc_dong_ms, o, h, l, c) chi gom nen DA DONG du."""
    nhom = {}
    for i in range(len(t)):
        k = t[i] // (so_gio * GIO)
        nhom.setdefault(k, []).append(i)
    kq = []
    for k in sorted(nhom):
        ds = nhom[k]
        if len(ds) < so_gio:
            continue
        kq.append(((k + 1) * so_gio * GIO, o[ds[0]], max(h[j] for j in ds), min(l[j] for j in ds), c[ds[-1]]))
    return kq


def _huong_theo_gio(t, khung, so_gio):
    """Huong SuperTrend cua nen so_gio da dong gan nhat tai moi nen 1h (dong luc t+1h) - khong nhin truoc."""
    if not khung:
        return [None] * len(t)
    _, hg, _ = supertrend([x[2] for x in khung], [x[3] for x in khung], [x[4] for x in khung])
    dong = [x[0] for x in khung]
    kq, j = [], -1
    for ti in t:
        while j + 1 < len(dong) and dong[j + 1] <= ti + GIO:
            j += 1
        kq.append(hg[j] if j >= 0 else None)
    return kq


def thong_ke_lich_su(dl, kq, db=DB):
    """Tim cac gio trong qua khu co trang thai giong hien tai, do gia di the nao 4h / 24h / 3 ngay / 7 ngay sau.
    Bo dieu kien (moi bo chat hon bo truoc), su kien cach nhau >= 24h (lay lan dau) de khong dem trung.
    Ket qua: so lan, % lan gia cao hon, trung vi, P25 / P75, giam sau nhat / tang cao nhat trung vi trong 72h,
    xac suat cham -2% truoc +2% trong 72h; kem muc co so (moi gio) de so sanh."""
    import sqlite3
    if not os.path.isfile(db):
        return dict(loi='Không có data/btc.sqlite')
    c = sqlite3.connect(db)
    try:
        r = c.execute("SELECT open_time, open, high, low, close FROM klines WHERE symbol=? AND interval='1h' ORDER BY open_time", (SYM,)).fetchall()
        oi, tk = _chuoi(c, 'oi'), _chuoi(c, 'taker_ratio')
        fund = dict(c.execute("SELECT ts, value FROM series WHERE name=? ORDER BY ts", (SYM + ':funding',)).fetchall())
    finally:
        c.close()
    if len(r) < 3000:
        return dict(loi='Lịch sử nến 1h quá ngắn')
    t = [x[0] for x in r]
    o, h, l, cl = ([x[j] for x in r] for j in (1, 2, 3, 4))
    hg1 = supertrend(h, l, cl)[1]
    hg4 = _huong_theo_gio(t, _gom_khung(t, o, h, l, cl, 4), 4)
    hgd = _huong_theo_gio(t, _gom_khung(t, o, h, l, cl, 24), 24)
    r6 = rsi(cl, 6)
    ts_f = sorted(fund)
    K = dl['khung']
    nay = dict(d=1 if K['1d']['st_huong'] == 'tang' else -1, h4=1 if K['4h']['st_huong'] == 'tang' else -1,
               h1=1 if K['1h']['st_huong'] == 'tang' else -1, mau_oi=kq['mau_oi'], rsi1=K['1h']['rsi6'], taker=kq['taker2'])

    def mau_oi(i):
        a, b = oi.get(t[i] + GIO), oi.get(t[i] + GIO - 7 * GIO)
        if not a or not b or i < 7:
            return None
        d_oi, d_g = (a / b - 1) * 100, (cl[i] / cl[i - 7] - 1) * 100
        if d_oi > 0.3 and d_g < -0.2:
            return 'short_vao'
        if d_oi > 0.3 and d_g > 0.2:
            return 'long_vao'
        if d_oi < -0.3 and d_g > 0.2:
            return 'short_dong'
        if d_oi < -0.3 and d_g < -0.2:
            return 'long_thoat'
        return 'trung_tinh'

    def taker2(i):
        a, b = tk.get(t[i] + GIO), tk.get(t[i])
        return (a + b) / 2 if a and b else None

    def xu(i):
        return hgd[i] == nay['d'] and hg4[i] == nay['h4'] and hg1[i] == nay['h1']
    rsi_thap = nay['rsi1'] is not None and nay['rsi1'] < 35
    rsi_cao = nay['rsi1'] is not None and nay['rsi1'] > 65
    ten_rsi = 'RSI6 1h < 35' if rsi_thap else ('RSI6 1h > 65' if rsi_cao else '')

    def rsi_khop(i):
        if r6[i] is None:
            return False
        return (r6[i] < 35) if rsi_thap else ((r6[i] > 65) if rsi_cao else True)
    ten_xu = 'Ngày %s · 4h %s · 1h %s' % tuple('tăng' if nay[k] == 1 else 'giảm' for k in ('d', 'h4', 'h1'))
    ten_oi = {'short_vao': 'OI tăng + giá giảm 7h', 'long_vao': 'OI tăng + giá tăng 7h', 'short_dong': 'OI giảm + giá tăng 7h',
              'long_thoat': 'OI giảm + giá giảm 7h', 'trung_tinh': 'OI/giá 7h đi ngang'}[nay['mau_oi']]
    ban_chu_dong = nay['taker'] < 0.9
    bo = [
        ('A', ten_xu, lambda i: xu(i)),
        ('B', ten_xu + ' · ' + ten_oi, lambda i: xu(i) and mau_oi(i) == nay['mau_oi']),
        ('C', ten_oi + (' · ' + ten_rsi if ten_rsi else ''), lambda i: mau_oi(i) == nay['mau_oi'] and rsi_khop(i)),
        ('D', ten_xu + ' · ' + ten_oi + (' · ' + ten_rsi if ten_rsi else '') + (' · taker 2h < 0,9' if ban_chu_dong else ''),
         lambda i: xu(i) and mau_oi(i) == nay['mau_oi'] and rsi_khop(i) and (not ban_chu_dong or (taker2(i) or 9) < 0.9)),
    ]
    N = len(t)
    het = N - 168          # can du 7 ngay sau

    def ket_qua(ds_i):
        if not ds_i:
            return None
        out = {}
        for ten, n in (('4h', 4), ('24h', 24), ('3 ngày', 72), ('7 ngày', 168)):
            v = sorted((cl[i + n] / cl[i] - 1) * 100 for i in ds_i)
            out[ten] = dict(tang=sum(1 for x in v if x > 0) / len(v) * 100, tv=v[len(v) // 2],
                            p25=v[len(v) // 4], p75=v[(3 * len(v)) // 4])
        xuong, len_, cham = [], [], []
        for i in ds_i:
            lo = min(l[i + 1:i + 73])
            hi = max(h[i + 1:i + 73])
            xuong.append((lo / cl[i] - 1) * 100)
            len_.append((hi / cl[i] - 1) * 100)
            kq_ = None
            for j in range(i + 1, i + 73):
                a, b = l[j] <= cl[i] * 0.98, h[j] >= cl[i] * 1.02
                if a or b:
                    kq_ = 'giam' if a and not b else ('tang' if b and not a else 'ca_hai')
                    break
            cham.append(kq_)
        xuong.sort()
        len_.sort()
        out['xuong_tv'] = xuong[len(xuong) // 2]
        out['len_tv'] = len_[len(len_) // 2]
        out['cham_giam'] = sum(1 for x in cham if x == 'giam') / len(cham) * 100
        out['cham_tang'] = sum(1 for x in cham if x == 'tang') / len(cham) * 100
        out['n'] = len(ds_i)
        return out
    bat_dau_oi = min(oi) if oi else 0
    kq_bo = []
    for ma, ten, dk in bo:
        can_oi = ma != 'A'
        ds_i, cuoi = [], -10 ** 9
        for i in range(120, het):
            if can_oi and t[i] < bat_dau_oi:
                continue
            if i - cuoi >= 24 and dk(i):
                ds_i.append(i)
                cuoi = i
        kq_bo.append(dict(ma=ma, ten=ten, kq=ket_qua(ds_i), lan_gan=[(t[i] + GIO, cl[i]) for i in ds_i[-5:]]))
    # dang dien ra bao lau (so gio lien tiep thoa bo A)
    goc = ket_qua(list(range(max(120, next((i for i in range(N) if t[i] >= bat_dau_oi), 120)), het, 24)))
    return dict(bo=kq_bo, co_so=goc, tu=t[0], den=t[-1], oi_tu=bat_dau_oi)


# ------------------------------------------------------------------ 3. AI doc lap + ra so
def tom_tat(dl):
    """Ban tom tat so lieu goc gui AI (va dung de ra so)."""
    K = dl['khung']
    d = ['Mã BTCUSDT vĩnh cửu Binance, lấy lúc %s, giá mark %s.' % (gio(dl['luc_lay']), g(dl['mark_index']['mark']))]
    for iv, ten in KHUNG:
        k = K[iv]
        doi = k['st_doi_chieu_gan_nhat']
        d.append('Khung %s: đóng %s; SuperTrend(10,3) %s hướng %s%s; MA7 %s MA25 %s MA60 %s MA99 %s; RSI6 %s (5 nến trước %s) RSI14 %s; '
                 'ATR10 %s (%s%%); khối lượng nến cuối %s, MA5 %s, MA10 %s, TB20 %s; tỷ lệ mua chủ động 20 nến %s; '
                 'đỉnh 120 nến %s (%s), đáy 120 nến %s (%s); đỉnh sóng %s; đáy sóng %s.' % (
                     ten, g(k['dong']), g(k['supertrend']), _ten_huong(k['st_huong']),
                     (' (đổi chiều lúc %s)' % gio(doi['luc'])) if doi else '',
                     g(k['ma7']), g(k['ma25']), g(k['ma60']), g(k['ma99']), so(k['rsi6'], 1), k['rsi6_truoc'], so(k['rsi14'], 1),
                     g(k['atr10']), so(k['atr_pct']), g(k['vol']), g(k['vol_ma5']), g(k['vol_ma10']), g(k['vol_tb20']),
                     so(k['taker_buy_ratio_20'], 3), g(k['dinh_120']['gia']), gio(k['dinh_120']['luc']), g(k['day_120']['gia']),
                     gio(k['day_120']['luc']), ', '.join('%s (%s)' % (g(v), gio(t)) for t, v in k['dinh_song']),
                     ', '.join('%s (%s)' % (g(v), gio(t)) for t, v in k['day_song'])))
    mi = dl['mark_index']
    d.append('Index %s, basis %s%%, funding hiện tại %s%%, 10 kỳ funding gần nhất: %s.' % (
        g(mi['index']), so(mi['basis_pct'], 3), so(mi['funding_hien_tai'] * 100, 4),
        ', '.join('%s %s%%' % (gio(t), so(v * 100, 4)) for t, v in dl['funding_30_ky'][-10:])))
    d.append('OI hiện tại %s BTC (%s tỷ USD).' % (g(dl['oi_hien_tai_btc']), so(dl['oi_hien_tai_usd'] / 1e9)))
    for p, h in dl['oi_lich_su'].items():
        d.append('OI %s (BTC): %s.' % (p, ', '.join('%s %s' % (gio(t), g(b)) for t, b, _ in h[-10:])))
    for p, x in dl['ty_le'].items():
        d.append('Tỷ lệ %s – long/short đám đông: %s; top tài khoản: %s; top vị thế: %s; taker mua/bán: %s.' % (
            p, ', '.join('%s %s' % (gio(z[0]), so(z[1])) for z in x['dam_dong'][-6:]),
            ', '.join('%s %s' % (gio(z[0]), so(z[1])) for z in x['top_tai_khoan'][-6:]),
            ', '.join('%s %s' % (gio(z[0]), so(z[1])) for z in x['top_vi_the'][-6:]),
            ', '.join('%s %s' % (gio(z[0]), so(z[1])) for z in x['taker'][-8:])))
    for ma, ten in (('so_lenh_futures', 'futures'), ('so_lenh_spot', 'spot')):
        s = dl.get(ma) or {}
        if s.get('loi'):
            continue
        d.append('Sổ lệnh %s (phạm vi ±%s%%): %s; tường mua %s; tường bán %s.' % (
            ten, so(s['pham_vi_pct']),
            '; '.join('±%s%%: mua %s BTC, bán %s BTC' % (p, g(z['mua_btc']), g(z['ban_btc'])) for p, z in s['tang'].items()
                      if float(p) <= s['pham_vi_pct'] + 0.05),
            ', '.join('%s (%s BTC)' % (g(x['gia']), g(x['btc'])) for x in s['tuong_mua']),
            ', '.join('%s (%s BTC)' % (g(x['gia']), g(x['btc'])) for x in s['tuong_ban'])))
    for ma, ten in (('so_lenh_futures', 'futures'), ('so_lenh_spot', 'spot')):
        s = dl.get(ma) or {}
        if s.get('truot'):
            d.append('Trượt giá lệnh thị trường %s (%%): %s.' % (ten, '; '.join(
                '%s triệu USD mua %s / bán %s' % (m, '–' if v['mua'] is None else so(v['mua'], 3), '–' if v['ban'] is None else so(v['ban'], 3))
                for m, v in s['truot'].items())))
    d.append('Khối lượng 24h: futures %s tỷ USD; spot %s tỷ USD.' % (
        so(float(dl['ticker_24h']['quoteVolume']) / 1e9), so(dl['spot_24h_usd'] / 1e9) if dl.get('spot_24h_usd') else '–'))
    x = dl.get('thanh_khoan_them') or {}
    if x.get('liq_dn_peak_px'):
        d.append('Bản đồ thanh lý ƯỚC LƯỢNG (mô hình, không phải số thật): cụm thanh lý long lớn nhất phía dưới %s, cụm thanh lý short lớn nhất phía trên %s, '
                 'lệch ±5%% %s (dương = phía trên nhiều hơn).' % (g(x['liq_dn_peak_px']), g(x['liq_up_peak_px']), so(x.get('liq_imb_5', 0))))
    if x.get('major_maxpain'):
        d.append('Quyền chọn Deribit kỳ đáo hạn lớn %s: max pain %s, put/call %s; put/call toàn thị trường %s; DVOL %s.' % (
            gio(x['major_expiry_ts'], '%d/%m/%Y'), g(x['major_maxpain']), so(x['major_pcr']), so(x.get('pcr_all', 0)), so(x.get('dvol', 0), 1)))
    if x.get('etf_flow') is not None:
        d.append('Dòng tiền ETF BTC giao ngay, phiên Mỹ gần nhất đủ số (%s): %s triệu USD.' % (gio(x['etf_flow_luc'] - 86400000, '%d/%m'), so(x['etf_flow'], 1)))
    for ma, ten in (('vp_30_ngay', '30 ngày nến 1h'), ('vp_3_ngay', '3 ngày nến 15m')):
        v = dl[ma]
        d.append('Hồ sơ khối lượng %s: POC %s, VAL %s, VAH %s, nút dày %s, vùng mỏng %s.' % (
            ten, g(v['poc']), g(v['val']), g(v['vah']), ', '.join(g(x) for x in v['nut_cao']), ', '.join(g(x) for x in v['nut_thap'])))
    return '\n'.join(d)


def doc_lich_su(ls):
    """1 cau doc ket qua: bo chat nhat co >= 30 lan, so voi co so (sai so ~ 2*sqrt(p(1-p)/n))."""
    import math
    co_so = ls['co_so']
    chon = [b for b in ls['bo'] if b['kq'] and b['kq']['n'] >= 30]
    if not chon or not co_so:
        return 'Quá ít lần tương tự để thống kê.'
    b = chon[-1]
    k = b['kq']
    p, p0 = k['3 ngày']['tang'], co_so['3 ngày']['tang']
    sai = 200 * math.sqrt(0.25 / k['n'])
    if abs(p - p0) <= sai:
        ket = ('không khác mọi thời điểm một cách có ý nghĩa (chênh %s điểm %%, sai số ±%s) → các tín hiệu hiện tại KHÔNG cho lợi thế dự báo hướng; '
               'chỉ dùng để biết biên độ thường gặp' % (g(abs(p - p0)), g(sai)))
    else:
        ket = 'khác mọi thời điểm rõ (%s so với %s%%, sai số ±%s) → nghiêng %s' % (g(p), g(p0), g(sai), 'tăng' if p > p0 else 'giảm')
    return ('bộ %s (%d lần) – 3 ngày sau giá cao hơn %s%% số lần (cơ sở %s%%), trung vị %s; biên độ 72h thường gặp %s / %s. Kết quả %s.' % (
        b['ma'], k['n'], g(p), g(p0), pt(k['3 ngày']['tv'], 2), pt(k['xuong_tv']), pt(k['len_tv']), ket))


def tom_tat_lich_su(ls):
    if not ls or ls.get('loi'):
        return ''
    d = ['THỐNG KÊ LỊCH SỬ (nến 1h Binance từ %s; sự kiện cách nhau ≥ 24h):' % gio(ls['tu'], '%m/%Y')]
    for b in ls['bo'] + [dict(ma='Cơ sở', ten='mọi thời điểm (mỗi 24h)', kq=ls['co_so'])]:
        k = b['kq']
        if not k:
            continue
        d.append('Bộ %s (%s): %d lần; %% lần giá cao hơn và trung vị sau 24h %s%% / %s%%, 3 ngày %s%% / %s%%, 7 ngày %s%% / %s%%; '
                 'trong 72h chạm −2%% trước %s%%, chạm +2%% trước %s%%.' % (
                     b['ma'], b['ten'], k['n'], g(k['24h']['tang']), so(k['24h']['tv']), g(k['3 ngày']['tang']), so(k['3 ngày']['tv']),
                     g(k['7 ngày']['tang']), so(k['7 ngày']['tv']), g(k['cham_giam']), g(k['cham_tang'])))
    return '\n'.join(d)


MODEL_AI_UU_TIEN = 'gemini-4-carbon'     # can goi tra phi (goi mien phi han muc = 0 -> tu lui ve GEMINI_MODELS)
PROMPT_AI = ('Bạn là chuyên viên phân tích kỹ thuật thị trường phái sinh crypto. Dựa trên SỐ LIỆU bên dưới, hãy PHÂN TÍCH '
             '(không chép lại số liệu; chỉ trích con số khi cần làm căn cứ và chép đúng như số liệu gốc, không bịa số). '
             'Viết tiếng Việt, văn bản thuần (không markdown, không bảng), 400–600 chữ, đúng 5 đoạn, mỗi đoạn mở đầu bằng 1 dòng tiêu đề: '
             '"Xu hướng", "Dòng tiền phái sinh và thanh khoản", "Mốc giá quan trọng", "Kịch bản", "Ý nghĩa của thống kê lịch sử". '
             'Mỗi đoạn nêu nhận định của bạn và lý do; phần Kịch bản nêu điều kiện kích hoạt và vô hiệu bằng giá đóng nến. '
             'Chỉ mô tả, không khuyên mua/bán, không nói về vị thế của người đọc.\n\nSỐ LIỆU:\n')

_SO = re.compile(r'(?<![\d.,])(\d{1,3}(?:[.,]\d{3})+|\d{4,6})(?![\d])')


def _cac_so(text):
    kq = []
    for m in _SO.finditer(text):
        try:
            v = float(re.sub(r'[.,]', '', m.group(1)))
        except ValueError:
            continue
        if 1000 <= v <= 1e7:
            kq.append(v)
    return kq


def ra_so(text_ai, text_goc, sai_so=0.0015):
    """So cua AI (>= 1.000) khong nam trong +/-0,15% so nao cua so lieu goc -> danh sach nghi bia / chep sai."""
    goc = sorted(set(_cac_so(text_goc)))
    sai, dung = [], 0
    for v in _cac_so(text_ai):
        if any(abs(v / x - 1) <= sai_so for x in goc):
            dung += 1
        elif v not in sai:
            sai.append(v)
    return dict(khop=dung, khong_khop=sai)


def goi_ai(dl):
    sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
    import trang_nen_truc_tiep as NT
    gk, _ = NT._lay_key_ai()
    if not gk:
        return dict(loi='Máy chủ chưa có GEMINI_API_KEY (.env hoặc data/ai_config.json) – bỏ qua phần AI.')
    goc = tom_tat(dl) + '\n' + tom_tat_lich_su(dl.get('lich_su'))
    # model manh truoc; ban 'lite' hay chi chep lai so lieu -> de cuoi
    ds = [MODEL_AI_UU_TIEN, 'gemini-pro-latest'] + [m for m in NT.GEMINI_MODELS if 'lite' not in m] + [m for m in NT.GEMINI_MODELS if 'lite' in m]
    txt, nguon = NT._goi_gemini_nguon(gk, PROMPT_AI + goc, models=ds, max_token=8192, timeout=90)
    txt = re.sub(r'[*#`]+', '', txt or '').strip()
    return dict(nguon=nguon, text=txt, ra=ra_so(txt, goc))


# ------------------------------------------------------------------ 4. PDF
def tao_pdf(dl, kq, duong_dan, ai=None):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.patches, matplotlib.ticker
    from matplotlib.backends.backend_pdf import PdfPages
    from lavita.tin import lavita_bao_cao_pdf as B
    from lavita.tin.lavita_mau import MAU
    XANH, DO, NHAN, MO = MAU['xanh'], MAU['do'], MAU['nhan'], MAU['mo']
    K, gia = dl['khung'], kq['gia']
    fmt = matplotlib.ticker.FuncFormatter(lambda v, p: g(v))

    def ve_4h(ax):
        s = dl['_ve']['4h']
        o, h, l, c, t = s['o'], s['h'], s['l'], s['c'], s['t']
        st, hg, _ = supertrend(h, l, c)
        n = min(90, len(c))
        s0 = len(c) - n
        for j, i in enumerate(range(s0, len(c))):
            m = XANH if c[i] >= o[i] else DO
            ax.plot([j, j], [l[i], h[i]], color=m, lw=0.6)
            ax.add_patch(matplotlib.patches.Rectangle((j - 0.3, min(o[i], c[i])), 0.6, max(abs(c[i] - o[i]), 1), color=m))
        for p, ten, m in ((25, 'MA25', '#d63384'), (60, 'MA60', '#2da44e'), (99, 'MA99', '#8250df')):
            ds = sma(c, p)
            ax.plot(range(n), ds[s0:], color=m, lw=0.9, label=ten)
        for j, i in enumerate(range(s0, len(c))):
            if j and st[i] is not None and st[i - 1] is not None and hg[i] == hg[i - 1]:
                ax.plot([j - 1, j], [st[i - 1], st[i]], color=XANH if hg[i] == 1 else DO, lw=1.4)
        ax.plot([], [], color=XANH, lw=1.4, label='SuperTrend(10,3)')
        vp = dl['vp_30_ngay']
        ax2 = ax.twiny()
        ax2.barh([p for p, v in vp['o']], [v for p, v in vp['o']], height=vp['buoc'] * 0.9, color='#9aa4b2', alpha=0.28)
        ax2.set_xlim(max(v for p, v in vp['o']) * 4, 0)
        ax2.set_xticks([])
        lo, hi = min(l[s0:]), max(h[s0:])
        moc = []
        for x, m in ((kq['r2'], DO), (kq['r1'], DO), (kq['s1'], XANH), (kq['s2'], XANH)):
            if x and lo - 500 <= x['giua'] <= hi + 500:
                moc.append((x['giua'], x['ten'], m))
        moc.append((vp['poc'], 'POC 30 ngày %s' % g(vp['poc']), MO))
        moc.sort()
        y_tren = max(hi, moc[-1][0]) + 400
        y_duoi = min(lo, moc[0][0]) - 400
        khe = (y_tren - y_duoi) * 0.035
        nhan, truoc = [], None
        for y, ten, m in moc:
            yy = y if truoc is None else max(y, truoc + khe)
            nhan.append(yy)
            truoc = yy
        for (y, ten, m), yy in zip(moc, nhan):
            ax.axhline(y, color=m, lw=0.6, ls='--')
            ax.text(n + 0.5, yy, ten, fontsize=6, color=m, va='center')
        ax.axhline(c[-1], color='#000', lw=0.5, ls=':')
        ax.set_ylim(y_duoi, max(y_tren, nhan[-1] + khe))
        ax.set_xlim(-1, n + 14)
        tick = list(range(0, n, 15))
        ax.set_xticks(tick)
        ax.set_xticklabels([gio(t[s0 + x], '%d/%m') for x in tick], fontsize=6.5)
        ax.tick_params(axis='y', labelsize=6.5)
        ax.yaxis.set_major_formatter(fmt)
        ax.legend(fontsize=6, loc='upper left', ncol=4, frameon=False)
        ax.set_title('Nến 4h (90 nến) · SuperTrend(10,3) · MA25/60/99 · hồ sơ khối lượng 30 ngày (thanh xám) · mốc hỗ trợ / kháng cự chính',
                     fontsize=7.5, loc='left')
        ax.grid(alpha=0.2)

    def ve_oi(ax):
        s = dl['_ve']['1h']
        t, c = s['t'][-72:], s['c'][-72:]
        oi = {x[0]: x[1] for x in dl['oi_lich_su']['1h']}
        ax.plot(range(len(c)), c, color='#1f2328', lw=1.1, label='Giá đóng 1h')
        ax.yaxis.set_major_formatter(fmt)
        ax2 = ax.twinx()
        xs = [i for i, x in enumerate(t) if x in oi]
        ax2.plot(xs, [oi[t[i]] / 1000 for i in xs], color=NHAN, lw=1.1, label='OI (nghìn BTC)')
        ax2.set_ylabel('OI (nghìn BTC)', fontsize=6.5, color=NHAN)
        for a in (ax, ax2):
            a.tick_params(labelsize=6.5)
        tick = list(range(0, len(t), 12))
        ax.set_xticks(tick)
        ax.set_xticklabels([gio(t[i], '%d/%m %Hh') for i in tick], fontsize=6.5)
        ax.legend(fontsize=6, loc='upper left', frameon=False)
        ax2.legend(fontsize=6, loc='upper right', frameon=False)
        ax.set_title('Giá và Open Interest 72 giờ (nến 1h)', fontsize=7.5, loc='left')
        ax.grid(alpha=0.2)

    def hinh(T, ham, cao):
        T.can(cao + 0.4)            # sang trang truoc khi chua khoang cho tieu de hinh -> khong de len dong '(tiep)'
        T.cach(0.28)
        T.hinh(ham, cao)

    os.makedirs(os.path.dirname(os.path.abspath(duong_dan)), exist_ok=True)
    B._font()
    B.Trang.dem = 0
    with PdfPages(duong_dan, metadata={'Title': 'Báo cáo phân tích BTCUSDT vĩnh cửu', 'Author': 'BTC_FORECAST'}) as pdf:
        T = B.Trang(pdf, 'BÁO CÁO PHÂN TÍCH BTCUSDT VĨNH CỬU')
        T.chu('BÁO CÁO PHÂN TÍCH BTCUSDT VĨNH CỬU – ĐA KHUNG, OPEN INTEREST, THANH KHOẢN', co=12.5, dam=True, mau=NHAN)
        T.chu('Lập lúc %s · số liệu Binance Futures lúc %s · giá mark %s · phần mềm tự lập theo quy tắc%s'
              % (time.strftime('%H:%M %d/%m/%Y'), gio(dl['luc_lay'], '%H:%M'), g(gia),
                 ', có bản Google Gemini viết độc lập (mục 10)' if ai and ai.get('text') else ''), co=7.5, mau=MO)
        T.cach(0.06)
        kl = list(kq['ket_luan'])
        if dl.get('lich_su') and not dl['lich_su'].get('loi'):
            kl.append(('Lịch sử: ' + doc_lich_su(dl['lich_su']), MO))
        T.ket_luan(kl)
        T.ke()

        # 1) xu huong
        T.chu('1) XU HƯỚNG ĐA KHUNG', co=9.6, dam=True, mau=NHAN)
        hang, mau = [], []
        for iv, ten in KHUNG:
            k = K[iv]
            hang.append([ten, g(k['dong']), '%s %s' % (g(k['supertrend']), _ten_huong(k['st_huong'])), g(k['ma7']), g(k['ma25']),
                         g(k['ma60']), g(k['ma99']), so(k['rsi6'], 1), so(k['rsi14'], 1), '%s (%s%%)' % (g(k['atr10']), so(k['atr_pct']))])
            mau.append(XANH if k['st_huong'] == 'tang' else DO)
        T.bang(['Khung', 'Giá', 'SuperTrend', 'MA7', 'MA25', 'MA60', 'MA99', 'RSI6', 'RSI14', 'ATR10'], hang,
               [0.08, 0.09, 0.13, 0.09, 0.09, 0.09, 0.09, 0.07, 0.07, 0.2], co=7, mau_hang=mau)
        T.cach(0.05)
        for iv, ten in KHUNG:
            k = K[iv]
            doi = k['st_doi_chieu_gan_nhat']
            ma_tren = [n for n in (7, 25, 60, 99) if k['dong'] > k['ma%d' % n]]
            T.chu('• %s: SuperTrend %s%s. Đỉnh sóng %s (%s); đáy sóng %s (%s). Giá %s.' % (
                ten, _ten_huong(k['st_huong']),
                (' từ %s (%d nến)' % (gio(doi['luc']), doi['so_nen_truoc'])) if doi else '',
                ' → '.join(g(v) for _, v in k['dinh_song'][-3:]) or '–', _xu_huong_song(k['dinh_song']),
                ' → '.join(g(v) for _, v in k['day_song'][-3:]) or '–', _xu_huong_song(k['day_song']),
                ('trên ' + ', '.join('MA%d' % n for n in ma_tren)) if ma_tren else 'dưới cả 4 đường MA'), co=7.6)
        hinh(T, ve_4h, 3.1)
        T.ke()

        # 2) dong luong
        T.chu('2) ĐỘNG LƯỢNG VÀ KHỐI LƯỢNG', co=9.6, dam=True, mau=NHAN)
        T.chu('• RSI6: ' + ' · '.join('%s %s (%s)' % (ten, so(K[iv]['rsi6'], 0), _rsi_doc(K[iv]['rsi6'])) for iv, ten in KHUNG)
              + '. RSI14: ' + ' · '.join('%s %s' % (ten, so(K[iv]['rsi14'], 0)) for iv, ten in KHUNG) + '.', co=7.6)
        d = K['1d']
        T.chu('• Khối lượng ngày: MA5 %s · MA10 %s · TB20 %s BTC → %s.' % (
            g(d['vol_ma5']), g(d['vol_ma10']), g(d['vol_tb20']),
            'khối lượng đang teo dần' if d['vol_ma5'] < d['vol_ma10'] < d['vol_tb20'] else
            ('khối lượng đang tăng dần' if d['vol_ma5'] > d['vol_ma10'] > d['vol_tb20'] else 'không có xu hướng rõ')), co=7.6)
        h1 = K['1h']
        T.chu('• Nến 1h đang chạy: %s BTC, bằng %s%% TB20 (%s) – nến chưa đóng.' % (
            g(h1['vol']), g(h1['vol'] / max(h1['vol_tb20'], 1e-9) * 100), g(h1['vol_tb20'])), co=7.6)
        T.chu('• Tỷ lệ mua chủ động 20 nến: ' + ' · '.join('%s %s' % (ten, so(K[iv]['taker_buy_ratio_20'], 3)) for iv, ten in KHUNG)
              + ' (0,5 = cân bằng).', co=7.6)
        T.ke()

        # 3) OI
        T.chu('3) OPEN INTEREST VÀ FUNDING', co=9.6, dam=True, mau=NHAN)
        mi = dl['mark_index']
        m_oi = {'short_vao': DO, 'long_thoat': DO, 'long_vao': XANH, 'short_dong': XANH}.get(kq['mau_oi'])
        tu = kq['oi_30d_tu']
        for s, m in (
            ('• OI %s BTC ≈ %s tỷ USD.%s' % (g(dl['oi_hien_tai_btc']), so(dl['oi_hien_tai_usd'] / 1e9),
                                            (' Từ %s: %s → %s BTC (%s).' % (gio(tu[0], '%d/%m'), g(tu[1]), g(dl['oi_lich_su']['1d'][-1][1]), pt(kq['oi_30d']))) if tu else ''), None),
            ('• 7 giờ gần nhất: OI %s, giá %s. %s' % (pt(kq['oi_7h']), pt(kq['gia_7h']), MO_TA_OI[kq['mau_oi']]), m_oi),
            ('• Funding hiện %s%%, kỳ chốt gần nhất %s%%, trung bình 30 kỳ %s%% (mức cơ sở 0,01%%); %d kỳ âm trong 30 kỳ. %s' % (
                so(kq['fund_nay'], 4), so(kq['fund_cuoi'], 4), so(kq['fund_tb'], 4), kq['fund_am'],
                'Phe mua đang trả phí cao – long nóng.' if kq['fund_tb'] > 0.03 else
                ('Long không quá nóng.' if kq['fund_tb'] >= 0 else 'Phe bán đang trả phí – short đông.')), None),
            ('• Basis mark − index %s%%: %s' % (so(mi['basis_pct'], 3),
                                              'gần như bằng 0.' if abs(mi['basis_pct']) < 0.03 else
                                              ('futures chiết khấu – nghiêng thận trọng.' if mi['basis_pct'] < 0 else 'futures cao hơn spot – nghiêng hưng phấn.')), None),
        ):
            T.chu(s, co=7.6, mau=m)
        hinh(T, ve_oi, 2.1)
        T.ke()

        # 4) long / short
        T.chu('4) TỶ LỆ LONG/SHORT VÀ DÒNG LỆNH CHỦ ĐỘNG', co=9.6, dam=True, mau=NHAN)
        hang, mau = [], []
        for p in ('1h', '4h'):
            x = dl['ty_le'][p]
            for ma, ten in (('dam_dong', 'Đám đông – tài khoản'), ('top_tai_khoan', 'Top tài khoản'), ('top_vi_the', 'Top vị thế'), ('taker', 'Taker mua/bán')):
                ds = x[ma]
                if not ds:
                    continue
                nay, dau = ds[-1][1], ds[0][1]
                if ma == 'taker':
                    doc = 'mua chủ động áp đảo' if nay > 1.1 else ('bán chủ động áp đảo' if nay < 0.9 else 'cân bằng')
                else:
                    doc = ('nghiêng long' if nay > 1 else 'nghiêng short') + (', giảm dần' if nay < dau * 0.95 else (', tăng dần' if nay > dau * 1.05 else ''))
                hang.append(['%s (%s)' % (ten, p), so(nay), '%s (%s)' % (so(dau), gio(ds[0][0])), doc])
                mau.append(DO if 'bán chủ động' in doc else (XANH if 'mua chủ động' in doc else None))
        T.bang(['Chỉ số (Binance)', 'Hiện tại', 'Đầu kỳ', 'Đọc'], hang, [0.3, 0.12, 0.22, 0.36], co=7.1, mau_hang=mau)
        T.ke()

        # 5) thanh khoan
        T.chu('5) THANH KHOẢN – SỔ LỆNH VÀ HỒ SƠ KHỐI LƯỢNG', co=9.6, dam=True, mau=NHAN)
        hang = []
        for ma, ten in (('so_lenh_futures', 'Futures'), ('so_lenh_spot', 'Spot')):
            s = dl.get(ma) or {}
            if s.get('loi'):
                hang.append([ten, '–', 'không lấy được', '', ''])
                continue
            for p in ('0.25', '0.5', '1.0', '2.0'):
                if float(p) > s['pham_vi_pct'] + 0.05:
                    continue
                z = s['tang'][p]
                hang.append(['%s ±%s%%' % (ten, so(float(p), 2 if p == '0.25' else 1)), '%s – %s' % (g(gia * (1 - float(p) / 100)), g(gia * (1 + float(p) / 100))),
                             '%s BTC · %s tr USD' % (g(z['mua_btc']), g(z['mua_usd'] / 1e6)),
                             '%s BTC · %s tr USD' % (g(z['ban_btc']), g(z['ban_usd'] / 1e6)), pt((z['lech'] or 0) * 100, 0)])
        T.bang(['Sổ lệnh', 'Phạm vi giá', 'Bên mua', 'Bên bán', 'Lệch'], hang, [0.15, 0.22, 0.23, 0.23, 0.17], co=7)
        T.cach(0.05)
        for ma, ten in (('so_lenh_futures', 'futures'), ('so_lenh_spot', 'spot')):
            s = dl.get(ma) or {}
            if s.get('loi'):
                continue
            T.chu('• Tường lệnh %s (BTC, ±3%%): mua %s; bán %s. Sổ futures API chỉ thấy ±%s%%.' % (
                ten, ', '.join('%s (%s)' % (g(x['gia']), g(x['btc'])) for x in s['tuong_mua'][:4]),
                ', '.join('%s (%s)' % (g(x['gia']), g(x['btc'])) for x in s['tuong_ban'][:4]), so(s['pham_vi_pct'])) if ten == 'futures' else
                '• Tường lệnh %s (BTC, ±3%%): mua %s; bán %s.' % (
                ten, ', '.join('%s (%s)' % (g(x['gia']), g(x['btc'])) for x in s['tuong_mua'][:4]),
                ', '.join('%s (%s)' % (g(x['gia']), g(x['btc'])) for x in s['tuong_ban'][:4])), co=7.6)
        for ma, ten in (('vp_30_ngay', '30 ngày (nến 1h)'), ('vp_3_ngay', '3 ngày (nến 15m)')):
            v = dl[ma]
            T.chu('• Hồ sơ khối lượng %s: POC %s; vùng giá trị %s – %s; vùng mỏng trong ±6%%: %s.' % (
                ten, g(v['poc']), g(v['val']), g(v['vah']),
                ', '.join(gop_vung([x for x in v['nut_thap'] if abs(x / gia - 1) <= 0.06], v['buoc'])) or 'không có'), co=7.6)
        T.chu('• Vùng khối lượng mỏng: giá đi qua thường nhanh. Tường lệnh là ảnh chụp tức thời, có thể rút bất cứ lúc nào.', co=7.6, mau=MO)
        # truot gia
        hang = []
        for ma, ten in (('so_lenh_futures', 'Futures'), ('so_lenh_spot', 'Spot')):
            s = dl.get(ma) or {}
            for m, v in (s.get('truot') or {}).items():
                hang.append(['%s · %s triệu USD' % (ten, m), '–' if v['mua'] is None else so(v['mua'], 3) + '%',
                             '–' if v['ban'] is None else so(v['ban'], 3) + '%'])
        if hang:
            T.cach(0.04)
            T.chu('Trượt giá nếu đặt lệnh thị trường (ăn hết sổ lệnh hiện tại; "–" = sổ lệnh API không đủ sâu):', co=7.4, dam=True)
            T.bang(['Lệnh', 'Mua (giá tăng)', 'Bán (giá giảm)'], hang, [0.3, 0.2, 0.2], co=7)
        tk24 = float(dl['ticker_24h']['quoteVolume'])
        T.chu('• Khối lượng 24h: futures %s tỷ USD%s.' % (
            so(tk24 / 1e9), ('; spot %s tỷ USD (futures gấp %s lần spot)' % (so(dl['spot_24h_usd'] / 1e9), so(tk24 / dl['spot_24h_usd'], 1)))
            if dl.get('spot_24h_usd') else ''), co=7.6)
        x = dl.get('thanh_khoan_them') or {}
        if x.get('liq_dn_peak_px'):
            T.chu('• Bản đồ thanh lý ƯỚC LƯỢNG của phần mềm (mô hình từ OI + giá, không phải số thật): cụm thanh lý long lớn nhất phía dưới ~%s (%s), '
                  'cụm thanh lý short lớn nhất phía trên ~%s (%s); lệch trong ±5%%: %s (dương = phía trên dày hơn).' % (
                      g(x['liq_dn_peak_px']), pt((x['liq_dn_peak_px'] / gia - 1) * 100), g(x['liq_up_peak_px']),
                      pt((x['liq_up_peak_px'] / gia - 1) * 100), so(x.get('liq_imb_5', 0))), co=7.6)
        if x.get('major_maxpain'):
            T.chu('• Quyền chọn Deribit – kỳ đáo hạn lớn %s: max pain %s, put/call %s (OI %s BTC); put/call toàn thị trường %s; DVOL %s.' % (
                gio(x['major_expiry_ts'], '%d/%m/%Y'), g(x['major_maxpain']), so(x['major_pcr']), g(x.get('major_oi', 0)),
                so(x.get('pcr_all', 0)), so(x.get('dvol', 0), 1)), co=7.6)
        if x.get('etf_flow') is not None:
            T.chu('• Dòng tiền ETF BTC giao ngay, phiên Mỹ gần nhất đủ số (%s): %s triệu USD.' % (gio(x['etf_flow_luc'] - 86400000, '%d/%m'), so(x['etf_flow'], 1)), co=7.6)
        T.ke()

        # 6) moc gia
        T.chu('6) CÁC MỨC GIÁ QUAN TRỌNG (gom các nguồn lệch ≤ 0,25%; nhiều nguồn = mốc mạnh)', co=9.6, dam=True, mau=NHAN)
        hang, mau = [], []
        for x in list(reversed(kq['khang_cu'][:6])):
            hang.append([x['ten'], 'Kháng cự' + (' *' if x is kq['r1'] else ''), so(x['trong_so'], 1), '; '.join(x['nguon'])])
            mau.append(DO)
        hang.append([g(gia), 'Giá hiện tại', '', ''])
        mau.append(NHAN)
        for x in kq['ho_tro'][:6]:
            hang.append([x['ten'], 'Hỗ trợ' + (' *' if x is kq['s1'] else ''), so(x['trong_so'], 1), '; '.join(x['nguon'])])
            mau.append(XANH)
        T.bang(['Mức', 'Loại', 'Độ mạnh', 'Căn cứ'], hang, [0.17, 0.11, 0.08, 0.64], co=6.9, mau_hang=mau)
        T.chu('Độ mạnh: mỗi nguồn 1 điểm, tường lệnh / số tròn 0,5 điểm. (*) mốc then chốt dùng cho kịch bản: gần nhất, cách giá ≥ 0,1%, độ mạnh ≥ 2.',
              co=6.9, mau=MO)
        T.ke()

        # 7) kich ban
        T.chu('7) KỊCH BẢN (điều kiện để theo dõi, không phải khuyến nghị)', co=9.6, dam=True, mau=NHAN)
        for loai, s in kich_ban(kq):
            T.chu('• ' + s, co=7.6, mau={'giam': DO, 'tang': XANH}.get(loai))
        if kq['vung_mong']:
            T.chu('• Vùng khối lượng mỏng 3 ngày trong ±5%%: %s – nếu giá vào đây có thể đi nhanh tới mốc kế tiếp.' % ', '.join(kq['vung_mong']), co=7.6)
        T.chu('• Kịch bản xếp theo tổng hợp tín hiệu (điểm %s: SuperTrend 4 khung, OI 7 giờ, taker 2 giờ). Chỉ tính kích hoạt khi nến đóng cửa xác nhận.'
              % so(kq['diem'], 1), co=7.6, dam=True, mau=NHAN)
        T.ke()

        # 8) lich su
        ls = dl.get('lich_su')
        if ls and not ls.get('loi'):
            T.chu('8) LỊCH SỬ – NHỮNG LẦN GIỐNG THẾ NÀY, GIÁ ĐÃ ĐI THẾ NÀO', co=9.6, dam=True, mau=NHAN)
            T.chu('Nến 1h Binance từ %s, OI từ %s. Mỗi bộ điều kiện chặt hơn bộ trước; các lần cách nhau ≥ 24h (lấy lần đầu) để không đếm trùng. '
                  '"Cơ sở" = mọi thời điểm, để so: chỉ khi khác cơ sở rõ (hơn ~2 sai số) mới đáng kể.' % (gio(ls['tu'], '%m/%Y'), gio(ls['oi_tu'], '%m/%Y')),
                  co=7.2, mau=MO)
            hang, mau = [], []
            for b in ls['bo'] + [dict(ma='Cơ sở', ten='Mọi thời điểm', kq=ls['co_so'])]:
                k = b['kq']
                if not k:
                    hang.append([b['ma'], '0', '–', '–', '–', '–', '–'])
                    mau.append(MO)
                    continue
                hang.append([b['ma'], str(k['n']), '%s%% · %s' % (g(k['24h']['tang']), pt(k['24h']['tv'], 2)),
                             '%s%% · %s' % (g(k['3 ngày']['tang']), pt(k['3 ngày']['tv'], 2)), '%s%% · %s' % (g(k['7 ngày']['tang']), pt(k['7 ngày']['tv'], 2)),
                             '%s / %s' % (pt(k['xuong_tv']), pt(k['len_tv'])), '%s%% / %s%%' % (g(k['cham_giam']), g(k['cham_tang']))])
                mau.append(MO if b['ma'] == 'Cơ sở' else None)
            T.bang(['Bộ', 'Số lần', '24h: % tăng · TV', '3 ngày', '7 ngày', '72h: xuống / lên (TV)', 'Chạm −2% / +2% trước'], hang,
                   [0.07, 0.08, 0.17, 0.15, 0.15, 0.2, 0.18], co=6.9, mau_hang=mau)
            T.cach(0.03)
            for b in ls['bo']:
                T.chu('• Bộ %s: %s.%s' % (b['ma'], b['ten'], (' 5 lần gần nhất: ' + ', '.join('%s (%s)' % (gio(t, '%d/%m/%y'), g(c)) for t, c in b['lan_gan']))
                                          if b['lan_gan'] else ''), co=7.2)
            T.chu('• Đọc: ' + doc_lich_su(ls), co=7.6, dam=True, mau=NHAN)
            T.chu('TV = trung vị. % tăng = tỷ lệ lần giá sau đó cao hơn. Quá khứ không bảo đảm tương lai; mẫu nhỏ thì dao động lớn.', co=6.9, mau=MO)
            T.ke()

        # 9) rui ro
        T.chu('9) RỦI RO VÀ HẠN CHẾ CỦA SỐ LIỆU', co=9.6, dam=True, mau=NHAN)
        for s in (
            '• Báo cáo do phần mềm lập tự động theo quy tắc cố định; câu chữ mô tả số liệu, không thay thế người đọc biểu đồ.',
            '• Không có số liệu thanh lý thật (Binance cần API key); bản đồ thanh lý là ước lượng mô hình. Sổ lệnh là ảnh chụp tức thời; tường lệnh có thể rút.',
            '• Nến cuối các khung chưa đóng; RSI6 rất nhạy. OI, funding, long/short chỉ của Binance, không phải toàn thị trường.',
            '• SuperTrend(10,3) tính theo ATR kiểu RMA, đã đối chiếu khớp với app Binance (29/12/2026).',
            '• Số đo trước đây của phần mềm: tín hiệu nến đơn lẻ không có lợi thế sau phí – không dùng riêng làm căn cứ.',
        ):
            T.chu(s, co=7.6)

        # 9) AI
        if ai:
            T.ke()
            if ai.get('text'):
                T.chu('10) BẢN VIẾT ĐỘC LẬP CỦA %s (cùng bộ số liệu)' % ai['nguon'].upper(), co=9.6, dam=True, mau=NHAN)
                ra = ai['ra']
                if ra['khong_khop']:
                    T.chu('Phần mềm rà số: %d số khớp số liệu gốc; %d số KHÔNG thấy trong số liệu gốc (có thể chép sai hoặc tự tính): %s.'
                          % (ra['khop'], len(ra['khong_khop']), ', '.join(g(x) for x in ra['khong_khop'][:12])), co=7.4, dam=True, mau=DO)
                else:
                    T.chu('Phần mềm rà số: cả %d số trong bản AI đều khớp số liệu gốc (sai số ≤ 0,15%%).' % ra['khop'], co=7.4, dam=True, mau=XANH)
                T.cach(0.04)
                for doan in ai['text'][:5000].split('\n'):
                    doan = doan.strip()
                    if doan:
                        la_tieu = len(doan) < 60 and not doan.endswith('.')
                        T.chu(doan, co=8 if la_tieu else 7.5, dam=la_tieu, mau=NHAN if la_tieu else None)
                T.chu('Bản AI chỉ để đối chiếu; khi khác với mục 1–8, ưu tiên số liệu gốc.', co=7.2, mau=MO)
            else:
                T.chu('10) BẢN AI: không có – %s' % ai.get('loi', ''), co=7.6, mau=MO)
        T.xong()
    return duong_dan


def ten_tep():
    return os.path.join(THU_MUC, 'bao_cao_phan_tich_btc_%s.pdf' % time.strftime('%y%m%d_%H%M'))


def main(argv):
    co_ai = '--ai' in argv
    ra = [a for a in argv if not a.startswith('--')]
    duong = ra[0] if ra else ten_tep()
    print('BUOC Lấy số liệu Binance…', flush=True)
    dl = lay_du_lieu()
    print('BUOC Phân tích…', flush=True)
    kq = phan_tich(dl)
    print('BUOC Thống kê các lần tương tự trong lịch sử…', flush=True)
    try:
        dl['lich_su'] = thong_ke_lich_su(dl, kq)
    except Exception as e:      # noqa: BLE001
        dl['lich_su'] = dict(loi=str(e)[:200])
    ai = None
    if co_ai:
        print('BUOC Google Gemini đang viết bản độc lập (có thể 1–2 phút)…', flush=True)
        try:
            ai = goi_ai(dl)
        except Exception as e:      # noqa: BLE001 - AI loi thi van ra bao cao
            ai = dict(loi=str(e)[:300])
    print('BUOC Dựng PDF…', flush=True)
    tao_pdf(dl, kq, duong, ai)
    print('XONG ' + duong, flush=True)


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    main(sys.argv[1:])
