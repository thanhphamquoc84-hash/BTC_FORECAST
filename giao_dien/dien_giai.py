# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - DIEN GIAI KET QUA (Q1, 21/11/2026)

Bien cac dong so lieu cua 1 coin (ham xu_huong.dong_coin: xu huong + vung 70/90% + do dung da do, moi khung 1 dong)
thanh loi dien giai tieng Viet thuong. Ham thuan: khong goi mang, khong doc file, khong AI ngoai; chi dien giai so da co.
  dien_giai(sym, dong, truoc=None, bay_gio=None) -> dict (tom_tat, khung[], kich_ban[], thay_doi[], luu_y[])
  van_ban(dg) -> van ban thuan (khong HTML) - dung lai cho Telegram (Q2) va canh bao (Q3)
  hoi_dap(dg) -> danh sach cau hoi - tra loi, vi du lay so that cua coin trong dg (thieu so -> bo vi du, khong bia)
Nguyen tac: khong viet "nen mua / nen ban"; o chua dat kiem dinh ghi thang "chua co gia tri du bao"; tham khao, khong phai khuyen nghi dau tu.
"""
import datetime as _dt

TEN = {'1h': '1 giờ', '4h': '4 giờ', '8h': '8 giờ', '1d': '1 ngày', '1w': '1 tuần', '1m': '1 tháng'}
GIO = {'1h': 1, '4h': 4, '8h': 8, '1d': 24, '1w': 168, '1m': 720}
NGAN, DAI = ('1h', '4h', '8h'), ('1d', '1w', '1m')
TT = {1: 'TĂNG', 0: 'ĐI NGANG', -1: 'GIẢM'}
CU_SAU_GIO = 3                      # so lieu lap qua 3 gio -> bao cu
GHI_CHU = 'Số liệu tham khảo, không phải khuyến nghị đầu tư.'


# ---------- dinh dang ----------
def gia(v):
    """Gia kieu Viet: 91.234 · 3.215,4 · 0,4521."""
    if v is None:
        return '–'
    a = abs(v)
    so = 0 if a >= 10000 else 1 if a >= 1000 else 2 if a >= 10 else 4 if a >= 0.1 else 6 if a >= 0.001 else 8
    return '{:,.{}f}'.format(v, so).replace(',', '§').replace('.', ',').replace('§', '.')


def pt(v, dau=True, so=1):
    """0.0123 -> '+1,2%'."""
    if v is None:
        return '–'
    return (('{:+.%df}' if dau else '{:.%df}') % so).format(v * 100).replace('.', ',') + '%'


def luc(ms):
    """Moc thoi gian (ms) -> 'HH:MM dd/mm' gio may."""
    if not ms:
        return '–'
    return _dt.datetime.fromtimestamp(ms / 1000).strftime('%H:%M %d/%m')


def _ten_coin(sym):
    return sym[:-4] if sym.endswith('USDT') else sym


# ---------- muc tin cua 1 o (coin x khung) ----------
def muc_tin(do_dung):
    """Muc tin bang chu tu do dung DA DO cua chinh o do. -> dict(ma: cao|vua|thap|chua, chu, ly_do)."""
    kd = (do_dung or {}).get('kd') or {}
    tt = (do_dung or {}).get('tt') or {}
    n, h70, h90 = kd.get('n'), kd.get('hit70'), kd.get('hit90')
    if not n or h70 is None or h90 is None:
        them = ''
        if tt.get('n'):
            them = ' Thực tế 30 ngày gần đây: vùng 70%% trúng %s, vùng 90%% trúng %s (%d lần) – ít mẫu, chỉ để tham khảo.' % (
                pt(tt.get('hit70'), False, 0), pt(tt.get('hit90'), False, 0), tt['n'])
        return dict(ma='chua', chu='chưa đo', ly_do='Ô này chưa có kiểm định lùi nên chưa biết vùng đúng tới đâu.' + them)
    l70, l90 = h70 - 0.70, h90 - 0.90
    do = 'kiểm định lùi %d lần: vùng 70%% trúng %s, vùng 90%% trúng %s' % (n, pt(h70, False, 0), pt(h90, False, 0))
    if n >= 100 and abs(l70) <= 0.05 and abs(l90) <= 0.04:
        return dict(ma='cao', chu='cao', ly_do='Vùng trúng sát mức công bố (%s).' % do)
    if abs(l70) <= 0.10 and abs(l90) <= 0.07:
        return dict(ma='vua', chu='vừa', ly_do='Vùng trúng gần mức công bố nhưng còn lệch%s (%s).' % (' hoặc ít mẫu' if n < 100 else '', do))
    huong = 'vùng đang HẸP hơn thực tế – giá ra ngoài vùng nhiều hơn công bố' if (l70 < 0 or l90 < 0) else 'vùng đang RỘNG hơn cần thiết'
    return dict(ma='thap', chu='thấp', ly_do='Vùng trúng lệch xa mức công bố: %s (%s).' % (huong, do))


# ---------- vi tri gia trong vung ----------
def vi_tri(g, v):
    """Gia g nam o dau so voi vung v (q05..q95). -> cau ngan."""
    if g is None or not v:
        return None
    if g < v['q05']:
        return 'dưới cả vùng 90%'
    if g > v['q95']:
        return 'trên cả vùng 90%'
    if g < v['q15']:
        return 'dưới vùng 70%, còn trong vùng 90%'
    if g > v['q85']:
        return 'trên vùng 70%, còn trong vùng 90%'
    rong = (v['q85'] - v['q15']) or 1
    x = (g - v['q15']) / rong
    return 'gần mép dưới vùng 70%' if x < 0.25 else 'gần mép trên vùng 70%' if x > 0.75 else 'giữa vùng 70%'


def _do_rong(v):
    """Nua do rong vung 70% so voi gia luc lap (ty le)."""
    if not v or not v.get('gia'):
        return None
    return (v['q85'] - v['q15']) / 2 / v['gia']


# ---------- 1 khung ----------
def _khung(r, bay_gio):
    key = r['khung']
    out = dict(khung=key, ten=r.get('ten') or TEN[key], cau=[])
    v = r.get('vung')
    if v:
        g0 = v['gia']
        tin = muc_tin(r.get('do_dung'))
        het = bool(bay_gio and v.get('den') and v['den'] < bay_gio)
        out.update(vung=v, tin=tin, het_han=het)
        if het:
            out['cau'].append('Dự báo khung này đã QUÁ HẠN (đích %s) – chờ lần cập nhật kế tiếp.' % luc(v.get('den')))
        out['cau'].append('Đến %s: khoảng 7 trong 10 lần giá lúc đó nằm trong %s – %s (%s … %s so với giá lúc lập %s).' % (
            luc(v.get('den')), gia(v['q15']), gia(v['q85']), pt(v['q15'] / g0 - 1), pt(v['q85'] / g0 - 1), gia(g0)))
        out['cau'].append('Khoảng 9 trong 10 lần nằm trong %s – %s (%s … %s). Mức giữa (trung vị): %s.' % (
            gia(v['q05']), gia(v['q95']), pt(v['q05'] / g0 - 1), pt(v['q95'] / g0 - 1), gia(v['q50'])))
        out['cau'].append('Mức tin của vùng: %s. %s' % (tin['chu'].upper(), tin['ly_do']))
    else:
        out['cau'].append('Chưa có vùng dự báo cho khung này (chưa đủ lịch sử hoặc chưa chạy).')
    if r.get('state') is not None:
        st, kc = r['state'], r.get('kiem_chung') or {}
        out.update(state=st, xu_huong=TT[st], kiem_chung=kc.get('ma'))
        ld = '; '.join(x['chu'] for x in (r.get('ly_do') or []))
        c = 'Xu hướng: %s (điểm %+d/3)%s%s.' % (TT[st], r.get('score') or 0, ', vừa đổi từ ' + r['doi_tu'] if r.get('doi_tu') else '',
                                              ' – ' + ld if ld else '')
        out['cau'].append(c)
        if kc.get('ma') == 'co':
            out['cau'].append('Kiểm chứng: %s.' % kc.get('chu'))
        else:
            out['cau'].append('Kiểm chứng: %s → xu hướng ở khung này chỉ MÔ TẢ hiện trạng, chưa có giá trị dự báo hướng.' % (kc.get('chu') or 'chưa kiểm chứng'))
        if r.get('canh_bao'):
            out['cau'].append('Lưu ý: ' + ', '.join(r['canh_bao']) + '.')
    return out


# ---------- tom tat dong thuan ----------
def _dong_thuan(ks):
    co = [k for k in ks if k.get('state') is not None]
    if not co:
        return 'Chưa tính xu hướng cho coin này.'
    dem = {s: [k['ten'] for k in co if k['state'] == s] for s in (1, 0, -1)}
    tong = len(co)
    if len(dem[1]) == tong or len(dem[-1]) == tong:
        return 'Cả %d khung cùng %s (đồng thuận).' % (tong, TT[1 if dem[1] else -1])
    p = ['%s: %s' % (TT[s], ', '.join(dem[s])) for s in (1, 0, -1) if dem[s]]
    def nghieng(nhom):                                    # chieu chiem da so cua 1 nhom khung
        st = [k['state'] for k in co if k['khung'] in nhom]
        t, g = st.count(1), st.count(-1)
        return 1 if t > g else -1 if g > t else 0
    a, b = nghieng(NGAN), nghieng(DAI)
    kl = ''
    if a and b and a != b:
        kl = ' Khung ngắn nghiêng %s nhưng khung dài nghiêng %s – các khung đang NGƯỢC nhau.' % (TT[a], TT[b])
    elif a == b and a:
        kl = ' Khung ngắn và khung dài cùng nghiêng %s.' % TT[a]
    else:
        kl = ' Các khung chưa cùng chiều rõ.'
    return 'Xu hướng theo khung – ' + ' · '.join(p) + '.' + kl


# ---------- kich ban neu - thi ----------
def _kich_ban(dong, ks):
    out = []
    for r in dong:
        m = r.get('moc') or {}
        if m.get('chu') and m.get('loai'):
            out.append('Khung %s: %s.' % (r.get('ten') or TEN[r['khung']], m['chu'][0].lower() + m['chu'][1:]))
    for k in ks:
        if k['khung'] in ('1d', '1w') and k.get('vung'):
            v, tin = k['vung'], k['tin']
            out.append('Rủi ro %s (mức 90%%): giá sau %s thấp hơn %s (%s) chỉ khoảng 1 trong 20 lần, cao hơn %s (%s) cũng khoảng 1 trong 20 lần'
                       ' – mức tin của vùng này: %s.' % (k['ten'], k['ten'], gia(v['q05']), pt(v['q05'] / v['gia'] - 1), gia(v['q95']),
                                                        pt(v['q95'] / v['gia'] - 1), tin['chu']))
    return out


# ---------- thay doi so voi truoc ----------
def _thay_doi(ks, truoc):
    """truoc = {khung: {'1 ngày trước': vung_cu, '1 tuần trước': vung_cu}} (vung_cu co q15, q85, gia) – thieu thi noi ro chua co."""
    out = []
    for k in ks:
        if not k.get('vung') or k['khung'] not in ('1d', '1w'):
            continue
        moi = _do_rong(k['vung'])
        for nhan in ('1 ngày trước', '1 tuần trước'):
            cu = _do_rong(((truoc or {}).get(k['khung']) or {}).get(nhan))
            if not cu or not moi:
                out.append('Vùng %s so với %s: chưa có dự báo cũ để so.' % (k['ten'], nhan))
                continue
            ty = moi / cu
            chu = 'RỘNG ra (thị trường được dự báo biến động mạnh hơn)' if ty > 1.15 else 'HẸP lại (biến động dự báo giảm)' if ty < 0.87 else 'gần như không đổi'
            out.append('Vùng 70%% khung %s so với %s: %s – nửa độ rộng ±%s, trước là ±%s.' % (k['ten'], nhan, chu, pt(moi, False), pt(cu, False)))
    return out


def dien_giai(sym, dong, truoc=None, bay_gio=None):
    """dong: ket qua xu_huong.dong_coin(sym,...). truoc: xem _thay_doi. bay_gio: ms (de bao so lieu cu / qua han)."""
    dong = dong or []
    ks = [_khung(r, bay_gio) for r in dong]
    ten = _ten_coin(sym)
    co_vung = [k for k in ks if k.get('vung')]
    luu_y, tom = [], []
    if not ks:
        return dict(coin=sym, ten=ten, co=False, tom_tat=['Chưa có số liệu cho %s (chưa chạy dự báo / xu hướng).' % ten], khung=[], kich_ban=[],
                    thay_doi=[], luu_y=[], ghi_chu=GHI_CHU)
    if co_vung:
        lap = max(k['vung'].get('lap') or 0 for k in co_vung)
        g0 = co_vung[0]['vung']['gia']
        tom.append('%s: giá lúc lập dự báo %s (%s).' % (ten, gia(g0), luc(lap)))
        if bay_gio and lap and bay_gio - lap > CU_SAU_GIO * 3600000:
            luu_y.append('SỐ LIỆU CŨ: dự báo lập lúc %s, đã %d giờ chưa cập nhật – các khung ngắn (1 giờ, 4 giờ, 8 giờ) không còn dùng được, khung dài đọc thận trọng.'
                         % (luc(lap), (bay_gio - lap) // 3600000))
        ngay = next((k for k in co_vung if k['khung'] == '1d'), co_vung[-1])
        v = ngay['vung']
        tom.append('Trong %s tới: 7/10 lần giá nằm trong %s – %s, 9/10 lần trong %s – %s (mức tin %s).' % (
            ngay['ten'], gia(v['q15']), gia(v['q85']), gia(v['q05']), gia(v['q95']), ngay['tin']['chu']))
    xh_luc = max((r.get('luc') or 0) for r in dong)
    moc_so = (max(k['vung'].get('lap') or 0 for k in co_vung) if co_vung else 0) or bay_gio or 0
    if xh_luc and moc_so - xh_luc > CU_SAU_GIO * 3600000:
        luu_y.append('XU HƯỚNG CŨ: trạng thái xu hướng và mốc gãy tính trên nến đến %s, cũ hơn dự báo vùng giá %d giờ – có thể đã đổi.'
                     % (luc(xh_luc), (moc_so - xh_luc) // 3600000))
    tom.append(_dong_thuan(ks))
    co_kc = [k['ten'] for k in ks if k.get('kiem_chung') == 'co']
    tom.append(('Xu hướng có giá trị dự báo (đã kiểm chứng) ở khung: %s.' % ', '.join(co_kc)) if co_kc else
               'Chưa khung nào có xu hướng đạt kiểm chứng → xu hướng chỉ mô tả hiện trạng; phần mềm KHÔNG đoán được giá sẽ tăng hay giảm.')
    thap = [k['ten'] for k in co_vung if k['tin']['ma'] == 'thap']
    chua = [k['ten'] for k in co_vung if k['tin']['ma'] == 'chua']
    if thap:
        luu_y.append('Vùng giá khung %s có mức tin THẤP (trúng lệch xa mức công bố).' % ', '.join(thap))
    if chua:
        luu_y.append('Vùng giá khung %s CHƯA ĐO độ đúng.' % ', '.join(chua))
    td = _thay_doi(ks, truoc)
    moi_doi = ['%s (từ %s sang %s)' % (r.get('ten') or TEN[r['khung']], r['doi_tu'], r['xu_huong']) for r in dong if r.get('doi_tu')]
    td.insert(0, ('Xu hướng vừa đổi ở khung: %s.' % ', '.join(moi_doi)) if moi_doi else 'Không khung nào vừa đổi xu hướng ở nến gần nhất.')
    so = dict(lap=(max(k['vung'].get('lap') or 0 for k in co_vung) if co_vung else xh_luc), co_kc=co_kc,
              nhom={TT[s_]: [k['ten'] for k in ks if k.get('state') == s_] for s_ in (1, 0, -1)})
    if co_vung:
        so.update(gia=co_vung[0]['vung']['gia'], ten_ngay=ngay['ten'], vung=ngay['vung'], tin=ngay['tin']['chu'])
    return dict(coin=sym, ten=ten, co=True, tom_tat=tom, khung=ks, kich_ban=_kich_ban(dong, ks), thay_doi=td, luu_y=luu_y, ghi_chu=GHI_CHU, so=so)


def van_ban(dg, day_du=True):
    """Van ban thuan. day_du=False -> chi tom tat + luu y (tin ngan cho Telegram)."""
    d = ['ĐỌC KẾT QUẢ – %s' % dg['ten']] + ['• ' + x for x in dg['tom_tat']]
    if dg['luu_y']:
        d += ['', 'LƯU Ý'] + ['• ' + x for x in dg['luu_y']]
    if day_du and dg.get('co'):
        for k in dg['khung']:
            d += ['', 'KHUNG %s' % k['ten'].upper()] + ['• ' + x for x in k['cau']]
        if dg['kich_ban']:
            d += ['', 'NẾU – THÌ'] + ['• ' + x for x in dg['kich_ban']]
        if dg['thay_doi']:
            d += ['', 'THAY ĐỔI'] + ['• ' + x for x in dg['thay_doi']]
    d += ['', dg['ghi_chu']]
    return '\n'.join(d)


def _cuoi(ms):
    return 'Số liệu %s · %s' % (luc(ms)[:5] if ms else _dt.datetime.now().strftime('%H:%M'), GHI_CHU)


def tin_coin(dg):
    """B1 (19/12/2026) /btc theo mau chung: TIEU DE – gio · KET LUAN · 1) KHOANG GIA 2) XU HUONG 3) LUU Y · So lieu hh:mm."""
    so = dg.get('so')
    if not dg.get('co') or not so:
        return van_ban(dg, day_du=False)
    dt = _dong_thuan(dg['khung'])
    nhan = dt.split('.', 1)[1].strip() if dt.startswith('Xu hướng theo khung') else dt
    kl = []
    if so.get('vung'):
        v = so['vung']
        kl.append('Giá %s; %s tới 7/10 lần trong %s – %s' % (gia(so['gia']), so['ten_ngay'], gia(v['q15']), gia(v['q85'])))
    kl.append(nhan.rstrip('.') + ('' if so['co_kc'] else ' – chưa đoán được hướng'))
    d = ['%s – ĐỌC KẾT QUẢ – %s' % (dg['ten'], luc(so['lap'])), 'KẾT LUẬN: ' + '. '.join(kl) + '.']
    n = 0
    if so.get('vung'):
        n += 1
        v = so['vung']
        d += ['', '%d) KHOẢNG GIÁ %s TỚI' % (n, so['ten_ngay'].upper()),
              '   • 7/10 lần: %s – %s' % (gia(v['q15']), gia(v['q85'])),
              '   • 9/10 lần: %s – %s (mức tin %s)' % (gia(v['q05']), gia(v['q95']), so['tin'])]
    n += 1
    d += ['', '%d) XU HƯỚNG THEO KHUNG' % n] + ['   • %s: %s' % (k, ', '.join(x)) for k, x in so['nhom'].items() if x]
    d.append('   • ' + (('Đã kiểm chứng có giá trị dự báo ở khung: %s' % ', '.join(so['co_kc'])) if so['co_kc'] else
                        'Chưa khung nào đạt kiểm chứng → chỉ mô tả hiện trạng, không đoán được giá sẽ tăng hay giảm'))
    if dg['luu_y']:
        n += 1
        d += ['', '%d) LƯU Ý' % n] + ['   • ' + x.rstrip('.') for x in dg['luu_y']]
    d += ['', 'Chi tiết 1 khung: /%s 1d · /%s 4h' % ((dg['coin'].lower().replace('usdt', ''),) * 2), _cuoi(so['lap'])]
    return '\n'.join(d)


def tin_khung(dg, k):
    """B1: /btc 4h theo mau chung."""
    so = dg.get('so') or {}
    lap = (k.get('vung') or {}).get('lap') or so.get('lap')
    cau = [c for c in k['cau']]
    kl = next((c for c in cau if c.startswith('Xu hướng')), cau[0] if cau else '')
    v = k.get('vung') or {}
    kl_ = []
    if v.get('q15') is not None and cau and ': ' in cau[0]:
        kl_.append('%s: 7/10 lần trong %s – %s' % (cau[0].split(': ')[0], gia(v['q15']), gia(v['q85'])))
    if kl:
        kl_.append(kl.split(' – ')[0].replace('Xu hướng: ', 'Xu hướng ').rstrip('.') +
                   (' – đã kiểm chứng có giá trị dự báo' if k.get('kiem_chung') == 'co' else ' – chỉ mô tả, chưa dự báo được hướng'))
    d = ['%s – KHUNG %s – %s' % (dg['ten'], k['ten'].upper(), luc(lap)), 'KẾT LUẬN: ' + '. '.join(kl_) + '.']
    vung = [c for c in cau if not c.startswith(('Xu hướng', 'Kiểm chứng'))]
    xh = [c for c in cau if c.startswith(('Xu hướng', 'Kiểm chứng'))]
    n = 0
    for ten_, ds in (('KHOẢNG GIÁ', vung), ('XU HƯỚNG', xh), ('LƯU Ý', dg['luu_y'])):
        if ds:
            n += 1
            d += ['', '%d) %s' % (n, ten_)] + ['   • ' + c for c in ds]
    d += ['', _cuoi(lap)]
    return '\n'.join(d)


# ---------- hoi - dap ----------
def hoi_dap(dg=None):
    """Cau hoi hay gap. Vi du lay so that tu dg (thuong la BTC); khong co so -> khong co vi du (khong bia)."""
    k1d = next((k for k in ((dg or {}).get('khung') or []) if k['khung'] == '1d' and k.get('vung')), None)
    kxh = next((k for k in ((dg or {}).get('khung') or []) if k.get('state') is not None), None)
    ten = (dg or {}).get('ten') or ''
    vd = lambda s: s if k1d else None                                             # noqa: E731
    v = (k1d or {}).get('vung') or {}
    tin = (k1d or {}).get('tin') or {}
    ds = [
        ('Vùng 70% là gì?',
         'Là khoảng giá mà phần mềm ước tính giá cuối khung sẽ rơi vào khoảng 7 trong 10 lần. 3 lần còn lại giá nằm ngoài (trên hoặc dưới).',
         vd('%s khung 1 ngày: vùng 70%% là %s – %s, lập lúc giá %s.' % (ten, gia(v.get('q15')), gia(v.get('q85')), gia(v.get('gia'))))),
        ('Vùng 90% khác vùng 70% thế nào?',
         'Rộng hơn, đổi lại chắc hơn: khoảng 9 trong 10 lần giá cuối khung nằm trong đó. Dùng vùng 90% khi cần biết "xấu nhất thường tới đâu".',
         vd('%s khung 1 ngày: vùng 90%% là %s – %s.' % (ten, gia(v.get('q05')), gia(v.get('q95'))))),
        ('Vùng giá nói về lúc nào?',
         'Về giá TẠI THỜI ĐIỂM ĐÍCH (hết khung), không phải giá cao nhất / thấp nhất trong suốt khung. Giữa chừng giá vẫn có thể ra ngoài vùng rồi quay lại.',
         vd('Vùng 1 ngày ở trên nói về giá lúc %s.' % luc(v.get('den')))),
        ('Trung vị là gì?',
         'Là mức giữa của dự báo: một nửa số lần giá cao hơn, một nửa thấp hơn. Nó thường rất sát giá hiện tại – KHÔNG phải mục tiêu giá.',
         vd('Trung vị 1 ngày của %s: %s (so với giá lúc lập: %s).' % (ten, gia(v.get('q50')), pt(v['q50'] / v['gia'] - 1) if k1d else ''))),
        ('"Độ đúng đã đo" là gì?',
         'Là kết quả kiểm định lùi: chạy lại mô hình trên quá khứ (không nhìn trước tương lai) rồi đếm bao nhiêu lần giá thật rơi trong vùng. '
         'Vùng 70% tốt thì trúng gần 70%, vùng 90% trúng gần 90%.',
         vd('Ô %s – 1 ngày: %s' % (ten, tin.get('ly_do', '')))),
        ('Mức tin cao / vừa / thấp / chưa đo tính thế nào?',
         'CAO: đủ mẫu (từ 100 lần) và trúng lệch không quá 5 điểm % (vùng 70%) và 4 điểm % (vùng 90%). VỪA: lệch không quá 10 và 7 điểm %. '
         'THẤP: lệch hơn thế. CHƯA ĐO: ô đó chưa chạy kiểm định lùi.', None),
        ('Trúng 60% ở vùng 70% nghĩa là sao?',
         'Vùng đang hẹp hơn thực tế: giá ra ngoài nhiều hơn công bố. Khi đọc nên coi vùng thật rộng hơn con số hiển thị. Ngược lại, trúng 80% là vùng rộng hơn cần thiết.', None),
        ('Vì sao phần mềm không nói giá sẽ tăng hay giảm?',
         'Vì kiểm định lùi cho thấy mô hình đoán hướng không hơn tung đồng xu ở hầu hết coin và khung. Phần mềm chỉ hiện xác suất tăng ở ô nào đã đạt kiểm định; '
         'còn lại ghi "hướng: không đoán được". Thứ đo được là ĐỘ RỘNG dao động, không phải chiều.', None),
        ('Xu hướng TĂNG / ĐI NGANG / GIẢM lấy từ đâu?',
         'Từ 3 tiêu chí trên nến của chính khung đó: cấu trúc đỉnh – đáy, đường trung bình (MA), động lượng. Mỗi tiêu chí +1 / 0 / −1, cộng lại thành điểm −3 … +3.',
         ('%s khung %s hiện %s.' % (ten, kxh['ten'], kxh['xu_huong'])) if kxh else None),
        ('Xu hướng TĂNG có nghĩa là giá sẽ tăng tiếp không?',
         'Không chắc. Xu hướng mô tả hiện trạng. Chỉ khung nào ghi "nghiêng tăng / nghiêng giảm – đã kiểm chứng" mới có bằng chứng thống kê; '
         'khung ghi "trạng thái mô tả" thì sau trạng thái đó giá tăng hay giảm gần như ngang tỷ lệ nền.', None),
        ('Mốc gãy xu hướng là gì?',
         'Là mức giá mà nếu nến của khung đó ĐÓNG CỬA vượt qua thì cấu trúc đỉnh – đáy đổi chiều (ví dụ đang TĂNG, đóng dưới đáy gần nhất thì gãy cấu trúc tăng). '
         'Phải chờ nến đóng, giá chạm rồi rút lại chưa tính.', None),
        ('Các khung ngược nhau thì đọc thế nào?',
         'Khung ngắn phản ánh vài giờ – vài ngày, khung dài phản ánh vài tuần – tháng. Ngược nhau nghĩa là đang có nhịp ngắn đi ngược nhịp dài; '
         'phần mềm chỉ nêu hiện trạng, không kết luận khung nào "thắng".', None),
        ('Vùng rộng ra / hẹp lại nói lên điều gì?',
         'Rộng ra: mô hình ước tính biến động sắp tới lớn hơn (thường sau những cây nến mạnh). Hẹp lại: biến động dự báo giảm. Không nói gì về chiều.', None),
        ('"Rủi ro 90%" đọc thế nào?',
         'Mép dưới của vùng 90% là mức mà giá cuối khung thấp hơn nó chỉ khoảng 1 trong 20 lần (nếu vùng đúng như đã đo). Đây là ước tính thống kê, không phải mức chặn lỗ.',
         vd('%s sau 1 ngày: thấp hơn %s (%s) khoảng 1/20 lần.' % (ten, gia(v.get('q05')), pt(v['q05'] / v['gia'] - 1) if k1d else ''))),
        ('Vì sao có coin thiếu khung?',
         'Coin mới niêm yết chưa đủ lịch sử để huấn luyện và hiệu chuẩn khung đó (khung càng dài càng cần nhiều ngày dữ liệu). Phần mềm để trống chứ không ước lượng thay.', None),
        ('Số liệu cập nhật khi nào? Sao biết số đang cũ?',
         'Lịch Windows chạy mỗi giờ (phút 05). Mỗi dự báo ghi giờ lập; nếu quá %d giờ chưa có bản mới, phần "Đọc kết quả" hiện dòng SỐ LIỆU CŨ. Xem thêm trang Vận hành.' % CU_SAU_GIO, None),
        ('Vùng "học máy" và vùng "nền" khác gì?',
         'Vùng nền tính từ biến động gần đây (GARCH + biến động ngầm định quyền chọn với BTC, ETH). Vùng học máy chỉnh thêm theo đặc trưng thị trường. '
         'Với mỗi coin × khung, phần mềm tự chọn loại nào cho điểm tốt hơn trên dữ liệu hiệu chuẩn.', None),
        ('Tôi có nên mua / bán theo các con số này không?',
         'Phần mềm không đưa khuyến nghị mua bán. Nó cho biết khoảng dao động thường gặp và độ đúng đã đo của khoảng đó, để anh tự cân nhắc rủi ro. '
         'Không nối tài khoản sàn, không đặt lệnh.', None),
    ]
    return [dict(hoi=h, dap=d, vi_du=x) for h, d, x in ds]
