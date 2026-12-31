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
            '/bantin – PDF bản tin sáng (thêm "tuan"; bản chữ: "chu", "gon", "daydu")\n'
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
            '/baocao – PDF tín hiệu 30 phút qua (tự gửi :00, :30)\n'
            '/baocao 7 – PDF 1 chiến lược · /baocao tatca – đủ 36\n'
            '/tuvan – PDF tư vấn chiến lược (đánh giá, lúc này, vì sao thắng/thua)\n'
            '/tuvan 34 – PDF tư vấn chiến lược số 34\n'
            '/baocao homqua – PDF hôm qua: chiến lược nào thắng/thua (tự gửi 7:00)\n'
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


VAN_DE = {   # A4 (19/12/2026): ten muc + cach xu ly cho tin giam sat may theo mau chung
    'chay_lau': ('CẬP NHẬT CHẠY QUÁ LÂU', 'kiểm tra máy có bị treo / quá tải; quá 1 giờ vẫn chưa xong thì khởi động lại máy.'),
    'so_lieu_cu': ('SỐ LIỆU CŨ', 'kiểm tra máy còn bật, có mạng và lịch cập nhật mỗi giờ còn chạy; xem /suckhoe.'),
    'csdl': ('KHÔNG ĐỌC ĐƯỢC CƠ SỞ DỮ LIỆU', 'tệp dữ liệu có thể đang bị khóa; chờ lần cập nhật sau, còn lỗi thì xem /suckhoe.'),
}


def tin_giam_sat(cau, van_de, bay_gio):
    """A4: cac cau can_bao tra ve -> 1 tin theo mau chung (khong mien tru dau tu: tin he thong). Khong co gi -> None."""
    if not cau:
        return None
    gio = time.strftime('%H:%M %d/%m', time.localtime(bay_gio / 1000))
    loi = [c[2:] for c in cau if c.startswith('⚠')]
    het = [c[2:].replace('Đã hết vấn đề: ', '').rstrip('.') for c in cau if c.startswith('✅')]
    ma = {v: k for k, v in van_de}
    if not loi:
        return '✅ GIÁM SÁT MÁY – %s\nKẾT LUẬN: Đã ổn – %s.\n\nKiểm tra lúc %s' % (gio, '; '.join(het), gio[:5])
    ten = [VAN_DE.get(ma.get(c), (c[:40], ''))[0] for c in loi]
    ra = ['⚠ GIÁM SÁT MÁY – %s' % gio, 'KẾT LUẬN: %d vấn đề – %s.' % (len(loi), '; '.join(t.lower() for t in ten))]
    for i, (c, t) in enumerate(zip(loi, ten), 1):
        ra += ['', '%d) %s' % (i, t), '   ' + c]
        xl = VAN_DE.get(ma.get(c), ('', ''))[1]
        if xl:
            ra.append('   → Xử lý: ' + xl)
    if het:
        ra += ['', 'Đã ổn lại: ' + '; '.join(het) + '.']
    ra += ['', 'Kiểm tra lúc %s · nhắc lại sau %d giờ nếu chưa hết' % (gio[:5], NHAC_LAI_GIO)]
    return '\n'.join(ra)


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
    """B5 (19/12/2026) mau chung, tin he thong (khong mien tru) - giong A4."""
    from lavita.tin import lavita_mau as M
    may = []
    try:
        import lavita_van_hanh as VH
        tt = VH.doc_trang_thai(goc) or {}
        ok = tt.get('lan_ok_cuoi')
        may.append('Lần cập nhật tốt gần nhất: %s' % (ok.replace('T', ' ')[:16] if ok else 'chưa có'))
        if tt.get('loi_lien_tiep'):
            may.append('Đang hỏng %d lần liên tiếp' % tt['loi_lien_tiep'])
    except Exception as e:
        tt = {}
        may.append('Không đọc được trạng thái vận hành (%s)' % type(e).__name__)
    vd = giam_sat(goc, bay_gio)
    muc = [('MÁY CẬP NHẬT', may)]
    if vd:
        muc.append(('VẤN ĐỀ', ['⚠ ' + c for _, c in vd] + ['→ Xử lý: ' + VAN_DE[m][1] for m, _ in vd if m in VAN_DE]))
        kl = '%d vấn đề – %s' % (len(vd), '; '.join(VAN_DE.get(m, (m,))[0].lower() for m, _ in vd))
    else:
        kl = 'Ổn – không thấy vấn đề: lịch không treo, số liệu mới trong %d giờ' % CU_QUA_GIO
    if tt.get('loi_lien_tiep') and not vd:
        kl = 'Cần xem – lần cập nhật đang hỏng %d lần liên tiếp' % tt['loi_lien_tiep']
    return M.tin('SỨC KHỎE MÁY', kl, muc, luc=bay_gio, mien_tru=False)


def _xu_huong(XH):
    XH._gan_mac_dinh()
    ht = XH._doc_json('xu_huong_hien_tai.json')
    if not ht:
        return 'Chưa có số liệu xu hướng.'
    w = XH._G['watchlist']() if XH._G['watchlist'] else ['BTCUSDT']
    co = ht.get('coin') or {}
    import dien_giai as DG
    ds = [s for s in w if s in co]
    o = lambda s, ks: [(co[s].get(k) or {}).get('state') for k in ks]          # noqa: E731

    def nghieng(ks, ten):
        st = [x for s in ds for x in o(s, ks) if x is not None]
        if not st:
            return None
        m = max((1, 0, -1), key=st.count)
        return '%s đa số %s (%d/%d ô)' % (ten, {1: 'TĂNG', 0: 'ĐI NGANG', -1: 'GIẢM'}[m], st.count(m), len(st))
    kl = [x for x in (nghieng(['1h', '4h'], 'khung ngắn (1 giờ, 4 giờ)'), nghieng(['1d', '1w', '1m'], 'khung dài (1 ngày – 1 tháng)')) if x]
    den = ht.get('du_lieu_den')
    d = ['XU HƯỚNG %d COIN – %s' % (len(ds), DG.luc(den)), 'KẾT LUẬN: ' + ('; '.join(kl) + ' – chỉ mô tả hiện trạng, không dự báo.').capitalize().replace('tăng', 'TĂNG').replace('giảm', 'GIẢM').replace('đi ngang', 'ĐI NGANG'),
         '', '1) BẢNG (▲ tăng · ▬ đi ngang · ▼ giảm)', 'Coin   1h 4h 8h 1d 1w 1m']
    for s in ds:
        d.append('%-6s %s' % (s[:-4] if s.endswith('USDT') else s, '  '.join(MUI.get(x, '·') for x in o(s, KHUNG))))
    d += ['', 'Khung nào có giá trị dự báo: xem /btc', 'Số liệu %s · %s' % (DG.luc(den)[:5], DG.GHI_CHU)]
    return '\n'.join(d)


def _canh_bao(goc):
    import lavita_canh_bao_tm as CB
    import dien_giai as DG
    nk = CB.doc(goc)['nhat_ky'][-5:]
    if not nk:
        return 'Chưa có cảnh báo tự động nào.'
    return CB.tin_lich_su(nk)                                                          # B5 mau chung


def _chien_luoc(goc):
    """Tom tat ket qua kiem thu chien luoc (reports\\chien_luoc\\ket_qua.json)."""
    try:
        with open(os.path.join(goc, 'reports', 'chien_luoc', 'ket_qua.json'), encoding='utf-8') as f:
            d = json.load(f)
    except (OSError, ValueError):
        return 'Chưa có kết quả kiểm thử chiến lược (chạy ở trang Chiến lược theo coin).'
    pt = lambda v, n=1: '–' if v is None else ('%+.*f' % (n, v * 100)).replace('.', ',') + '%'     # noqa: E731
    dm = d['dem']
    do = time.strftime('%d/%m', time.localtime((d.get('tao_luc') or time.time() * 1000) / 1000))
    ra = ['CHIẾN LƯỢC THEO COIN – %d quy tắc cố định, kiểm ngoài mẫu – đo %s' % (d['so_quy_tac'], do),       # B4 mau chung
          'KẾT LUẬN: ' + ('%d coin có quy tắc ĐẠT đủ 4 điều kiện kiểm thử' % dm['dat'] if dm['dat'] else 'Không coin nào có quy tắc qua đủ 4 điều kiện kiểm thử') +
          '; %d chưa đủ bằng chứng, %d không đạt, %d không đủ dữ liệu.' % (dm['chua_du'], dm['khong_dat'], dm['khong_du_du_lieu'])]
    n = 0
    for nhan, ten in (('dat', 'ĐẠT'), ('chua_du', 'CHƯA ĐỦ BẰNG CHỨNG')):
        ds = [x for x in d['ds'] if x['nhan'] == nhan]
        if not ds:
            continue
        n += 1
        ra += ['', '%d) %s (%d)' % (n, ten, len(ds))]
        for x in ds[:12]:
            m, h = x['ngoai_mau'], x.get('hien_tai')
            ra.append('   • %s: %d lệnh, thắng %d%%, lãi TB/lệnh %s, lãi gộp %s (mua rồi giữ %s)%s' % (
                x['coin'][:-4], m['so_lenh'], round(m['ty_le_thang'] * 100), pt(m['lai_tb'], 2), pt(m['lai']), pt(x['mua_giu']),
                ' – ĐIỀU KIỆN VÀO ĐANG THỎA: ' + h['ten'] if h and h.get('dieu_kien_vao') and nhan == 'dat' else ''))
    ra += ['', 'Kiểm ngoài mẫu, có phí và trượt giá; quy tắc ĐẠT vẫn có thể thôi hiệu quả. Chiến lược BTC: /chienluoc',
           'Số liệu đo %s · Số liệu tham khảo, không phải khuyến nghị đầu tư.' % do]
    return '\n'.join(ra)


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
        return BC.tin(BC.tong_hop(goc, 'BTCUSDT', bay_gio, sorted(XH._universe())))           # B2 mau chung
    if lenh == 'chienluoc':                  # N4: danh sach chien luoc BTC / chi tiet thang - thua theo giai doan; "coin" = bang kiem thu theo coin nhu truoc
        ts = [t.lower() for t in tu[1:]]
        if ts and ts[0] in ('coin', 'tomtat'):
            return _chien_luoc(goc)
        from lavita.nghien_cuu import lavita_chien_luoc_giai_doan as GD
        from lavita.tin import lavita_tu_van as TV
        kq = GD.doc(goc)
        if ts and ts[0].isdigit():
            return TV.tin_chi_tiet(kq, int(ts[0]))                                     # B4: 1 tin gon, day du o /tuvan <so>
        return TV.tin_danh_sach(kq)
    if lenh == 'tuvan':                      # N7: tu van tung chien luoc (danh gia, luc nay, lenh 7 ngay + nguyen nhan, goi y) - chi doc
        from lavita.tin import lavita_tu_van as TV
        ts = [t for t in tu[1:]]
        so = int(ts[0]) if ts and ts[0].isdigit() else None
        try:                                 # tra bang PDF; bot chay _python (khong matplotlib) -> tra chu
            import matplotlib                # noqa: F401
        except ImportError:
            return TV.tu_van(goc, so, bay_gio) if so is not None else TV.danh_sach(goc)
        p, chu, ten = TV.lap_pdf(goc, so, bay_gio, os.path.join(goc, 'reports', 'tu_van_hoi.pdf'))
        return dict(tep=p, ten=ten, chu=chu) if p else chu
    if lenh == 'baocao':                     # N6: PDF chien luoc + tin hieu 30 phut qua (gui bang tep)
        try:
            from lavita.tin import lavita_bao_cao_pdf as BCP
        except ImportError:
            return 'Bot đang chạy bằng Python không có matplotlib – chưa lập được PDF (chạy bot bằng .venv).'
        ts = [t.lower() for t in tu[1:]]
        if ts and ts[0] in ('homqua', 'hômqua', 'ngay', 'ngày'):            # bao cao ngay hom truoc: chien luoc nao thang / thua
            p, chu, ten = BCP.tao_pdf_ngay(goc, os.path.join(goc, 'reports', 'bao_cao_ngay_hoi.pdf'), bay_gio)
            return dict(tep=p, ten=ten, chu=chu) if p else chu
        cs = 'tat_ca' if ts and ts[0] in ('tatca', 'tất', 'all') else ([int(ts[0])] if ts and ts[0].isdigit() else 'tin_hieu')
        p, chu, ten = BCP.lap(goc, bay_gio, cs, os.path.join(goc, 'reports', 'bao_cao_chien_luoc_hoi.pdf'))
        return dict(tep=p, ten=ten, chu=chu) if p else chu
    if lenh == 'bantin30':                   # M1: xem ngay ban tin 30 phut (chi doc: so voi ban tin da gui gan nhat, khong ghi trang thai)
        from lavita.tin import lavita_ban_tin_30 as B30
        cs = XH._G['watchlist']() if XH._G['watchlist'] else ['BTCUSDT']
        gia, cu = B30.gia_truc_tiep(cs), None
        if not gia:
            tm = B30.gia_trong_may(goc, cs)
            gia, cu = {k: v[:2] for k, v in tm.items()}, max((v[2] for v in tm.values()), default=None)
        th = B30._th(goc, bay_gio)                      # A2: kem tin hieu 36 chien luoc 30 phut qua
        return B30.noi_dung(bay_gio, cs, gia, B30._khoang_ngay(goc), B30._xu_huong(goc), B30.doc(goc).get('coin') or {}, cu,
                            th, B30._ten_cl(goc) if th is not None else None)[0] if gia else 'Chưa lấy được giá (mất mạng và máy chưa có số liệu).'
    if lenh == 'bantin':                     # D4: ban tin gon (chi doc)
        ts = [t.lower() for t in tu[1:]]            # K1: mac dinh ban GON de hieu; "daydu" = ban day du so lieu nhu truoc
        BT = __import__('lavita_ban_tin')
        if any(t in ('daydu', 'đầyđủ', 'day', 'full') for t in ts):
            ham = BT.noi_dung
        elif any(t in ('gon', 'gọn') for t in ts):
            ham = BT.noi_dung_gon
        else:                                       # N2: ban gop co giai thich
            if not any(t in ('chu', 'chữ', 'text') for t in ts):      # A1 (19/12/2026): mac dinh = PDF giong ban tin 07:00; "/bantin chu" = ban chu
                try:
                    from lavita.tin import lavita_ban_tin_pdf as BTP
                    p, chu, ten = BTP.tao_pdf(goc, os.path.join(goc, 'reports', 'ban_tin_hoi.pdf'), bay_gio, tuan=any(t in ('tuan', 'tuần') for t in ts),
                                              coins=XH._G['watchlist']() if XH._G['watchlist'] else None)
                    return dict(tep=p, ten=ten, chu=chu)
                except ImportError:
                    pass                            # khong co matplotlib -> tra ban chu
            from lavita.tin.lavita_ban_tin_gop import noi_dung_gop as ham
        from lavita.tin import lavita_mau as M                                       # B5: ban chu cung theo mau chung
        return M.chuan_hoa(ham(goc, bay_gio, tuan=any(t in ('tuan', 'tuần') for t in ts), coins=XH._G['watchlist']() if XH._G['watchlist'] else None),
                           bay_gio, bay_gio, nhan='đầy đủ' if ham is BT.noi_dung else ('gọn' if ham is BT.noi_dung_gon else ''))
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
        return __import__('lavita_adx').tin(goc, c if c.endswith('USDT') else c + 'USDT', a)        # B2 mau chung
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
        dl = BD.du_lieu(goc, sym)
        anh = BD.ve(goc, sym, dl) if dl else None
        if not anh:
            return 'Chưa có dữ liệu để vẽ biểu đồ %s.' % ma
        from lavita.tin import lavita_mau as M                                       # nhom C: chu thich theo mau chung
        c = ma.lower().replace('usdt', '')
        return dict(anh=anh, chu=M.chu_thich('DỰ BÁO ' + c.upper(), BD.ket_luan(dl), 'đường đen = giá 7 ngày qua; xanh đậm = vùng 70%, xanh nhạt = vùng 90%, nét đứt = giá giữa. '
                                             'Vùng cho biết giá dao động rộng hay hẹp, không cho biết hướng', '/%s · /biendo %s' % (c, c), dl['lap'] or dl['gia'][-1][0]))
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
        return DG.tin_khung(dg, k)                                                    # B1 mau chung
    return DG.tin_coin(dg)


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
    if _mo is None and _tg_tat():
        raise RuntimeError('Telegram đang tắt')
    bien = '----lavita%d' % int(time.time() * 1000)
    phan = b''
    for k, v in (('chat_id', str(chat)), ('caption', chu[:1000])):
        phan += ('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n%s\r\n' % (bien, k, v)).encode('utf-8')
    phan += ('--%s\r\nContent-Disposition: form-data; name="photo"; filename="bieu_do.png"\r\nContent-Type: image/png\r\n\r\n' % bien).encode() + anh + ('\r\n--%s--\r\n' % bien).encode()
    req = urllib.request.Request('https://api.telegram.org/bot%s/sendPhoto' % tk, data=phan, headers={'Content-Type': 'multipart/form-data; boundary=' + bien})
    with (_mo or urllib.request.urlopen)(req, timeout=40) as r:
        return json.loads(r.read().decode('utf-8'))


def gui_tep_tg(tk, chat, du_lieu, ten, chu='', im_lang=False, _mo=None):
    """sendDocument (multipart tu viet, chi thu vien chuan)."""
    if _mo is None and _tg_tat():
        raise RuntimeError('Telegram đang tắt')
    bien = '----lavita%d' % int(time.time() * 1000)
    phan = b''
    for k, v in (('chat_id', str(chat)), ('caption', chu[:1000]), ('disable_notification', 'true' if im_lang else 'false')):
        phan += ('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n%s\r\n' % (bien, k, v)).encode('utf-8')
    phan += ('--%s\r\nContent-Disposition: form-data; name="document"; filename="%s"\r\nContent-Type: application/pdf\r\n\r\n' % (bien, ten)).encode('utf-8') + du_lieu + ('\r\n--%s--\r\n' % bien).encode()
    req = urllib.request.Request('https://api.telegram.org/bot%s/sendDocument' % tk, data=phan, headers={'Content-Type': 'multipart/form-data; boundary=' + bien})
    with (_mo or urllib.request.urlopen)(req, timeout=120) as r:
        return json.loads(r.read().decode('utf-8'))


def _doc_tep(p):
    with open(p, 'rb') as f:
        return f.read()


def xu_ly(cap_nhat, chat_duoc, gui, goc=None, bay_gio=None, gui_anh=None, ban_phim=None, gui_tep=None):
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
        if isinstance(tl, dict) and tl.get('tep'):     # N6: tra loi bang tep PDF
            try:
                if not gui_tep:
                    raise RuntimeError('khong co kenh gui tep')
                gui_tep(tl['tep'], tl.get('ten') or os.path.basename(tl['tep']), tl.get('chu', ''), False)
                tl = ''
            except Exception as e:
                tl = 'Không gửi được tệp PDF (%s). %s' % (type(e).__name__, tl.get('chu', ''))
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
            if not doan:                               # tra loi da gui bang anh / tep
                continue
            if ban_phim and i == len(cac) - 1:         # D5: nut bam di kem phan cuoi cua cau tra loi
                gui(doan, ban_phim(m['text']))
            else:
                gui(doan)
        tra += 1
    return off, tra, bo


# ---------- D5: nut bam thay cho go lenh (ban phim tra loi cua Telegram; bam nut = gui dung dong lenh do) ----------
LENH_CHUNG = ('start', 'trogiup', 'help', 'suckhoe', 'xuhuong', 'canhbao', 'boicanh', 'chienluoc', 'chiso', 'theodoi', 'tinhhuong', 'adx', 'daydinh', 'biendo', 'moc', 'hinh', 'vunggia', 'giaithich', 'bantin', 'bantin30', 'danhmuc', 'bieudo', 'baocao', 'tuvan')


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
    if lenh == 'tuvan':                                # N7: nut tu van cac chien luoc dang co loi the + tin hieu 30 phut
        hang.append(['/tuvan 34', '/tuvan 22', '/tuvan 19', '/tuvan 7'])
    hang += [['/bantin', '/xuhuong', '/canhbao'], ['/danhmuc', '/chiso', '/trogiup']]
    return dict(keyboard=[[dict(text=t) for t in h] for h in hang], resize_keyboard=True, is_persistent=True)


def nhip(goc):
    try:
        with open(os.path.join(goc, 'data', 'bot_telegram.nhip'), 'w') as f:
            f.write(str(os.getpid()))
    except OSError:
        pass


def _tg_tat():
    import lavita_bi_mat
    return lavita_bi_mat.tg_tat()


def vong_lap(goc=None):
    goc = goc or GOC
    import lavita_van_hanh as VH
    if _tg_tat():
        print('Telegram dang tat (data/telegram.json). Khong chay bot.')
        return 0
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
    gui_tep = lambda p, ten, chu, im: gui_tep_tg(tk, chat, _doc_tep(p), ten, chu, im)      # noqa: E731
    tt = _doc_tt(goc)
    print('Bot Telegram dang chay (chi doc). Dong cua so nay de tat.')
    lan_gs = 0
    while True:
        if _tg_tat():
            print(time.strftime('%H:%M'), 'Telegram da tat - bot dung.')
            return 0
        nhip(goc)                                      # nhip song cho lavita_tu_bat.py (biet bot con chay)
        try:
            r = _goi(tk, 'getUpdates', dict(offset=tt.get('offset'), timeout=50, allowed_updates=['message']), 70)
            off, tra, bo = xu_ly(r.get('result') or [], chat, gui, goc, gui_anh=lambda a, c: gui_anh_tg(tk, chat, a, c), ban_phim=phim, gui_tep=gui_tep)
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
                vd, b_ = giam_sat(goc), int(time.time() * 1000)
                cau, tt['da_bao'] = can_bao(vd, tt.get('da_bao'), b_)
                t_ = tin_giam_sat(cau, vd, b_)          # A4: gop 1 tin theo mau chung
                if t_:
                    gui(t_)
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
        try:                                           # N6: PDF chien luoc :00 / :30 (tong quan tin hieu 36 chien luoc + phan tich chien luoc co tin hieu)
            from lavita.tin import lavita_bao_cao_pdf as BCP
            if BCP.moi_ngay(goc, gui_tep) == 'da_gui':     # dau ngay: bao cao ngay hom truoc (thang / thua tung chien luoc)
                print(time.strftime('%H:%M'), 'da gui bao cao PDF ngay hom truoc')
            if BCP.moi_vong(goc, gui_tep) == 'da_gui':
                print(time.strftime('%H:%M'), 'da gui bao cao PDF chien luoc')
        except ImportError:
            pass                                       # bot chay bang _python (khong matplotlib)
        except Exception as e:
            print(time.strftime('%H:%M'), 'bao cao PDF loi:', type(e).__name__)


def kiem_ket_noi():
    """Thu token (getMe) + gui 1 tin thu. Khong in token."""
    if _tg_tat():
        return 'Telegram đang tắt (data/telegram.json).'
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
