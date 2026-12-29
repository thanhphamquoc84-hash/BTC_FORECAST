# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - BANG TIN BTC + COIN MANH HON BTC dang HTML (30/12/2026), dung tu anh chup so lieu cua manh_hon_btc.py.

Giao dien theo mau anh Thanh chon (docs/mau_bang_tin_btc.html): nen toi, the bo goc, bang ETF, bang 5 khung.
Khac mau goc: duong gia la gia dong nen 5 phut THAT trong 24 gio; mau xanh / do chi dung cho tang / giam va mua / ban
(long/short cao khong phai la tot nen khong to xanh); phan thieu so lieu ghi ro "Khong lay duoc".
"""
import time
from html import escape as e

import manh_hon_btc as M

CSS = '''
:root,:host{--line:#294a70;--text:#eef5ff;--muted:#a9bbd2;--green:#35e58b;--red:#ff7a8a;--yellow:#ffd84d;--cyan:#53c9ff}
.nen,.nen *{box-sizing:border-box}.nen{background:#061222 radial-gradient(ellipse at top,#102b4a 0,#061222 55%,#040b16 100%);color:var(--text);font:14px/1.45 system-ui,-apple-system,"Segoe UI",Arial,sans-serif;min-height:100%}
.wrap{width:min(100%,1100px);margin:auto;padding:12px}.topbar{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:10px 4px 16px;border-bottom:1px solid var(--line)}
.brand{font-size:19px;font-weight:800}.updated{color:var(--muted);font-size:12px;text-align:right}.updated b{color:var(--text);font-size:14px}
.nav{display:flex;gap:8px;overflow:auto;padding:12px 0 2px}.nav a{white-space:nowrap;text-decoration:none;color:#c5d5e9;border:1px solid var(--line);border-radius:22px;padding:7px 13px}
.card{background:linear-gradient(145deg,#132f4e,#08182c);border:1px solid var(--line);border-radius:16px;padding:14px;margin:10px 0;min-width:0}
.herohead{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}.coin{display:flex;align-items:center;gap:10px}
.btcicon{display:grid;place-items:center;width:48px;height:48px;border-radius:50%;background:#f7931a;color:#fff;font-size:32px;font-weight:800}.pair{font-size:17px;font-weight:800}.sub{color:var(--muted);font-size:12px;margin:8px 0 0}
.price{font-size:clamp(27px,6vw,42px);font-weight:800;color:#ffe36a;letter-spacing:-1px;line-height:1.15}.price small{font-size:.52em}
.change{padding:8px 12px;border-radius:12px;font-weight:800;background:#243b58}.change.down{background:#6c1d38;color:#ffb3bf!important}.change.up{background:#0f5238;color:#8ff5c0!important}
.chart{width:100%;max-width:760px;height:auto;display:block;margin:12px auto 6px}.periods{display:grid;grid-template-columns:repeat(5,1fr);gap:4px;background:#132b48;border:1px solid var(--line);border-radius:12px;padding:8px 4px;text-align:center;font-size:12px}.periods b{display:block;font-size:16px}
.up{color:var(--green)!important}.down{color:var(--red)!important}.warn{color:var(--yellow)}
h2{font-size:17px;font-weight:800;margin:0 0 10px;line-height:1.3}h2 small{color:var(--muted);font-weight:500}
.metric{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:8px 0;border-bottom:1px solid #274462}.metric:last-child{border:0}.metric strong{text-align:right;font-size:15px}.two{display:block;font-size:12px;color:var(--muted);font-weight:500}
.bang{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:13px}th,td{padding:8px 6px;border-bottom:1px solid #294766;text-align:right;white-space:nowrap}th{color:#b9cce2;font-weight:700;background:#102742}
th:first-child,td:first-child,.tr{text-align:left}tr:last-child td{border-bottom:0}td.ds{white-space:normal;text-align:left;min-width:230px;line-height:1.6}td.ds span{white-space:nowrap}
.etf{display:grid;grid-template-columns:repeat(4,1fr);gap:6px}.etf div{background:#d3f0e0;color:#10243b;border-radius:9px;padding:8px 4px;text-align:center;font-size:12px}.etf strong{display:block;font-size:16px;color:#08633a}.etf .am{background:#f8d4d8}.etf .am strong{color:#a81e33}
.note{border-color:#317e8c;background:linear-gradient(145deg,#103a4b,#0b2439)}.note p,.luu p{margin:0 0 8px}.luu{border-color:#7555ad;background:linear-gradient(145deg,#302451,#101c39)}
.foot{color:#a3b6cd;text-align:center;font-size:12px;padding:14px 4px}
@media(max-width:650px){.wrap{padding:8px}.card{padding:12px}.periods b{font-size:14px}h2{font-size:16px}.etf strong{font-size:14px}table{font-size:12px}th,td{padding:7px 5px}td.ds{min-width:120px}#suc-manh th{white-space:normal}}
@media(min-width:1100px){.dash{display:grid;grid-template-columns:1fr 1fr;gap:12px;align-items:start}.dash .card{margin:0}.wide{grid-column:1/-1}.dash{margin-top:12px}}
'''
LON = ('ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'XRPUSDT')


def so(v, n=2):
    v = 0.0 if v is not None and round(v, n) == 0 else v        # khong in '-0,0'
    return '–' if v is None else '{:,.{n}f}'.format(v, n=n).replace(',', '_').replace('.', ',').replace('_', '.').replace('-', '−')


def pt(v):
    return '–' if v is None else ('+' if round(v, 1) > 0 else '') + so(v, 1) + '%'


def mau(v, chu=None):
    chu = pt(v) if chu is None else chu
    return chu if not v or round(v, 1) == 0 else '<span class="%s">%s</span>' % ('up' if v > 0 else 'down', chu)


def tr(v):
    return so(v / 1e6, 1) + ' triệu'


def _gio(t, k='%H:%M %d/%m'):
    return time.strftime(k, time.localtime(t))


def _n(d, k):
    """Khoa so thanh chuoi sau khi luu JSON."""
    return d.get(str(k), d.get(k)) if d else None


def _o(nhan, gt, phu=''):
    return '<div class="metric"><span>%s%s</span><strong>%s</strong></div>' % (nhan, '<span class="two">%s</span>' % phu if phu else '', gt)


THIEU = '<p class="sub">Không lấy được số liệu lần này.</p>'


def duong_gia(v):
    """Gia dong nen 5 phut 24 gio (cu -> moi)."""
    if len(v) < 10:
        return ''
    W, H, P = 440, 150, 58
    cao, thap = max(v), min(v)
    y = lambda x: 14 + (cao - x) / ((cao - thap) or 1) * (H - 42)
    x = lambda i: i / (len(v) - 1) * (W - P)
    m = '#36e59a' if v[-1] >= v[0] else '#ff7a8a'
    d = ' '.join('%.1f,%.1f' % (x(i), y(c)) for i, c in enumerate(v))
    s = '<svg class="chart" viewBox="0 0 %d %d" role="img" aria-label="Giá BTC 24 giờ: cao %s, thấp %s, hiện tại %s">' % (W, H, so(cao, 0), so(thap, 0), so(v[-1], 0))
    s += ''.join('<path d="M0 %.1fH%d" stroke="#8199b5" stroke-opacity=".5" stroke-dasharray="5 5"/>' % (y(c), W - P) for c in (cao, thap))
    s += '<path d="M%s L%.1f,%d L0,%d Z" fill="%s" fill-opacity=".13"/><polyline points="%s" fill="none" stroke="%s" stroke-width="2" stroke-linejoin="round"/>' % (d.replace(' ', ' L'), x(len(v) - 1), H - 20, H - 20, m, d, m)
    da = []
    for c, mc in ((v[-1], '#ffd84d'), (cao, '#c5d5e9'), (thap, '#c5d5e9')):
        if all(abs(y(c) - y(u)) >= 14 for u in da):
            da.append(c)
            s += '<text x="%d" y="%.1f" fill="%s" font-size="13" font-weight="700">%s</text>' % (W - P + 6, y(c) + 4, mc, so(c, 0))
    return s + '<text x="0" y="%d" fill="#a9bbd2" font-size="12">24 giờ trước</text><text x="%d" y="%d" fill="#a9bbd2" font-size="12" text-anchor="end">hiện tại</text></svg>' % (H - 4, W - P, H - 4)


def y_nghia(D, p):
    """Cau mo ta theo quy tac tu gia, OI, long/short, taker 24 gio."""
    if not p:
        return ['Thiếu số liệu phái sinh nên chưa đọc được dòng tiền.']
    g, o, ls, cu, tk = D[M.BTC]['24h'], _n(p['oi_doi'], 24), p['ls'], _n(p['ls_cu'], 24), _n(p['taker'], 24)
    ra = []
    if None not in (g, o):
        ra.append('24 giờ: giá %s, OI %s. %s' % (pt(g), pt(o), 'Cả hai đổi ít, chưa có tín hiệu rõ.' if abs(o) < 1 or abs(g) < 0.5 else
                  {(1, 1): 'Thường là vị thế mua mới mở thêm.', (0, 1): 'Vị thế mới mở thêm khi giá giảm.', (1, 0): 'Thường do bên short đóng lệnh.', (0, 0): 'Thường do vị thế mua đóng lệnh.'}[(int(g > 0), int(o > 0))]))
    if ls and cu:
        c = ls - cu
        ra.append('Số tài khoản long gấp %s lần short%s.' % (so(ls), ', %s so với 24 giờ trước (%s)' % ('tăng' if c > 0 else 'giảm', so(cu)) if abs(c) >= 0.03 else ', gần như không đổi trong 24 giờ')
                  if ls >= 1 else 'Tài khoản short nhiều hơn long (tỷ lệ %s; 24 giờ trước %s).' % (so(ls), so(cu)))
        if ls >= 1.5 and c > 0.03 and g is not None and g < 0:
            ra.append('Vị thế đang dồn về phía long khi giá giảm: nếu giá giảm tiếp, nhóm này chịu áp lực trước.')
        elif ls < 1 and g is not None and g > 0:
            ra.append('Nhiều tài khoản short trong lúc giá tăng: nếu giá tăng tiếp, nhóm này chịu áp lực trước.')
    if tk:
        ra.append('Lực mua/bán chủ động 24 giờ %s: %s.' % (so(tk), 'bên mua nhỉnh hơn' if tk > 1.02 else 'bên bán nhỉnh hơn' if tk < 0.98 else 'cân bằng'))
    return ra


def than(b, co_nav=False):
    """Phan than HTML (kem CSS) - dung chung cho tep doc lap va trang trong phan mem."""
    x, dt = b['x'], b['dong_tien']
    D = x['coin']
    B = D[M.BTC]
    bang, moi, dem = M.xep_hang(D)
    ten = lambda s: e(s[:-4]) + (' <span class="warn" title="Tăng sốc">⚠</span>' if (D[s]['7d'] or 0) > M.SOC_7D else '')
    p, sl, tl = dt.get('btc'), dt.get('so_lenh') or {}, dt.get('thanh_ly')
    g24 = B['24h']
    h = '<section class="card wide" id="tong-quan"><div class="herohead"><div class="coin"><div class="btcicon">₿</div><div><div class="pair">BTC / USDT</div><div class="sub" style="margin:0">Hợp đồng vĩnh cửu Binance</div></div></div>'
    h += '<div class="price">%s <small>USD</small></div><div class="change %s">%s · 24 giờ</div></div>%s' % (so(x['gia_btc'], 0), '' if not g24 else 'up' if g24 > 0 else 'down', pt(g24), duong_gia(x.get('duong') or []))
    h += '<div class="periods">%s</div></section>' % ''.join('<div>%s<b>%s</b></div>' % (n, mau(B[k])) for k, n, _ in M.KHUNG)

    d = ''
    if p:
        ba = lambda q: ' · '.join('%s giờ trước %s' % (n, so(_n(q, n))) for n in (4, 24))
        mt = lambda v, cu: so(v) + ('' if cu is None or abs(v - cu) < 0.01 else ' ↑' if v > cu else ' ↓')
        d += _o('Long/short đám đông', mt(p['ls'], _n(p['ls_cu'], 4)), ba(p['ls_cu'])) + _o('Long/short top trader (vị thế)', mt(p['top'], _n(p['top_cu'], 4)), ba(p['top_cu']))
        d += _o('OI (hợp đồng mở)', '%s BTC<span class="two">%s tỷ USD</span>' % (so(p['oi'], 0), so(p['oi'] * x['gia_btc'] / 1e9)), ' · '.join('%s giờ %s' % (n, pt(_n(p['oi_doi'], n))) for n in (1, 4, 24)))
        d += _o('Funding', so(p['funding'], 4) + '%') + _o('Mua / bán chủ động 1 giờ', so(_n(p['taker'], 1)), ' · '.join('%s giờ %s' % (n, so(_n(p['taker'], n))) for n in (4, 24)))
    else:
        d += '<p class="sub">Long/short, OI, funding: không lấy được lần này.</p>'
    for loai, muc in (('futures', (0.2,)), ('spot', (1.0, 2.0))):
        co = {m[0]: m for m in sl.get(loai) or []}
        d += ''.join(_o('Sổ lệnh %s ±%s%% (USD)' % (loai, so(m, 1)), '<span class="up">Mua %s</span><span class="two"><span class="down">Bán %s</span></span>' % (tr(co[m][1]), tr(co[m][2]))) for m in muc if m in co)
    if not sl:
        d += '<p class="sub">Sổ lệnh: không lấy được lần này.</p>'
    if tl:
        d += _o('Cụm thanh lý (ước lượng)', 'Long %s<span class="two">Short %s</span>' % (so(tl['long'], 0), so(tl['short'], 0)), 'Theo mô hình, không phải số thật')
    h += '<section class="card" id="dong-tien"><h2>Dòng tiền BTC</h2>%s</section>' % d

    et = dt.get('etf')
    oe = lambda n, v: '<div class="%s">%s<strong>%s</strong></div>' % ('am' if v < 0 else '', n, ('+' if v > 0 else '') + so(v, 1))
    h += '<div><section class="card"><h2>ETF BTC <small>(triệu USD, vào / rút ròng)</small></h2>%s</section>' % (
        '<div class="etf">%s%s</div>' % (''.join(oe(e(n), v) for n, v in et['phien']), oe('Tháng %d' % et['so_thang'], et['thang'])) if et else THIEU)
    h += '<section class="card note" style="margin-top:12px"><h2>Ý nghĩa chính</h2>%s</section></div>' % ''.join('<p>%s</p>' % e(c) for c in y_nghia(D, p))

    hang = ''
    for s in moi:
        q = (dt.get('coin') or {}).get(s)
        hang += '<tr><td><b>%s</b></td>%s<td>%s</td><td>%s</td></tr>' % (ten(s), ''.join('<td>%s</td>' % mau(D[s][k]) for k, _, _ in M.KHUNG), mau(_n(q['oi_doi'], 24)) if q else '–',
                                                                  '%s <span class="two">(%s)</span>' % (so(q['ls']), so(_n(q['ls_cu'], 24))) if q else '–')
    h += '<section class="card wide" id="ca-5"><h2>%s</h2>' % ('%d coin mạnh hơn BTC ở cả 5 khung' % len(moi) if moi else 'Không coin nào mạnh hơn BTC ở cả 5 khung')
    if moi:
        h += '<div class="bang"><table><thead><tr><th>Coin</th>%s<th>OI 24 giờ</th><th>Long/short</th></tr></thead><tbody>%s</tbody></table></div><p class="sub">Long/short: hiện tại (24 giờ trước). Mạnh hơn BTC gồm cả trường hợp giảm ít hơn BTC.</p>' % (''.join('<th>%s</th>' % n for _, n, _ in M.KHUNG), hang)
    t = b.get('truoc')
    if t:
        ds = lambda v: ', '.join(e(s[:-4]) for s in v) or 'không có'
        h += '<p style="margin:8px 0 0">So với %s: mới vào <b class="up">%s</b>; rời nhóm <b class="down">%s</b>.</p>' % (_gio(t['luc']), ds(t['vao']), ds(t['roi']))
    h += '</section><section class="card wide" id="suc-manh"><h2>Sức mạnh thị trường <small>(%d coin giao dịch nhiều nhất)</small></h2><div class="bang"><table><thead><tr><th>Khung</th><th>BTC</th><th>Mạnh hơn</th><th class="tr">5 coin dẫn đầu</th></tr></thead><tbody>%s</tbody></table></div><p class="sub"><span class="warn">⚠</span> Tăng sốc: trên %d%% trong 7 ngày, rủi ro đảo chiều mạnh.</p></section>' % (
        len(D) - 1, ''.join('<tr><td>%s</td><td>%s</td><td>%d/%d</td><td class="ds">%s</td></tr>' % (n, mau(B[k]), dem[k][0], dem[k][1], ', '.join('<span>%s %s</span>' % (ten(s), pt(v)) for s, v, _ in bang[k][:5]) or 'không có') for k, n, _ in M.KHUNG), M.SOC_7D)
    cot = ('24h', '7d', '30d')
    nh = dict((k, n) for k, n, _ in M.KHUNG)

    def o_lon(s, k):
        v = D[s][k]
        if v is None or B[k] is None:
            return '<td>–</td>'
        c = round(v, 1) - round(B[k], 1)
        return '<td>%s<span class="two">%s</span></td>' % (mau(v), 'ngang BTC' if abs(c) < 0.05 else ('hơn BTC ' if c > 0 else 'kém BTC ') + so(abs(c), 1))
    h += '<section class="card"><h2>Coin lớn so với BTC</h2><div class="bang"><table><thead><tr><th>Coin</th>%s</tr></thead><tbody>%s</tbody></table></div><p class="sub">Hơn / kém tính bằng điểm phần trăm.</p></section>' % (
        ''.join('<th>%s</th>' % nh[k] for k in cot), ''.join('<tr><td><b>%s</b></td>%s</tr>' % (s[:-4], ''.join(o_lon(s, k) for k in cot)) for s in LON if s in D))
    h += '<section class="card luu"><h2>Lưu ý dữ liệu</h2><p>Long/short và mua/bán chủ động chỉ cập nhật mỗi giờ nên chưa phản ánh biến động mới nhất.</p><p>60 coin được chọn theo khối lượng 24 giờ nên dễ có coin vừa tăng sốc.</p><p>ETF chỉ tính các phiên Mỹ đã đủ số.</p></section>'
    nav = '<nav class="nav"><a href="#tong-quan">Tổng quan</a><a href="#dong-tien">Dòng tiền</a><a href="#ca-5">Mạnh cả 5 khung</a><a href="#suc-manh">Sức mạnh thị trường</a></nav>' if co_nav else ''
    return '<style>%s</style><div class="nen"><div class="wrap"><header class="topbar"><div class="brand">Bảng tin BTC</div><div class="updated">Số liệu lúc<br><b>%s</b></div></header>%s<main class="dash">%s</main><footer class="foot">Nguồn: Binance, Farside (ETF).<br>Số liệu tham khảo, không phải khuyến nghị đầu tư.</footer></div></div>' % (
        CSS, _gio(x['luc'], '%H:%M · %d/%m/%Y'), nav, h)


def dung(b):
    """Tep HTML doc lap."""
    return '<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#061222"><title>Bảng tin BTC %s</title><style>html,body{margin:0;height:100%%;background:#040b16}</style></head><body>%s</body></html>' % (
        _gio(b['x']['luc'], '%H:%M %d/%m/%Y'), than(b, True))


def ten_tep(b):
    return 'bang_tin_btc_%s.html' % _gio(b['x']['luc'], '%y%m%d_%H%M')
