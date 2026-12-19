# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - BAN TIN SANG / BAN TIN TUAN QUA TELEGRAM (D4, dot 4, 21/11/2026).
Moi sang 1 tin gon (gio dat duoc, mac dinh 07 gio): gia + xu huong cac coin dang theo doi, canh bao 24 gio qua, danh muc, boi canh, chi so dang bao gi,
so theo doi tin hieu, suc khoe he thong. Chu nhat kem "TUAN QUA": du bao dung bao nhieu, canh bao trong tuan, ket qua do chi so.
Gui trong lan cap nhat moi gio co san (khong them tac vu Windows): lan cap nhat dau tien tu gio da dat den 21 gio, moi ngay 1 lan.
Chi DOC so lieu da co; khong goi mang ngoai viec gui Telegram. Cau hinh: data\ban_tin.json. Xem ngay: bot /bantin, /bantin tuan.
Tham khao, khong phai khuyen nghi dau tu.
"""
import json, os, sqlite3, sys, time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # goc repo (file nay nam trong lavita\<nhom>\)
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))

GIO = 3600000
MAC_DINH = dict(bat=True, gio=7, tuan=True, hinh=True, kieu='gop', da_gui_ngay='', da_gui_tuan='')
KIEU = ('gop', 'gon')     # N2: 'gop' = 1 ban tin thay ca bao cao du bao chi tiet 07:00 (lavita_ban_tin_gop); 'gon' = nhu K1
GIO_MUON_NHAT = 21
THU = ['thứ Hai', 'thứ Ba', 'thứ Tư', 'thứ Năm', 'thứ Sáu', 'thứ Bảy', 'Chủ nhật']
MUI = {1: '▲', 0: '▬', -1: '▼'}
KHUNG = ['1h', '4h', '8h', '1d', '1w', '1m']
GHI_CHU = 'Tham khảo, không phải khuyến nghị đầu tư.'


# ---------- cau hinh ----------
def _file(goc=None):
    return os.path.join(goc or GOC, 'data', 'ban_tin.json')


def doc(goc=None):
    d = dict(MAC_DINH)
    try:
        with open(_file(goc), encoding='utf-8') as f:
            d.update({k: v for k, v in json.load(f).items() if k in MAC_DINH})
    except (OSError, ValueError):
        pass
    return d


def _ghi(d, goc=None):
    p = _file(goc)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tam', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(p + '.tam', p)


def luu_cau_hinh(q, goc=None):
    d = doc(goc)
    if 'bat' in q:
        d['bat'] = bool(q['bat'])
    if 'tuan' in q:
        d['tuan'] = bool(q['tuan'])
    if 'kieu' in q:
        if q['kieu'] not in KIEU:
            raise ValueError('Kiểu bản tin: ' + ' / '.join(KIEU))
        d['kieu'] = q['kieu']
    if 'gio' in q:
        g = int(q['gio'])
        if not 0 <= g <= GIO_MUON_NHAT:
            raise ValueError('Giờ gửi từ 0 đến %d' % GIO_MUON_NHAT)
        d['gio'] = g
    _ghi(d, goc)
    return d


# ---------- tung muc (moi muc tu bat loi: 1 muc hong khong lam mat ca ban tin) ----------
def _pt(v, so=1):
    return '–' if v is None else ('+' if v >= 0 else '−') + ('%.*f' % (so, abs(v) * 100)).replace('.', ',') + '%'


def _gia(v):
    try:
        import dien_giai as DG
        return DG.gia(v)
    except Exception:
        return ('%.6g' % v).replace('.', ',')


def _watchlist(goc):
    import lavita_canh_bao_tm as CB
    return CB._watchlist(goc)


def muc_gia(c, coins, bay_gio):
    ra = []
    for s in coins:
        r = c.execute("SELECT open_time, close FROM klines WHERE symbol=? AND interval='1h' ORDER BY open_time DESC LIMIT 1", (s,)).fetchone()
        if not r:
            continue
        cu = {}
        for ten, gio in (('24 giờ', 24), ('7 ngày', 168)):
            x = c.execute("SELECT close FROM klines WHERE symbol=? AND interval='1h' AND open_time=?", (s, r[0] - gio * GIO)).fetchone()
            cu[ten] = (r[1] / x[0] - 1) if x and x[0] else None
        ra.append('• %s %s (24 giờ %s · 7 ngày %s)%s' % (s[:-4], _gia(r[1]), _pt(cu['24 giờ']), _pt(cu['7 ngày']),
                                                        ' – SỐ CŨ' if bay_gio - r[0] > 4 * GIO else ''))
    return ['GIÁ'] + ra if ra else []


def muc_xu_huong(goc, coins):
    with open(os.path.join(goc, 'reports', 'xu_huong_hien_tai.json'), encoding='utf-8') as f:
        co = json.load(f).get('coin') or {}
    ra = ['%-5s %s' % (s[:-4], ' '.join(MUI.get((co[s].get(k) or {}).get('state'), '·') for k in KHUNG)) for s in coins if s in co]
    return ['XU HƯỚNG (1h 4h 8h 1d 1w 1m · ▲ tăng ▬ ngang ▼ giảm)'] + ra if ra else []


def muc_canh_bao(goc, bay_gio, gio=24, toi_da=4):
    import lavita_canh_bao_tm as CB
    nk = [x for x in CB.doc(goc)['nhat_ky'] if bay_gio - (x.get('luc') or 0) <= gio * GIO]
    dau = 'CẢNH BÁO %s QUA: %s' % ('24 GIỜ' if gio == 24 else '7 NGÀY', '%d tin' % len(nk) if nk else 'không có')
    return [dau] + ['• ' + x['tieu_de'] for x in nk[-toi_da:][::-1]] + (['• … và %d tin khác (/canhbao)' % (len(nk) - toi_da)] if len(nk) > toi_da else [])


def muc_danh_muc(goc):
    import lavita_cong_cu as CC
    tt = CC.danh_muc_tom_tat(goc)
    if not tt.get('co'):
        return []
    d = 'DANH MỤC: %s USDT' % CC._so(tt['tong'])
    if tt.get('lai') is not None and tt.get('von'):
        d += ' · lãi / lỗ so với giá vốn %s' % CC._pt(tt['lai'] / tt['von'])
    if tt.get('rui_ro_1d'):
        d += ' · rủi ro 1 ngày (mức 90%%) %s' % CC._pt(tt['rui_ro_1d_pct'])
    return [d]


def muc_boi_canh(goc, bay_gio, coins):
    import lavita_boi_canh as BC
    th = BC.tong_hop(goc, 'BTCUSDT', bay_gio, coins)
    ra = ['• %s: %s%s' % (x['ten'], x['gia_tri'], ' (số cũ)' if x.get('cu') else '') for x in th['the'][:4]]
    return ['BỐI CẢNH'] + ra if ra else []


def muc_chi_so(goc, coin='BTCUSDT', key='1d'):
    import lavita_chi_so as CSO
    th, d = CSO.doc_tong_hop(goc), CSO.doc_coin(goc, coin)
    if not th or not d:
        return []
    ht = ((CSO.doc_hien_tai(goc) or {}).get('coin') or {}).get(coin)
    cau = [c for c in CSO.nhan_dinh_coin(d, key, 'N1', th['nguong_p'], ht) if c.startswith('Lúc này')]
    return ['CHỈ SỐ %s khung %s – %s' % (coin[:-4], CSO.KHUNG_TEN[key], cau[0][0].lower() + cau[0][1:])] if cau else []


def muc_theo_doi(goc):
    import lavita_theo_doi as TD
    t = TD.tom_tat(goc)
    x = next((x for x in t['cs'] if x['coin'] == 'tat_ca' and x['nhan'] == 'co_gia_tri'), None)
    if not t['co'] or not x:
        return []
    return ['THEO DÕI VỀ SAU: chỉ số có giá trị đúng %d/%d nến (%s)%s' % (x['dung'], x['n'], _pt(x['ty_le']).lstrip('+'), '' if x['du'] else ' – còn ít, chưa kết luận')]


def _xs(v):
    return '–' if v is None else 'dưới 1%' if v < 0.01 else 'trên 99%' if v > 0.99 else '%d%%' % round(v * 100)


def muc_vung_gia(goc, coins, toi_da=4):
    """G1: hom nay gia co the dao dong trong khoang nao (bien do 70% trong 1 ngay) + giai thich cach doc."""
    import lavita_moc_gia as MG
    ht = (MG.doc_hien_tai(goc) or {}).get('coin') or {}
    ra = []
    for s in coins[:toi_da]:
        x = ht.get(s)
        b = ((x or {}).get('bien_do', {}).get('1d') or {}).get('70')
        if not b:
            continue
        ra.append('• %s: %s – %s (%s / %s); giá đóng %s – %s' % (s[:-4], _gia(b['duoi']), _gia(b['tren']), _pt(b['pt_duoi']), _pt(b['pt_tren']),
                                                              _gia(b['dong_duoi']), _gia(b['dong_tren'])))
    if not ra:
        return []
    x = ht.get(coins[0]) or {}
    cd = x['sigma'] / x['sigma_thuong'] if x.get('sigma_thuong') else None
    them = []
    if cd is not None:
        b0 = ((x.get('bien_do_chua_dc') or {}).get('1d') or {}).get('70')
        them.append('  Mức dao động của %s đang %s (%s lần mức thường 30 ngày)%s.' % (
            coins[0][:-4], 'CAO' if cd >= 1.3 else 'THẤP' if cd < 0.7 else 'bình thường', ('%.1f' % cd).replace('.', ','),
            '' if not b0 or 0.7 <= cd < 1.3 else '; nếu không điều chỉnh theo mức dao động thì biên độ là %s – %s' % (_gia(b0['duoi']), _gia(b0['tren']))))
    return (['VÙNG GIÁ 24 GIỜ TỚI (mức 70%)'] + ra + them +
            ['  Cách đọc: "biên độ" = 7/10 lần, giá CAO NHẤT và THẤP NHẤT trong 24 giờ tới nằm trọn trong khoảng đó; "giá đóng" = 7/10 lần, giá sau đúng 24 giờ nằm trong khoảng đó. '
             '3/10 lần giá vẫn ra ngoài. Không cho biết hướng. Mức khác: /biendo btc 90.'])


def muc_moc(goc, coin='BTCUSDT'):
    """G1: moc khang cu / ho tro gan nhat cua BTC + xac suat cham trong 1 ngay, 1 tuan + giai thich."""
    import lavita_moc_gia as MG
    x = ((MG.doc_hien_tai(goc) or {}).get('coin') or {}).get(coin)
    if not x:
        return []
    tren = [m for m in x['moc'] if m['cach'] > 0][-2:]
    duoi = [m for m in x['moc'] if m['cach'] < 0][:2]
    if not tren and not duoi:
        return []

    def dong(m):
        return '• %s %s – %s (%s): chạm trong 1 ngày %s, trong 1 tuần %s' % (
            'Kháng cự' if m['cach'] > 0 else 'Hỗ trợ', _gia(m['gia']), m['ten'], _pt(m['cach']), _xs(m['khung']['1d']['xs']), _xs(m['khung']['1w']['xs']))
    return (['MỐC GIÁ %s GẦN NHẤT (giá %s)' % (coin[:-4], _gia(x['gia']))] + [dong(m) for m in tren + duoi] +
            ['  Cách đọc: "chạm" là khả năng giá ĐI TỚI mức đó, không phải dừng hay quay đầu ở đó. Đã đo: đáy / đỉnh các khung không cản giá hơn một mức giá bất kỳ; '
             'chỉ MA 50 ngày có cản nhẹ. Đủ các mốc: /moc btc.'])


def muc_day_dinh(goc):
    """G1: BTC dang cach day / dinh 7 ngay, 30 ngay, 1 nam bao xa."""
    import lavita_btc_day_dinh as DD
    p = os.path.join(goc, 'data', 'btc.sqlite')
    if not os.path.isfile(p):
        return []
    ht = DD.hien_tai(DD._doc_dong(p, DD.MUC[-1][0] + 50))
    ms = [m for m in (ht or {}).get('muc', []) if m['ten'] in ('7 ngày', '30 ngày', '1 năm')]
    if not ms:
        return []
    ra = ['BTC SO VỚI ĐÁY / ĐỈNH'] + ['• %s: cao hơn đáy %s (%s), thấp hơn đỉnh %s (%s)' % (
        m['ten'], _pt(m['cach_day']).lstrip('+'), _gia(m['day']), _pt(-m['cach_dinh']).lstrip('+'), _gia(m['dinh'])) for m in ms]
    ra += ['▶ Nến vừa đóng CHẠM mức %s %s.' % ('thấp nhất' if s['phia'] == 'day' else 'cao nhất', s['ten']) for s in ht.get('su_kien', [])]
    return ra + ['  Cách đọc: giá thấp nhất tính đến giờ chưa chắc là đáy thật. Đã đo 7 năm: thủng đáy 30 ngày thì một tuần sau giá thường thấp hơn nữa. Chi tiết: /daydinh.']


def muc_tinh_huong(goc):
    """G1: tinh huong RSI cuc doan dang cho cham + ket qua da cham."""
    import lavita_theo_doi as TD
    t = TD.tom_tat(goc)
    if not t.get('co'):
        return []
    ra = []
    if t.get('cho_th'):
        ra.append('• Đang theo dõi: ' + ', '.join('%s (RSI %s)' % (x['coin'][:-4], '?' if x.get('rsi') is None else '%.0f' % x['rsi']) for x in t['cho_th'][:8]))
    for x in t.get('th') or []:
        ra.append('• %s: %d lần đã chấm, giữ 24 giờ có lời %d lần, trung bình %s mỗi lần' % (x['ten'], x['n'], x['thang_giu'], _pt(x['lai_giu'], 2)))
    if not ra:
        return ['TÌNH HUỐNG RSI CỰC ĐOAN (nến 1 giờ dưới 20 / trên 80): hiện không coin nào trong danh sách top ở tình huống này.']
    return ['TÌNH HUỐNG RSI CỰC ĐOAN (nến 1 giờ)'] + ra + ['  Cách đọc: đây là tình huống hiếm đã qua kiểm chứng trên quá khứ; sổ này ghi kết quả THẬT từ khi theo dõi. Bảng tra: /tinhhuong.']


def muc_adx(goc, coins, bay_gio=None, toi_da=6):
    """H4: bao cao ADX hang ngay - ADX nen ngay cua coin dang theo doi, BTC o 5 khung, va luat 'coin dang tang, vua lui manh, BTC tang' (so theo doi)."""
    import lavita_adx as AD
    import lavita_theo_doi as TD
    tat = (AD.doc_hien_tai(goc) or {}).get('coin') or {}
    btc = tat.get('BTCUSDT') or {}
    if not btc:
        return []
    ten = {1: 'TĂNG', -1: 'GIẢM', 0: 'không rõ'}
    ra = ['ADX – XU HƯỚNG MẠNH HAY YẾU',
          '• BTC: ' + ' · '.join('%s %.0f %s' % (t.replace(' giờ', 'h').replace('1 ngày', 'ngày').replace('1 tuần', 'tuần'), btc[k]['adx'], ten[btc[k]['tt']])
                                 for k, t, _ in AD.KHUNG if k in btc)]
    ds = [c for c in coins if c != 'BTCUSDT' and '1d' in (tat.get(c) or {})][:toi_da]
    if ds:
        ra.append('• Nến ngày: ' + ' · '.join('%s %.0f %s' % (c[:-4], tat[c]['1d']['adx'], ten[tat[c]['1d']['tt']]) for c in ds))
    dem = [0, 0, 0]
    for c, v in tat.items():
        if '1d' in v:
            dem[{1: 0, -1: 1, 0: 2}[v['1d']['tt']]] += 1
    ra.append('• Cả %d coin (nến ngày): %d TĂNG · %d GIẢM · %d không rõ' % (sum(dem), dem[0], dem[1], dem[2]))
    a = TD.tom_tat_adx(goc)
    bd = btc.get('1d')
    ra.append('LUẬT ĐANG THEO DÕI (coin đang tăng, vừa lùi mạnh, BTC tăng – nến ngày)')
    if a['cho']:
        ra.append('• Hôm nay thỏa điều kiện, đang chờ chấm: ' + ', '.join('%s (vào %s)' % (x['coin'][:-4], _gia(x['gia'])) for x in a['cho'][:10])
                  + (' và %d coin khác' % (len(a['cho']) - 10) if len(a['cho']) > 10 else ''))
    elif bd and bd['tt'] != 1:
        ra.append('• Hôm nay không áp dụng: BTC nến ngày đang %s (ADX %.0f), luật cần BTC báo TĂNG.' % (ten[bd['tt']] if bd['tt'] else 'không rõ xu hướng', bd['adx']))
    else:
        ra.append('• Hôm nay BTC báo TĂNG nhưng không coin nào vừa lùi mạnh.')
    moi = [x for x in a['gan_day'] if bay_gio and bay_gio - x['luc'] <= 2 * 24 * 3600 * 1000]
    if moi:
        ra.append('• Vừa chấm: ' + ', '.join('%s %s' % (x['coin'][:-4], 'chạm +1%' if x['cham'] else 'không chạm, đóng ' + _pt(x['dong'], 1)) for x in moi[:8]))
    if a['n']:
        ra.append('• Từ khi theo dõi: %d lần trong %d ngày, chạm +1%% %d lần, đặt sẵn bán +1%% trung bình %s mỗi lần sau phí%s.' % (
            a['n'], a['so_ngay'], a['cham'], _pt(a['lai_tb'], 2), '' if a['du'] else ' (còn ít, chưa kết luận)'))
    else:
        ra.append('• Từ khi theo dõi: chưa có lần nào được chấm. Quá khứ từ 2024: chạm +1%% %.0f%% số lần; riêng năm 2026 chỉ hòa vốn.' % (a['qua_khu']['cham'][1] * 100))
    g = TD.tom_tat_vg(goc)
    ra.append('ADX + VÙNG GIÁ (coin TĂNG + BTC TĂNG: mua chờ ở cận dưới biên độ 70%, bán ở giá đóng cũ)')
    if g['cho']:
        ra.append('• Lệnh chờ mô phỏng hôm nay: ' + ', '.join('%s mua %s' % (x['coin'][:-4], _gia(x['mua'])) for x in g['cho'][:8])
                  + (' và %d coin khác' % (len(g['cho']) - 8) if len(g['cho']) > 8 else ''))
    else:
        ra.append('• Hôm nay không có lệnh chờ mô phỏng (cần cả BTC và coin báo TĂNG ở nến ngày).')
    hq = [x for x in g['gan_day'] if bay_gio and bay_gio - x['luc'] <= 2 * 24 * 3600 * 1000]
    if hq:
        kh = [x for x in hq if x['khop']]
        ra.append('• Hôm qua: %d lệnh chờ, khớp %d%s' % (len(hq), len(kh), (': ' + ', '.join('%s %s' % (x['coin'][:-4], _pt(x['lai'], 1)) for x in kh[:8])) if kh else ''))
    if g['khop']:
        ra.append('• Từ khi theo dõi: %d lệnh chờ, khớp %d, có lời %d, trung bình %s mỗi lần khớp sau phí%s.' % (
            g['dat'], g['khop'], g['thang'], _pt(g['lai_tb'], 2), '' if g['du'] else ' (còn ít, chưa kết luận)'))
    ra.append('  Cách đọc: ADX báo TĂNG / GIẢM là mô tả 14 nến vừa qua, KHÔNG phải dự báo. Luật ở mức đang theo dõi, phần mềm không đặt lệnh. Chi tiết: /adx btc · /theodoi')
    return ra


def rsi_ngay_btc(c, bay_gio, coin='BTCUSDT'):
    """H6: RSI(14) nen NGAY + chuoi ngay duoi 30 / tren 70 + tien le (ma that o lavita_rsi_btc.rsi_ngay)."""
    return __import__('lavita_rsi_btc').rsi_ngay(c, bay_gio, coin)


def muc_rsi(c, bay_gio):
    """H6: 1 muc ngan trong ban tin sang - RSI nen ngay cua BTC, dang o ngay thu may duoi 30 / tren 70, tien le."""
    x = rsi_ngay_btc(c, bay_gio) if c else None
    if not x:
        return []
    so = lambda v: ('%.1f' % v).replace('.', ',')       # noqa: E731
    vung = ('rất thấp (dưới 20)' if x['rsi'] < 20 else 'quá bán (dưới 30)' if x['rsi'] < 30 else 'rất cao (trên 80)' if x['rsi'] > 80 else 'cao (trên 70)' if x['rsi'] > 70 else 'vùng giữa')
    ra = ['RSI NẾN NGÀY CỦA BTC', '• RSI %s (hôm trước %s) – %s%s.' % (so(x['rsi']), so(x['rsi_truoc']), vung,
          ', ngày thứ %d liên tiếp dưới 30' % x['duoi_30'] if x['duoi_30'] else ', ngày thứ %d liên tiếp trên 70' % x['tren_70'] if x['tren_70'] else '')]
    if x['rsi'] < 20:
        ra.append('• Từ %d đến nay chỉ có %d ngày RSI dưới 20 trong %d ngày.' % (x['tu_nam'], x['ngay_duoi_20'], x['so_ngay']))
    t = x['tien_le']
    if t and t['n7']:
        ra.append('• Tiền lệ "ngày thứ %d liên tiếp %s": %d lần; sau 7 ngày giá cao hơn %d/%d lần (lần ở giữa %s)%s.' % (
            t['moc'], t['ten'], t['n7'], t['len7'], t['n7'], _pt(t['giua7'], 1), '; sau 30 ngày %d/%d lần' % (t['len30'], t['n30']) if t['n30'] else ''))
    elif t:
        ra.append('• Chưa có tiền lệ "ngày thứ %d liên tiếp %s" trong lịch sử có trong máy.' % (t['moc'], t['ten']))
    ra.append('  Cách đọc: RSI ở vùng giữa (30–70) không cho thông tin. Quá bán từng hay hồi trong 7 ngày nhưng mấy đợt gần đây giảm tiếp; RSI cao là giá đang mạnh, '
              'không phải sắp giảm. Tiền lệ rất ít lần – chỉ để biết đã từng ra sao, không phải dự báo.')
    return ra


def muc_suc_khoe(goc, bay_gio):
    import lavita_bot_telegram as BOT
    vd = BOT.giam_sat(goc, bay_gio)
    return ['HỆ THỐNG: ⚠ ' + ' · '.join(c for _, c in vd)] if vd else ['HỆ THỐNG: chạy bình thường, số liệu mới.']


def muc_tuan(c, goc, coins, bay_gio):
    """TUAN QUA: du bao da cham trong 7 ngay (coin dang theo doi), canh bao trong tuan, ket qua do chi so."""
    ra = ['', 'TUẦN QUA']
    ten = {'1h': '1 giờ', '4h': '4 giờ', '8h': '8 giờ', '1d': '1 ngày', '1w': '1 tuần'}
    try:
        q = ('SELECT horizon, COUNT(*), AVG(hit70), AVG(hit90), AVG(up_correct) FROM forecasts WHERE scored_ts>=? AND symbol IN (%s) GROUP BY horizon'
             % ','.join('?' * len(coins)))
        dong = {r[0]: r for r in c.execute(q, [bay_gio - 7 * 24 * GIO] + list(coins))}
        for k in ('4h', '1d', '1w'):
            r = dong.get(k)
            if r and r[1] and r[2] is not None:
                ra.append('• Dự báo khung %s (%d lần đã chấm): giá nằm trong vùng 70%% ở %.0f%% số lần, vùng 90%% ở %.0f%%%s' % (
                    ten[k], r[1], r[2] * 100, r[3] * 100, (', đoán chiều đúng %.0f%%' % (r[4] * 100)) if r[4] is not None else ''))
        if len(ra) == 2:
            ra.append('• Chưa có dự báo nào đến hạn chấm trong tuần.')
    except sqlite3.Error:
        ra.append('• Không đọc được bảng dự báo.')
    for ham in (lambda: [muc_canh_bao(goc, bay_gio, 168)[0].capitalize()], lambda: _dem_chi_so(goc)):
        try:
            ra += ['• ' + x for x in ham()]
        except Exception:
            pass
    return ra


def _dem_chi_so(goc):
    import lavita_chi_so as CSO
    th = CSO.doc_tong_hop(goc)
    if not th:
        return []
    hon, _ = CSO.nhom_ro(((th.get('nhom_gd') or {}).get('1d') or {}).get('N1') or {}, 'tat_ca', True)
    return ['Đo chỉ số (%d coin): %d trường hợp có giá trị, %d hay ngược; khung 1 ngày nhóm hơn đoán mò: %s (/chiso)' % (
        len(th['coin']), th['dem']['co_gia_tri'], th['dem']['nguoc'], ', '.join(CSO.NHOM_TEN[n] for n, _ in hon) or 'không có')]


def noi_dung(goc=None, bay_gio=None, tuan=False, coins=None):
    """Van ban ban tin (khong gui). Moi muc loi thi bo qua muc do."""
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    coins = coins or _watchlist(goc)
    lt = time.localtime(bay_gio / 1000)
    ra = ['BẢN TIN %s – %s %s' % ('TUẦN' if tuan else 'SÁNG', THU[lt.tm_wday], time.strftime('%d/%m/%Y', lt))]
    p = os.path.join(goc, 'data', 'btc.sqlite')
    c = sqlite3.connect('file:%s?mode=ro' % p.replace('\\', '/'), uri=True, timeout=30) if os.path.isfile(p) else None
    try:
        muc = [lambda: muc_gia(c, coins, bay_gio) if c else [], lambda: muc_xu_huong(goc, coins), lambda: muc_vung_gia(goc, coins), lambda: muc_moc(goc),
               lambda: muc_day_dinh(goc), lambda: muc_adx(goc, coins, bay_gio), lambda: muc_rsi(c, bay_gio), lambda: muc_tinh_huong(goc), lambda: muc_canh_bao(goc, bay_gio), lambda: muc_danh_muc(goc),
               lambda: muc_boi_canh(goc, bay_gio, coins), lambda: muc_chi_so(goc), lambda: muc_theo_doi(goc), lambda: muc_suc_khoe(goc, bay_gio)]
        for ham in muc:
            try:
                x = ham()
            except Exception:
                x = []
            if x:
                ra += [''] + x
        if tuan and c:
            ra += muc_tuan(c, goc, coins, bay_gio)
    finally:
        if c:
            c.close()
    return '\n'.join(ra + ['', 'Hình ảnh: /hinh · /vunggia btc. Chi tiết: /btc · /moc btc · /biendo btc · /xuhuong · /canhbao · /chiso · /bantin tuan',
                           'Chưa rõ một con số? Gõ /giaithich <tên>, ví dụ /giaithich biên độ.', GHI_CHU])


# ---------- K1 (23/11/2026): BAN TIN GON, DE HIEU - ban gui hang ngay. Ban day du (noi_dung) van con: /bantin daydu ----------
TEN_XH = {1: 'tăng', 0: 'đi ngang', -1: 'giảm'}
TEN_KHUNG = {'1h': '1 giờ', '4h': '4 giờ', '8h': '8 giờ', '1d': '1 ngày', '1w': '1 tuần', '1m': '1 tháng'}


def _doc_xu_huong(goc):
    with open(os.path.join(goc, 'reports', 'xu_huong_hien_tai.json'), encoding='utf-8') as f:
        return json.load(f).get('coin') or {}


def _gia_coin(c, coins, bay_gio):
    """-> [(coin, gia, doi 24 gio, doi 7 ngay, so cu?)] theo thu tu `coins` (coin khong co gia thi bo)."""
    ra = []
    for s in coins:
        r = c.execute("SELECT open_time, close FROM klines WHERE symbol=? AND interval='1h' ORDER BY open_time DESC LIMIT 1", (s,)).fetchone()
        if not r:
            continue
        doi = []
        for gio in (24, 168):
            x = c.execute("SELECT close FROM klines WHERE symbol=? AND interval='1h' AND open_time=?", (s, r[0] - gio * GIO)).fetchone()
            doi.append((r[1] / x[0] - 1) if x and x[0] else None)
        ra.append((s, r[1], doi[0], doi[1], bay_gio - r[0] > 4 * GIO))
    return ra


def _doi_chu(v, ky):
    """+0,047 -> 'tăng 4,7% trong 24 giờ'"""
    if v is None:
        return ''
    return '%s %s%% trong %s' % ('tăng' if v >= 0 else 'giảm', ('%.1f' % (abs(v) * 100)).replace('.', ','), ky)


def gon_tom_tat(c, goc, coins, bay_gio):
    ra = []
    gia = _gia_coin(c, coins, bay_gio) if c else []
    btc = next((x for x in gia if x[0] == 'BTCUSDT'), None)
    if btc:
        ra.append('• BTC đang ở %s USDT: %s%s' % (_gia(btc[1]), ', '.join(x for x in (_doi_chu(btc[2], '24 giờ'), _doi_chu(btc[3], '7 ngày')) if x) or 'chưa đủ số để so',
                                               ' (SỐ CŨ – máy chưa cập nhật)' if btc[4] else '.'))
    co = [x for x in gia if x[2] is not None]
    if len(co) >= 3:
        len_ = sum(1 for x in co if x[2] > 0)
        ra.append('• Trong %d coin anh theo dõi: %d coin tăng, %d coin giảm trong 24 giờ qua.' % (len(co), len_, len(co) - len_))
    try:
        xh = _doc_xu_huong(goc).get('BTCUSDT') or {}
        nhom = []
        for ten, ks in (('ngắn hạn', ('1h', '4h')), ('trong ngày', ('8h', '1d')), ('dài hạn', ('1w', '1m'))):
            tt = [(k, (xh.get(k) or {}).get('state')) for k in ks]
            tt = [(k, t) for k, t in tt if t in TEN_XH]
            if not tt:
                continue
            if len({t for _, t in tt}) == 1:
                nhom.append('%s %s' % (ten, TEN_XH[tt[0][1]]))
            else:
                nhom.append('%s chưa rõ (%s)' % (ten, ', '.join('%s %s' % (TEN_KHUNG[k], TEN_XH[t]) for k, t in tt)))
        if nhom:
            ra.append('• Xu hướng BTC: ' + '; '.join(nhom) + '.')
    except Exception:
        pass
    try:
        import lavita_boi_canh as BC
        the = BC.tong_hop(goc, 'BTCUSDT', bay_gio, coins)['the']
        x = next((t for t in the if 'Tham lam' in t['ten'] or 'tham lam' in t['ten']), None)
        if x and not x.get('cu'):
            so, _, chu = str(x['gia_tri']).partition('–')
            ra.append('• Tâm lý thị trường: %s (điểm %s; 0 là rất sợ, 100 là rất tham).' % (chu.strip() or so.strip(), so.strip().replace(' / 100', '/100')))
    except Exception:
        pass
    return ['TÓM TẮT'] + ra if ra else []


def gon_vung_gia(goc):
    import lavita_moc_gia as MG
    x = ((MG.doc_hien_tai(goc) or {}).get('coin') or {}).get('BTCUSDT')
    b = ((x or {}).get('bien_do', {}).get('1d') or {}).get('70')
    if not b:
        return []
    ra = ['HÔM NAY BTC CÓ THỂ ĐI TRONG KHOẢNG NÀO',
          '• Thấp nhất khoảng %s, cao nhất khoảng %s (đúng ở 7 trong 10 ngày; 3 ngày còn lại giá ra ngoài khoảng này).' % (_gia(b['duoi']), _gia(b['tren']))]
    cd = x['sigma'] / x['sigma_thuong'] if x.get('sigma_thuong') else None
    if cd is not None and (cd >= 1.3 or cd < 0.7):
        ra.append('• Giá đang dao động %s hơn bình thường (gấp %s lần mức 30 ngày qua).' % ('MẠNH' if cd >= 1.3 else 'ÍT', ('%.1f' % cd).replace('.', ',')))
    tren = [m for m in x.get('moc') or [] if m['cach'] > 0]
    duoi = [m for m in x.get('moc') or [] if m['cach'] < 0]
    gan = []
    if tren:
        m = min(tren, key=lambda m: m['cach'])
        gan.append('phía trên %s (cách %s)' % (_gia(m['gia']), _pt(m['cach'])))
    if duoi:
        m = max(duoi, key=lambda m: m['cach'])
        gan.append('phía dưới %s (cách %s)' % (_gia(m['gia']), _pt(m['cach'])))
    if gan:
        ra.append('• Mức giá đáng để ý gần nhất: ' + '; '.join(gan) + '.')
    return ra + ['  Khoảng này chỉ nói giá dao động rộng hay hẹp, không nói giá sẽ lên hay xuống.']


def gon_day_dinh(goc):
    import lavita_btc_day_dinh as DD
    p = os.path.join(goc, 'data', 'btc.sqlite')
    if not os.path.isfile(p):
        return []
    ht = DD.hien_tai(DD._doc_dong(p, DD.MUC[-1][0] + 50))
    ms = {m['ten']: m for m in (ht or {}).get('muc', [])}
    ra = []
    for ten, chu in (('30 ngày', '30 ngày qua'), ('1 năm', '1 năm qua')):
        m = ms.get(ten)
        if m:
            ra.append('• So với %s: cao hơn mức thấp nhất %s, thấp hơn mức cao nhất %s.' % (chu, _pt(m['cach_day']).lstrip('+'), _pt(-m['cach_dinh']).lstrip('+')))
    ra += ['• Nến vừa đóng CHẠM mức %s của %s.' % ('thấp nhất' if s['phia'] == 'day' else 'cao nhất', s['ten']) for s in (ht or {}).get('su_kien', [])]
    return ['BTC ĐANG Ở ĐÂU SO VỚI ĐÁY VÀ ĐỈNH'] + ra if ra else []


def gon_dang_chu_y(c, goc, coins, bay_gio):
    """Chi nhung dieu KHAC THUONG hom nay; binh thuong thi khong noi."""
    ra = []
    try:
        x = rsi_ngay_btc(c, bay_gio) if c else None
        if x and (x['rsi'] < 30 or x['rsi'] > 70):
            thap = x['rsi'] < 30
            so_ngay = x['duoi_30'] if thap else x['tren_70']
            d = '• BTC đang bị %s nhiều%s (chỉ số RSI ngày %s; %s).' % (
                'BÁN' if thap else 'MUA', ' suốt %d ngày liền' % so_ngay if so_ngay and so_ngay > 1 else '', ('%.1f' % x['rsi']).replace('.', ','),
                'dưới 30 là bán quá mức' if thap else 'trên 70 là mua quá mức')
            ra.append(d)
            t = x.get('tien_le')
            if t and t.get('n7'):
                ra.append('  Trước đây có %d lần kéo dài tới %d ngày như vậy: 7 ngày sau đó giá cao hơn ở %d lần, thấp hơn ở %d lần. Ít lần nên chỉ để biết, không phải dự báo.' % (
                    t['n7'], t['moc'], t['len7'], t['n7'] - t['len7']))
    except Exception:
        pass
    try:
        import lavita_adx as AD
        tat = (AD.doc_hien_tai(goc) or {}).get('coin') or {}
        dem = {1: 0, -1: 0, 0: 0}
        for v in tat.values():
            if '1d' in v:
                dem[v['1d']['tt']] += 1
        tong = sum(dem.values())
        if tong >= 10:
            ra.append('• Cả thị trường (%d coin lớn, đo trên 14 ngày qua): %d coin đang tăng rõ, %d coin đang giảm rõ, %d coin không rõ hướng.' % (tong, dem[1], dem[-1], dem[0]))
    except Exception:
        pass
    try:
        import lavita_theo_doi as TD
        a, g = TD.tom_tat_adx(goc), TD.tom_tat_vg(goc)
        if a['cho']:
            ra.append('• Luật "coin đang tăng vừa lùi mạnh" hôm nay có %d coin thỏa: %s. Phần mềm chỉ ghi sổ để chấm, không đặt lệnh.' % (
                len(a['cho']), ', '.join(x['coin'][:-4] for x in a['cho'][:8])))
        if g['cho']:
            ra.append('• Luật "mua chờ ở vùng giá thấp" hôm nay ghi %d lệnh mô phỏng: %s. Không phải lệnh thật.' % (
                len(g['cho']), ', '.join(x['coin'][:-4] for x in g['cho'][:8])))
        if not a['cho'] and not g['cho']:
            ra.append('• Hai luật đang theo dõi thử: hôm nay không có trường hợp nào (cả hai cần BTC đang tăng).')
    except Exception:
        pass
    try:
        import lavita_canh_bao_tm as CB
        nk = [x for x in CB.doc(goc)['nhat_ky'] if bay_gio - (x.get('luc') or 0) <= 24 * GIO]
        if nk:
            ra.append('• 24 giờ qua có %d cảnh báo%s. Xem đủ: /canhbao' % (len(nk), ', mới nhất: ' + ((nk[-1].get('gon') or {}).get('td') or nk[-1]['tieu_de']) if nk else ''))
    except Exception:
        pass
    return ['ĐIỀU ĐÁNG CHÚ Ý'] + ra if ra else []


def gon_bang_coin(c, goc, coins, bay_gio):
    gia = _gia_coin(c, coins, bay_gio) if c else []
    gia = [x for x in gia if x[0] != 'BTCUSDT']
    if not gia:
        return []
    try:
        xh = _doc_xu_huong(goc)
    except Exception:
        xh = {}
    ra = []
    for s, g, d24, d7, cu in sorted(gia, key=lambda x: -(x[2] if x[2] is not None else -9)):
        tt = ((xh.get(s) or {}).get('1d') or {}).get('state')
        ra.append('• %s %s · 24 giờ %s%s%s' % (s[:-4], _gia(g), _pt(d24), ' · xu hướng ngày %s' % TEN_XH[tt] if tt in TEN_XH else '', ' · SỐ CŨ' if cu else ''))
    return ['CÁC COIN KHÁC (xếp từ tăng nhiều nhất)'] + ra


def noi_dung_gon(goc=None, bay_gio=None, tuan=False, coins=None):
    """Ban tin GON gui hang ngay: cau ngan, it thuat ngu, chi noi dieu khac thuong. Moi muc loi thi bo qua muc do."""
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    coins = coins or _watchlist(goc)
    lt = time.localtime(bay_gio / 1000)
    ra = ['BẢN TIN %s – %s %s' % ('TUẦN' if tuan else 'SÁNG', THU[lt.tm_wday], time.strftime('%d/%m/%Y', lt))]
    p = os.path.join(goc, 'data', 'btc.sqlite')
    c = sqlite3.connect('file:%s?mode=ro' % p.replace('\\', '/'), uri=True, timeout=30) if os.path.isfile(p) else None
    try:
        for ham in (lambda: gon_tom_tat(c, goc, coins, bay_gio), lambda: gon_vung_gia(goc), lambda: gon_day_dinh(goc), lambda: gon_dang_chu_y(c, goc, coins, bay_gio),
                    lambda: gon_bang_coin(c, goc, coins, bay_gio), lambda: muc_danh_muc(goc)):
            try:
                x = ham()
            except Exception:
                x = []
            if x:
                ra += [''] + x
        if tuan and c:
            ra += muc_tuan(c, goc, coins, bay_gio)
        try:
            sk = muc_suc_khoe(goc, bay_gio)
            if sk and '⚠' in sk[0]:                 # he thong binh thuong thi khong can noi
                ra += [''] + sk
        except Exception:
            pass
    finally:
        if c:
            c.close()
    return '\n'.join(ra + ['', 'Xem thêm: /hinh (hình vẽ) · /bantin daydu (bản đầy đủ số liệu) · /giaithich <từ chưa rõ>', GHI_CHU])


# ---------- gui theo lich ----------
def _gui_mac_dinh(text):
    import lavita_van_hanh as VH
    return VH.gui_telegram(VH._html(text))


def _gui_anh_mac_dinh(anh, chu):
    import lavita_bot_telegram as BOT
    import lavita_van_hanh as VH
    tk, chat = VH._lay_token()
    if not (tk and chat):
        return False
    return bool(BOT.gui_anh_tg(tk, chat, anh, chu).get('ok'))


def gui_hinh(goc=None, coins=None, gui_anh=None, bo_anh=None):
    """G1: gui bo hinh (toan canh, vung gia BTC, BTC giua day va dinh) kem loi giai thich. Loi hinh nao bo qua hinh do - KHONG lam hong ban tin chu. -> so hinh da gui."""
    goc = goc or GOC
    try:
        ds = (bo_anh or __import__('lavita_hinh').bo_anh)(goc, coins or _watchlist(goc))
    except Exception:
        return 0
    so = 0
    for x in ds:
        try:
            so += bool((gui_anh or _gui_anh_mac_dinh)(x['anh'], x['chu']))
        except Exception:
            pass
    return so


def gui_pdf(goc=None, bay_gio=None, tuan=False, coins=None, gui_tep=None):
    """A1: lap PDF ban tin sang (lavita_ban_tin_pdf) va gui bang sendDocument. -> True neu gui duoc."""
    from lavita.tin import lavita_ban_tin_pdf as BTP
    p, chu, ten = BTP.tao_pdf(goc, os.path.join(goc or GOC, 'reports', 'ban_tin_sang.pdf'), bay_gio, tuan, coins)
    return bool((gui_tep or _gui_tep_mac_dinh)(p, ten, chu))


def _gui_tep_mac_dinh(p, ten, chu):
    """Gui 1 tep PDF len Telegram (sendDocument). Loi -> nem loi de ban tin quay ve ban chu."""
    import lavita_bot_telegram as BOT
    import lavita_van_hanh as VH
    tk, chat = VH._lay_token()
    if not (tk and chat):
        raise RuntimeError('chua co token Telegram')
    with open(p, 'rb') as f:
        r = BOT.gui_tep_tg(tk, chat, f.read(), ten, chu)
    if not r.get('ok'):
        raise RuntimeError('Telegram tu choi tep')
    return True


def gui(goc=None, bay_gio=None, tuan=False, gui_ham=None, coins=None, gui_anh=None, bo_anh=None):
    """Gui ngay 1 ban tin: bo hinh truoc (neu bat), roi phan chu (cat theo gioi han Telegram). -> True neu moi phan CHU gui duoc."""
    import lavita_bot_telegram as BOT
    if doc(goc).get('kieu') == 'gop' and doc(goc).get('pdf', True) and gui_ham is None:   # A1 (19/12/2026): ban tin sang = 1 tep PDF (hinh nam trong PDF)
        try:
            return gui_pdf(goc, bay_gio, tuan, coins)
        except Exception:                                              # noqa: BLE001  khong lap / gui duoc PDF -> gui hinh + ban chu nhu cu
            pass
    if doc(goc).get('hinh', True) and (gui_ham is None or gui_anh is not None):      # test truyen gui_ham ma khong truyen gui_anh -> khong ve hinh
        gui_hinh(goc, coins, gui_anh, bo_anh)
    ok = True
    ham = noi_dung_gon
    if doc(goc).get('kieu') == 'gop':                                  # N2: ban gop co giai thich (mac dinh)
        from lavita.tin.lavita_ban_tin_gop import noi_dung_gop as ham
    for phan in BOT.cat(ham(goc, bay_gio, tuan, coins)):
        ok = bool((gui_ham or _gui_mac_dinh)(phan)) and ok
    return ok


def moi_gio(goc=None, bay_gio=None, gui_ham=None, coins=None, log=None):
    """Goi tu lich moi gio: den gio thi gui ban tin sang (Chu nhat kem tuan), moi ngay 1 lan. Khong bao gio nem loi. -> 'ngay' | 'tuan' | None"""
    try:
        goc = goc or GOC
        bay_gio = bay_gio or int(time.time() * 1000)
        d = doc(goc)
        lt = time.localtime(bay_gio / 1000)
        hom_nay = time.strftime('%Y%m%d', lt)
        if not d['bat'] or d['da_gui_ngay'] == hom_nay or not d['gio'] <= lt.tm_hour <= GIO_MUON_NHAT:
            return None
        tuan = bool(d['tuan']) and lt.tm_wday == 6
        if not gui(goc, bay_gio, tuan, gui_ham, coins):
            if log:
                log('Ban tin: gui Telegram khong duoc (thu lai gio sau)')
            return None
        d['da_gui_ngay'] = hom_nay
        if tuan:
            d['da_gui_tuan'] = hom_nay
        _ghi(d, goc)
        if log:
            log('Ban tin %s: da gui' % ('tuan' if tuan else 'sang'))
        return 'tuan' if tuan else 'ngay'
    except Exception as e:
        if log:
            log('Ban tin loi: %s' % e)
        return None


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass
    print((noi_dung if '--day-du' in sys.argv else noi_dung_gon)(tuan='--tuan' in sys.argv))
