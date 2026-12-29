# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG NGHIEN CUU CHUYEN SAU 18 MAU HINH NEN GIAM (chi thu vien chuan)

Noi dung:
  1. Thu vien 18 mau hinh nen giam (1 nen, 2 nen, 3 nen, 5 nen) kem hinh ve SVG minh hoa,
     quy tac toan hoc theo ATR, tam ly cung cau, diem vao Short / cat lo (SL) / xac nhan & phu dinh.
  2. So lieu kiem thu lich su chieu Short tren BTCUSDT that (doc reports/nghien_cuu/mau_hinh_nen.json
     cho toan lich su 5m/15m/1h, tu do 4h/1d toan lich su va tach rieng 2025 / 2026 / Gop 25-26
     cho 15m/1h/4h/1d tu data/btc.sqlite & data/nen_ngan.sqlite che do chi doc mode=ro, co cache mtime).
  3. Bo quet truc tiep (Live Scanner) cac mau hinh nen giam vua xuat hien tu Binance Spot,
     gan truc tiep so lieu 2025 / 2026 / Gop 25-26, PF va diem vao/SL vao tung mau.
  4. Bang xep hang so sanh va 5 nguyen tac thuc chien chieu Short.
"""
import datetime, json, os, re, sqlite3, threading, time, urllib.error, urllib.request

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
ICON = SVG % '<path d="M5 4v10"/><rect x="3" y="6" width="4" height="5" rx="1"/><path d="M12 6v11"/><rect x="10" y="8" width="4" height="6" rx="1"/><path d="M19 9v10"/><rect x="17" y="11" width="4" height="5" rx="1"/><path d="M3 21h18"/>'

KHUNG_QUET = ('15m', '1h', '4h', '1d')
COINS_MAC_DINH = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'ZECUSDT', 'XRPUSDT', 'LINKUSDT', 'DOGEUSDT', 'AVAXUSDT', 'AAVEUSDT', 'NEARUSDT']

# Thong tin chuyen sau cho 18 mau hinh nen giam (khop ma trong giao_dien/mau_hinh_nen.py)
CHI_TIET_GIAM = {
    'doji_bia_mo': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Thân ≤ 10% biên độ, râu trên ≥ 60% biên độ, râu dưới ≤ 10%, biên độ ≥ 0,3 ATR; sau nhịp tăng 5 nến ≥ 1 ATR.',
        diem_vao='Chờ nến sau đóng đỏ dưới đáy thân Doji bia mộ (xác nhận phe bán kiểm soát).',
        cat_lo='Đặt SL ngay trên đỉnh râu trên (cộng đệm 0,2–0,3 ATR).',
        luu_y='Rất sắc nét khi xuất hiện sát kháng cự 24 nến hoặc vùng quá mua (RSI > 70) kèm khối lượng lớn.',
    ),
    'nguoi_treo_co': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Sau nhịp tăng ≥ 1 ATR, râu dưới dài ≥ 2× thân, râu trên ≤ 25% biên độ, biên độ ≥ 0,3 ATR.',
        diem_vao='BẮT BUỘC chờ nến sau đóng đỏ dưới giá đóng nến Người treo cổ mới xem xét Short.',
        cat_lo='SL trên đỉnh cao nhất của nến Người treo cổ.',
        luu_y='Dễ gây bẫy nếu vào sớm trong uptrend mạnh vì râu dưới cũng có thể là lực mua đỡ tiếp.',
    ),
    'sao_bang': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Sau nhịp tăng ≥ 1 ATR, râu trên dài ≥ 2× thân, râu dưới ≤ 25% biên độ, biên độ ≥ 0,3 ATR.',
        diem_vao='Short khi nến sau đóng thấp hơn giá đóng Sao băng hoặc đặt limit retest 30–50% râu trên.',
        cat_lo='SL ngay trên đỉnh râu trên của nến Sao băng.',
        luu_y='Mẫu đảo chiều đỉnh kinh điển; cực hiệu quả khi quét thanh khoản vượt nhẹ kháng cự rồi rút râu xả mạnh.',
    ),
    'marubozu_giam': dict(
        loai='tiep_dien',
        ten_loai='Động lượng / Phá vỡ',
        quy_tac='Nến đỏ thân ≥ 90% biên độ, biên độ ≥ 0,8 ATR, hầu như không có râu trên/dưới.',
        diem_vao='Tránh Short đuổi ngay đáy nến; ưu tiên chờ giá hồi kỹ thuật về 30–50% thân nến đỏ.',
        cat_lo='SL trên giá mở cửa (đỉnh) nến Marubozu giảm.',
        luu_y='Short đuổi ngay sau cây nến xả dài dễ bị giật hồi (short squeeze) trong ngắn hạn.',
    ),
    'rau_tren': dict(
        loai='dao_chieu',
        ten_loai='Râu trên (tín hiệu yếu)',
        quy_tac='Râu trên ≥ 2× thân, râu dưới ≤ 25% biên độ nhưng KHÔNG nằm ở cuối nhịp tăng rõ.',
        diem_vao='Không đánh độc lập; chỉ dùng làm tín hiệu phụ khi giá chạm kháng cự ngang hoặc EMA50/EMA200.',
        cat_lo='SL trên đỉnh râu trên.',
        luu_y='Nhiều tín hiệu nhiễu khi thị trường đi ngang; luôn cần thêm yếu tố kháng cự và khối lượng.',
    ),
    'nhan_chim_giam': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Nến 1 xanh (thân ≥ 0,1 ATR), nến 2 đỏ có thân lớn hơn và bao trọn thân nến 1; sau nhịp tăng ≥ 1 ATR.',
        diem_vao='Vào Short khi giá hồi test 30–50% thân nến đỏ hoặc phá nhẹ đáy nến 2.',
        cat_lo='SL trên đỉnh cao nhất của cụm 2 nến.',
        luu_y='Độ tin cậy tăng mạnh khi nến 2 có khối lượng ≥ 1,5× TB20 và xuất hiện trong xu hướng giảm khung lớn.',
    ),
    'harami_giam': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Nến 1 xanh dài (≥ 0,6 ATR), nến 2 đỏ thân nhỏ (≤ 50% thân nến 1) nằm gọn trong thân nến 1; sau nhịp tăng.',
        diem_vao='Vào Short sát đỉnh khi nến 3 phá đáy nến 2 (hình thành Ba nến trong giảm).',
        cat_lo='SL trên đỉnh nến 1 (nến mẹ xanh).',
        luu_y='Điểm dừng lỗ gọn sát đỉnh, phù hợp rình đảo chiều khi đà tăng hụt hơi.',
    ),
    'may_den': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Nến 1 xanh dài (≥ 0,6 ATR), nến 2 đỏ mở sát/trên giá đóng nến 1 và đóng dưới 50% thân nến 1; sau nhịp tăng.',
        diem_vao='Vào Short khi nến 3 xác nhận đóng thấp hơn nến 2 hoặc hồi nhẹ về vùng 50% thân nến 1.',
        cat_lo='SL trên đỉnh cao nhất của 2 nến.',
        luu_y='Đối xứng với Xuyên tăng; cảnh báo sớm phe bán đã áp đảo tại vùng đỉnh cục bộ.',
    ),
    'dinh_nhip': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Nến 1 xanh, nến 2 đỏ (thân đều ≥ 0,2 ATR) có đỉnh gần bằng nhau (chênh ≤ 0,1 ATR); sau nhịp tăng.',
        diem_vao='Vào Short sau khi nến 2 đóng đỏ dứt khoát hoặc nến 3 phá đáy nến 2.',
        cat_lo='SL ngay trên vùng đỉnh kép của 2 nến.',
        luu_y='Rất rõ ràng khi trùng vùng kháng cự cũ — giá bị từ chối 2 lần liên tiếp tại cùng mức.',
    ),
    'outside_giam': dict(
        loai='tiep_dien',
        ten_loai='Động lượng / Phá vỡ',
        quy_tac='Nến 2 đỏ (biên độ ≥ 0,8 ATR) quét cả đỉnh và đáy nến 1 rồi đóng cửa thủng đáy nến 1.',
        diem_vao='Chờ hồi test lại vùng đáy nến 1 bị phá rồi vào Short để tối ưu tỷ lệ R:R.',
        cat_lo='SL trên đỉnh nến Outside Bar (hoặc trên 50% thân nếu nến quá dài).',
        luu_y='Thể hiện cú đảo chiều thanh khoản rất mạnh; hiệu quả cao trên khung 4h/1d trong pha giảm.',
    ),
    'duong_sat_giam': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Hai nến thân dài ≥ 0,8 ATR (xanh rồi đỏ), thân ≥ 65% biên độ, tỷ lệ thân 0,75–1,33; sau nhịp tăng.',
        diem_vao='Vào Short khi nến đỏ đóng cửa hoàn chỉnh hoặc hồi nhẹ về nửa dưới thân nến đỏ.',
        cat_lo='SL trên đỉnh cụm 2 nến.',
        luu_y='Đảo chiều chữ V ngược rất dứt khoát, cho thấy cú bứt phá trước đó bị phủ nhận hoàn toàn.',
    ),
    'sao_hom': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Nến 1 xanh dài (≥ 0,6 ATR) → nến 2 thân nhỏ (≤ 35% nến 1) ở vùng đỉnh → nến 3 đỏ đóng dưới nửa thân nến 1.',
        diem_vao='Vào Short khi nến 3 đóng cửa xác nhận hoặc chờ hồi nhẹ 1/3 thân nến 3.',
        cat_lo='SL trên đỉnh cao nhất của nến giữa (nến 2).',
        luu_y='Cấu trúc phân phối 3 bước kinh điển; đáng tin cậy nhất ở khung 1h, 4h, 1d.',
    ),
    'sao_hom_doji': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Giống Sao hôm nhưng nến giữa là Doji (thân ≤ 10% biên độ), báo hiệu lực mua cạn kiệt hẳn ở đỉnh.',
        diem_vao='Vào Short ngay khi nến 3 đóng dưới 50% thân nến xanh đầu tiên.',
        cat_lo='SL trên đỉnh râu nến Doji giữa.',
        luu_y='Biến thể sắc nét hơn Sao hôm thường, đặc biệt mạnh khi xuất hiện tại kháng cự khung lớn.',
    ),
    'ba_qua_den': dict(
        loai='tiep_dien',
        ten_loai='Động lượng / Phá vỡ',
        quy_tac='3 nến đỏ thân dài liên tiếp (≥ 0,5 ATR), râu dưới ≤ 30% thân, mỗi nến mở trong thân trước và đóng thấp hơn.',
        diem_vao='Tránh Short đuổi ngay sau cây thứ 3 (dễ nảy hồi kỹ thuật); chờ 1–2 nến hồi giữ dưới đỉnh cây 2.',
        cat_lo='SL trên đỉnh cây đỏ đầu tiên hoặc đỉnh cây 2.',
        luu_y='Xác nhận phe bán nắm thế chủ động rõ rệt, nhưng điểm vào đẹp nhất là sau nhịp hồi đầu tiên.',
    ),
    'ba_trong_giam': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Cụm Harami giảm (nến 1–2) kèm nến 3 đỏ đóng cửa thấp hơn giá mở của nến xanh đầu tiên; sau nhịp tăng.',
        diem_vao='Vào Short khi nến 3 đóng cửa (mẫu đã tự tích hợp nến xác nhận).',
        cat_lo='SL trên đỉnh nến 1.',
        luu_y='Cấu trúc chắc chắn hơn Harami giảm đơn lẻ vì phe bán đã phá vỡ hoàn toàn nến xanh đầu.',
    ),
    'ba_ngoai_giam': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Nhấn chìm giảm (nến 1–2) kèm nến 3 đỏ đóng thấp hơn giá đóng nến 2; sau nhịp tăng.',
        diem_vao='Ưu tiên chờ hồi test vùng đáy nến 1 để có điểm Short tốt hơn thay vì đuổi sau 2 nến đỏ.',
        cat_lo='SL trên đỉnh cụm nến 1–2.',
        luu_y='Xác nhận xu hướng giảm ngắn hạn rõ ràng, hiệu quả tốt hơn khi thuận xu hướng 4h/1d.',
    ),
    'fakey_giam': dict(
        loai='pha_vo',
        ten_loai='Bẫy giá / Phá giả',
        quy_tac='Inside Bar (nến 1–2, nến mẹ ≥ 0,6 ATR) rồi nến 3 quét râu vượt đỉnh nến 2 bẫy phe mua và rút xuống đóng đỏ ≤ giữa nến 2.',
        diem_vao='Vào Short khi nến 3 đóng đỏ hoặc khi giá phá đáy nến 2.',
        cat_lo='SL ngay trên đỉnh râu quét của nến 3.',
        luu_y='Cực hiệu quả khi bẫy bò (bull trap) xảy ra ngay tại kháng cự hoặc biên trên vùng đi ngang.',
    ),
    'ba_nhip_giam': dict(
        loai='tiep_dien',
        ten_loai='Tiếp diễn xu hướng giảm',
        quy_tac='Nến 1 đỏ dài (≥ 0,8 ATR) → 3 nến nhỏ (thân ≤ 65% nến 1) hồi gọn trong biên nến 1 → nến 5 đỏ (≥ 0,6 ATR) đóng phá đáy nến 1.',
        diem_vao='Vào Short thuận đà khi nến 5 đóng cửa thủng đáy nến 1.',
        cat_lo='SL trên đỉnh cao nhất của 3 nến hồi giữa.',
        luu_y='Mẫu tiếp diễn xu hướng giảm kinh điển — đặc biệt lợi hại trong thị trường gấu như năm 2026.',
    ),
}

_CACHE_LOCK = threading.Lock()
_CACHE_HTF = {'mtime': 0.0, 'data': {}}
_CACHE_NAM = {'sig': None, 'data': {}}

_T_BUF = int(datetime.datetime(2024, 11, 1, tzinfo=datetime.timezone.utc).timestamp() * 1000)
_T_2025 = int(datetime.datetime(2025, 1, 1, tzinfo=datetime.timezone.utc).timestamp() * 1000)
_T_2026 = int(datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc).timestamp() * 1000)
_T_2027 = int(datetime.datetime(2027, 1, 1, tzinfo=datetime.timezone.utc).timestamp() * 1000)


def _nap_mh():
    import sys
    thu_muc = os.path.dirname(os.path.abspath(__file__))
    if thu_muc not in sys.path:
        sys.path.insert(0, thu_muc)
    import mau_hinh_nen as MH
    return MH


def _nap_bd():
    import sys
    thu_muc = os.path.dirname(os.path.abspath(__file__))
    if thu_muc not in sys.path:
        sys.path.insert(0, thu_muc)
    import bieu_do_mau_nen as BD
    return BD


def _doc_watchlist():
    p = os.path.join(GOC, 'config.yaml')
    try:
        with open(p, encoding='utf-8') as f:
            for line in f:
                s = line.strip()
                if s.startswith('watchlist:'):
                    m = re.findall(r'[A-Z0-9]+USDT', s)
                    if m:
                        return m
    except OSError:
        pass
    return list(COINS_MAC_DINH)


def _ds_coin():
    wl = _doc_watchlist()
    uni = []
    p = os.path.join(GOC, 'data', 'universe.json')
    try:
        with open(p, encoding='utf-8') as f:
            u = json.load(f) or {}
        for x in (u.get('coins') or []):
            sym = str(x.get('symbol') or '').strip().upper()
            if sym:
                uni.append(sym)
    except (OSError, ValueError):
        pass
    seen, ra = set(), []
    for sym in wl + uni:
        if sym not in seen:
            seen.add(sym)
            ra.append(sym)
    return ra[:60]


def _gop_nen(nen_1h, buoc_gio):
    """Gop nen 1h thanh 4h hoac 1d (chi thu vien chuan, khong can pandas)."""
    buoc_ms = buoc_gio * 3600 * 1000
    ra = []
    cur = None
    cur_b = None
    for x in nen_1h:
        b = (x['t'] // buoc_ms) * buoc_ms
        if b != cur_b:
            if cur is not None:
                ra.append(cur)
            cur_b = b
            cur = {'t': b, 'o': x['o'], 'h': x['h'], 'l': x['l'], 'c': x['c'], 'v': x['v']}
        else:
            if x['h'] > cur['h']:
                cur['h'] = x['h']
            if x['l'] < cur['l']:
                cur['l'] = x['l']
            cur['c'] = x['c']
            cur['v'] += x['v']
    if cur is not None:
        ra.append(cur)
    return ra


def _do_khung_lon(goc=None):
    """Do toan lich su mau nen giam (chieu Short) tren 4h va 1d tu data/btc.sqlite (mode=ro), cache theo mtime."""
    g = goc or GOC
    db_path = os.path.join(g, 'data', 'btc.sqlite')
    if not os.path.isfile(db_path):
        return {}
    try:
        mt = os.path.getmtime(db_path)
    except OSError:
        return {}
    with _CACHE_LOCK:
        if g == GOC and _CACHE_HTF['mtime'] == mt and _CACHE_HTF['data']:
            return _CACHE_HTF['data']
    try:
        uri = 'file:%s?mode=ro' % db_path.replace('\\', '/')
        c = sqlite3.connect(uri, uri=True, timeout=5)
        rows = c.execute(
            "SELECT open_time, open, high, low, close, volume FROM klines WHERE symbol='BTCUSDT' AND interval='1h' ORDER BY open_time"
        ).fetchall()
        c.close()
    except Exception:
        return {}
    if len(rows) < 200:
        return {}
    nen_1h = [{'t': int(r[0]), 'o': float(r[1]), 'h': float(r[2]), 'l': float(r[3]), 'c': float(r[4]), 'v': float(r[5])} for r in rows]
    MH = _nap_mh()
    kq = {}
    for tf, gio in (('4h', 4), ('1d', 24)):
        nen = _gop_nen(nen_1h, gio)
        if len(nen) < 60:
            continue
        atr = MH._atr_ds(nen)
        tat = {}
        n_len = len(nen)
        for i in range(1, n_len - MH.GIU - 1):
            for ma in MH.mau_tai(nen, i, atr):
                if MH.MAU[ma][2] != -1:
                    continue
                vao = nen[i + 1]['o']
                ra_gia = nen[i + MH.GIU]['c']
                if vao <= 0:
                    continue
                ret = (vao - ra_gia) / vao   # chieu Short: gia giam la lai
                st = tat.setdefault(ma, [0, 0, 0.0, 0])
                st[0] += 1
                if ret > 0:
                    st[1] += 1
                if ret - MH.PHI > 0:
                    st[3] += 1
                st[2] += ret
        mau_out = {}
        for ma, (cnt, win, sret, win_sp) in tat.items():
            tb_tr = sret / cnt
            mau_out[ma] = {
                'n': cnt,
                'dung': win / cnt,
                'dung_sau_phi': win_sp / cnt,
                'tb_truoc': tb_tr,
                'tb_sau': tb_tr - MH.PHI,
            }
        kq[tf] = {'so_nen': n_len, 'tat_ca': mau_out, 'moc': MH.moc_moi_nen(nen, MH.GIU, MH.PHI, -1)}
    if g == GOC:
        with _CACHE_LOCK:
            _CACHE_HTF['mtime'] = mt
            _CACHE_HTF['data'] = kq
    return kq


def _doc_thong_ke(goc=None):
    g = goc or GOC
    p = os.path.join(g, 'reports', 'nghien_cuu', 'mau_hinh_nen.json')
    out = {'coin': 'BTCUSDT', 'giu': 4, 'phi': 0.0012, 'khung': {}}
    try:
        with open(p, encoding='utf-8') as f:
            d = json.load(f) or {}
        out['coin'] = d.get('coin') or 'BTCUSDT'
        out['giu'] = d.get('giu') or 4
        out['phi'] = d.get('phi') or 0.0012
        for tf in ('5m', '15m', '1h'):
            if tf in (d.get('khung') or {}):
                k = d['khung'][tf]
                out['khung'][tf] = {'so_nen': k.get('so_nen', 0), 'tat_ca': k.get('tat_ca') or {}}
    except (OSError, ValueError):
        pass
    htf = _do_khung_lon(g)
    for tf in ('4h', '1d'):
        if tf in htf:
            out['khung'][tf] = htf[tf]
    return out


def _do_theo_nam(goc=None):
    """Kiem nghiem 18 mau nen giam (chieu Short) tach rieng 2025, 2026 va gop 25_26 cho 15m/1h/4h/1d (chi doc mode=ro, cache theo mtime)."""
    g = goc or GOC
    p_btc = os.path.join(g, 'data', 'btc.sqlite')
    p_ngan = os.path.join(g, 'data', 'nen_ngan.sqlite')
    mt_btc = os.path.getmtime(p_btc) if os.path.isfile(p_btc) else 0.0
    mt_ngan = os.path.getmtime(p_ngan) if os.path.isfile(p_ngan) else 0.0
    sig = (mt_btc, mt_ngan)
    if g == GOC:
        with _CACHE_LOCK:
            if _CACHE_NAM['sig'] == sig and _CACHE_NAM['data']:
                return _CACHE_NAM['data']

    def _tai_db(path, interval):
        if not os.path.isfile(path):
            return []
        try:
            uri = 'file:%s?mode=ro' % path.replace('\\', '/')
            c = sqlite3.connect(uri, uri=True, timeout=5)
            rows = c.execute(
                "SELECT open_time, open, high, low, close, volume FROM klines "
                "WHERE symbol='BTCUSDT' AND interval=? AND open_time>=? ORDER BY open_time",
                (interval, _T_BUF),
            ).fetchall()
            c.close()
            return [{'t': int(r[0]), 'o': float(r[1]), 'h': float(r[2]), 'l': float(r[3]), 'c': float(r[4]), 'v': float(r[5])} for r in rows]
        except Exception:
            return []

    nen15 = _tai_db(p_ngan, '15m')
    nen1h = _tai_db(p_btc, '1h')
    nen4h = _gop_nen(nen1h, 4) if len(nen1h) >= 80 else []
    nen1d = _gop_nen(nen1h, 24) if len(nen1h) >= 480 else []

    MH = _nap_mh()
    kq = {'2025': {}, '2026': {}, '25_26': {}}
    for tf, nen in (('15m', nen15), ('1h', nen1h), ('4h', nen4h), ('1d', nen1d)):
        if len(nen) < 40:
            continue
        atr = MH._atr_ds(nen)
        dem_nen = {'2025': 0, '2026': 0, '25_26': 0}
        for x in nen:
            if _T_2025 <= x['t'] < _T_2026:
                dem_nen['2025'] += 1
                dem_nen['25_26'] += 1
            elif _T_2026 <= x['t'] < _T_2027:
                dem_nen['2026'] += 1
                dem_nen['25_26'] += 1
        st = {'2025': {}, '2026': {}, '25_26': {}}
        L = len(nen)
        for i in range(1, L - MH.GIU - 1):
            t = nen[i]['t']
            if t < _T_2025 or t >= _T_2027:
                continue
            yr = '2025' if t < _T_2026 else '2026'
            mas = [ma for ma in MH.mau_tai(nen, i, atr) if MH.MAU[ma][2] == -1]
            if not mas:
                continue
            vao = nen[i + 1]['o']
            ra_gia = nen[i + MH.GIU]['c']
            if vao <= 0:
                continue
            raw = (vao - ra_gia) / vao   # chieu Short: gia giam la lai
            net = raw - MH.PHI
            for ma in mas:
                for ky in (yr, '25_26'):
                    a = st[ky].setdefault(ma, [0, 0, 0.0, 0.0, 0.0, 0.0, 0])
                    a[0] += 1
                    if net > 0:          # thang = con lai SAU phi 0,12%
                        a[1] += 1
                    if raw > 0:
                        a[6] += 1
                    a[2] += raw
                    a[3] += net
                    if net > 0:
                        a[4] += net
                    else:
                        a[5] += -net
        for ky in ('2025', '2026', '25_26'):
            mau_out = {}
            for ma, (cnt, win, sraw, snet, pos, neg, win_tr) in st[ky].items():
                pf = round(pos / neg, 2) if neg > 1e-12 else (9.99 if pos > 0 else 0.0)
                mau_out[ma] = {
                    'n': cnt,
                    'win': round(win / cnt * 100.0, 1),
                    'win_truoc_phi': round(win_tr / cnt * 100.0, 1),
                    'raw': round(sraw / cnt * 100.0, 3),
                    'net': round(snet / cnt * 100.0, 3),
                    'pf': pf,
                }
            loc = {'2025': lambda t: _T_2025 <= t < _T_2026, '2026': lambda t: _T_2026 <= t < _T_2027,
                   '25_26': lambda t: _T_2025 <= t < _T_2027}[ky]
            kq[ky][tf] = {'so_nen': dem_nen[ky], 'mau': mau_out, 'moc': MH.moc_moi_nen(nen, MH.GIU, MH.PHI, -1, loc)}

    if g == GOC:
        with _CACHE_LOCK:
            _CACHE_NAM['sig'] = sig
            _CACHE_NAM['data'] = kq
    return kq


def api_du_lieu(q):
    MH = _nap_mh()
    BD = _nap_bd()
    tk = _doc_thong_ke()
    nam = _do_theo_nam()
    vd = BD.vi_du_thuc_te(GOC, huong=-1)
    ds = []
    for ma, (ten, en, huong, so_nen, y_nghia, can_xh) in MH.MAU.items():
        if huong != -1:
            continue
        ct = CHI_TIET_GIAM.get(ma, {})
        so_do = {}
        for tf, obj in tk['khung'].items():
            m = (obj.get('tat_ca') or {}).get(ma)
            if m:
                so_do[tf] = {
                    'n': int(m.get('n', 0)),
                    'win': round(float(m.get('dung_sau_phi', m.get('dung', 0.0))) * 100.0, 1),
                    'win_truoc_phi': round(float(m.get('dung', 0.0)) * 100.0, 1),
                    'win_la_truoc_phi': 'dung_sau_phi' not in m,      # JSON cu chua do lai
                    'raw': round(float(m.get('tb_truoc', 0.0)) * 100.0, 3),
                    'net': round(float(m.get('tb_sau', 0.0)) * 100.0, 3),
                }
        so_do_nam = {'2025': {}, '2026': {}, '25_26': {}}
        for ky in ('2025', '2026', '25_26'):
            for tf, obj in (nam.get(ky) or {}).items():
                m = (obj.get('mau') or {}).get(ma)
                if m:
                    so_do_nam[ky][tf] = m
        ds.append({
            'ma': ma,
            'ten': ten,
            'en': en,
            'so_nen': so_nen,
            'y_nghia': y_nghia,
            'can_xh': can_xh or 'bat_ky',
            'loai': ct.get('loai', 'dao_chieu'),
            'ten_loai': ct.get('ten_loai', 'Đảo chiều đỉnh'),
            'quy_tac': ct.get('quy_tac', ''),
            'diem_vao': ct.get('diem_vao', ''),
            'cat_lo': ct.get('cat_lo', ''),
            'luu_y': ct.get('luu_y', ''),
            'so_do': so_do,
            'so_do_nam': so_do_nam,
            'vi_du': vd.get(ma),
        })
    co_pdf = os.path.isfile(os.path.join(GOC, 'reports', 'bao_cao_kiem_thu_40_mau_hinh_nen_200_trang.pdf'))
    khung_nam = {
        ky: {tf: {'so_nen': obj.get('so_nen', 0), 'moc': obj.get('moc')} for tf, obj in (nam.get(ky) or {}).items()}
        for ky in ('2025', '2026', '25_26')
    }
    return {
        'mau': ds,
        'khung': {tf: {'so_nen': obj.get('so_nen', 0),
                       'moc': obj.get('moc') or MH.moc_tu_thong_ke((obj.get('tat_ca') or {}).get('_moi_nen'), -1, tk['phi'])}
                  for tf, obj in tk['khung'].items()},
        'khung_nam': khung_nam,
        'meta': {'coin': tk['coin'], 'giu': tk['giu'], 'phi_pt': round(tk['phi'] * 100.0, 2)},
        'coins': _ds_coin(),
        'co_pdf_200': co_pdf,
        'mien_tru': MH.MIEN_TRU,
    }


def _tai_nen_binance(sym, khung, limit=95):
    urls = [
        'https://api.binance.com/api/v3/klines?symbol=%s&interval=%s&limit=%d' % (sym, khung, limit),
        'https://data-api.binance.vision/api/v3/klines?symbol=%s&interval=%s&limit=%d' % (sym, khung, limit),
    ]
    loi = ''
    for u in urls:
        try:
            req = urllib.request.Request(u, headers={'User-Agent': 'BTC_FORECAST/1.0'})
            with urllib.request.urlopen(req, timeout=8) as r:
                raw = json.loads(r.read().decode('utf-8'))
            nen = [{'t': int(x[0]), 'o': float(x[1]), 'h': float(x[2]), 'l': float(x[3]), 'c': float(x[4]), 'v': float(x[5])} for x in raw]
            if nen:
                return nen
        except Exception as e:
            loi = '%s: %s' % (type(e).__name__, e)
    raise RuntimeError('Không tải được nến từ Binance (%s)' % loi)


def api_quet(q):
    sym = (q.get('coin') or 'BTCUSDT').strip().upper()
    if not sym.isalnum():
        raise ValueError('Mã coin không hợp lệ')
    if not sym.endswith('USDT'):
        sym += 'USDT'
    khung = (q.get('khung') or '1h').strip().lower()
    if khung not in KHUNG_QUET:
        khung = '1h'
    nen = _tai_nen_binance(sym, khung, limit=95)
    MH = _nap_mh()
    BD = _nap_bd()
    nam = _do_theo_nam()
    nen_dong = nen[:-1] if len(nen) > 3 else nen
    ds_all = MH.quet(nen_dong)
    giam = []
    for m in ds_all:
        if m.get('huong') != -1:
            continue
        i = m['i']
        c_nen = nen_dong[i]
        ma = m['ma']
        ct = CHI_TIET_GIAM.get(ma, {})
        kn = {}
        for ky in ('2025', '2026', '25_26'):
            s = (((nam.get(ky) or {}).get(khung) or {}).get('mau') or {}).get(ma)
            if s:
                kn[ky] = s
        bd_cs = BD.cat_cua_so(nen_dong, i, m['so_nen'], truoc=10, sau=5, huong=-1)
        if bd_cs:
            bd_cs['symbol'] = sym
            bd_cs['khung'] = khung
        giam.append({
            'ma': ma,
            'ten': m['ten'],
            'en': m['en'],
            'so_nen': m['so_nen'],
            'gio': time.strftime('%H:%M %d/%m', time.localtime(m['t'] / 1000.0)),
            'cach_nen': len(nen_dong) - 1 - i,
            'gia_dong': c_nen['c'],
            'xu_huong': m.get('xu_huong', ''),
            'vi_tri': m.get('vi_tri', ''),
            'trang_thai': m.get('trang_thai', ''),
            'ten_trang_thai': m.get('ten_trang_thai', ''),
            'y_nghia': m.get('y_nghia', ''),
            'diem_vao': ct.get('diem_vao', ''),
            'cat_lo': ct.get('cat_lo', ''),
            'luu_y': ct.get('luu_y', ''),
            'kiem_nghiem': kn,
            'bieu_do': bd_cs,
        })
    thu_tu_tt = {'xac_nhan': 0, 'cho': 1, 'chua_ro': 2, 'phu_dinh': 3}
    giam.sort(key=lambda x: (thu_tu_tt.get(x.get('trang_thai'), 9), x.get('cach_nen', 999)))
    giam = giam[:15]
    return {
        'symbol': sym,
        'khung': khung,
        'gia_hien_tai': nen[-1]['c'],
        'so_nen_quet': len(nen_dong),
        'hien_tai': BD.phan_tich_hien_tai(nen, khung, sym),
        'ket_qua': giam,
        'gio': time.strftime('%H:%M:%S', time.localtime()),
    }


def api_ai_nhan_dinh(q):
    sym = (q.get('coin') or 'BTCUSDT').strip().upper()
    if not sym.isalnum():
        raise ValueError('Mã coin không hợp lệ')
    if not sym.endswith('USDT'):
        sym += 'USDT'
    khung = (q.get('khung') or '1h').strip().lower()
    if khung not in KHUNG_QUET:
        khung = '1h'
    chon = (q.get('hang') or 'auto').strip().lower()
    nen = _tai_nen_binance(sym, khung, limit=95)
    return _nap_bd().ai_nhan_dinh_mau(sym, khung, chon, nen, khach=q.get('_khach'), la_admin=bool(q.get('_la_admin')))


HTML = r'''
<section class="page" id="p-mau-nen-giam">
  <style>
    .mng-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(340px,100%),1fr));gap:14px}
    .mng-card{background:var(--card);border:1px solid var(--bd);border-radius:12px;padding:15px 16px;display:flex;flex-direction:column;gap:10px;box-shadow:var(--sh)}
    .mng-head{display:flex;gap:12px;align-items:center}
    .mng-svg{width:84px;height:64px;flex:none;background:var(--bg);border:1px solid var(--bd);border-radius:10px;display:grid;place-items:center;padding:4px}
    .mng-svg svg{width:76px;height:56px}
    .mng-title{font-weight:700;font-size:15px;line-height:1.25}
    .mng-en{font-size:12px;color:var(--mu);margin-top:2px}
    .mng-tags{display:flex;flex-wrap:wrap;gap:5px;margin-top:6px}
    .mng-box{background:var(--bg);border-radius:8px;padding:9px 11px;font-size:12.5px;line-height:1.5}
    .mng-box b{color:var(--fg)}
    .mng-stat{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;text-align:center;border-top:1px dashed var(--bd);padding-top:10px;margin-top:auto}
    .mng-stat div{background:var(--bg);border-radius:8px;padding:6px 4px}
    .mng-stat .k{font-size:11px;color:var(--mu)}
    .mng-stat .v{font-size:13.5px;font-weight:700;margin-top:2px}
    .mng-ok{color:var(--ok)}.mng-er{color:var(--er)}.mng-wa{color:var(--wa)}
    .mng-scan-item{display:flex;flex-direction:column;gap:8px;padding:12px 14px;border:1px solid var(--bd);border-radius:10px;background:var(--bg)}
    .mng-scan-top{display:flex;gap:10px;align-items:flex-start;justify-content:space-between;flex-wrap:wrap}
    .mng-yr-row{display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:6px;font-size:12px}
    .mng-yr-box{background:var(--card);border:1px solid var(--bd);border-radius:8px;padding:6px 8px;line-height:1.45}
    .mng-yr-box .hd{font-size:11px;color:var(--mu);font-weight:600;display:flex;justify-content:space-between}
    .mng-scan-act{font-size:12px;line-height:1.45;color:var(--mu);background:var(--card);border-radius:8px;padding:7px 9px;border-left:3px solid var(--er)}
    .mng-scan-act b{color:var(--fg)}
    .mng-card-yr{display:grid;grid-template-columns:repeat(3,1fr);gap:5px;font-size:11.5px;border-top:1px dashed var(--bd);padding-top:8px}
    .mng-card-yr>div{background:var(--bg);border-radius:7px;padding:5px 6px;line-height:1.35}
    .mng-card-yr .y{font-weight:700;color:var(--mu);font-size:10.5px}
    .mng-rules{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));gap:12px}
    .mng-rule{background:var(--bg);border-left:3px solid var(--er);border-radius:8px;padding:10px 12px;font-size:13px;line-height:1.5}
    .mng-rule b{display:block;margin-bottom:4px;color:var(--fg)}
    .mng-tbl th{cursor:pointer;user-select:none}
    .mng-tbl th:hover{color:var(--fg)}
  </style>

  <div class="top">
    <div>
      <h1>Mẫu hình nến giảm (18 mẫu)</h1>
      <span class="sub">Nghiên cứu đảo chiều đỉnh &amp; tiếp diễn giảm, kiểm nghiệm chiều Short trên BTCUSDT thật và quét trực tiếp Binance</span>
    </div>
    <span class="sp"></span>
    <a id="mngPdfBtn" class="btn sm" style="text-decoration:none;display:none" href="/tai-pdf?tep=bao_cao_kiem_thu_40_mau_hinh_nen_200_trang.pdf" target="_blank" rel="noopener">Mở báo cáo 200 trang PDF</a>
    <button class="btn pri sm" onclick="mngTai()">Làm mới</button>
  </div>

  <div class="wrap">
    <!-- 4 the tong quan -->
    <div class="grid g4" style="margin-bottom:16px" id="mngStats">
      <div class="stat"><div class="l">Tổng mẫu nến giảm</div><div class="n" id="mngStTong">18</div><div class="sm mu">1n · 2n · 3n · 5n</div></div>
      <div class="stat"><div class="l">Thắng sau phí (Short) cao nhất</div><div class="n mng-ok" id="mngStWin">—</div><div class="sm mu" id="mngStWinTen">—</div></div>
      <div class="stat"><div class="l">Lợi nhuận sau phí tốt nhất</div><div class="n" id="mngStNet">—</div><div class="sm mu" id="mngStNetTen">—</div></div>
      <div class="stat"><div class="l">Dữ liệu kiểm thử BTC</div><div class="n" id="mngStNen">—</div><div class="sm mu" id="mngStMeta">Short giữ 4 nến · phí 0,12%</div></div>
    </div>

    <!-- Quet truc tiep Binance -->
    <div class="card">
      <h2>
        <span>Quét trực tiếp mẫu hình nến giảm (Binance live)</span>
        <span class="sp"></span>
        <span class="sm mu" id="mngScanGio"></span>
      </h2>
      <div class="row" style="margin-bottom:12px">
        <select id="mngCoin" style="width:170px"></select>
        <div class="seg" id="mngScanTf">
          <button data-tf="15m">15m</button>
          <button data-tf="1h" class="on">1h</button>
          <button data-tf="4h">4h</button>
          <button data-tf="1d">1d</button>
        </div>
        <button class="btn pri sm" id="mngScanBtn" onclick="mngQuet()">Quét ngay</button>
        <button class="btn sm" onclick="di('nen-truc-tiep')">Mở biểu đồ Nến &amp; AI</button>
      </div>
      <div id="mngScanKq"><div class="mu sm">Bấm <b>Quét ngay</b> để tìm các mẫu hình nến giảm vừa xuất hiện trên nến đã đóng gần nhất kèm số liệu kiểm nghiệm 2025–2026.</div></div>
    </div>

    <!-- Bo loc & Thu vien 18 mau -->
    <div class="card">
      <h2>
        <span>Thư viện 18 mẫu hình nến giảm &amp; số liệu kiểm chứng (chiều Short)</span>
        <span class="sp"></span>
        <div class="seg" id="mngKySeg">
          <button data-ky="25_26" class="on">2025–2026</button>
          <button data-ky="2025">2025</button>
          <button data-ky="2026">2026</button>
          <button data-ky="all">Toàn lịch sử</button>
        </div>
        <div class="seg" id="mngTfSeg">
          <button data-tf="5m">5m</button>
          <button data-tf="15m">15m</button>
          <button data-tf="1h" class="on">1h</button>
          <button data-tf="4h">4h</button>
          <button data-tf="1d">1d</button>
        </div>
      </h2>
      <div class="row" style="margin-bottom:12px">
        <div class="chips" id="mngLoc">
          <span class="chip on" data-loc="all">Tất cả (18)</span>
          <span class="chip" data-loc="1">1 nến (5)</span>
          <span class="chip" data-loc="2">2 nến (6)</span>
          <span class="chip" data-loc="3">3 nến (6)</span>
          <span class="chip" data-loc="5">5 nến (1)</span>
          <span class="chip" data-loc="dao_chieu">Đảo chiều đỉnh</span>
          <span class="chip" data-loc="tiep_dien">Động lượng / Tiếp diễn</span>
          <span class="chip" data-loc="duong">Lãi dương sau phí</span>
        </div>
        <input id="mngTim" type="search" placeholder="Tìm nhanh (vd: sao băng, sao hôm, nhấn chìm, quạ đen…)" style="max-width:290px;margin-left:auto" oninput="mngVe()">
      </div>
      <div id="mngThuVien" class="mng-grid"><div class="empty">Đang tải dữ liệu 18 mẫu hình nến giảm…</div></div>
    </div>

    <!-- Bang xep hang so sanh -->
    <div class="card">
      <h2>
        <span>Bảng xếp hạng 18 mẫu hình nến giảm (khung <span id="mngTblTf">1h</span> · <span id="mngTblKy">2025–2026</span>)</span>
        <span class="sp"></span>
        <span class="sm mu">Bấm tiêu đề cột để sắp xếp</span>
      </h2>
      <div class="sm" id="mngMoc" style="margin:0 0 8px;padding:8px 10px;background:var(--bg);border-radius:8px"></div>
      <div class="tblwrap">
        <table class="mng-tbl">
          <thead>
            <tr>
              <th onclick="mngSort('ten')">Mẫu hình</th>
              <th onclick="mngSort('so_nen')">Số nến</th>
              <th onclick="mngSort('n')">Số lần</th>
              <th onclick="mngSort('win')">Thắng sau phí (%)</th>
              <th onclick="mngSort('raw')">Trước phí (%)</th>
              <th onclick="mngSort('net')">Sau phí 0,12% (%)</th>
              <th onclick="mngSort('pf')">PF</th>
              <th title="Lãi TB sau phí của mẫu trừ đi lãi TB sau phí khi vào lệnh ở mọi nến">Hơn mốc (điểm %)</th>
              <th>Đánh giá nhanh</th>
            </tr>
          </thead>
          <tbody id="mngBang"></tbody>
        </table>
      </div>
    </div>

    <!-- 5 nguyen tac thuc chien chieu Short -->
    <div class="card">
      <h2>5 nguyên tắc thực chiến khi giao dịch mẫu hình nến giảm</h2>
      <div class="mng-rules">
        <div class="mng-rule"><b>1. Thuận xu hướng khung lớn là yếu tố số 1</b>Mẫu nến giảm phát huy sức mạnh vượt trội khi khung 4h/1d đang giảm (như năm 2026); ngược lại dễ bị quét SL khi đứng ngược uptrend mạnh.</div>
        <div class="mng-rule"><b>2. Tránh Short đơn lẻ ở khung 5m / 15m</b>Biên độ 4 nến khung nhỏ thường không đủ bù phí + trượt giá 0,12%. Hãy lấy tín hiệu từ khung 1h, 4h, 1d rồi mới xuống khung nhỏ tối ưu giá vào.</div>
        <div class="mng-rule"><b>3. Không Short đuổi sau nến xả quá dài</b>Sau Marubozu giảm hoặc Ba con quạ đen, giá thường giật hồi kỹ thuật (short squeeze). Hãy kiên nhẫn chờ hồi test 30–50% thân nến rồi mới vào.</div>
        <div class="mng-rule"><b>4. Luôn đặt SL trên đỉnh mẫu nến</b>Crypto có biên độ giật râu quét thanh khoản rất gắt; mọi lệnh Short theo Sao băng, Nhấn chìm giảm hay Fakey giảm đều bắt buộc đặt SL ngay trên đỉnh mẫu.</div>
        <div class="mng-rule"><b>5. Ưu tiên hội tụ kháng cự + quá mua</b>Tín hiệu đẹp nhất khi mẫu nến giảm xuất hiện sát đỉnh 24 nến / vùng kháng cự cũ, kèm Vol ≥ 1,5× TB20 và RSI đang vùng cao (&gt; 65–70).</div>
      </div>
      <div class="hint" id="mngMienTru" style="margin-top:10px"></div>
    </div>
  </div>
</section>
'''

JS = r'''
let mngData = null;
let mngTf = '1h';
let mngKy = '25_26';
let mngScanTfVal = '1h';
let mngLocVal = 'all';
let mngSortCol = 'net';
let mngSortDir = -1;
const MNG_TEN_KY = {'25_26': '2025–2026', '2025': 'Năm 2025', '2026': 'Năm 2026', 'all': 'Toàn lịch sử'};

function mngSvgCandle(x, o, h, l, c, w){
  const up = c <= o; // toa do SVG: y nho hon la gia cao hon
  const col = up ? '#1f8a56' : '#c0392b';
  const top = Math.min(o, c), bot = Math.max(o, c);
  const bh = Math.max(bot - top, 2);
  return `<line x1="${x}" y1="${h}" x2="${x}" y2="${l}" stroke="${col}" stroke-width="1.8"/>` +
         `<rect x="${x - w/2}" y="${top}" width="${w}" height="${bh}" rx="1.2" fill="${col}"/>`;
}

function mngVeSvg(ma){
  // toa do viewBox 0 0 80 56 (y=6 la cao, y=50 la thap)
  const C = mngSvgCandle;
  const arr = '<path d="M5 46 L15 32" stroke="#93a0b2" stroke-width="1.3" stroke-dasharray="2,2"/>';
  const map = {
    doji_bia_mo:    arr + C(44, 42, 7, 45, 43, 14),
    sao_bang:       arr + C(44, 37, 7, 46, 43, 13),
    nguoi_treo_co:  arr + C(44, 14, 10, 49, 20, 13),
    marubozu_giam:  C(40, 10, 10, 47, 47, 15),
    rau_tren:       C(40, 36, 8, 46, 42, 13),
    nhan_chim_giam: arr + C(32, 34, 18, 39, 21, 11) + C(50, 13, 9, 47, 43, 13),
    harami_giam:    arr + C(31, 45, 8, 48, 11, 13) + C(50, 22, 18, 36, 33, 10),
    may_den:        arr + C(31, 44, 10, 47, 14, 12) + C(50, 10, 8, 38, 35, 12),
    dinh_nhip:      arr + C(31, 41, 9, 44, 14, 11) + C(50, 14, 9, 43, 39, 11),
    outside_giam:   C(30, 34, 18, 38, 22, 10) + C(50, 12, 8, 48, 44, 13),
    duong_sat_giam: arr + C(30, 45, 9, 47, 11, 12) + C(51, 11, 9, 47, 45, 12),
    sao_hom:        arr + C(22, 44, 16, 47, 19, 10) + C(40, 12, 7, 20, 16, 9) + C(58, 18, 15, 44, 41, 10),
    sao_hom_doji:   arr + C(22, 44, 16, 47, 19, 10) + C(40, 13, 7, 19, 13.5, 10) + C(58, 18, 15, 44, 41, 10),
    ba_qua_den:     C(20, 10, 8, 24, 22, 10) + C(40, 18, 16, 36, 34, 10) + C(60, 30, 28, 49, 46, 10),
    ba_trong_giam:  arr + C(22, 43, 11, 46, 14, 10) + C(40, 22, 19, 34, 31, 9) + C(58, 30, 27, 48, 46, 10),
    ba_ngoai_giam:  arr + C(22, 33, 15, 36, 18, 9) + C(40, 14, 11, 39, 36, 10) + C(58, 34, 31, 49, 47, 10),
    fakey_giam:     C(22, 42, 16, 45, 19, 10) + C(40, 34, 20, 36, 24, 9) + C(58, 21, 7, 42, 39, 10),
    ba_nhip_giam:   C(12, 10, 8, 41, 39, 8) + C(26, 35, 26, 38, 29, 7) + C(39, 30, 21, 33, 24, 7) + C(52, 25, 16, 28, 19, 7) + C(67, 20, 17, 49, 46, 9),
  };
  return `<svg viewBox="0 0 80 56" xmlns="http://www.w3.org/2000/svg">${map[ma] || C(40, 14, 10, 48, 42, 14)}</svg>`;
}

function mngFmtPt(v){
  if(v === null || v === undefined) return '—';
  return (v > 0 ? '+' : '') + Number(v).toFixed(3) + '%';
}

function mngClsNet(v){
  if(v === null || v === undefined) return '';
  return v > 0 ? 'mng-ok' : (v > -0.06 ? 'mng-wa' : 'mng-er');
}

function mngFmtPf(v){
  if(v === null || v === undefined) return '—';
  return Number(v) >= 9.9 ? '9.9+' : Number(v).toFixed(2);
}

function mngDanhGia(sd, moc){
  if(!sd || !sd.n) return '<span class="pill">Chưa có số liệu</span>';
  const hon = moc && moc.net != null ? sd.net - moc.net : null;
  if(sd.net > 0 && hon !== null && hon <= 0) return '<span class="pill wa">Dương nhưng KHÔNG hơn vào lệnh bất kỳ</span>';
  if(sd.net > 0 && sd.n >= 100) return '<span class="pill ok">Short Có lợi thế (đủ mẫu)</span>';
  if(sd.net > 0) return '<span class="pill ok">Short Dương sau phí (ít mẫu)</span>';
  if(hon !== null && hon > 0) return '<span class="pill in">Hơn mốc nhưng vẫn âm sau phí</span>';
  return '<span class="pill er">Âm sau phí nếu short đánh đơn lẻ</span>';
}
function mngLayMoc(tf, ky){
  const km = mngLayKhungMap(ky);
  return km && km[tf] ? (km[tf].moc || null) : null;
}

function mngLaySd(x, tf, ky){
  const k = ky || mngKy;
  if(k === 'all') return (x.so_do || {})[tf] || null;
  return ((x.so_do_nam || {})[k] || {})[tf] || null;
}

function mngLayKhungMap(ky){
  if(!mngData) return {};
  const k = ky || mngKy;
  if(k === 'all') return mngData.khung || {};
  return (mngData.khung_nam || {})[k] || {};
}

function mngBadgeNam(kn, tf){
  if(!kn) return '';
  const a = kn['2025'], b = kn['2026'], c = kn['25_26'];
  if(!c || !c.n) return '<span class="pill">Chưa có mẫu 2025–2026</span>';
  const moc = tf ? mngLayMoc(tf, '25_26') : null;
  if(moc && moc.net != null && c.net <= moc.net) return '<span class="pill wa">25–26 không hơn vào lệnh bất kỳ (' + mngFmtPt(c.net) + ' vs ' + mngFmtPt(moc.net) + ')</span>';
  if(a && b && a.net > 0 && b.net > 0) return '<span class="pill ok">Short Dương cả 2025 &amp; 2026</span>';
  if(c.net > 0) return '<span class="pill ok">Gộp 25–26 dương (' + mngFmtPt(c.net) + ')</span>';
  return '<span class="pill er">Âm sau phí 25–26 (' + mngFmtPt(c.net) + ')</span>';
}

function mngVeO2Nam(s25, s26, sAll){
  const cell = (nhan, s) => {
    if(!s || !s.n) return `<div><div class="y">${nhan}</div><div class="mu">n=0</div></div>`;
    return `<div><div class="y">${nhan} (n=${s.n})</div><div>Win <b>${s.win.toFixed(1)}%</b></div><div class="${mngClsNet(s.net)}"><b>${mngFmtPt(s.net)}</b> · PF ${mngFmtPf(s.pf)}</div></div>`;
  };
  return `<div class="mng-card-yr">${cell('2025', s25)}${cell('2026', s26)}${cell('Gộp 25–26', sAll)}</div>`;
}

function mngCapNhatNutKhung(){
  if(!mngData) return;
  const km = mngLayKhungMap(mngKy);
  $$('#mngTfSeg button').forEach(b => {
    const has = !!(km && km[b.dataset.tf] && km[b.dataset.tf].so_nen > 0);
    b.disabled = !has;
    b.title = has ? ('Số nến: ' + km[b.dataset.tf].so_nen) : 'Chưa có dữ liệu khung này ở giai đoạn đang chọn';
  });
  if(!km[mngTf] || !km[mngTf].so_nen){
    mngTf = Object.keys(km).find(k => km[k] && km[k].so_nen > 0) || '1h';
    $$('#mngTfSeg button').forEach(b => b.classList.toggle('on', b.dataset.tf === mngTf));
  }
}

async function mngTai(){
  try{
    const d = await api('/api/mr/mau-nen-giam?lenh=du_lieu');
    mngData = d;
    if(d.co_pdf_200) $('#mngPdfBtn').style.display = '';
    $('#mngMienTru').textContent = (d.mien_tru || '') + ' Quy tắc đo chiều Short: bán tại giá mở nến sau mẫu, đóng sau ' + d.meta.giu + ' nến, phí + trượt giá khứ hồi ' + d.meta.phi_pt + '%.';
    const sel = $('#mngCoin');
    if(!sel.options.length){
      sel.innerHTML = (d.coins || ['BTCUSDT']).map(s => `<option value="${esc(s)}">${esc(s.replace('USDT',''))} / USDT</option>`).join('');
    }
    mngCapNhatNutKhung();
    mngVe();
  }catch(e){
    $('#mngThuVien').innerHTML = `<div class="empty" style="color:var(--er)">${esc(e.message)}</div>`;
  }
}

function mngVe(){
  if(!mngData) return;
  const all = mngData.mau || [];
  const tf = mngTf;
  const ky = mngKy;
  const tenKy = MNG_TEN_KY[ky] || ky;
  $('#mngTblTf').textContent = tf;
  $('#mngTblKy').textContent = tenKy;
  const kInfo = mngLayKhungMap(ky)[tf] || {};
  $('#mngStTong').textContent = all.length;
  $('#mngStNen').textContent = kInfo.so_nen ? Number(kInfo.so_nen).toLocaleString('vi-VN') : '—';
  $('#mngStMeta').textContent = `BTCUSDT ${tf} (${tenKy}) · Short ${mngData.meta.giu}n · phí ${mngData.meta.phi_pt}%`;

  let bestW = null, bestN = null;
  all.forEach(x => {
    const sd = mngLaySd(x, tf, ky);
    if(!sd || !sd.n) return;
    if(!bestW || sd.win > bestW.sd.win) bestW = {x, sd};
    if(!bestN || sd.net > bestN.sd.net) bestN = {x, sd};
  });
  $('#mngStWin').textContent = bestW ? (bestW.sd.win.toFixed(1) + '%') : '—';
  $('#mngStWinTen').textContent = bestW ? `${bestW.x.ten} (n=${bestW.sd.n})` : '—';
  const netEl = $('#mngStNet');
  netEl.textContent = bestN ? mngFmtPt(bestN.sd.net) : '—';
  netEl.className = 'n ' + (bestN ? mngClsNet(bestN.sd.net) : '');
  $('#mngStNetTen').textContent = bestN ? `${bestN.x.ten} (n=${bestN.sd.n})` : '—';

  const q = ($('#mngTim').value || '').trim().toLowerCase();
  const ds = all.filter(x => {
    const sd = mngLaySd(x, tf, ky);
    if(mngLocVal === '1' || mngLocVal === '2' || mngLocVal === '3' || mngLocVal === '5'){
      if(String(x.so_nen) !== mngLocVal) return false;
    }else if(mngLocVal === 'dao_chieu'){
      if(x.loai !== 'dao_chieu') return false;
    }else if(mngLocVal === 'tiep_dien'){
      if(x.loai !== 'tiep_dien' && x.loai !== 'pha_vo') return false;
    }else if(mngLocVal === 'duong'){
      if(!sd || sd.net <= 0) return false;
    }
    if(q){
      const hay = (x.ten + ' ' + x.en + ' ' + x.y_nghia + ' ' + x.ten_loai).toLowerCase();
      if(!hay.includes(q)) return false;
    }
    return true;
  });

  if(!ds.length){
    $('#mngThuVien').innerHTML = '<div class="empty">Không có mẫu hình nến giảm nào khớp bộ lọc hiện tại.</div>';
  }else{
    $('#mngThuVien').innerHTML = ds.map(x => {
      const sd = mngLaySd(x, tf, ky);
      const s25 = mngLaySd(x, tf, '2025');
      const s26 = mngLaySd(x, tf, '2026');
      const s2526 = mngLaySd(x, tf, '25_26');
      const xhTag = x.can_xh === 'tang' ? 'Cần sau nhịp tăng' : (x.can_xh === 'giam' ? 'Trong nhịp giảm' : 'Mọi bối cảnh');
      const knObj = {'2025': s25, '2026': s26, '25_26': s2526};
      return `<div class="mng-card">
        <div class="mng-head">
          <div class="mng-svg">${mngVeSvg(x.ma)}</div>
          <div style="min-width:0;flex:1">
            <div class="mng-title">${esc(x.ten)}</div>
            <div class="mng-en">${esc(x.en)}</div>
            <div class="mng-tags">
              <span class="pill er">${x.so_nen} nến</span>
              <span class="pill in">${esc(x.ten_loai)}</span>
              <span class="pill">${esc(xhTag)}</span>
              ${tf !== '5m' ? mngBadgeNam(knObj, tf) : ''}
            </div>
          </div>
        </div>
        <div class="sm">${esc(x.y_nghia)}</div>
        ${x.vi_du ? mngVeBieuDoThucTe(x.vi_du, false, 134) : ''}
        <div class="mng-box">
          <div><b>Quy tắc:</b> ${esc(x.quy_tac)}</div>
          <div style="margin-top:4px"><b>Điểm vào (Short):</b> ${esc(x.diem_vao)}</div>
          <div style="margin-top:4px"><b>Cắt lỗ (SL):</b> ${esc(x.cat_lo)}</div>
          <div style="margin-top:4px;color:var(--mu)"><b>Thực chiến:</b> ${esc(x.luu_y)}</div>
        </div>
        ${tf !== '5m' ? mngVeO2Nam(s25, s26, s2526) : ''}
        <div class="mng-stat">
          <div><div class="k">Số lần (${esc(tf)})</div><div class="v">${sd ? sd.n.toLocaleString('vi-VN') : '—'}</div></div>
          <div><div class="k">Thắng sau phí</div><div class="v ${sd && sd.win>=55?'mng-ok':''}">${sd ? sd.win.toFixed(1)+'%' : '—'}</div></div>
          <div><div class="k">Sau phí 0,12%</div><div class="v ${sd ? mngClsNet(sd.net) : ''}">${sd ? mngFmtPt(sd.net) : '—'}</div></div>
          <div><div class="k">${sd && sd.pf !== undefined ? 'Profit Factor' : 'Trước phí'}</div><div class="v ${sd && sd.pf !== undefined ? (sd.pf>=1?'mng-ok':'mng-er') : (sd && sd.raw>0?'mng-ok':'mng-er')}">${sd ? (sd.pf !== undefined ? mngFmtPf(sd.pf) : mngFmtPt(sd.raw)) : '—'}</div></div>
        </div>
      </div>`;
    }).join('');
  }

  // Bang xep hang
  const rows = [...all].sort((a, b) => {
    const sa = mngLaySd(a, tf, ky) || {};
    const sb = mngLaySd(b, tf, ky) || {};
    let va, vb;
    if(mngSortCol === 'ten'){ va = a.ten; vb = b.ten; return mngSortDir * va.localeCompare(vb, 'vi'); }
    if(mngSortCol === 'so_nen'){ va = a.so_nen; vb = b.so_nen; }
    else{ va = sa[mngSortCol] ?? -9999; vb = sb[mngSortCol] ?? -9999; }
    return mngSortDir * (va - vb);
  });
  const moc = mngLayMoc(tf, ky);
  $('#mngMoc').innerHTML = moc ? `Mốc so sánh – vào lệnh Short ở <b>mọi nến</b> (${moc.n.toLocaleString('vi-VN')} lần): thắng sau phí <b>${moc.win==null?'—':moc.win.toFixed(1)+'%'}</b> · TB sau phí <b class="${mngClsNet(moc.net)}">${mngFmtPt(moc.net)}</b>. Mẫu hình chỉ có giá trị khi <b>hơn</b> mốc này.` : 'Chưa có mốc so sánh cho khung này.';
  $('#mngBang').innerHTML = rows.map(x => {
    const sd = mngLaySd(x, tf, ky);
    return `<tr>
      <td><b>${esc(x.ten)}</b><div class="sm mu">${esc(x.en)}</div></td>
      <td class="nowrap">${x.so_nen} nến</td>
      <td>${sd ? sd.n.toLocaleString('vi-VN') : '—'}</td>
      <td class="${sd && sd.win>=55?'mng-ok':''}"><b>${sd ? sd.win.toFixed(1)+'%' : '—'}</b></td>
      <td class="${sd && sd.raw>0?'mng-ok':'mng-er'}">${sd ? mngFmtPt(sd.raw) : '—'}</td>
      <td class="${sd ? mngClsNet(sd.net) : ''}"><b>${sd ? mngFmtPt(sd.net) : '—'}</b></td>
      <td class="${sd && sd.pf!==undefined?(sd.pf>=1?'mng-ok':'mng-er'):''}"><b>${sd && sd.pf!==undefined ? mngFmtPf(sd.pf) : '—'}</b></td>
      <td class="${sd && moc && moc.net!=null ? mngClsNet(sd.net - moc.net) : ''}">${sd && moc && moc.net!=null ? mngFmtPt(sd.net - moc.net) : '—'}</td>
      <td>${mngDanhGia(sd, moc)}</td>
    </tr>`;
  }).join('');
}

function mngSort(col){
  if(mngSortCol === col) mngSortDir = -mngSortDir;
  else { mngSortCol = col; mngSortDir = col === 'ten' ? 1 : -1; }
  mngVe();
}

function mngVeKnQuet(kn, tf){
  const box = (nhan, s) => {
    if(!s || !s.n) return `<div class="mng-yr-box"><div class="hd"><span>${nhan} (${esc(tf)})</span><span>n=0</span></div><div class="mu">Không xuất hiện</div></div>`;
    return `<div class="mng-yr-box"><div class="hd"><span>${nhan} (${esc(tf)})</span><span>n=${s.n}</span></div>` +
           `<div>Win <b>${s.win.toFixed(1)}%</b> · Sau phí <b class="${mngClsNet(s.net)}">${mngFmtPt(s.net)}</b> · PF <b class="${s.pf>=1?'mng-ok':'mng-er'}">${mngFmtPf(s.pf)}</b></div></div>`;
  };
  return `<div class="mng-yr-row">${box('Short BTC 2025', kn['2025'])}${box('Short BTC 2026', kn['2026'])}${box('Gộp 2025–2026', kn['25_26'])}</div>`;
}

async function mngQuet(){
  const btn = $('#mngScanBtn');
  const coin = $('#mngCoin').value || 'BTCUSDT';
  btn.disabled = true;
  $('#mngScanKq').innerHTML = '<div class="mu sm">Đang tải nến Binance và quét 18 mẫu hình nến giảm…</div>';
  try{
    const d = await api(`/api/mr/mau-nen-giam?lenh=quet&coin=${encodeURIComponent(coin)}&khung=${encodeURIComponent(mngScanTfVal)}`);
    $('#mngScanGio').textContent = `${d.symbol} · ${d.khung} · giá ${d.gia_hien_tai} · lúc ${d.gio}`;
    const ds = d.ket_qua || [];
    const htHtml = d.hien_tai ? mngVeKhoiHienTai(d.hien_tai, mngVeBieuDoThucTe, 'mau-nen-giam') : '';
    if(!ds.length){
      $('#mngScanKq').innerHTML = htHtml + `<div class="empty">Không có mẫu hình nến giảm nào trong ${d.so_nen_quet} nến đã đóng gần nhất của ${esc(d.symbol)} (${esc(d.khung)}).</div>`;
      return;
    }
    $('#mngScanKq').innerHTML = htHtml + '<div style="display:flex;flex-direction:column;gap:10px">' + ds.map(m => {
      const cls = m.trang_thai === 'xac_nhan' ? 'ok' : (m.trang_thai === 'phu_dinh' ? 'er' : 'wa');
      const kn = m.kiem_nghiem || {};
      return `<div class="mng-scan-item">
        <div class="mng-scan-top">
          <div style="display:flex;gap:10px;align-items:center">
            <div class="mng-svg" style="width:62px;height:48px">${mngVeSvg(m.ma)}</div>
            <div>
              <div><b>${esc(m.ten)}</b> <span class="sm mu">(${esc(m.en)} · ${m.so_nen} nến)</span></div>
              <div class="sm mu">Nến lúc ${esc(m.gio)} (cách ${m.cach_nen} nến) · Giá đóng: <b>${m.gia_dong}</b> · ${esc(m.xu_huong)}${m.vi_tri ? ' · ' + esc(m.vi_tri) : ''}</div>
              <div class="sm" style="margin-top:3px">${esc(m.y_nghia)}</div>
            </div>
          </div>
          <div style="display:flex;flex-direction:column;gap:5px;align-items:flex-end">
            <span class="pill ${cls}">${esc(m.ten_trang_thai)}</span>
            ${mngBadgeNam(kn, d.khung)}
          </div>
        </div>
        ${m.bieu_do ? mngVeBieuDoThucTe(m.bieu_do, false, 146) : ''}
        ${mngVeKnQuet(kn, d.khung)}
        <div class="mng-scan-act">
          <div><b>Điểm vào (Short):</b> ${esc(m.diem_vao)}</div>
          <div><b>Cắt lỗ (SL):</b> ${esc(m.cat_lo)} · <b>Lưu ý:</b> ${esc(m.luu_y)}</div>
        </div>
      </div>`;
    }).join('') + '</div>';
  }catch(e){
    $('#mngScanKq').innerHTML = `<div class="empty" style="color:var(--er)">${esc(e.message)}</div>`;
  }finally{
    btn.disabled = false;
  }
}

$('#mngKySeg').addEventListener('click', e => {
  const b = e.target.closest('button[data-ky]');
  if(!b) return;
  mngKy = b.dataset.ky;
  $$('#mngKySeg button').forEach(x => x.classList.toggle('on', x === b));
  mngCapNhatNutKhung();
  mngVe();
});
$('#mngTfSeg').addEventListener('click', e => {
  const b = e.target.closest('button[data-tf]');
  if(!b || b.disabled) return;
  mngTf = b.dataset.tf;
  $$('#mngTfSeg button').forEach(x => x.classList.toggle('on', x === b));
  mngVe();
});
$('#mngScanTf').addEventListener('click', e => {
  const b = e.target.closest('button[data-tf]');
  if(!b) return;
  mngScanTfVal = b.dataset.tf;
  $$('#mngScanTf button').forEach(x => x.classList.toggle('on', x === b));
});
$('#mngLoc').addEventListener('click', e => {
  const c = e.target.closest('.chip[data-loc]');
  if(!c) return;
  mngLocVal = c.dataset.loc;
  $$('#mngLoc .chip').forEach(x => x.classList.toggle('on', x === c));
  mngVe();
});
'''

TRANG = dict(
    ma='mau-nen-giam',
    ten='Mẫu hình nến giảm',
    icon=ICON,
    thu_tu=13,
    html=HTML,
    js=_nap_bd().JS_BIEU_DO_THUC_TE.replace('function veBieuDoNenThucTe', 'function mngVeBieuDoThucTe').replace('function veKhoiNenHienTai', 'function mngVeKhoiHienTai') + '\n' + JS,
    khi_mo='mngTai()',
    get={'du_lieu': api_du_lieu, 'quet': api_quet, 'ai_nhan_dinh': api_ai_nhan_dinh},
)
