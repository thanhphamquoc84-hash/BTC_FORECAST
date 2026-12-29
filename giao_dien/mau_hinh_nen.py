# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - NHAN DIEN MAU HINH NEN (20/12/2026) cho trang "Nen truc tiep" (chi thu vien chuan, chay ca bang _python).

Nhan dien tren NEN DA DONG (khong dung nen dang chay), moi mau chi dung nen <= nen cuoi cua mau:
  1 nen : Doji (thuong / chuon chuon / bia mo / chan dai), Con xoay, Marubozu tang / giam,
          Bua / Nguoi treo co (rau duoi dai), Bua nguoc / Sao bang (rau tren dai)
  2 nen : Nhan chim tang / giam, Harami tang / giam, Xuyen tang (Piercing), May den (Dark cloud), Day nhip / Dinh nhip (Tweezer)
  3 nen : Sao mai / Sao hom, Ba chang linh trang / Ba con qua den, Ba nen trong tang / giam
Boi canh (chi dung nen TRUOC mau): xu huong 5 nen truoc (theo ATR), vi tri so voi day / dinh 24 nen.
Trang thai: nen sau dong vuot gia dong cua mau theo dung huong = "đã xác nhận"; dong qua cuc tri ben kia = "bị phủ định".
So do lich su (tuy chon): python giao_dien\mau_hinh_nen.py --do  -> reports\nghien_cuu\mau_hinh_nen.json
  vao gia mo nen sau mau, giu GIU nen, phi + truot PHI; chi cho mau co huong. So do qua khu, khong phai khuyen nghi dau tu.
"""
import json, os, sys, time

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIEN_TRU = 'Số liệu tham khảo, không phải khuyến nghị đầu tư.'
GIU = 4                     # so nen giu khi do lich su
PHI = 0.0012                # phi + truot ca 2 chieu (nhu nhom trong ngay)
XU_NEN = 5                  # so nen xet xu huong truoc mau
XU_ATR = 1.0                # doi >= 1 ATR trong XU_NEN nen -> co xu huong
VUNG = 24                   # so nen xet day / dinh gan
IT_MAU = 100                # duoi so lan nay -> "it mau" (vd 34 lan lai +0,08% van co the chi la may rui)

# ma -> (ten tieng Viet, ten tieng Anh, huong +1 tang / -1 giam / 0 trung tinh, so nen, y nghia, can xu huong truoc: 'giam' / 'tang' / None)
MAU = {
    'doji':             ('Doji', 'Doji', 0, 1, 'Thân rất nhỏ: mua và bán cân bằng, thị trường do dự.', None),
    'doji_chuon_chuon': ('Doji chuồn chuồn', 'Dragonfly Doji', 1, 1, 'Giá bị đạp sâu rồi kéo về sát giá mở: bên mua đỡ mạnh ở dưới.', 'giam'),
    'doji_bia_mo':      ('Doji bia mộ', 'Gravestone Doji', -1, 1, 'Giá bị đẩy cao rồi rơi về sát giá mở: bên bán chặn mạnh ở trên.', 'tang'),
    'doji_chan_dai':    ('Doji chân dài', 'Long-legged Doji', 0, 1, 'Râu dài cả hai phía, thân rất nhỏ: giằng co mạnh, dễ đổi hướng.', None),
    'con_xoay':         ('Con xoay', 'Spinning Top', 0, 1, 'Thân nhỏ, râu hai đầu: lực mua và bán đều yếu, chờ thêm nến.', None),
    'marubozu_tang':    ('Marubozu tăng', 'Bullish Marubozu', 1, 1, 'Thân xanh dài gần như không râu: bên mua kiểm soát cả cây nến.', None),
    'marubozu_giam':    ('Marubozu giảm', 'Bearish Marubozu', -1, 1, 'Thân đỏ dài gần như không râu: bên bán kiểm soát cả cây nến.', None),
    'bua':              ('Búa', 'Hammer', 1, 1, 'Sau nhịp giảm, râu dưới dài ≥ 2 lần thân: giá bị bán sâu nhưng được mua lại.', 'giam'),
    'nguoi_treo_co':    ('Người treo cổ', 'Hanging Man', -1, 1, 'Sau nhịp tăng, râu dưới dài: đã có lực bán mạnh xuất hiện ở đỉnh.', 'tang'),
    'bua_nguoc':        ('Búa ngược', 'Inverted Hammer', 1, 1, 'Sau nhịp giảm, râu trên dài: bên mua đã thử đẩy lên, cần nến sau xác nhận.', 'giam'),
    'sao_bang':         ('Sao băng', 'Shooting Star', -1, 1, 'Sau nhịp tăng, râu trên dài ≥ 2 lần thân: giá bị xả ngay khi lên cao.', 'tang'),
    'rau_duoi':         ('Nến rút chân dưới', 'Pin bar (lower wick)', 1, 1, 'Râu dưới dài nhưng không ở cuối nhịp giảm: tín hiệu yếu.', None),
    'rau_tren':         ('Nến râu trên dài', 'Pin bar (upper wick)', -1, 1, 'Râu trên dài nhưng không ở cuối nhịp tăng: tín hiệu yếu.', None),
    'nhan_chim_tang':   ('Nhấn chìm tăng', 'Bullish Engulfing', 1, 2, 'Thân xanh bao trọn thân đỏ trước: bên mua giành lại quyền kiểm soát.', 'giam'),
    'nhan_chim_giam':   ('Nhấn chìm giảm', 'Bearish Engulfing', -1, 2, 'Thân đỏ bao trọn thân xanh trước: bên bán giành lại quyền kiểm soát.', 'tang'),
    'harami_tang':      ('Harami tăng', 'Bullish Harami', 1, 2, 'Nến nhỏ nằm gọn trong thân đỏ dài trước: đà giảm chững lại.', 'giam'),
    'harami_giam':      ('Harami giảm', 'Bearish Harami', -1, 2, 'Nến nhỏ nằm gọn trong thân xanh dài trước: đà tăng chững lại.', 'tang'),
    'xuyen_tang':       ('Xuyên tăng', 'Piercing Line', 1, 2, 'Sau nến đỏ dài, nến xanh đóng cửa trên nửa thân nến đỏ.', 'giam'),
    'may_den':          ('Mây đen che phủ', 'Dark Cloud Cover', -1, 2, 'Sau nến xanh dài, nến đỏ đóng cửa dưới nửa thân nến xanh.', 'tang'),
    'day_nhip':         ('Đáy nhíp', 'Tweezer Bottom', 1, 2, 'Hai nến có đáy gần bằng nhau, nến sau tăng: vùng đáy được giữ 2 lần.', 'giam'),
    'dinh_nhip':        ('Đỉnh nhíp', 'Tweezer Top', -1, 2, 'Hai nến có đỉnh gần bằng nhau, nến sau giảm: vùng đỉnh bị chặn 2 lần.', 'tang'),
    'sao_mai':          ('Sao mai', 'Morning Star', 1, 3, 'Nến đỏ dài, nến thân nhỏ, rồi nến xanh đóng trên nửa nến đỏ: đảo chiều tăng 3 nến.', 'giam'),
    'sao_hom':          ('Sao hôm', 'Evening Star', -1, 3, 'Nến xanh dài, nến thân nhỏ, rồi nến đỏ đóng dưới nửa nến xanh: đảo chiều giảm 3 nến.', 'tang'),
    'ba_linh_trang':    ('Ba chàng lính trắng', 'Three White Soldiers', 1, 3, 'Ba nến xanh thân dài liên tiếp, mỗi nến đóng cao hơn: bên mua áp đảo.', None),
    'ba_qua_den':       ('Ba con quạ đen', 'Three Black Crows', -1, 3, 'Ba nến đỏ thân dài liên tiếp, mỗi nến đóng thấp hơn: bên bán áp đảo.', None),
    'ba_trong_tang':    ('Ba nến trong tăng', 'Three Inside Up', 1, 3, 'Harami tăng rồi nến thứ ba đóng trên giá mở nến đỏ đầu: xác nhận đảo chiều tăng.', 'giam'),
    'ba_trong_giam':    ('Ba nến trong giảm', 'Three Inside Down', -1, 3, 'Harami giảm rồi nến thứ ba đóng dưới giá mở nến xanh đầu: xác nhận đảo chiều giảm.', 'tang'),
    'inside_bar':       ('Inside Bar (Nến trong nến)', 'Inside Bar', 0, 2, 'Toàn bộ biên độ nến sau nằm gọn trong nến mẹ trước: giá đang nén chờ bung mạnh.', None),
    'outside_tang':     ('Outside Bar tăng', 'Bullish Outside Bar', 1, 2, 'Nến xanh quét cả đỉnh và đáy nến trước rồi đóng vượt đỉnh: lực mua áp đảo.', None),
    'outside_giam':     ('Outside Bar giảm', 'Bearish Outside Bar', -1, 2, 'Nến đỏ quét cả đỉnh và đáy nến trước rồi đóng thủng đáy: lực bán áp đảo.', None),
    'duong_sat_tang':   ('Đường sắt tăng', 'Bullish Railroad Tracks', 1, 2, 'Hai nến thân dài ngang nhau ngược chiều (đỏ rồi xanh): đảo chiều chữ V tăng mạnh.', 'giam'),
    'duong_sat_giam':   ('Đường sắt giảm', 'Bearish Railroad Tracks', -1, 2, 'Hai nến thân dài ngang nhau ngược chiều (xanh rồi đỏ): đảo chiều chữ V giảm mạnh.', 'tang'),
    'fakey_tang':       ('Fakey phá giả tăng', 'Bullish Fakey', 1, 3, 'Inside Bar rồi nến 3 quét râu thủng đáy bẫy phe bán và rút chân đóng tăng: tín hiệu bẫy gấu mạnh.', None),
    'fakey_giam':       ('Fakey phá giả giảm', 'Bearish Fakey', -1, 3, 'Inside Bar rồi nến 3 quét râu vượt đỉnh bẫy phe mua và rút xuống đóng giảm: tín hiệu bẫy bò mạnh.', None),
    'ba_ngoai_tang':    ('Ba nến ngoài tăng', 'Three Outside Up', 1, 3, 'Nhấn chìm tăng kèm nến 3 xanh đóng cao hơn: xác nhận đảo chiều tăng rõ ràng.', 'giam'),
    'ba_ngoai_giam':    ('Ba nến ngoài giảm', 'Three Outside Down', -1, 3, 'Nhấn chìm giảm kèm nến 3 đỏ đóng thấp hơn: xác nhận đảo chiều giảm rõ ràng.', 'tang'),
    'sao_mai_doji':     ('Sao mai Doji', 'Morning Doji Star', 1, 3, 'Nến đỏ dài, nến giữa là Doji do dự, rồi nến xanh đóng trên nửa nến đỏ: đảo chiều tăng mạnh.', 'giam'),
    'sao_hom_doji':     ('Sao hôm Doji', 'Evening Doji Star', -1, 3, 'Nến xanh dài, nến giữa là Doji do dự, rồi nến đỏ đóng dưới nửa nến xanh: đảo chiều giảm mạnh.', 'tang'),
    'ba_nhip_tang':     ('Ba nhịp nghỉ tăng', 'Rising Three Methods', 1, 5, 'Nến xanh dài, 3 nến nhỏ điều chỉnh gọn trong biên, rồi nến 5 xanh phá đỉnh: tiếp diễn tăng.', 'tang'),
    'ba_nhip_giam':     ('Ba nhịp nghỉ giảm', 'Falling Three Methods', -1, 5, 'Nến đỏ dài, 3 nến nhỏ hồi nhẹ gọn trong biên, rồi nến 5 đỏ phá đáy: tiếp diễn giảm.', 'giam'),
}


def _atr_ds(nen, n=14):
    """ATR Wilder tai tung nen (chi dung nen <= i)."""
    ra, a = [], None
    for i, x in enumerate(nen):
        tr = x['h'] - x['l'] if i == 0 else max(x['h'] - x['l'], abs(x['h'] - nen[i - 1]['c']), abs(x['l'] - nen[i - 1]['c']))
        a = tr if a is None else (a * (n - 1) + tr) / n if i >= n else (a * i + tr) / (i + 1)
        ra.append(a)
    return ra


def _s(x):
    """So do 1 nen: (than, bien do, rau tren, rau duoi, tang, giam, giua than)."""
    o, h, l, c = x['o'], x['h'], x['l'], x['c']
    return abs(c - o), max(h - l, 1e-12), h - max(o, c), min(o, c) - l, c > o, c < o, (o + c) / 2.0


def _xu_huong(nen, i, atr):
    """Xu huong XU_NEN nen ket thuc o nen i-1 (truoc mau bat dau o i): 'tang' / 'giam' / 'ngang'."""
    if i - 1 - XU_NEN < 0 or atr <= 0:
        return 'ngang'
    d = (nen[i - 1]['c'] - nen[i - 1 - XU_NEN]['c']) / atr
    return 'tang' if d >= XU_ATR else ('giam' if d <= -XU_ATR else 'ngang')


def mau_tai(nen, i, atr=None):
    """Cac mau ket thuc o nen i (da dong). -> list ma (3 nen truoc, 1 nen sau). Chi dung nen <= i."""
    atr = atr if atr is not None else _atr_ds(nen[:i + 1])
    a = atr[i - 1] if i >= 1 else atr[i]
    if a <= 0:
        return []
    x = nen[i]
    th, rg, tr, du, tang, giam, giua = _s(x)
    ra = []
    # ---- 5 nen (tiep dien xu huong: Rising / Falling Three Methods)
    if i >= 4:
        n0, n1, n2, n3 = nen[i - 4], nen[i - 3], nen[i - 2], nen[i - 1]
        th0, _, _, _, t0, g0, _ = _s(n0)
        mid_hi = max(n1['h'], n2['h'], n3['h'])
        mid_lo = min(n1['l'], n2['l'], n3['l'])
        mid_nho = all(abs(z['c'] - z['o']) <= 0.65 * th0 for z in (n1, n2, n3))
        if t0 and th0 >= 0.8 * a and mid_nho and mid_hi <= n0['h'] and mid_lo >= n0['l'] and tang and th >= 0.6 * a and x['c'] > n0['h']:
            ra.append('ba_nhip_tang')
        if g0 and th0 >= 0.8 * a and mid_nho and mid_hi <= n0['h'] and mid_lo >= n0['l'] and giam and th >= 0.6 * a and x['c'] < n0['l']:
            ra.append('ba_nhip_giam')
    # ---- 3 nen
    if i >= 2:
        p2, p1 = nen[i - 2], nen[i - 1]
        th2, _, _, _, t2, g2, m2 = _s(p2)
        th1, rg1, tr1, _, t1, g1, _ = _s(p1)
        xu3 = _xu_huong(nen, i - 2, a)
        if g2 and th2 >= 0.6 * a and th1 <= 0.35 * th2 and max(p1['o'], p1['c']) <= p2['c'] + 0.25 * th2 and tang and x['c'] >= m2 and xu3 == 'giam':
            ra.append('sao_mai_doji' if th1 <= 0.1 * rg1 else 'sao_mai')
        if t2 and th2 >= 0.6 * a and th1 <= 0.35 * th2 and min(p1['o'], p1['c']) >= p2['c'] - 0.25 * th2 and giam and x['c'] <= m2 and xu3 == 'tang':
            ra.append('sao_hom_doji' if th1 <= 0.1 * rg1 else 'sao_hom')
        ba = (p2, p1, x)
        if all(z['c'] > z['o'] and abs(z['c'] - z['o']) >= 0.5 * a and (z['h'] - z['c']) <= 0.3 * abs(z['c'] - z['o']) for z in ba) and \
                p2['c'] < p1['c'] < x['c'] and p2['o'] <= p1['o'] <= p2['c'] and p1['o'] <= x['o'] <= p1['c']:
            ra.append('ba_linh_trang')
        if all(z['c'] < z['o'] and abs(z['c'] - z['o']) >= 0.5 * a and (z['c'] - z['l']) <= 0.3 * abs(z['c'] - z['o']) for z in ba) and \
                p2['c'] > p1['c'] > x['c'] and p2['c'] <= p1['o'] <= p2['o'] and p1['c'] <= x['o'] <= p1['o']:
            ra.append('ba_qua_den')
        if _harami(p2, p1, a, 1) and tang and x['c'] > p2['o'] and xu3 == 'giam':
            ra.append('ba_trong_tang')
        if _harami(p2, p1, a, -1) and giam and x['c'] < p2['o'] and xu3 == 'tang':
            ra.append('ba_trong_giam')
        # Three Outside Up / Down (Nhan chim + nen 3 xac nhan)
        if g2 and t1 and th2 >= 0.2 * a and p1['c'] >= p2['o'] and p1['o'] <= p2['c'] and th1 > th2 and tang and x['c'] > p1['c'] and xu3 == 'giam':
            ra.append('ba_ngoai_tang')
        if t2 and g1 and th2 >= 0.2 * a and p1['c'] <= p2['o'] and p1['o'] >= p2['c'] and th1 > th2 and giam and x['c'] < p1['c'] and xu3 == 'tang':
            ra.append('ba_ngoai_giam')
        # Fakey (Inside Bar + nen 3 quet rau pha gia roi rut chan)
        la_ib = (p1['h'] <= p2['h'] and p1['l'] >= p2['l'] and (p2['h'] - p2['l']) >= 0.6 * a)
        if la_ib and x['l'] < p1['l'] and x['c'] > p1['l'] and tang and x['c'] >= (p1['h'] + p1['l']) / 2.0:
            ra.append('fakey_tang')
        if la_ib and x['h'] > p1['h'] and x['c'] < p1['h'] and giam and x['c'] <= (p1['h'] + p1['l']) / 2.0:
            ra.append('fakey_giam')
    # ---- 2 nen
    if i >= 1:
        p = nen[i - 1]
        thp, rgp, _, _, tp, gp, mp = _s(p)
        xu2 = _xu_huong(nen, i - 1, a)
        if gp and tang and thp >= 0.1 * a and x['c'] >= p['o'] and x['o'] <= p['c'] and th > thp and xu2 == 'giam':
            ra.append('nhan_chim_tang')
        if tp and giam and thp >= 0.1 * a and x['c'] <= p['o'] and x['o'] >= p['c'] and th > thp and xu2 == 'tang':
            ra.append('nhan_chim_giam')
        if _harami(p, x, a, 1) and xu2 == 'giam':
            ra.append('harami_tang')
        if _harami(p, x, a, -1) and xu2 == 'tang':
            ra.append('harami_giam')
        if gp and thp >= 0.6 * a and tang and x['o'] <= p['c'] + 0.05 * thp and mp < x['c'] < p['o'] and xu2 == 'giam':
            ra.append('xuyen_tang')
        if tp and thp >= 0.6 * a and giam and x['o'] >= p['c'] - 0.05 * thp and p['o'] < x['c'] < mp and xu2 == 'tang':
            ra.append('may_den')
        if gp and tang and abs(x['l'] - p['l']) <= 0.1 * a and thp >= 0.2 * a and th >= 0.2 * a and xu2 == 'giam':
            ra.append('day_nhip')
        if tp and giam and abs(x['h'] - p['h']) <= 0.1 * a and thp >= 0.2 * a and th >= 0.2 * a and xu2 == 'tang':
            ra.append('dinh_nhip')
        # Inside Bar / Outside Bar / Railroad Tracks
        if rgp >= 0.6 * a and x['h'] <= p['h'] and x['l'] >= p['l'] and rg <= 0.85 * rgp:
            ra.append('inside_bar')
        if rg >= 0.8 * a and x['h'] > p['h'] and x['l'] < p['l']:
            if tang and x['c'] > p['h']:
                ra.append('outside_tang')
            elif giam and x['c'] < p['l']:
                ra.append('outside_giam')
        if gp and tang and thp >= 0.8 * a and th >= 0.8 * a and 0.75 <= th / thp <= 1.33 and thp >= 0.65 * rgp and th >= 0.65 * rg and xu2 == 'giam':
            ra.append('duong_sat_tang')
        if tp and giam and thp >= 0.8 * a and th >= 0.8 * a and 0.75 <= th / thp <= 1.33 and thp >= 0.65 * rgp and th >= 0.65 * rg and xu2 == 'tang':
            ra.append('duong_sat_giam')
    # ---- 1 nen (nen qua nho so voi ATR -> bo, de tranh nhieu)
    if rg >= 0.3 * a:
        xu1 = _xu_huong(nen, i, a)
        if th <= 0.1 * rg:
            if tr <= 0.1 * rg and du >= 0.6 * rg:
                ra.append('doji_chuon_chuon' if xu1 == 'giam' else 'doji')
            elif du <= 0.1 * rg and tr >= 0.6 * rg:
                ra.append('doji_bia_mo' if xu1 == 'tang' else 'doji')
            elif tr >= 0.3 * rg and du >= 0.3 * rg and rg >= 1.2 * a:
                ra.append('doji_chan_dai')
            else:
                ra.append('doji')
        elif du >= 2 * th and tr <= 0.25 * rg:
            ra.append('bua' if xu1 == 'giam' else ('nguoi_treo_co' if xu1 == 'tang' else 'rau_duoi'))
        elif tr >= 2 * th and du <= 0.25 * rg:
            ra.append('bua_nguoc' if xu1 == 'giam' else ('sao_bang' if xu1 == 'tang' else 'rau_tren'))
        elif th >= 0.9 * rg and rg >= 0.8 * a:
            ra.append('marubozu_tang' if tang else 'marubozu_giam')
        elif th <= 0.3 * rg and tr >= 0.25 * rg and du >= 0.25 * rg:
            ra.append('con_xoay')
    return ra


def _harami(me, con, a, huong):
    """Nen `con` nam gon trong than nen `me` dai, nguoc mau. huong +1: me do -> harami tang; -1: me xanh -> harami giam."""
    thm = abs(me['c'] - me['o'])
    thc = abs(con['c'] - con['o'])
    if thm < 0.6 * a or thc > 0.5 * thm:
        return False
    tren, duoi = max(me['o'], me['c']), min(me['o'], me['c'])
    trong = duoi <= min(con['o'], con['c']) and max(con['o'], con['c']) <= tren
    if huong > 0:
        return me['c'] < me['o'] and con['c'] >= con['o'] and trong
    return me['c'] > me['o'] and con['c'] <= con['o'] and trong


def _trang_thai(nen, i, huong, so_nen):
    """Nen sau mau (i+1, da dong) dong vuot gia dong cua mau theo huong -> xac nhan; dong qua cuc tri ben kia cua mau -> phu dinh."""
    if huong == 0:
        return 'trung_tinh'
    if i + 1 >= len(nen):
        return 'cho'
    n = nen[i + 1]
    lo = min(z['l'] for z in nen[i - so_nen + 1:i + 1])
    hi = max(z['h'] for z in nen[i - so_nen + 1:i + 1])
    if (huong > 0 and n['c'] < lo) or (huong < 0 and n['c'] > hi):
        return 'phu_dinh'
    if (huong > 0 and n['c'] > nen[i]['c']) or (huong < 0 and n['c'] < nen[i]['c']):
        return 'xac_nhan'
    return 'chua_ro'


TEN_TT = {'cho': 'chờ nến sau xác nhận', 'xac_nhan': 'đã xác nhận (nến sau đi đúng hướng)', 'phu_dinh': 'bị phủ định (nến sau đóng ngược qua mẫu)',
          'chua_ro': 'chưa rõ (nến sau chưa đi tiếp)', 'trung_tinh': 'mẫu trung tính – chỉ báo do dự'}
TEN_XH = {'tang': 'sau nhịp tăng', 'giam': 'sau nhịp giảm', 'ngang': 'khi giá đi ngang'}


def quet(nen, tu=0):
    """Quet cac nen DA DONG nen[tu:] (nen truyen vao chi gom nen da dong). -> list dict, nen moi nhat truoc.
    dict: i, t, ma, ten, en, huong, so_nen, y_nghia, xu_huong, vi_tri, trang_thai, ten_trang_thai, dung_boi_canh."""
    if len(nen) < 3:
        return []
    atr = _atr_ds(nen)
    ra = []
    for i in range(max(1, tu), len(nen)):
        ma_ds = mau_tai(nen, i, atr)
        if not ma_ds:
            continue
        a = atr[i - 1]
        for ma in ma_ds:
            ten, en, huong, so_nen, y, can = MAU[ma]
            dau = i - so_nen + 1
            xh = _xu_huong(nen, dau, a)
            win = nen[max(0, dau - VUNG):dau]
            vi = ''
            if win and a > 0:
                if min(z['l'] for z in nen[dau:i + 1]) <= min(z['l'] for z in win) + 0.5 * a:
                    vi = 'sát đáy %d nến' % len(win)
                elif max(z['h'] for z in nen[dau:i + 1]) >= max(z['h'] for z in win) - 0.5 * a:
                    vi = 'sát đỉnh %d nến' % len(win)
            tt = _trang_thai(nen, i, huong, so_nen)
            ra.append(dict(i=i, t=nen[i]['t'], ma=ma, ten=ten, en=en, huong=huong, so_nen=so_nen, y_nghia=y, xu_huong=TEN_XH[xh], vi_tri=vi,
                           trang_thai=tt, ten_trang_thai=TEN_TT[tt],
                           dung_boi_canh=bool(huong and ((huong > 0 and vi.startswith('sát đáy')) or (huong < 0 and vi.startswith('sát đỉnh'))))))
    ra.sort(key=lambda z: (-z['i'], -z['so_nen']))
    return ra


# ====================== SO DO LICH SU (chi doc CSDL) ======================
def _p(x):
    return ('%+.3f%%' % (x * 100)).replace('.', ',').replace('-', '−')


def thong_ke(nen, giu=GIU, phi=PHI):
    """Moi mau co huong: vao gia mo nen sau mau, ra gia dong sau `giu` nen. -> {ma: dict(n, dung, tb_truoc, tb_sau)}; them '_moi_nen' = moc so sanh
    (mua o MOI nen, cung cach vao / ra) de biet mau co hon binh thuong khong."""
    atr = _atr_ds(nen)
    gop = {}
    moi = []
    for i in range(1, len(nen) - giu - 1):
        r = nen[i + giu]['c'] / nen[i + 1]['o'] - 1
        moi.append(r)
        for ma in mau_tai(nen, i, atr):
            h = MAU[ma][2]
            if h:
                gop.setdefault(ma, []).append(h * r)
    ra = {}
    for ma, ds in gop.items():
        n = len(ds)
        ra[ma] = dict(n=n, dung=sum(1 for v in ds if v > 0) / n, dung_sau_phi=sum(1 for v in ds if v - phi > 0) / n,
                      tb_truoc=sum(ds) / n, tb_sau=sum(ds) / n - phi)
    if moi:
        m = len(moi)
        ra['_moi_nen'] = dict(n=m, tang=sum(1 for v in moi if v > 0) / m, tb=sum(moi) / m,
                              tang_sau_phi=sum(1 for v in moi if v - phi > 0) / m, giam_sau_phi=sum(1 for v in moi if -v - phi > 0) / m)
    return ra


def moc_moi_nen(nen, giu=GIU, phi=PHI, huong=1, loc=None):
    """Moc so sanh cho 1 chieu: vao lenh o MOI nen (cung cach vao / ra voi mau: mo nen sau -> dong sau `giu` nen).
    loc(t) -> chi tinh nen thoa dieu kien (vd theo nam). -> dict(n, win %, raw %, net %) hoac None. Win tinh SAU phi."""
    n = w = 0
    s = 0.0
    for i in range(1, len(nen) - giu - 1):
        if loc is not None and not loc(nen[i]['t']):
            continue
        vao = nen[i + 1]['o']
        if vao <= 0:
            continue
        r = huong * (nen[i + giu]['c'] - vao) / vao
        n += 1
        s += r
        if r - phi > 0:
            w += 1
    if not n:
        return None
    return dict(n=n, win=round(w / n * 100.0, 1), raw=round(s / n * 100.0, 3), net=round((s / n - phi) * 100.0, 3))


def moc_tu_thong_ke(moi, huong=1, phi=PHI):
    """Doi '_moi_nen' (trong JSON do_lich_su) sang dict(n, win, raw, net) theo chieu. win=None neu JSON cu chua co so sau phi."""
    if not moi or not moi.get('n'):
        return None
    tb = huong * float(moi.get('tb', 0.0))
    w = moi.get('tang_sau_phi' if huong == 1 else 'giam_sau_phi')
    return dict(n=int(moi['n']), win=round(w * 100.0, 1) if w is not None else None,
                raw=round(tb * 100.0, 3), net=round((tb - phi) * 100.0, 3))


def _doc_db(p, khung, sym='BTCUSDT'):
    import sqlite3
    c = sqlite3.connect('file:%s?mode=ro' % p.replace('\\', '/'), uri=True, timeout=30)
    try:
        r = c.execute('SELECT open_time, open, high, low, close FROM klines WHERE symbol=? AND interval=? ORDER BY open_time', (sym, khung)).fetchall()
    finally:
        c.close()
    return [dict(t=int(a[0]), o=a[1], h=a[2], l=a[3], c=a[4]) for a in r]


def _file(goc):
    return os.path.join(goc, 'reports', 'nghien_cuu', 'mau_hinh_nen.json')


def do_lich_su(goc=None, log=None):
    """Do lich su BTC cho cac khung co trong may (5m, 15m: nen_ngan.sqlite; 1h: btc.sqlite) -> ghi JSON. Chi doc CSDL."""
    goc = goc or GOC
    nguon = [('5m', 'nen_ngan.sqlite'), ('15m', 'nen_ngan.sqlite'), ('1h', 'btc.sqlite')]
    kq = dict(tao_luc=int(time.time() * 1000), giu=GIU, phi=PHI, coin='BTCUSDT', khung={})
    for khung, f in nguon:
        p = os.path.join(goc, 'data', f)
        if not os.path.isfile(p):
            continue
        nen = _doc_db(p, khung)
        if len(nen) < 500:
            continue
        mot = dict(tu=nen[0]['t'], den=nen[-1]['t'], so_nen=len(nen), tat_ca=thong_ke(nen))
        moc12 = nen[-1]['t'] - 365 * 86400000
        k = next((j for j, z in enumerate(nen) if z['t'] >= moc12), len(nen))
        mot['gan_12'] = thong_ke(nen[max(0, k - 30):])
        kq['khung'][khung] = mot
        if log:
            log('%s: %d nen' % (khung, len(nen)))
    p = _file(goc)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tam', 'w', encoding='utf-8') as fo:
        json.dump(kq, fo, ensure_ascii=False)
    os.replace(p + '.tam', p)
    return kq


KHUNG_MS = {'5m': 300000, '15m': 900000}
API_NEN = ('https://api.binance.com', 'https://data-api.binance.vision')


def tai_nen_moi(goc=None, khung=('5m', '15m'), sym='BTCUSDT', bay_gio=None, _mo=None, log=None):
    """Bo sung nen DA DONG tu sau nen cuoi trong data\\nen_ngan.sqlite den nay (API cong khai Binance, moi lan 1000 nen).
    Kho thang data.binance.vision chi co thang da xong -> phan thang dang chay lay qua API. INSERT OR REPLACE: file thang tai sau ghi de, khong trung.
    Khong danh dau bang da_tai (de lich Chu nhat van tai file thang day du). -> {khung: so nen them}."""
    import sqlite3, urllib.request
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    mo = _mo or urllib.request.urlopen
    p = os.path.join(goc, 'data', 'nen_ngan.sqlite')
    if not os.path.isfile(p):
        raise RuntimeError('Chưa có data\\nen_ngan.sqlite (chạy lavita_tai_nen_ngan.py trước).')
    c = sqlite3.connect(p, timeout=60)
    ra = {}
    try:
        for k in khung:
            ms = KHUNG_MS[k]
            cuoi = c.execute('SELECT MAX(open_time) FROM klines WHERE symbol=? AND interval=?', (sym, k)).fetchone()[0]
            tu = (cuoi + ms) if cuoi else bay_gio - 30 * 86400000
            them = 0
            while tu + ms <= bay_gio:
                a, loi = None, ''
                for g in API_NEN:
                    try:
                        rq = urllib.request.Request('%s/api/v3/klines?symbol=%s&interval=%s&startTime=%d&limit=1000' % (g, sym, k, tu),
                                                    headers={'User-Agent': 'BTC_FORECAST/1.0'})
                        with mo(rq, timeout=20) as r:
                            a = json.loads(r.read().decode('utf-8'))
                        break
                    except Exception as e:                         # noqa: BLE001 - thu dia chi du phong
                        loi = type(e).__name__
                if a is None:
                    raise RuntimeError('Không tải được nến %s từ Binance (%s).' % (k, loi))
                dong = [(sym, k, int(x[0]), float(x[1]), float(x[2]), float(x[3]), float(x[4]), float(x[5])) for x in a if int(x[0]) + ms <= bay_gio]
                if not dong:
                    break
                c.executemany('INSERT OR REPLACE INTO klines VALUES (?,?,?,?,?,?,?,?)', dong)
                c.commit()
                them += len(dong)
                tu = dong[-1][2] + ms
                if len(a) < 1000:
                    break
            ra[k] = them
            if log:
                log('%s: thêm %d nến' % (k, them))
    finally:
        c.close()
    return ra


import threading                                                    # noqa: E402
_VIEC = dict(dang_chay=False, buoc='', loi='', xong_luc=None, them={})
_KHOA = threading.Lock()


def trang_thai_cap_nhat(goc=None):
    ls = doc_lich_su(goc)
    with _KHOA:
        d = dict(_VIEC)
    d['do_luc'] = ls.get('tao_luc') if ls else None
    d['du_lieu_den'] = {k: v.get('den') for k, v in ((ls or {}).get('khung') or {}).items()}
    return d


def cap_nhat(goc=None, nen=True, _tai=None, _do=None):
    """Chay NEN (luong rieng): tai nen moi (nen=True) roi do lai lich su. Dang chay thi khong chay chong. -> trang thai."""
    goc = goc or GOC
    with _KHOA:
        if _VIEC['dang_chay']:
            return dict(_VIEC, da_dang_chay=True)
        _VIEC.update(dang_chay=True, buoc='Đang tải nến mới từ Binance…' if nen else 'Đang đo lại lịch sử…', loi='', them={})

    def dat(**kw):
        with _KHOA:
            _VIEC.update(**kw)

    def chay():
        try:
            if nen:
                try:
                    dat(them=(_tai or tai_nen_moi)(goc))
                except Exception as e:                             # noqa: BLE001 - mat mang: van do lai tren du lieu dang co
                    dat(loi='%s Đã đo lại trên dữ liệu đang có.' % e)
            dat(buoc='Đang đo lại lịch sử mẫu nến…')
            (_do or do_lich_su)(goc)
            dat(dang_chay=False, buoc='Xong', xong_luc=int(time.time() * 1000))
        except Exception as e:                                     # noqa: BLE001
            dat(dang_chay=False, buoc='Lỗi', loi='%s: %s' % (type(e).__name__, e))
    t = threading.Thread(target=chay, name='cap_nhat_mau_nen', daemon=True)
    t.start()
    return dict(_VIEC, _luong=t)


_NHO = {}


def doc_lich_su(goc=None):
    """Doc JSON so do (nho theo thoi diem sua tep). Chua co -> None."""
    p = _file(goc or GOC)
    try:
        m = os.path.getmtime(p)
    except OSError:
        return None
    if _NHO.get('m') != m:
        try:
            with open(p, encoding='utf-8') as f:
                _NHO.update(m=m, d=json.load(f))
        except (OSError, ValueError):
            return None
    return _NHO.get('d')


def danh_gia_lich_su(ls, khung, ma):
    """-> dict(nhan, cau) cho 1 mau o 1 khung; khong co so do -> None.
    Nhan: 'it_mau' (< IT_MAU lan),'co_loi_the' (sau phi > 0), 'nhinh' (truoc phi > muc moi nen nhung khong du bu phi), 'khong'."""
    k = ((ls or {}).get('khung') or {}).get(khung)
    if not k:
        return None
    x = (k.get('tat_ca') or {}).get(ma)
    if not x:
        return None
    g = (k.get('gan_12') or {}).get(ma) or {}
    moi = (k.get('tat_ca') or {}).get('_moi_nen') or {}
    nen_moi = MAU[ma][2] * moi.get('tb', 0.0)          # cung huong, vao o moi nen
    if x['n'] < IT_MAU:
        nhan = 'it_mau'
    elif x['tb_sau'] > 0:
        nhan = 'co_loi_the'
    elif x['tb_truoc'] > nen_moi + 0.0002:
        nhan = 'nhinh'
    else:
        nhan = 'khong'
    cau = 'BTC %s từ %s: %d lần, đúng hướng sau %d nến %.0f%%, TB trước phí %s, sau phí %s/lệnh' % (
        khung, time.strftime('%Y', time.localtime(k['tu'] / 1000)), x['n'], ls.get('giu', GIU), x['dung'] * 100, _p(x['tb_truoc']), _p(x['tb_sau']))
    if g.get('n'):
        cau += ' · 12 tháng: %d lần, %s sau phí' % (g['n'], _p(g['tb_sau']))
    return dict(nhan=nhan, cau=cau + '.', n=x['n'], dung=x['dung'], tb_truoc=x['tb_truoc'], tb_sau=x['tb_sau'])


TEN_DG = {'co_loi_the': 'có lợi thế sau phí', 'nhinh': 'nhỉnh hơn bình thường nhưng không đủ bù phí', 'khong': 'không hơn nến bình thường',
          'it_mau': 'ít mẫu, chưa đủ để đánh giá'}


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass
    if '--do' in sys.argv:
        t0 = time.time()
        kq = do_lich_su(log=print)
        for khung, mot in kq['khung'].items():
            print('== %s (giữ %d nến, phí %.2f%%) ==' % (khung, GIU, PHI * 100))
            for ma in sorted(MAU, key=lambda m: -(mot['tat_ca'].get(m) or {}).get('n', 0)):
                dg = danh_gia_lich_su(kq, khung, ma)
                if dg:
                    print('  %-22s %s → %s' % (MAU[ma][0], dg['cau'], TEN_DG[dg['nhan']]))
        print('Xong (%.0fs) -> %s' % (time.time() - t0, _file(GOC)))
    else:
        print(__doc__)
