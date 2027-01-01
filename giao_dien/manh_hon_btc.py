# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - BAO CAO GIO: COIN MANH HON BTC THEO KHUNG + LONG/SHORT, OI, THANH KHOAN, ETF (29/12/2026)

So muc thay doi gia 1 gio / 4 gio / 24 gio / 7 ngay / 30 ngay cua cac hop dong USDT vinh cuu nhieu khoi luong nhat (Binance Futures,
API cong khai) voi BTC. In bang + coin moi vao / roi danh sach so voi lan chay truoc (data/manh_hon_btc.json).
Danh sach chon theo khoi luong 24 gio nen de co coin vua tang soc. Mo ta qua khu, khong khuyen nghi.
Moi lan chay luu anh chup so lieu vao data/bang_tin_btc.json de trang 'Manh hon BTC' va mau_bang_tin_btc.py dung bang tin HTML.
Chay: python giao_dien\manh_hon_btc.py [--json]
"""
import json, os, sqlite3, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEP = os.path.join(GOC, 'data', 'manh_hon_btc.json')
TEP_BANG = os.path.join(GOC, 'data', 'bang_tin_btc.json')
F = 'https://fapi.binance.com'
KHUNG = [('1h', '1 giờ', 12), ('4h', '4 giờ', 48), ('24h', '24 giờ', 288), ('7d', '7 ngày', 168), ('30d', '30 ngày', 720)]
# 11 khung cho the 'Manh hon BTC theo khung': (ma, ten, nguon nen, so nen lui)
KHUNG_11 = [('15m', '15 phút', 0, 3), ('30m', '30 phút', 0, 6), ('1h', '1 giờ', 0, 12), ('4h', '4 giờ', 0, 48), ('12h', '12 giờ', 0, 144), ('24h', '1 ngày', 0, 288),
            ('7d', '1 tuần', 1, 168), ('30d', '1 tháng', 1, 720), ('90d', '3 tháng', 2, 90), ('180d', '6 tháng', 2, 180), ('365d', '1 năm', 2, 365)]
NGAN = ('1h', '4h', '24h')          # so nen 5 phut (nen 1 gio dang chay chi tinh tu dau gio); 7d / 30d: so nen 1 gio
SO_COIN, SOC_7D = 60, 60.0          # so coin so sanh; tang tren 60% / 7 ngay = "tang soc"
BTC = 'BTCUSDT'
SPOT = 'https://api.binance.com'
DB = os.path.join(GOC, 'data', 'btc.sqlite')
SO_PHAI_SINH = 5                    # so coin manh ca 5 khung duoc xem them OI + long/short


def _get(u):
    loi = None
    for _ in range(3):
        try:
            with urllib.request.urlopen(u if u.startswith('http') else F + u, timeout=20) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception as e:      # noqa: BLE001
            loi = e
            time.sleep(2)
    raise RuntimeError('Binance: %s' % loi)


def chon_coin(info, ticker, n=SO_COIN):
    ok = {s['symbol'] for s in info['symbols'] if s['quoteAsset'] == 'USDT' and s['contractType'] == 'PERPETUAL'
          and s['status'] == 'TRADING' and s.get('underlyingType') == 'COIN'}
    ds = sorted((t for t in ticker if t['symbol'] in ok and t['symbol'] != BTC), key=lambda t: -float(t['quoteVolume']))[:n]
    return [t['symbol'] for t in ds]


def thay_doi(m5, h1):
    """Gia dong nen 5 phut + 1 gio (cu -> moi, cuoi = gia hien tai) -> % thay doi tung khung; None neu chua du lich su."""
    ra = {}
    for ma, _, n in KHUNG:
        v = m5 if ma in NGAN else h1
        ra[ma] = (v[-1] / v[-1 - n] - 1) * 100 if len(v) > n else None
    return ra


def thay_doi_11(m5, h1, d1):
    """% thay doi cua chinh coin do o 11 khung; None neu coin chua du lich su."""
    v = (m5, h1, d1)
    return {ma: (v[i][-1] / v[i][-1 - n] - 1) * 100 if len(v[i]) > n and v[i][-1 - n] else None for ma, _, i, n in KHUNG_11}


def xep_11(D):
    """D = {symbol: {khung: %}} co BTC -> {khung: dict(btc, co, hon, tang, ds)}; ds = [(symbol, % tu than, hon BTC bao nhieu diem %)] giam dan.
    hon: so coin hon BTC; tang: so coin vua hon BTC vua tang gia so voi chinh no dau khung."""
    ra = {}
    for ma, _, _, _ in KHUNG_11:
        b = D[BTC].get(ma)
        co = [(s, d[ma], d[ma] - b) for s, d in D.items() if s != BTC and d.get(ma) is not None] if b is not None else []
        ds = sorted((x for x in co if x[2] > 0), key=lambda x: -x[2])
        ra[ma] = dict(btc=b, co=len(co), hon=len(ds), tang=sum(x[1] > 0 for x in ds), ds=ds)
    return ra


def xep_hang(D):
    """D = {symbol: % theo khung}, co BTC. Tra {khung: [(symbol, %, hon BTC)] giam dan}, ds manh moi khung, so coin hon BTC."""
    b = D[BTC]
    bang, dem = {}, {}
    for ma, _, _ in KHUNG:
        co = [(s, d[ma], d[ma] - b[ma]) for s, d in D.items() if s != BTC and d[ma] is not None]
        bang[ma] = sorted((x for x in co if x[2] > 0), key=lambda x: -x[2])
        dem[ma] = (len(bang[ma]), len(co))
    moi = [s for s, d in D.items() if s != BTC and all(d[k] is not None and d[k] > b[k] for k, _, _ in KHUNG)]
    return bang, sorted(moi, key=lambda s: -D[s]['7d']), dem


def lay(get=_get):
    ds = chon_coin(get('/fapi/v1/exchangeInfo'), get('/fapi/v1/ticker/24hr'))

    def mot(s):
        try:
            return s, [[float(k[4]) for k in get('/fapi/v1/klines?symbol=%s&interval=%s' % (s, q))] for q in ('5m&limit=290', '1h&limit=722', '1d&limit=367')]
        except Exception:       # noqa: BLE001 - thieu 1 coin van bao cao
            return s, None
    with ThreadPoolExecutor(6) as ex:
        gia = {s: c for s, c in ex.map(mot, [BTC] + ds) if c}
    if BTC not in gia:
        raise RuntimeError('Không lấy được giá BTC')
    return dict(luc=int(time.time()), gia_btc=gia[BTC][0][-1], duong=gia[BTC][0][-289:], coin={s: thay_doi(*c[:2]) for s, c in gia.items()}, k11={s: thay_doi_11(*c) for s, c in gia.items()})


def do_sau(so_lenh, muc=(0.2, 0.5, 1.0, 2.0)):
    """So lenh -> [(% quanh gia giua, tien mua, tien ban (USD))]; chi giu muc ma so lenh phu het ca hai phia."""
    mua, ban = [[(float(p), float(q)) for p, q in so_lenh[k]] for k in ('bids', 'asks')]
    g = (mua[0][0] + ban[0][0]) / 2
    phu = min(1 - mua[-1][0] / g, ban[-1][0] / g - 1) * 100
    return [(m, sum(p * q for p, q in mua if p >= g * (1 - m / 100)), sum(p * q for p, q in ban if p <= g * (1 + m / 100))) for m in muc if m <= phu]


def phai_sinh(sym, get=_get):
    """OI (coin) va long/short: nay, thay doi / gia tri 1h, 4h, 24h truoc; taker mua/ban 1h, 4h, 24h (theo khoi luong)."""
    q = '?symbol=%s&period=1h&limit=26' % sym
    oi = [float(k['sumOpenInterest']) for k in get('/futures/data/openInterestHist' + q)]
    nay = float(get('/fapi/v1/openInterest?symbol=' + sym)['openInterest'])
    ls = [float(k['longShortRatio']) for k in get('/futures/data/globalLongShortAccountRatio' + q)]
    top = [float(k['longShortRatio']) for k in get('/futures/data/topLongShortPositionRatio' + q)]
    tk = get('/futures/data/takerlongshortRatio' + q)
    lui = lambda v, n: v[-1 - n] if len(v) > n else None
    tl = lambda n: sum(float(k['buyVol']) for k in tk[-n:]) / max(sum(float(k['sellVol']) for k in tk[-n:]), 1e-9)
    return dict(oi=nay, oi_doi={n: (nay / oi[-n] - 1) * 100 if len(oi) >= n else None for n in (1, 4, 24)},
                ls=ls[-1], ls_cu={n: lui(ls, n) for n in (4, 24)}, top=top[-1], top_cu={n: lui(top, n) for n in (4, 24)},
                taker={n: tl(n) for n in (1, 4, 24)})


def etf(db=DB):
    """[(ngay phien My, trieu USD)] cu -> moi tu so lieu phan mem (chi phien da du so); [] neu khong co."""
    if not os.path.isfile(db):
        return []
    c = sqlite3.connect('file:%s?mode=ro' % db.replace('\\', '/'), uri=True, timeout=30)
    try:
        ds = c.execute("SELECT ts, value FROM series WHERE name='BTCUSDT:etf_flow' ORDER BY ts DESC LIMIT 30").fetchall()
    finally:
        c.close()
    return [(time.gmtime(t / 1000 - 86400), v) for t, v in reversed(ds)]


def thanh_ly(db=DB):
    """Cum thanh ly uoc luong gan nhat (mo hinh cua phan mem): {ten: (gia tri, ts)}."""
    if not os.path.isfile(db):
        return {}
    c = sqlite3.connect('file:%s?mode=ro' % db.replace('\\', '/'), uri=True, timeout=30)
    try:
        ra = {k: c.execute('SELECT value, ts FROM series WHERE name=? ORDER BY ts DESC LIMIT 1', ('BTCUSDT:' + k,)).fetchone() for k in ('liq_up_peak_px', 'liq_dn_peak_px')}
    finally:
        c.close()
    return {k: v for k, v in ra.items() if v and v[0] and v[1] > (time.time() - 6 * 3600) * 1000}


def muc_dong_tien(gia, coin_xem, get=_get, db=DB, kho=None):
    """Cac dong ve long/short, OI, thanh khoan, ETF. Moi phan tu bat loi: thieu 1 phan van bao cac phan khac.
    kho: dict (tuy chon) nhan so lieu tho cua tung phan lay duoc, cho bang tin HTML."""
    kho = {} if kho is None else kho
    so = lambda v, n=2: '–' if v is None else ('%.*f' % (n, v)).replace('.', ',').replace('-', '−')
    pt = lambda v: '–' if v is None else ('%+.1f%%' % v).replace('.', ',').replace('-', '−')
    d = []

    def phan(ten, ham):
        try:
            d.extend(ham())
        except Exception as e:      # noqa: BLE001
            d.append('%s: KHÔNG LẤY ĐƯỢC (%s)' % (ten, type(e).__name__))

    def btc():
        p = phai_sinh(BTC, get)
        fu = float(get('/fapi/v1/premiumIndex?symbol=' + BTC)['lastFundingRate']) * 100
        kho['btc'] = dict(p, funding=fu)
        return ['BTC OI: %s BTC (%s tỷ USD) | đổi 1h / 4h / 24h: %s / %s / %s | funding %s%%' % (
                    '{:,.0f}'.format(p['oi']).replace(',', '.'), so(p['oi'] * gia / 1e9), pt(p['oi_doi'][1]), pt(p['oi_doi'][4]), pt(p['oi_doi'][24]), so(fu, 4)),
                'BTC long/short đám đông: %s (4h trước %s, 24h trước %s) | top trader theo vị thế: %s (4h trước %s, 24h trước %s)' % (
                    so(p['ls']), so(p['ls_cu'][4]), so(p['ls_cu'][24]), so(p['top']), so(p['top_cu'][4]), so(p['top_cu'][24])),
                'BTC taker mua/bán 1h / 4h / 24h: %s' % ' / '.join(so(p['taker'][n]) for n in (1, 4, 24))]

    def coin():
        ra = []
        for s in coin_xem[:SO_PHAI_SINH]:
            p = phai_sinh(s, get)
            kho.setdefault('coin', {})[s] = p
            ra.append('%s: OI 24h %s, long/short %s (24h trước %s), taker 24h %s' % (s[:-4], pt(p['oi_doi'][24]), so(p['ls']), so(p['ls_cu'][24]), so(p['taker'][24])))
        return ['Phái sinh coin mạnh cả 5 khung: ' + '; '.join(ra)] if ra else []

    def tk():
        ra = []
        for ten, u in (('futures', '/fapi/v1/depth?symbol=BTCUSDT&limit=1000'), ('spot', SPOT + '/api/v3/depth?symbol=BTCUSDT&limit=5000')):
            m = do_sau(get(u))
            kho.setdefault('so_lenh', {})[ten] = m
            ra.append('BTC sổ lệnh %s (mua / bán, triệu USD): %s' % (ten, '; '.join('±%s%% %s / %s' % (so(a, 1), so(b / 1e6, 1), so(c / 1e6, 1)) for a, b, c in m) or 'phạm vi quá hẹp'))
        t = thanh_ly(db)
        if len(t) == 2:
            kho['thanh_ly'] = dict(long=t['liq_dn_peak_px'][0], short=t['liq_up_peak_px'][0])
            ra.append('Cụm thanh lý ƯỚC LƯỢNG (mô hình): long phía dưới %s, short phía trên %s' % tuple(
                '{:,.0f}'.format(t[k][0]).replace(',', '.') for k in ('liq_dn_peak_px', 'liq_up_peak_px')))
        return ra

    def quy():
        e = etf(db)
        if not e:
            return ['ETF BTC: chưa có số liệu']
        thang = [v for t, v in e if (t.tm_year, t.tm_mon) == (e[-1][0].tm_year, e[-1][0].tm_mon)]
        kho['etf'] = dict(phien=[(time.strftime('%d/%m', t), v) for t, v in e[-3:]], thang=sum(thang), so_thang=e[-1][0].tm_mon)
        return ['ETF BTC giao ngay (triệu USD): %s | 5 phiên %s | tháng %d: %s' % (
            ', '.join('%s %s' % (time.strftime('%d/%m', t), so(v, 1)) for t, v in e[-3:]), so(sum(v for _, v in e[-5:]), 1), e[-1][0].tm_mon, so(sum(thang), 1))]
    for ten, ham in (('BTC phái sinh', btc), ('Phái sinh coin', coin), ('Thanh khoản', tk), ('ETF', quy)):
        phan(ten, ham)
    return d


def bao_cao(x, truoc=None, n=8, dong_tien=None):
    pt = lambda v: '–' if v is None else ('%+.1f%%' % v).replace('.', ',').replace('-', '−')
    ten = lambda s: s[:-4]
    D = x['coin']
    bang, moi, dem = xep_hang(D)
    d = ['%s · BTC %s USD · so %d coin khối lượng lớn nhất Binance Futures' % (
        time.strftime('%H:%M %d/%m/%Y', time.localtime(x['luc'])), '{:,.0f}'.format(x['gia_btc']).replace(',', '.'), len(D) - 1)]
    for ma, nh, _ in KHUNG:
        d.append('%s | BTC %s | %d/%d coin mạnh hơn | %s' % (nh, pt(D[BTC][ma]), dem[ma][0], dem[ma][1],
                                                       ', '.join('%s %s' % (ten(s), pt(v)) for s, v, _ in bang[ma][:n]) or 'không có'))
    d.append('Mạnh hơn BTC ở CẢ 5 khung: ' + ('; '.join('%s (%s)' % (ten(s), ' / '.join(pt(D[s][k]) for k, _, _ in KHUNG)) for s in moi) or 'không có'))
    d.append('Coin lớn so với BTC (1h / 4h / 24h / 7d / 30d): ' + '; '.join(
        '%s %s' % (ten(s), ' / '.join(pt(D[s][k]) for k, _, _ in KHUNG)) for s in ('ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'XRPUSDT') if s in D))
    soc = [s for s in D if s != BTC and (D[s]['7d'] or 0) > SOC_7D]
    d.append('Tăng sốc (> %d%% / 7 ngày): %s' % (SOC_7D, ', '.join(ten(s) for s in soc) or 'không có'))
    if truoc:
        cu = set(truoc.get('ca_5', []))
        d.append('So với lần trước (%s): mới vào nhóm 5 khung: %s; rời nhóm: %s' % (
            time.strftime('%H:%M %d/%m', time.localtime(truoc['luc'])), ', '.join(ten(s) for s in moi if s not in cu) or 'không',
            ', '.join(ten(s) for s in sorted(cu - set(moi))) or 'không'))
    d += dong_tien or []
    d.append('Số liệu tham khảo, không phải khuyến nghị đầu tư.')
    return '\n'.join(d), moi


def _ghi(tep, d):
    tam = '%s.%d.tam' % (tep, os.getpid())
    with open(tam, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(tam, tep)


def doc_bang_tin(tep=None):
    try:
        with open(tep or TEP_BANG, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def lam(x=None):
    """Lay so lieu, luu trang thai + anh chup, tra van ban bao cao."""
    x = x or lay()
    truoc = None
    try:
        with open(TEP, encoding='utf-8') as f:
            truoc = json.load(f)
    except (OSError, ValueError):
        pass
    kho = {}
    s, moi = bao_cao(x, truoc, dong_tien=muc_dong_tien(x['gia_btc'], xep_hang(x['coin'])[1], kho=kho))
    cu = (truoc or {}).get('ca_5', [])
    _ghi(TEP_BANG, dict(x=x, dong_tien=kho, truoc=dict(luc=truoc['luc'], vao=[c for c in moi if c not in cu], roi=sorted(set(cu) - set(moi))) if truoc else None))
    _ghi(TEP, dict(luc=x['luc'], ca_5=moi))
    return s


def main(argv):
    if '--json' in argv:
        print(json.dumps(lay(), ensure_ascii=False))
        return
    print(lam())


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    main(sys.argv[1:])
