# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - THONG KE BIEN DONG BTC THEO GIO / NGAY / TUAN VA CAC CHI SO DONG PHA - NGUOC PHA (29/12/2026)

Phan A - Bien dong BTC (gio Viet Nam, UTC+7), nen 1h Binance Futures tu 09/2019 (data/btc.sqlite):
  theo gio trong ngay, theo thu trong tuan, ban do nhiet gio x thu, 12 tuan gan nhat.
Phan B - Chi so dong pha / nguoc pha voi BTC:
  vi mo (Yahoo Finance, cong khai): S&P 500, Nasdaq, DXY, vang, dau WTI, loi suat My 10 nam, VIX
  crypto: ETH, SOL, BNB, XRP, ty gia ETH/BTC (Binance)
  phai sinh BTC (phan mem tu luu): OI, funding, taker mua/ban, long/short dam dong + top trader, DVOL, dong tien ETF.
  Do: he so tuong quan cung ky (ngay / tuan / gio), % so ky cung chieu, on dinh qua tung nam, 90 ngay gan nhat,
  dan dat (chi so ky truoc -> BTC ky sau va nguoc lai). Nguong y nghia ~ 2/sqrt(n).
Phan C - Dem nen ngay / tuan / thang + kiem dinh quy luat nen: quy_luat_nen.py (nen giao ngay Binance tu 08/2017).
Tuong quan khong phai nhan qua. Chay: .venv\Scripts\python.exe giao_dien\thong_ke_dong_pha.py [ra.pdf]
"""
import json, math, os, sqlite3, sys, time, urllib.parse, urllib.request

import numpy as np
import pandas as pd

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if GOC not in sys.path:
    sys.path.insert(0, GOC)
DB = os.path.join(GOC, 'data', 'btc.sqlite')
DB_NGAN = os.path.join(GOC, 'data', 'nen_ngan.sqlite')
VN = pd.Timedelta(hours=7)
THU = ['Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7', 'Chủ nhật']

VI_MO = [('^GSPC', 'S&P 500', 'ret'), ('^IXIC', 'Nasdaq', 'ret'), ('DX-Y.NYB', 'Chỉ số USD (DXY)', 'ret'), ('GC=F', 'Vàng', 'ret'),
         ('CL=F', 'Dầu WTI', 'ret'), ('^TNX', 'Lợi suất Mỹ 10 năm', 'diff'), ('^VIX', 'VIX (sợ hãi CK Mỹ)', 'ret')]
CAN_MOC = {'oi': -1, 'ls': -1, 'top_ls': -1, 'dvol': 1}        # gio
COIN = [('ETHUSDT', 'ETH'), ('SOLUSDT', 'SOL'), ('BNBUSDT', 'BNB'), ('XRPUSDT', 'XRP')]


# ------------------------------------------------------------------ doc du lieu
def _yahoo(ma, iv, rg):
    u = 'https://query1.finance.yahoo.com/v8/finance/chart/%s?interval=%s&range=%s' % (urllib.parse.quote(ma), iv, rg)
    loi = None
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30) as r:
                j = json.loads(r.read().decode('utf-8'))
            k = j['chart']['result'][0]
            q = k['indicators']['quote'][0]
            s = pd.Series(q['close'], index=pd.to_datetime(k['timestamp'], unit='s'), dtype=float).dropna()
            return s, int(k['meta'].get('gmtoffset') or 0)
        except Exception as e:      # noqa: BLE001
            loi = e
            time.sleep(2)
    raise RuntimeError('Yahoo %s %s: %s' % (ma, iv, loi))


def _nen(c, sym, iv='1h'):
    d = pd.read_sql_query("SELECT open_time, open, high, low, close, volume FROM klines WHERE symbol=? AND interval=? ORDER BY open_time",
                          c, params=(sym, iv))
    d.index = pd.to_datetime(d.pop('open_time'), unit='ms')
    return d


def _chuoi(c, ten, gop_arc=True):
    a = pd.read_sql_query('SELECT ts, value FROM series WHERE name=? ORDER BY ts', c, params=('BTCUSDT:' + ten + '_arc',)) if gop_arc else None
    b = pd.read_sql_query('SELECT ts, value FROM series WHERE name=? ORDER BY ts', c, params=('BTCUSDT:' + ten,))
    d = pd.concat([x for x in (a, b) if x is not None and len(x)])
    if not len(d):
        return pd.Series(dtype=float)
    s = pd.Series(d['value'].values, index=pd.to_datetime(d['ts'], unit='ms'), dtype=float)
    return s[~s.index.duplicated(keep='last')].sort_index()


def lay_du_lieu(db=DB):
    c = sqlite3.connect(db)
    try:
        btc = _nen(c, 'BTCUSDT')
        coin = {ten: _nen(c, sym)['close'] for sym, ten in COIN}
        ps = dict(oi=_chuoi(c, 'oi'), taker=_chuoi(c, 'taker_ratio'), ls=_chuoi(c, 'ls_ratio'), top_ls=_chuoi(c, 'top_ls', True),
                  funding=_chuoi(c, 'funding', False), dvol=_chuoi(c, 'dvol', False), etf=_chuoi(c, 'etf_flow', False))
    finally:
        c.close()
    if os.path.isfile(DB_NGAN):
        c = sqlite3.connect(DB_NGAN)
        try:
            b15 = pd.read_sql_query("SELECT open_time, close FROM klines WHERE symbol='BTCUSDT' AND interval='15m' ORDER BY open_time", c)
        finally:
            c.close()
        b15 = pd.Series(b15['close'].values, index=pd.to_datetime(b15['open_time'], unit='ms') + pd.Timedelta(minutes=15))
    else:
        b15 = pd.Series(dtype=float)
    vm_ngay, vm_gio = {}, {}
    for ma, ten, kieu in VI_MO:
        try:
            s, off = _yahoo(ma, '1d', '5y')
            s.index = (s.index + pd.Timedelta(seconds=off)).normalize()          # ngay giao dich theo gio san
            vm_ngay[ten] = (s[~s.index.duplicated(keep='last')], kieu)
            s, _ = _yahoo(ma, '1h', '730d')
            vm_gio[ten] = (s, kieu)
        except Exception as e:      # noqa: BLE001 - thieu 1 chi so van chay
            print('BO QUA', ten, e, flush=True)
    return dict(btc=btc, coin=coin, ps=ps, b15=b15, vm_ngay=vm_ngay, vm_gio=vm_gio, luc=int(time.time() * 1000))


# ------------------------------------------------------------------ A. bien dong theo thoi gian
def bien_dong_thoi_gian(dl):
    b = dl['btc'].copy()
    b['ret'] = (b['close'] / b['open'] - 1) * 100
    b['bien'] = (b['high'] / b['low'] - 1) * 100
    vn = b.index + VN
    b['gio'], b['thu'] = vn.hour, vn.dayofweek
    nam1 = b[b.index >= b.index[-1] - pd.Timedelta(days=365)]

    def theo(df, cot):
        g = df.groupby(cot)
        kl_tb = df['volume'].mean()
        return pd.DataFrame(dict(bien=g['bien'].mean(), tuyet_doi=g['ret'].apply(lambda x: x.abs().mean()), tb=g['ret'].mean(),
                                 tang=g['ret'].apply(lambda x: (x > 0).mean() * 100), kl=g['volume'].mean() / kl_tb, n=g.size()))
    gio_all, gio_1n = theo(b, 'gio'), theo(nam1, 'gio')
    # theo ngay (nen ngay Binance mo 07:00 VN) - tinh tu nen 1h
    d = b.resample('1D').agg(dict(open='first', high='max', low='min', close='last', volume='sum')).dropna()
    d['ret'] = (d['close'] / d['open'] - 1) * 100
    d['bien'] = (d['high'] / d['low'] - 1) * 100
    d['thu'] = (d.index + VN).dayofweek
    d1 = d[d.index >= d.index[-1] - pd.Timedelta(days=365)]
    thu_all, thu_1n = theo(d, 'thu'), theo(d1, 'thu')
    nhiet = nam1.pivot_table(index='thu', columns='gio', values='bien', aggfunc='mean')
    # tuan (Binance: thu 2 07:00 VN)
    w = b.resample('W-MON', label='left', closed='left').agg(dict(open='first', high='max', low='min', close='last', volume='sum')).dropna()
    w['ret'] = (w['close'] / w['open'] - 1) * 100
    w['bien'] = (w['high'] / w['low'] - 1) * 100
    w_day_du = w.iloc[:-1]                                   # bo tuan dang chay khi tinh trung binh
    w1 = w_day_du[w_day_du.index >= w_day_du.index[-1] - pd.Timedelta(days=365)]
    tuan_tk = dict(bien_tb=w_day_du['bien'].mean(), bien_tb_1n=w1['bien'].mean(), tang=(w_day_du['ret'] > 0).mean() * 100,
                   tang_1n=(w1['ret'] > 0).mean() * 100, kl_tb=w1['volume'].mean(), n=len(w_day_du))
    gan = w.iloc[-12:].copy()
    gan['kl_so_tb'] = gan['volume'] / tuan_tk['kl_tb']
    return dict(gio_all=gio_all, gio_1n=gio_1n, thu_all=thu_all, thu_1n=thu_1n, nhiet=nhiet, tuan_gan=gan, tuan_tk=tuan_tk,
                tu=b.index[0], den=b.index[-1])


# ------------------------------------------------------------------ B. dong pha / nguoc pha
def _bien_doi(s, kieu):
    if kieu == 'ret':
        return np.log(s).diff() * 100
    if kieu == 'diff':
        return s.diff()
    return s                                                  # 'muc': dai luong da la dong (taker, ETF)


def _r(a, b):
    x = pd.concat([a, b], axis=1).dropna()
    if len(x) < 20:
        return None, len(x), None
    r = x.iloc[:, 0].corr(x.iloc[:, 1])
    cung = ((np.sign(x.iloc[:, 0]) * np.sign(x.iloc[:, 1])) > 0).sum() / max(((x.iloc[:, 0] != 0) & (x.iloc[:, 1] != 0)).sum(), 1) * 100
    return r, len(x), cung


def _gia_btc_luc(b1h, moc):
    """Gia BTC tai cac moc thoi gian (UTC) - lay gia dong nen 1h ket thuc truoc / bang moc."""
    dong = b1h['close'].copy()
    dong.index = dong.index + pd.Timedelta(hours=1)
    return dong.reindex(moc, method='ffill')


def dong_pha(dl):
    b = dl['btc']
    dong = b['close'].copy()
    dong.index = dong.index + pd.Timedelta(hours=1)                  # moc dong nen
    ngay_btc = np.log(dong.resample('1D', label='left', closed='right').last()).diff() * 100   # 00:00 UTC -> 00:00 UTC
    ngay_btc.index = ngay_btc.index.normalize()
    ket = []

    def them(ten, nhom, ngay_x, ngay_y, gio_x=None, gio_y=None, ghi=''):
        """ngay_x: chi so (da bien doi), ngay_y: BTC cung moc (log %)."""
        x = pd.concat([ngay_x.rename('x'), ngay_y.rename('y')], axis=1).dropna()
        if len(x) < 30:
            return
        r, n, cung = _r(x['x'], x['y'])
        # tuan: cong don
        wk = x.resample('W-FRI').sum()
        wk = wk[(wk != 0).all(axis=1)]
        r_t, n_t, cung_t = _r(wk['x'], wk['y'])
        x90 = x[x.index >= x.index[-1] - pd.Timedelta(days=90)]
        r90, n90, _ = _r(x90['x'], x90['y'])
        nam = {}
        for y_, g in x.groupby(x.index.year):
            if len(g) >= 60:
                nam[int(y_)] = _r(g['x'], g['y'])[0]
        dan = _r(x['x'].shift(1), x['y'])[0]           # chi so hom truoc -> BTC hom nay
        theo_ = _r(x['y'].shift(1), x['x'])[0]         # BTC hom truoc -> chi so hom nay
        r_g = n_g = cung_g = dan_g = None
        if gio_x is not None and gio_y is not None:
            z = pd.concat([gio_x.rename('x'), gio_y.rename('y')], axis=1).dropna()
            z = z[(z['x'] != 0)]
            if len(z) >= 100:
                r_g, n_g, cung_g = _r(z['x'], z['y'])
                dan_g = _r(z['x'].shift(1), z['y'])[0]
        ket.append(dict(ten=ten, nhom=nhom, r=r, n=n, cung=cung, r_tuan=r_t, n_tuan=n_t, cung_tuan=cung_t, r90=r90, n90=n90, nam=nam,
                        dan=dan, theo=theo_, r_gio=r_g, n_gio=n_g, cung_gio=cung_g, dan_gio=dan_g, tu=x.index[0], ghi=ghi))

    # vi mo: BTC tu 21:00 UTC ngay giao dich truoc -> 21:00 UTC ngay nay (xap xi gio dong cua CK My)
    for ten, (s, kieu) in dl['vm_ngay'].items():
        moc = s.index + pd.Timedelta(hours=21)
        g = _gia_btc_luc(b, moc)
        y = np.log(pd.Series(g.values, index=s.index)).diff() * 100
        xg = yg = None
        if ten in dl['vm_gio'] and len(dl['b15']):
            sg, kg = dl['vm_gio'][ten]
            moc_g = sg.index + pd.Timedelta(hours=1)                    # Yahoo 1h: moc mo nen -> dong sau 1h (nen cuoi phien 30 phut: xap xi)
            bg = dl['b15'].reindex(moc_g, method='ffill')
            xg = _bien_doi(pd.Series(sg.values, index=moc_g), kg)
            yg = np.log(pd.Series(bg.values, index=moc_g)).diff() * 100
            cach = pd.Series(moc_g, index=moc_g).diff() <= pd.Timedelta(hours=1)   # chi cap nen lien nhau trong phien
            xg, yg = xg[cach], yg[cach]
        them(ten, 'Vĩ mô', _bien_doi(s, kieu), y, xg, yg, 'thay đổi điểm' if kieu == 'diff' else '')
    # crypto
    for ten, s in dl['coin'].items():
        s2 = s.copy()
        s2.index = s2.index + pd.Timedelta(hours=1)
        nx = np.log(s2.resample('1D', label='left', closed='right').last()).diff() * 100
        gx = np.log(s2).diff() * 100
        them(ten, 'Crypto', nx, ngay_btc, gx, np.log(dong).diff() * 100)
    eth = dl['coin'].get('ETH')
    if eth is not None:
        tl = (eth / b['close']).dropna()
        tl.index = tl.index + pd.Timedelta(hours=1)
        them('Tỷ giá ETH/BTC', 'Crypto', np.log(tl.resample('1D', label='left', closed='right').last()).diff() * 100, ngay_btc,
             np.log(tl).diff() * 100, np.log(dong).diff() * 100)
    # phai sinh - can moc gio (do bang tuong quan lech gio: dinh tuong quan cung ky nam lech 1h voi cac chuoi nay)
    ps = {k: v.copy() for k, v in dl['ps'].items()}
    for ten, lech in CAN_MOC.items():
        if len(ps.get(ten, ())):
            ps[ten].index = ps[ten].index + pd.Timedelta(hours=lech)
    if len(ps['oi']):
        oi = ps['oi'][ps['oi'] > 0]
        bd = np.log(oi).diff().abs()
        ps['oi'] = oi[~((bd > 0.15) & (bd.shift(-1) > 0.15))]          # bo diem loi le (nhay roi quay lai)
    gio_btc = np.log(dong).diff() * 100

    def ngay(s, cach='last'):
        s = s.copy()
        r = s.resample('1D', label='left', closed='right')
        return getattr(r, cach)()
    if len(ps['oi']):
        them('Open Interest BTC', 'Phái sinh', np.log(ngay(ps['oi'])).diff() * 100, ngay_btc, np.log(ps['oi']).diff() * 100, gio_btc, 'thay đổi %')
    if len(ps['taker']):
        them('Taker mua/bán', 'Phái sinh', np.log(ngay(ps['taker'], 'mean')), ngay_btc, np.log(ps['taker']), gio_btc, 'mức (log)')
    if len(ps['ls']):
        them('Long/short đám đông', 'Phái sinh', np.log(ngay(ps['ls'])).diff() * 100, ngay_btc, np.log(ps['ls']).diff() * 100, gio_btc, 'thay đổi %')
    if len(ps['top_ls']):
        them('Long/short top trader', 'Phái sinh', np.log(ngay(ps['top_ls'])).diff() * 100, ngay_btc, np.log(ps['top_ls']).diff() * 100, gio_btc, 'thay đổi %')
    if len(ps['funding']):
        f = ps['funding'] * 100
        them('Funding', 'Phái sinh', ngay(f, 'mean').diff(), ngay_btc, ghi='thay đổi mức TB ngày')
    if len(ps['dvol']):
        them('DVOL (biến động kỳ vọng)', 'Phái sinh', ngay(ps['dvol']).diff(), ngay_btc, ps['dvol'].diff(), gio_btc, 'thay đổi điểm')
    if len(ps['etf']):
        e = ps['etf'].copy()
        e.index = e.index.normalize() - pd.offsets.BDay(1)          # ngay ghi = ngay lam viec sau phien -> ngay giao dich My
        moc = e.index + pd.Timedelta(hours=21)
        g = _gia_btc_luc(b, moc)
        y = np.log(pd.Series(g.values, index=e.index)).diff() * 100
        them('Dòng tiền ETF BTC', 'Phái sinh', e, y, ghi='mức (triệu USD)')
    return ket


def xep_loai(k):
    """-> (nhan, mau 'xanh'|'do'|None). Nguong y nghia 2/sqrt(n)."""
    r, n = k['r'], k['n']
    if r is None:
        return 'thiếu số liệu', None
    nguong = 2 / math.sqrt(n)
    if abs(r) < max(nguong, 0.1):
        return 'không đáng kể', None
    muc = 'rất mạnh' if abs(r) >= 0.7 else ('mạnh' if abs(r) >= 0.5 else ('vừa' if abs(r) >= 0.3 else 'yếu'))
    return ('Đồng pha ' if r > 0 else 'Ngược pha ') + muc, 'xanh' if r > 0 else 'do'


def _co_lech(k, khoa):
    """Tuong quan lech 1 ky dang ke: vuot 2/sqrt(n) VA |r| >= 0,1 (nho hon thi gan nhu chi la gia tu hoi lai)."""
    v = k.get(khoa)
    return v is not None and abs(v) >= max(2 / math.sqrt(k['n']), 0.1)


def on_dinh(k):
    """So nam cung dau voi r toan ky / tong so nam."""
    if k['r'] is None or not k['nam']:
        return 0, 0
    d = np.sign(k['r'])
    return sum(1 for v in k['nam'].values() if v is not None and np.sign(v) == d and abs(v) >= 0.05), len(k['nam'])


# ------------------------------------------------------------------ PDF
def tao_pdf(dl, A, ket, duong, nen=None):
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib.backends.backend_pdf import PdfPages
    from lavita.tin import lavita_bao_cao_pdf as BP
    from lavita.tin.lavita_mau import MAU
    XANH, DO, NHAN, MO = MAU['xanh'], MAU['do'], MAU['nhan'], MAU['mo']
    so = lambda v, n=2: '–' if v is None or (isinstance(v, float) and math.isnan(v)) else ('%.*f' % (n, v)).replace('.', ',')
    pt = lambda v, n=2: '–' if v is None else ('%+.*f%%' % (n, v)).replace('.', ',').replace('-', '−')
    rr = lambda v: '–' if v is None or (isinstance(v, float) and math.isnan(v)) else ('%+.2f' % v).replace('.', ',').replace('-', '−')
    ngay = lambda t: (t + VN).strftime('%d/%m/%Y')
    ga, g1, ta, t1 = A['gio_all'], A['gio_1n'], A['thu_all'], A['thu_1n']
    top_gio = g1['bien'].sort_values(ascending=False)
    top_thu = t1['bien'].sort_values(ascending=False)
    ket = sorted(ket, key=lambda k: -abs(k['r'] or 0))
    co_y = [k for k in ket if xep_loai(k)[1]]
    dan = [k for k in ket if _co_lech(k, 'dan')]
    theo = [k for k in ket if _co_lech(k, 'theo')]
    khong = [k for k in ket if k['r'] is not None and abs(k['r']) < 0.1 and not _co_lech(k, 'dan')]

    def ve_gio(ax):
        x = np.arange(24)
        ax.bar(x - 0.2, ga['bien'], 0.4, color='#9aa4b2', label='Từ 09/2019')
        ax.bar(x + 0.2, g1['bien'], 0.4, color=NHAN, label='12 tháng gần nhất')
        ax.set_xticks(x)
        ax.set_xticklabels(['%dh' % h for h in x], fontsize=6.5)
        ax.tick_params(axis='y', labelsize=6.5)
        ax.set_ylabel('Biên độ nến 1h TB (%)', fontsize=6.5)
        for h, ten in ((21, 'Mỹ mở cửa\n(20:30 / 21:30)'), (15, 'Châu Âu'), (8, 'Châu Á')):
            ax.annotate(ten, (h, g1['bien'][h]), xytext=(0, 12), textcoords='offset points', ha='center', fontsize=5.8, color=MO)
        ax.legend(fontsize=6.5, frameon=False)
        ax.grid(alpha=0.2, axis='y')
        ax.set_title('Biến động BTC theo giờ Việt Nam – biên độ cao-thấp trung bình của nến 1h', fontsize=7.5, loc='left')

    def ve_nhiet(ax):
        m = A['nhiet'].values
        im = ax.imshow(m, aspect='auto', cmap='YlOrRd')
        ax.set_yticks(range(7))
        ax.set_yticklabels(THU, fontsize=6.5)
        ax.set_xticks(range(24))
        ax.set_xticklabels(['%d' % h for h in range(24)], fontsize=6)
        ax.set_xlabel('Giờ Việt Nam', fontsize=6.5)
        cb = ax.figure.colorbar(im, ax=ax, fraction=0.025, pad=0.01)
        cb.ax.tick_params(labelsize=6)
        ax.set_title('Bản đồ nhiệt 12 tháng: biên độ nến 1h TB (%) theo giờ × thứ – ô càng đỏ càng biến động', fontsize=7.5, loc='left')

    def ve_tuong_quan(ax):
        ds = [k for k in ket if k['r'] is not None][:16][::-1]
        y = np.arange(len(ds))
        ax.barh(y, [k['r'] for k in ds], color=[XANH if k['r'] > 0 else DO for k in ds], height=0.6)
        for i, k in enumerate(ds):
            if k['r90'] is not None:
                ax.plot(k['r90'], i, 'o', color='#000', ms=3)
        ax.set_yticks(y)
        ax.set_yticklabels([])
        ax.tick_params(axis='y', length=0)
        for i, k in enumerate(ds):
            ax.text(-1.47, i, k['ten'].split(' (')[0], va='center', ha='left', fontsize=6.5)
        ax.axvline(0, color='#000', lw=0.6)
        ax.axvline(-1, color='#ccc', lw=0.5)
        ax.set_xlim(-1.5, 1)
        ax.set_xticks([-1, -0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75, 1])
        ax.tick_params(axis='x', labelsize=6.5)
        ax.grid(alpha=0.2, axis='x')
        ax.plot([], [], 'o', color='#000', ms=3, label='90 ngày gần nhất')
        ax.legend(fontsize=6.3, frameon=False, loc='lower right')
        ax.set_title('Hệ số tương quan theo NGÀY với BTC (xanh = cùng chiều, đỏ = ngược chiều; chấm = 90 ngày gần nhất)', fontsize=7.5, loc='left')

    def ve_nam(ax):
        chon = [k for k in co_y if k['nam']][:7]
        for k in chon:
            ns = sorted(k['nam'])
            ax.plot(ns, [k['nam'][n] for n in ns], marker='o', ms=3, lw=1.1, label=k['ten'])
        ax.axhline(0, color='#000', lw=0.6)
        ax.set_ylim(-1, 1)
        ax.tick_params(labelsize=6.5)
        ax.grid(alpha=0.2)
        ax.legend(fontsize=6, frameon=False, ncol=4, loc='lower left')
        ax.set_title('Tương quan theo ngày với BTC qua từng năm – đường càng phẳng càng ổn định', fontsize=7.5, loc='left')

    def hinh(T, f, cao):
        T.can(cao + 0.4)
        T.cach(0.28)
        T.hinh(f, cao)

    BP._font()
    BP.Trang.dem = 0
    with PdfPages(duong, metadata={'Title': 'Thống kê biến động BTC và chỉ số đồng pha', 'Author': 'BTC_FORECAST'}) as pdf:
        T = BP.Trang(pdf, 'BIẾN ĐỘNG BTC VÀ CHỈ SỐ ĐỒNG PHA')
        T.chu('BIẾN ĐỘNG BTC THEO GIỜ – NGÀY – TUẦN VÀ CÁC CHỈ SỐ ĐỒNG PHA / NGƯỢC PHA', co=12, dam=True, mau=NHAN)
        T.chu('Lập lúc %s · nến 1h Binance Futures %s – %s (%s nến) · giờ Việt Nam · vĩ mô: Yahoo Finance; phái sinh: số liệu phần mềm tự lưu'
              % (time.strftime('%H:%M %d/%m/%Y'), ngay(A['tu']), ngay(A['den']), '{:,}'.format(len(dl['btc'])).replace(',', '.')), co=7.5, mau=MO)
        T.cach(0.06)
        manh = [k for k in co_y if k['r'] >= 0.3 and k['nhom'] == 'Crypto']
        ngoai = [k for k in co_y if k['nhom'] != 'Crypto' and abs(k['r']) >= 0.3]
        kl = [
            ('Giờ biến động mạnh nhất (12 tháng): %s – trùng phiên Mỹ mở cửa và ra số liệu kinh tế; êm nhất: %s.' % (
                ', '.join('%dh (%s%%)' % (h, so(v)) for h, v in top_gio.head(3).items()),
                ', '.join('%dh (%s%%)' % (h, so(v)) for h, v in top_gio.tail(3).items())), NHAN),
            'Theo thứ: biến động lớn nhất %s (%s%%), nhỏ nhất %s (%s%%) – cuối tuần thị trường truyền thống đóng cửa nên BTC đi hẹp hơn. '
            'Không thứ nào / giờ nào có tỷ lệ tăng khác 50%% rõ rệt → chỉ biết KHI NÀO biến động mạnh, không biết HƯỚNG.' % (
                THU[top_thu.index[0]], so(top_thu.iloc[0]), THU[top_thu.index[-1]], so(top_thu.iloc[-1])),
            ('Đồng pha (cùng chiều) mạnh nhất, theo ngày: %s – cùng một thị trường với BTC, đồng pha ổn định mọi năm.' % '; '.join('%s r = %s' % (k['ten'], rr(k['r'])) for k in manh[:7])) if manh else
            'Không chỉ số nào đồng pha từ mức vừa trở lên.',
            ('Tác động chính ngoài crypto (|r| ≥ 0,3, ổn định qua các năm): %s.' % '; '.join(
                '%s %s (r = %s, %d/%d năm)' % (k['ten'], 'cùng chiều' if k['r'] > 0 else 'ngược chiều', rr(k['r']), *on_dinh(k)) for k in ngoai), XANH),
            ('Ngược pha: %s.' % ('; '.join(['%s r = %s' % (k['ten'], rr(k['r'])) for k in co_y if k['r'] < 0][:4]) or 'không có chỉ số ngược pha đáng kể'), DO),
            ('Dẫn dắt: %s. Ngược lại BTC đi TRƯỚC: %s → các chỉ số này phản ứng theo giá, không báo trước giá.' % (
                ('chỉ số hôm trước → BTC hôm sau chỉ có ' + '; '.join('%s r = %s' % (k['ten'], rr(k['dan'])) for k in dan)) if dan else
                'không chỉ số nào báo trước BTC đáng kể',
                '; '.join('%s r = %s' % (k['ten'], rr(k['theo'])) for k in theo) or 'không có'), MO),
            ('Gần như không liên quan (|r| < 0,1): %s.' % ', '.join(k['ten'] for k in khong), MO),
        ]
        if nen:
            d3 = [nen['dem'][k] for k in ('1d', '1w', '1M')]
            dat = [k for k in nen['ql']['ds'] if k['loai'] == 'dat']
            kl.insert(2, ('Đếm nến từ 08/2017: %s. Quy luật rõ nhất: biến động mạnh kéo theo biến động mạnh (tương quan biên độ nến ngày %s). Về hướng, %s.' % (
                '; '.join('%s nến %s (%s%% xanh)' % ('{:,}'.format(d['n']).replace(',', '.'), t, so(d['xanh'] / d['n'] * 100, 1)) for d, t in zip(d3, ('ngày', 'tuần', 'tháng'))),
                so(nen['ql']['cum'][0]['r']),
                ('chỉ %d/%d giả thuyết đạt kiểm định: ' % (len(dat), len(nen['ql']['ds'])) + '; '.join('%s → nến sau xanh %s%%' % (k['ten'].lower(), so(k['xanh'], 1)) for k in dat[:3]))
                if dat else 'không giả thuyết nào đạt kiểm định'), NHAN))
        T.ket_luan(kl)
        T.ke()

        # 1) theo gio
        T.chu('1) BIẾN ĐỘNG THEO GIỜ TRONG NGÀY (giờ Việt Nam)', co=9.6, dam=True, mau=NHAN)
        hinh(T, ve_gio, 2.0)
        hang, mau = [], []
        for h in range(24):
            a, b1 = ga.loc[h], g1.loc[h]
            hang.append(['%02d:00' % h, so(a['bien'], 3), so(b1['bien'], 3), so(b1['tuyet_doi'], 3), pt(b1['tb'], 3), so(b1['tang'], 0) + '%', so(b1['kl'], 2)])
            mau.append(DO if h in top_gio.head(4).index else (XANH if h in top_gio.tail(4).index else None))
        T.bang(['Giờ VN', 'Biên độ TB (từ 2019)', 'Biên độ TB 12 tháng', '|Thay đổi| TB', 'Thay đổi TB', '% nến tăng', 'KL so TB'], hang,
               [0.1, 0.16, 0.16, 0.14, 0.14, 0.12, 0.12], co=6.6, mau_hang=mau)
        T.chu('Đỏ = 4 giờ biến động mạnh nhất, xanh = 4 giờ êm nhất (12 tháng). Biên độ = (cao − thấp) / thấp của nến 1h. KL so TB = khối lượng giờ đó / khối lượng TB mọi giờ.',
              co=6.8, mau=MO)
        T.ke()

        # 2) theo thu
        T.can(2.2)
        T.chu('2) BIẾN ĐỘNG THEO THỨ TRONG TUẦN (nến ngày Binance, mở 07:00 giờ VN)', co=9.6, dam=True, mau=NHAN)
        hang, mau = [], []
        for d in range(7):
            a, b1 = ta.loc[d], t1.loc[d]
            hang.append([THU[d], so(a['bien']), so(b1['bien']), pt(a['tb']), pt(b1['tb']), so(a['tang'], 0) + '%', so(b1['tang'], 0) + '%', so(b1['kl'], 2), str(int(a['n']))])
            mau.append(DO if d == top_thu.index[0] else (XANH if d == top_thu.index[-1] else None))
        T.bang(['Thứ', 'Biên độ từ 2019', 'Biên độ 12 th', 'TB từ 2019', 'TB 12 th', '% tăng 2019', '% tăng 12 th', 'KL so TB', 'Số ngày'], hang,
               [0.11, 0.12, 0.11, 0.11, 0.1, 0.11, 0.11, 0.1, 0.09], co=6.8, mau_hang=mau)
        hinh(T, ve_nhiet, 1.8)
        T.ke()

        # 3) tuan
        T.chu('3) THEO TUẦN – 12 TUẦN GẦN NHẤT (tuần Binance: thứ 2 07:00 → thứ 2 07:00 giờ VN)', co=9.6, dam=True, mau=NHAN)
        tk = A['tuan_tk']
        T.chu('Từ 2019 (%d tuần): biên độ tuần TB %s%%, %s%% số tuần tăng. 12 tháng gần nhất: biên độ tuần TB %s%%, %s%% số tuần tăng.' % (
            tk['n'], so(tk['bien_tb']), so(tk['tang'], 0), so(tk['bien_tb_1n']), so(tk['tang_1n'], 0)), co=7.6)
        hang, mau = [], []
        for t_, r in A['tuan_gan'].iloc[::-1].iterrows():
            dang = t_ == A['tuan_gan'].index[-1]
            hang.append([ngay(t_) + (' (đang chạy)' if dang else ''), '{:,.0f}'.format(r['open']).replace(',', '.'), '{:,.0f}'.format(r['close']).replace(',', '.'),
                         pt(r['ret']), so(r['bien']) + '%', '{:,.0f}'.format(r['high']).replace(',', '.'), '{:,.0f}'.format(r['low']).replace(',', '.'), so(r['kl_so_tb'], 2)])
            mau.append(XANH if r['ret'] > 0 else DO)
        T.bang(['Tuần bắt đầu', 'Mở', 'Đóng', 'Thay đổi', 'Biên độ', 'Cao', 'Thấp', 'KL so TB 12 th'], hang,
               [0.2, 0.11, 0.11, 0.11, 0.1, 0.11, 0.11, 0.15], co=6.9, mau_hang=mau)
        T.ke()

        # 4) dem nen + 5) quy luat nen (thieu mang -> ghi ro, phan khac van lap)
        if nen:
            phan_nen(T, nen, so, pt, (XANH, DO, NHAN, MO))
        else:
            T.chu('4–5) ĐẾM NẾN VÀ QUY LUẬT NẾN: không lấy được nến giao ngay Binance lúc lập báo cáo.', co=8, mau=MO)
            T.ke()

        # 6) dong pha
        T.chu('6) CHỈ SỐ ĐỒNG PHA / NGƯỢC PHA VỚI BTC', co=9.6, dam=True, mau=NHAN)
        T.chu('r = hệ số tương quan (−1 → +1) giữa thay đổi của chỉ số và thay đổi giá BTC CÙNG KỲ. |r| ≥ 0,5 mạnh; 0,3–0,5 vừa; 0,1–0,3 yếu. '
              '"Cùng chiều" = % số kỳ hai bên cùng tăng hoặc cùng giảm (50% = ngẫu nhiên). Vĩ mô so theo ngày giao dịch Mỹ (BTC lúc 21:00 UTC ≈ giờ đóng cửa).',
              co=7, mau=MO)
        hinh(T, ve_tuong_quan, 2.45)
        hang, mau = [], []
        for k in ket:
            nh, m = xep_loai(k)
            od, tong = on_dinh(k)
            hang.append([k['ten'], k['nhom'], rr(k['r']), so(k['cung'], 0) + '%', rr(k['r_tuan']), rr(k['r_gio']), rr(k['r90']),
                         '%d/%d' % (od, tong) if tong else '–', '{:,}'.format(k['n']).replace(',', '.'), nh])
            mau.append({'xanh': XANH, 'do': DO}.get(m))
        T.bang(['Chỉ số', 'Nhóm', 'r ngày', 'Cùng chiều', 'r tuần', 'r giờ', 'r 90 ngày', 'Năm ổn định', 'Số ngày', 'Xếp loại'], hang,
               [0.17, 0.08, 0.07, 0.08, 0.07, 0.07, 0.08, 0.08, 0.08, 0.22], co=6.5, mau_hang=mau)
        T.chu('r giờ: vĩ mô chỉ trong giờ giao dịch (Yahoo 1h, ~2 năm, BTC lấy nến 15m cùng mốc); crypto/phái sinh: mọi giờ. '
              'Năm ổn định = số năm có tương quan cùng dấu với cả kỳ (|r| ≥ 0,05) / số năm có số liệu.', co=6.8, mau=MO)
        hinh(T, ve_nam, 1.9)
        T.ke()

        # 7) dan dat
        T.chu('7) AI DẪN DẮT AI? (tương quan lệch 1 kỳ)', co=9.6, dam=True, mau=NHAN)
        hang, mau = [], []
        for k in ket:
            ng = 2 / math.sqrt(k['n'])
            co_dan, co_theo = _co_lech(k, 'dan'), _co_lech(k, 'theo')
            doc = ('Chỉ số đi trước BTC' if co_dan and not co_theo else 'BTC đi trước chỉ số' if co_theo and not co_dan else
                   'Ảnh hưởng hai chiều' if co_dan and co_theo else 'Chạy cùng lúc / không dẫn')
            hang.append([k['ten'], rr(k['r']), rr(k['dan']), rr(k['theo']), rr(k['dan_gio']), '±' + so(max(ng, 0.1)), doc])
            mau.append(NHAN if co_dan else (MO if co_theo else None))
        T.bang(['Chỉ số', 'Cùng ngày', 'Chỉ số trước→BTC', 'BTC trước→chỉ số', 'Giờ trước→BTC', 'Ngưỡng', 'Đọc'], hang,
               [0.18, 0.09, 0.15, 0.15, 0.15, 0.08, 0.2], co=6.6, mau_hang=mau)
        T.chu('Ngưỡng = lớn hơn của 2/√n và 0,1: dưới ngưỡng coi là ngẫu nhiên. Các giá trị âm nhỏ (≈ −0,07) ở altcoin là BTC tự hồi lại sau ngày biến động mạnh, không phải dẫn dắt.',
              co=6.8, mau=MO)
        T.ke()

        # 8) doc
        T.chu('8) ĐỌC KẾT QUẢ', co=9.6, dam=True, mau=NHAN)
        for s in doc_ket_qua(A, ket):
            T.chu('• ' + s, co=7.6)
        T.chu('• Hạn chế: tương quan ≠ nhân quả; tương quan thay đổi theo giai đoạn (xem biểu đồ theo năm); vĩ mô chỉ có ngày giao dịch Mỹ (bỏ cuối tuần); '
              'số liệu OI / long-short / taker trước 09/2020 không có; ETF từ 01/2024.', co=7.6, mau=MO)
        T.xong()
    return duong


def phan_nen(T, N, so, pt, mau_):
    """Muc 4 (dem nen) + 5 (quy luat) - so lieu tu quy_luat_nen.lap()."""
    from quy_luat_nen import KHUNG
    XANH, DO, NHAN, MO = mau_
    ng_ = lambda n: '{:,}'.format(n).replace(',', '.')
    D = [N['dem'][iv] for iv, _ in KHUNG]
    kieu = ['%d/%m/%Y', '%d/%m/%Y', '%m/%Y']
    T.can(2.6)
    T.chu('4) ĐẾM NẾN NGÀY – TUẦN – THÁNG (BTCUSDT giao ngay Binance, từ %s, chỉ nến đã đóng)' % D[0]['tu'].strftime('%d/%m/%Y'), co=9.6, dam=True, mau=NHAN)
    hang = [
        ['Tổng số nến đã đóng'] + [ng_(d['n']) for d in D],
        ['Nến xanh (tăng)'] + ['%s (%s%%)' % (ng_(d['xanh']), so(d['xanh'] / d['n'] * 100, 1)) for d in D],
        ['Nến đỏ (giảm)'] + ['%s (%s%%)' % (ng_(d['do']), so(d['do'] / d['n'] * 100, 1)) for d in D],
        ['TB nến xanh / nến đỏ'] + ['%s / %s' % (pt(d['tb_xanh']), pt(d['tb_do'])) for d in D],
        ['Tăng mạnh nhất'] + ['%s (%s)' % (pt(d['max_tang'][0], 1), d['max_tang'][1].strftime(k)) for d, k in zip(D, kieu)],
        ['Giảm mạnh nhất'] + ['%s (%s)' % (pt(d['max_giam'][0], 1), d['max_giam'][1].strftime(k)) for d, k in zip(D, kieu)],
        ['Chuỗi dài nhất xanh / đỏ'] + ['%d / %d %s' % (d['chuoi_xanh'], d['chuoi_do'], t) for d, (_, t) in zip(D, KHUNG)],
        ['Chuỗi hiện tại'] + ['%d %s %s' % (d['hien_tai'][1], t, 'xanh' if d['hien_tai'][0] else 'đỏ') for d, (_, t) in zip(D, KHUNG)],
    ]
    T.bang(['', 'Nến ngày', 'Nến tuần', 'Nến tháng'], hang, [0.25, 0.25, 0.25, 0.25], co=7, mau_hang=[None, XANH, DO, None, XANH, DO, None, NHAN])
    T.cach(0.06)
    T.can(1.8)
    nam = sorted(D[0]['nam'])
    hang = [[str(y)] + ['%d / %d' % d['nam'].get(y, (0, 0)) for d in D] for y in nam]
    T.bang(['Năm (xanh / đỏ)', 'Nến ngày', 'Nến tuần', 'Nến tháng'], hang, [0.25, 0.25, 0.25, 0.25], co=6.8)
    T.chu('Nến mở / đóng 07:00 giờ VN; tuần từ thứ 2, xếp vào năm của ngày mở nến; tuần và tháng đầu tiên không trọn kỳ; năm nay tính đến nến đã đóng.', co=6.8, mau=MO)
    T.ke()

    Q = N['ql']
    dat = [k for k in Q['ds'] if k['loai'] == 'dat']
    td = [k for k in Q['ds'] if k['loai'] == 'theo_doi']
    T.can(2.4)
    T.chu('5) QUY LUẬT NẾN – ĐÃ THỬ %d GIẢ THUYẾT VỀ HƯỚNG' % len(Q['ds']), co=9.6, dam=True, mau=NHAN)
    T.chu('a) Biến động mạnh kéo theo biến động mạnh (không cho biết hướng)', co=8, dam=True)
    T.bang(['Khung', 'Số nến', 'Tương quan biên độ kỳ này → kỳ sau', 'Biên độ TB sau kỳ thuộc 20% mạnh nhất', 'Biên độ TB các kỳ khác'],
           [[c['khung'].capitalize(), ng_(c['n']), so(c['r']), so(c['sau_manh'], 1) + '%', so(c['con_lai'], 1) + '%'] for c in Q['cum']],
           [0.1, 0.1, 0.28, 0.3, 0.22], co=6.8)
    kem = [c['khung'] for c in Q['cum'] if c['sau_manh'] <= c['con_lai']]
    if kem:
        T.chu('Khung %s: tương quan vẫn dương nhưng nhóm sau kỳ biến động mạnh không rộng hơn → hiệu ứng chưa rõ (ít nến).' % ', '.join(kem), co=6.8, mau=MO)
    T.cach(0.05)
    T.chu('b) Hướng nến: giả thuyết đạt kiểm định hoặc đáng theo dõi', co=8, dam=True)
    if dat or td:
        T.bang(['Khi nào', 'Số lần', '% xanh', 'Còn lại', 'TB nhóm', 'TB còn lại', 'q', 'Hai nửa cùng chiều', 'Kết luận'],
               [[k['ten'], ng_(k['n']), so(k['xanh'], 1) + '%', so(k['con_lai'], 1) + '%', pt(k['tb']), pt(k['tb_con_lai']), so(k['q'], 3),
                 'có' if k['on_dinh'] else 'không', 'ĐẠT' if k['loai'] == 'dat' else 'chưa đủ'] for k in dat + td],
               [0.27, 0.07, 0.08, 0.08, 0.09, 0.09, 0.07, 0.14, 0.11], co=6.6, mau_hang=[NHAN if k['loai'] == 'dat' else None for k in dat + td])
    else:
        T.chu('Không giả thuyết nào vượt ngưỡng.', co=7.4)
    T.chu('% xanh là của nến KẾ TIẾP (với "Nến ngày / tháng …" là của chính nến đó). q = tỷ lệ phát hiện nhầm ước tính, đã hiệu chỉnh vì thử nhiều giả thuyết; ĐẠT = q < 0,05 và hai nửa '
          'giai đoạn cùng chiều. "Chưa đủ" = trông có vẻ có, nhưng thử nhiều giả thuyết thì tự nhiên cũng gặp vài kết quả như vậy.', co=6.8, mau=MO)
    for k in dat:
        T.chu('• %s: chênh lợi nhuận TB chỉ %s mỗi nến so với phần còn lại, chưa trừ phí giao dịch.' % (k['ten'], pt(k['tb'] - k['tb_con_lai'])), co=7.4)
    T.chu('• %d giả thuyết còn lại (màu nến tuần / tháng trước, chuỗi, nến lớn, MA dài, tháng trong năm…): không thấy khác ngẫu nhiên.' % (len(Q['ds']) - len(dat) - len(td)), co=7.4)
    W = Q['tuan']
    if W:
        T.cach(0.05)
        T.can(1.5)
        T.chu('c) Đáy / đỉnh tuần rơi vào thứ mấy (%d tuần đủ 7 ngày)' % W['n'], co=8, dam=True)
        T.bang(['% số tuần'] + THU,
               [['Đáy tuần'] + [so(v, 1) for v in W['day']], ['  nếu ngẫu nhiên'] + [so(v, 1) for v in W['day_nn']],
                ['Đỉnh tuần'] + [so(v, 1) for v in W['dinh']], ['  nếu ngẫu nhiên'] + [so(v, 1) for v in W['dinh_nn']]],
               [0.2] + [0.114] * 7, co=6.8, mau_hang=[None, MO, None, MO])
        ra = ['%s %s %s%% (ngẫu nhiên %s%%)' % (ten, THU[i].lower(), so(a[i], 1), so(b[i], 1))
              for ten, a, b, z in (('đáy tuần', W['day'], W['day_nn'], W['z_day']), ('đỉnh tuần', W['dinh'], W['dinh_nn'], W['z_dinh'])) for i in range(7) if abs(z[i]) >= 3]
        T.chu('Lệch rõ so với ngẫu nhiên: %s. Phải hết tuần mới biết ngày nào là đáy / đỉnh; một phần do cuối tuần giá đi hẹp.' % ('; '.join(ra) or 'không có'), co=6.8, mau=MO)
    if N['dang']:
        T.cach(0.03)
        for t, xanh, n, k in N['dang']:
            T.chu('• Đang có %d nến %s %s liên tiếp – "%s": nến sau xanh %s%% (%s lần), còn lại %s%% → %s.' % (
                n, t, 'xanh' if xanh else 'đỏ', k['ten'].lower(), so(k['xanh'], 1), ng_(k['n']), so(k['con_lai'], 1),
                {'dat': 'đạt kiểm định nhưng mức chênh nhỏ', 'theo_doi': 'chưa đủ bằng chứng', 'khong': 'không khác ngẫu nhiên'}[k['loai']]), co=7.4, mau=NHAN)
    T.ke()


def doc_ket_qua(A, ket):
    """Cau doc tu dong (mo ta, khong khuyen nghi)."""
    so = lambda v, n=2: ('%.*f' % (n, v)).replace('.', ',').replace('-', '−')
    d = []
    g1 = A['gio_1n']
    d.append('Giờ: biên độ nến 1h lớn nhất lúc %dh giờ VN (%s%%), gấp %s lần giờ êm nhất %dh (%s%%). Nhóm giờ mạnh trùng phiên Mỹ (20:30–23:00 VN, '
             'sớm 1 giờ khi Mỹ theo giờ mùa hè); đỉnh phụ lúc 8h (châu Á mở cửa) và 0h (Mỹ ra tin chiều).' % (
                 g1['bien'].idxmax(), so(g1['bien'].max(), 3), so(g1['bien'].max() / g1['bien'].min(), 1), g1['bien'].idxmin(), so(g1['bien'].min(), 3)))
    t1 = A['thu_1n']
    d.append('Thứ: %% ngày tăng 12 tháng dao động %s–%s%% – với ~52 ngày mỗi thứ, sai số ±14 điểm → không có "thứ hay tăng / hay giảm" đáng tin.' % (
        so(t1['tang'].min(), 0), so(t1['tang'].max(), 0)))
    tim = {k['ten']: k for k in ket if k['r'] is not None}
    coin = [k for k in ket if k['nhom'] == 'Crypto' and k['ten'] != 'Tỷ giá ETH/BTC' and k['r'] is not None]
    if coin:
        d.append('Crypto: %s – đồng pha rất ổn định qua mọi năm và càng mạnh ở 90 ngày gần nhất; đây là cùng một thị trường (altcoin chạy theo BTC), '
                 'không phải nguyên nhân bên ngoài.' % ', '.join('%s r = %s' % (k['ten'], so(k['r'])) for k in coin))
    vm = sorted([k for k in ket if k['nhom'] == 'Vĩ mô' and k['r'] is not None], key=lambda k: -abs(k['r']))
    if vm:
        cp = [k for k in vm if k['r'] >= 0.3]
        ng = [k for k in vm if k['r'] <= -0.3]
        yeu = [k for k in vm if abs(k['r']) < 0.1]
        d.append('Vĩ mô: tác động chính là chứng khoán Mỹ – %s; trong phiên Mỹ, theo từng giờ tương quan còn cao hơn (%s): BTC và cổ phiếu công nghệ phản ứng '
                 'CÙNG LÚC với tin vĩ mô. %s ngược chiều (thị trường sợ hãi → BTC giảm). %s gần như không liên quan theo ngày.' % (
                     '; '.join('%s r = %s, 90 ngày %s' % (k['ten'], so(k['r']), so(k['r90'])) for k in cp) or 'không có',
                     '; '.join('%s %s' % (k['ten'], so(k['r_gio'])) for k in cp if k['r_gio'] is not None) or '–',
                     '; '.join('%s (r = %s)' % (k['ten'].split(' (')[0], so(k['r'])) for k in ng) or 'Không chỉ số nào',
                     ', '.join(k['ten'] for k in yeu) or 'Không chỉ số nào'))
    p_ = []
    if 'Long/short đám đông' in tim:
        k = tim['Long/short đám đông']
        p_.append('Long/short đám đông ngược pha mạnh (r = %s, %d/%d năm): giá tăng thì nhỏ lẻ mở short / chốt long, giá giảm thì bắt đáy long; '
                  'BTC hôm trước còn kéo theo tỷ lệ hôm sau (%s) → đám đông đi SAU giá' % (so(k['r']), *on_dinh(k), so(k['theo'])))
    if 'Dòng tiền ETF BTC' in tim:
        k = tim['Dòng tiền ETF BTC']
        p_.append('dòng tiền ETF cùng chiều (r = %s) nhưng chạy theo giá nhiều hơn dẫn giá (BTC hôm trước → ETF %s; ETF hôm trước → BTC %s)' % (
            so(k['r']), so(k['theo']), so(k['dan'])))
    if 'DVOL (biến động kỳ vọng)' in tim:
        k = tim['DVOL (biến động kỳ vọng)']
        p_.append('DVOL ngược chiều (r = %s, 90 ngày %s): giá giảm thì quyền chọn định giá biến động cao hơn' % (so(k['r']), so(k['r90'])))
    if 'Funding' in tim:
        p_.append('funding đi sau giá (BTC hôm trước → funding %s)' % so(tim['Funding']['theo']))
    if 'Taker mua/bán' in tim:
        p_.append('taker mua/bán chỉ đồng pha rõ theo giờ (%s), theo ngày yếu' % so(tim['Taker mua/bán']['r_gio']))
    if p_:
        d.append('Phái sinh: ' + '; '.join(p_) + '. Các chỉ số này đo phản ứng của dòng lệnh, không báo trước hướng giá.')
    return d


def ten_tep():
    return os.path.join(GOC, 'reports', 'phan_tich', 'thong_ke_dong_pha_btc_%s.pdf' % time.strftime('%y%m%d_%H%M'))


def main(argv):
    ra = argv[0] if argv else ten_tep()
    os.makedirs(os.path.dirname(os.path.abspath(ra)), exist_ok=True)
    print('BUOC Đọc số liệu BTC, phái sinh và vĩ mô…', flush=True)
    dl = lay_du_lieu()
    print('BUOC Thống kê biến động theo giờ / ngày / tuần…', flush=True)
    A = bien_dong_thoi_gian(dl)
    print('BUOC Tính đồng pha / ngược pha…', flush=True)
    ket = dong_pha(dl)
    print('BUOC Đếm nến và kiểm định quy luật…', flush=True)
    try:
        import quy_luat_nen
        nen = quy_luat_nen.lap()
    except Exception as e:      # noqa: BLE001 - mat mang -> bo muc nay, phan khac van lap
        print('BO QUA dem nen', e, flush=True)
        nen = None
    print('BUOC Dựng PDF…', flush=True)
    tao_pdf(dl, A, ket, ra, nen)
    print('XONG ' + ra, flush=True)
    return dl, A, ket


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    main(sys.argv[1:])
