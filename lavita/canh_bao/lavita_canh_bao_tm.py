# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - CANH BAO THONG MINH (Q3, 21/11/2026)

Tu dong (khong can dat quy tac), chi cho coin dang theo doi, chi doc du lieu da co (data\btc.sqlite + reports\xu_huong_hien_tai.json):
  ngoai_vung_90   gia dong nen 1 gio moi nhat nam NGOAI vung 90% cua du bao 1 ngay lap ~24 gio truoc (dung thoi diem dich)
  gay_moc         khung 4 gio / 1 ngay / 1 tuan vua dong nen pha dinh / thung day gan nhat (gay cau truc xu huong)
  doi_nhieu_khung >= 3 khung doi xu huong CUNG chieu trong 24 gio
  vung_rong       vung 70% khung 1 ngay rong bat thuong so voi trung vi 30 ngay (bien dong du bao tang)
Chong bao trung (moi su kien 1 khoa, gian cach theo loai), gio yen lang (chi hoan tin thuong; uu tien cao van gui), lich su 300 dong.
Moi canh bao kem 1 cau giai thich + do dung da do neu co. Chua do duoc thi ghi ro "chua do" - khong bia.
Cau hinh + trang thai: data\canh_bao_tm.json. Goi tu lich moi gio: quet(). Tham khao, khong phai khuyen nghi dau tu.
"""
import datetime as _dt
import json, os, sqlite3, statistics, sys, threading, time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # goc repo (file nay nam trong lavita\<nhom>\)
GIO, NGAY = 3600000, 86400000
TEN_KHUNG = {'1h': '1 giờ', '4h': '4 giờ', '8h': '8 giờ', '1d': '1 ngày', '1w': '1 tuần', '1m': '1 tháng'}
TT = {1: 'TĂNG', 0: 'ĐI NGANG', -1: 'GIẢM'}
LOAI = {   # ma: (ten, uu tien, gian cach gio, mo ta)
    'ngoai_vung_90': ('Giá ra ngoài vùng 90%', 'cao', 12, 'Giá hiện nằm ngoài vùng 90% của dự báo 1 ngày lập hôm qua.'),
    'gay_moc': ('Gãy mốc xu hướng', 'cao', 24, 'Khung 4 giờ / 1 ngày / 1 tuần vừa đóng nến phá đỉnh hoặc thủng đáy gần nhất.'),
    'doi_nhieu_khung': ('Nhiều khung đổi xu hướng', 'thuong', 24, 'Từ 3 khung trở lên đổi xu hướng cùng chiều trong 24 giờ.'),
    'vung_rong': ('Biến động dự báo tăng bất thường', 'thuong', 24, 'Vùng 70% khung 1 ngày rộng hơn hẳn mức thường gặp 30 ngày qua.'),
    'rui_ro_danh_muc': ('Rủi ro danh mục vượt ngưỡng', 'cao', 24, 'Rủi ro 1 ngày (mức 90%) của cả danh mục vượt ngưỡng % anh đặt. Cần nhập danh mục ở trang Ra quyết định.'),
    'chien_luoc_vao': ('Quy tắc ĐẠT kiểm thử thỏa điều kiện vào', 'thuong', 24, 'Coin có quy tắc ĐẠT ở trang Chiến lược vừa thỏa điều kiện vào. Phần mềm không đặt lệnh; tín hiệu được ghi sổ và tự chấm.'),
    'tinh_huong': ('RSI cực đoan trên nến 1 giờ', 'thuong', 24, 'RSI(14) nến 1 giờ của một coin trong danh sách top vừa xuống dưới 20 hoặc lên trên 80 (hai tình huống qua được kiểm chứng 2024–2026). Phần mềm không đặt lệnh; tham khảo, không phải khuyến nghị đầu tư.'),
    'btc_day': ('BTC chạm đáy các khung', 'thuong', 3, 'Nến 1 giờ của BTC vừa có giá thấp hơn mọi mức thấp nhất của 7 ngày / 30 ngày / 90 ngày / 1 năm trước đó. Giá thấp nhất tính đến giờ chưa chắc là đáy thật; tin kèm số liệu quá khứ. Xem nhanh: /daydinh.'),
    'btc_dinh': ('BTC chạm đỉnh các khung', 'thuong', 3, 'Nến 1 giờ của BTC vừa có giá cao hơn mọi mức cao nhất của 7 ngày / 30 ngày / 90 ngày / 1 năm trước đó. Giá cao nhất tính đến giờ chưa chắc là đỉnh thật; tin kèm số liệu quá khứ. Xem nhanh: /daydinh.'),
}
LOAI['rsi_btc'] = ('RSI nến ngày của BTC vượt mốc', 'thuong', 20, 'Nến ngày của BTC (đóng 07:00) vừa có RSI xuống dưới 30 / dưới 20, trở lại trên 30, lên trên 70, '
                   'hoặc tăng / giảm từ 10% trong một ngày. Mỗi ngày tối đa 1 tin, kèm tiền lệ trong lịch sử. Chỉ là thông tin – phần mềm không đặt lệnh.')
KHUNG_GAY = ('4h', '1d', '1w')
MAC_DINH = dict(bat=True, telegram=True, loai={k: True for k in LOAI}, yen_lang=dict(bat=True, tu=22, den=7), he_so_vung_rong=1.5, nguong_danh_muc=10)
GHI_CHU = 'Số liệu tham khảo, không phải khuyến nghị đầu tư.'      # mau chung 19/12/2026 (= lavita.tin.lavita_mau.MIEN_TRU)
GOP_TOI_DA = 6                      # A3: so canh bao toi da trong 1 tin gop (gioi han 4096 ky tu cua Telegram)
_KHOA = threading.Lock()


def _file(goc=None):
    return os.path.join(goc or GOC, 'data', 'canh_bao_tm.json')


def doc(goc=None):
    try:
        with open(_file(goc), encoding='utf-8') as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {}
    ch = dict(MAC_DINH, **(d.get('cau_hinh') or {}))
    ch['loai'] = dict(MAC_DINH['loai'], **(ch.get('loai') or {}))
    ch['yen_lang'] = dict(MAC_DINH['yen_lang'], **(ch.get('yen_lang') or {}))
    return dict(cau_hinh=ch, da_bao=d.get('da_bao') or {}, doi=d.get('doi') or {}, cho=d.get('cho') or [], nhat_ky=d.get('nhat_ky') or [])


def _ghi(d, goc=None):
    p = _file(goc)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tam = p + '.tam'
    with open(tam, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tam, p)


def luu_cau_hinh(q, goc=None):
    """Chi nhan cac khoa da biet, ep kieu; tra cau hinh moi."""
    with _KHOA:
        d = doc(goc)
        ch = d['cau_hinh']
        for k in ('bat', 'telegram'):
            if k in q:
                ch[k] = bool(q[k])
        for k, v in (q.get('loai') or {}).items():
            if k in LOAI:
                ch['loai'][k] = bool(v)
        yl = q.get('yen_lang') or {}
        if 'bat' in yl:
            ch['yen_lang']['bat'] = bool(yl['bat'])
        for k in ('tu', 'den'):
            if k in yl:
                g = int(yl[k])
                if not 0 <= g <= 23:
                    raise ValueError('Giờ yên lặng phải từ 0 đến 23')
                ch['yen_lang'][k] = g
        if 'nguong_danh_muc' in q:
            n = float(q['nguong_danh_muc'])
            if not 1 <= n <= 90:
                raise ValueError('Ngưỡng rủi ro danh mục phải từ 1 đến 90 (%)')
            ch['nguong_danh_muc'] = n
        _ghi(d, goc)
        return ch


# ---------- dinh dang ----------
def gia(v):
    if v is None:
        return '–'
    a = abs(v)
    so = 0 if a >= 10000 else 1 if a >= 1000 else 2 if a >= 10 else 4 if a >= 0.1 else 6 if a >= 0.001 else 8
    return '{:,.{}f}'.format(v, so).replace(',', '§').replace('.', ',').replace('§', '.')


def pt(v, dau=True, so=1):
    return '–' if v is None else (('{:+.%df}' if dau else '{:.%df}') % so).format(v * 100).replace('.', ',') + '%'


def _ten(sym):
    return sym[:-4] if sym.endswith('USDT') else sym


def trong_yen_lang(yl, bay_gio):
    if not yl.get('bat'):
        return False
    h, tu, den = _dt.datetime.fromtimestamp(bay_gio / 1000).hour, yl['tu'], yl['den']
    return (tu <= h < den) if tu < den else (h >= tu or h < den) if tu != den else False


# ---------- cac phep kiem (ham thuan) ----------
def kiem_ngoai_vung(sym, gia_nay, luc_nen, du_bao_cu, do_dung=None):
    """du_bao_cu: du bao 1d co target_ts ~ gio dong nen moi nhat (q05, q95, price_now, created_ts)."""
    if gia_nay is None or not du_bao_cu:
        return None
    lo, hi = du_bao_cu['q05'], du_bao_cu['q95']
    if lo <= gia_nay <= hi:
        return None
    phia = 'TRÊN' if gia_nay > hi else 'DƯỚI'
    dd = ('Theo kiểm định lùi, vùng 90%% của ô này trúng %s (%d lần) – tức việc ra ngoài như thế này xảy ra khoảng %s số lần.'
          % (pt(do_dung['hit90'], False, 0), do_dung['n'], pt(1 - do_dung['hit90'], False, 0))) if do_dung and do_dung.get('n') else \
        'Độ đúng của vùng 90% ô này: chưa đo.'
    return dict(loai='ngoai_vung_90', coin=sym, khoa='%s|%d' % (sym, du_bao_cu.get('created_ts') or 0),
                tieu_de='%s ra %s vùng 90%% của dự báo 1 ngày' % (_ten(sym), phia),
                noi_dung='Giá đóng nến 1 giờ %s; dự báo lập 24 giờ trước (lúc giá %s) cho vùng 90%% là %s – %s. Biến động 24 giờ: %s. %s Cảnh báo này nói về ĐỘ LỚN biến động, không nói giá sẽ đi tiếp hay quay lại.'
                % (gia(gia_nay), gia(du_bao_cu.get('price_now')), gia(lo), gia(hi),
                   pt(gia_nay / du_bao_cu['price_now'] - 1) if du_bao_cu.get('price_now') else '–', dd),
                gon=dict(td='%s đi %s mạnh hơn dự báo' % (_ten(sym), 'LÊN' if gia_nay > hi else 'XUỐNG'),
                         chuyen='giá hiện %s%s. Hôm qua phần mềm dự báo giá hôm nay gần như chắc nằm trong khoảng %s – %s; giá đã ra %s khoảng đó.' % (
                             gia(gia_nay), (', %s trong 24 giờ' % _doi(gia_nay / du_bao_cu['price_now'] - 1)) if du_bao_cu.get('price_now') else '', gia(lo), gia(hi),
                             'phía trên' if gia_nay > hi else 'phía dưới'),
                         qua_khu=('việc giá ra ngoài khoảng dự báo như vậy xảy ra ở khoảng %s số ngày.' % pt(1 - do_dung['hit90'], False, 0)) if do_dung and do_dung.get('n') else '',
                         nghia='giá vừa biến động mạnh hơn thường lệ. Tin này không báo giá sẽ đi tiếp hay quay lại.'))


def kiem_gay_moc(sym, khung_ht):
    """khung_ht: {khung: dict(state, break, time, close, swing_hi, swing_lo)} cua 1 coin."""
    out = []
    for k in KHUNG_GAY:
        h = (khung_ht or {}).get(k) or {}
        b = h.get('break')
        if b not in (1, -1):
            continue
        out.append(dict(loai='gay_moc', coin=sym, khoa='%s|%s|%s|%d' % (sym, k, h.get('time'), b),
                        tieu_de='%s khung %s: %s' % (_ten(sym), TEN_KHUNG[k], 'phá đỉnh gần nhất' if b == 1 else 'thủng đáy gần nhất'),
                        noi_dung='Nến %s vừa đóng ở %s, %s. Xu hướng khung này hiện: %s. Đây là thay đổi cấu trúc đỉnh – đáy (mô tả hiện trạng); '
                                 'giá trị dự báo của tín hiệu này: xem dòng "Kiểm chứng" của khung ở trang Xu hướng.'
                        % (TEN_KHUNG[k], gia(h.get('close')), 'trên đỉnh gần nhất (phá cấu trúc giảm)' if b == 1 else 'dưới đáy gần nhất (gãy cấu trúc tăng)',
                           TT.get(h.get('state'), '–')),
                        gon=dict(td='%s vừa %s (khung %s)' % (_ten(sym), 'vượt đỉnh gần nhất' if b == 1 else 'thủng đáy gần nhất', TEN_KHUNG[k]),
                                 chuyen='nến %s vừa đóng ở %s, %s. Xu hướng khung này đang: %s.' % (
                                     TEN_KHUNG[k], gia(h.get('close')), 'cao hơn đỉnh gần nhất' if b == 1 else 'thấp hơn đáy gần nhất', str(TT.get(h.get('state'), '–')).lower()),
                                 qua_khu='', nghia='tin này báo việc vừa xảy ra, không báo giá sẽ đi tiếp hay quay lại.')))
    return out


def cap_nhat_doi(sym, khung_ht, doi_cu, bay_gio):
    """Theo doi thoi diem doi trang thai tung khung. doi_cu = {khung: [state, tu_ms, chieu]} -> (doi_moi, su_kien | None)."""
    moi = {}
    for k, h in (khung_ht or {}).items():
        st = h.get('state')
        if st is None:
            continue
        cu = (doi_cu or {}).get(k)
        if not cu:
            moi[k] = [st, None, 0]                     # lan dau thay: khong coi la "vua doi"
        elif cu[0] != st:
            moi[k] = [st, bay_gio, 1 if st > cu[0] else -1]
        else:
            moi[k] = cu
    for chieu in (1, -1):
        ds = sorted(k for k, v in moi.items() if v[1] and v[2] == chieu and bay_gio - v[1] <= NGAY)
        vua = [k for k in ds if moi[k][1] == bay_gio]
        if len(ds) >= 3 and vua:
            ten = ', '.join(TEN_KHUNG.get(k, k) for k in sorted(ds, key=list(TEN_KHUNG).index))
            return moi, dict(loai='doi_nhieu_khung', coin=sym, khoa='%s|%d|%s' % (sym, chieu, '+'.join(ds)),
                             tieu_de='%s: %d khung đổi xu hướng theo chiều %s' % (_ten(sym), len(ds), 'LÊN' if chieu == 1 else 'XUỐNG'),
                             noi_dung='Trong 24 giờ qua các khung %s cùng đổi trạng thái theo chiều %s (hiện: %s). Xu hướng là mô tả hiện trạng; '
                                      'chỉ khung nào ghi "đã kiểm chứng" ở trang Xu hướng mới có giá trị dự báo hướng.'
                             % (ten, 'lên' if chieu == 1 else 'xuống', ', '.join('%s %s' % (TEN_KHUNG.get(k, k), TT[moi[k][0]]) for k in ds)),
                             gon=dict(td='%s: %d khung thời gian cùng đổi theo hướng %s' % (_ten(sym), len(ds), 'LÊN' if chieu == 1 else 'XUỐNG'),
                                      chuyen='trong 24 giờ qua, xu hướng ở các khung %s cùng đổi theo hướng %s (hiện: %s).' % (
                                          ten, 'lên' if chieu == 1 else 'xuống', ', '.join('%s %s' % (TEN_KHUNG.get(k, k), str(TT[moi[k][0]]).lower()) for k in ds)),
                                      qua_khu='', nghia='nhiều khung cùng đổi cho thấy giá vừa đổi nhịp rõ. Đây là mô tả việc đã xảy ra, không phải dự báo.'))
    return moi, None


def kiem_vung_rong(sym, rong_nay, rong_30_ngay, he_so=1.5, lap=None):
    """rong = nua do rong vung 70% / gia. rong_30_ngay: danh sach cac lan du bao 1d truoc do."""
    if not rong_nay or len(rong_30_ngay or []) < 48:
        return None
    tv = statistics.median(rong_30_ngay)
    if not tv or rong_nay < he_so * tv:
        return None
    return dict(loai='vung_rong', coin=sym, khoa='%s|%s' % (sym, _dt.datetime.fromtimestamp((lap or 0) / 1000).strftime('%Y%m%d')),
                tieu_de='%s: vùng dự báo 1 ngày rộng bất thường' % _ten(sym),
                noi_dung='Vùng 70%% khung 1 ngày hiện ±%s, gấp %s lần mức giữa 30 ngày qua (±%s; %d lần dự báo). Mô hình đang ước tính biến động sắp tới lớn hơn thường lệ; '
                         'không nói gì về chiều tăng hay giảm.' % (pt(rong_nay, False), ('%.1f' % (rong_nay / tv)).replace('.', ','), pt(tv, False), len(rong_30_ngay)),
                gon=dict(td='%s: ngày tới có thể biến động MẠNH hơn thường lệ' % _ten(sym),
                         chuyen='phần mềm dự báo trong 1 ngày tới giá dao động khoảng ±%s, gấp %s lần mức thường của 30 ngày qua (±%s).' % (
                             pt(rong_nay, False), ('%.1f' % (rong_nay / tv)).replace('.', ','), pt(tv, False)),
                         qua_khu='', nghia='giá có thể đi xa hơn mọi ngày, theo cả hai chiều. Tin này không nói tăng hay giảm.'))


# ---------- gom du lieu that ----------
def _du_lieu_coin(c, sym):
    r = c.execute("SELECT open_time, close FROM klines WHERE symbol=? AND interval='1h' ORDER BY open_time DESC LIMIT 1", (sym,)).fetchone()
    if not r:
        return None
    dong_nen = r[0] + GIO
    cu = c.execute("SELECT created_ts, price_now, q05, q95 FROM forecasts WHERE symbol=? AND horizon='1d' AND target_ts BETWEEN ? AND ? "
                   'ORDER BY ABS(target_ts-?) LIMIT 1', (sym, dong_nen - GIO, dong_nen + GIO, dong_nen)).fetchone()
    moi = c.execute("SELECT created_ts, price_now, q15, q85 FROM forecasts WHERE symbol=? AND horizon='1d' ORDER BY created_ts DESC LIMIT 1", (sym,)).fetchone()
    ls = []
    if moi:
        ls = [(x[1] - x[0]) / 2 / x[2] for x in c.execute(
            "SELECT q15, q85, price_now FROM forecasts WHERE symbol=? AND horizon='1d' AND created_ts BETWEEN ? AND ? AND price_now>0",
            (sym, moi[0] - 30 * NGAY, moi[0] - 1))]
    return dict(gia=r[1], luc_nen=dong_nen,
                du_bao_cu=dict(zip(('created_ts', 'price_now', 'q05', 'q95'), cu)) if cu else None,
                rong_nay=((moi[3] - moi[2]) / 2 / moi[1]) if moi and moi[1] else None, lap=moi[0] if moi else None, rong_ls=ls)


def _json(goc, ten):
    try:
        with open(os.path.join(goc, 'reports', ten), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _watchlist(goc):
    try:
        sys.path.insert(0, os.path.join(goc, 'giao_dien'))
        import trang_coin
        return list(trang_coin._watchlist())
    except Exception:
        return ['BTCUSDT']


def tim_su_kien(goc=None, bay_gio=None, coins=None, doi_cu=None, he_so=1.5, nguong=10):
    """-> (ds su kien, doi_moi). Chi doc."""
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    coins = _watchlist(goc) if coins is None else coins                      # [] = khong xet coin nao (khong lay watchlist that)
    ht = (_json(goc, 'xu_huong_hien_tai.json') or {}).get('coin') or {}
    kd = (_json(goc, 'kiem_dinh_lui.json') or {}).get('ket_qua') or {}
    p = os.path.join(goc, 'data', 'btc.sqlite')
    ra, doi_moi = [], dict(doi_cu or {})
    c = sqlite3.connect('file:%s?mode=ro' % p.replace('\\', '/'), uri=True, timeout=30) if os.path.isfile(p) else None
    try:
        for s in coins:
            dl = _du_lieu_coin(c, s) if c else None
            if dl:
                ch = ((kd.get(s) or {}).get('1d') or {}).get('chon') or None
                ra.append(kiem_ngoai_vung(s, dl['gia'], dl['luc_nen'], dl['du_bao_cu'], ch))
                ra.append(kiem_vung_rong(s, dl['rong_nay'], dl['rong_ls'], he_so, dl['lap']))
            if s in ht:
                ra += kiem_gay_moc(s, ht[s])
                doi_moi[s], sk = cap_nhat_doi(s, ht[s], (doi_cu or {}).get(s), bay_gio)
                ra.append(sk)
    finally:
        if c:
            c.close()
    try:                                                  # R2: rui ro danh muc (danh muc anh nhap o trang Ra quyet dinh)
        import lavita_cong_cu as CC
        ra.append(kiem_danh_muc(CC.danh_muc_tom_tat(goc), nguong, bay_gio))
    except Exception:
        pass
    try:                                                  # D1: quy tac DAT vua thoa dieu kien vao (so theo doi tin hieu)
        ra += __import__('lavita_theo_doi').su_kien_dat(goc, bay_gio)
    except Exception:
        pass
    try:                                                  # D7: RSI cuc doan tren nen 1 gio (so theo doi)
        ra += __import__('lavita_theo_doi').su_kien_tinh_huong(goc, bay_gio)
    except Exception:
        pass
    try:                                                  # D9: BTC cham day / dinh cac khung
        ra += __import__('lavita_btc_day_dinh').su_kien(goc, bay_gio)
    except Exception:
        pass
    try:                                                  # H7: RSI nen ngay cua BTC vuot moc
        ra += __import__('lavita_rsi_btc').su_kien(goc, bay_gio)
    except Exception:
        pass
    kc = (_json(goc, 'canh_bao_kiem_chung.json') or {}).get('coin') or {}
    return [them_kiem_chung(x, kc) for x in ra if x], doi_moi


def them_kiem_chung(sk, kc):
    """Gan cau 'trong qua khu, sau canh bao loai nay gia di the nao' (lavita_canh_bao_kc.py). Chua do -> ghi ro."""
    loai = {'ngoai_vung_90': 'ngoai_vung_duoi' if 'DƯỚI' in sk.get('tieu_de', '') else 'ngoai_vung_tren', 'vung_rong': 'vung_rong'}.get(sk['loai'])
    p = str(sk.get('khoa') or '').split('|')             # D2: gay moc 'sym|khung|time|±1' ; doi nhieu khung 'sym|±1|khung+khung'
    if sk['loai'] == 'gay_moc' and len(p) == 4 and p[3] in ('1', '-1'):
        loai = 'gay_moc_%s_%s' % (p[1], 'len' if p[3] == '1' else 'xuong')
    elif sk['loai'] == 'doi_nhieu_khung' and len(p) == 3 and p[1] in ('1', '-1'):
        loai = 'doi_nhieu_' + ('len' if p[1] == '1' else 'xuong')
    if not loai:
        return sk
    x = ((kc.get(sk['coin']) or {}).get('loai') or {}).get(loai)
    sk['kiem_chung'] = dict(n=x['n'], ket_luan=x['ket_luan'], khac_nen=x['khac_nen']) if x else None
    sk['noi_dung'] += (' Kiểm chứng quá khứ (%d lần tương tự): %s.' % (x['n'], x['ket_luan'])) if x and x.get('n') else ' Kiểm chứng quá khứ của loại cảnh báo này: chưa đo.'
    if sk.get('gon') is not None:                        # K2: cau "truoc day" cho ban tin de hieu
        if x and x.get('n') and x.get('khac_nen'):
            kl = x['ket_luan']
            if 'KHÁC bình thường rõ' in kl:                   # "... – KHÁC bình thường rõ: 24 giờ nghiêng giảm" -> chi giu phan ket luan
                them = '%d lần giống vậy, sau đó giá có khác lúc thường: %s.' % (x['n'], kl.split('KHÁC bình thường rõ', 1)[1].strip(' :,').replace('nghiêng', 'hay') or 'xem /canhbao')
            else:                                             # "24 giờ sau, giá dao động trung bình ±a, gấp b lần bình thường (±c) – ..."
                them = '%d lần giống vậy: %s.' % (x['n'], kl.split(' – ', 1)[0])
        elif x and x.get('n') and 'chưa đủ' not in x['ket_luan']:
            them = '%d lần giống vậy, sau đó giá lên hay xuống cũng như mọi lúc khác.' % x['n']
        else:
            them = 'chưa đủ số lần giống vậy để nói gì.'
        sk['gon']['qua_khu'] = (sk['gon'].get('qua_khu') + ' ' if sk['gon'].get('qua_khu') else '') + them
    return sk


def kiem_danh_muc(tt, nguong_pct=10, bay_gio=None):
    """tt: lavita_cong_cu.danh_muc_tom_tat. Bao khi rui ro 1 ngay (muc 90%) cua ca danh muc vuot nguong % gia tri."""
    if not tt or not tt.get('co') or tt.get('rui_ro_1d_pct') is None or -tt['rui_ro_1d_pct'] * 100 < nguong_pct:
        return None
    ngay = _dt.datetime.fromtimestamp((bay_gio or time.time() * 1000) / 1000).strftime('%Y%m%d')
    nang = sorted((d for d in tt['dong'] if d['mat_1d'] is not None), key=lambda d: d['mat_1d'])[:3]
    return dict(loai='rui_ro_danh_muc', coin='DANH_MUC', khoa=ngay,
                tieu_de='Danh mục: rủi ro 1 ngày vượt %g%%' % nguong_pct,
                noi_dung='Nếu mọi coin cùng rơi về mép dưới vùng 90%% của 1 ngày, danh mục (%s USDT) mất khoảng %s USDT (%s) – vượt ngưỡng %g%% anh đặt. '
                         'Nặng nhất: %s. Mỗi coin riêng lẻ chỉ xấu hơn mép đó khoảng 1/20 lần; đây là ước tính thống kê, không phải mức chặn lỗ.'
                % (gia(tt['tong']), gia(-tt['rui_ro_1d']), pt(tt['rui_ro_1d_pct']), nguong_pct,
                   ', '.join('%s %s' % (_ten(d['coin']), gia(d['mat_1d'])) for d in nang)),
                gon=dict(td='Danh mục của anh: mức rủi ro 1 ngày vượt %g%%' % nguong_pct,
                         chuyen='nếu các coin cùng rơi mạnh trong 1 ngày (trường hợp xấu, khoảng 1 trong 20 ngày), danh mục %s USDT có thể mất khoảng %s USDT (%s). Nặng nhất: %s.' % (
                             gia(tt['tong']), gia(-tt['rui_ro_1d']), pt(tt['rui_ro_1d_pct']), ', '.join('%s %s' % (_ten(d['coin']), gia(d['mat_1d'])) for d in nang)),
                         qua_khu='', nghia='mức này vượt ngưỡng %g%% anh đã đặt. Đây là ước tính thống kê, không phải mức chặn lỗ.' % nguong_pct))


def _doi(v):
    """+0,053 -> 'tăng 5,3%'"""
    return '%s %s%%' % ('tăng' if v >= 0 else 'giảm', ('%.1f' % (abs(v) * 100)).replace('.', ','))


def _hoa(s):
    return s[:1].upper() + s[1:] if s else s


def _gio(ms, kieu='%H:%M %d/%m'):
    return time.strftime(kieu, time.localtime((ms or time.time() * 1000) / 1000))


def tin_nhan(sk, day_du=False):
    """Tin gui Telegram theo MAU CHUNG (A3, 19/12/2026): tieu de IN HOA + gio · KET LUAN (= cau "nghia la") · 1) CHUYEN GI · 2) TRUOC DAY ·
    "So lieu hh:mm · mien tru". Su kien khong co 'gon' (hoac day_du=True) -> KET LUAN = tieu de, 1) CHI TIET = ban chi tiet (luu trong nhat ky)."""
    ten, uu, _, _ = LOAI[sk['loai']]
    icon = '🔴' if uu == 'cao' else '🟡'
    luc = sk.get('luc')
    g = sk.get('gon')
    if day_du or not g or not g.get('td') or not g.get('chuyen'):
        ra = ['%s CẢNH BÁO: %s – %s' % (icon, sk['tieu_de'].upper(), _gio(luc)), 'KẾT LUẬN: ' + _hoa(sk['tieu_de']).rstrip('.') + '.',
              '', '1) CHI TIẾT', '   ' + sk['noi_dung']]
    else:
        ra = ['%s CẢNH BÁO: %s – %s' % (icon, g['td'].upper(), _gio(luc)), 'KẾT LUẬN: ' + _hoa(g.get('nghia') or g['chuyen'])]
        ra += ['', '1) CHUYỆN GÌ', '   ' + _hoa(g['chuyen'])]
        if g.get('qua_khu'):
            ra += ['', '2) TRƯỚC ĐÂY', '   ' + _hoa(g['qua_khu'])]
    return '\n'.join(ra + ['', 'Số liệu %s · %s' % (_gio(luc, '%H:%M'), GHI_CHU)])


def tin_gop(sks, tien_to=''):
    """A3: nhieu canh bao cung 1 luot quet -> 1 tin (do truoc, vang sau). 1 canh bao -> mau don. -> str."""
    if len(sks) == 1:
        return tien_to + tin_nhan(sks[0])
    sks = sorted(sks, key=lambda x: LOAI[x['loai']][1] != 'cao')
    cao = any(LOAI[x['loai']][1] == 'cao' for x in sks)
    luc = max((x.get('luc') or 0) for x in sks) or None
    td = [((x.get('gon') or {}).get('td') or x['tieu_de']) for x in sks]
    nhom = {}                                       # gom cung loai: "BTC, SOL vua vuot dinh gan nhat (khung 4 gio)"
    for t in td:
        coin, _, con = t.partition(' ')
        nhom.setdefault(con, []).append(coin)
    kl = '; '.join(('%s %s' % (', '.join(c), con)) if con else ', '.join(c) for con, c in nhom.items())
    ra = ['%s%s %d CẢNH BÁO – %s' % (tien_to, '🔴' if cao else '🟡', len(sks), _gio(luc)), 'KẾT LUẬN: ' + kl.rstrip('.') + '.']
    for i, (x, t) in enumerate(zip(sks, td), 1):
        g = x.get('gon') or {}
        ra += ['', '%d) %s %s' % (i, '🔴' if LOAI[x['loai']][1] == 'cao' else '🟡', t.upper())]
        if g.get('chuyen'):
            ra.append('   Chuyện gì: ' + _hoa(g['chuyen']))
            if g.get('qua_khu'):
                ra.append('   Trước đây: ' + _hoa(g['qua_khu']))
            if g.get('nghia'):
                ra.append('   Nghĩa là: ' + _hoa(g['nghia']))
        else:
            ra.append('   ' + x['noi_dung'])
    return '\n'.join(ra + ['', 'Số liệu %s · %s' % (_gio(luc, '%H:%M'), GHI_CHU)])


def tin_lich_su(nk):
    """B5 (19/12/2026) /canhbao: cac canh bao gan nhat (moi nhat truoc) theo mau chung."""
    nk = list(reversed(nk))
    luc = max((x.get('luc') or 0) for x in nk) or None
    td = [((x.get('gon') or {}).get('td') or x['tieu_de']) for x in nk]
    ra = ['CẢNH BÁO GẦN NHẤT – %s' % _gio(luc),
          'KẾT LUẬN: %d cảnh báo gần nhất (%s – %s): %s.' % (len(nk), _gio(nk[-1].get('luc'), '%H:%M %d/%m'), _gio(luc, '%H:%M %d/%m'),
                                                             '; '.join(t.rstrip('.') for t in td))]
    for i, (x, t) in enumerate(zip(nk, td), 1):
        g = x.get('gon') or {}
        cao = LOAI.get(x.get('loai'), ('', ''))[1] == 'cao'
        ra += ['', '%d) %s %s – %s' % (i, '🔴' if cao else '🟡', _gio(x.get('luc'), '%H:%M %d/%m'), t.upper())]
        if g.get('chuyen'):
            ra.append('   Chuyện gì: ' + _hoa(g['chuyen']))
            if g.get('qua_khu'):
                ra.append('   Trước đây: ' + _hoa(g['qua_khu']))
            if g.get('nghia'):
                ra.append('   Nghĩa là: ' + _hoa(g['nghia']))
        else:
            ra.append('   ' + x['noi_dung'])
    return '\n'.join(ra + ['', 'Số liệu %s · %s' % (_gio(luc, '%H:%M'), GHI_CHU)])


def _gui_gop(gui, sks, tien_to=''):
    """Gui theo nhom GOP_TOI_DA canh bao / tin. -> list bool (moi canh bao)."""
    kq = []
    for i in range(0, len(sks), GOP_TOI_DA):
        nhom = sks[i:i + GOP_TOI_DA]
        ok = bool(gui(tin_gop(nhom, tien_to)))
        kq += [ok] * len(nhom)
    return kq


def quet(goc=None, bay_gio=None, gui=None, coins=None):
    """Goi tu lich moi gio. Tra ds su kien da ghi nhan lan nay (moi cai co them da_gui / ly_do)."""
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    with _KHOA:
        d = doc(goc)
        ch = d['cau_hinh']
        if not ch['bat']:
            return []
        sks, d['doi'] = tim_su_kien(goc, bay_gio, coins, d['doi'], ch.get('he_so_vung_rong', 1.5), ch.get('nguong_danh_muc', 10))
        if gui is None and ch['telegram']:
            import lavita_van_hanh as VH
            gui = lambda t: VH.gui_telegram(VH._html(t))                      # noqa: E731
        yen = trong_yen_lang(ch['yen_lang'], bay_gio)
        ra, cho_moi, gui_ngay = [], [], []
        if yen:                                                                # tin thuong bi hoan trong gio yen lang
            cho_moi += d['cho']
        elif d['cho'] and ch['telegram'] and gui:
            _gui_gop(gui, d['cho'], '(hoãn từ giờ yên lặng) ')
        for sk in sks:
            if not ch['loai'].get(sk['loai'], True):
                continue
            ten, uu, gian, _ = LOAI[sk['loai']]
            k = sk['loai'] + '|' + sk['khoa']
            cung = sk['loai'] + '|' + sk['coin']                               # chong don dap: cung loai + cung coin trong khoang gian cach
            if k in d['da_bao'] or bay_gio - d['da_bao'].get(cung, 0) < gian * GIO:
                continue
            d['da_bao'][k] = d['da_bao'][cung] = bay_gio
            sk.update(luc=bay_gio, uu_tien=uu, ten_loai=ten, da_gui=False, ly_do='')
            if not (ch['telegram'] and gui):
                sk['ly_do'] = 'Telegram tắt / chưa lưu token'
            elif yen and uu != 'cao':
                sk['ly_do'] = 'giờ yên lặng – gửi sau'
                cho_moi.append(dict(sk))
            else:
                gui_ngay.append(sk)                                            # A3: gop ca luot thanh 1 tin, gui sau vong lap
            d['nhat_ky'].append(sk)
            ra.append(sk)
        if gui_ngay:
            for sk, ok in zip(gui_ngay, _gui_gop(gui, gui_ngay)):
                sk['da_gui'] = ok
                sk['ly_do'] = '' if ok else 'gửi Telegram không được'
        d['cho'] = cho_moi[-20:]
        d['nhat_ky'] = d['nhat_ky'][-300:]
        moc = bay_gio - 30 * NGAY
        d['da_bao'] = {k: v for k, v in d['da_bao'].items() if v >= moc}
        _ghi(d, goc)
    return ra


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if '--xem' in sys.argv:                       # chi xem, khong ghi, khong gui
        for x in tim_su_kien()[0]:
            print(tin_nhan(x), '\n')
    else:
        for x in quet():
            print(x['tieu_de'], '| gửi:', x['da_gui'], x['ly_do'])
