# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - INFOGRAPHIC 1 COIN (30/12/2026): 1 tep HTML doc lap, xem tot tren dien thoai.

Giao dien theo mau anh Thanh chon (docs/mau_infographic_nhan_dinh.html): nen xanh dam, 2 o gia, cac khoi trang tieu de xanh tim.
Khac mau goc: moi so lay tu ban nhan dinh da luu, bieu do la NEN THAT cua Binance (khong ve minh hoa), co ghi gio lay so lieu.
31/12/2026 them 2 the nhu trang Nhan dinh coin: nen coin so voi BTC (12 gio) va nen 4 gio dang chay.
Ca hai chi dung so lieu TOI LUC NHAN DINH (endTime), khong lay gia ve sau, de tep xuat lai luc nao cung giong nhau.
"""
import math, time
from html import escape as e

import doan_nen_4h as D4
import nen_cap_btc as NC
import nhan_dinh_coin as N

CSS = '''
:root{--panel2:#f7faff;--ink:#101b2d;--muted:#55657d;--cyan:#39e4d2;--line:#d9e3f1}
*{box-sizing:border-box}body{margin:0;background:#07152c linear-gradient(150deg,#061329,#10284b 55%,#061329);font-family:Arial,Helvetica,sans-serif;color:#fff}
.wrap{width:min(100%,760px);margin:auto;padding:14px}header{text-align:center;padding:14px 8px 18px}
.brand{font-weight:800;letter-spacing:2px;color:var(--cyan);font-size:13px}h1{font-size:clamp(25px,6vw,42px);line-height:1.12;margin:9px 0}
.sub{font-size:15px;line-height:1.5;color:#e7eef9}.time{display:inline-block;margin-top:10px;padding:7px 13px;border:1px solid #8298bd;border-radius:12px;font-weight:700}
.prices{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:0 0 12px}.price{background:#17263c;border:2px solid #7f93b3;border-radius:15px;padding:13px}
.price.er,.price.ok{color:#fff}.price.er{border-color:#e68a9b}.price.ok{border-color:#5fc9a0}.price small{display:block;color:#cbd7e8;font-weight:700}.price strong{font-size:clamp(23px,5vw,34px);display:block;margin:3px 0}
.price span{font-weight:800}.price.er span{color:#ff7a87}.price.ok span{color:#4fe0a6}
section{background:var(--panel2);color:var(--ink);border-radius:18px;padding:16px;margin:12px 0;border:1px solid #b8c9e1}
h2{font-size:19px;margin:0 0 13px;color:#fff;background:linear-gradient(90deg,#102d5b,#34217d);padding:10px 13px;border-radius:11px}h3{font-size:16px;margin:14px 0 7px}
p,li{line-height:1.48}p{margin:7px 0}ul{padding-left:20px;margin:7px 0}li{margin:4px 0}
.chart{background:#0a1a30;border-radius:13px;padding:10px;color:#fff}.chart svg{width:100%;height:auto;display:block}.chart div{font-size:13px;color:#cbd7e8;line-height:1.45}
.note{background:#fff4c8;border-left:5px solid #e9b928;padding:10px 12px;border-radius:9px;margin-top:10px;line-height:1.48}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}.metric{background:#edf3fb;border:1px solid var(--line);padding:10px;border-radius:11px}
.metric b.n{display:block;font-size:20px;margin:4px 0}.metric small{color:var(--muted);line-height:1.4}.metric h3{margin:6px 0}
section .er{color:#c92137}section .ok{color:#087d50}.mu{color:var(--muted)}
.bang{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px}th,td{padding:9px 7px;border:1px solid #d4deeb;text-align:left}th{background:#e8eff9}
.px{display:flex;height:12px;border-radius:6px;overflow:hidden;background:#d8364b;margin:10px 0 4px}.px i{background:#1aa36f;border-right:2px solid #fff}.px2{display:flex;justify-content:space-between;font-size:13px}
.kl{font-size:20px;font-weight:800;margin:4px 0 2px}
.pill{display:inline-block;padding:4px 8px;border-radius:20px;background:#ffe2e6;color:#b51f35;font-weight:700;font-size:12px}.pill.g{background:#d9f6e9;color:#087d50}
footer{text-align:center;color:#c6d2e4;font-size:12px;line-height:1.5;padding:12px}
@media(max-width:520px){.wrap{padding:9px}.prices{gap:7px}.price{padding:10px}section{padding:12px}h2{font-size:17px}table{font-size:13px}th,td{padding:7px 5px}.cot{grid-template-columns:1fr}}
@media print{body{-webkit-print-color-adjust:exact;print-color-adjust:exact}section{break-inside:avoid}}
'''
TEN_NGAN = {'tang': 'NGHIÊNG TĂNG', 'giam': 'NGHIÊNG GIẢM', 'lan': 'CHƯA RÕ HƯỚNG'}
KHUNG_SS = [('24h', '24 giờ'), ('7d', '7 ngày'), ('30d', '30 ngày')]


def _lop(v):
    return '' if not v else 'ok' if v > 0 else 'er'


def _pt(v, n=1):
    return '<span class="%s">%s</span>' % (_lop(v), N.pt(v, n))


def _lay(d, k):
    """Khoa so nguyen doi thanh chuoi sau khi luu JSON."""
    return d.get(str(k), d.get(k))


def tieu_de(k):
    s = '%s %s' % (k['ten'], TEN_NGAN[k['nghieng']])
    h = (k['hon'] or {}).get('7d')
    if h is not None and abs(h) >= 3:
        s += ', %s BTC TRONG 7 NGÀY' % ('MẠNH HƠN' if h > 0 else 'YẾU HƠN')
    return s


def ti(v):
    """Ti so nho (gia coin / gia BTC): giu khoang 4 chu so co nghia, vd 0,00001156."""
    if not v:
        return '–'
    return ('%.*f' % (max(2, min(10, 3 - math.floor(math.log10(abs(v))))), v)).replace('.', ',')


def bieu_do(nen, moc, ma=None, dd=N.gia):
    """nen: [[t, mo, cao, thap, dong]] cu -> moi. Nen that; duong net dut = ho tro / khang cu gan nhat neu nam trong khung hinh;
    ma: trung binh dong (cung do dai, None = chua du nen) ve net vang; dd: ham dinh dang gia."""
    if len(nen) < 5:
        return '<div>Không có dữ liệu nến để vẽ.</div>'
    cao, thap = max(x[2] for x in nen), min(x[3] for x in nen)
    W, H, T, D = 420, 250, 14, 28                   # rong, cao, le tren / duoi
    P = max(66, 9 * max(len(dd(cao)), len(dd(thap))) + 8)   # cot gia rong theo do dai nhan
    le = (cao - thap or cao * 0.01) * 0.06
    lo, hi = thap - le, cao + le
    y = lambda v: T + (hi - v) / (hi - lo) * (H - T - D)
    b = (W - P) / len(nen)
    s = ['<svg viewBox="0 0 %d %d" role="img" aria-label="Biểu đồ nến, cao nhất %s, thấp nhất %s, giá cuối %s">' % (W, H, dd(cao), dd(thap), dd(nen[-1][4]))]
    for i in range(5):
        v = lo + (hi - lo) * i / 4
        s.append('<path d="M0 %.1fH%d" stroke="#29415f"/>' % (y(v), W - P))
    for z, m in ((moc['kc'], '#ff8a96'), (moc['ht'], '#4fe0a6')) if moc else ():
        for q in z[:1]:
            v = q['tu'] if m == '#ff8a96' else q['den']
            if lo <= v <= hi:
                s.append('<path d="M0 %.1fH%d" stroke="%s" stroke-dasharray="5 4"/>' % (y(v), W - P, m))
    for i, (_, o, h, l, c) in enumerate(nen):
        x, m = (i + 0.5) * b, '#2ebd85' if c >= o else '#ff596c'
        s.append('<path d="M%.1f %.1fV%.1f" stroke="%s"/><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (x, y(h), y(l), m, x - b * 0.34, y(max(o, c)), b * 0.68, max(1.2, abs(y(o) - y(c))), m))
    d, but = [], False                                # but = dang ve lien; diem thieu / ngoai khung hinh thi nhac but
    for i, v in enumerate(ma or []):
        if v is None or not lo <= v <= hi:
            but = False
            continue
        d.append('%s%.1f %.1f' % ('L' if but else 'M', (i + 0.5) * b, y(v)))
        but = True
    d = ' '.join(d)
    if d:
        s.append('<path d="%s" fill="none" stroke="#ffd84d" stroke-width="1.6"/>' % d)
    chu = []                                          # nhan gia: gia cuoi uu tien, bo nhan bi de len nhau
    for v, m in ((nen[-1][4], '#ffd84d'), (cao, '#fff'), (thap, '#fff')):
        if all(abs(y(v) - y(u)) >= 14 for u in chu):
            chu.append(v)
            s.append('<text x="%d" y="%.1f" fill="%s" font-size="14" font-weight="700">%s</text>' % (W - P + 6, y(v) + 4, m, dd(v)))
    for f in (0, 0.36, 0.72):
        i = int(f * len(nen))
        s.append('<text x="%.1f" y="%d" fill="#cbd7e8" font-size="12">%s</text>' % (i * b + 2, H - 8, N.gio(nen[i][0], '%d/%m' if len(nen) > 1 and nen[1][0] - nen[0][0] >= 12 * N.GIO else '%H:%M %d/%m')))
    return ''.join(s) + '</svg>'


def _nen(k):
    ds = []
    for iv, ten, _ in N.KHUNG_NEN:
        n = k['nen'].get(iv)
        if not n:
            continue
        cau = []
        for m in n['mau'][:2]:
            c = '<b>%s</b> (%s, %s)' % (e(m['ten']), {1: 'tăng', -1: 'giảm', 0: 'trung tính'}[m['huong']], N.gio(m['t'], '%d/%m' if iv == '1d' else '%H:%M %d/%m'))
            if m['huong']:
                c += ': ' + e(m['ten_tt'])
                if m['do']:
                    c += '; lịch sử %d lần, %s' % (m['do']['n'], e(m['do']['chu']))
            cau.append(c + '.')
        if not cau:
            cau.append('3 nến gần nhất không tạo mẫu nào.')
        q = n['ke_tiep']
        if q and q['p'] is not None:
            cau.append('Nến kế tiếp xanh %s%% (bình thường %s%%, %d lần): <b>%s</b>.' % (N.so(q['p'], 0), N.so(q['p0'], 0), q['n'], e(q['chu'])))
        ds.append('<h3>Nến %s</h3><ul>%s</ul>' % (ten.lower(), ''.join('<li>%s</li>' % c for c in cau)))
    hang = ''
    for iv, ten in N.KHUNG_DEM:
        d = k['dem'].get(iv)
        if d:
            z = {x['n']: x for x in d['dem']}
            o = lambda n: '%d / %d' % (z[n]['xanh'], z[n]['do']) if n in z else '–'
            hang += '<tr><td>%s</td><td>%s</td><td>%s</td><td class="%s">%d %s</td></tr>' % (ten, o(10), o(30), _lop(d['chuoi']), abs(d['chuoi']), 'xanh' if d['chuoi'] > 0 else 'đỏ')
    return ''.join(ds) + '<h3>Đếm nến xanh / đỏ</h3><div class="bang"><table><thead><tr><th>Khung</th><th>10 nến</th><th>30 nến</th><th>Đang liên tiếp</th></tr></thead><tbody>%s</tbody></table></div>' % hang


def _o(nhan, so, chu='', lop=''):
    return '<div class="metric"><small>%s</small><b class="n %s">%s</b><small>%s</small></div>' % (nhan, lop, so, chu)


def _dong_tien(k):
    p, t = k['phai_sinh'], k['thong_tin']
    ds = []
    if p:
        o4, o24 = _lay(p['oi_doi'], 4), _lay(p['oi_doi'], 24)
        ds.append(_o('OI · 24 giờ', N.pt(o24), '4 giờ: %s' % N.pt(o4), _lop(o24)))
    f = t['funding']
    if f is not None:
        ds.append(_o('Funding', N.so(f, 4) + '%', 'Bên short đang trả phí.' if f < 0 else 'Bên long đang trả phí.' if f > 0 else '', _lop(f)))
    if p:
        tk = _lay(p['taker'], 24)
        ds.append(_o('Long/short đám đông', N.so(p['ls']), '24 giờ trước: %s' % N.so(_lay(p['ls_cu'], 24))))
        ds.append(_o('Top trader (vị thế)', N.so(p['top']), '24 giờ trước: %s' % N.so(_lay(p['top_cu'], 24))))
        ds.append(_o('Mua / bán chủ động 24 giờ', N.so(tk), 'Bên mua nhỉnh hơn.' if tk > 1.05 else 'Bên bán nhỉnh hơn.' if tk < 0.95 else 'Gần cân bằng.', 'ok' if tk > 1.05 else 'er' if tk < 0.95 else ''))
    if k.get('so_lenh'):
        m, a, b = k['so_lenh'][-1]
        ds.append(_o('Sổ lệnh ±%s%% (triệu USD)' % N.so(m, 1), '%s / %s' % (N.so(a / 1e6, 1), N.so(b / 1e6, 1)), 'Mua / bán đang chờ.'))
    return '<div class="grid">%s</div>' % ''.join(ds) if ds else '<p>Không lấy được số liệu dòng tiền.</p>'


def _moc(k):
    v = lambda z: N.gia(z['tu']) if z['tu'] == z['den'] else '%s – %s' % (N.gia(z['tu']), N.gia(z['den']))
    o = lambda ten, lop, ds, pill: '<div class="metric"><span class="pill %s">%s</span>%s</div>' % (pill, ten, ''.join('<h3 class="%s">%s</h3><small>%s</small>' % (lop, v(z), e(', '.join(z['nguon']))) for z in ds) or '<p>Chưa có mốc gần.</p>')
    h = '<div class="grid cot">%s%s</div>' % (o('KHÁNG CỰ', 'er', k['moc']['kc'], ''), o('HỖ TRỢ', 'ok', k['moc']['ht'], 'g'))
    if k['kich_ban']:
        h += '<h3>Kịch bản</h3><div class="bang"><table><thead><tr><th>Kịch bản</th><th>Điều kiện</th><th>Vùng kế tiếp</th><th>Hết hiệu lực</th></tr></thead><tbody>%s</tbody></table></div>' % ''.join(
            '<tr><td class="%s"><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td></tr>' % ({'tang': 'ok', 'giam': 'er'}.get(x['ma'], ''), e(x['ten']), e(x['dk']), e(x['toi']), e(x['huy'])) for x in k['kich_ban'])
    return h


def _su_kien(k):
    s = k['su_kien']
    ng = lambda x: x.get('khung') == 'Ngày'
    h = '<h3>Biến động lớn</h3><ul>%s</ul>' % ''.join('<li>Nến %s %s: %s%s, khối lượng %s lần trung bình.</li>' % (
        x['khung'].lower(), N.gio(x['t'], '%d/%m' if ng(x) else '%H:%M %d/%m'), _pt(x['doi']), '' if x['btc'] is None else ' (BTC %s)' % N.pt(x['btc']), N.so(x['kl'], 1)) for x in s['bien_co'][:5]) if s['bien_co'] else ''
    if s['tin']:
        h += '<h3>Tin gần đây</h3><ul>%s</ul><p class="mu" style="font-size:13px">Tiêu đề tự động từ Google News, Telegram, trang phân tích và blog cá nhân, chưa kiểm chứng.</p>' % ''.join('<li>%s <span class="mu">(%s, %s)</span></li>' % (e(x['tieu_de']), e(x['nguon']), N.gio(x['t'], '%d/%m')) for x in s['tin'][:5])
    h = _nguyen_nhan(k) + h
    st = [x for x in s['sap_toi'] if 'funding' not in x['ten']][:4]
    return h + ('<h3>Sắp tới</h3><ul>%s</ul>' % ''.join('<li><b>%s</b>: %s</li>' % (e(x['ten']), N.gio(x['t'])) for x in st) if st else '')


def _nguyen_nhan(k):
    n = k.get('nguyen_nhan')
    if not n:
        return ''
    h = '<h3>Nguyên nhân biến động</h3><p><b>%s.</b> %s</p>' % ('Có nguyên nhân được báo nêu (%d nguồn)' % n['so_nguon'] if n['ket_luan'] == 'co' else 'Chưa rõ nguyên nhân', e(n['kiem_lai'] or n['tom_tat']))
    ng = sorted({x['nguon'] for x in n['bai']})
    return h + '<p class="mu" style="font-size:13px">%s%s</p>' % ('Google AI đọc báo, Claude kiểm lại.' if n['kiem_lai'] else 'Google AI đọc báo, chưa được kiểm lại.', ' Nguồn: %s.' % e(', '.join(ng)) if ng else '')


def _tong_hop(k):
    a = k.get('ai')
    ds = [x.strip() for x in (k.get('tong_hop') or '').splitlines() if x.strip()]
    h = '<ul>%s</ul>' % ''.join('<li>%s</li>' % e(x) for x in k['ket_luan'][1:])
    if k.get('canh_bao'):
        h += '<div class="note"><b>Cần thận trọng</b><ul>%s</ul></div>' % ''.join('<li>%s</li>' % e(x) for x in k['canh_bao'])
    if ds:                                            # dong ngan khong dau cau = tieu de doan
        h += '<h3>Tổng hợp</h3>' + ''.join('<p><b>%s</b></p>' % e(x) if len(x) < 45 and x[-1] not in '.:;' else '<p>%s</p>' % e(x) for x in ds)
    if a:
        h += '<div class="note"><b>Đối chiếu phần mềm và Google AI:</b> %s%s</div>' % (e(k.get('doi_chieu') or ''), ' Bản Google AI có số không khớp số liệu gốc: %s.' % e('; '.join(a['ra']['khong_khop'])) if a['ra']['khong_khop'] else '')
    return h


# ------------------------------------------------------------------ 2 the giong trang Nhan dinh coin
NHO = {'5m': 300000, '30m': 1800000, '1h': N.GIO, '2h': 2 * N.GIO, '12h': 12 * N.GIO}
KHUNG_CAP = '12h'


def _toi(get, luc):
    """get chi tra nen bat dau truoc luc nhan dinh."""
    return lambda u: get(u + '&endTime=%d' % luc if 'klines' in u and 'endTime' not in u else u)


def lay_cap(k, get=N.M._get, khung=KHUNG_CAP):
    """Nen coin/BTC (va coin/USDT) toi luc nhan dinh. Chi ghep nen nho DA DONG truoc luc do -> khong lan gia ve sau."""
    g, luc = _toi(get, k['luc']), k['luc']
    dai = NHO[NC.KHUNG[khung][1]]
    xong = lambda d: {t: v for t, v in d.items() if t + dai <= luc}
    B = xong(NC._tho(N.BTC, khung, g))
    A = B if k['sym'] == N.BTC else xong(NC._tho(k['sym'], khung, g))
    cap, usdt = NC.dung(A, B, khung)
    return dict(khung=khung, btc=None if k['sym'] == N.BTC else cap, usdt=usdt, toi=max(A) + dai if A else luc)


def lay_4h(k, get=N.M._get, s=None):
    """Nen 4 gio dang chay TAI LUC NHAN DINH: nen toi luc do, gia = gia luc nhan dinh."""
    def g(u):
        r = _toi(get, k['luc'])(u)
        if 'interval=15m' in u and r:                 # nen 15 phut cuoi chua dong: lay dung gia luc nhan dinh
            r = [list(x) for x in r]
            c = k['gia']
            r[-1][2], r[-1][3], r[-1][4] = max(float(r[-1][2]), c), min(float(r[-1][3]), c), c
        return r
    if s is None:
        try:
            s = D4.he_so()['s']
        except Exception:                             # noqa: BLE001 - chua co so cham: giu xac suat goc
            s = 1.0
    r = D4.tinh(k['sym'], g, k['luc'], s)
    r['s'] = s
    try:                                              # nen da dong sau luc xuat tep: ghi ket qua that de doi chieu
        x = get('/fapi/v1/klines?symbol=%s&interval=4h&startTime=%d&limit=1' % (k['sym'], r['mo']))
        if x and int(x[0][0]) == r['mo'] and int(x[0][6]) < time.time() * 1000:
            r['dong'] = float(x[0][4])
    except RuntimeError:
        pass
    return r


def the_cap(k, c):
    if not c:
        return '<p>Không lấy được nến so với BTC.</p>'
    la = c['btc'] is not None
    v = c['btc'] if la else c['usdt']
    if len(v) < 5:
        return '<p>Không đủ nến để vẽ.</p>'
    ten = '%s/BTC' % k['ten'] if la else '%s/USDT' % k['ten']
    xanh = sum(x[4] >= x[1] for x in v)
    cuoi, ma = v[-1][4], v[-1][5]
    dd = ti if la else N.gia
    tom = '%s qua %d nến · %d nến xanh, %d nến đỏ%s' % (_pt((cuoi / v[0][1] - 1) * 100), len(v), xanh, len(v) - xanh,
                                                     '' if ma is None else ' · đang %s trung bình 25 nến' % ('trên' if cuoi >= ma else 'dưới'))
    chu = ('Giá so với BTC = giá %s chia giá BTC trên Binance Futures; đi lên là mạnh hơn BTC. Râu nến là gần đúng, không nên dùng làm mốc giá. ' % e(k['ten']) if la else
           'BTC không có cặp so với chính nó, nên vẽ giá USDT. ')
    return ('<div class="chart"><b>%s · nến 12 giờ, %d nến tới %s</b>%s<div>%s<br>Nét vàng: trung bình 25 nến; nến cuối chỉ tính tới lúc nhận định. %s</div></div>' % (
        e(ten), len(v), N.gio(c['toi']), bieu_do([x[:5] for x in v], None, [x[5] for x in v], dd), tom, chu))


def the_4h(k, r):
    if isinstance(r, str):
        return '<p>Không lấy được: %s</p>' % e(r)
    p = r['p'] * 100
    x = p >= 50
    q = p if x else 100 - p
    kl = 'Gần như 50 – 50, chưa đoán được' if q < 55 else 'Khả năng đóng <span class="%s">%s %s%%</span>' % ('ok' if x else 'er', 'xanh' if x else 'đỏ', N.so(q, 0))
    con = '%s%d phút' % ('%d giờ ' % (r['con_phut'] // 60) if r['con_phut'] >= 60 else '', r['con_phut'] % 60)
    o = [_o('Mở lúc %s' % N.gio(r['mo']), N.gia(r['gia_mo'])), _o('Giá lúc nhận định', N.gia(r['gia'])), _o('So với giá mở', N.pt(r['doi'], 2), '', _lop(r['doi'])),
         _o('Còn lại', con), _o('Khoảng giá đóng (70%)', '%s – %s' % (N.gia(r['tu']), N.gia(r['den'])))]
    if r.get('dong') is not None:
        d = r['dong'] >= r['gia_mo']
        o.append(_o('Kết quả thật', 'Đóng %s' % ('xanh' if d else 'đỏ'), 'Giá đóng %s: %s.' % (N.gia(r['dong']), 'đúng' if d == x else 'sai') if q >= 55 else 'Giá đóng %s.' % N.gia(r['dong']), 'ok' if d else 'er'))
    cu = ', '.join('%s%% sau %d giờ' % (N.so(t, 0), g) for g, t in D4.CU)
    return ('<p class="kl">%s</p><div class="px" role="img" aria-label="Xanh %s%%, đỏ %s%%"><i style="width:%.1f%%"></i></div><div class="px2"><span>Xanh %s%%</span><span>Đỏ %s%%</span></div>'
            '<div class="grid" style="margin-top:10px">%s</div><p class="mu" style="font-size:13px">Ước lượng từ khoảng cách tới giá mở, biên độ gần đây và thời gian còn lại. '
            'Nến mới chạy thì chưa đoán được nhiều: trên dữ liệu cũ đoán đúng %s. RSI, động lượng, mẫu nến không được tính vào vì đo trên dữ liệu cũ không làm đoán đúng hơn. '
            'Đoán đúng màu nến không có nghĩa là vào lệnh lúc này có lãi.</p>') % (
        kl, N.so(p, 0), N.so(100 - p, 0), p, N.so(p, 0), N.so(100 - p, 0), ''.join(o), cu)


def dung(k, nen, cap=None, d4='chưa tính'):
    """Ban nhan dinh (N.xem) + nen 1 gio that (+ nen so voi BTC, nen 4 gio dang chay) -> HTML day du."""
    d24, b24 = k['doi']['24h'], k['btc']['24h']
    gia_o = lambda ten, v, d: '<div class="price %s"><small>%s</small><strong>%s</strong><span>%s · 24 giờ</span></div>' % (_lop(d), e(ten), N.gia(v), N.pt(d))
    xh = ''.join('<tr><td>%s</td><td class="%s">%s</td><td>%s</td><td>%s</td></tr>' % (ten, _lop(x['huong']), ('▲ Tăng' if x['huong'] > 0 else '▼ Giảm') + (' từ ' + N.gio(x['doi'], '%d/%m' if iv == '1d' else '%H:%M %d/%m') if x['doi'] else ''),
                 N.gia(x['st']), N.so(x['rsi6'], 0)) for iv, ten, _ in N.KHUNG for x in [k['xu_huong'].get(iv)] if x)
    ss = '<h3>So với BTC</h3><div class="bang"><table><thead><tr><th>Khung</th><th>%s</th><th>BTC</th><th>Hơn / kém</th></tr></thead><tbody>%s</tbody></table></div>' % (e(k['ten']), ''.join(
        '<tr><td>%s</td><td>%s</td><td>%s</td><td><b>%s</b></td></tr>' % (t, _pt(k['doi'][m]), _pt(k['btc'][m]), _pt(k['hon'][m])) for m, t in KHUNG_SS)) if k['hon'] else ''
    t = k['thong_tin']
    khoi = [('Kết luận', _tong_hop(k)),
            ('Diễn biến giá', '<div class="chart"><b>%s/USDT · nến 1 giờ, %d giờ gần nhất</b>%s<div>Nét đứt: kháng cự (đỏ) và hỗ trợ (xanh) gần nhất. Khối lượng 24 giờ: %s; cao / thấp 24 giờ: %s / %s.</div></div>' % (
                e(k['ten']), len(nen), bieu_do(nen, k['moc']), N.usd(t['kl24']), N.gia(t['cao24']), N.gia(t['thap24']))),
            ('Nến %s so với BTC' % e(k['ten']) if k['sym'] != N.BTC else 'Nến 12 giờ', the_cap(k, cap)),
            ('Nến 4 giờ đang chạy', the_4h(k, d4)),
            ('Xu hướng đa khung thời gian', '<div class="bang"><table><thead><tr><th>Khung</th><th>Trạng thái</th><th>Mốc đổi chiều</th><th>RSI6</th></tr></thead><tbody>%s</tbody></table></div>%s' % (xh, ss)),
            ('Phân tích nến', _nen(k)), ('Dòng tiền phái sinh', _dong_tien(k)), ('Mốc giá và kịch bản', _moc(k)), ('Sự kiện trọng yếu', _su_kien(k))]
    td = tieu_de(k)
    return ('<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#07152c">'
            '<title>%s – %s</title><style>%s</style></head><body><div class="wrap"><header><div class="brand">NHẬN ĐỊNH COIN</div><h1>%s</h1><div class="sub">%s</div><div class="time">Số liệu lúc %s</div></header>'
            '<div class="prices">%s%s</div>%s<footer>Nguồn số liệu: Binance Futures.<br>%s</footer></div></body></html>') % (
        e(td), N.gio(k['luc'], '%d/%m/%Y'), CSS, e(td), e(k['ket_luan'][0]), N.gio(k['luc'], '%H:%M · %d/%m/%Y'),
        gia_o(k['ten'] + ' / USDT', k['gia'], d24), gia_o('BTC / USDT', k['gia_btc'], b24) if k['hon'] else '',
        ''.join('<section><h2>%d. %s</h2>%s</section>' % (i, ten, h) for i, (ten, h) in enumerate(khoi, 1)), e(N.MIEN_TRU))


def lap(i, db=None, get=N.M._get, so_nen=48):
    """-> (ten tep, HTML) cua ban nhan dinh i; nen lay dung den thoi diem nhan dinh."""
    k = N.xem(i, db)
    try:
        nen = [[int(x[0])] + [float(v) for v in x[1:5]] for x in get('/fapi/v1/klines?symbol=%s&interval=1h&endTime=%d&limit=%d' % (k['sym'], k['luc'], so_nen))]
        if nen:                                       # nen cuoi: chi tinh toi luc nhan dinh, khong lay gia ve sau
            c, m = k['gia'], nen[-1]
            m5 = [x for x in get('/fapi/v1/klines?symbol=%s&interval=1m&startTime=%d&endTime=%d&limit=60' % (k['sym'], m[0], k['luc']))]
            nen[-1] = [m[0], m[1], max([c, m[1]] + [float(x[2]) for x in m5]), min([c, m[1]] + [float(x[3]) for x in m5]), c]
    except RuntimeError:
        nen = []
    try:
        cap = lay_cap(k, get)
    except (RuntimeError, ValueError, KeyError):
        cap = None
    try:
        d4 = lay_4h(k, get)
    except (RuntimeError, ValueError, KeyError, IndexError) as x:
        d4 = str(x) or 'lỗi số liệu'
    return 'nhan_dinh_%s_%s.html' % (k['ten'].lower(), N.gio(k['luc'], '%y%m%d_%H%M')), dung(k, nen, cap, d4)
