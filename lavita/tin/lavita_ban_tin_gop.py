# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - BAN TIN SANG GOP (N2, 17/12/2026): 1 ban tin thay cho 2 tin luc 07:00 (ban tin sang gon + bao cao du bao chi tiet).
Moi muc: SO LIEU roi 1-2 dong "↳ Ý nghĩa" giai thich con so do noi gi va tac dong ra sao. Cau giai thich sinh theo so lieu hom nay
(khong phai cau co dinh), chi noi dieu so lieu ho tro - khong du doan gia, khong khuyen nghi mua / ban.

Muc: tom tat · su kien vi mo 10 ngay · khoang gia BTC 1 ngay / 1 tuan · xu huong BTC + moc dao chieu · BTC giua day va dinh ·
dieu dang chu y · do tin cay du bao · cac coin theo doi · top 50 noi bat · danh muc · (Chu nhat) tuan qua · he thong (chi khi co van de).
Chi DOC data\btc.sqlite + reports\*.json; moi muc loi thi bo qua muc do. Su kien vi mo can pandas (btcf.events) - thieu thi bo muc.
Chi tiet tung coin van xem bang lenh /btc, /eth ... ; ban cu: /bantin gon, /bantin daydu.
"""
import json, os, sqlite3, sys, time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))

from lavita.tin import lavita_ban_tin as BT       # noqa: E402

GIO = 3600000
Y = '  ↳ Ý nghĩa: '
TD = '  ↳ Tác động: '
TEN_KHUNG = BT.TEN_KHUNG
TEN_TT = {1: 'TĂNG', 0: 'ĐI NGANG', -1: 'GIẢM'}
LAST_N = 60                     # nhu btcf.forecast.score_summary: moi coin lay 60 lan cham gan nhat


def _ty(v):
    return ('%.0f%%' % (v * 100)) if v is not None else '–'


def _pt_tuyet_doi(v):
    return ('%.1f%%' % (abs(v) * 100)).replace('.', ',')


# ---------- so lieu ----------
def du_bao_moi(c, s, hz):
    r = c.execute('SELECT price_now, q05, q15, q50, q85, q95, p_up, model, created_ts FROM forecasts WHERE symbol=? AND horizon=? '
                  'ORDER BY created_ts DESC LIMIT 1', (s, hz)).fetchone()
    if not r:
        return None
    return dict(zip(('gia', 'q05', 'q15', 'q50', 'q85', 'q95', 'p_up', 'model', 'luc'), r))


def do_tin_cay(c, khung=('1h', '4h', '8h', '1d', '1w')):
    """-> {khung: dict(n, h70, h90, huong)} gop moi coin, moi coin LAST_N lan cham gan nhat (giong score_summary)."""
    ra = {}
    for hz in khung:
        r = c.execute('SELECT COUNT(*), AVG(hit70), AVG(hit90), AVG(up_correct) FROM ('
                      ' SELECT hit70, hit90, up_correct, ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY created_ts DESC) AS k'
                      ' FROM forecasts WHERE horizon=? AND scored_ts IS NOT NULL) WHERE k<=?', (hz, LAST_N)).fetchone()
        if r and r[0] >= 10:
            ra[hz] = dict(n=r[0], h70=r[1], h90=r[2], huong=r[3])
    return ra


def _universe(goc):
    try:
        with open(os.path.join(goc, 'data', 'universe.json'), encoding='utf-8') as f:
            return [x['symbol'] for x in json.load(f)['coins']]
    except (OSError, ValueError, KeyError):
        return []


# ---------- tung muc ----------
def muc_tom_tat(c, goc, coins, bay_gio):
    ra = BT.gon_tom_tat(c, goc, coins, bay_gio)
    if not ra:
        return []
    xh = {}
    try:
        xh = BT._doc_xu_huong(goc).get('BTCUSDT') or {}
    except Exception:
        pass
    ngan = [(xh.get(k) or {}).get('state') for k in ('1h', '4h')]
    dai = [(xh.get(k) or {}).get('state') for k in ('1d', '1w')]
    if dai == [-1, -1] and 1 in ngan:
        ra.append(Y + 'BTC đang bật lên trong ngắn hạn nhưng xu hướng ngày và tuần vẫn giảm. Nhịp tăng kiểu này là "hồi trong xu hướng giảm" '
                  'cho tới khi xu hướng ngày đổi sang tăng (mốc ở mục Xu hướng bên dưới).')
    elif dai == [-1, -1]:
        ra.append(Y + 'Mọi khung lớn đều giảm: bên bán đang chiếm ưu thế, các nhịp hồi dễ bị bán lại.')
    elif dai == [1, 1] and -1 in ngan:
        ra.append(Y + 'Xu hướng ngày và tuần vẫn tăng, giảm ngắn hạn hiện tại là điều chỉnh trong xu hướng tăng cho tới khi xu hướng ngày gãy.')
    elif dai == [1, 1]:
        ra.append(Y + 'Mọi khung lớn đều tăng: bên mua đang chiếm ưu thế.')
    elif None not in dai:
        ra.append(Y + 'Khung ngày và khung tuần chưa cùng hướng: thị trường đang chuyển trạng thái, tín hiệu xu hướng kém tin cậy hơn bình thường.')
    if any('sợ hãi cực độ' in x.lower() for x in ra):
        ra.append(Y + 'Sợ hãi cực độ = đa số người chơi đang bán hoặc đứng ngoài. Trạng thái này có thể kéo dài nhiều tuần; '
                  'riêng nó không phải tín hiệu mua hay bán.')
    elif any('tham lam cực độ' in x.lower() for x in ra):
        ra.append(Y + 'Tham lam cực độ = đa số đang mua đuổi, đòn bẩy thường cao; khi đảo chiều dễ có cú giảm nhanh vì thanh lý dây chuyền.')
    return ra


def muc_su_kien(bay_gio):
    from datetime import datetime, timezone
    from btcf import events
    now = datetime.fromtimestamp(bay_gio / 1000, timezone.utc)
    up = events.upcoming(now, 24 * 10)
    if not up:
        return []
    ra = ['SỰ KIỆN 10 NGÀY TỚI']
    for ten, t in up[:5]:
        con = (t - now).total_seconds() / 3600
        ra.append('• %s: %s (còn %s)' % (ten, time.strftime('%H:%M %d/%m', time.localtime(t.timestamp())),
                                         ('%d giờ' % con) if con < 48 else ('%d ngày' % (con // 24))))
    ra.append(TD + 'Quanh giờ công bố, giá thường dao động mạnh và nhanh hơn bình thường; vùng giá dự báo dễ bị phá hơn, '
              'lệnh dừng lỗ đặt sát giá dễ bị quét.')
    return ra


def muc_khoang_gia(c, goc):
    ra = ['KHOẢNG GIÁ BTC THEO DỰ BÁO']
    rong = {}
    for hz, ten in (('1d', '1 ngày tới'), ('1w', '1 tuần tới')):
        f = du_bao_moi(c, 'BTCUSDT', hz)
        if not f:
            continue
        rong[hz] = (f['q85'] - f['q15']) / 2 / f['gia']
        ra.append('• %s: %s – %s (70%%) · %s – %s (90%%) · tức khoảng ±%s quanh giá' % (
            ten, BT._gia(f['q15']), BT._gia(f['q85']), BT._gia(f['q05']), BT._gia(f['q95']), _pt_tuyet_doi(rong[hz])))
    if len(ra) == 1:
        return []
    ra.append(Y + 'Vùng 70% = khoảng 7 trong 10 lần giá cuối kỳ nằm trong; vùng 90% = 9 trong 10 lần. '
              'Đây là độ RỘNG dao động, không nói giá sẽ lên hay xuống.')
    ra.append(TD + 'Mức dừng lỗ / chốt lời đặt trong vùng 70% dễ bị chạm chỉ vì dao động bình thường; '
              'đặt ngoài vùng 90% thì thường chỉ bị chạm khi có biến động bất thường. '
              'Vùng càng rộng thì cùng một khối lượng, rủi ro lỗ mỗi lệnh càng lớn.')
    try:
        import lavita_moc_gia as MG
        x = ((MG.doc_hien_tai(goc) or {}).get('coin') or {}).get('BTCUSDT') or {}
        cd = x['sigma'] / x['sigma_thuong'] if x.get('sigma_thuong') else None
        if cd is not None:
            if cd >= 1.3:
                ra.append('• Dao động hiện tại MẠNH gấp %s lần mức bình thường 30 ngày qua → vùng giá đang rộng hơn thường lệ.' % ('%.1f' % cd).replace('.', ','))
            elif cd < 0.7:
                ra.append('• Dao động hiện tại chỉ bằng %s mức bình thường 30 ngày qua. Giai đoạn yên ắng thường không kéo dài; '
                          'khi giá bứt ra thì hay đi mạnh.' % ('%.1f' % cd).replace('.', ','))
        tren = [m for m in x.get('moc') or [] if m['cach'] > 0]
        duoi = [m for m in x.get('moc') or [] if m['cach'] < 0]
        gan = []
        if tren:
            m = min(tren, key=lambda m: m['cach'])
            gan.append('kháng cự %s (%s)' % (BT._gia(m['gia']), BT._pt(m['cach'])))
        if duoi:
            m = max(duoi, key=lambda m: m['cach'])
            gan.append('hỗ trợ %s (%s)' % (BT._gia(m['gia']), BT._pt(m['cach'])))
        if gan:
            ra.append('• Mức giá gần nhất: ' + ' · '.join(gan))
            ra.append(Y + 'Kháng cự là nơi trước đây giá hay bị bán xuống, hỗ trợ là nơi hay được mua lên. '
                      'Giá đóng nến vượt qua một mức thì mức đó thường đổi vai (kháng cự thành hỗ trợ và ngược lại).')
    except Exception:
        pass
    return ra


def muc_xu_huong(goc):
    xh = BT._doc_xu_huong(goc).get('BTCUSDT') or {}
    ra = []
    for k in ('1d', '1w'):
        v = xh.get(k)
        if not v or v.get('state') not in TEN_TT:
            continue
        gia = v.get('close')
        if v['state'] == -1:
            moc = v['swing_hi']
            d = '• Khung %s: %s · đổi sang TĂNG nếu nến %s đóng trên %s' % (TEN_KHUNG[k], TEN_TT[-1], 'ngày' if k == '1d' else 'tuần', BT._gia(moc))
        elif v['state'] == 1:
            moc = v['swing_lo']
            d = '• Khung %s: %s · gãy xu hướng nếu nến %s đóng dưới %s' % (TEN_KHUNG[k], TEN_TT[1], 'ngày' if k == '1d' else 'tuần', BT._gia(moc))
        else:
            moc = None
            d = '• Khung %s: ĐI NGANG trong %s – %s' % (TEN_KHUNG[k], BT._gia(v['swing_lo']), BT._gia(v['swing_hi']))
        if moc and gia:
            d += ' (cách giá đóng nến gần nhất %s)' % BT._pt(moc / gia - 1)
        ra.append(d)
        if v.get('div') == 1 and v['state'] <= 0:
            ra.append('  ⚠ Phân kỳ dương: giá làm đáy thấp hơn nhưng lực giảm yếu đi. '
                      'Thường xuất hiện trước khi xu hướng giảm chậm lại hoặc đảo chiều, nhưng chỉ đáng tin khi giá vượt được mốc ở trên.')
        if v.get('div') == -1 and v['state'] >= 0:
            ra.append('  ⚠ Phân kỳ âm: giá làm đỉnh cao hơn nhưng lực tăng yếu đi - dấu hiệu xu hướng tăng đang mất sức.')
        if v.get('overext'):
            ra.append('  ⚠ Giá đang cách đường trung bình xa bất thường. Sau trạng thái này giá có thể có nhịp %s kỹ thuật về gần trung bình, '
                      'kể cả khi xu hướng chưa đổi.' % ('hồi' if v['overext'] < 0 else 'điều chỉnh'))
    if not ra:
        return []
    return ['XU HƯỚNG BTC VÀ MỐC ĐẢO CHIỀU'] + ra + [
        Y + 'Xu hướng chỉ đổi khi giá ĐÓNG NẾN qua mốc; chạm rồi rút lại chưa tính. '
            'Mốc càng xa giá thì xu hướng hiện tại càng khó đảo trong vài ngày tới.']


def muc_day_dinh(goc):
    ra = BT.gon_day_dinh(goc)
    if not ra:
        return []
    try:
        import lavita_btc_day_dinh as DD
        ht = DD.hien_tai(DD._doc_dong(os.path.join(goc, 'data', 'btc.sqlite'), DD.MUC[-1][0] + 50))
        nam = {m['ten']: m for m in (ht or {}).get('muc', [])}.get('1 năm')
        if nam and nam['cach_day'] < 0.05:
            ra.append(Y + 'BTC đang sát đáy 1 năm. Nhiều lệnh dừng lỗ thường nằm ngay dưới đáy cũ: nếu thủng, giá hay giảm nhanh thêm; '
                      'nếu giữ được, đáy này trở thành mốc hỗ trợ quan trọng.')
        elif nam and abs(nam['cach_dinh']) < 0.05:
            ra.append(Y + 'BTC đang sát đỉnh 1 năm: vượt được thì không còn kháng cự cũ phía trên, thất bại thì dễ bị chốt lời.')
        elif nam:
            ra.append(Y + 'Cho biết giá đang ở phần thấp hay phần cao của khoảng giá 30 ngày / 1 năm. '
                      'Đáy và đỉnh cũ là các mốc nhiều người đặt lệnh, nên giá tới gần chúng thường dao động mạnh hơn.')
    except Exception:
        pass
    return ra


def muc_dang_chu_y(c, goc, coins, bay_gio):
    ra = BT.gon_dang_chu_y(c, goc, coins, bay_gio)
    try:
        import lavita_adx as AD
        dem = {1: 0, -1: 0, 0: 0}
        for v in ((AD.doc_hien_tai(goc) or {}).get('coin') or {}).values():
            if '1d' in v:
                dem[v['1d']['tt']] += 1
        tong = sum(dem.values())
        if ra and tong >= 10:
            if dem[-1] >= tong * 0.6:
                ra.append(Y + 'Giảm lan rộng gần như cả thị trường, không riêng BTC. Lúc này từng coin riêng lẻ rất khó đi ngược chiều chung.')
            elif dem[1] >= tong * 0.6:
                ra.append(Y + 'Tăng lan rộng gần như cả thị trường: dòng tiền đang vào diện rộng, không chỉ vài coin.')
    except Exception:
        pass
    return ra


def muc_do_tin_cay(c):
    sm = do_tin_cay(c)
    if not sm:
        return []
    ra = ['DỰ BÁO GẦN ĐÂY ĐÚNG ĐẾN ĐÂU (mọi coin, %d lần gần nhất mỗi coin)' % LAST_N]
    for hz, s in sm.items():
        ra.append('• %s: vùng 70%% trúng %s · vùng 90%% trúng %s · đoán chiều đúng %s' % (TEN_KHUNG[hz], _ty(s['h70']), _ty(s['h90']), _ty(s['huong'])))
    lech = [TEN_KHUNG[hz] for hz, s in sm.items() if s['h70'] < 0.6 or s['h90'] < 0.8]
    ra.append(Y + 'Vùng 70% nên trúng khoảng 70%, vùng 90% khoảng 90%. Gần mức đó = vùng giá đáng tin để ước độ dao động.')
    if lech:
        ra.append('  ⚠ Khung %s gần đây trúng thấp hơn cam kết - thường do một đợt biến động mạnh vừa qua; '
                  'mô hình tự nới vùng theo biến động mới nên độ trúng thường trở lại sau vài tuần.' % ', '.join(lech))
    huong = [s['huong'] for hz, s in sm.items() if hz != '1w' and s['huong'] is not None]
    if huong and max(huong) < 0.56:
        ra.append(Y + 'Đoán chiều đúng chỉ quanh 50% = gần như tung đồng xu. Vì vậy phần mềm KHÔNG dùng được để đoán giá lên hay xuống; '
                  'chỉ dùng vùng giá để biết giá có thể đi xa đến đâu.')
    if (sm.get('1w') or {}).get('huong') is not None:
        ra.append('  Khung 1 tuần: các dự báo của mọi coin đến hạn cùng vài tuần nên con số đoán chiều chỉ phản ánh vài tuần thị trường - '
                  'chưa đủ để tin.')
    return ra


def muc_coin(c, goc, coins, bay_gio):
    gia = [x for x in (BT._gia_coin(c, coins, bay_gio) if c else []) if x[0] != 'BTCUSDT']
    if not gia:
        return []
    try:
        xh = BT._doc_xu_huong(goc)
    except Exception:
        xh = {}
    btc7 = next((x[3] for x in BT._gia_coin(c, ['BTCUSDT'], bay_gio)), None)
    ra = ['CÁC COIN ĐANG THEO DÕI (xếp theo 24 giờ)']
    rong, manh = {}, []
    for s, g, d24, d7, cu in sorted(gia, key=lambda x: -(x[2] if x[2] is not None else -9)):
        f = du_bao_moi(c, s, '1d')
        r = (f['q85'] - f['q15']) / 2 / f['gia'] if f else None
        if r is not None:
            rong[s] = r
        tt = ((xh.get(s) or {}).get('1d') or {}).get('state')
        so_btc = (d7 - btc7) if d7 is not None and btc7 is not None else None
        if so_btc is not None and so_btc >= 0.05:
            manh.append(s[:-4])
        ra.append('• %s %s · 24 giờ %s · dao động 1 ngày ±%s%s%s%s' % (
            s[:-4], BT._gia(g), BT._pt(d24), _pt_tuyet_doi(r) if r is not None else '–',
            ' · xu hướng ngày %s' % BT.TEN_XH[tt] if tt in BT.TEN_XH else '',
            ' · 7 ngày %s so với BTC' % BT._pt(so_btc) if so_btc is not None else '', ' · SỐ CŨ' if cu else ''))
    ra.append(Y + '"Dao động 1 ngày ±x%" = nửa độ rộng vùng 70% của dự báo 1 ngày: ngày bình thường giá đi trong khoảng đó. '
              '"7 ngày so với BTC" dương = coin mạnh hơn BTC trong tuần qua.')
    fb = du_bao_moi(c, 'BTCUSDT', '1d')
    r_btc = (fb['q85'] - fb['q15']) / 2 / fb['gia'] if fb else None
    if rong:
        s = max(rong, key=rong.get)
        ra.append(TD + 'Dao động lớn nhất: %s (±%s/ngày)%s.' % (
            s[:-4], _pt_tuyet_doi(rong[s]),
            ' - cùng số tiền, rủi ro mỗi ngày gấp khoảng %s lần BTC' % ('%.1f' % (rong[s] / r_btc)).replace('.', ',') if r_btc else ''))
    if manh:
        ra.append('  Mạnh hơn BTC rõ (≥ 5%% trong 7 ngày): %s. Cho biết tiền đang nghiêng về các coin này trong tuần qua; '
                  'không bảo đảm sẽ tiếp tục.' % ', '.join(manh))
    return ra


def muc_top(c, goc, coins):
    tat = _universe(goc)
    uni = [s for s in tat if s not in coins]
    rong = []
    for s in uni:
        f = du_bao_moi(c, s, '1d')
        if f and f['gia'] and (f['q85'] - f['q15']) / 2 / f['gia'] >= 0.002:      # bo coin gan nhu khong dao dong (stablecoin)
            rong.append((s, (f['q85'] - f['q15']) / 2 / f['gia']))
    if len(rong) < 5:
        return []
    rong.sort(key=lambda x: -x[1])
    ra = ['TOP %d COIN VỐN HÓA LỚN (phần ngoài danh sách theo dõi)' % len(tat)]
    ra.append('• Dao động dự kiến 1 ngày lớn nhất: ' + ', '.join('%s ±%s' % (s[:-4], _pt_tuyet_doi(r)) for s, r in rong[:5]))
    ra.append('• Ít dao động nhất: ' + ', '.join('%s ±%s' % (s[:-4], _pt_tuyet_doi(r)) for s, r in rong[::-1][:3]))
    ra.append(Y + 'Coin dao động lớn có thể lời nhanh nhưng lỗ cũng nhanh tương ứng; độ rộng không cho biết chiều.')
    return ra


# ---------- chien luoc da kiem dinh (N3, 17/12/2026): chi doc ket qua nghien cuu da co, khong tinh lai ----------
NHOM_TRONG_NGAY = [          # (ten nhom, ten dong trong reports\nghien_cuu\trong_ngay.json hoac None, ly do chua do)
    ('ORB – phá biên đầu phiên', 'Phá biên đầu phiên (ORB)', ''),
    ('Hồi quy về trung bình (VWAP ±2σ)', 'Hồi quy về VWAP', ''),
    ('Quét thanh khoản (PDH/PDL, biên phiên Á)', 'Quét thanh khoản (PDH/PDL, phiên Á)', ''),
    ('Nén biên độ (Bollinger trong Keltner)', 'Nén biến động (BB trong Keltner)', ''),
    ('Dòng lệnh (CVD, sổ lệnh)', None, 'cần dữ liệu từng giao dịch / sổ lệnh, máy chưa có'),
    ('Vị thế phái sinh (OI, funding)', None, 'máy có funding / OI theo giờ, chưa đo'),
    ('Chênh lệch giá (basis, Coinbase premium, lệch pha)', None, 'cần giá spot–futures và nhiều sàn cùng lúc, máy chưa có'),
    ('Theo tin vĩ mô (CPI, FOMC)', None, 'máy có lịch sự kiện + nến 5/15 phút, chưa đo'),
]


def _doc_json(goc, *duong):
    with open(os.path.join(goc, 'reports', *duong), encoding='utf-8') as f:
        return json.load(f)


def muc_chien_luoc(goc):
    ra = []
    dong_tn = {}
    try:
        tn = _doc_json(goc, 'nghien_cuu', 'trong_ngay.json')
        bang = next(b for b in tn['bang'] if '15m' in b['tieu_de'])
        dong_tn = {d[0]: d for d in bang['dong']}
    except Exception:
        pass
    if dong_tn:
        ra.append('• Trong ngày (nến 15 phút BTC, từ 2024, phí + trượt 0,12%/lệnh):')
        for ten, khoa, ly_do in NHOM_TRONG_NGAY:
            d = dong_tn.get(khoa) if khoa else None
            if d:
                hon = 'đoán chiều tốt hơn vào ngẫu nhiên' if 'mô hình hơn' in d[9] else 'không hơn vào ngẫu nhiên'
                ra.append('  – %s: %s lệnh, thắng %s, lời TB %s/lệnh trước phí, %s/lệnh SAU phí · %s' % (ten, d[6], d[7], d[8], d[10], hon))
            else:
                ra.append('  – %s: chưa kiểm định (%s)' % (ten, ly_do or 'không có trong kết quả'))
        try:
            orb = _doc_json(goc, 'nghien_cuu', 'orb.json').get('hien_tai')
            if orb:
                ra.append('  – Xem kỹ ORB: ' + orb)
        except Exception:
            pass
    try:
        cl = _doc_json(goc, 'chien_luoc', 'ket_qua.json')
        b = next((x for x in cl.get('ds') or [] if x.get('coin') == 'BTCUSDT' and x.get('co')), None)
        if b and b.get('ngoai_mau'):
            nm = b['ngoai_mau']
            nhan = {'dat': 'ĐẠT', 'chua_du': 'CHƯA ĐỦ BẰNG CHỨNG', 'khong_dat': 'KHÔNG ĐẠT'}.get(b.get('nhan'), b.get('nhan'))
            ra.append('• Vài ngày đến 1 tuần (%s quy tắc mua spot, chọn lại mỗi 90 ngày, chấm ngoài mẫu, đo %s): %d lệnh, thắng %s, '
                      'lời TB %s/lệnh, cộng dồn %s (mua rồi giữ cùng giai đoạn %s) · %s' % (
                          cl.get('so_quy_tac', '?'), time.strftime('%d/%m/%Y', time.localtime(cl['tao_luc'] / 1000)), nm['so_lenh'],
                          _ty(nm['ty_le_thang']), BT._pt(nm['lai_tb']), BT._pt(nm['lai']), BT._pt(b['mua_giu']), nhan))
    except Exception:
        pass
    if not ra:
        return []
    ra.append('• Theo tháng: chưa có quy tắc vào / ra nào được kiểm định; chỉ có vùng giá và xu hướng tháng.')
    co_loi = any(d and not d[10].startswith('−') for d in dong_tn.values()) if dong_tn else False
    if co_loi:
        ra.append(Y + 'Có mô hình lời sau phí trên dữ liệu quá khứ - xem kỹ ở trang Nghiên cứu trước khi tin; quá khứ không bảo đảm tương lai.')
    else:
        ra.append(Y + 'Chưa quy tắc nào đã đo có lời sau phí. Lợi thế trước phí (nếu có) nhỏ hơn phí + trượt giá, nên càng vào nhiều lệnh '
                  'thì càng lỗ dần. Mô tả "hiệu quả" của một chiến lược chỉ đáng tin khi đã đo được lời SAU phí trên dữ liệu chưa thấy trước.')
    return ['CHIẾN LƯỢC GIAO DỊCH BTC ĐÃ KIỂM ĐỊNH (số đo quá khứ, không phải khuyến nghị)'] + ra


# ---------- ghep ----------
def noi_dung_gop(goc=None, bay_gio=None, tuan=False, coins=None):
    """Ban tin sang gop: so lieu + giai thich y nghia / tac dong. Moi muc loi thi bo qua muc do."""
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    coins = coins or BT._watchlist(goc)
    lt = time.localtime(bay_gio / 1000)
    ra = ['BẢN TIN %s – %s %s' % ('TUẦN' if tuan else 'SÁNG', BT.THU[lt.tm_wday], time.strftime('%d/%m/%Y', lt)),
          'Mỗi mục: số liệu, rồi dòng "↳" giải thích số đó nói gì và ảnh hưởng thế nào.']
    p = os.path.join(goc, 'data', 'btc.sqlite')
    c = sqlite3.connect('file:%s?mode=ro' % p.replace('\\', '/'), uri=True, timeout=30) if os.path.isfile(p) else None
    try:
        muc = [lambda: muc_tom_tat(c, goc, coins, bay_gio) if c else [],
               lambda: muc_su_kien(bay_gio),
               lambda: muc_khoang_gia(c, goc) if c else [],
               lambda: muc_xu_huong(goc),
               lambda: muc_day_dinh(goc),
               lambda: muc_dang_chu_y(c, goc, coins, bay_gio),
               lambda: muc_coin(c, goc, coins, bay_gio),
               lambda: muc_top(c, goc, coins) if c else [],
               lambda: muc_do_tin_cay(c) if c else [],
               lambda: muc_chien_luoc(goc),
               lambda: BT.muc_danh_muc(goc)]
        for ham in muc:
            try:
                x = ham()
            except Exception:
                x = []
            if x:
                ra += [''] + x
        if tuan and c:
            ra += BT.muc_tuan(c, goc, coins, bay_gio)
        try:
            sk = BT.muc_suc_khoe(goc, bay_gio)
            if sk and '⚠' in sk[0]:
                ra += [''] + sk
        except Exception:
            pass
    finally:
        if c:
            c.close()
    return '\n'.join(ra + ['', 'Chi tiết từng coin (vùng giá 6 khung, thanh lý, so với BTC): /btc · /eth … · Hình: /hinh · '
                               'Bản ngắn: /bantin gon · Đủ số liệu: /bantin daydu · Chưa rõ từ nào: /giaithich <từ>', BT.GHI_CHU])


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass
    print(noi_dung_gop(tuan='--tuan' in sys.argv))
