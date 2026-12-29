# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG KHANG CU & HO TRO DA KHUNG THOI GIAN & DA PHUONG PHAP (chi thu vien chuan)

6 phuong phap tinh Khang cu / Ho tro tren 5 khung thoi gian (15m, 1h, 4h, 1d, 1w):
  1. Dinh / Day cau truc (Swing High / Swing Low - Fractal, gom cum & dem so lan cham)
  2. Diem xoay Pivot Points (Classic & Fibonacci Pivot: P, R1-R3, S1-S3)
  3. Thoai lui Fibonacci (23.6%, 38.2%, 50%, 61.8%, 78.6% tren song lon gan nhat)
  4. Ho so khoi luong (Volume Profile: POC, VAH, VAL, High Volume Nodes)
  5. Dong (EMA 20 / 50 / 100 / 200 & Bollinger Bands 20,2)
  6. Moc so tron tam ly (Psychological Round Numbers tu dong theo tam gia)
+ Tu dong tim Vung Hop Luu (Confluence Zones: noi nhieu phuong phap trung nhau)
+ Quet song song 5 khung (15m / 1h / 4h / 1d / 1w) tu Binance Spot live.
"""
from concurrent.futures import ThreadPoolExecutor
import json, math, os, re, time, urllib.error, urllib.request

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
ICON = SVG % '<path d="M3 6h18"/><path d="M3 18h18"/><path d="M5 14l4-4 3 3 7-7"/>'

KHUNG_HOP_LE = ('15m', '1h', '4h', '1d', '1w')
COINS_MAC_DINH = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'ZECUSDT', 'XRPUSDT', 'LINKUSDT', 'DOGEUSDT', 'AVAXUSDT', 'AAVEUSDT', 'NEARUSDT']

MO_TA_PP = [
    dict(
        ma='swing', ten='1. Đỉnh / Đáy cấu trúc (Swing Fractal)',
        cong_thuc='Tìm đỉnh cao hơn (hoặc đáy thấp hơn) k nến hai bên, gom các mốc cách nhau ≤ 0,4×ATR và đếm số lần chạm.',
        uu='Phản ánh đúng vùng giá thực tế nơi phe mua/bán từng đảo chiều mạnh; số lần chạm càng nhiều vùng càng cứng.',
        nhuoc='Có độ trễ nhỏ sau khi hình thành đỉnh/đáy; dễ bị quét râu nhẹ (stop-hunt) quanh biên.',
        dung_khi='Làm nền tảng chính trên mọi khung (đặc biệt 1h, 4h, 1d, 1w).',
    ),
    dict(
        ma='pivot', ten='2. Điểm xoay Pivot Points (Classic & Fibo)',
        cong_thuc='P = (H + L + C)/3 từ phiên/nến chuẩn trước; R1 = 2P−L, S1 = 2P−H, R2 = P+(H−L), S2 = P−(H−L)...',
        uu='Khách quan tuyệt đối (mọi trader & bot đều nhìn cùng 1 con số), cập nhật rõ ràng theo từng phiên.',
        nhuoc='Kém hiệu quả hơn khi thị trường đang chạy xu hướng 1 chiều quá mạnh (breakout liên tục).',
        dung_khi='Rất hiệu quả cho giao dịch trong ngày (15m, 1h) và tìm mốc chốt lời ngắn hạn.',
    ),
    dict(
        ma='fibo', ten='3. Thoái lui Fibonacci (Retracement)',
        cong_thuc='Đo biên độ sóng lớn gần nhất [Đáy → Đỉnh] rồi chiếu các tỷ lệ vàng 23,6% · 38,2% · 50% · 61,8% · 78,6%.',
        uu='Xác định chính xác vùng hồi tiềm năng trong xu hướng (đặc biệt vùng 50% – 61,8% là "vùng vàng").',
        nhuoc='Phụ thuộc vào cách chọn đỉnh/đáy sóng; không nên dùng đơn lẻ khi thị trường đi ngang hẹp.',
        dung_khi='Canh mua khi giá hồi trong xu hướng tăng hoặc canh bán hồi trong xu hướng giảm (4h, 1d).',
    ),
    dict(
        ma='vp', ten='4. Hồ sơ khối lượng (Volume Profile – POC / VAH / VAL)',
        cong_thuc='Cộng dồn khối lượng giao dịch theo từng mức giá: POC (dày nhất), VAH/VAL (biên vùng chứa 70% khối lượng).',
        uu='Cho biết chính xác nơi dòng tiền lớn đã khớp lệnh nhiều nhất — giá thường bị hút về POC hoặc bật mạnh ở VAH/VAL.',
        nhuoc='Chỉ phản ánh khối lượng sàn Binance Spot (không gồm OTC); vùng giá mới phá đỉnh chưa có lịch sử volume.',
        dung_khi='Cực mạnh khi thị trường đi ngang tích lũy/phân phối hoặc tìm vùng đỡ giá khi sập mạnh.',
    ),
    dict(
        ma='dong', ten='5. Kháng cự / Hỗ trợ động (EMA 20/50/200 & Bollinger)',
        cong_thuc='Đường trung bình hàm mũ EMA(20, 50, 100, 200) và dải Bollinger Bands (SMA20 ± 2σ).',
        uu='Tự di chuyển theo xu hướng giá; EMA20/50 đỡ giá rất tốt trong uptrend và chặn hồi rất chặt trong downtrend.',
        nhuoc='Khi thị trường đi ngang (sideway), giá cắt qua cắt lại EMA liên tục gây tín hiệu nhiễu.',
        dung_khi='Kết hợp lọc xu hướng và tìm điểm vào thuận đà trên 1h, 4h, 1d.',
    ),
    dict(
        ma='tron', ten='6. Mốc số tròn tâm lý (Round Numbers)',
        cong_thuc='Các mốc chẵn theo tầm giá (vd BTC: $45.000, $50.000; ETH: $2.500, $3.000) nơi tập trung lệnh limit & SL.',
        uu='Tâm lý đám đông thường đặt chốt lời / mua chờ tại số chẵn nên giá rất hay phản ứng mạnh.',
        nhuoc='Dễ bị đẩy vượt nhẹ qua số tròn để quét thanh khoản rồi mới quay đầu.',
        dung_khi='Dùng làm yếu tố hợp lưu bổ trợ cùng Swing / Fibo / Volume Profile.',
    ),
]


def _fmt_g(v, ref):
    if ref >= 1000:
        return round(v, 2)
    if ref >= 10:
        return round(v, 3)
    if ref >= 0.1:
        return round(v, 4)
    return round(v, 6)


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


SO_NEN = 600   # EMA 200 can >= 3x chu ky de hoi tu (210 nen truoc day lam EMA 200 lech)


def _tai_nen_binance(sym, khung, limit=SO_NEN):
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


def _atr14(nen):
    if len(nen) < 2:
        return max(nen[0]['h'] - nen[0]['l'], 1e-8) if nen else 1.0
    trs = []
    for i in range(1, len(nen)):
        h, l, pc = nen[i]['h'], nen[i]['l'], nen[i - 1]['c']
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    a = sum(trs[:14]) / max(1, min(14, len(trs)))
    for tr in trs[14:]:
        a = (a * 13 + tr) / 14.0
    return max(a, 1e-8)


def _ema(vals, n):
    """EMA chuan (nhu TradingView): moi bang SMA cua n gia dau, roi lam muot. Thieu du lieu (< n) -> None."""
    if not vals or len(vals) < n:
        return None
    k = 2.0 / (n + 1.0)
    e = sum(vals[:n]) / float(n)
    for x in vals[n:]:
        e = x * k + e * (1.0 - k)
    return e


def _gan_loai(moc, gia, ten, pp, do_manh=1, ghi_chu=''):
    cach_pt = ((moc - gia) / gia * 100.0) if gia > 0 else 0.0
    loai = 'khang_cu' if moc >= gia else 'ho_tro'
    return {
        'gia': _fmt_g(moc, gia),
        'loai': loai,
        'ten': ten,
        'pp': pp,
        'cach_pt': round(cach_pt, 2),
        'do_manh': do_manh,
        'ghi_chu': ghi_chu,
    }


def tinh_khang_cu_ho_tro(nen, khung='1h', sym='BTCUSDT'):
    """Tinh toan bo 6 phuong phap Khang cu / Ho tro + Vung hop luu tren 1 chuoi nen."""
    if not nen or len(nen) < 20:
        raise ValueError('Chưa đủ dữ liệu nến để tính kháng cự & hỗ trợ')
    gia = nen[-1]['c']
    atr = _atr14(nen)
    n = len(nen)

    # ---- 1. Swing High / Swing Low (Fractal) + gom cum
    win = nen[-120:] if n > 120 else nen
    m = len(win)
    k = 3 if m >= 40 else 2
    raw_swings = []
    for i in range(k, m - k):
        hi, lo = win[i]['h'], win[i]['l']
        if all(hi >= win[j]['h'] for j in range(i - k, i + k + 1) if j != i):
            raw_swings.append((hi, 'H', i))
        if all(lo <= win[j]['l'] for j in range(i - k, i + k + 1) if j != i):
            raw_swings.append((lo, 'L', i))
    raw_swings.sort(key=lambda x: x[0])
    clusters = []
    tol_sw = max(0.45 * atr, gia * 0.003)
    for px, _, idx in raw_swings:
        if clusters and abs(px - clusters[-1]['tb']) <= tol_sw:
            c = clusters[-1]
            c['pts'].append(px)
            c['tb'] = sum(c['pts']) / len(c['pts'])
            c['last_i'] = max(c['last_i'], idx)
        else:
            clusters.append({'pts': [px], 'tb': px, 'last_i': idx})
    # Dem so lan gia cham vung trong 120 nen
    pp_swing = []
    for c in clusters:
        lv = c['tb']
        cham = sum(1 for x in win if x['l'] <= lv + 0.25 * atr and x['h'] >= lv - 0.25 * atr)
        manh = min(5, 1 + len(c['pts']) + (1 if cham >= 4 else 0))
        ten = ('Kháng cự Swing (%d đỉnh/đáy)' if lv >= gia else 'Hỗ trợ Swing (%d đỉnh/đáy)') % len(c['pts'])
        pp_swing.append(_gan_loai(lv, gia, ten, 'swing', manh, 'Chạm %d lần trong %d nến' % (cham, m)))
    # Lay 4 khang cu gan nhat + 4 ho tro gan nhat
    sw_kc = sorted([x for x in pp_swing if x['loai'] == 'khang_cu'], key=lambda x: x['gia'])[:4]
    sw_ht = sorted([x for x in pp_swing if x['loai'] == 'ho_tro'], key=lambda x: -x['gia'])[:4]
    pp_swing = sw_kc + sw_ht

    # ---- 2. Pivot Points (Classic & Fibonacci tu cum nen phien truoc)
    # Lay phien truoc: 15m/1h -> 24 nen truoc (1 ngay); 4h -> 6 nen; 1d -> 7 nen (1 tuan); 1w -> 4 nen (1 thang)
    buoc_pv = {'15m': 96, '1h': 24, '4h': 6, '1d': 7, '1w': 4}.get(khung, 24)
    pv_slice = nen[-(buoc_pv + 1):-1] if n > buoc_pv + 2 else nen[:-1]
    ph = max(x['h'] for x in pv_slice)
    pl = min(x['l'] for x in pv_slice)
    pc = pv_slice[-1]['c']
    rng_pv = max(ph - pl, 1e-8)
    P = (ph + pl + pc) / 3.0
    pp_pivot = [
        _gan_loai(P, gia, 'Pivot (P)', 'pivot', 3, 'Trục cân bằng phiên trước'),
        _gan_loai(2 * P - pl, gia, 'Classic R1', 'pivot', 3, 'Kháng cự Pivot 1'),
        _gan_loai(P + rng_pv, gia, 'Classic R2', 'pivot', 2, 'Kháng cự Pivot 2'),
        _gan_loai(ph + 2 * (P - pl), gia, 'Classic R3', 'pivot', 2, 'Kháng cự Pivot 3'),
        _gan_loai(2 * P - ph, gia, 'Classic S1', 'pivot', 3, 'Hỗ trợ Pivot 1'),
        _gan_loai(P - rng_pv, gia, 'Classic S2', 'pivot', 2, 'Hỗ trợ Pivot 2'),
        _gan_loai(pl - 2 * (ph - P), gia, 'Classic S3', 'pivot', 2, 'Hỗ trợ Pivot 3'),
        _gan_loai(P + 0.382 * rng_pv, gia, 'Fibo Pivot R1', 'pivot', 2, 'P + 0,382×biên độ'),
        _gan_loai(P + 0.618 * rng_pv, gia, 'Fibo Pivot R2', 'pivot', 2, 'P + 0,618×biên độ'),
        _gan_loai(P - 0.382 * rng_pv, gia, 'Fibo Pivot S1', 'pivot', 2, 'P − 0,382×biên độ'),
        _gan_loai(P - 0.618 * rng_pv, gia, 'Fibo Pivot S2', 'pivot', 2, 'P − 0,618×biên độ'),
    ]

    # ---- 3. Fibonacci Retracement (song lon 80 nen gan nhat)
    f_win = nen[-80:] if n > 80 else nen
    f_hi = max(x['h'] for x in f_win)
    f_lo = min(x['l'] for x in f_win)
    i_hi = max(range(len(f_win)), key=lambda i: f_win[i]['h'])
    i_lo = min(range(len(f_win)), key=lambda i: f_win[i]['l'])
    song_tang = i_hi > i_lo
    f_rng = max(f_hi - f_lo, 1e-8)
    pp_fibo = []
    for ty, nhan, manh in ((0.0, 'Đỉnh/Đáy 0%', 3), (0.236, 'Fibo 23,6%', 2), (0.382, 'Fibo 38,2%', 3),
                           (0.5, 'Fibo 50,0%', 3), (0.618, 'Fibo 61,8% (Vàng)', 4), (0.786, 'Fibo 78,6%', 3), (1.0, 'Đỉnh/Đáy 100%', 3)):
        lv = (f_hi - ty * f_rng) if song_tang else (f_lo + ty * f_rng)
        pp_fibo.append(_gan_loai(lv, gia, nhan, 'fibo', manh, 'Sóng %s (%s → %s)' % ('tăng' if song_tang else 'giảm', _fmt_g(f_lo, gia), _fmt_g(f_hi, gia))))

    # ---- 4. Volume Profile (24 bins tren 120 nen)
    vp_win = win
    vp_lo = min(x['l'] for x in vp_win)
    vp_hi = max(x['h'] for x in vp_win)
    nbins = 24
    step_vp = max((vp_hi - vp_lo) / nbins, 1e-8)
    bins = [0.0] * nbins
    for x in vp_win:
        tp = (x['h'] + x['l'] + x['c']) / 3.0
        bi = min(nbins - 1, max(0, int((tp - vp_lo) / step_vp)))
        bins[bi] += x['v']
    poc_i = max(range(nbins), key=lambda i: bins[i])
    tot_v = sum(bins) or 1.0
    # Mo rong Value Area 70% tu POC
    va_l, va_r, acc = poc_i, poc_i, bins[poc_i]
    while acc < 0.70 * tot_v and (va_l > 0 or va_r < nbins - 1):
        vl = bins[va_l - 1] if va_l > 0 else -1.0
        vr = bins[va_r + 1] if va_r < nbins - 1 else -1.0
        if vl >= vr and va_l > 0:
            va_l -= 1
            acc += bins[va_l]
        elif va_r < nbins - 1:
            va_r += 1
            acc += bins[va_r]
        else:
            break
    poc_px = vp_lo + (poc_i + 0.5) * step_vp
    vah_px = vp_lo + (va_r + 1.0) * step_vp
    val_px = vp_lo + va_l * step_vp
    pp_vp = [
        _gan_loai(poc_px, gia, 'POC (Khối lượng lớn nhất)', 'vp', 5, 'Vùng thanh khoản tập trung dày nhất'),
        _gan_loai(vah_px, gia, 'VAH (Biên trên vùng giá trị 70%)', 'vp', 4, 'Kháng cự vùng giá trị'),
        _gan_loai(val_px, gia, 'VAL (Biên dưới vùng giá trị 70%)', 'vp', 4, 'Hỗ trợ vùng giá trị'),
    ]
    # Them 2 High Volume Node phu
    hvn_idx = sorted([i for i in range(nbins) if abs(i - poc_i) >= 3], key=lambda i: -bins[i])[:2]
    for idx in hvn_idx:
        if bins[idx] > 0:
            pp_vp.append(_gan_loai(vp_lo + (idx + 0.5) * step_vp, gia, 'HVN (Cụm khối lượng cao)', 'vp', 3, '%.1f%% tổng khối lượng' % (bins[idx] / tot_v * 100.0)))
    vp_profile = [{'gia': _fmt_g(vp_lo + (i + 0.5) * step_vp, gia), 'pt': round(bins[i] / max(bins) * 100.0, 1) if max(bins) > 0 else 0.0, 'poc': i == poc_i} for i in range(nbins)]

    # ---- 5. Khang cu / Ho tro dong (EMA 20/50/100/200 & Bollinger Bands 20,2)
    closes = [x['c'] for x in nen]
    pp_dong = []
    for p_ema, manh in ((20, 3), (50, 4), (100, 3), (200, 5)):
        ev = _ema(closes, p_ema)
        if ev is not None:
            pp_dong.append(_gan_loai(ev, gia, 'EMA %d' % p_ema, 'dong', manh, 'Đường trung bình động %d nến' % p_ema))
    c20 = closes[-20:]
    sma20 = sum(c20) / len(c20)
    sd20 = math.sqrt(sum((x - sma20) ** 2 for x in c20) / len(c20))
    pp_dong.append(_gan_loai(sma20 + 2 * sd20, gia, 'Bollinger Trên (+2σ)', 'dong', 3, 'Biên quá mua động 20 nến'))
    pp_dong.append(_gan_loai(sma20 - 2 * sd20, gia, 'Bollinger Dưới (−2σ)', 'dong', 3, 'Biên quá bán động 20 nến'))

    # ---- 6. Moc so tron tam ly
    if gia >= 20000:
        step_r = 1000.0
    elif gia >= 2000:
        step_r = 100.0
    elif gia >= 200:
        step_r = 10.0
    elif gia >= 20:
        step_r = 2.0
    elif gia >= 2:
        step_r = 0.25
    elif gia >= 0.2:
        step_r = 0.02
    else:
        step_r = max(10 ** math.floor(math.log10(max(gia, 1e-6))) / 2.0, 1e-6)
    base_r = math.floor(gia / step_r) * step_r
    pp_tron = []
    for mul in (-2, -1, 0, 1, 2, 3):
        lv = base_r + mul * step_r
        if lv > 0 and abs(lv - gia) / gia >= 0.001:
            pp_tron.append(_gan_loai(lv, gia, 'Mốc tròn %s' % _fmt_g(lv, gia), 'tron', 2, 'Vùng tâm lý đám đông'))
    tr_kc = sorted([x for x in pp_tron if x['loai'] == 'khang_cu'], key=lambda x: x['gia'])[:2]
    tr_ht = sorted([x for x in pp_tron if x['loai'] == 'ho_tro'], key=lambda x: -x['gia'])[:2]
    pp_tron = tr_kc + tr_ht

    # ---- 7. Gop tat ca & Tim VUNG HOP LUU (Confluence Zones)
    tat_ca = pp_swing + pp_pivot + pp_fibo + pp_vp + pp_dong + pp_tron
    tat_ca_sorted = sorted(tat_ca, key=lambda x: x['gia'])
    tol_hl = max(0.45 * atr, gia * 0.004)
    zones = []
    for item in tat_ca_sorted:
        if zones and abs(item['gia'] - zones[-1]['tb']) <= tol_hl:
            z = zones[-1]
            z['items'].append(item)
            z['tb'] = sum(x['gia'] for x in z['items']) / len(z['items'])
            z['lo'] = min(z['lo'], item['gia'])
            z['hi'] = max(z['hi'], item['gia'])
        else:
            zones.append({'items': [item], 'tb': item['gia'], 'lo': item['gia'], 'hi': item['gia']})

    hop_luu = []
    ten_pp_map = {'swing': 'Swing', 'pivot': 'Pivot', 'fibo': 'Fibo', 'vp': 'Volume', 'dong': 'EMA/BB', 'tron': 'Số tròn'}
    for z in zones:
        pps = sorted({x['pp'] for x in z['items']})
        if len(pps) < 2 and len(z['items']) < 2:
            continue
        diem = len(pps) * 2 + min(3, len(z['items']) - len(pps))
        loai = 'khang_cu' if z['tb'] >= gia else 'ho_tro'
        cach = (z['tb'] - gia) / gia * 100.0
        hop_luu.append({
            'gia': _fmt_g(z['tb'], gia),
            'tu': _fmt_g(z['lo'], gia),
            'den': _fmt_g(z['hi'], gia),
            'loai': loai,
            'cach_pt': round(cach, 2),
            'so_pp': len(pps),
            'so_moc': len(z['items']),
            'diem': diem,
            'ds_pp': [ten_pp_map.get(p, p) for p in pps],
            'chi_tiet': ', '.join(x['ten'] for x in z['items'][:4]),
        })

    kc_hl = sorted([z for z in hop_luu if z['loai'] == 'khang_cu'], key=lambda z: (-z['so_pp'], z['gia']))[:4]
    ht_hl = sorted([z for z in hop_luu if z['loai'] == 'ho_tro'], key=lambda z: (-z['so_pp'], -z['gia']))[:4]
    # Sap xep lai theo khoang cach gan gia nhat
    kc_gan = sorted(kc_hl, key=lambda z: z['gia'])
    ht_gan = sorted(ht_hl, key=lambda z: -z['gia'])

    # Bieu do 70 nen cuoi
    sub = nen[-70:] if n > 70 else nen
    bd = [[int(x['t']), _fmt_g(x['o'], gia), _fmt_g(x['h'], gia), _fmt_g(x['l'], gia), _fmt_g(x['c'], gia)] for x in sub]

    return {
        'symbol': sym,
        'khung': khung,
        'gia': _fmt_g(gia, gia),
        'atr': _fmt_g(atr, gia),
        'atr_pt': round(atr / gia * 100.0, 2) if gia > 0 else 0.0,
        'hop_luu': {'khang_cu': kc_gan, 'ho_tro': ht_gan},
        'phuong_phap': {
            'swing': pp_swing,
            'pivot': pp_pivot,
            'fibo': pp_fibo,
            'vp': pp_vp,
            'dong': pp_dong,
            'tron': pp_tron,
        },
        'vp_profile': vp_profile,
        'nen': bd,
        'gio': time.strftime('%H:%M:%S', time.localtime()),
    }


def api_khoi_tao(q):
    sym = (q.get('coin') or 'BTCUSDT').strip().upper()
    if not sym.isalnum():
        raise ValueError('Mã coin không hợp lệ')
    if not sym.endswith('USDT'):
        sym += 'USDT'
    khung = (q.get('khung') or '1h').strip().lower()
    if khung not in KHUNG_HOP_LE:
        khung = '1h'
    nen = _tai_nen_binance(sym, khung, limit=SO_NEN)
    kq = tinh_khang_cu_ho_tro(nen, khung, sym)
    kq['coins'] = _ds_coin()
    kq['mo_ta_pp'] = MO_TA_PP
    return kq


def api_da_khung(q):
    """Quet song song 5 khung (15m, 1h, 4h, 1d, 1w) de so sanh S1/S2 va R1/R2."""
    sym = (q.get('coin') or 'BTCUSDT').strip().upper()
    if not sym.isalnum():
        raise ValueError('Mã coin không hợp lệ')
    if not sym.endswith('USDT'):
        sym += 'USDT'

    def _chay_1(tf):
        try:
            nen = _tai_nen_binance(sym, tf, limit=SO_NEN)
            r = tinh_khang_cu_ho_tro(nen, tf, sym)
            kc = r['hop_luu']['khang_cu']
            ht = r['hop_luu']['ho_tro']
            # Fallback neu chua co vung hop luu: lay moc gan nhat tu Swing/Pivot
            if not kc:
                kc = sorted([x for x in (r['phuong_phap']['swing'] + r['phuong_phap']['pivot']) if x['loai'] == 'khang_cu'], key=lambda x: x['gia'])[:2]
            if not ht:
                ht = sorted([x for x in (r['phuong_phap']['swing'] + r['phuong_phap']['pivot']) if x['loai'] == 'ho_tro'], key=lambda x: -x['gia'])[:2]
            poc = next((x for x in r['phuong_phap']['vp'] if 'POC' in x['ten']), None)
            ema50 = next((x for x in r['phuong_phap']['dong'] if x['ten'] == 'EMA 50'), None)
            return {
                'khung': tf, 'ok': True, 'gia': r['gia'], 'atr_pt': r['atr_pt'],
                's1': ht[0] if len(ht) >= 1 else None,
                's2': ht[1] if len(ht) >= 2 else None,
                'r1': kc[0] if len(kc) >= 1 else None,
                'r2': kc[1] if len(kc) >= 2 else None,
                'poc': poc, 'ema50': ema50,
            }
        except Exception as e:
            return {'khung': tf, 'ok': False, 'loi': str(e)}

    with ThreadPoolExecutor(max_workers=5) as ex:
        ds = list(ex.map(_chay_1, KHUNG_HOP_LE))
    return {'symbol': sym, 'khung': ds, 'gio': time.strftime('%H:%M:%S', time.localtime())}


HTML = r'''
<section class="page" id="p-khang-cu-ho-tro">
  <style>
    .kcht-ok{color:var(--ok)}.kcht-er{color:var(--er)}.kcht-wa{color:var(--wa)}
    .kcht-svg{background:var(--bg);border:1px solid var(--bd);border-radius:10px;padding:6px;overflow:hidden}
    .kcht-hl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(320px,100%),1fr));gap:12px}
    .kcht-z{background:var(--bg);border:1px solid var(--bd);border-radius:9px;padding:9px 11px;display:flex;justify-content:space-between;align-items:flex-start;gap:8px}
    .kcht-z.kc{border-left:3px solid var(--er)}.kcht-z.ht{border-left:3px solid var(--ok)}
    .kcht-pp-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:12px}
    .kcht-pp{background:var(--bg);border:1px solid var(--bd);border-radius:10px;padding:12px 13px;font-size:12.5px;line-height:1.5}
    .kcht-pp b.t{display:block;font-size:13.5px;margin-bottom:5px;color:var(--fg)}
  </style>

  <div class="top">
    <div>
      <h1>Kháng cự &amp; Hỗ trợ (6 phương pháp · 5 khung)</h1>
      <span class="sub">Tính trực tiếp trên nến Binance: Swing Fractal, Pivot, Fibonacci, Volume Profile, EMA/Bollinger, Số tròn &amp; Vùng hợp lưu</span>
    </div>
    <span class="sp"></span>
    <button class="btn sm" id="kchtMultiBtn" onclick="kchtQuetDaKhung()">Quét ma trận 5 khung</button>
    <button class="btn pri sm" onclick="kchtTai()">Làm mới</button>
  </div>

  <div class="wrap">
    <!-- Thanh chon coin, khung va phuong phap hien thi -->
    <div class="card">
      <div class="row">
        <select id="kchtCoin" style="width:170px"></select>
        <div class="seg" id="kchtTfSeg">
          <button data-tf="15m">15m</button>
          <button data-tf="1h" class="on">1h</button>
          <button data-tf="4h">4h</button>
          <button data-tf="1d">1d</button>
          <button data-tf="1w">1w</button>
        </div>
        <div class="chips" id="kchtPpChips">
          <span class="chip on" data-pp="hop_luu">Vùng hợp lưu</span>
          <span class="chip" data-pp="swing">Swing</span>
          <span class="chip" data-pp="pivot">Pivot</span>
          <span class="chip" data-pp="fibo">Fibonacci</span>
          <span class="chip" data-pp="vp">Volume Profile</span>
          <span class="chip" data-pp="dong">EMA / BB</span>
          <span class="chip" data-pp="tron">Số tròn</span>
        </div>
        <span class="sp"></span>
        <span class="sm mu" id="kchtGio"></span>
      </div>
    </div>

    <!-- 4 the tong quan -->
    <div class="grid g4" style="margin-bottom:16px">
      <div class="stat"><div class="l">Giá hiện tại (<span id="kchtStSym">BTC</span>)</div><div class="n" id="kchtStGia">—</div><div class="sm mu" id="kchtStAtr">ATR(14): —</div></div>
      <div class="stat"><div class="l">Kháng cự hợp lưu gần nhất</div><div class="n kcht-er" id="kchtStKc">—</div><div class="sm mu" id="kchtStKcSub">—</div></div>
      <div class="stat"><div class="l">Hỗ trợ hợp lưu gần nhất</div><div class="n kcht-ok" id="kchtStHt">—</div><div class="sm mu" id="kchtStHtSub">—</div></div>
      <div class="stat"><div class="l">Vùng thanh khoản POC</div><div class="n" id="kchtStPoc">—</div><div class="sm mu" id="kchtStPocSub">Volume Profile 120 nến</div></div>
    </div>

    <!-- Bieu do nen that + Cac duong Khang cu / Ho tro -->
    <div class="card">
      <h2>
        <span>Biểu đồ nến thật &amp; các mốc <span id="kchtChartLbl">Vùng hợp lưu</span> (<span id="kchtChartTf">1h</span>)</span>
        <span class="sp"></span>
        <span class="sm mu">Đỏ = Kháng cự · Xanh = Hỗ trợ · Cột mờ bên phải = Volume Profile</span>
      </h2>
      <div class="kcht-svg" id="kchtSvg"><div class="empty">Đang tải dữ liệu từ Binance…</div></div>
    </div>

    <!-- Vung Hop Luu (Confluence) -->
    <div class="card">
      <h2>Vùng Hợp Lưu mạnh (nhiều phương pháp trùng nhau)</h2>
      <div class="kcht-hl">
        <div>
          <div style="font-weight:700;margin-bottom:8px;color:var(--er)">▲ Vùng Kháng Cự (trên giá hiện tại)</div>
          <div id="kchtHlKc" style="display:flex;flex-direction:column;gap:8px"></div>
        </div>
        <div>
          <div style="font-weight:700;margin-bottom:8px;color:var(--ok)">▼ Vùng Hỗ Trợ (dưới giá hiện tại)</div>
          <div id="kchtHlHt" style="display:flex;flex-direction:column;gap:8px"></div>
        </div>
      </div>
    </div>

    <!-- Ma tran 5 khung thoi gian -->
    <div class="card">
      <h2>
        <span>Ma trận Kháng cự &amp; Hỗ trợ đa khung (15m · 1h · 4h · 1d · 1w)</span>
        <span class="sp"></span>
        <button class="btn pri sm" onclick="kchtQuetDaKhung()">Quét 5 khung ngay</button>
      </h2>
      <div id="kchtMultiBox"><div class="mu sm">Bấm <b>Quét 5 khung ngay</b> để so sánh hỗ trợ (S1, S2), kháng cự (R1, R2), POC và EMA50 trên cả 5 khung cùng lúc.</div></div>
    </div>

    <!-- Bang chi tiet cac moc cua phuong phap dang chon -->
    <div class="card">
      <h2>
        <span>Chi tiết tất cả các mốc theo từng phương pháp</span>
        <span class="sp"></span>
        <span class="sm mu" id="kchtBangSub"></span>
      </h2>
      <div class="tblwrap">
        <table>
          <thead>
            <tr>
              <th>Mốc giá</th>
              <th>Loại</th>
              <th>Khoảng cách</th>
              <th>Tên mốc</th>
              <th>Phương pháp</th>
              <th>Độ mạnh</th>
              <th>Ghi chú</th>
            </tr>
          </thead>
          <tbody id="kchtBang"></tbody>
        </table>
      </div>
    </div>

    <!-- Kien thuc 6 phuong phap tinh -->
    <div class="card">
      <h2>So sánh 6 phương pháp xác định Kháng cự &amp; Hỗ trợ</h2>
      <div id="kchtMoTa" class="kcht-pp-grid"></div>
      <div class="hint" style="margin-top:10px">Lưu ý: Kháng cự &amp; hỗ trợ là <b>vùng giá</b> chứ không phải 1 con số tuyệt đối. Vùng có từ 2–3 phương pháp trùng nhau (hợp lưu) trên khung 4h/1d/1w có độ tin cậy cao nhất. Thông tin chỉ mang tính tham khảo, không phải khuyến nghị đầu tư.</div>
    </div>
  </div>
</section>
'''

JS = r'''
let kchtData = null;
let kchtTf = '1h';
let kchtPp = 'hop_luu';
const KCHT_TEN_PP = {
  hop_luu: 'Vùng hợp lưu (6 phương pháp)',
  swing: 'Đỉnh/Đáy cấu trúc (Swing)',
  pivot: 'Pivot Points (Classic & Fibo)',
  fibo: 'Thoái lui Fibonacci',
  vp: 'Volume Profile (POC/VAH/VAL)',
  dong: 'EMA 20/50/100/200 & Bollinger',
  tron: 'Mốc số tròn tâm lý',
};

function kchtFmtPt(v){
  if(v === null || v === undefined) return '—';
  return (v > 0 ? '+' : '') + Number(v).toFixed(2) + '%';
}

async function kchtTai(){
  const coin = ($('#kchtCoin').value || 'BTCUSDT');
  $('#kchtSvg').innerHTML = '<div class="empty">Đang tải nến Binance và tính 6 phương pháp kháng cự &amp; hỗ trợ…</div>';
  try{
    const d = await api(`/api/mr/khang-cu-ho-tro?lenh=khoi_tao&coin=${encodeURIComponent(coin)}&khung=${encodeURIComponent(kchtTf)}`);
    kchtData = d;
    const sel = $('#kchtCoin');
    if(!sel.options.length && d.coins){
      sel.innerHTML = d.coins.map(s => `<option value="${esc(s)}">${esc(s.replace('USDT',''))} / USDT</option>`).join('');
      sel.value = d.symbol;
    }
    if(d.mo_ta_pp && !$('#kchtMoTa').innerHTML){
      $('#kchtMoTa').innerHTML = d.mo_ta_pp.map(p => `<div class="kcht-pp">
        <b class="t">${esc(p.ten)}</b>
        <div><b>Cách tính:</b> ${esc(p.cong_thuc)}</div>
        <div style="margin-top:4px"><b class="kcht-ok">Ưu điểm:</b> ${esc(p.uu)}</div>
        <div style="margin-top:4px"><b class="kcht-er">Nhược điểm:</b> ${esc(p.nhuoc)}</div>
        <div style="margin-top:4px;color:var(--mu)"><b>Nên dùng khi:</b> ${esc(p.dung_khi)}</div>
      </div>`).join('');
    }
    kchtVe();
  }catch(e){
    $('#kchtSvg').innerHTML = `<div class="empty" style="color:var(--er)">${esc(e.message)}</div>`;
  }
}

function kchtVe(){
  if(!kchtData) return;
  const d = kchtData;
  $('#kchtGio').textContent = `${d.symbol} · ${d.khung} · cập nhật ${d.gio}`;
  $('#kchtStSym').textContent = d.symbol.replace('USDT', '');
  $('#kchtStGia').textContent = d.gia;
  $('#kchtStAtr').textContent = `ATR(14): ${d.atr} (${d.atr_pt}%)`;
  $('#kchtChartLbl').textContent = KCHT_TEN_PP[kchtPp] || kchtPp;
  $('#kchtChartTf').textContent = d.khung;

  const kc0 = (d.hop_luu.khang_cu || [])[0];
  const ht0 = (d.hop_luu.ho_tro || [])[0];
  const poc = (d.phuong_phap.vp || []).find(x => x.ten.includes('POC'));

  $('#kchtStKc').textContent = kc0 ? kc0.gia : '—';
  $('#kchtStKcSub').textContent = kc0 ? `${kchtFmtPt(kc0.cach_pt)} · ${kc0.so_pp} PP (${kc0.ds_pp.join(', ')})` : 'Chưa có hợp lưu phía trên';
  $('#kchtStHt').textContent = ht0 ? ht0.gia : '—';
  $('#kchtStHtSub').textContent = ht0 ? `${kchtFmtPt(ht0.cach_pt)} · ${ht0.so_pp} PP (${ht0.ds_pp.join(', ')})` : 'Chưa có hợp lưu phía dưới';
  $('#kchtStPoc').textContent = poc ? poc.gia : '—';
  $('#kchtStPocSub').textContent = poc ? `${kchtFmtPt(poc.cach_pt)} so với giá hiện tại` : 'Volume Profile';

  // Vung hop luu
  const veZone = (ds, cls) => {
    if(!ds || !ds.length) return '<div class="sm mu">Chưa có vùng hợp lưu ≥ 2 phương pháp trong biên hiện tại.</div>';
    return ds.map(z => `<div class="kcht-z ${cls}">
      <div>
        <div><b>${z.gia}</b> <span class="sm mu">(vùng ${z.tu} – ${z.den})</span></div>
        <div class="sm mu" style="margin-top:2px">${esc(z.chi_tiet)}</div>
      </div>
      <div style="text-align:right;flex:none">
        <div class="${cls==='kc'?'kcht-er':'kcht-ok'}" style="font-weight:700">${kchtFmtPt(z.cach_pt)}</div>
        <span class="pill ${z.so_pp>=3?'ok':'in'}">${z.so_pp} PP · ${z.so_moc} mốc</span>
      </div>
    </div>`).join('');
  };
  $('#kchtHlKc').innerHTML = veZone(d.hop_luu.khang_cu, 'kc');
  $('#kchtHlHt').innerHTML = veZone(d.hop_luu.ho_tro, 'ht');

  // Lay danh sach moc de ve len bieu do
  let mocVe = [];
  if(kchtPp === 'hop_luu'){
    mocVe = [...(d.hop_luu.khang_cu || []).map(z => ({gia: z.gia, loai: 'khang_cu', ten: `KC ${z.so_pp}PP`})),
             ...(d.hop_luu.ho_tro || []).map(z => ({gia: z.gia, loai: 'ho_tro', ten: `HT ${z.so_pp}PP`}))];
  }else{
    mocVe = (d.phuong_phap[kchtPp] || []).map(x => ({gia: x.gia, loai: x.loai, ten: x.ten.split(' (')[0]}));
  }
  kchtVeBieuDo(d.nen, mocVe, d.vp_profile, d.gia);

  // Bang chi tiet
  let rows = [];
  if(kchtPp === 'hop_luu'){
    for(const pp of Object.keys(d.phuong_phap)){
      rows = rows.concat(d.phuong_phap[pp] || []);
    }
    $('#kchtBangSub').textContent = `Hiển thị toàn bộ ${rows.length} mốc từ 6 phương pháp (sắp từ cao xuống thấp)`;
  }else{
    rows = [...(d.phuong_phap[kchtPp] || [])];
    $('#kchtBangSub').textContent = `${KCHT_TEN_PP[kchtPp]} (${rows.length} mốc)`;
  }
  rows.sort((a, b) => b.gia - a.gia);
  const ppLabel = {swing:'Swing', pivot:'Pivot', fibo:'Fibonacci', vp:'Volume Profile', dong:'EMA / BB', tron:'Số tròn'};
  $('#kchtBang').innerHTML = rows.map(r => `<tr>
    <td><b>${r.gia}</b></td>
    <td><span class="pill ${r.loai==='khang_cu'?'er':'ok'}">${r.loai==='khang_cu'?'Kháng cự':'Hỗ trợ'}</span></td>
    <td class="${r.loai==='khang_cu'?'kcht-er':'kcht-ok'}"><b>${kchtFmtPt(r.cach_pt)}</b></td>
    <td>${esc(r.ten)}</td>
    <td><span class="pill in">${esc(ppLabel[r.pp] || r.pp)}</span></td>
    <td>${'★'.repeat(Math.max(1, Math.min(5, r.do_manh || 1)))}</td>
    <td class="sm mu">${esc(r.ghi_chu)}</td>
  </tr>`).join('');
}

function kchtVeBieuDo(nen, mocs, vp, giaNow){
  if(!nen || !nen.length) return;
  const W = 760, H = 260, pL = 10, pR = 105, pT = 16, pB = 18;
  const cw = W - pL - pR, ch = H - pT - pB;
  let lo = Infinity, hi = -Infinity;
  nen.forEach(x => { if(x[3] < lo) lo = x[3]; if(x[2] > hi) hi = x[2]; });
  // Chi keo bien theo cac moc nam trong +-12% quanh gia de bieu do khong bi bep
  mocs.forEach(m => {
    if(Math.abs(m.gia - giaNow) / giaNow <= 0.12){
      if(m.gia < lo) lo = m.gia;
      if(m.gia > hi) hi = m.gia;
    }
  });
  const rng = Math.max(hi - lo, 1e-8);
  lo -= rng * 0.06; hi += rng * 0.06;
  const yOf = p => pT + (hi - p) / (hi - lo) * ch;
  const step = cw / nen.length;
  const bw = Math.max(2.5, Math.min(8, step * 0.62));

  let s = `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:${H}px;display:block" xmlns="http://www.w3.org/2000/svg">`;
  // Volume profile ngang ben phai (mo)
  if(vp && vp.length){
    const bh = ch / vp.length;
    vp.forEach(b => {
      if(b.gia < lo || b.gia > hi) return;
      const y = yOf(b.gia) - bh / 2;
      const w = (b.pt / 100) * 70;
      s += `<rect x="${(W - pR - w).toFixed(1)}" y="${y.toFixed(1)}" width="${w.toFixed(1)}" height="${Math.max(2, bh - 1).toFixed(1)}" fill="${b.poc ? 'rgba(37,99,235,0.28)' : 'rgba(147,160,178,0.16)'}"/>`;
    });
  }
  // Ve cac duong Khang cu / Ho tro
  mocs.forEach(m => {
    if(m.gia < lo || m.gia > hi) return;
    const y = yOf(m.gia);
    const col = m.loai === 'khang_cu' ? '#c0392b' : '#1f8a56';
    s += `<line x1="${pL}" y1="${y.toFixed(1)}" x2="${W - pR}" y2="${y.toFixed(1)}" stroke="${col}" stroke-dasharray="4,3" stroke-width="1.2" opacity="0.85"/>`;
    s += `<text x="${W - pR + 4}" y="${(y + 3.5).toFixed(1)}" fill="${col}" font-size="9.5" font-weight="600">${m.gia} · ${esc(m.ten.slice(0, 10))}</text>`;
  });
  // Duong gia hien tai
  const yn = yOf(giaNow);
  s += `<line x1="${pL}" y1="${yn.toFixed(1)}" x2="${W - pR}" y2="${yn.toFixed(1)}" stroke="#2563eb" stroke-width="1.2"/>`;
  s += `<rect x="${W - pR + 2}" y="${(yn - 7).toFixed(1)}" width="62" height="14" rx="3" fill="#2563eb"/>`;
  s += `<text x="${W - pR + 6}" y="${(yn + 3).toFixed(1)}" fill="#fff" font-size="9.5" font-weight="700">${giaNow}</text>`;

  // Ve nen that
  nen.forEach((x, idx) => {
    const [, o, h, l, c] = x;
    const up = c >= o;
    const col = up ? '#1f8a56' : '#c0392b';
    const cx = pL + (idx + 0.5) * step;
    const yh = yOf(h), yl = yOf(l), yo = yOf(o), yc = yOf(c);
    s += `<line x1="${cx.toFixed(1)}" y1="${yh.toFixed(1)}" x2="${cx.toFixed(1)}" y2="${yl.toFixed(1)}" stroke="${col}" stroke-width="1.1"/>`;
    s += `<rect x="${(cx - bw/2).toFixed(1)}" y="${Math.min(yo, yc).toFixed(1)}" width="${bw.toFixed(1)}" height="${Math.max(1.2, Math.abs(yc - yo)).toFixed(1)}" fill="${col}"/>`;
  });
  s += '</svg>';
  $('#kchtSvg').innerHTML = s;
}

async function kchtQuetDaKhung(){
  const coin = ($('#kchtCoin').value || 'BTCUSDT');
  const btn = $('#kchtMultiBtn');
  btn.disabled = true;
  $('#kchtMultiBox').innerHTML = '<div class="mu sm">Đang quét đồng thời 5 khung thời gian (15m, 1h, 4h, 1d, 1w) từ Binance…</div>';
  try{
    const d = await api(`/api/mr/khang-cu-ho-tro?lenh=da_khung&coin=${encodeURIComponent(coin)}`);
    const fmtM = (m, cls) => m ? `<b>${m.gia}</b> <span class="sm ${cls}">(${kchtFmtPt(m.cach_pt)})</span>` : '<span class="mu">—</span>';
    $('#kchtMultiBox').innerHTML = `<div class="tblwrap"><table><thead><tr>
      <th>Khung</th><th>ATR %</th><th>Hỗ trợ S2</th><th>Hỗ trợ S1 (gần)</th><th>Kháng cự R1 (gần)</th><th>Kháng cự R2</th><th>POC (Volume)</th><th>EMA 50</th>
    </tr></thead><tbody>` + (d.khung || []).map(k => {
      if(!k.ok) return `<tr><td><b>${esc(k.khung)}</b></td><td colspan="7" class="kcht-er">${esc(k.loi)}</td></tr>`;
      return `<tr>
        <td><b>${esc(k.khung)}</b></td>
        <td>${k.atr_pt}%</td>
        <td>${fmtM(k.s2, 'kcht-ok')}</td>
        <td>${fmtM(k.s1, 'kcht-ok')}</td>
        <td>${fmtM(k.r1, 'kcht-er')}</td>
        <td>${fmtM(k.r2, 'kcht-er')}</td>
        <td>${fmtM(k.poc, '')}</td>
        <td>${fmtM(k.ema50, '')}</td>
      </tr>`;
    }).join('') + `</tbody></table></div><div class="hint" style="margin-top:6px">Quét lúc ${esc(d.gio)} cho ${esc(d.symbol)}.</div>`;
  }catch(e){
    $('#kchtMultiBox').innerHTML = `<div class="kcht-er sm">${esc(e.message)}</div>`;
  }finally{
    btn.disabled = false;
  }
}

$('#kchtCoin').addEventListener('change', () => kchtTai());
$('#kchtTfSeg').addEventListener('click', e => {
  const b = e.target.closest('button[data-tf]');
  if(!b) return;
  kchtTf = b.dataset.tf;
  $$('#kchtTfSeg button').forEach(x => x.classList.toggle('on', x === b));
  kchtTai();
});
$('#kchtPpChips').addEventListener('click', e => {
  const c = e.target.closest('.chip[data-pp]');
  if(!c) return;
  kchtPp = c.dataset.pp;
  $$('#kchtPpChips .chip').forEach(x => x.classList.toggle('on', x === c));
  kchtVe();
});
'''

TRANG = dict(
    ma='khang-cu-ho-tro',
    ten='Kháng cự & Hỗ trợ',
    icon=ICON,
    thu_tu=15,
    html=HTML,
    js=JS,
    khi_mo='kchtTai()',
    get={'khoi_tao': api_khoi_tao, 'da_khung': api_da_khung},
)
