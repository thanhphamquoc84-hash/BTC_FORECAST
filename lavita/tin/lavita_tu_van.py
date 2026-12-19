# -*- coding: utf-8 -*-
r"""LAVITA N7 (19/12/2026) - TU VAN TUNG CHIEN LUOC qua Telegram: /tuvan (danh sach + nhan xet ngan 36 chien luoc), /tuvan 7 (1 chien luoc).
Moi chien luoc: 1) danh gia chung (lich su sau phi, 12 thang, so voi vao ngau nhien -> CO LOI THE / YEU / KHONG CO)
2) LUC NAY: tin hieu 30 phut qua, giai doan BTC hien tai chien luoc thuong lam the nao, chi so luc nay o vung tot / xau cua chien luoc
3) LENH 7 NGAY QUA + nguyen nhan thang / thua (duong gia sau luc vao) 4) GOI Y DIEU CHINH de thu (khong phai lenh mua / ban).
Chi doc: reports\nghien_cuu\chien_luoc_giai_doan.json, quy_luat_lenh.json, data\btc.sqlite, nen Binance. Khong can matplotlib.
"""
import os, sys, time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)

GHI_CHU = 'Số đo quá khứ, sau phí – để hiểu chiến lược, không phải khuyến nghị mua / bán.'
NGAY_GAN = 7


def _pt(v, so=2):
    if v is None:
        return '–'
    return ('%+.*f%%' % (so, v * 100)).replace('.', ',').replace('-', '−')


def _gt(ma, v):
    from lavita.nghien_cuu import lavita_quy_luat_lenh as QL
    if v is None:
        return '–'
    k = QL.KIEU_CS.get(ma, 'x')
    if k == 'pt':
        return _pt(v, 1)
    if k == 'pt3':
        return _pt(v, 3)
    if k == 'so':
        return '%.0f' % v
    return ('%.2f' % v).replace('.', ',')


def _khoang(ma, o):
    if o['tu'] is None:
        return 'dưới %s' % _gt(ma, o['den'])
    if o['den'] is None:
        return 'từ %s trở lên' % _gt(ma, o['tu'])
    return 'từ %s đến %s' % (_gt(ma, o['tu']), _gt(ma, o['den']))


def _gio(ms, kieu='%d/%m %H:%M'):
    return time.strftime(kieu, time.localtime(ms / 1000))


def danh_gia(x):
    """-> (nhan, giai thich) danh gia chung 1 chien luoc tu so lieu lich su."""
    t, g, r = x['tong'], x.get('gan_12') or {}, x.get('ngau_nhien') or {}
    hon = r.get('hon')
    if t['so'] < 30:
        return 'ÍT MẪU', 'mới %d lệnh trong lịch sử – chưa đủ để đánh giá.' % t['so']
    if t['tb'] <= 0:
        return 'KHÔNG CÓ LỢI THẾ', 'lịch sử lỗ sau phí (%s/lệnh)%s.' % (_pt(t['tb']), (' và không hơn vào ngẫu nhiên' if hon is not None and hon < 0.8 else ''))
    if hon is not None and hon < 0.8:
        return 'LỢI THẾ YẾU', 'có lời %s/lệnh nhưng chỉ hơn vào ngẫu nhiên %.0f%% số lần thử – phần lớn lời đến từ BTC tăng chung.' % (_pt(t['tb']), hon * 100)
    if g.get('so') and g['tb'] <= 0:
        return 'CÓ LỢI THẾ NHƯNG ĐANG YẾU ĐI', 'cả lịch sử %s/lệnh, hơn vào ngẫu nhiên; nhưng 12 tháng gần nhất %s/lệnh (%d lệnh%s).' % (
            _pt(t['tb']), _pt(g['tb']), g['so'], ', ít mẫu' if g.get('it_mau') else '')
    return 'CÓ LỢI THẾ', 'lời %s/lệnh sau phí, thắng %.0f%%, hơn vào ngẫu nhiên%s.' % (
        _pt(t['tb']), t['thang'] * 100, (', 12 tháng gần nhất %s/lệnh' % _pt(g['tb'])) if g.get('so') else '')


def _giai_doan(x, r30):
    if r30 is None:
        return None
    ten = 'BTC đang tăng' if r30 > 0.10 else ('BTC đang giảm' if r30 < -0.10 else 'BTC đi ngang')
    for o in (x.get('theo') or {}).get('xu_huong') or []:
        if o['ten'].startswith(ten):
            return o
    return dict(ten=ten + ' (30 ngày %s)' % _pt(r30, 1), so=0)


def _cat_ten(t, toi_da=90):
    """Nhom D: cat ten dai o ranh gioi chu / dau phay, khong cat giua tu (truoc day '... cắt lỗ 5%, c')."""
    if len(t) <= toi_da:
        return t
    return t[:toi_da].rsplit(' ', 1)[0].rstrip(',;– ') + '…'


def danh_sach(goc=None):
    from lavita.nghien_cuu import lavita_chien_luoc_giai_doan as GD
    kq = GD.doc(goc or GOC)
    if not kq or not kq.get('ds'):
        return 'Chưa có kết quả chiến lược (máy đo sáng Chủ nhật).'
    nhom = {}
    for x in kq['ds']:
        nhom.setdefault(danh_gia(x)[0], []).append(x)
    ra = ['TƯ VẤN CHIẾN LƯỢC – gõ /tuvan <số> để xem 1 chiến lược (vd /tuvan 34)', '']
    for nh in ('CÓ LỢI THẾ', 'CÓ LỢI THẾ NHƯNG ĐANG YẾU ĐI', 'LỢI THẾ YẾU', 'ÍT MẪU', 'KHÔNG CÓ LỢI THẾ'):
        if nhom.get(nh):
            ra.append('%s (%d):' % (nh, len(nhom[nh])))
            ra += ['  /tuvan %d – %s · %s/lệnh' % (x['so'], _cat_ten(x['ten']), _pt(x['tong']['tb'])) for x in nhom[nh]]
            ra.append('')
    ra.append(GHI_CHU)
    return '\n'.join(ra)


MIEN_TRU = 'Số liệu tham khảo, không phải khuyến nghị đầu tư.'
THU_TU = ('CÓ LỢI THẾ', 'CÓ LỢI THẾ NHƯNG ĐANG YẾU ĐI', 'LỢI THẾ YẾU', 'ÍT MẪU', 'KHÔNG CÓ LỢI THẾ')


def _ngay_do(kq):
    return time.strftime('%d/%m', time.localtime(kq['tao_luc'] / 1000))


def tin_danh_sach(kq):
    """B4 (19/12/2026) /chienluoc theo mau chung: 1 tin gon, xep theo danh gia; chi tiet /chienluoc <so>, PDF /tuvan <so>."""
    if not kq or not kq.get('ds'):
        return 'Chưa có kết quả chia giai đoạn (máy tự đo lại sáng Chủ nhật; chạy tay: python -m lavita.nghien_cuu.lavita_chien_luoc_giai_doan).'
    nhom = {}
    for x in kq['ds']:
        nhom.setdefault(danh_gia(x)[0], []).append(x)
    dat = [x['so'] for x in kq['ds'] if (x.get('hien_tai') or {}).get('dat')]
    kl = '%d chiến lược: %s' % (len(kq['ds']), ', '.join('%d %s' % (len(nhom[k]), k.lower()) for k in THU_TU if nhom.get(k)))
    kl += ('. Lúc này đang thỏa điều kiện: %s' % ', '.join(map(str, dat))) if dat else ''
    ra = ['CHIẾN LƯỢC BTC ĐÃ KIỂM ĐỊNH – đo %s' % _ngay_do(kq), 'KẾT LUẬN: ' + kl + '.']
    n = 0
    for k in THU_TU:
        xs = nhom.get(k)
        if not xs:
            continue
        n += 1
        if k == 'KHÔNG CÓ LỢI THẾ':
            ra += ['', '%d) %s (%d): %s' % (n, k, len(xs), ', '.join(str(x['so']) for x in xs))]
            continue
        ra += ['', '%d) %s (%d)' % (n, k, len(xs))]
        ra += ['   • %d %s · %d lệnh · %s/lệnh' % (x['so'], x['ten'], x['tong']['so'], _pt(x['tong']['tb'])) for x in xs]
    if kq.get('chua_do'):
        ra += ['', 'CHƯA KIỂM ĐỊNH: ' + '; '.join(x['ten'] for x in kq['chua_do']) + ' (máy chưa đủ dữ liệu).']
    ra += ['"/lệnh" = lời TB mỗi lệnh sau phí. "Có lợi thế" = lời sau phí và hơn vào lệnh ngẫu nhiên; thử %d cái nên vài cái có thể do may.' % len(kq['ds']),
           'Chi tiết: gõ /chienluoc <số> (vd /chienluoc 7) · PDF phân tích: /tuvan <số> · theo coin: /chienluoc coin',
           'Số liệu đo %s · %s' % (_ngay_do(kq), MIEN_TRU)]
    return '\n'.join(ra)


def tin_chi_tiet(kq, so):
    """B4 (19/12/2026) /chienluoc <so>: 1 tin gon theo mau chung; phan tich day du o PDF /tuvan <so>."""
    from lavita.nghien_cuu import lavita_chien_luoc_giai_doan as GD
    x = next((z for z in (kq or {}).get('ds') or [] if z['so'] == so), None)
    if not x:
        return 'Không có chiến lược số %s. Gõ /chienluoc để xem danh sách.' % so
    tg, nn, g12, ht = x['tong'], x.get('ngau_nhien') or {}, x.get('gan_12'), x.get('hien_tai')
    nhan, gt = danh_gia(x)
    kl = '%s – %s' % (nhan, gt.rstrip('.'))
    if ht:
        kl += '. Lúc này: %s' % ('ĐANG THỎA điều kiện' if ht['dat'] else 'chưa thỏa điều kiện')
    ra = ['CHIẾN LƯỢC %d: %s – đo %s' % (x['so'], x['ten'], _ngay_do(kq)), 'KẾT LUẬN: ' + kl + '.', '',
          '1) TỔNG (%s · %s · BTC %s – %s)' % ({'trong_ngay': 'trong ngày', 'loc_ls': 'giữ 3 ngày'}.get(x['nhom'], 'vài ngày – 1 tuần'), x['khung'],
                                             GD._ngay(x['tu']), GD._ngay(x['den'])),
          '   • %d lệnh, thắng %.0f%%, %s/lệnh sau phí, cộng dồn %s%s' % (tg['so'], tg['thang'] * 100, _pt(tg['tb']), _pt(tg['tong'], 1),
                                                                       (' (mua rồi giữ %s)' % _pt(x['mua_giu'], 1)) if x.get('mua_giu') is not None else '')]
    if nn.get('hon') is not None:
        ra.append('   • So với vào ngẫu nhiên: hơn %.0f%% số lần (ngẫu nhiên %s/lệnh) → %s' % (
            nn['hon'] * 100, _pt(nn['tb']), 'có lợi thế thật' if nn['hon'] >= 0.95 else 'KHÔNG hơn chọn bừa'))
    ra.append('   • 12 tháng gần nhất: ' + (('%d lệnh, thắng %.0f%%, %s/lệnh%s' % (g12['so'], g12['thang'] * 100, _pt(g12['tb']), ' · ít mẫu' if g12['it_mau'] else ''))
                                             if g12 else 'không có lệnh'))
    gd = (x['theo'].get('xu_huong') or []) + (x['theo'].get('bien_dong') or [])
    if gd:
        ra += ['', '2) THẮNG / THUA THEO GIAI ĐOẠN']
        ra += ['   • %s: %d lệnh · thắng %.0f%% · %s/lệnh%s' % (o['ten'], o['so'], o['thang'] * 100, _pt(o['tb']), ' · ít mẫu' if o['it_mau'] else '') for o in gd]
    if x.get('gan'):
        ra += ['', '3) %d LỆNH GẦN NHẤT' % min(3, len(x['gan']))]
        for z in x['gan'][:3]:
            ra.append('   • %s · %s %s · %s · BTC 30 ngày %s' % (time.strftime('%d/%m/%Y %H:%M', time.localtime(z['t'] / 1000)), 'mua' if z['chieu'] > 0 else 'bán',
                                                              'THẮNG' if z['lai'] > 0 else 'thua', _pt(z['lai']), _pt(z['cs'].get('r30'), 1)))
    ss = x.get('so_sanh') or {}
    if ss.get('thang') and ss.get('thua'):
        nx = GD.nhan_xet_chi_so(ss['thang'], ss['thua'])
        it = min(ss['thang'].get('n', 0), ss['thua'].get('n', 0)) < GD.IT_MAU
        ra += ['', '4) LỆNH THẮNG KHÁC LỆNH THUA Ở ĐÂU',
               '   • ' + (('Lệnh thắng thường vào khi ' + '; '.join(nx) + (' – một bên ít lệnh, có thể do may' if it else ' – khác biệt trung bình, không bảo đảm thắng'))
                          if nx else 'Gần như không khác – các chỉ số lúc vào không giúp lọc lệnh thắng')]
    if x.get('mo_ta'):
        ra += ['', 'Cách vào / ra: ' + x['mo_ta']]
    if x.get('ghi_chu_nguong'):
        ra.append('Ngưỡng: ' + x['ghi_chu_nguong'])
    ra += ['Phân tích đầy đủ (từng tháng, từng năm, vì sao thắng / thua): /tuvan %d (PDF)' % x['so'],
           'Số liệu đo %s · %s' % (_ngay_do(kq), MIEN_TRU)]
    return '\n'.join(ra)


def tu_van(goc=None, so=None, bay_gio=None, _nen=None, _lq=None, _q=None):
    """Van ban tu van 1 chien luoc."""
    import numpy as np
    from lavita.nghien_cuu import lavita_chien_luoc_giai_doan as GD
    from lavita.nghien_cuu import lavita_quy_luat_lenh as QL
    from lavita.tin import lavita_tin_hieu_moi as TM
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    kq = GD.doc(goc)
    if not kq or not kq.get('ds'):
        return 'Chưa có kết quả chiến lược (máy đo sáng Chủ nhật).'
    x = next((a for a in kq['ds'] if a['so'] == so), None)
    if x is None:
        return 'Không có chiến lược số %s. Gõ /tuvan để xem danh sách 1–%d.' % (so, len(kq['ds']))
    qd = QL.doc(goc) or {}
    ql = (((qd.get('cl') or {}).get(str(so))) or {}).get('ql')
    nhan, gt = danh_gia(x)
    ra = ['TƯ VẤN CHIẾN LƯỢC %d: %s' % (so, x['ten']), 'Cách làm: %s (%s, %s)' % (x.get('mo_ta', ''), x.get('khung', ''), x.get('phi', '')), '']
    # 1) danh gia chung
    t, g = x['tong'], x.get('gan_12') or {}
    ra.append('1) ĐÁNH GIÁ CHUNG: %s – %s' % (nhan, gt))
    ra.append('   %d lệnh từ %s · thắng %.0f%% · %s/lệnh · 12 tháng: %s' % (
        t['so'], _gio(x['tu'], '%m/%Y'), t['thang'] * 100, _pt(t['tb']),
        ('%d lệnh, %s/lệnh' % (g['so'], _pt(g['tb']))) if g.get('so') else 'không có lệnh'))
    if x.get('danh_gia'):
        ra.append('   ' + x['danh_gia'])
    # 2) luc nay
    ra += ['', '2) LÚC NÀY (%s):' % _gio(bay_gio, '%H:%M %d/%m')]
    try:
        q = _q or TM.quet(goc, bay_gio, _nen)
        ra.append('   Tín hiệu 30 phút qua: ' + TM.dong(q, so))
    except Exception as e:                                                   # noqa: BLE001
        ra.append('   Tín hiệu 30 phút qua: không dò được (%s)' % type(e).__name__)
    cs = {}
    try:
        F = QL.bang_gio(os.path.join(goc, 'data', 'btc.sqlite'))
        X = QL.gan_chi_so(F, [bay_gio])
        cs = {m: (None if np.isnan(X[m].iloc[0]) else float(X[m].iloc[0])) for m in X.columns}
    except Exception:                                                        # noqa: BLE001
        pass
    gd = _giai_doan(x, cs.get('r30'))
    if gd:
        ra.append('   Giai đoạn: %s → chiến lược này %s' % (
            gd['ten'], ('thường %s/lệnh, thắng %.0f%% (%d lệnh%s)' % (_pt(gd['tb']), gd['thang'] * 100, gd['so'], ', ít mẫu' if gd.get('it_mau') else ''))
            if gd.get('so') else 'chưa có lệnh nào trong giai đoạn này (điều kiện vào không khớp).'))
    if ql and cs:
        tot, xau = QL.danh_dau_lenh(cs, ql, toi_da=6)
        tot, xau = [a for a in tot if a['giu']], [a for a in xau if a['giu']]
        tin = ql['so_giu'] > ql['may_95']
        ra.append('   Chỉ số lúc này theo quy luật của chiến lược (%s):' % ('quy luật có dấu hiệu thật' if tin else 'quy luật CHƯA đáng tin, chỉ tham khảo'))
        ra.append('   – vùng tốt: %s' % (', '.join('%s %s' % (QL.TEN_CS[a['ma']], _gt(a['ma'], a['v'])) for a in tot) or 'không'))
        ra.append('   – vùng xấu: %s' % (', '.join('%s %s' % (QL.TEN_CS[a['ma']], _gt(a['ma'], a['v'])) for a in xau) or 'không'))
        if gd and not gd.get('so'):
            ra.append('   → giai đoạn này chiến lược chưa từng vào lệnh, nên vùng tốt / xấu chưa áp dụng được.')
        else:
            ra.append('   → điều kiện lúc này %s cho chiến lược.' % ('THUẬN' if len(tot) > len(xau) else ('BẤT LỢI' if len(xau) > len(tot) else 'TRUNG TÍNH')))
    elif not ql:
        ra.append('   Chưa đủ 40 lệnh để tìm quy luật chỉ số.')
    # 3) lenh 7 ngay qua + nguyen nhan
    ra += ['', '3) LỆNH %d NGÀY QUA VÀ NGUYÊN NHÂN THẮNG / THUA:' % NGAY_GAN]
    dem = dict(thang={}, thua={})
    try:
        lq = _lq or TM.lenh_trong(goc, bay_gio - NGAY_GAN * 86400000, bay_gio, bay_gio, _nen)
        v = lq['ds'].get(so, lq['ds'].get(str(so)))
        if v is None:
            ra.append('   Không dò được (%s).' % '; '.join(lq['loi']) if lq['loi'] else '   Không dò được.')
            v = []
        elif not v:
            ra.append('   Không có lệnh.')
        for z in v[-8:]:
            nn = z.get('nn') or {}
            kq_ = 'ĐANG MỞ' if not z['dong'] else ('THẮNG' if z['lai'] > 0 else 'THUA')
            ra.append('   • %s %s %s → %s %s (%s)%s' % (_gio(z['t_vao']), 'mua' if z['chieu'] > 0 else 'bán', ('{:,.0f}'.format(z['gia_vao'])).replace(',', '.'),
                                                       kq_, _pt(z['lai']), z['ly_do'], (' – ' + nn['nhan']) if nn.get('nhan') and z['dong'] else ''))
            if nn.get('cau'):
                ra.append('     ' + nn['cau'][0])
        for z in v:
            if z['dong'] and z.get('nn'):
                d = dem['thang' if z['lai'] > 0 else 'thua']
                for k in z['nn']['nhan'].split(' + '):
                    d[k] = d.get(k, 0) + 1
        if len(v) > 8:
            ra.append('   (chỉ ghi 8 lệnh gần nhất / %d lệnh)' % len(v))
        dong = [z for z in v if z['dong']]
        if dong:
            ra.append('   Tổng %d lệnh đã đóng: %d thắng, %d thua, cộng %s.' % (len(dong), sum(z['lai'] > 0 for z in dong), sum(z['lai'] <= 0 for z in dong), _pt(sum(z['lai'] for z in dong))))
        for nh, ten in (('thua', 'Thua do'), ('thang', 'Thắng do')):
            if dem[nh]:
                ra.append('   %s: %s' % (ten, '; '.join('%s %d' % (k, n) for k, n in sorted(dem[nh].items(), key=lambda kv: -kv[1]))))
    except Exception as e:                                                   # noqa: BLE001
        ra.append('   Không dò được (%s).' % type(e).__name__)
    # 4) goi y
    ra += ['', '4) GỢI Ý ĐỂ THỬ / THEO DÕI:']
    ra += ['   – ' + s for s in goi_y(x, nhan, ql, dem)]
    ra += ['', GHI_CHU]
    return '\n'.join(ra)


def goi_y(x, nhan, ql, dem):
    """Goi y dieu chinh / theo doi tu danh gia, quy luat chi so va nguyen nhan thua gan day. -> [cau]."""
    ra = []
    if nhan == 'KHÔNG CÓ LỢI THẾ':
        ra.append('Lịch sử lỗ sau phí: chỉ nên dùng làm mốc so sánh; bộ lọc bên dưới chỉ làm đỡ lỗ, chưa biến nó thành có lời.')
    elif nhan == 'LỢI THẾ YẾU':
        ra.append('Lời chủ yếu nhờ BTC tăng chung – so với đơn giản mua và giữ trước khi tin vào chiến lược.')
    elif nhan == 'CÓ LỢI THẾ NHƯNG ĐANG YẾU ĐI':
        ra.append('12 tháng gần đây kém hơn lịch sử: theo dõi thêm xem kết quả gần đây có hồi lại không trước khi tin vào số lịch sử.')
    elif nhan == 'CÓ LỢI THẾ':
        ra.append('Chiến lược có lợi thế trong quá khứ: theo dõi tín hiệu, nhưng nhớ chuỗi thua dài vẫn xảy ra.')
    if ql:
        giu = [z for z in ql['ds'] if z['giu']]
        for z in giu[:2]:
            ra.append('%s khi %s %s (lúc kiểm lại thắng %.0f%%, %s/lệnh); kém nhất khi %s (thắng %.0f%%, %s/lệnh).' % (
                'Có lời hơn' if z['tot']['tb_kiem'] > 0 else 'Đỡ lỗ hơn',
                z['ten'], _khoang(z['ma'], z['tot']), z['tot']['thang_kiem'] * 100, _pt(z['tot']['tb_kiem']),
                _khoang(z['ma'], z['xau']), z['xau']['thang_kiem'] * 100, _pt(z['xau']['tb_kiem'])))
        if giu and ql['so_giu'] <= ql['may_95']:
            ra.append('Các bộ lọc trên CHƯA vượt mức may rủi (giữ được %d/%d, do may ≤ %.0f) – thử trên giấy trước khi dùng.' % (ql['so_giu'], ql['so_cs'], ql['may_95']))
    th = dem.get('thua') or {}
    if th.get('ĐÚNG HƯỚNG RỒI ĐẢO CHIỀU', 0) >= 2:
        ra.append('Nhiều lệnh thua đã từng có lãi rồi mất: thử dời cắt lỗ về hòa vốn khi lãi đủ lớn, hoặc chốt một phần sớm hơn.')
    if th.get('BỊ QUÉT', 0) >= 2:
        ra.append('Nhiều lần bị quét (thoát xong giá quay lại): cắt lỗ có thể quá gần – thử nới cắt lỗ trên dữ liệu quá khứ.')
    if th.get('SAI HƯỚNG NGAY', 0) >= 2:
        ra.append('Nhiều lệnh sai hướng ngay từ đầu: tín hiệu đang lệch bối cảnh – thêm bộ lọc xu hướng / chỉ số vùng xấu ở trên.')
    if th.get('ĐI NGANG RỒI NGƯỢC', 0) >= 2:
        ra.append('Nhiều lệnh không có lực: thị trường lặng, tín hiệu dễ nhiễu – thử chỉ vào khi biến động đủ lớn.')
    return ra


def _kieu_dong(d):
    """1 dong van ban -> (co, dam, mau) cho PDF."""
    from lavita.tin.lavita_bao_cao_pdf import MAU
    s = d.strip()
    if s[:2] in ('1)', '2)', '3)', '4)', '5)', '6)'):
        return 9.2, True, MAU['nhan']
    if s.startswith('•'):
        return 7.8, True, MAU['xanh'] if '→ THẮNG' in s else (MAU['do'] if '→ THUA' in s else MAU['nhan'])
    if s.startswith('Thua do'):
        return 7.8, True, MAU['do']
    if s.startswith('Thắng do'):
        return 7.8, True, MAU['xanh']
    if s.startswith('→ điều kiện'):
        return 8, True, MAU['xanh'] if 'THUẬN' in s else (MAU['do'] if 'BẤT LỢI' in s else MAU['chu'])
    if s.startswith('Tín hiệu 30 phút qua: CÓ'):
        return 8, True, MAU['do']
    if s.endswith(':') and s[:1].isupper() and s.split('(')[0].isupper():
        return 9, True, MAU['nhan']
    if s.startswith('/tuvan'):
        return 7.6, False, MAU['chu']
    if s == GHI_CHU:
        return 7, False, MAU['mo']
    return 7.8, False, MAU['chu']


def _ket_luan_pdf(dong, x):
    """Nhom D: cac dong cho o KET LUAN cua PDF /tuvan, rut tu chinh noi dung (khong viet lai so lieu)."""
    from lavita.tin.lavita_bao_cao_pdf import MAU
    if x is None:                                              # danh sach: dem theo nhom danh gia
        nhom = [d.rstrip(':') for d in dong if d.endswith(':') and d.split('(')[0].strip().isupper()]
        return ['%d chiến lược chia theo đánh giá: %s' % (len(_ds_so(dong)), ' · '.join(n.lower().capitalize() for n in nhom)),
                'Gõ /tuvan <số> để nhận PDF riêng 1 chiến lược']
    ra = []
    for d in dong:
        s = d.strip()
        if s.startswith('1) ĐÁNH GIÁ CHUNG: '):
            v = s[len('1) ĐÁNH GIÁ CHUNG: '):]
            ra.append((v, MAU['xanh'] if v.startswith('CÓ LỢI THẾ –') else (MAU['do'] if v.startswith('KHÔNG CÓ') else MAU['chu'])))
        elif s.startswith('Tín hiệu 30 phút qua:'):
            ra.append((s, MAU['do'] if 'CÓ' in s.split(':', 1)[1][:4] else MAU['chu']))
        elif s.startswith('Giai đoạn:'):
            ra.append(s)
    i = next((k for k, d in enumerate(dong) if d.startswith('3) ')), None)
    if i is not None and i + 1 < len(dong) and dong[i + 1].strip():
        ra.append('Lệnh 7 ngày qua: ' + dong[i + 1].strip())
    return ra or [dong[0]]


def _ds_so(dong):
    return [d for d in dong if d.strip().startswith('/tuvan ') and ' – ' in d]


def lap_pdf(goc=None, so=None, bay_gio=None, duong_dan=None, **kw):
    """/tuvan [so] -> PDF. -> (duong dan, chu kem theo, ten tep) hoac (None, van ban thay the, '')."""
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib.backends.backend_pdf import PdfPages
    from lavita.tin import lavita_bao_cao_pdf as BCP
    from lavita.nghien_cuu import lavita_chien_luoc_giai_doan as GD
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    vb = tu_van(goc, so, bay_gio, **kw) if so is not None else danh_sach(goc)
    kq = GD.doc(goc) or {}
    x = next((a for a in kq.get('ds') or [] if a['so'] == so), None) if so is not None else None
    if not vb.startswith('TƯ VẤN'):                        # loi / chua co ket qua / sai so -> tra chu
        return None, vb, ''
    dong = vb.split('\n')
    BCP._font()
    duong_dan = duong_dan or os.path.join(goc, 'reports', 'tu_van.pdf')
    os.makedirs(os.path.dirname(os.path.abspath(duong_dan)), exist_ok=True)
    tam = duong_dan + '.tam.pdf'
    BCP.Trang.dem = 0
    with PdfPages(tam, metadata={'Title': dong[0], 'Author': 'LAVITA'}) as pdf:
        T = BCP.Trang(pdf, dong[0][:90])
        T.chu(dong[0], co=12, dam=True, mau=BCP.MAU['nhan'])
        T.chu('Lập lúc %s' % _gio(bay_gio, '%H:%M %d/%m/%Y'), co=7.5, mau=BCP.MAU['mo'])
        T.cach(0.05)
        T.ket_luan(_ket_luan_pdf(dong, x))                       # nhom D (19/12/2026): o KET LUAN dau trang
        than = [d for d in dong[1:] if d.strip() != GHI_CHU]
        if x is None:                                          # danh sach: tieu de nhom -> muc danh so
            n = 0
            for i, d in enumerate(than):
                if d.endswith(':') and d.split('(')[0].strip().isupper():
                    n += 1
                    than[i] = '%d) %s' % (n, d.rstrip(':'))
        for d in than:
            if not d.strip():
                T.cach(0.06)
                continue
            if x is not None and d.startswith('2) '):          # chen duong lai cong don truoc muc "Luc nay"
                T.hinh(BCP._ve_cong_don(x), 1.6)
            if d[:2] in ('2)', '3)', '4)', '5)', '6)'):
                T.ke()
            co, dam, mau = _kieu_dong(d)
            thut = (len(d) - len(d.lstrip(' '))) * 0.06
            T.chu(d.strip(), co=co, dam=dam, mau=mau, thut=thut)
        T.xong()
    os.replace(tam, duong_dan)
    from lavita.tin import lavita_mau as M                     # nhom D: chu kem tep theo mau chung
    if x is not None:
        nhan, ly = danh_gia(x)
        chu = '\n'.join(['TƯ VẤN CHIẾN LƯỢC %d – %s' % (so, _gio(bay_gio, '%H:%M %d/%m')), x['ten'][:150],
                         'KẾT LUẬN: %s – %s' % (nhan, ly), M.MIEN_TRU])
        ten = 'tu_van_chien_luoc_%d_%s.pdf' % (so, _gio(bay_gio, '%Y%m%d_%H%M'))
    else:
        chu = '\n'.join(['TƯ VẤN CHIẾN LƯỢC – %s' % _gio(bay_gio, '%H:%M %d/%m'),
                         'KẾT LUẬN: ' + _ket_luan_pdf(dong, None)[0] + '.', 'Gõ /tuvan <số> để nhận PDF 1 chiến lược.', M.MIEN_TRU])
        ten = 'tu_van_danh_sach_%s.pdf' % _gio(bay_gio, '%Y%m%d_%H%M')
    return duong_dan, chu, ten


if __name__ == '__main__':
    a = [s for s in sys.argv[1:] if not s.startswith('--')]
    if '--pdf' in sys.argv:
        print(lap_pdf(GOC, int(a[0]) if a else None, duong_dan=a[1] if len(a) > 1 else None))
    else:
        print(tu_van(GOC, int(a[0])) if a else danh_sach(GOC))
