# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - BAO CAO PHAN TICH BTC DA THI TRUONG (01/01/2027), 12 muc theo mau anh Thanh gui.

Bam 1 lan: lay so lieu -> nhan dinh BTC (ghi nhat ky) -> Google AI viet doc lap + tra nguyen nhan -> 1 tep HTML.
  - Gia, futures: Binance. Quyen chon: Binance + Deribit. Thanh ly: chi san OKX. Vi mo: Yahoo Finance. ETF: so phan mem da luu (Farside).
  - Moi nguon tu bat loi: thieu thi ghi 'Chua co du lieu xac minh' va neu ly do o muc XII, khong doan.
  - Cau chu sinh theo quy tac co dinh tu so lieu; khong ghi xac suat kich ban vi chua co mo hinh kiem chung.
  - Tep da luu (reports/da_thi_truong/BTC-YYYYMMDD-XX.html + .json so lieu tho) khong bao gio bi sua lai.
Chay: _python\python.exe -X utf8 giao_dien\bao_cao_da_thi_truong.py [--khong_ai]
"""
import calendar, json, math, os, re, sys, threading, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from html import escape as e, unescape

import manh_hon_btc as M
import mau_infographic as MI
import nhan_dinh_coin as N

THU_MUC = os.path.join(N.GOC, 'reports', 'da_thi_truong')
TEP_DRIVE = 'BAO_CAO_BTC.md'
CHUA = 'Chưa có dữ liệu xác minh'
GIO, NGAY = N.GIO, 24 * N.GIO
KHUNG = (('15m', '15 phút'), ('1h', '1 giờ'), ('4h', '4 giờ'), ('12h', '12 giờ'), ('1d', '1 ngày'))
# kieu 'gia': Yahoo khong tra nen va gia dong truoc cua hop dong tuong lai khong khop phien -> chi ghi gia
VI_MO = (('^TNX', 'Lợi suất Mỹ 10 năm', 'diem'), ('DX-Y.NYB', 'USD/DXY', 'pt'), ('^GSPC', 'S&P 500', 'pt'), ('^VIX', 'VIX', 'pt'), ('CL=F', 'Dầu WTI', 'gia'), ('GC=F', 'Vàng', 'gia'))
FUT = dict(oi='openInterestHist', ls='globalLongShortAccountRatio', top_tk='topLongShortAccountRatio', top_vt='topLongShortPositionRatio', taker='takerlongshortRatio')
SO_TRANG_OKX = 80
CSS = MI.CSS + '''.pill.tt{background:#e6ebf3;color:#44546c}.bang td:first-child{font-weight:600}.bang{margin:8px 0}td,th{font-variant-numeric:tabular-nums}
body .kl,.price span{font-weight:700}a{color:#1d4fa8;overflow-wrap:anywhere}details summary{cursor:pointer;font-weight:700;margin:8px 0}'''
_KHOA = threading.Lock()


# ------------------------------------------------------------------ lay so lieu
def _mo(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=25) as r:
        return json.loads(r.read().decode('utf-8'))


def nho(get):
    """Moi dia chi chi goi 1 lan trong 1 bao cao: phan nhan dinh va cac muc dung chung dung mot bang so tho."""
    kho, khoa = {}, threading.Lock()

    def lay(u):
        with khoa:
            x = kho.setdefault(u, [threading.Lock(), None])
        with x[0]:
            if x[1] is None:
                x[1] = get(u)
            return x[1]
    return lay


def futures(get):
    return {k: get('/futures/data/%s?symbol=BTCUSDT&period=1h&limit=26' % v) for k, v in FUT.items()}


def funding(get):
    return [(int(x['fundingTime']), float(x['fundingRate']) * 100) for x in get('/fapi/v1/fundingRate?symbol=BTCUSDT&limit=21')]


def max_pain(ds):
    """Strike lam tong tien tra cho nguoi giu quyen chon nho nhat. ds: [(strike, 'C'/'P', oi)]"""
    if not any(q for _, _, q in ds):
        return None
    return min(sorted({k for k, _, _ in ds}), key=lambda s: sum(q * max(0, (s - k) if p == 'C' else (k - s)) for k, p, q in ds))


def _gop_oi(ds):
    z = {}
    for k, p, q in ds:
        z.setdefault(k, [0.0, 0.0])[p == 'P'] += q
    return dict(mp=max_pain(ds), tong=[sum(v[i] for v in z.values()) for i in (0, 1)], top=[[k, a, b] for k, (a, b) in sorted(z.items(), key=lambda x: -sum(x[1]))[:6]]) if z else None


def chon_ky(ds, now):
    """3 ky gan nhat + ky dau tien con tu 5, 12, 25 ngay. ds: {(ma YYMMDD, ms dao han)}"""
    ds = sorted((x for x in ds if x[1] - now > GIO / 2), key=lambda x: x[1])
    ra = ds[:3] + [x for n in (5, 12, 25) for x in [y for y in ds if y[1] - now >= n * NGAY][:1]]
    return sorted(set(ra), key=lambda x: x[1])


def _den(ma):
    return calendar.timegm((2000 + int(ma[:2]), int(ma[2:4]), int(ma[4:]), 8, 0, 0)) * 1000


def _f(v):
    try:
        v = float(v)
        return v if v > 0 else None
    except (TypeError, ValueError):
        return None


THANG = 'JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split()


def quyen_chon(mo, g, now, loi):
    """IV, gia chao ban, OI tung ky. Gia danh dau Binance bat buoc; phan khac thieu thi ghi vao loi."""
    mk = {x['symbol']: x for x in mo('https://eapi.binance.com/eapi/v1/mark') if x['symbol'].startswith('BTC-')}

    def thu(ten, ham, thieu):
        try:
            return ham()
        except Exception as x:      # noqa: BLE001 - thieu 1 nguon van co phan con lai
            loi.append((ten, str(x)))
            return thieu
    tk = thu('giá chào bán quyền chọn Binance', lambda: {x['symbol']: x for x in mo('https://eapi.binance.com/eapi/v1/ticker')}, {})
    der = {}
    for x in thu('OI quyền chọn Deribit', lambda: mo('https://www.deribit.com/api/v2/public/get_book_summary_by_currency?currency=BTC&kind=option')['result'], []):
        t = re.fullmatch(r'BTC-(\d{1,2})([A-Z]{3})(\d\d)-(\d+)-([CP])', x['instrument_name'])
        if t:
            der.setdefault('%s%02d%02d' % (t[3], THANG.index(t[2]) + 1, int(t[1])), []).append((int(t[4]), t[5], float(x['open_interest'] or 0)))
    ra = []
    for ma, den in chon_ky({(s.split('-')[1], _den(s.split('-')[1])) for s in mk}, now):
        T = (den - now) / 1000 / 31536000
        ks = sorted({int(s.split('-')[2]) for s in mk if s.split('-')[1] == ma})
        iv = {k: v for k in ks for v in [_f((mk.get('BTC-%s-%d-C' % (ma, k)) or mk.get('BTC-%s-%d-P' % (ma, k)))['markIV'])] if v}
        if not iv:
            continue
        atm = min(iv, key=lambda k: abs(k - g))
        bn = thu('OI quyền chọn Binance kỳ ' + ma, lambda: [(int(x['symbol'].split('-')[2]), x['symbol'][-1], float(x['sumOpenInterest'])) for x in
                 mo('https://eapi.binance.com/eapi/v1/openInterest?underlyingAsset=BTC&expiration=' + ma)], [])
        lech = []
        for d in (0.05, 0.10) if den - now >= NGAY else ():       # duoi 1 ngay: IV xa gia bi thoi phong, khong noi len gi
            b, m = min(iv, key=lambda k: abs(k - g * (1 - d))), min(iv, key=lambda k: abs(k - g * (1 + d)))
            if abs(b / g - 1 + d) <= 0.015 and abs(m / g - 1 - d) <= 0.015:           # khong co strike o khoang cach do thi bo
                lech.append(dict(d=d, ban=b, mua=m, iv_ban=iv[b] * 100, iv_mua=iv[m] * 100, chenh=(iv[b] - iv[m]) * 100))
        chao = lambda k, p: _f((tk.get('BTC-%s-%d-%s' % (ma, k, p)) or {}).get('askPrice'))
        hv = [dict(k=k, mua=chao(k, 'C'), ban=chao(k, 'P')) for k in sorted(sorted(ks, key=lambda k: abs(k - g))[:2])]
        s1 = iv[atm] * math.sqrt(T)
        ra.append(dict(ma=ma, den=den, con=den - now, atm=atm, iv=iv[atm] * 100, bien=g * s1, bien_pt=s1 * 100, lech=lech, hv=hv, bn=_gop_oi(bn), der=_gop_oi(der.get(ma, []))))
    if not ra:
        raise RuntimeError('không có kỳ đáo hạn nào dùng được')
    return ra


def thanh_ly(mo, now):
    """Thanh ly BTC-USDT tren OKX 24 gio qua, 6 khoang 4 gio. du=False: chua doc het 24 gio."""
    dau, ct = now - NGAY, float(mo('https://www.okx.com/api/v5/public/instruments?instType=SWAP&instId=BTC-USDT-SWAP')['data'][0]['ctVal'])
    o, sau, som, du = [[0.0, 0.0] for _ in range(6)], '', None, False
    for _ in range(SO_TRANG_OKX):
        r = mo('https://www.okx.com/api/v5/public/liquidation-orders?instType=SWAP&instFamily=BTC-USDT&state=filled&limit=100' + sau)
        if r.get('code') not in (None, '0'):
            raise RuntimeError('OKX: %s' % r.get('msg'))
        ds = [x for y in r.get('data') or [] for x in y['details']]
        if not ds:
            break
        for x in ds:
            t = int(x['ts'])
            if dau <= t <= now:
                short = x['posSide'] == 'short' or (x['posSide'] == 'net' and x['side'] == 'buy')
                o[min(5, int((t - dau) // (4 * GIO)))][short] += float(x['sz']) * ct * float(x['bkPx'])
        cu = min(int(x['ts']) for x in ds)
        if cu <= dau:
            som, du = dau, True
            break
        if cu == som:                                  # trang khong lui them duoc
            break
        som, sau = cu, '&after=%d' % cu
    if som is not None and som - dau <= GIO // 4:           # OKX chi giu khoang 24 gio: hut vai phut dau coi nhu du
        du = True
    if som is None:
        raise RuntimeError('OKX không trả bản ghi nào')
    return dict(o=[dict(tu=dau + i * 4 * GIO, den=dau + (i + 1) * 4 * GIO, long=a, short=b) for i, (a, b) in enumerate(o)], du=du, tu=som, long=sum(a for a, _ in o), short=sum(b for _, b in o))


# Ban do thanh ly UOC LUONG: cung gia dinh voi btcf/liqmap.py (va config.yaml), viet lai khong can numpy de chay tren may chu
DON_BAY, KY_QUY, BAN_RA_H, O = {5: 0.15, 10: 0.30, 25: 0.30, 50: 0.15, 100: 0.10}, 0.005, 168, 0.0025
DAI_TL = (0, 1, 2, 3, 5, 8)          # % quanh gia


def lich_su_oi(get):
    """OI theo gio khoang 30 ngay (Binance chi giu chung do). [(ms, OI coin)] cu -> moi."""
    u = '/futures/data/openInterestHist?symbol=BTCUSDT&period=1h&limit=500'
    b = get(u)
    a = get(u + '&endTime=%d' % (int(b[0]['timestamp']) - 1))
    return sorted({int(x['timestamp']): float(x['sumOpenInterest']) for x in a + b}.items())


def ban_do(oi, h1, g, oi_nay):
    """Uoc luong tien long / short se bi thanh ly theo khoang cach gia. OI tang = vi the moi o gia trung binh nen, chia theo taker, rai theo don bay gia dinh;
    gia cham muc nao thi xoa muc do; vi the cu dong dan, ban ra 7 ngay."""
    gio_oi, L, S, truoc, so_gio, giam = dict(oi), {}, {}, None, 0, 0.5 ** (1 / BAN_RA_H)
    o = lambda lnp: math.floor(lnp / O)
    for i, x in enumerate(h1):
        v = oi_nay if i == len(h1) - 1 else next((gio_oi[t] for t in (x['t'] + GIO, x['t'], x['t'] - GIO) if t in gio_oi), None)
        if v is None:
            continue
        thap, cao = o(math.log(x['l'])), o(math.log(x['h']))
        mat = sum(q for k, q in L.items() if k >= thap) + sum(q for k, q in S.items() if k <= cao)
        L, S = {k: q * giam for k, q in L.items() if k < thap}, {k: q * giam for k, q in S.items() if k > cao}
        if truoc is not None:
            them, ln, mua = v - truoc + mat, math.log((x['h'] + x['l'] + x['c']) / 3), x['mua'] / x['v'] if x['v'] else 0.5
            if them > 0:
                for db, w in DON_BAY.items():
                    a, b = o(ln + math.log(1 - 1 / db + KY_QUY)), o(ln + math.log(1 + 1 / db - KY_QUY))
                    L[a], S[b] = L.get(a, 0) + them * mua * w, S.get(b, 0) + them * (1 - mua) * w
            else:
                f = max(0.0, 1 + them / truoc)
                L, S = {k: q * f for k, q in L.items()}, {k: q * f for k, q in S.items()}
        truoc, so_gio = v, so_gio + 1
    if so_gio < 7 * 24:
        raise RuntimeError('lịch sử OI chỉ có %d giờ, chưa đủ 7 ngày' % so_gio)
    gc = lambda k: math.exp((k + 0.5) * O)
    long, short = [((1 - gc(k) / g) * 100, gc(k), q * g) for k, q in L.items() if gc(k) < g], [((gc(k) / g - 1) * 100, gc(k), q * g) for k, q in S.items() if gc(k) > g]
    cum = lambda ds: max(((q, p) for d, p, q in ds if 0.5 <= d <= 8 and q > 0), default=None)
    return dict(so_gio=so_gio, dai=[dict(tu=a, den=b, long=sum(q for d, _, q in long if a <= d < b), short=sum(q for d, _, q in short if a <= d < b)) for a, b in zip(DAI_TL, DAI_TL[1:])],
                cum_long=cum(long), cum_short=cum(short))


def so_lenh(get, mo, loi):
    """[(ten san, [(% quanh gia, tien dat mua, tien dat ban)])]. Moi san chi ghi muc ma so lenh lay ve phu het."""
    def okx():
        d = mo('https://www.okx.com/api/v5/market/books-full?instId=BTC-USDT-SWAP&sz=5000')['data'][0]
        ct = float(mo('https://www.okx.com/api/v5/public/instruments?instType=SWAP&instId=BTC-USDT-SWAP')['data'][0]['ctVal'])
        return {k: [(x[0], float(x[1]) * ct) for x in d[k]] for k in ('bids', 'asks')}
    ra = []
    for ten, ham in (('Binance futures', lambda: get('/fapi/v1/depth?symbol=BTCUSDT&limit=1000')), ('OKX futures', okx), ('Binance giao ngay', lambda: get('https://api.binance.com/api/v3/depth?symbol=BTCUSDT&limit=5000'))):
        try:
            ra.append((ten, M.do_sau(ham())))
        except Exception as x:      # noqa: BLE001
            loi.append(('sổ lệnh ' + ten, str(x)))
    return ra


def _yahoo(mo, ma, q):
    r = mo('https://query1.finance.yahoo.com/v8/finance/chart/%s?interval=%s&range=5d' % (urllib.parse.quote(ma), q))['chart']['result'][0]
    c = r['indicators']['quote'][0].get('close') or []
    return r['meta'], [(t * 1000, float(v)) for t, v in zip(r.get('timestamp') or [], c) if v is not None]


def vi_mo(mo, now, loi):
    """Gia phien gan nhat so voi phien truoc + chuoi 30 phut (moc = luc DONG nen) de so cung thoi diem voi BTC."""
    ra = []
    for ma, ten, kieu in VI_MO:
        try:
            mt, ngay = _yahoo(mo, ma, '1d')
            g = float(mt['regularMarketPrice'])
            x = dict(ma=ma, ten=ten, kieu=kieu, gia=g, luc=int(mt['regularMarketTime']) * 1000, doi=None, chuoi=[])
            if kieu != 'gia' and len(ngay) >= 2:
                x['doi'] = (g - ngay[-2][1]) * 100 if kieu == 'diem' else (g / ngay[-2][1] - 1) * 100
            x['mo_cua'] = int(((mt.get('currentTradingPeriod') or {}).get('regular') or {}).get('start') or 0) * 1000
            if kieu != 'gia':
                x['chuoi'] = [(t + GIO // 2, v) for t, v in _yahoo(mo, ma, '30m')[1] if t + GIO // 2 <= now]
            ra.append(x)
        except Exception as z:      # noqa: BLE001
            loi.append((ten, str(z)))
    return ra


def thu_thap(k, D, get, mo, etf):
    """So lieu ngoai phan nhan dinh. Phan loi -> None + (ten, ly do) trong 'loi'."""
    S = dict(loi=[])
    viec = dict(futures=('OI, long/short, taker chi tiết', lambda: futures(get)), funding=('lịch sử funding', lambda: funding(get)),
                qc=('quyền chọn Binance', lambda: quyen_chon(mo, k['gia'], k['luc'], S['loi'])), okx=('thanh lý OKX', lambda: thanh_ly(mo, k['luc'])),
                ban_do=('bản đồ thanh lý ước lượng', lambda: ban_do(lich_su_oi(get), D['1h'], k['gia'], k['phai_sinh']['oi'])), so_lenh=('sổ lệnh', lambda: so_lenh(get, mo, S['loi'])),
                vi_mo=('số liệu vĩ mô', lambda: vi_mo(mo, k['luc'], S['loi'])), etf=('dòng tiền ETF', lambda: [[calendar.timegm(t) * 1000, v] for t, v in etf()]))
    with ThreadPoolExecutor(6) as ex:
        f = {a: ex.submit(h) for a, (_, h) in viec.items()}
        for a, (ten, _) in viec.items():
            try:
                S[a] = f[a].result()
            except Exception as x:      # noqa: BLE001
                S[a] = None
                S['loi'].append((ten, '%s: %s' % (type(x).__name__, x)))
    return S


# ------------------------------------------------------------------ dinh dang
n, pt, gia, gio = N.so, N.pt, N.gia, N.gio


def ng(v):
    return '–' if v is None else '{:,.0f}'.format(v).replace(',', '.').replace('-', '−')


def bang(h, ds):
    return '<div class="bang"><table><tr>%s</tr>%s</table></div>' % (''.join('<th>%s</th>' % x for x in h), ''.join('<tr>%s</tr>' % ''.join('<td>%s</td>' % x for x in r) for r in ds))


def ul(*ds):
    return '<ul>%s</ul>' % ''.join('<li>%s</li>' % x for x in ds if x)


def mu(x):
    return '<p class="mu">%s</p>' % x


def p(x):
    return '<p>%s</p>' % x


def _vung(z):
    return gia(z['tu']) if z['tu'] == z['den'] else '%s–%s' % (gia(z['tu']), gia(z['den']))


def _ky(x):
    return gio(x['den'], '%d/%m')


def _trieu(v):
    return '%s triệu USD' % n(v / 1e6, 1)


def _mau(huong, chu):
    return '<b class="%s">%s</b>' % ('ok' if huong > 0 else 'er', chu)


def _co_dau(v, le=1):
    return '{:+,.{n}f}'.format(v, n=le).replace(',', '_').replace('.', ',').replace('_', '.').replace('-', '−') if round(v, le) else n(0, le)


def _doi_vm(x):
    if x['doi'] is None:
        return 'Chưa có số xác minh'
    return _co_dau(x['doi']) + ' điểm cơ bản' if x['kieu'] == 'diem' else pt(x['doi'], 2)


def _lien_ket(u, chu):
    return '<a href="%s" target="_blank" rel="noopener noreferrer">%s</a>' % (e(u, quote=True), e(chu)) if str(u).startswith('https://') else e(chu)


NHAN = {'t': '<span class="pill g">Tích cực</span>', 'x': '<span class="pill">Tiêu cực</span>', 'k': '<span class="pill tt">Trung tính</span>', '0': '<span class="pill tt">Thiếu số</span>'}


# ------------------------------------------------------------------ quy tac danh gia
def ky_chinh(qc):
    """Ky dung de doc strike: ky dau tien con tu 5 ngay (OI ky sat ngay qua mong), khong co thi ky xa nhat."""
    return next((x for x in qc if x['con'] >= 5 * NGAY), qc[-1]) if qc else None


NGUONG_VM = {'^TNX': (5, -1), 'DX-Y.NYB': (0.3, -1), '^GSPC': (0.5, 1)}          # muc doi dang ke, dau khi chi so tang


def cham_vi_mo(vm):
    """Loi suat / USD tang manh, co phieu My giam = bat loi cho tai san rui ro. Can it nhat 2 chi so. -> (ma, mo ta)"""
    ds = [x for x in vm or [] if x['ma'] in NGUONG_VM and x['doi'] is not None]
    if len(ds) < 2:
        return '0', CHUA
    d = sum(NGUONG_VM[x['ma']][1] * (1 if x['doi'] > 0 else -1) for x in ds if abs(x['doi']) >= NGUONG_VM[x['ma']][0])
    return 't' if d >= 2 else 'x' if d <= -2 else 'k', 'Phiên gần nhất: ' + ', '.join('%s %s' % (x['ten'], _doi_vm(x)) for x in ds)


def tin_hieu(k, S):
    """[(nhom, ket qua, ma danh gia)] theo nguong co dinh."""
    ra, xh, ps, d24 = [], k['xu_huong'], k['phai_sinh'], k['doi']['24h'] or 0
    co = [t for iv, t in KHUNG if xh.get(iv) and xh[iv]['huong'] > 0]
    ra.append(('Kỹ thuật', 'SuperTrend: %d/5 khung tăng%s' % (len(co), ' (%s)' % ', '.join(co) if co else ''), 't' if len(co) >= 4 else 'x' if len(co) <= 1 else 'k'))
    if ps:
        o, c, t = MI._lay(ps['oi_doi'], 24), MI._lay(ps['ls_cu'], 24), MI._lay(ps['taker'], 24)
        ra += [('OI Futures', '%s BTC, 24 giờ %s' % (ng(ps['oi']), pt(o)), '0' if o is None else ('t' if d24 > 0 else 'x') if o >= 3 and abs(d24) >= 1 else 'k'),
               ('Long/Short', '%s theo số tài khoản (24 giờ trước: %s)' % (n(ps['ls']), n(c)), 'x' if ps['ls'] > 2 and d24 < 0 else 't' if ps['ls'] < 0.8 and d24 > 0 else 'k'),
               ('Taker mua/bán', 'Mua/bán 24 giờ: %s' % n(t), 't' if t > 1.05 else 'x' if t < 0.95 else 'k')]
    else:
        ra += [(t, CHUA, '0') for t in ('OI Futures', 'Long/Short', 'Taker mua/bán')]
    fu = k['thong_tin']['funding']
    ra.append(('Funding', CHUA, '0') if fu is None else ('Funding', 'Tạm tính %s%% mỗi kỳ' % n(fu, 4), 'x' if fu >= 0.05 else 't' if fu <= -0.05 else 'k'))
    c = ky_chinh(S.get('qc'))
    if c and c['lech']:
        z = c['lech'][-1]
        ra.append(('Options IV', 'Kỳ %s, cách giá %d%%: quyền bán %s%%, quyền mua %s%%' % (_ky(c), z['d'] * 100, n(z['iv_ban'], 1), n(z['iv_mua'], 1)), 'x' if z['chenh'] >= 3 else 't' if z['chenh'] <= -3 else 'k'))
    else:
        ra.append(('Options IV', CHUA, '0'))
    s = '; '.join('%s: quyền mua %s, quyền bán %s BTC' % (ten, ng(c[ma]['tong'][0]), ng(c[ma]['tong'][1])) for ma, ten in (('bn', 'Binance'), ('der', 'Deribit')) if c and c[ma])
    ra.append(('Options OI', 'Kỳ %s. %s' % (_ky(c), s), 'k') if s else ('Options OI', CHUA, '0'))
    m, chu = cham_vi_mo(S.get('vi_mo'))
    ra.append(('Vĩ mô', e(chu), m))
    et = S.get('etf')
    ra.append(('ETF', 'Phiên %s: %s triệu USD' % (gio(et[-1][0], '%d/%m'), _co_dau(et[-1][1])), 't' if et[-1][1] >= 50 else 'x' if et[-1][1] <= -50 else 'k') if et else ('ETF', CHUA, '0'))
    return ra


def phien_etf_cho(now, co):
    """Phien My gan nhat da dong ma chua co so (0h UTC), None neu da du. Khong co lich nghi le My nen bao cao noi ro."""
    d = (now - 21 * GIO) // NGAY * NGAY
    while time.gmtime(d / 1000).tm_wday >= 5:
        d -= NGAY
    return d if not co or co[-1][0] < d else None


def nen_manh(h1, so=3):
    """Cac nen 1 gio manh nhat 24 gio qua, cu -> moi."""
    return sorted(sorted(h1[-24:], key=lambda x: -abs(x['c'] / x['o'] - 1))[:so], key=lambda x: x['t'])


def cung_luc(h1, vm, now):
    """[(luc, gia BTC, [gia tung thi truong])] quanh nen 1 gio BTC manh nhat. Khong co gia trong 45 phut truoc moc -> None (dong cua)."""
    t0, mo, ra = nen_manh(h1, 1)[0]['t'], {x['t']: x['o'] for x in h1}, []
    for t in range(t0 - GIO, t0 + 4 * GIO, GIO):
        if t in mo and t <= now:
            ra.append((t, mo[t], [next((v for m, v in reversed(x['chuoi']) if t - 45 * 60000 <= m <= t), None) for x in vm]))
    return ra


def cham_lai(cu, h1, now):
    """So 1 ban nhan dinh cu voi cac nen 1 gio da mo va dong sau do: kich ban nao kich hoat, toi moc chua. Khong sua ban cu."""
    ds = [x for x in h1 if x['t'] >= cu['luc'] and x['dong'] < now]
    ra = []
    for giam, ten, z, nguoc in ((True, 'Kịch bản giảm', cu['moc']['ht'], cu['moc']['kc']), (False, 'Kịch bản tăng', cu['moc']['kc'], cu['moc']['ht'])):
        if not z:
            ra.append((ten, 'Không có mốc', '–', 'Không chấm'))
            continue
        nut = z[0]['tu'] if giam else z[0]['den']
        dk = 'Đóng nến 1 giờ %s %s' % ('dưới' if giam else 'trên', gia(nut))
        i = next((i for i, x in enumerate(ds) if (x['c'] < nut if giam else x['c'] > nut)), None)
        if i is None:
            ra.append((ten, dk, 'Chưa nến 1 giờ nào đạt', 'Không kích hoạt'))
            continue
        sau, thuc = ds[i + 1:], 'Kích hoạt ở nến %s' % gio(ds[i]['t'])
        j = next((j for j, x in enumerate(sau) if nguoc and (x['c'] > nguoc[0]['tu'] if giam else x['c'] < nguoc[0]['den'])), None)
        sau = sau if j is None else sau[:j + 1]                                    # chi tinh tu sau nen xac nhan den luc het hieu luc
        if not sau:
            ra.append((ten, dk, thuc, 'Vừa kích hoạt, chưa có nến nào sau đó'))
            continue
        xa = min(x['l'] for x in sau) if giam else max(x['h'] for x in sau)
        thuc += ', sau đó %s %s' % ('thấp nhất' if giam else 'cao nhất', gia(xa)) + (', hết hiệu lực ở nến %s' % gio(sau[-1]['t']) if j is not None else '')
        if len(z) < 2:
            ra.append((ten, dk, thuc, 'Đã kích hoạt, không có mốc kế tiếp'))
            continue
        toi = xa <= z[1]['den'] if giam else xa >= z[1]['tu']
        ra.append((ten, dk + ', mốc kế tiếp ' + _vung(z[1]), thuc, 'Đúng, đã tới mốc' if toi else 'Sai, hết hiệu lực trước khi tới mốc' if j is not None else 'Đã kích hoạt, chưa tới mốc'))
    return ra


def trang_thai(k):
    return {'lan': 'Chưa rõ hướng, chờ xác nhận', 'tang': 'Nghiêng tăng, chưa qua kháng cự gần', 'giam': 'Nghiêng giảm, chưa thủng hỗ trợ gần'}[k['nghieng']]


def rui_ro(k, S, D):
    """[(yeu to, muc, ly do)] theo nguong co dinh."""
    sk = next((x for x in k['su_kien']['sap_toi'] if 'funding' not in x['ten'] and 'quyền chọn' not in x['ten']), None)
    manh = [x for x in S.get('vi_mo') or [] if x['ma'] in NGUONG_VM and x['doi'] is not None and abs(x['doi']) >= 2 * NGUONG_VM[x['ma']][0]]
    ly = '; '.join((['Phiên gần nhất biến động mạnh: ' + ', '.join('%s %s' % (e(x['ten']), _doi_vm(x)) for x in manh)] if manh else []) + ['Sự kiện kế tiếp: %s lúc %s' % (e(sk['ten']), gio(sk['t'])) if sk else 'Lịch của phần mềm không có sự kiện nào'])
    ra = [('Vĩ mô', 'Cao' if manh or sk and sk['con_gio'] <= 48 else 'Trung bình' if sk and sk['con_gio'] <= 168 else 'Thấp' if sk else 'Chưa rõ', ly)]
    ps = k['phai_sinh']
    a = ps['ls'] / (1 + ps['ls']) * 100 if ps else None
    ra.append(('Thanh lý', 'Cao' if max(a, 100 - a) >= 70 else 'Trung bình' if max(a, 100 - a) >= 60 else 'Thấp', '%s%% số tài khoản đang long' % n(a, 0)) if ps else ('Thanh lý', 'Chưa rõ', CHUA))
    v, cuoi_tuan = [z['v'] for z in D['1h'][:-1]], time.localtime(k['luc'] / 1000).tm_wday >= 5
    cu = [sum(v[-4 - 24 * i:len(v) - 24 * i]) for i in range(1, 31) if len(v) >= 4 + 24 * i]          # cung 4 gio do cua 30 ngay truoc
    if cu and sum(cu):
        tl = sum(v[-4:]) / (sum(cu) / len(cu))
        ra.append(('Thanh khoản', 'Cao' if tl < 0.6 else 'Trung bình' if tl < 0.9 or cuoi_tuan else 'Thấp', 'Khối lượng 4 giờ qua bằng %s%% trung bình cùng giờ của %d ngày trước%s' % (n(tl * 100, 0), len(cu), ', đang cuối tuần' if cuoi_tuan else '')))
    else:
        ra.append(('Thanh khoản', 'Chưa rõ', CHUA))
    q = (S.get('qc') or [None])[0]
    ra.append(('Quyền chọn', 'Trung bình' if q['con'] <= NGAY else 'Thấp', 'Kỳ gần nhất đáo hạn %s' % gio(q['den'])) if q else ('Quyền chọn', 'Chưa rõ', CHUA))
    return ra


# ------------------------------------------------------------------ 12 muc
def _muc1(k, S):
    x, th = k['xu_huong'], tin_hieu(k, S)
    h = lambda ds: ', '.join('%s %s' % (t, 'tăng' if x[iv]['huong'] > 0 else 'giảm') for iv, t in KHUNG if iv in ds and x.get(iv)) or CHUA
    d = [m for _, _, m in th]
    return ('<h3>1. Nhận định tổng quan</h3><p class="kl">%s</p>' % trang_thai(k)
            + ul('<b>Giá BTC:</b> %s USD, 24 giờ %s' % (gia(k['gia']), pt(k['doi']['24h'])), '<b>Ngắn hạn:</b> ' + h(('15m', '1h')), '<b>Trung hạn:</b> ' + h(('4h', '12h')), '<b>Xu hướng chính:</b> ' + h(('1d',)),
                 '<b>Điểm của phần mềm:</b> %s trên thang ±%s' % (_co_dau(k['diem']), n(k['toi_da'], 1)))
            + '<h3>2. Bảng tổng hợp tín hiệu</h3>' + bang(['Nhóm', 'Kết quả', 'Đánh giá'], [[a, b, NHAN[c]] for a, b, c in th])
            + '<div class="note">%d nhóm tích cực, %d tiêu cực, %d trung tính, %d thiếu số.%s Đánh giá theo ngưỡng cố định, không phải xác suất.</div>' % (
                d.count('t'), d.count('x'), d.count('k'), d.count('0'), ' Các nhóm trái chiều nhau.' if d.count('t') and d.count('x') else ''))


def _muc2(k, h1):
    v, x, tt, ve_ = h1[-24:], k['xu_huong'], k['thong_tin'], h1[-36:]
    s = '<h3>1. Diễn biến giá 24 giờ</h3><div class="chart">%s<div>Nến 1 giờ BTCUSDT vĩnh cửu trên Binance, từ %s đến %s. Nét đứt: kháng cự và hỗ trợ gần nhất, nếu nằm trong khung hình.</div></div>' % (
        MI.bieu_do([[z['t'], z['o'], z['h'], z['l'], z['c']] for z in ve_], k['moc']), gio(ve_[0]['t']), gio(ve_[-1]['t']))
    s += bang(['Chỉ tiêu', 'Giá trị'], [['Hiện tại', '%s USD' % gia(k['gia'])], ['Cao nhất 24 giờ', gia(tt['cao24'])], ['Thấp nhất 24 giờ', gia(tt['thap24'])], ['Biến động 24 giờ', pt(k['doi']['24h'])], ['Khối lượng 24 giờ', N.usd(tt['kl24'])]])
    s += ul('Đỉnh nằm ở nến %s, đáy ở nến %s.' % (gio(max(v, key=lambda z: z['h'])['t']), gio(min(v, key=lambda z: z['l'])['t'])),
            *('Nến %s: %s, khối lượng %s, giá cuối nến %s.' % (gio(z['t']), pt((z['c'] / z['o'] - 1) * 100), N.usd(z['v']), gia(z['c'])) for z in nen_manh(h1)))
    r = [[t, ng(a['st']), ng(a['ma7']), ng(a['ma25']), ng(k['ma60'].get(iv)), ng(a['ma99']), n(a['rsi6'], 0), n(a['rsi14'], 0), _mau(a['huong'], 'Tăng' if a['huong'] > 0 else 'Giảm')] for iv, t in KHUNG for a in [x.get(iv)] if a]
    s += '<h3>2. Đa khung thời gian</h3>' + bang(['Khung', 'SuperTrend', 'MA7', 'MA25', 'MA60', 'MA99', 'RSI6', 'RSI14', 'Hướng'], r) + mu('Kéo ngang bảng để xem đủ cột. Hướng lấy theo SuperTrend (10,3), gồm cả nến đang chạy.')
    h = {x[iv]['huong'] for iv, _ in KHUNG if x.get(iv)}
    return s + p('<b>Các khung trái chiều nhau</b>, chưa khung nào chiếm ưu thế rõ.' if len(h) > 1 else '<b>Các khung cùng chiều %s.</b>' % ('tăng' if h == {1} else 'giảm') if h else CHUA)


DONG_TIEN = {(1, 1): 'vị thế long mới', (1, -1): 'vị thế short đóng lại', (-1, 1): 'vị thế short mới', (-1, -1): 'vị thế long đóng hoặc bị thanh lý'}


def _muc3(k, S):
    f, ps, d24 = S.get('futures'), k['phai_sinh'], k['doi']['24h'] or 0
    s = '<h3>1. Open Interest</h3>'
    if f and ps:
        a, o = f['oi'][-24] if len(f['oi']) >= 24 else f['oi'][0], ps['oi']                # cung moc voi oi_doi[24] cua phan nhan dinh
        cu, cu_usd, moi = float(a['sumOpenInterest']), float(a['sumOpenInterestValue']), o * k['gia']
        c = (o / cu - 1) * 100
        s += bang(['Chỉ tiêu', gio(int(a['timestamp'])), 'Hiện tại', 'Đổi'], [['OI (BTC)', ng(cu), ng(o), pt(c)], ['OI (USD)', N.usd(cu_usd), N.usd(moi), pt((moi / cu_usd - 1) * 100)]])
        s += p('OI hoặc giá đổi ít, chưa nói lên dòng tiền mới.' if abs(c) < 1 or abs(d24) < 0.5 else '<b>Giá %s, OI %s:</b> nghiêng về %s. Đây là suy luận, OI không cho biết bên nào chủ động.' % (
            'tăng' if d24 > 0 else 'giảm', 'tăng' if c > 0 else 'giảm', DONG_TIEN[(1 if d24 > 0 else -1, 1 if c > 0 else -1)]))
    else:
        s += p(CHUA)
    s += '<h3>2. Long/Short</h3>'
    if f:
        r = []
        for m, t in (('ls', 'Mọi tài khoản (theo số tài khoản)'), ('top_tk', 'Nhóm hàng đầu (theo số tài khoản)'), ('top_vt', 'Nhóm hàng đầu (theo vị thế)')):
            z = [float(x['longShortRatio']) for x in f[m]]
            r.append([t, n(z[-25] if len(z) >= 25 else z[0]), n(z[-1]), '%s%% / %s%%' % (n(z[-1] / (1 + z[-1]) * 100, 0), n(100 / (1 + z[-1]), 0))])
        s += bang(['Loại', '24 giờ trước', 'Hiện tại', 'Long / Short'], r) + mu('Hai dòng đầu đếm số tài khoản, không phải số tiền.')
    else:
        s += p(CHUA)
    fu, t = S.get('funding'), k['thong_tin']['funding']
    s += '<h3>3. Funding</h3>' + ul('<b>Tạm tính kỳ này:</b> ' + (n(t, 4) + '%' if t is not None else CHUA),
                                    *(['<b>Kỳ trước (%s):</b> %s%%' % (gio(fu[-1][0]), n(fu[-1][1], 4)), '<b>Trung bình %d kỳ gần nhất:</b> %s%%' % (len(fu), n(sum(x[1] for x in fu) / len(fu), 4))] if fu else ['<b>Các kỳ trước:</b> ' + CHUA]))
    if t is not None:
        s += p('Gần 0, chi phí giữ vị thế không đáng kể.' if abs(t) < 0.02 else 'Bên %s đang trả phí cho bên %s.' % (('long', 'short') if t > 0 else ('short', 'long')))
    s += '<h3>4. Taker mua/bán (BTC)</h3>'
    if f:
        s += bang(['Giờ', 'Mua', 'Bán', 'Bên trội'], [[gio(int(x['timestamp']), '%H:%M'), ng(float(x['buyVol'])), ng(float(x['sellVol'])), _mau(1, 'Mua') if tl > 1.03 else _mau(-1, 'Bán') if tl < 0.97 else 'Cân bằng']
                                                      for x in f['taker'][-8:] for tl in [float(x['buyVol']) / max(float(x['sellVol']), 1e-9)]])
    else:
        s += p(CHUA)
    s += '<h3>5. Thanh lý</h3>'
    q = S.get('okx')
    if q:
        s += bang(['Khoảng giờ', 'Long bị thanh lý', 'Short bị thanh lý'], [['%s – %s' % (gio(x['tu']), gio(x['den'], '%H:%M')), _trieu(x['long']), _trieu(x['short'])] for x in q['o'] if x['den'] > q['tu']] + [['Tổng', '<b>%s</b>' % _trieu(q['long']), '<b>%s</b>' % _trieu(q['short'])]])
        s += mu('Chỉ là hợp đồng BTC-USDT trên sàn OKX, không phải toàn thị trường. Binance không công bố số này.' + ('' if q['du'] else ' Chỉ đọc được từ %s, trước đó thiếu số.' % gio(q['tu'])))
    else:
        s += p('Sàn OKX: ' + CHUA.lower() + '.')
    return s + p('<b>Tổng toàn thị trường:</b> ' + CHUA.lower() + '.') + _thanh_khoan(k, S)


def _lech(a, b, tren, duoi):
    """Cau so 2 phia; duoi 20% chenh lech coi la can."""
    return 'hai phía gần cân nhau' if max(a, b) < 1.2 * min(a, b) else tren if a > b else duoi


def _thanh_khoan(k, S):
    b, s = S.get('ban_do'), '<h3>6. Thanh khoản long/short: vùng thanh lý ước lượng</h3>'
    if b:
        lg, st = sum(x['long'] for x in b['dai'] if x['den'] <= 5), sum(x['short'] for x in b['dai'] if x['den'] <= 5)
        s += bang(['Cách giá', 'Long, phía dưới', 'Short, phía trên'], [['%d–%d%%' % (x['tu'], x['den']), '%s<br><small class="mu">%s–%s</small>' % (_trieu(x['long']), gia(k['gia'] * (1 - x['den'] / 100)), gia(k['gia'] * (1 - x['tu'] / 100))),
                                                                             '%s<br><small class="mu">%s–%s</small>' % (_trieu(x['short']), gia(k['gia'] * (1 + x['tu'] / 100)), gia(k['gia'] * (1 + x['den'] / 100)))] for x in b['dai']])
        if lg + st > 0:
            tl = lg / (lg + st) * 100
            s += '<div class="px" role="img" aria-label="Long %s%%, short %s%%"><i style="width:%.1f%%"></i></div><div class="px2"><span>Long %s%%</span> <span>Short %s%%</span></div>' % (n(tl, 0), n(100 - tl, 0), tl, n(tl, 0), n(100 - tl, 0))
            s += p('Trong ±5%%, %s.' % _lech(lg, st, '<b>phía long dày hơn</b>: giá giảm sẽ chạm nhiều mức thanh lý hơn giá tăng cùng quãng', '<b>phía short dày hơn</b>: giá tăng sẽ chạm nhiều mức thanh lý hơn giá giảm cùng quãng'))
        s += ul(*('<b>Cụm %s lớn nhất:</b> quanh %s (cách %s), khoảng %s' % (ten, gia(c[1]), pt((c[1] / k['gia'] - 1) * 100), _trieu(c[0])) for ten, c in (('long', b['cum_long']), ('short', b['cum_short'])) if c))
        s += mu('<b>Đây là ước lượng từ mô hình</b>, không phải vị thế thật: sàn không công bố giá vào và đòn bẩy của từng người. Số 0,0 nghĩa là giá gần đây đã quét qua khoảng đó. Tính từ OI Binance %s ngày gần nhất với đòn bẩy giả định 5x–100x. Phần mềm chưa có bằng chứng giá bị hút về các cụm này.' % n(b['so_gio'] / 24, 0))
    else:
        s += p(CHUA)
    s += '<h3>7. Thanh khoản sổ lệnh</h3>'
    ds = [x for x in S.get('so_lenh') or [] if x[1]]
    if not ds:
        return s + p(CHUA)
    s += bang(['Sàn', 'Quanh giá', 'Đặt mua', 'Đặt bán', 'Phía dày hơn'], [[ten, '±%s%%' % n(m, 1), _trieu(a), _trieu(c), _lech(a, c, _mau(1, 'Mua'), _mau(-1, 'Bán')).replace('hai phía gần cân nhau', 'Cân bằng')] for ten, z in ds for m, a, c in z])
    return s + mu('Ảnh chụp tại một thời điểm. Lệnh chờ có thể bị hủy bất cứ lúc nào, nên không coi là lực đỡ hay lực cản chắc chắn. Mỗi sàn chỉ ghi khoảng giá mà API công khai trả đủ.')


def _muc4(k, S):
    qc = S.get('qc')
    if not qc:
        return p(CHUA)
    con = lambda x: '%s giờ' % n(x['con'] / GIO, 0) if x['con'] < 3 * NGAY else '%s ngày' % n(x['con'] / NGAY, 1)
    s = '<h3>1. Tổng quan</h3>' + bang(['Đáo hạn 15:00', 'Còn lại', 'IV ATM', 'Biên 1 độ lệch chuẩn'], [[_ky(x), con(x), n(x['iv'], 1) + '%', '±%s%% (±%s USD)' % (n(x['bien_pt'], 1), ng(x['bien']))] for x in qc])
    s += mu('Biên là ước lượng theo P × IV × √T, không phải biên giá chắc chắn. IV lấy từ giá đánh dấu Binance.')
    r = [[_ky(x), '%d%%' % (z['d'] * 100), '%s: %s%%' % (ng(z['ban']), n(z['iv_ban'], 1)), '%s: %s%%' % (ng(z['mua']), n(z['iv_mua'], 1)), _co_dau(z['chenh']) + ' điểm'] for x in qc for z in x['lech']]
    s += '<h3>2. So sánh quyền mua và quyền bán</h3>' + (bang(['Đáo hạn', 'Cách giá', 'Quyền bán', 'Quyền mua', 'Bán − mua'], r) if r else p(CHUA))
    s += mu('Binance dùng cùng một IV cho hai quyền ở cùng strike, nên bảng so hai quyền cách giá gần bằng nhau. Chênh dương: thị trường trả thêm để phòng giá rơi.')
    c = ky_chinh(qc)
    s += '<h3>3. Options OI, đáo hạn %s</h3>' % _ky(c)
    for ma, ten in (('der', 'Deribit'), ('bn', 'Binance')):
        s += p('<b>%s (BTC)</b>' % ten) + (bang(['Strike', 'OI quyền mua', 'OI quyền bán', 'Tổng'], [[ng(a), ng(b), ng(d), ng(b + d)] for a, b, d in c[ma]['top']]) if c[ma] else p(CHUA))
    s += mu('6 strike có OI lớn nhất. OI không cho biết bên mua hay bên bán chủ động.')
    r = [[_ky(x), ng(z['k']), ng(z['mua']), ng(z['k'] + z['mua']) if z['mua'] else '–', ng(z['ban']), ng(z['k'] - z['ban']) if z['ban'] else '–'] for x in [y for y in qc if y['con'] > 12 * GIO][:3] for z in x['hv'] if z['mua'] or z['ban']]
    s += '<h3>4. Điểm hòa vốn khi mua quyền chọn</h3>' + (bang(['Đáo hạn', 'Strike', 'Giá quyền mua', 'Hòa vốn quyền mua', 'Giá quyền bán', 'Hòa vốn quyền bán'], r) + mu('Theo giá chào bán trên Binance, cho 1 BTC, chưa gồm phí.') if r else p(CHUA))
    a, b = qc[0], qc[-1]
    s += '<h3>5. Kỳ hạn của IV</h3>' + p('IV ATM kỳ %s là %s%%, kỳ %s là %s%%: %s.' % (_ky(a), n(a['iv'], 1), _ky(b), n(b['iv'], 1), 'gần ngang nhau' if abs(a['iv'] - b['iv']) < 2 else
                                               'thị trường kỳ vọng ngắn hạn yên hơn dài hạn' if a['iv'] < b['iv'] else 'thị trường kỳ vọng ngắn hạn biến động hơn dài hạn'))
    return s + '<h3>6. Max Pain</h3>' + bang(['Đáo hạn', 'Binance', 'Deribit', 'Giá hiện tại'], [[_ky(x), ng(x['bn']['mp']) if x['bn'] else '–', ng(x['der']['mp']) if x['der'] else '–', gia(k['gia'])] for x in qc]) + mu(
        'Phần mềm tự tính từ OI của từng sàn. Chỉ để tham khảo, không phải mục tiêu giá.')


def _muc5(k, S, h1):
    vm, s = S.get('vi_mo'), '<h3>1. Thị trường truyền thống</h3>'
    if vm:
        s += bang(['Chỉ số', 'Giá gần nhất', 'So với phiên trước', 'Lúc'], [[e(x['ten']), n(x['gia'], 2) + '%' if x['kieu'] == 'diem' else N.gia(x['gia']), _doi_vm(x), gio(x['luc'])] for x in vm])
        s += mu('Nguồn: Yahoo Finance. Ngoài giờ giao dịch thì đây là số của phiên đã đóng.')
        ds = [x for x in vm if x['chuoi']]
        if ds:
            s += '<h3>2. Cùng thời điểm với nến BTC mạnh nhất 24 giờ</h3>' + bang(['Lúc', 'BTC'] + [e(x['ten']) for x in ds], [[gio(t), gia(g)] + ['Đóng cửa' if v is None else n(v, 2) if v < 1000 else N.gia(v) for v in o] for t, g, o in cung_luc(h1, ds, k['luc'])])
            s += mu('Đi cùng giờ chưa đủ để kết luận bên này gây ra bên kia.')
    else:
        s += p(CHUA)
    et, cho = S.get('etf') or [], phien_etf_cho(k['luc'], S.get('etf'))
    s += '<h3>3. ETF Bitcoin giao ngay tại Mỹ</h3>' + bang(['Phiên', 'Dòng ròng (triệu USD)'], [[gio(t, '%d/%m'), _mau(v, _co_dau(v))] for t, v in et[-5:]]
                                                                + ([[gio(cho, '%d/%m'), 'Chưa có số, hoặc thị trường Mỹ nghỉ']] if cho else []) + ([['%d phiên gần nhất' % len(et[-20:]), _co_dau(sum(v for _, v in et[-20:]))]] if et else []))
    s += mu('Nguồn: Farside, phần mềm chỉ lưu phiên đã đủ số.') + '<h3>4. Nguyên nhân được báo nêu</h3>'
    nn = k.get('nguyen_nhan')
    if nn:
        s += p('<b>%s.</b> %s' % ('Có nguyên nhân được báo nêu' if nn['ket_luan'] == 'co' else 'Chưa rõ nguyên nhân', e(nn['tom_tat'])))
        y = [(z, nn['bai'][z['bai'] - 1]) for z in nn['y'] if z['khop'] and not z['cu'] and z['bai']]
        s += ul(*('%s Nguồn: %s, đăng %s.' % (e(z['noi_dung']), _lien_ket(b['url'], b['nguon']), gio(b['t'])) for z, b in y))
        m = nen_manh(h1, 1)[0]
        if y and all(b['t'] < m['t'] for _, b in y):           # bai dang truoc khong the giai thich cu chay sau do
            s += '<div class="note">Các bài trên đăng trước nến mạnh nhất 24 giờ qua (%s, %s), nên không giải thích được nến đó. Nguyên nhân của nến đó: chưa rõ.</div>' % (gio(m['t']), pt((m['c'] / m['o'] - 1) * 100))
        s += mu('Google AI đọc báo, phần mềm đã dò câu trích trong bài gốc. Claude chưa kiểm lại, chỉ nên coi là gợi ý.')
    else:
        s += p('Chưa rõ. ' + e(k.get('loi_nn') or 'Lần này không tra báo.'))
    tin = k['su_kien']['tin']
    return s + '<h3>5. Tin gần đây về Bitcoin</h3>' + (ul(*('%s: %s' % (gio(x['t']), _lien_ket(x['link'], x['tieu_de'] + (' – ' + x['nguon'] if x['nguon'] else ''))) for x in tin[:6])) + mu('Chỉ là tiêu đề báo, chưa kiểm chứng.') if tin else p(CHUA))


def _muc6(k, S):
    m = k['moc']
    dong = lambda ds, ten: [[_vung(z), ten + (' kế tiếp' if i else ' gần'), e(', '.join(z['nguon']))] for i, z in enumerate(ds)]
    s = bang(['Vùng giá', 'Vai trò', 'Căn cứ'], dong(m['kc'], 'Kháng cự')[::-1] + [['<b>%s</b>' % gia(k['gia']), '<b>Giá hiện tại</b>', gio(k['luc'])]] + dong(m['ht'], 'Hỗ trợ'))
    b = S.get('ban_do')
    if b and (b['cum_long'] or b['cum_short']):
        s += p('Cụm thanh lý ước lượng: %s. Chi tiết ở mục III.6.' % ', '.join('%s quanh %s' % (ten, gia(z[1])) for ten, z in (('long', b['cum_long']), ('short', b['cum_short'])) if z))
    c = ky_chinh(S.get('qc'))
    o = c and (c['der'] or c['bn'])
    return s + (p('Quyền chọn kỳ %s: quyền mua tập trung nhất ở %s, quyền bán tập trung nhất ở %s (%s).' % (_ky(c), ng(max(o['top'], key=lambda x: x[1])[0]), ng(max(o['top'], key=lambda x: x[2])[0]), 'Deribit' if c['der'] else 'Binance')) if o else '')


def _muc7(k, S, h1):
    if not k['kich_ban']:
        return p(CHUA)
    x, v = {z['ma']: z for z in k['kich_ban']}, [z['v'] for z in h1[-25:-1]]
    kl = '<b>Khối lượng:</b> nến xác nhận cao hơn trung bình 24 giờ (%s mỗi giờ) thì đáng tin hơn' % N.usd(sum(v) / len(v))
    q = next((z for z in S.get('qc') or [] if z['con'] > 12 * GIO), None)
    s = ''
    for i, (ma, ten, lop, them) in enumerate((('tang', 'Tăng', 'ok', [kl, '<b>OI, taker:</b> OI tăng cùng giá và bên mua trội nhiều giờ liền thì chắc hơn']),
                                              ('ngang', 'Đi ngang', '', ['<b>Đối chiếu quyền chọn:</b> biên 1 độ lệch chuẩn tới 15:00 %s là ±%s USD (ước lượng)' % (_ky(q), ng(q['bien'])) if q else '']),
                                              ('giam', 'Giảm', 'er', [kl, '<b>OI:</b> tăng thì nghiêng về short mới, giảm thì nghiêng về long đóng'])), 1):
        z = x[ma]
        s += '<h3 class="%s">Kịch bản %d: %s</h3>' % (lop, i, ten) + ul('<b>%s:</b> %s' % ('Điều kiện' if ma == 'ngang' else 'Xác nhận', z['dk']), *them, '' if ma == 'ngang' else '<b>Mốc kế tiếp:</b> ' + z['toi'], '<b>Hết hiệu lực:</b> ' + z['huy'])
    return s + mu('Không ghi xác suất cho các kịch bản vì chưa có mô hình kiểm chứng.')


def _muc8(k, S, D):
    x = {z['ma']: z for z in k['kich_ban']}
    s = bang(['Yếu tố', 'Mức rủi ro', 'Lý do'], [[a, '<b>%s</b>' % b, c] for a, b, c in rui_ro(k, S, D)])
    if k['canh_bao']:
        s += '<h3>Cần thận trọng</h3>' + ul(*(e(z) for z in k['canh_bao']))
    if x:
        s += '<h3>Cách đọc tín hiệu</h3>' + ul('<b>Số liệu nghiêng tăng khi:</b> ' + x['tang']['dk'], '<b>Số liệu nghiêng giảm khi:</b> ' + x['giam']['dk'], '<b>Chờ xác nhận khi:</b> giá còn ' + x['ngang']['dk'],
                                               '<b>Kém tin cậy khi:</b> khối lượng mỏng, tin vừa ra, hoặc các khung trái chiều')
    return s + '<h3>Nguyên tắc quản trị</h3>' + ul('Xác định mức vô hiệu trước khi vào lệnh.', 'Không đuổi giá.', 'Không tăng đòn bẩy khi dữ liệu mâu thuẫn.', 'Không suy hướng giá từ một chỉ báo đơn lẻ.')


CAN_XEM = (('funding', 'Phí dương hay âm'), ('CPI', 'So với dự báo'), ('FOMC', 'Quyết định và phát biểu'))


def _muc9(k, S):
    now, st = k['luc'], (k['xu_huong'].get('1d') or {}).get('st')
    ds = [(x['t'], e(x['ten']), next((v for m, v in CAN_XEM if m in x['ten']), '')) for x in k['su_kien']['sap_toi'] if 'quyền chọn' not in x['ten']]
    ds += [(x['den'], 'Quyền chọn BTC đáo hạn', 'Biến động và OI sau đáo hạn') for x in S.get('qc') or []]
    ds.append((now // NGAY * NGAY + NGAY, 'Đóng nến ngày', 'Giá so với SuperTrend ngày ' + ng(st) if st else ''))
    ds += [(x['mo_cua'], 'Chứng khoán Mỹ mở cửa', 'Lợi suất, USD, cổ phiếu') for x in S.get('vi_mo') or [] if x['ma'] == '^GSPC' and x['mo_cua'] > now]
    cho = phien_etf_cho(now, S.get('etf'))
    return bang(['Thời điểm', 'Sự kiện', 'Cần xem'], [[gio(t), a, b] for t, a, b in sorted(ds)] + ([['Khi có số', 'ETF phiên ' + gio(cho, '%d/%m'), 'Vào hay ra']] if cho else []))


def _muc10(k, S, D):
    x, a = {z['ma']: z for z in k['kich_ban']}, k.get('ai')
    cao = '; '.join('%s (%s)' % (z[0].lower(), z[2][0].lower() + z[2][1:]) for z in rui_ro(k, S, D) if z[1] == 'Cao')
    s = ul('<b>Trạng thái:</b> ' + trang_thai(k), '<b>Vùng quan trọng nhất:</b> ' + (' và '.join(_vung(z[0]) for z in (k['moc']['ht'], k['moc']['kc']) if z) or CHUA), '<b>Rủi ro mức cao:</b> ' + (cao or 'không có mục nào'),
           '<b>Cần xác nhận:</b> %s, hoặc %s' % (x['tang']['dk'], x['giam']['dk']) if x else '') + '<div class="note">%s</div>' % '<br>'.join(e(z) for z in k['ket_luan']) + '<h3>Ý kiến độc lập của Google AI</h3>'
    if not a:
        return s + p('Không có. ' + e(k.get('loi_ai') or 'Lần này không gọi Google AI.'))
    sai = a['ra']['khong_khop']
    return s + p('<b>%s</b> %s' % (e(k['doi_chieu']), 'Số không thấy trong số liệu gốc: %s.' % e(', '.join(sai)) if sai else 'Phần mềm không thấy số nào lệch số liệu gốc.')) + '<details><summary>Đọc bản viết của %s</summary>%s</details>' % (
        e(a['nguon']), ''.join(p(e(z)) for z in a['text'].splitlines() if z.strip())) + mu('Google AI nhận cùng bảng số giá và futures, không được biết kết luận của phần mềm, và không có số quyền chọn, vĩ mô.')


def _muc11(k, cu, h1):
    s, ten = '', lambda v: 'Chưa viết' if not v else 'Lẫn lộn' if v == 'lan' else 'Nghiêng ' + ('tăng' if v == 'tang' else 'giảm')
    for c in cu:
        h, tuoi, ai = (k['gia'] / c['gia'] - 1) * 100, (k['luc'] - c['luc']) / GIO, (c.get('ai') or {}).get('huong')
        cham = lambda v: 'Không chấm' if v not in ('tang', 'giam') else 'Giá gần như không đổi' if abs(h) < 0.1 else 'Đang đúng hướng' if (h > 0) == (v == 'tang') else 'Đang sai hướng'
        thuc = 'Giá %s sau %s giờ' % (pt(h), n(tuoi, 0))
        s += '<h3>Nhận định số %d (%s, giá %s)</h3>' % (c['id'], gio(c['luc']), gia(c['gia'])) + bang(['Nội dung', 'Dự báo', 'Thực tế', 'Đánh giá'], [
            ['Hướng, phần mềm', ten(c['nghieng']), thuc, cham(c['nghieng'])], ['Hướng, Google AI', ten(ai), thuc, cham(ai)]] + [list(z) for z in cham_lai(c, h1, k['luc'])]) + (mu('Chưa đủ 24 giờ nên chỉ là đánh giá tạm.') if tuoi < 24 else '')
    return (s or p('Chưa có bản nhận định BTC nào đủ 4 giờ để so.')) + mu('Bản cũ trong nhật ký được giữ nguyên. Kịch bản chấm theo nến 1 giờ đã đóng.')


def _muc12(k, S):
    loi = [(x, '') for x in k['thieu']] + S['loi']
    return ul('<b>Giờ chốt số:</b> %s, giờ Việt Nam.' % gio(k['luc'], '%H:%M %d/%m/%Y'), '<b>Giá, futures:</b> API công khai Binance. <b>Quyền chọn:</b> Binance, Deribit. <b>Thanh lý:</b> OKX. <b>Vĩ mô:</b> Yahoo Finance. <b>ETF:</b> Farside.',
              '<b>Không lấy được lần này:</b> ' + ('; '.join(e(a + (' (%s)' % b[:120] if b else '')) for a, b in loi) if loi else 'không có') + '.',
              '<b>Phần mềm chưa có nguồn:</b> tổng thanh lý toàn thị trường; mức đổi theo phiên của dầu và vàng; tin vĩ mô ngoài các bài nhắc tới Bitcoin.',
              '<b>Thực tế và suy luận:</b> các bảng số là số liệu, trừ vùng thanh lý (III.6) và biên 1 độ lệch chuẩn (IV.1) là ước lượng; câu có chữ "nghiêng về" là suy luận theo quy tắc.', 'Phần mềm tự lập báo cáo này, Claude chưa kiểm lại.', 'Báo cáo không chứa vị thế giao dịch của người dùng.')


def ve(k, S, D, cu, ma):
    """-> HTML day du."""
    h1 = D['1h']
    k = dict(k, ma60={iv: sum(x['c'] for x in D[iv][-60:]) / 60 if len(D[iv]) >= 60 else None for iv, _ in KHUNG})
    muc = [('I. Tóm tắt điều hành', _muc1(k, S)), ('II. Diễn biến giá và cấu trúc', _muc2(k, h1)), ('III. Futures: dòng tiền và đòn bẩy', _muc3(k, S)), ('IV. Options: quyền chọn', _muc4(k, S)),
           ('V. Vĩ mô và dòng tiền tổ chức', _muc5(k, S, h1)), ('VI. Các vùng giá quan trọng', _muc6(k, S)), ('VII. Kịch bản', _muc7(k, S, h1)), ('VIII. Rủi ro và cách đọc tín hiệu', _muc8(k, S, D)),
           ('IX. Lịch theo dõi (giờ Việt Nam)', _muc9(k, S)), ('X. Kết luận cuối cùng', _muc10(k, S, D)), ('XI. Đánh giá sau sự kiện', _muc11(k, cu, h1)), ('XII. Nguyên tắc dữ liệu', _muc12(k, S))]
    x = next((z['dk'] for z in k['kich_ban'] if z['ma'] == 'ngang'), '')
    return ('<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>%s</title><style>%s</style></head><body><div class="wrap">'
            '<header><div class="brand">BTC_FORECAST</div><h1>Báo cáo phân tích BTC đa thị trường</h1><div class="sub">Mã %s · Phiên bản V1.0 · Nhận định số %s</div><div class="time">Chốt số: %s (giờ Việt Nam)</div></header>'
            '<div class="prices"><div class="price"><small>Giá BTC tham chiếu</small><strong>%s</strong><span>24 giờ %s</span></div><div class="price"><small>Trạng thái</small><strong>%s</strong><span>%s</span></div></div>%s<footer>%s</footer></div></body></html>') % (
        'Báo cáo BTC đa thị trường ' + ma, CSS, ma, k['id'], gio(k['luc'], '%H:%M %d/%m/%Y'), gia(k['gia']), pt(k['doi']['24h']), {'lan': 'Chờ xác nhận', 'tang': 'Nghiêng tăng', 'giam': 'Nghiêng giảm'}[k['nghieng']],
        x.replace('giữ trong', 'Biên'), ''.join('<section><h2>%s</h2>%s</section>' % z for z in muc), N.MIEN_TRU)


def sang_md(h):
    """HTML bao cao -> Markdown cho NotebookLM: tieu de, danh sach; moi dong bang thanh 1 dong 'cot: gia tri'."""
    h = re.sub(r'(?s)^.*?<body>|<svg.*?</svg>|<footer>.*?</footer>', '', h)
    chu = lambda s: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', s.replace('<br>', ' '))).strip()

    def bg(m):
        ds = [[chu(c) for c in re.findall(r'(?s)<t[hd]>(.*?)</t[hd]>', r)] for r in re.findall(r'(?s)<tr>(.*?)</tr>', m[1])]
        return '\n\n' + '\n'.join('- %s: %s' % (r[0], '; '.join('%s: %s' % (a, b) if len(ds[0]) > 2 else b for a, b in zip(ds[0][1:], r[1:]) if b)) for r in ds[1:]) + '\n\n'
    h = re.sub(r'(?s)<table>(.*?)</table>', bg, h)
    for t, d in (('h1', '\n\n# %s\n\n'), ('h2', '\n\n## %s\n\n'), ('h3', '\n\n### %s\n\n'), ('li', '\n- %s')):
        h = re.sub(r'(?s)<%s\b[^>]*>(.*?)</%s>' % (t, t), lambda m: d % chu(m[1]), h)
    h = re.sub(r'</(p|div|ul|summary)>|</?strong>', '\n\n', h.replace('<br>', '\n\n'))
    dong = [re.sub(r'[ \t]+', ' ', x).strip() for x in unescape(re.sub(r'<[^>]+>', '', h)).splitlines()]
    return re.sub(r'\n{3,}', '\n\n', '\n'.join(dong)).strip() + '\n\n' + N.MIEN_TRU + '\n'


# ------------------------------------------------------------------ lap + luu
def ban_cu(i, now, db=None):
    """Ban nhan dinh BTC gan nhat da qua 4 gio va ban gan nhat da qua 24 gio."""
    ds, ra = [x for x in N.nhat_ky(N.BTC, db)['ds'] if x['id'] != i], []
    for h in (4, 24):
        x = next((x['id'] for x in ds if now - x['luc'] >= h * GIO), None)
        if x and x not in ra:
            ra.append(x)
    return [N.xem(x, db) for x in ra]


def ma_moi(luc, muc):
    d = 'BTC-' + gio(luc, '%Y%m%d')
    so = [int(m[1]) for m in (re.fullmatch(re.escape(d) + r'-(\d+)\.(?:html|json)', x) for x in os.listdir(muc)) if m]
    return '%s-%02d' % (d, max(so or [0]) + 1)


def lap(ai=True, buoc=lambda s: None, get=M._get, mo=_mo, tin=N.lay_tin, etf=M.etf, db=None, muc=None, viec_ai=None, drive=True):
    """Lap 1 bao cao moi -> dict thong tin (khong gom so lieu tho). viec_ai: {'loi_ai': ham(id, db), 'loi_nn': ham(id, db)} cho kiem thu."""
    muc = muc or THU_MUC
    with _KHOA:
        os.makedirs(muc, exist_ok=True)
        buoc('Đang lấy giá và futures từ Binance')
        get = nho(get)
        D = N.lay(N.BTC, get, tin)
        k = N.nhan_dinh(D)
        i, loi = N.luu(k, db), {}
        buoc('Đang lấy quyền chọn, thanh lý, vĩ mô' + (' và chờ Google AI viết độc lập' if ai else ''))
        if ai and viec_ai is None:
            import nguyen_nhan as NN
            viec_ai = dict(loi_ai=N.lam_ai, loi_nn=NN.lam)

        def thu(ma, ham):
            try:
                ham(i, db)
            except Exception as x:      # noqa: BLE001 - Google AI loi thi phan so lieu van ra, loi hien trong bao cao
                loi[ma] = 'Google AI lỗi: %s' % x
        with ThreadPoolExecutor(2) as ex:                  # Google AI va cac nguon so chay song song, khong biet ket qua cua nhau
            f = [ex.submit(thu, *x) for x in viec_ai.items()] if ai else []
            S = thu_thap(k, D, get, mo, etf)
            for x in f:
                x.result()
        buoc('Đang dựng báo cáo')
        moi, ma = dict(N.xem(i, db), **loi), ma_moi(k['luc'], muc)
        h = ve(moi, S, D, ban_cu(i, k['luc'], db), ma)
        tt = dict(ma=ma, luc=k['luc'], gia=k['gia'], nghieng=k['nghieng'], id=i, ai=bool(moi['ai']), loi=k['thieu'] + [a for a, _ in S['loi']] + sorted(set(loi.values())))
        for duoi, chu in (('.html', h), ('.json', json.dumps(dict(tt, so_lieu=S), ensure_ascii=False))):
            with open(os.path.join(muc, ma + duoi), 'x', encoding='utf-8') as t:      # 'x': khong bao gio ghi de bao cao cu
                t.write(chu)
        if drive:
            import ho_so_coin as HS
            HS.tu_luu(i, db)
            if HS.thu_muc() and not HS.luu_tep(TEP_DRIVE, lambda: sang_md(h)):
                tt['loi_drive'] = 'Chưa ghi được lên Google Drive cho NotebookLM'
        return tt


def danh_sach(muc=None):
    muc, ra = muc or THU_MUC, []
    for t in os.listdir(muc) if os.path.isdir(muc) else []:
        m = re.fullmatch(r'(BTC-\d{8}-\d{2,3})\.html', t)
        if not m:
            continue
        x = dict(ma=m[1], luc=int(os.path.getmtime(os.path.join(muc, t)) * 1000), gia=None, nghieng=None, ai=False, loi=[], id=None)
        try:
            with open(os.path.join(muc, m[1] + '.json'), encoding='utf-8') as f:
                j = json.load(f)
            x.update({c: j[c] for c in x if c in j})
        except (OSError, ValueError):      # ban dung tay khong co so lieu kem
            pass
        ra.append(x)
    return sorted(ra, key=lambda x: -x['luc'])


def doc(ma, muc=None):
    if not re.fullmatch(r'BTC-\d{8}-\d{2,3}', str(ma or '')):
        raise ValueError('Mã báo cáo không hợp lệ')
    try:
        with open(os.path.join(muc or THU_MUC, ma + '.html'), 'rb') as f:
            return f.read()
    except FileNotFoundError:
        raise ValueError('Không tìm thấy báo cáo %s' % ma) from None


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if set(sys.argv[1:]) - {'--khong_ai'}:
        sys.exit(__doc__)
    print(json.dumps(lap('--khong_ai' not in sys.argv, lambda s: print(s, file=sys.stderr)), ensure_ascii=False))
