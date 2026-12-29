# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG NGHIEN CUU CHUYEN SAU 18 MAU HINH NEN TANG (chi thu vien chuan)

Noi dung:
  1. Thu vien 18 mau hinh nen tang (1 nen, 2 nen, 3 nen, 5 nen) kem hinh ve SVG minh hoa,
     quy tac toan hoc theo ATR, tam ly cung cau, diem vao / cat lo (SL) / xac nhan & phu dinh.
  2. So lieu kiem thu lich su tren BTCUSDT that (doc reports/nghien_cuu/mau_hinh_nen.json cho 5m/15m/1h
     va tu dong do them khung 4h/1d tu data/btc.sqlite che do chi doc mode=ro, co cache theo mtime).
  3. Bo quet truc tiep (Live Scanner) cac mau hinh nen tang vua xuat hien tu Binance Spot.
  4. Bang xep hang so sanh va 5 nguyen tac thuc chien.
"""
import datetime, json, os, re, sqlite3, threading, time, urllib.error, urllib.request

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
ICON = SVG % '<path d="M5 19V9"/><rect x="3" y="11" width="4" height="5" rx="1"/><path d="M12 17V6"/><rect x="10" y="8" width="4" height="6" rx="1"/><path d="M19 14V4"/><rect x="17" y="6" width="4" height="5" rx="1"/><path d="M3 21h18"/>'

KHUNG_QUET = ('15m', '1h', '4h', '1d')
COINS_MAC_DINH = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'ZECUSDT', 'XRPUSDT', 'LINKUSDT', 'DOGEUSDT', 'AVAXUSDT', 'AAVEUSDT', 'NEARUSDT']

# Thong tin chuyen sau cho 18 mau hinh nen tang (khop ma trong giao_dien/mau_hinh_nen.py)
CHI_TIET_TANG = {
    'doji_chuon_chuon': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Thân ≤ 10% biên độ, râu dưới ≥ 60% biên độ, râu trên ≤ 10%, biên độ ≥ 0,3 ATR; sau nhịp giảm 5 nến ≥ 1 ATR.',
        diem_vao='Chờ nến sau đóng xanh vượt đỉnh nến Doji chuồn chuồn; tránh bắt trước khi đóng nến.',
        cat_lo='Đặt SL ngay dưới đáy râu dưới (cộng đệm 0,2–0,3 ATR).',
        luu_y='Độ tin cậy tăng mạnh khi xuất hiện sát hỗ trợ 24 nến hoặc đáy khung lớn kèm khối lượng cao.',
    ),
    'bua': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Râu dưới ≥ 2× thân, râu trên ≤ 25% biên độ, biên độ ≥ 0,3 ATR; sau nhịp giảm 5 nến ≥ 1 ATR.',
        diem_vao='Vào khi nến sau đóng vượt giá đóng của nến Búa (trạng thái Đã xác nhận).',
        cat_lo='Bắt buộc đặt SL dưới đáy râu nến Búa — số đo 1h cho thấy win cao (55%) nhưng thua lớn nếu không cắt lỗ.',
        luu_y='Không bắt dao rơi khi giá đang xả kèm khối lượng đột biến mà không có hỗ trợ rõ.',
    ),
    'bua_nguoc': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Râu trên ≥ 2× thân, râu dưới ≤ 25% biên độ, biên độ ≥ 0,3 ATR; sau nhịp giảm 5 nến ≥ 1 ATR.',
        diem_vao='Vào khi nến kế tiếp đóng xanh vượt thân (tốt nhất vượt nửa râu trên) của nến Búa ngược.',
        cat_lo='SL dưới đáy nến Búa ngược.',
        luu_y='Một trong những mẫu có tỷ lệ thắng ổn định nhất ở nhóm mẫu lớn trên 1h (~59,6% trên 584 lần).',
    ),
    'marubozu_tang': dict(
        loai='tiep_dien',
        ten_loai='Động lượng / Phá vỡ',
        quy_tac='Nến xanh thân ≥ 90% biên độ, biên độ ≥ 0,8 ATR, hầu như không có râu trên/dưới.',
        diem_vao='Tránh mua đuổi ngay giá đóng cửa; ưu tiên chờ giá hồi test lại 30–50% thân nến Marubozu.',
        cat_lo='SL dưới giá mở cửa (đáy) nến Marubozu.',
        luu_y='Mua đuổi ngay sau Marubozu có tỷ lệ thắng thấp (~48%) do dễ gặp nhịp chốt lời ngắn hạn.',
    ),
    'rau_duoi': dict(
        loai='dao_chieu',
        ten_loai='Rút chân (tín hiệu yếu)',
        quy_tac='Râu dưới ≥ 2× thân, râu trên ≤ 25% biên độ nhưng KHÔNG nằm ở cuối nhịp giảm rõ.',
        diem_vao='Không giao dịch độc lập; chỉ dùng làm yếu tố phụ khi giá chạm hỗ trợ ngang hoặc EMA.',
        cat_lo='SL dưới đáy râu nến.',
        luu_y='Rất nhiễu khi thị trường đi ngang; luôn cần xác nhận từ cấu trúc giá và khối lượng.',
    ),
    'nhan_chim_tang': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Nến 1 đỏ (thân ≥ 0,1 ATR), nến 2 xanh có thân lớn hơn và bao trọn thân nến 1; sau nhịp giảm ≥ 1 ATR.',
        diem_vao='Vào khi giá hồi về vùng 50% thân nến xanh hoặc phá nhẹ đỉnh nến 2 kèm xác nhận.',
        cat_lo='SL dưới đáy thấp nhất của cụm 2 nến.',
        luu_y='Hiệu quả cao hơn nhiều khi thân nến 2 có khối lượng gấp ≥ 1,5 lần TB20 và ở sát vùng hỗ trợ.',
    ),
    'harami_tang': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Nến 1 đỏ dài (≥ 0,6 ATR), nến 2 xanh thân nhỏ (≤ 50% thân nến 1) nằm gọn trong thân nến 1; sau nhịp giảm.',
        diem_vao='Điểm vào sát đáy khi nến 3 đóng vượt đỉnh nến 2 (chính là mẫu Ba nến trong tăng).',
        cat_lo='SL dưới đáy nến 1 (nến mẹ đỏ).',
        luu_y='Đứng top nhóm mẫu lớn trên 1h (win ~58,2% trên 397 lần) vì chưa bị đuổi giá xa đáy.',
    ),
    'xuyen_tang': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Nến 1 đỏ dài (≥ 0,6 ATR), nến 2 xanh mở sát/dưới giá đóng nến 1 và đóng cửa vượt quá 50% thân nến 1.',
        diem_vao='Vào khi nến 3 đóng cao hơn giá đóng nến 2, xác nhận phe mua giữ được thành quả.',
        cat_lo='SL dưới đáy thấp nhất của 2 nến.',
        luu_y='Nếu nến 2 chỉ đóng vừa qua 50% nhưng râu trên quá dài, lực bán phía trên vẫn còn mạnh.',
    ),
    'day_nhip': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Nến 1 đỏ, nến 2 xanh (thân đều ≥ 0,2 ATR) có đáy gần bằng nhau (chênh ≤ 0,1 ATR); sau nhịp giảm.',
        diem_vao='Vào sau khi nến 2 đóng xanh vững vàng hoặc khi nến 3 phá đỉnh nến 2.',
        cat_lo='SL ngay dưới vùng đáy kép của 2 nến.',
        luu_y='Tỷ lệ thắng tốt trên 1h (~55,3% trên 434 lần), rất phù hợp giao dịch tại vùng hỗ trợ cứng.',
    ),
    'outside_tang': dict(
        loai='tiep_dien',
        ten_loai='Động lượng / Phá vỡ',
        quy_tac='Nến 2 xanh (biên độ ≥ 0,8 ATR) quét cả đỉnh và đáy nến 1 rồi đóng cửa vượt đỉnh nến 1.',
        diem_vao='Chờ nhịp kéo ngược nhẹ (retest) quanh đỉnh nến 1 thay vì mua đuổi ngay đỉnh nến 2.',
        cat_lo='SL dưới đáy nến Outside Bar (hoặc dưới 50% thân nếu nến quá dài).',
        luu_y='Nến quá dài khiến khoảng cách SL rộng và dễ dính nhịp hồi kỹ thuật ngắn hạn.',
    ),
    'duong_sat_tang': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Hai nến thân dài ≥ 0,8 ATR (đỏ rồi xanh), thân chiếm ≥ 65% biên độ, tỷ lệ thân 0,75–1,33; sau nhịp giảm.',
        diem_vao='Vào khi nến xanh đóng cửa hoàn chỉnh hoặc retest nhẹ vùng nửa trên thân nến xanh.',
        cat_lo='SL dưới đáy cụm 2 nến.',
        luu_y='Hiếm gặp nhưng sắc nét: dẫn đầu lợi nhuận sau phí trên khung 1h (+0,221%, win 59,4% trên 32 lần).',
    ),
    'sao_mai': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Nến 1 đỏ dài (≥ 0,6 ATR) → nến 2 thân nhỏ (≤ 35% nến 1) ở vùng đáy → nến 3 xanh đóng vượt nửa thân nến 1.',
        diem_vao='Vào ngay khi nến 3 đóng cửa xác nhận hoặc chờ test lại 1/3 thân nến 3.',
        cat_lo='SL dưới đáy thấp nhất của nến giữa (nến 2).',
        luu_y='Cấu trúc 3 bước (bán mạnh → cân bằng → mua áp đảo) rất đáng tin cậy ở khung 1h, 4h, 1d.',
    ),
    'sao_mai_doji': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Giống Sao mai nhưng nến giữa là Doji (thân ≤ 10% biên độ), thể hiện sự cạn kiệt lực bán rõ rệt.',
        diem_vao='Vào khi nến 3 đóng cửa vượt quá 50% thân nến đỏ đầu tiên.',
        cat_lo='SL dưới đáy râu của nến Doji giữa.',
        luu_y='Đạt lợi nhuận dương sau phí trên khung 1h (+0,112%, win 54,1% trên 37 lần).',
    ),
    'ba_linh_trang': dict(
        loai='tiep_dien',
        ten_loai='Động lượng / Phá vỡ',
        quy_tac='3 nến xanh thân dài liên tiếp (≥ 0,5 ATR), râu trên ≤ 30% thân, mỗi nến mở trong thân trước và đóng cao hơn.',
        diem_vao='KHÔNG mua đuổi ngay cây thứ 3 (dễ chỉnh ngắn hạn); chờ 1–2 nến hồi nhẹ giữ trên đáy cây 2.',
        cat_lo='SL dưới đáy nến xanh đầu tiên hoặc đáy cây 2.',
        luu_y='Báo hiệu xu hướng trung hạn mạnh lên, nhưng vào ngay sau nến 3 chỉ đạt win ~43% trong 4 nến kế tiếp.',
    ),
    'ba_trong_tang': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Cụm Harami tăng (nến 1–2) kèm nến 3 xanh đóng cửa vượt giá mở của nến đỏ đầu tiên; sau nhịp giảm.',
        diem_vao='Vào khi nến 3 đóng cửa (mẫu đã tự chứa bước xác nhận).',
        cat_lo='SL dưới đáy nến 1.',
        luu_y='Đạt lợi nhuận dương sau phí trên 1h (+0,076% trên 34 lần) nhờ biên độ chạy tốt khi đúng hướng.',
    ),
    'ba_ngoai_tang': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Nhấn chìm tăng (nến 1–2) kèm nến 3 xanh đóng cao hơn giá đóng nến 2; sau nhịp giảm.',
        diem_vao='Vì giá đã đi xa 2 cây xanh liên tiếp, ưu tiên chờ nhịp test lại đỉnh nến 1 thay vì mua đuổi.',
        cat_lo='SL dưới đáy cụm nến 1–2.',
        luu_y='Xác nhận đảo chiều rõ nhưng điểm vào ngay sau nến 3 thường hơi trễ trên khung ngắn.',
    ),
    'fakey_tang': dict(
        loai='pha_vo',
        ten_loai='Bẫy giá / Phá giả',
        quy_tac='Inside Bar (nến 1–2, nến mẹ ≥ 0,6 ATR) rồi nến 3 quét râu thủng đáy nến 2 bẫy phe bán và rút chân đóng xanh ≥ giữa nến 2.',
        diem_vao='Vào khi nến 3 đóng xanh hoặc khi giá vượt đỉnh nến 2.',
        cat_lo='SL ngay dưới đáy râu quét của nến 3.',
        luu_y='Hiệu quả cao nhất khi xuất hiện ở biên dưới vùng tích lũy hoặc trùng hỗ trợ khung lớn (quét thanh khoản).',
    ),
    'ba_nhip_tang': dict(
        loai='tiep_dien',
        ten_loai='Tiếp diễn xu hướng tăng',
        quy_tac='Nến 1 xanh dài (≥ 0,8 ATR) → 3 nến nhỏ (thân ≤ 65% nến 1) điều chỉnh gọn trong biên nến 1 → nến 5 xanh (≥ 0,6 ATR) đóng phá đỉnh nến 1.',
        diem_vao='Vào theo đà phá vỡ khi nến 5 đóng cửa vượt đỉnh nến 1.',
        cat_lo='SL dưới đáy thấp nhất của 3 nến nghỉ giữa.',
        luu_y='Mẫu tiếp diễn kinh điển trong xu hướng tăng mạnh; dương nhẹ sau phí trên khung 1h (+0,009%, win 55,6%).',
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
    """Do lich su mau nen tang tren 4h va 1d tu data/btc.sqlite (mode=ro), cache theo mtime."""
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
                if MH.MAU[ma][2] != 1:
                    continue
                vao = nen[i + 1]['o']
                ra_gia = nen[i + MH.GIU]['c']
                if vao <= 0:
                    continue
                ret = (ra_gia - vao) / vao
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
        kq[tf] = {'so_nen': n_len, 'tat_ca': mau_out, 'moc': MH.moc_moi_nen(nen, MH.GIU, MH.PHI, 1)}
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
    """Kiem nghiem 18 mau nen tang tach rieng 2025, 2026 va gop 25_26 cho 15m/1h/4h/1d (chi doc mode=ro, cache theo mtime)."""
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
            mas = [ma for ma in MH.mau_tai(nen, i, atr) if MH.MAU[ma][2] == 1]
            if not mas:
                continue
            vao = nen[i + 1]['o']
            ra_gia = nen[i + MH.GIU]['c']
            if vao <= 0:
                continue
            raw = (ra_gia - vao) / vao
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
            kq[ky][tf] = {'so_nen': dem_nen[ky], 'mau': mau_out, 'moc': MH.moc_moi_nen(nen, MH.GIU, MH.PHI, 1, loc)}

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
    vd = BD.vi_du_thuc_te(GOC, huong=1)
    ds = []
    for ma, (ten, en, huong, so_nen, y_nghia, can_xh) in MH.MAU.items():
        if huong != 1:
            continue
        ct = CHI_TIET_TANG.get(ma, {})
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
            'ten_loai': ct.get('ten_loai', 'Đảo chiều đáy'),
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
                       'moc': obj.get('moc') or MH.moc_tu_thong_ke((obj.get('tat_ca') or {}).get('_moi_nen'), 1, tk['phi'])}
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
    tang = []
    for m in ds_all:
        if m.get('huong') != 1:
            continue
        i = m['i']
        c_nen = nen_dong[i]
        ma = m['ma']
        ct = CHI_TIET_TANG.get(ma, {})
        kn = {}
        for ky in ('2025', '2026', '25_26'):
            s = (((nam.get(ky) or {}).get(khung) or {}).get('mau') or {}).get(ma)
            if s:
                kn[ky] = s
        bd_cs = BD.cat_cua_so(nen_dong, i, m['so_nen'], truoc=10, sau=5, huong=1)
        if bd_cs:
            bd_cs['symbol'] = sym
            bd_cs['khung'] = khung
        tang.append({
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
    tang.sort(key=lambda x: (thu_tu_tt.get(x.get('trang_thai'), 9), x.get('cach_nen', 999)))
    tang = tang[:15]
    return {
        'symbol': sym,
        'khung': khung,
        'gia_hien_tai': nen[-1]['c'],
        'so_nen_quet': len(nen_dong),
        'hien_tai': BD.phan_tich_hien_tai(nen, khung, sym),
        'ket_qua': tang,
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
<section class="page" id="p-mau-nen-tang">
  <style>
    .mnt-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(340px,100%),1fr));gap:14px}
    .mnt-card{background:var(--card);border:1px solid var(--bd);border-radius:12px;padding:15px 16px;display:flex;flex-direction:column;gap:10px;box-shadow:var(--sh)}
    .mnt-head{display:flex;gap:12px;align-items:center}
    .mnt-svg{width:84px;height:64px;flex:none;background:var(--bg);border:1px solid var(--bd);border-radius:10px;display:grid;place-items:center;padding:4px}
    .mnt-svg svg{width:76px;height:56px}
    .mnt-title{font-weight:700;font-size:15px;line-height:1.25}
    .mnt-en{font-size:12px;color:var(--mu);margin-top:2px}
    .mnt-tags{display:flex;flex-wrap:wrap;gap:5px;margin-top:6px}
    .mnt-box{background:var(--bg);border-radius:8px;padding:9px 11px;font-size:12.5px;line-height:1.5}
    .mnt-box b{color:var(--fg)}
    .mnt-stat{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;text-align:center;border-top:1px dashed var(--bd);padding-top:10px;margin-top:auto}
    .mnt-stat div{background:var(--bg);border-radius:8px;padding:6px 4px}
    .mnt-stat .k{font-size:11px;color:var(--mu)}
    .mnt-stat .v{font-size:13.5px;font-weight:700;margin-top:2px}
    .mnt-ok{color:var(--ok)}.mnt-er{color:var(--er)}.mnt-wa{color:var(--wa)}
    .mnt-scan-item{display:flex;flex-direction:column;gap:8px;padding:12px 14px;border:1px solid var(--bd);border-radius:10px;background:var(--bg)}
    .mnt-scan-top{display:flex;gap:10px;align-items:flex-start;justify-content:space-between;flex-wrap:wrap}
    .mnt-yr-row{display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:6px;font-size:12px}
    .mnt-yr-box{background:var(--card);border:1px solid var(--bd);border-radius:8px;padding:6px 8px;line-height:1.45}
    .mnt-yr-box .hd{font-size:11px;color:var(--mu);font-weight:600;display:flex;justify-content:space-between}
    .mnt-scan-act{font-size:12px;line-height:1.45;color:var(--mu);background:var(--card);border-radius:8px;padding:7px 9px;border-left:3px solid var(--in)}
    .mnt-scan-act b{color:var(--fg)}
    .mnt-card-yr{display:grid;grid-template-columns:repeat(3,1fr);gap:5px;font-size:11.5px;border-top:1px dashed var(--bd);padding-top:8px}
    .mnt-card-yr>div{background:var(--bg);border-radius:7px;padding:5px 6px;line-height:1.35}
    .mnt-card-yr .y{font-weight:700;color:var(--mu);font-size:10.5px}
    .mnt-rules{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));gap:12px}
    .mnt-rule{background:var(--bg);border-left:3px solid var(--ok);border-radius:8px;padding:10px 12px;font-size:13px;line-height:1.5}
    .mnt-rule b{display:block;margin-bottom:4px;color:var(--fg)}
    .mnt-tbl th{cursor:pointer;user-select:none}
    .mnt-tbl th:hover{color:var(--fg)}
  </style>

  <div class="top">
    <div>
      <h1>Mẫu hình nến tăng (18 mẫu)</h1>
      <span class="sub">Nghiên cứu cấu tạo, tâm lý cung cầu, số liệu kiểm thử BTCUSDT thật và quét trực tiếp Binance</span>
    </div>
    <span class="sp"></span>
    <a id="mntPdfBtn" class="btn sm" style="text-decoration:none;display:none" href="/tai-pdf?tep=bao_cao_kiem_thu_40_mau_hinh_nen_200_trang.pdf" target="_blank" rel="noopener">Mở báo cáo 200 trang PDF</a>
    <button class="btn pri sm" onclick="mntTai()">Làm mới</button>
  </div>

  <div class="wrap">
    <!-- 4 the tong quan -->
    <div class="grid g4" style="margin-bottom:16px" id="mntStats">
      <div class="stat"><div class="l">Tổng mẫu nến tăng</div><div class="n" id="mntStTong">18</div><div class="sm mu">1n · 2n · 3n · 5n</div></div>
      <div class="stat"><div class="l">Thắng sau phí cao nhất</div><div class="n mnt-ok" id="mntStWin">—</div><div class="sm mu" id="mntStWinTen">—</div></div>
      <div class="stat"><div class="l">Lợi nhuận sau phí tốt nhất</div><div class="n" id="mntStNet">—</div><div class="sm mu" id="mntStNetTen">—</div></div>
      <div class="stat"><div class="l">Dữ liệu kiểm thử BTC</div><div class="n" id="mntStNen">—</div><div class="sm mu" id="mntStMeta">Giữ 4 nến · phí 0,12%</div></div>
    </div>

    <!-- Quet truc tiep Binance -->
    <div class="card">
      <h2>
        <span>Quét trực tiếp mẫu hình nến tăng (Binance live)</span>
        <span class="sp"></span>
        <span class="sm mu" id="mntScanGio"></span>
      </h2>
      <div class="row" style="margin-bottom:12px">
        <select id="mntCoin" style="width:170px"></select>
        <div class="seg" id="mntScanTf">
          <button data-tf="15m">15m</button>
          <button data-tf="1h" class="on">1h</button>
          <button data-tf="4h">4h</button>
          <button data-tf="1d">1d</button>
        </div>
        <button class="btn pri sm" id="mntScanBtn" onclick="mntQuet()">Quét ngay</button>
        <button class="btn sm" onclick="di('nen-truc-tiep')">Mở biểu đồ Nến &amp; AI</button>
      </div>
      <div id="mntScanKq"><div class="mu sm">Bấm <b>Quét ngay</b> để tìm các mẫu hình nến tăng vừa xuất hiện trên nến đã đóng gần nhất.</div></div>
    </div>

    <!-- Bo loc & Thu vien 18 mau -->
    <div class="card">
      <h2>
        <span>Thư viện 18 mẫu hình nến tăng &amp; số liệu kiểm chứng</span>
        <span class="sp"></span>
        <div class="seg" id="mntKySeg">
          <button data-ky="25_26" class="on">2025–2026</button>
          <button data-ky="2025">2025</button>
          <button data-ky="2026">2026</button>
          <button data-ky="all">Toàn lịch sử</button>
        </div>
        <div class="seg" id="mntTfSeg">
          <button data-tf="5m">5m</button>
          <button data-tf="15m">15m</button>
          <button data-tf="1h" class="on">1h</button>
          <button data-tf="4h">4h</button>
          <button data-tf="1d">1d</button>
        </div>
      </h2>
      <div class="row" style="margin-bottom:12px">
        <div class="chips" id="mntLoc">
          <span class="chip on" data-loc="all">Tất cả (18)</span>
          <span class="chip" data-loc="1">1 nến (5)</span>
          <span class="chip" data-loc="2">2 nến (6)</span>
          <span class="chip" data-loc="3">3 nến (6)</span>
          <span class="chip" data-loc="5">5 nến (1)</span>
          <span class="chip" data-loc="dao_chieu">Đảo chiều đáy</span>
          <span class="chip" data-loc="tiep_dien">Động lượng / Tiếp diễn</span>
          <span class="chip" data-loc="duong">Lãi dương sau phí</span>
        </div>
        <input id="mntTim" type="search" placeholder="Tìm nhanh (vd: búa, sao mai, harami, fakey…)" style="max-width:280px;margin-left:auto" oninput="mntVe()">
      </div>
      <div id="mntThuVien" class="mnt-grid"><div class="empty">Đang tải dữ liệu 18 mẫu hình nến tăng…</div></div>
    </div>

    <!-- Bang xep hang so sanh -->
    <div class="card">
      <h2>
        <span>Bảng xếp hạng 18 mẫu hình nến tăng (khung <span id="mntTblTf">1h</span> · <span id="mntTblKy">2025–2026</span>)</span>
        <span class="sp"></span>
        <span class="sm mu">Bấm tiêu đề cột để sắp xếp</span>
      </h2>
      <div class="sm" id="mntMoc" style="margin:0 0 8px;padding:8px 10px;background:var(--bg);border-radius:8px"></div>
      <div class="tblwrap">
        <table class="mnt-tbl">
          <thead>
            <tr>
              <th onclick="mntSort('ten')">Mẫu hình</th>
              <th onclick="mntSort('so_nen')">Số nến</th>
              <th onclick="mntSort('n')">Số lần</th>
              <th onclick="mntSort('win')">Thắng sau phí (%)</th>
              <th onclick="mntSort('raw')">Trước phí (%)</th>
              <th onclick="mntSort('net')">Sau phí 0,12% (%)</th>
              <th onclick="mntSort('pf')">PF</th>
              <th title="Lãi TB sau phí của mẫu trừ đi lãi TB sau phí khi vào lệnh ở mọi nến">Hơn mốc (điểm %)</th>
              <th>Đánh giá nhanh</th>
            </tr>
          </thead>
          <tbody id="mntBang"></tbody>
        </table>
      </div>
    </div>

    <!-- 5 nguyen tac thuc chien -->
    <div class="card">
      <h2>5 nguyên tắc thực chiến rút ra từ dữ liệu lịch sử BTC</h2>
      <div class="mnt-rules">
        <div class="mnt-rule"><b>1. Tránh đánh đơn lẻ ở khung 5m / 15m</b>Toàn bộ 18 mẫu nến tăng ở 5m và 15m đều âm sau phí 0,12% vì biên độ 4 nến quá hẹp. Hãy ưu tiên khung 1h, 4h, 1d.</div>
        <div class="mnt-rule"><b>2. Ưu tiên mẫu nén sát đáy</b>Búa ngược, Harami tăng, Đáy nhíp có tỷ lệ thắng ổn định hơn nhóm đuổi giá vì điểm vào gần vùng hỗ trợ.</div>
        <div class="mnt-rule"><b>3. Tránh FOMO theo mẫu đã chạy xa</b>Ba chàng lính trắng, Marubozu tăng, Outside Bar tăng dễ gặp nhịp chốt lời ngay sau khi hình thành; nên chờ nhịp hồi test lại.</div>
        <div class="mnt-rule"><b>4. Bắt buộc cắt lỗ dưới đáy mẫu</b>Nến Búa có tỷ lệ thắng cao (~55% trên 1h) nhưng vẫn lỗ trung bình nếu gặp cú sập mạnh — luôn đặt SL dưới râu dưới.</div>
        <div class="mnt-rule"><b>5. Luôn chờ xác nhận &amp; hội tụ 4 lớp</b>Chỉ ưu tiên khi: sát hỗ trợ 24 nến + nến sau đóng vượt giá đóng mẫu + Vol ≥ 1,5× TB20 + RSI chưa quá mua (&lt; 70).</div>
      </div>
      <div class="hint" id="mntMienTru" style="margin-top:10px"></div>
    </div>
  </div>
</section>
'''

JS = r'''
let mntData = null;
let mntTf = '1h';
let mntKy = '25_26';
let mntScanTfVal = '1h';
let mntLocVal = 'all';
let mntSortCol = 'net';
let mntSortDir = -1;
const MNT_TEN_KY = {'25_26': '2025–2026', '2025': 'Năm 2025', '2026': 'Năm 2026', 'all': 'Toàn lịch sử'};

function mntSvgCandle(x, o, h, l, c, w){
  const up = c <= o; // toa do SVG: y nho hon la gia cao hon
  const col = up ? '#1f8a56' : '#c0392b';
  const top = Math.min(o, c), bot = Math.max(o, c);
  const bh = Math.max(bot - top, 2);
  return `<line x1="${x}" y1="${h}" x2="${x}" y2="${l}" stroke="${col}" stroke-width="1.8"/>` +
         `<rect x="${x - w/2}" y="${top}" width="${w}" height="${bh}" rx="1.2" fill="${col}"/>`;
}

function mntVeSvg(ma){
  // toa do viewBox 0 0 80 56 (y=6 la cao, y=50 la thap)
  const C = mntSvgCandle;
  const arr = '<path d="M5 10 L15 24" stroke="#93a0b2" stroke-width="1.3" stroke-dasharray="2,2"/>';
  const map = {
    doji_chuon_chuon: arr + C(44, 15, 13, 49, 14, 14),
    bua:              arr + C(44, 21, 13, 49, 15, 13),
    bua_nguoc:        arr + C(44, 46, 10, 49, 39, 13),
    marubozu_tang:    C(40, 47, 47, 10, 10, 15),
    rau_duoi:         C(40, 22, 14, 48, 17, 13),
    nhan_chim_tang:   arr + C(32, 22, 18, 40, 35, 11) + C(50, 41, 10, 45, 13, 13),
    harami_tang:      arr + C(31, 11, 8, 48, 45, 13) + C(50, 34, 21, 38, 24, 10),
    xuyen_tang:       arr + C(31, 12, 9, 44, 41, 12) + C(50, 46, 18, 49, 22, 12),
    day_nhip:         arr + C(31, 15, 12, 47, 42, 11) + C(50, 42, 14, 47, 18, 11),
    outside_tang:     C(30, 23, 19, 38, 34, 10) + C(50, 42, 8, 48, 11, 13),
    duong_sat_tang:   arr + C(30, 11, 9, 47, 45, 12) + C(51, 45, 9, 47, 11, 12),
    sao_mai:          arr + C(22, 12, 9, 40, 37, 10) + C(40, 44, 37, 49, 41, 9) + C(58, 39, 13, 42, 16, 10),
    sao_mai_doji:     arr + C(22, 12, 9, 40, 37, 10) + C(40, 44, 38, 49, 43.5, 10) + C(58, 39, 13, 42, 16, 10),
    ba_linh_trang:    C(20, 48, 33, 50, 35, 10) + C(40, 39, 21, 42, 23, 10) + C(60, 27, 9, 30, 11, 10),
    ba_trong_tang:    arr + C(22, 14, 11, 46, 43, 10) + C(40, 35, 23, 38, 26, 9) + C(58, 26, 8, 29, 10, 10),
    ba_ngoai_tang:    arr + C(22, 25, 22, 41, 38, 9) + C(40, 42, 18, 45, 20, 10) + C(58, 22, 8, 25, 10, 10),
    fakey_tang:       C(22, 15, 12, 40, 37, 10) + C(40, 33, 21, 37, 25, 9) + C(58, 36, 14, 49, 18, 10),
    ba_nhip_tang:     C(12, 46, 15, 48, 18, 8) + C(26, 22, 19, 31, 28, 7) + C(39, 27, 24, 36, 33, 7) + C(52, 32, 29, 41, 38, 7) + C(67, 36, 8, 40, 10, 9),
  };
  return `<svg viewBox="0 0 80 56" xmlns="http://www.w3.org/2000/svg">${map[ma] || C(40, 40, 12, 48, 16, 14)}</svg>`;
}

function mntFmtPt(v){
  if(v === null || v === undefined) return '—';
  return (v > 0 ? '+' : '') + Number(v).toFixed(3) + '%';
}

function mntClsNet(v){
  if(v === null || v === undefined) return '';
  return v > 0 ? 'mnt-ok' : (v > -0.06 ? 'mnt-wa' : 'mnt-er');
}

function mntDanhGia(sd, moc){
  if(!sd || !sd.n) return '<span class="pill">Chưa có số liệu</span>';
  const hon = moc && moc.net != null ? sd.net - moc.net : null;
  if(sd.net > 0 && hon !== null && hon <= 0) return '<span class="pill wa">Dương nhưng KHÔNG hơn vào lệnh bất kỳ</span>';
  if(sd.net > 0 && sd.n >= 100) return '<span class="pill ok">Có lợi thế (đủ mẫu)</span>';
  if(sd.net > 0) return '<span class="pill ok">Dương sau phí (ít mẫu)</span>';
  if(hon !== null && hon > 0) return '<span class="pill in">Hơn mốc nhưng vẫn âm sau phí</span>';
  return '<span class="pill er">Âm sau phí nếu đánh đơn lẻ</span>';
}
function mntLayMoc(tf, ky){
  const km = mntLayKhungMap(ky);
  return km && km[tf] ? (km[tf].moc || null) : null;
}

function mntLaySd(x, tf, ky){
  const k = ky || mntKy;
  if(k === 'all') return (x.so_do || {})[tf] || null;
  return ((x.so_do_nam || {})[k] || {})[tf] || null;
}

function mntLayKhungMap(ky){
  if(!mntData) return {};
  const k = ky || mntKy;
  if(k === 'all') return mntData.khung || {};
  return (mntData.khung_nam || {})[k] || {};
}

function mntFmtPf(v){
  if(v === null || v === undefined) return '—';
  return Number(v) >= 9.9 ? '9.9+' : Number(v).toFixed(2);
}

function mntBadgeNam(kn, tf){
  if(!kn) return '';
  const a = kn['2025'], b = kn['2026'], c = kn['25_26'];
  if(!c || !c.n) return '<span class="pill">Chưa có mẫu 2025–2026</span>';
  const moc = tf ? mntLayMoc(tf, '25_26') : null;
  if(moc && moc.net != null && c.net <= moc.net) return '<span class="pill wa">25–26 không hơn vào lệnh bất kỳ (' + mntFmtPt(c.net) + ' vs ' + mntFmtPt(moc.net) + ')</span>';
  if(a && b && a.net > 0 && b.net > 0) return '<span class="pill ok">Dương cả 2025 &amp; 2026</span>';
  if(c.net > 0) return '<span class="pill ok">Gộp 25–26 dương (' + mntFmtPt(c.net) + ')</span>';
  return '<span class="pill er">Âm sau phí 25–26 (' + mntFmtPt(c.net) + ')</span>';
}

function mntVeO2Nam(s25, s26, sAll){
  const cell = (nhan, s) => {
    if(!s || !s.n) return `<div><div class="y">${nhan}</div><div class="mu">n=0</div></div>`;
    return `<div><div class="y">${nhan} (n=${s.n})</div><div>Win <b>${s.win.toFixed(1)}%</b></div><div class="${mntClsNet(s.net)}"><b>${mntFmtPt(s.net)}</b> · PF ${mntFmtPf(s.pf)}</div></div>`;
  };
  return `<div class="mnt-card-yr">${cell('2025', s25)}${cell('2026', s26)}${cell('Gộp 25–26', sAll)}</div>`;
}

function mntCapNhatNutKhung(){
  if(!mntData) return;
  const km = mntLayKhungMap(mntKy);
  $$('#mntTfSeg button').forEach(b => {
    const has = !!(km && km[b.dataset.tf] && km[b.dataset.tf].so_nen > 0);
    b.disabled = !has;
    b.title = has ? ('Số nến: ' + km[b.dataset.tf].so_nen) : 'Chưa có dữ liệu khung này ở giai đoạn đang chọn';
  });
  if(!km[mntTf] || !km[mntTf].so_nen){
    mntTf = Object.keys(km).find(k => km[k] && km[k].so_nen > 0) || '1h';
    $$('#mntTfSeg button').forEach(b => b.classList.toggle('on', b.dataset.tf === mntTf));
  }
}

async function mntTai(){
  try{
    const d = await api('/api/mr/mau-nen-tang?lenh=du_lieu');
    mntData = d;
    if(d.co_pdf_200) $('#mntPdfBtn').style.display = '';
    $('#mntMienTru').textContent = (d.mien_tru || '') + ' Quy tắc đo: vào giá mở nến sau mẫu, giữ ' + d.meta.giu + ' nến, phí + trượt giá khứ hồi ' + d.meta.phi_pt + '%.';
    const sel = $('#mntCoin');
    if(!sel.options.length){
      sel.innerHTML = (d.coins || ['BTCUSDT']).map(s => `<option value="${esc(s)}">${esc(s.replace('USDT',''))} / USDT</option>`).join('');
    }
    mntCapNhatNutKhung();
    mntVe();
  }catch(e){
    $('#mntThuVien').innerHTML = `<div class="empty" style="color:var(--er)">${esc(e.message)}</div>`;
  }
}

function mntVe(){
  if(!mntData) return;
  const all = mntData.mau || [];
  const tf = mntTf;
  const ky = mntKy;
  const tenKy = MNT_TEN_KY[ky] || ky;
  $('#mntTblTf').textContent = tf;
  $('#mntTblKy').textContent = tenKy;
  const kInfo = mntLayKhungMap(ky)[tf] || {};
  $('#mntStTong').textContent = all.length;
  $('#mntStNen').textContent = kInfo.so_nen ? Number(kInfo.so_nen).toLocaleString('vi-VN') : '—';
  $('#mntStMeta').textContent = `BTCUSDT ${tf} (${tenKy}) · giữ ${mntData.meta.giu}n · phí ${mntData.meta.phi_pt}%`;

  let bestW = null, bestN = null;
  all.forEach(x => {
    const sd = mntLaySd(x, tf, ky);
    if(!sd || !sd.n) return;
    if(!bestW || sd.win > bestW.sd.win) bestW = {x, sd};
    if(!bestN || sd.net > bestN.sd.net) bestN = {x, sd};
  });
  $('#mntStWin').textContent = bestW ? (bestW.sd.win.toFixed(1) + '%') : '—';
  $('#mntStWinTen').textContent = bestW ? `${bestW.x.ten} (n=${bestW.sd.n})` : '—';
  const netEl = $('#mntStNet');
  netEl.textContent = bestN ? mntFmtPt(bestN.sd.net) : '—';
  netEl.className = 'n ' + (bestN ? mntClsNet(bestN.sd.net) : '');
  $('#mntStNetTen').textContent = bestN ? `${bestN.x.ten} (n=${bestN.sd.n})` : '—';

  const q = ($('#mntTim').value || '').trim().toLowerCase();
  const ds = all.filter(x => {
    const sd = mntLaySd(x, tf, ky);
    if(mntLocVal === '1' || mntLocVal === '2' || mntLocVal === '3' || mntLocVal === '5'){
      if(String(x.so_nen) !== mntLocVal) return false;
    }else if(mntLocVal === 'dao_chieu'){
      if(x.loai !== 'dao_chieu') return false;
    }else if(mntLocVal === 'tiep_dien'){
      if(x.loai !== 'tiep_dien' && x.loai !== 'pha_vo') return false;
    }else if(mntLocVal === 'duong'){
      if(!sd || sd.net <= 0) return false;
    }
    if(q){
      const hay = (x.ten + ' ' + x.en + ' ' + x.y_nghia + ' ' + x.ten_loai).toLowerCase();
      if(!hay.includes(q)) return false;
    }
    return true;
  });

  if(!ds.length){
    $('#mntThuVien').innerHTML = '<div class="empty">Không có mẫu hình nến tăng nào khớp bộ lọc hiện tại.</div>';
  }else{
    $('#mntThuVien').innerHTML = ds.map(x => {
      const sd = mntLaySd(x, tf, ky);
      const s25 = mntLaySd(x, tf, '2025');
      const s26 = mntLaySd(x, tf, '2026');
      const s2526 = mntLaySd(x, tf, '25_26');
      const xhTag = x.can_xh === 'giam' ? 'Cần sau nhịp giảm' : (x.can_xh === 'tang' ? 'Trong nhịp tăng' : 'Mọi bối cảnh');
      const knObj = {'2025': s25, '2026': s26, '25_26': s2526};
      return `<div class="mnt-card">
        <div class="mnt-head">
          <div class="mnt-svg">${mntVeSvg(x.ma)}</div>
          <div style="min-width:0;flex:1">
            <div class="mnt-title">${esc(x.ten)}</div>
            <div class="mnt-en">${esc(x.en)}</div>
            <div class="mnt-tags">
              <span class="pill ok">${x.so_nen} nến</span>
              <span class="pill in">${esc(x.ten_loai)}</span>
              <span class="pill">${esc(xhTag)}</span>
              ${tf !== '5m' ? mntBadgeNam(knObj, tf) : ''}
            </div>
          </div>
        </div>
        <div class="sm">${esc(x.y_nghia)}</div>
        ${x.vi_du ? mntVeBieuDoThucTe(x.vi_du, true, 134) : ''}
        <div class="mnt-box">
          <div><b>Quy tắc:</b> ${esc(x.quy_tac)}</div>
          <div style="margin-top:4px"><b>Điểm vào:</b> ${esc(x.diem_vao)}</div>
          <div style="margin-top:4px"><b>Cắt lỗ (SL):</b> ${esc(x.cat_lo)}</div>
          <div style="margin-top:4px;color:var(--mu)"><b>Thực chiến:</b> ${esc(x.luu_y)}</div>
        </div>
        ${tf !== '5m' ? mntVeO2Nam(s25, s26, s2526) : ''}
        <div class="mnt-stat">
          <div><div class="k">Số lần (${esc(tf)})</div><div class="v">${sd ? sd.n.toLocaleString('vi-VN') : '—'}</div></div>
          <div><div class="k">Thắng sau phí</div><div class="v ${sd && sd.win>=55?'mnt-ok':''}">${sd ? sd.win.toFixed(1)+'%' : '—'}</div></div>
          <div><div class="k">Sau phí 0,12%</div><div class="v ${sd ? mntClsNet(sd.net) : ''}">${sd ? mntFmtPt(sd.net) : '—'}</div></div>
          <div><div class="k">${sd && sd.pf !== undefined ? 'Profit Factor' : 'Trước phí'}</div><div class="v ${sd && sd.pf !== undefined ? (sd.pf>=1?'mnt-ok':'mnt-er') : (sd && sd.raw>0?'mnt-ok':'mnt-er')}">${sd ? (sd.pf !== undefined ? mntFmtPf(sd.pf) : mntFmtPt(sd.raw)) : '—'}</div></div>
        </div>
      </div>`;
    }).join('');
  }

  // Bang xep hang
  const rows = [...all].sort((a, b) => {
    const sa = mntLaySd(a, tf, ky) || {};
    const sb = mntLaySd(b, tf, ky) || {};
    let va, vb;
    if(mntSortCol === 'ten'){ va = a.ten; vb = b.ten; return mntSortDir * va.localeCompare(vb, 'vi'); }
    if(mntSortCol === 'so_nen'){ va = a.so_nen; vb = b.so_nen; }
    else{ va = sa[mntSortCol] ?? -9999; vb = sb[mntSortCol] ?? -9999; }
    return mntSortDir * (va - vb);
  });
  const moc = mntLayMoc(tf, ky);
  $('#mntMoc').innerHTML = moc ? `Mốc so sánh – vào lệnh Long ở <b>mọi nến</b> (${moc.n.toLocaleString('vi-VN')} lần): thắng sau phí <b>${moc.win==null?'—':moc.win.toFixed(1)+'%'}</b> · TB sau phí <b class="${mntClsNet(moc.net)}">${mntFmtPt(moc.net)}</b>. Mẫu hình chỉ có giá trị khi <b>hơn</b> mốc này.` : 'Chưa có mốc so sánh cho khung này.';
  $('#mntBang').innerHTML = rows.map(x => {
    const sd = mntLaySd(x, tf, ky);
    return `<tr>
      <td><b>${esc(x.ten)}</b><div class="sm mu">${esc(x.en)}</div></td>
      <td class="nowrap">${x.so_nen} nến</td>
      <td>${sd ? sd.n.toLocaleString('vi-VN') : '—'}</td>
      <td class="${sd && sd.win>=55?'mnt-ok':''}"><b>${sd ? sd.win.toFixed(1)+'%' : '—'}</b></td>
      <td class="${sd && sd.raw>0?'mnt-ok':'mnt-er'}">${sd ? mntFmtPt(sd.raw) : '—'}</td>
      <td class="${sd ? mntClsNet(sd.net) : ''}"><b>${sd ? mntFmtPt(sd.net) : '—'}</b></td>
      <td class="${sd && sd.pf!==undefined?(sd.pf>=1?'mnt-ok':'mnt-er'):''}"><b>${sd && sd.pf!==undefined ? mntFmtPf(sd.pf) : '—'}</b></td>
      <td class="${sd && moc && moc.net!=null ? mntClsNet(sd.net - moc.net) : ''}">${sd && moc && moc.net!=null ? mntFmtPt(sd.net - moc.net) : '—'}</td>
      <td>${mntDanhGia(sd, moc)}</td>
    </tr>`;
  }).join('');
}

function mntSort(col){
  if(mntSortCol === col) mntSortDir = -mntSortDir;
  else { mntSortCol = col; mntSortDir = col === 'ten' ? 1 : -1; }
  mntVe();
}

function mntVeKnQuet(kn, tf){
  const box = (nhan, s) => {
    if(!s || !s.n) return `<div class="mnt-yr-box"><div class="hd"><span>${nhan} (${esc(tf)})</span><span>n=0</span></div><div class="mu">Không xuất hiện</div></div>`;
    return `<div class="mnt-yr-box"><div class="hd"><span>${nhan} (${esc(tf)})</span><span>n=${s.n}</span></div>` +
           `<div>Win <b>${s.win.toFixed(1)}%</b> · Sau phí <b class="${mntClsNet(s.net)}">${mntFmtPt(s.net)}</b> · PF <b class="${s.pf>=1?'mnt-ok':'mnt-er'}">${mntFmtPf(s.pf)}</b></div></div>`;
  };
  return `<div class="mnt-yr-row">${box('BTC 2025', kn['2025'])}${box('BTC 2026', kn['2026'])}${box('Gộp 2025–2026', kn['25_26'])}</div>`;
}

async function mntQuet(){
  const btn = $('#mntScanBtn');
  const coin = $('#mntCoin').value || 'BTCUSDT';
  btn.disabled = true;
  $('#mntScanKq').innerHTML = '<div class="mu sm">Đang tải nến Binance và quét 18 mẫu hình nến tăng…</div>';
  try{
    const d = await api(`/api/mr/mau-nen-tang?lenh=quet&coin=${encodeURIComponent(coin)}&khung=${encodeURIComponent(mntScanTfVal)}`);
    $('#mntScanGio').textContent = `${d.symbol} · ${d.khung} · giá ${d.gia_hien_tai} · lúc ${d.gio}`;
    const ds = d.ket_qua || [];
    const htHtml = d.hien_tai ? mntVeKhoiHienTai(d.hien_tai, mntVeBieuDoThucTe, 'mau-nen-tang') : '';
    if(!ds.length){
      $('#mntScanKq').innerHTML = htHtml + `<div class="empty">Không có mẫu hình nến tăng nào trong ${d.so_nen_quet} nến đã đóng gần nhất của ${esc(d.symbol)} (${esc(d.khung)}).</div>`;
      return;
    }
    $('#mntScanKq').innerHTML = htHtml + '<div style="display:flex;flex-direction:column;gap:10px">' + ds.map(m => {
      const cls = m.trang_thai === 'xac_nhan' ? 'ok' : (m.trang_thai === 'phu_dinh' ? 'er' : 'wa');
      const kn = m.kiem_nghiem || {};
      return `<div class="mnt-scan-item">
        <div class="mnt-scan-top">
          <div style="display:flex;gap:10px;align-items:center">
            <div class="mnt-svg" style="width:62px;height:48px">${mntVeSvg(m.ma)}</div>
            <div>
              <div><b>${esc(m.ten)}</b> <span class="sm mu">(${esc(m.en)} · ${m.so_nen} nến)</span></div>
              <div class="sm mu">Nến lúc ${esc(m.gio)} (cách ${m.cach_nen} nến) · Giá đóng: <b>${m.gia_dong}</b> · ${esc(m.xu_huong)}${m.vi_tri ? ' · ' + esc(m.vi_tri) : ''}</div>
              <div class="sm" style="margin-top:3px">${esc(m.y_nghia)}</div>
            </div>
          </div>
          <div style="display:flex;flex-direction:column;gap:5px;align-items:flex-end">
            <span class="pill ${cls}">${esc(m.ten_trang_thai)}</span>
            ${mntBadgeNam(kn, d.khung)}
          </div>
        </div>
        ${m.bieu_do ? mntVeBieuDoThucTe(m.bieu_do, true, 146) : ''}
        ${mntVeKnQuet(kn, d.khung)}
        <div class="mnt-scan-act">
          <div><b>Điểm vào:</b> ${esc(m.diem_vao)}</div>
          <div><b>Cắt lỗ (SL):</b> ${esc(m.cat_lo)} · <b>Lưu ý:</b> ${esc(m.luu_y)}</div>
        </div>
      </div>`;
    }).join('') + '</div>';
  }catch(e){
    $('#mntScanKq').innerHTML = `<div class="empty" style="color:var(--er)">${esc(e.message)}</div>`;
  }finally{
    btn.disabled = false;
  }
}

$('#mntKySeg').addEventListener('click', e => {
  const b = e.target.closest('button[data-ky]');
  if(!b) return;
  mntKy = b.dataset.ky;
  $$('#mntKySeg button').forEach(x => x.classList.toggle('on', x === b));
  mntCapNhatNutKhung();
  mntVe();
});
$('#mntTfSeg').addEventListener('click', e => {
  const b = e.target.closest('button[data-tf]');
  if(!b || b.disabled) return;
  mntTf = b.dataset.tf;
  $$('#mntTfSeg button').forEach(x => x.classList.toggle('on', x === b));
  mntVe();
});
$('#mntScanTf').addEventListener('click', e => {
  const b = e.target.closest('button[data-tf]');
  if(!b) return;
  mntScanTfVal = b.dataset.tf;
  $$('#mntScanTf button').forEach(x => x.classList.toggle('on', x === b));
});
$('#mntLoc').addEventListener('click', e => {
  const c = e.target.closest('.chip[data-loc]');
  if(!c) return;
  mntLocVal = c.dataset.loc;
  $$('#mntLoc .chip').forEach(x => x.classList.toggle('on', x === c));
  mntVe();
});
'''

TRANG = dict(
    ma='mau-nen-tang',
    ten='Mẫu hình nến tăng',
    icon=ICON,
    thu_tu=12,
    html=HTML,
    js=_nap_bd().JS_BIEU_DO_THUC_TE.replace('function veBieuDoNenThucTe', 'function mntVeBieuDoThucTe').replace('function veKhoiNenHienTai', 'function mntVeKhoiHienTai') + '\n' + JS,
    khi_mo='mntTai()',
    get={'du_lieu': api_du_lieu, 'quet': api_quet, 'ai_nhan_dinh': api_ai_nhan_dinh},
)
