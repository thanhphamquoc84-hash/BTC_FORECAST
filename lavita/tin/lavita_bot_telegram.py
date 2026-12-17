# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - BOT TELEGRAM CHI DOC + GIAM SAT MAY / LICH (Q2, 21/11/2026)

Anh nhan lenh cho bot tren dien thoai, bot tra so lieu da co tren may (khong chay du bao, khong doi cai dat, khong lenh nao ghi):
  /btc  /eth 4h  /sol ...   doc ket qua 1 coin (them khung -> chi tiet khung do)
  /xuhuong                  bang xu huong 6 khung cac coin dang theo doi
  /canhbao                  5 canh bao tu dong gan nhat
  /suckhoe                  lan cap nhat cuoi, do cu cua so lieu, van de dang co
  /trogiup                  danh sach lenh
An toan: chi tra loi DUNG chat id da luu (Credential Manager); tin tu nguoi khac bi bo qua, khong tra loi. Khong mo cong mang
(bot tu hoi may chu Telegram - long polling). Token khong bao gio duoc in / ghi nhat ky.
Ban tin gon 30 phut (M1, lavita_ban_tin_30.py): bot tu gui luc :00 / :30, tru gio yen lang.
Giam sat (10 phut 1 lan, doc lap voi lich cap nhat): lan cap nhat chay qua 30 phut, so lieu cu qua 3 gio -> bao Telegram (nhac lai sau 6 gio).
Chay: CHAY_BOT_TELEGRAM.bat (dong cua so = tat). Thu khong can mang:  python lavita_bot_telegram.py --hoi "/btc"
"""
import json, os, sqlite3, sys, time, urllib.error, urllib.request

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # goc repo (file nay nam trong lavita\<nhom>\)
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
GIO = 3600000
TG_MAX = 3800
CHAY_QUA_PHUT, CU_QUA_GIO, NHAC_LAI_GIO, GIAM_SAT_GIAY = 30, 3, 6, 600
KHUNG = ['1h', '4h', '8h', '1d', '1w', '1m']
MUI = {1: '▲', 0: '▬', -1: '▼'}
TRO_GIUP = ('Lệnh (bot chỉ đọc số liệu trên máy):\n'
            '\n'
            'XEM NHANH\n'
            '/bantin – bản tin sáng có giải thích (thêm "gon", "tuan" hoặc "daydu")\n'
            '/bantin30 – giá, khoảng ngày, xu hướng từng coin (tự gửi :00, :30)\n'
            '/btc – đọc kết quả BTC (thay bằng mã coin khác: /eth, /sol…)\n'
            '/btc 4h – chi tiết 1 khung (1h, 4h, 8h, 1d, 1w, 1m)\n'
            '/hinh – 3 hình: toàn cảnh, vùng giá BTC, BTC giữa đáy và đỉnh\n'
            '/vunggia eth – hình vùng giá + mốc của 1 coin, có giải thích\n'
            '/bieudo btc – ảnh biểu đồ giá 7 ngày + vùng dự báo\n'
            '\n'
            'TÍN HIỆU\n'
            '/xuhuong – xu hướng 6 khung các coin đang theo dõi\n'
            '/boicanh – tâm lý, funding, dòng tiền, coin mạnh / yếu so với BTC\n'
            '/adx btc – ADX 5 khung + luật đang theo dõi\n'
            '/daydinh – BTC cách đáy / đỉnh các khung bao xa\n'
            '/biendo btc – giá cao / thấp nhất sẽ nằm trong khoảng nào\n'
            '/moc btc – mốc hỗ trợ / kháng cự và xác suất chạm\n'
            '/tinhhuong – bảng tra: tình huống nào đã qua kiểm chứng\n'
            '\n'
            'ĐỘ TIN CẬY\n'
            '/chiso – chỉ số nào đoán đúng xu hướng (1 coin: /chiso eth 4h)\n'
            '/chienluoc – các chiến lược BTC đã kiểm định\n'
            '/chienluoc 7 – chiến lược số 7 thắng / thua lúc nào\n'
            '/chienluoc coin – kiểm thử chiến lược theo coin\n'
            '/theodoi – tín hiệu đã ghi và tự chấm từ khi theo dõi\n'
            '/giaithich rsi – từ điển: chỉ số đo gì, đọc thế nào\n'
            '\n'
            'CẢNH BÁO, DANH MỤC, HỆ THỐNG\n'
            '/canhbao – 5 cảnh báo tự động gần nhất\n'
            '/danhmuc – giá trị, lãi / lỗ, rủi ro 1 ngày của danh mục\n'
            '/suckhoe – lần cập nhật cuối, số liệu cũ hay mới\n'
            '\n'
            'Số liệu tham khảo, không phải khuyến nghị đầu tư.')


def _mods():
    import dien_giai as DG
    import xu_huong as XH
    import trang_hoi_dap as HD
    return DG, XH, HD


# ---------- giam sat (ham thuan theo tham so) ----------
def giam_sat(goc=None, bay_gio=None):
    """-> ds van de [(ma, cau)]. Chi doc."""
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    ra = []
    khoa = os.path.join(goc, 'data', 'lich.khoa')
    try:
        phut = (bay_gio / 1000 - os.path.getmtime(khoa)) / 60
        if phut > CHAY_QUA_PHUT:
            ra.append(('chay_lau', 'Lần cập nhật theo lịch đang chạy đã %d phút chưa xong (bình thường vài phút) – máy quá tải hoặc bị treo.' % phut))
    except OSError:
        pass
    p = os.path.join(goc, 'data', 'btc.sqlite')
    if os.path.isfile(p):
        try:
            c = sqlite3.connect('file:%s?mode=ro' % p.replace('\\', '/'), uri=True, timeout=10)
            try:
                m = c.execute('SELECT MAX(created_ts) FROM forecasts').fetchone()[0]
            finally:
                c.close()
            if m and bay_gio - m > CU_QUA_GIO * GIO:
                ra.append(('so_lieu_cu', 'Dự báo mới nhất lập cách đây %d giờ (bình thường mỗi giờ 1 lần) – số liệu trên trang và trên bot đang CŨ.' % ((bay_gio - m) // GIO)))
        except sqlite3.Error as e:
            ra.append(('csdl', 'Không đọc được cơ sở dữ liệu (%s).' % type(e).__name__))
    return ra


def can_bao(van_de, da_bao, bay_gio):
    """Chong nhac don dap: moi ma van de nhac lai sau NHAC_LAI_GIO. -> (ds cau can gui, da_bao moi). Het van de -> bao 1 lan 'da on'."""
    moi, gui = dict(da_bao or {}), []
    dang = {m for m, _ in van_de}
    for m, cau in van_de:
        if bay_gio - moi.get(m, 0) >= NHAC_LAI_GIO * GIO:
            moi[m] = bay_gio
            gui.append('⚠ ' + cau)
    for m in [k for k in moi if k not in dang]:
        del moi[m]
        gui.append('✅ Đã hết vấn đề: %s.' % {'chay_lau': 'lần cập nhật đã chạy xong', 'so_lieu_cu': 'đã có dự báo mới', 'csdl': 'đọc được cơ sở dữ liệu'}.get(m, m))
    return gui, moi


# ---------- tra loi lenh ----------
def _suc_khoe(goc, bay_gio):
    d = ['SỨC KHỎE']
    try:
        import lavita_van_hanh as VH
        tt = VH.doc_trang_thai(goc) or {}
        d.append('• Lần chạy tốt gần nhất: %s' % (tt.get('lan_ok_cuoi') or 'chưa có'))
        if tt.get('loi_lien_tiep'):
            d.append('• Đang hỏng %d lần liên tiếp.' % tt['loi_lien_tiep'])
    except Exception as e:
        d.append('• Không đọc được trạng thái vận hành (%s).' % type(e).__name__)
    vd = giam_sat(goc, bay_gio)
    d += ['• ⚠ ' + c for _, c in vd] or ['• Không thấy vấn đề: lịch không treo, số liệu mới trong %d giờ.' % CU_QUA_GIO]
    return '\n'.join(d)


def _xu_huong(XH):
    XH._gan_mac_dinh()
    ht = XH._doc_json('xu_huong_hien_tai.json')
    if not ht:
        return 'Chưa có số liệu xu hướng.'
    w = XH._G['watchlist']() if XH._G['watchlist'] else ['BTCUSDT']
    co = ht.get('coin') or {}
    d = ['XU HƯỚNG (▲ tăng · ▬ đi ngang · ▼ giảm)', 'Coin   1h 4h 8h 1d 1w 1m']
    for s in w:
        if s in co:
            d.append('%-6s %s' % (s[:-4] if s.endswith('USDT') else s, '  '.join(MUI.get((co[s].get(k) or {}).get('state'), '·') for k in KHUNG)))
    import dien_giai as DG
    d.append('Tính trên nến đến %s. Xu hướng mô tả hiện trạng; khung nào có giá trị dự báo xem /btc.' % DG.luc(ht.get('du_lieu_den')))
    d.append(DG.GHI_CHU)
    return '\n'.join(d)


def _canh_bao(goc):
    import lavita_canh_bao_tm as CB
    import dien_giai as DG
    nk = CB.doc(goc)['nhat_ky'][-5:]
    if not nk:
        return 'Chưa có cảnh báo tự động nào.'
    return '\n\n'.join('%s – %s\n%s' % (DG.luc(x.get('luc')), x['tieu_de'], x['noi_dung']) for x in reversed(nk)) + '\n\n' + CB.GHI_CHU


def _chien_luoc(goc):
    """Tom tat ket qua kiem thu chien luoc (reports\\chien_luoc\\ket_qua.json)."""
    try:
        with open(os.path.join(goc, 'reports', 'chien_luoc', 'ket_qua.json'), encoding='utf-8') as f:
            d = json.load(f)
    except (OSError, ValueError):
        return 'Chưa có kết quả kiểm thử chiến lược (chạy ở trang Chiến lược theo coin).'
    pt = lambda v, n=1: '–' if v is None else ('%+.*f' % (n, v * 100)).replace('.', ',') + '%'     # noqa: E731
    dm = d['dem']
    ra = ['CHIẾN LƯỢC ĐÃ KIỂM THỬ (ngoài mẫu, %d quy tắc cố định)' % d['so_quy_tac'],
          'ĐẠT %d · chưa đủ bằng chứng %d · không đạt %d · không đủ dữ liệu %d' % (dm['dat'], dm['chua_du'], dm['khong_dat'], dm['khong_du_du_lieu'])]
    for nhan, ten in (('dat', 'ĐẠT'), ('chua_du', 'CHƯA ĐỦ BẰNG CHỨNG')):
        ds = [x for x in d['ds'] if x['nhan'] == nhan]
        if ds:
            ra.append('')
            ra.append(ten + ':')
        for x in ds[:12]:
            m, h = x['ngoai_mau'], x.get('hien_tai')
            ra.append('• %s: %d lệnh, thắng %d%%, lãi TB/lệnh %s, lãi gộp %s (mua rồi giữ %s)%s' % (
                x['coin'][:-4], m['so_lenh'], round(m['ty_le_thang'] * 100), pt(m['lai_tb'], 2), pt(m['lai']), pt(x['mua_giu']),
                ' – ĐIỀU KIỆN VÀO ĐANG THỎA: ' + h['ten'] if h and h.get('dieu_kien_vao') and nhan == 'dat' else ''))
    if not dm['dat']:
        ra += ['', 'Không coin nào có quy tắc qua đủ 4 điều kiện kiểm thử.']
    return '\n'.join(ra + ['', d['ghi_chu']])


def tra_loi(text, goc=None, bay_gio=None):
    """Lenh -> van ban tra loi. Khong co lenh nao thay doi may."""
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    tu = (text or '').strip().split()
    if not tu or not tu[0].startswith('/'):
        return TRO_GIUP
    lenh = tu[0][1:].split('@')[0].lower()
    if lenh in ('start', 'trogiup', 'help'):
        return TRO_GIUP
    if lenh == 'suckhoe':
        return _suc_khoe(goc, bay_gio)
    DG, XH, HD = _mods()
    XH._gan_mac_dinh()                       # nap watchlist truoc (ham nay dat lai goc) roi moi tro goc
    XH._G['goc'] = goc
    if lenh == 'xuhuong':
        return _xu_huong(XH)
    if lenh == 'canhbao':
        return _canh_bao(goc)
    if lenh == 'boicanh':
        import lavita_boi_canh as BC
        return BC.van_ban(BC.tong_hop(goc, 'BTCUSDT', bay_gio, sorted(XH._universe())))
    if lenh == 'chienluoc':                  # N4: danh sach chien luoc BTC / chi tiet thang - thua theo giai doan; "coin" = bang kiem thu theo coin nhu truoc
        ts = [t.lower() for t in tu[1:]]
        if ts and ts[0] in ('coin', 'tomtat'):
            return _chien_luoc(goc)
        from lavita.nghien_cuu import lavita_chien_luoc_giai_doan as GD
        kq = GD.doc(goc)
        if ts and ts[0].isdigit():
            return GD.van_ban_chi_tiet(kq, int(ts[0]))
        return GD.van_ban_danh_sach(kq)
    if lenh == 'bantin30':                   # M1: xem ngay ban tin 30 phut (chi doc: so voi ban tin da gui gan nhat, khong ghi trang thai)
        from lavita.tin import lavita_ban_tin_30 as B30
        cs = XH._G['watchlist']() if XH._G['watchlist'] else ['BTCUSDT']
        gia, cu = B30.gia_truc_tiep(cs), None
        if not gia:
            tm = B30.gia_trong_may(goc, cs)
            gia, cu = {k: v[:2] for k, v in tm.items()}, max((v[2] for v in tm.values()), default=None)
        return B30.noi_dung(bay_gio, cs, gia, B30._khoang_ngay(goc), B30._xu_huong(goc), B30.doc(goc).get('coin') or {}, cu)[0] if gia else 'Chưa lấy được giá (mất mạng và máy chưa có số liệu).'
    if lenh == 'bantin':                     # D4: ban tin gon (chi doc)
        ts = [t.lower() for t in tu[1:]]            # K1: mac dinh ban GON de hieu; "daydu" = ban day du so lieu nhu truoc
        BT = __import__('lavita_ban_tin')
        if any(t in ('daydu', 'đầyđủ', 'day', 'full') for t in ts):
            ham = BT.noi_dung
        elif any(t in ('gon', 'gọn') for t in ts):
            ham = BT.noi_dung_gon
        else:                                       # N2: mac dinh = ban gop co giai thich (giong ban tin 07:00)
            from lavita.tin.lavita_ban_tin_gop import noi_dung_gop as ham
        return ham(goc, bay_gio, tuan=any(t in ('tuan', 'tuần') for t in ts), coins=XH._G['watchlist']() if XH._G['watchlist'] else None)
    if lenh == 'moc':                      # F3: moc ho tro / khang cu + xac suat cham (chi doc reports\\moc_gia\\hien_tai.json)
        ts = [t.lower() for t in tu[1:]]
        kh = next((t for t in ts if t in ('1h', '4h', '8h', '1d', '1w')), '1d')
        c = next((t for t in ts if t != kh), 'btc').upper()
        return __import__('lavita_moc_gia').van_ban(goc, c if c.endswith('USDT') else c + 'USDT', kh)
    if lenh == 'biendo':                   # F1: bien do dao dong (chi doc reports\\bien_do\\hien_tai.json)
        ts = [t.lower() for t in tu[1:]]
        c = next((t for t in ts if not t.isdigit()), 'btc').upper()
        return __import__('lavita_bien_do').van_ban(goc, c if c.endswith('USDT') else c + 'USDT', next((t for t in ts if t.isdigit()), '70'))
    if lenh == 'giaithich':                # E1: tu dien chi so (chi doc)
        return __import__('lavita_tu_dien').van_ban(' '.join(tu[1:]), goc)
    if lenh == 'adx':                      # H4: ADX + DI 5 khung cua 1 coin + luat dang theo doi (chi doc)
        c = (tu[1] if len(tu) > 1 else 'btc').upper()
        import lavita_theo_doi as TD
        a = TD.tom_tat_adx(goc)
        return __import__('lavita_adx').van_ban(goc, c if c.endswith('USDT') else c + 'USDT') + '\n\nLuật ' + a['chot'] + (
            '\nĐang chờ chấm: ' + ', '.join(x['coin'][:-4] for x in a['cho']) + '.' if a['cho'] else '\nHiện không có coin nào đang chờ chấm.')
    if lenh == 'daydinh':                  # D9: BTC cach day / dinh cac khung + thong ke qua khu (chi doc)
        return __import__('lavita_btc_day_dinh').van_ban(goc, bay_gio)
    if lenh == 'tinhhuong':                # D7: bang tra thong ke tinh huong (chi doc thong_ke\\tinh_huong.json)
        return __import__('lavita_tinh_huong').the_tra_cuu(goc)
    if lenh == 'theodoi':                  # D1: so theo doi tin hieu ve sau
        return __import__('lavita_theo_doi').van_ban(goc)
    if lenh == 'chiso':                    # D0: xac suat dung cua cac chi so (chi doc reports/chi_so)
        import lavita_chi_so as CSO
        if len(tu) < 2:
            return CSO.van_ban(goc)
        ma = tu[1].upper()
        if not ma.isalnum() or len(ma) > 16:
            return TRO_GIUP
        return CSO.van_ban(goc, ma + ('' if ma.endswith('USDT') else 'USDT'), tu[2].lower() if len(tu) > 2 else '1d')
    if lenh == 'danhmuc':
        import lavita_cong_cu as CC
        tt = CC.danh_muc_tom_tat(goc)
        kb = None
        if tt.get('co'):
            gt = {}
            for x in tt['dong']:
                gt[x['coin']] = gt.get(x['coin'], 0) + x['gia_tri']
            kb = CC.kich_ban_btc(gt, CC.beta_btc(os.path.join(goc, 'data', 'btc.sqlite'), sorted(gt)), muc=(10, 20))
        return CC.danh_muc_van_ban(tt, kb)
    if lenh == 'hinh':                     # G1: bo hinh cua ban tin (can matplotlib)
        import lavita_hinh as HI
        import lavita_canh_bao_tm as CB
        ds = HI.bo_anh(goc, CB._watchlist(goc))
        return dict(ds_anh=ds) if ds else 'Chưa có dữ liệu để vẽ hình.'
    if lenh == 'vunggia':                  # G1: hinh vung gia + moc cua 1 coin
        ma = (tu[1] if len(tu) > 1 else 'btc').upper()
        if not ma.isalnum() or len(ma) > 16:
            return TRO_GIUP
        x = __import__('lavita_hinh').anh_vung_gia(goc, ma + ('' if ma.endswith('USDT') else 'USDT'))
        return dict(ds_anh=[x]) if x else 'Chưa có số liệu vùng giá của %s (tự tính trong lần cập nhật mỗi giờ).' % ma
    if lenh == 'bieudo':
        ma = (tu[1] if len(tu) > 1 else 'btc').upper()
        if not ma.isalnum() or len(ma) > 16:
            return TRO_GIUP
        sym = ma + ('' if ma.endswith('USDT') else 'USDT')
        import lavita_bieu_do as BD
        anh = BD.ve(goc, sym)
        if not anh:
            return 'Chưa có dữ liệu để vẽ biểu đồ %s.' % ma
        return dict(anh=anh, chu='%s – giá 7 ngày và vùng dự báo. Đọc chi tiết: /%s. Tham khảo, không phải khuyến nghị đầu tư.' % (ma, ma.lower().replace('usdt', '')))
    if not lenh.isalnum() or len(lenh) > 12:
        return TRO_GIUP
    sym = lenh.upper() + ('' if lenh.upper().endswith('USDT') else 'USDT')
    dg = HD._dien_giai(sym)
    if not dg['co']:
        return 'Không có số liệu cho %s. Gõ /trogiup để xem lệnh.' % lenh.upper()
    kh = tu[1].lower() if len(tu) > 1 else None
    if kh:
        k = next((x for x in dg['khung'] if x['khung'] == kh), None)
        if not k:
            return 'Không có khung "%s" cho %s. Các khung: %s.' % (kh, dg['ten'], ', '.join(x['khung'] for x in dg['khung']))
        return '\n'.join(['%s – KHUNG %s' % (dg['ten'], k['ten'].upper())] + ['• ' + c for c in k['cau']] +
                         ['• LƯU Ý: ' + c for c in dg['luu_y']] + ['', dg['ghi_chu']])
    return DG.van_ban(dg, day_du=False) + '\nChi tiết 1 khung: /%s 1d' % lenh


def cat(text):
    """Cat tin dai theo dong cho vua gioi han Telegram."""
    ra, hien = [], ''
    for dong in text.split('\n'):
        if len(hien) + len(dong) + 1 > TG_MAX and hien:
            ra.append(hien)
            hien = ''
        hien += (('\n' if hien else '') + dong)[:TG_MAX]
    return ra + ([hien] if hien else [])


# ---------- vong lap (mang) ----------
def _goi(tk, phuong_thuc, tham_so, cho=60, _mo=None):
    req = urllib.request.Request('https://api.telegram.org/bot%s/%s' % (tk, phuong_thuc), data=json.dumps(tham_so).encode('utf-8'),
                                 headers={'Content-Type': 'application/json'})
    with (_mo or urllib.request.urlopen)(req, timeout=cho) as r:
        return json.loads(r.read().decode('utf-8'))


def _tt_file(goc):
    return os.path.join(goc, 'data', 'bot_telegram.json')


def _doc_tt(goc):
    try:
        with open(_tt_file(goc), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _ghi_tt(goc, tt):
    p = _tt_file(goc)
    with open(p + '.tam', 'w', encoding='utf-8') as f:
        json.dump(tt, f)
    os.replace(p + '.tam', p)


BO_QUA = []          # cac tin bi bo qua gan day (chat id + ten nguoi gui)


def gui_anh_tg(tk, chat, anh, chu='', _mo=None):
    """sendPhoto (multipart tu viet, chi thu vien chuan)."""
    bien = '----lavita%d' % int(time.time() * 1000)
    phan = b''
    for k, v in (('chat_id', str(chat)), ('caption', chu[:1000])):
        phan += ('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n%s\r\n' % (bien, k, v)).encode('utf-8')
    phan += ('--%s\r\nContent-Disposition: form-data; name="photo"; filename="bieu_do.png"\r\nContent-Type: image/png\r\n\r\n' % bien).encode() + anh + ('\r\n--%s--\r\n' % bien).encode()
    req = urllib.request.Request('https://api.telegram.org/bot%s/sendPhoto' % tk, data=phan, headers={'Content-Type': 'multipart/form-data; boundary=' + bien})
    with (_mo or urllib.request.urlopen)(req, timeout=40) as r:
        return json.loads(r.read().decode('utf-8'))


def xu_ly(cap_nhat, chat_duoc, gui, goc=None, bay_gio=None, gui_anh=None, ban_phim=None):
    """1 lo getUpdates -> (offset moi, so tin da tra loi, so tin bo qua). Chi tra loi chat_duoc."""
    off, tra, bo = None, 0, 0
    for u in cap_nhat:
        off = u['update_id'] + 1
        m = u.get('message') or {}
        if str((m.get('chat') or {}).get('id')) != str(chat_duoc) or not m.get('text'):
            bo += 1
            ch, ng = m.get('chat') or {}, m.get('from') or {}       # ghi lai ai nhan (khong phai bi mat) de anh doi chieu chat id
            BO_QUA.append('chat %s (%s, @%s)' % (ch.get('id'), ng.get('first_name'), ng.get('username')))
            del BO_QUA[:-20]
            continue
        try:
            tl = tra_loi(m['text'], goc, bay_gio)
        except Exception as e:                         # 1 lenh loi khong lam chet bot; khong lo chi tiet
            tl = 'Lỗi khi đọc số liệu (%s). Thử lại sau hoặc gõ /suckhoe.' % type(e).__name__
        if isinstance(tl, dict):                       # tra loi bang anh (bieu do); khong gui duoc anh -> gui chu
            try:
                if not gui_anh:
                    raise RuntimeError('khong co kenh gui anh')
                for x in tl.get('ds_anh') or [tl]:
                    gui_anh(x['anh'], x.get('chu', ''))
                tl = ''
            except Exception as e:
                tl = 'Không gửi được ảnh biểu đồ (%s). %s' % (type(e).__name__, tl.get('chu', '') or ' '.join(x.get('chu', '') for x in tl.get('ds_anh') or [])[:900])
        cac = cat(tl)
        for i, doan in enumerate(cac):
            if ban_phim and i == len(cac) - 1:         # D5: nut bam di kem phan cuoi cua cau tra loi
                gui(doan, ban_phim(m['text']))
            else:
                gui(doan)
        tra += 1
    return off, tra, bo


# ---------- D5: nut bam thay cho go lenh (ban phim tra loi cua Telegram; bam nut = gui dung dong lenh do) ----------
LENH_CHUNG = ('start', 'trogiup', 'help', 'suckhoe', 'xuhuong', 'canhbao', 'boicanh', 'chienluoc', 'chiso', 'theodoi', 'tinhhuong', 'adx', 'daydinh', 'biendo', 'moc', 'hinh', 'vunggia', 'giaithich', 'bantin', 'bantin30', 'danhmuc', 'bieudo')


def ban_phim(text='', coins=None):
    """Ban phim nut bam theo ngu canh: vua hoi 1 coin -> hang dau la cac khung + bieu do + chi so cua coin do. -> reply_markup."""
    coins = [s[:-4].lower() if s.upper().endswith('USDT') else s.lower() for s in (coins or ['BTCUSDT'])][:4]
    tu = (text or '').strip().split()
    lenh = tu[0][1:].split('@')[0].lower() if tu and tu[0].startswith('/') else ''
    ma = tu[1].lower() if lenh in ('bieudo', 'chiso', 'biendo', 'moc', 'vunggia') and len(tu) > 1 else lenh
    hang = []
    if ma and ma not in LENH_CHUNG and ma.isalnum() and len(ma) <= 12:
        ma = ma[:-4] if ma.endswith('usdt') else ma
        hang.append(['/%s 4h' % ma, '/%s 1d' % ma, '/%s 1w' % ma])
        hang.append(['/%s' % ma, '/bieudo %s' % ma, '/chiso %s' % ma])
    hang.append(['/' + c for c in coins])
    hang += [['/bantin', '/xuhuong', '/canhbao'], ['/danhmuc', '/chiso', '/trogiup']]
    return dict(keyboard=[[dict(text=t) for t in h] for h in hang], resize_keyboard=True, is_persistent=True)


def nhip(goc):
    try:
        with open(os.path.join(goc, 'data', 'bot_telegram.nhip'), 'w') as f:
            f.write(str(os.getpid()))
    except OSError:
        pass


def vong_lap(goc=None):
    goc = goc or GOC
    import lavita_van_hanh as VH
    tk, chat = VH._lay_token()
    if not (tk and chat):
        print('Chua luu token / chat id Telegram (trang Cai dat / Chay). Khong chay bot.')
        return 2
    gui = lambda t, bp=None: _goi(tk, 'sendMessage', dict(chat_id=chat, text=t, disable_web_page_preview=True, **(dict(reply_markup=bp) if bp else {})), 20)      # noqa: E731

    def phim(text):                                    # D5: nut bam theo danh sach coin dang theo doi (doc lai moi lan, loi -> BTC)
        try:
            XH = _mods()[1]
            XH._gan_mac_dinh()
            return ban_phim(text, XH._G['watchlist']() if XH._G['watchlist'] else None)
        except Exception:
            return ban_phim(text)
    tt = _doc_tt(goc)
    print('Bot Telegram dang chay (chi doc). Dong cua so nay de tat.')
    lan_gs = 0
    while True:
        nhip(goc)                                      # nhip song cho lavita_tu_bat.py (biet bot con chay)
        try:
            r = _goi(tk, 'getUpdates', dict(offset=tt.get('offset'), timeout=50, allowed_updates=['message']), 70)
            off, tra, bo = xu_ly(r.get('result') or [], chat, gui, goc, gui_anh=lambda a, c: gui_anh_tg(tk, chat, a, c), ban_phim=phim)
            if off:
                tt['offset'] = off
                _ghi_tt(goc, tt)
            if tra or bo:
                print(time.strftime('%H:%M'), 'tra loi %d, bo qua %d (khong phai chat da luu)%s' % (tra, bo, (': ' + '; '.join(BO_QUA[-bo:])) if bo else ''))
        except Exception as e:                         # khong in str(e): URL co token
            print(time.strftime('%H:%M'), 'loi mang / Telegram:', type(e).__name__, getattr(e, 'code', ''))
            time.sleep(30)
        if time.time() - lan_gs >= GIAM_SAT_GIAY:
            lan_gs = time.time()
            try:
                cau, tt['da_bao'] = can_bao(giam_sat(goc), tt.get('da_bao'), int(time.time() * 1000))
                for c in cau:
                    gui('LAVITA coin – giám sát\n' + c)
                _ghi_tt(goc, tt)
            except Exception as e:
                print(time.strftime('%H:%M'), 'giam sat loi:', type(e).__name__)
        try:                                           # M1: ban tin gon 30 phut (:00 / :30; tu bo qua gio yen lang, luot da gui, luot qua tre)
            from lavita.tin import lavita_ban_tin_30 as B30
            kq = B30.moi_vong(goc, lambda t: [gui(x) for x in cat(t)])
            if kq == 'da_gui':
                print(time.strftime('%H:%M'), 'da gui ban tin 30 phut')
        except Exception as e:
            print(time.strftime('%H:%M'), 'ban tin 30 phut loi:', type(e).__name__)


def kiem_ket_noi():
    """Thu token (getMe) + gui 1 tin thu. Khong in token."""
    import lavita_van_hanh as VH
    tk, chat = VH._lay_token()
    if not (tk and chat):
        return 'Chưa lưu token / chat id.'
    try:
        ten = _goi(tk, 'getMe', {}, 20)['result'].get('username')
    except Exception as e:
        return 'Token không dùng được (%s %s).' % (type(e).__name__, getattr(e, 'code', ''))
    try:
        _goi(tk, 'sendMessage', dict(chat_id=chat, text='LAVITA coin: bot đã nối. Gõ /trogiup để xem lệnh.'), 20)
        return 'Bot @%s hoạt động, đã gửi tin thử.' % ten
    except urllib.error.HTTPError as e:
        return ('Bot @%s đúng token nhưng KHÔNG gửi được tới chat của anh (mã %s). Mã 403 = anh chưa bấm Start với bot hoặc đã chặn bot: '
                'mở Telegram, tìm @%s, bấm Start rồi thử lại.' % (ten, e.code, ten))
    except Exception as e:
        return 'Bot @%s: gửi thử lỗi (%s).' % (ten, type(e).__name__)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if '--hoi' in sys.argv:
        print(tra_loi(sys.argv[sys.argv.index('--hoi') + 1]))
    elif '--kiem' in sys.argv:
        print(kiem_ket_noi())
    else:
        sys.exit(vong_lap())
