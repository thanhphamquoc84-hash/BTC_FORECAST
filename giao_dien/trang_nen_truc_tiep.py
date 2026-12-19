# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - XEM NEN THOI GIAN THUC + DOC NEN & TU VAN AI (GOOGLE GEMINI / CLAUDE)
Chi dung thu vien chuan Python + HTML5 Canvas (khong phu thuoc CDN ngoai, chay muot tren dien thoai).
Nguon nen live: Binance Spot API (du phong data-api.binance.vision).
Cau hinh AI (tuy chon, ngoai Git - trong .env hoac data\ai_config.json):
  GEMINI_API_KEY    : Google Gemini API Key (https://aistudio.google.com/apikey)
  ANTHROPIC_API_KEY : Claude API Key (https://console.anthropic.com)
"""
import json, math, os, re, threading, time, urllib.error, urllib.parse, urllib.request

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
ICON = SVG % '<path d="M7 4v16"/><rect x="5" y="8" width="4" height="6" rx="1"/><path d="M17 4v16"/><rect x="15" y="10" width="4" height="7" rx="1"/>'

KHUNG_HOP_LE = ('5m', '15m', '1h', '4h', '1d')
KHUNG_MS = {'5m': 300000, '15m': 900000, '1h': 3600000, '4h': 14400000, '1d': 86400000}
COINS_MAC_DINH = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'ZECUSDT', 'XRPUSDT', 'LINKUSDT', 'DOGEUSDT', 'AVAXUSDT', 'AAVEUSDT', 'NEARUSDT']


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


def api_ds_coin(q):
    wl = _doc_watchlist()
    if 'ZECUSDT' not in wl:
        wl.append('ZECUSDT')
    uni_map = {}
    uni_list = []
    p = os.path.join(GOC, 'data', 'universe.json')
    try:
        with open(p, encoding='utf-8') as f:
            u = json.load(f) or {}
        for x in (u.get('coins') or []):
            sym = str(x.get('symbol') or '').strip().upper()
            if sym:
                uni_map[sym] = x
                uni_list.append(sym)
    except (OSError, ValueError):
        pass

    seen = set()
    ra = []
    for sym in wl + uni_list:
        if sym in seen:
            continue
        seen.add(sym)
        info = uni_map.get(sym) or {}
        rk = info.get('rank')
        ma = sym.replace('USDT', '')
        nhan = '%s / USDT' % ma
        if sym in wl and rk:
            nhan += ' · ★ #%s' % rk
        elif sym in wl:
            nhan += ' · ★ Watchlist'
        elif rk:
            nhan += ' · Top #%s' % rk
        ra.append({'symbol': sym, 'ma': ma, 'nhan': nhan})
    return {'coins': ra}

_AI_LOCK = threading.Lock()
_AI_LAST = {}   # (sym, khung) -> (ts, result_dict)


def _doc_env():
    kq = {}
    p = os.path.join(GOC, '.env')
    try:
        with open(p, encoding='utf-8') as f:
            for d in f:
                s = d.strip()
                if not s or s.startswith('#') or '=' not in s:
                    continue
                k, v = s.split('=', 1)
                kq[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    p2 = os.path.join(GOC, 'data', 'ai_config.json')
    try:
        with open(p2, encoding='utf-8') as f:
            j = json.load(f) or {}
            for k, v in j.items():
                if v and k not in kq:
                    kq[k] = str(v).strip()
    except (OSError, ValueError):
        pass
    return kq


def _lay_key_ai():
    envf = _doc_env()
    gk = (os.environ.get('GEMINI_API_KEY') or envf.get('GEMINI_API_KEY') or '').strip()
    ak = (os.environ.get('ANTHROPIC_API_KEY') or envf.get('ANTHROPIC_API_KEY') or '').strip()
    return gk, ak


def _tai_nen_binance(sym, khung, limit=90):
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
            nen = []
            for x in raw:
                nen.append({
                    't': int(x[0]),
                    'o': float(x[1]),
                    'h': float(x[2]),
                    'l': float(x[3]),
                    'c': float(x[4]),
                    'v': float(x[5]),
                })
            if nen:
                return nen
        except Exception as e:
            loi = '%s: %s' % (type(e).__name__, e)
    raise RuntimeError('Không tải được nến trực tiếp từ Binance (%s)' % loi)


def _ema(vals, n):
    if not vals:
        return []
    k = 2.0 / (n + 1.0)
    out = [vals[0]]
    for x in vals[1:]:
        out.append(x * k + out[-1] * (1.0 - k))
    return out


def _rsi(closes, n=14):
    if len(closes) < n + 1:
        return 50.0
    ups, dns = [], []
    for i in range(1, len(closes)):
        d = closes[i] - closes[i - 1]
        ups.append(max(d, 0.0))
        dns.append(max(-d, 0.0))
    au = sum(ups[:n]) / n
    ad = sum(dns[:n]) / n
    for i in range(n, len(ups)):
        au = (au * (n - 1) + ups[i]) / n
        ad = (ad * (n - 1) + dns[i]) / n
    if ad <= 1e-12:
        return 100.0
    rs = au / ad
    return 100.0 - 100.0 / (1.0 + rs)


def _atr(nen, n=14):
    if len(nen) < 2:
        return 0.0
    trs = []
    for i in range(1, len(nen)):
        h, l, pc = nen[i]['h'], nen[i]['l'], nen[i - 1]['c']
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    if not trs:
        return 0.0
    if len(trs) <= n:
        return sum(trs) / len(trs)
    a = sum(trs[:n]) / n
    for x in trs[n:]:
        a = (a * (n - 1) + x) / n
    return a


def _doc_mau_nen(cur, prev):
    o, h, l, c = cur['o'], cur['h'], cur['l'], cur['c']
    rg = max(h - l, 1e-9)
    body = abs(c - o)
    body_r = body / rg
    up_w = (h - max(o, c)) / rg
    lo_w = (min(o, c) - l) / rg
    tang = c >= o

    if body_r <= 0.14:
        return 'Doji (giằng co / do dự)', 'wa', 'Phe mua và bán đang cân bằng, chờ cây nến đóng rõ hướng.'
    if lo_w >= 0.52 and body_r <= 0.35:
        return 'Pin Bar rút chân dưới (lực mua đỡ đáy)', 'ok', 'Có lực cầu bắt đáy mạnh đẩy giá lên từ vùng thấp.'
    if up_w >= 0.52 and body_r <= 0.35:
        return 'Shooting Star râu trên dài (bị xả đỉnh)', 'er', 'Giá bật lên nhưng bị lực bán ép xuống mạnh.'
    if prev:
        po, pc = prev['o'], prev['c']
        if tang and pc < po and c > po and o <= pc and body > abs(pc - po):
            return 'Nhấn chìm tăng (Bullish Engulfing)', 'ok', 'Cây nến xanh bao trùm hoàn toàn cây đỏ trước, tín hiệu đảo chiều/tăng mạnh.'
        if (not tang) and pc > po and c < po and o >= pc and body > abs(pc - po):
            return 'Nhấn chìm giảm (Bearish Engulfing)', 'er', 'Cây nến đỏ nuốt trọn cây xanh trước, áp lực bán áp đảo.'
    if body_r >= 0.72:
        if tang:
            return 'Nến tăng thân đặc (Marubozu xanh)', 'ok', 'Lực mua áp đảo suốt cây nến, động lượng tăng rõ.'
        return 'Nến giảm thân đặc (Marubozu đỏ)', 'er', 'Lực bán áp đảo suốt cây nến, động lượng giảm mạnh.'
    if tang:
        return 'Nến tăng thường', 'ok', 'Phe mua đang nhỉnh hơn nhẹ trong cây nến hiện tại.'
    return 'Nến giảm thường', 'er', 'Phe bán đang nhỉnh hơn nhẹ trong cây nến hiện tại.'


def phan_tich_nen(nen, khung):
    closes = [x['c'] for x in nen]
    e20 = _ema(closes, 20)
    e50 = _ema(closes, 50)
    rsi14 = _rsi(closes, 14)
    atr14 = _atr(nen, 14)
    cur = nen[-1]
    prev = nen[-2] if len(nen) >= 2 else None
    gia = cur['c']

    vols = [x['v'] for x in nen[-21:-1]]
    v_tb = (sum(vols) / len(vols)) if vols else (cur['v'] or 1.0)
    vol_x = cur['v'] / v_tb if v_tb > 0 else 1.0

    # Ho tro / khang cu 24 nen gan nhat
    win = nen[-25:-1] if len(nen) > 25 else nen[:-1]
    ht = min(x['l'] for x in win) if win else cur['l']
    kc = max(x['h'] for x in win) if win else cur['h']

    # Xu huong theo EMA20 & EMA50
    if gia > e20[-1] and e20[-1] > e50[-1]:
        xh, xh_mau = 'TĂNG (giá > EMA20 > EMA50)', 'ok'
    elif gia < e20[-1] and e20[-1] < e50[-1]:
        xh, xh_mau = 'GIẢM (giá < EMA20 < EMA50)', 'er'
    else:
        xh, xh_mau = 'ĐI NGANG / CHUYỂN PHA', 'wa'

    mau_ten, mau_cls, mau_giai_thich = _doc_mau_nen(cur, prev)
    doi_nen = ((cur['c'] - cur['o']) / cur['o'] * 100.0) if cur['o'] else 0.0

    # Thoi gian con lai truoc khi dong nen hien tai
    now_ms = int(time.time() * 1000)
    con_ms = max(0, cur['t'] + KHUNG_MS.get(khung, 900000) - now_ms)
    con_giay = int(con_ms // 1000)

    # Tu van nhanh dua tren ky thuat (khong can AI key)
    goi_y = []
    if rsi14 >= 72:
        goi_y.append('RSI %.1f đang vùng quá mua – tránh FOMO đuổi Long sát kháng cự.' % rsi14)
    elif rsi14 <= 28:
        goi_y.append('RSI %.1f đang vùng quá bán – không nên đuổi Short, canh tín hiệu rút chân.' % rsi14)
    else:
        goi_y.append('RSI %.1f ở vùng trung tính (chưa quá mua/quá bán).' % rsi14)

    if vol_x >= 1.5:
        goi_y.append('Khối lượng cây nến hiện tại gấp %.1f lần TB20 – dòng tiền đang tham gia mạnh.' % vol_x)
    elif vol_x < 0.6:
        goi_y.append('Khối lượng thấp (%.1fx TB20) – tín hiệu dễ bị nhiễu / phá giả.' % vol_x)

    if xh_mau == 'ok' and mau_cls == 'ok':
        kl = 'Ưu tiên canh Long thuận xu hướng khi giá giữ trên EMA20 (%.2f); cẩn thận nếu thủng %.2f.' % (e20[-1], ht)
    elif xh_mau == 'er' and mau_cls == 'er':
        kl = 'Ưu tiên canh Short thuận xu hướng hoặc đứng ngoài quan sát; kháng cự gần tại EMA20 (%.2f).' % e20[-1]
    else:
        kl = 'Xu hướng và cây nến hiện tại chưa đồng thuận hoàn toàn – nên chờ đóng nến rõ hướng quanh vùng %.2f – %.2f.' % (ht, kc)

    return {
        'gia': gia,
        'doi_nen_pt': round(doi_nen, 2),
        'con_giay': con_giay,
        'ema20_last': round(e20[-1], 4 if gia < 10 else 2),
        'ema50_last': round(e50[-1], 4 if gia < 10 else 2),
        'rsi14': round(rsi14, 1),
        'atr14': round(atr14, 4 if gia < 10 else 2),
        'vol_x': round(vol_x, 2),
        'ho_tro': round(ht, 4 if gia < 10 else 2),
        'khang_cu': round(kc, 4 if gia < 10 else 2),
        'xu_huong': xh,
        'xu_huong_mau': xh_mau,
        'mau_nen': mau_ten,
        'mau_nen_cls': mau_cls,
        'mau_nen_giai_thich': mau_giai_thich,
        'ket_luan': kl,
        'goi_y': goi_y,
        'ema20': [round(x, 4 if gia < 10 else 2) for x in e20],
        'ema50': [round(x, 4 if gia < 10 else 2) for x in e50],
    }


def _goi_gemini(api_key, prompt):
    body = json.dumps({
        'contents': [{'parts': [{'text': prompt}]}],
        'generationConfig': {'temperature': 0.35, 'maxOutputTokens': 1500, 'thinkingConfig': {'thinkingBudget': 0}},
    }).encode('utf-8')
    loi = ''
    for model in ('gemini-2.5-flash', 'gemini-flash-latest'):
        url = 'https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent' % model
        req = urllib.request.Request(
            url, data=body,
            headers={'Content-Type': 'application/json', 'x-goog-api-key': api_key},
            method='POST',
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                j = json.loads(r.read().decode('utf-8'))
            cands = j.get('candidates') or []
            if not cands:
                raise RuntimeError('Gemini không trả về nội dung')
            parts = (cands[0].get('content') or {}).get('parts') or []
            return ''.join(p.get('text', '') for p in parts).strip()
        except urllib.error.HTTPError as e:
            loi = 'HTTP %d' % e.code
            if e.code != 404:
                raise RuntimeError('Lỗi Google Gemini (%s)' % loi)
    raise RuntimeError('Không gọi được model Google Gemini (%s)' % loi)


def _goi_claude(api_key, prompt):
    url = 'https://api.anthropic.com/v1/messages'
    body = json.dumps({
        'model': 'claude-sonnet-4-20250514',
        'max_tokens': 700,
        'temperature': 0.35,
        'messages': [{'role': 'user', 'content': prompt}],
    }).encode('utf-8')
    req = urllib.request.Request(
        url, data=body,
        headers={'Content-Type': 'application/json', 'x-api-key': api_key, 'anthropic-version': '2023-06-01'},
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            j = json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        raw_err = e.read().decode('utf-8', 'replace')
        if 'credit balance' in raw_err.lower():
            raise RuntimeError('Tài khoản Claude API chưa có credit (nạp tại console.anthropic.com → Plans & Billing). Hãy dùng Google Gemini ở nút bên cạnh.')
        raise RuntimeError('Lỗi Claude API (HTTP %d)' % e.code)
    blocks = j.get('content') or []
    return ''.join(b.get('text', '') for b in blocks if b.get('type') == 'text').strip()


def _tao_prompt_ai(sym, khung, nen, pt):
    gan = nen[-12:]
    dong_nen = '\n'.join(
        '  %s | O=%.4g H=%.4g L=%.4g C=%.4g V=%.2f' % (
            time.strftime('%d/%m %H:%M', time.localtime(x['t'] / 1000)), x['o'], x['h'], x['l'], x['c'], x['v']
        ) for x in gan
    )
    return (
        'Bạn là chuyên gia phân tích hành động giá (Price Action) tiền mã hóa. Hãy đọc dữ liệu nến THẬT sau và tư vấn ngắn gọn bằng tiếng Việt (tối đa 12 dòng, rõ ràng cho người xem trên điện thoại):\n'
        '- Coin: %s | Khung thời gian: %s\n'
        '- Giá hiện tại: %s (đổi cây nến hiện tại: %+.2f%%) | Còn %d giây nữa đóng nến\n'
        '- Xu hướng: %s | EMA20=%s | EMA50=%s | RSI(14)=%s | ATR(14)=%s | Vol=%.2fx TB20\n'
        '- Hỗ trợ gần (24 nến): %s | Kháng cự gần: %s\n'
        '- Mẫu hình nến hiện tại: %s\n'
        '- 12 cây nến gần nhất (cây cuối đang chạy):\n%s\n\n'
        'Trả lời đúng 4 mục ngắn:\n'
        '1. ĐỌC NẾN HIỆN TẠI: phe mua/bán đang làm gì?\n'
        '2. KỊCH BẢN ƯU TIÊN: canh Long, Short hay đứng ngoài? Điều kiện xác nhận khi đóng nến?\n'
        '3. MỐC QUAN TRỌNG: vùng vào tham khảo, mức vô hiệu hóa (SL) và mục tiêu gần (TP).\n'
        '4. RỦI RO CẦN NÉ: 1 câu cảnh báo cụ thể.'
    ) % (
        sym, khung, pt['gia'], pt['doi_nen_pt'], pt['con_giay'],
        pt['xu_huong'], pt['ema20_last'], pt['ema50_last'], pt['rsi14'], pt['atr14'], pt['vol_x'],
        pt['ho_tro'], pt['khang_cu'], pt['mau_nen'], dong_nen,
    )


def api_nen(q):
    sym = (q.get('coin') or 'BTCUSDT').strip().upper()
    if not sym.isalnum():
        raise ValueError('Mã coin không hợp lệ')
    if not sym.endswith('USDT'):
        sym += 'USDT'
    khung = (q.get('khung') or '15m').strip().lower()
    if khung not in KHUNG_HOP_LE:
        khung = '15m'
    nen = _tai_nen_binance(sym, khung, limit=85)
    pt = phan_tich_nen(nen, khung)
    gk, ak = _lay_key_ai()
    return {
        'symbol': sym,
        'khung': khung,
        'nen': nen[-65:],
        'ema20': pt['ema20'][-65:],
        'ema50': pt['ema50'][-65:],
        'pt': {k: v for k, v in pt.items() if k not in ('ema20', 'ema50')},
        'ai_san_sang': {'gemini': bool(gk), 'claude': bool(ak)},
        'gio': time.strftime('%H:%M:%S', time.localtime()),
    }


def api_tu_van_ai(q):
    sym = (q.get('coin') or 'BTCUSDT').strip().upper()
    if not sym.isalnum():
        raise ValueError('Mã coin không hợp lệ')
    if not sym.endswith('USDT'):
        sym += 'USDT'
    khung = (q.get('khung') or '15m').strip().lower()
    if khung not in KHUNG_HOP_LE:
        khung = '15m'
    chon = (q.get('hang') or 'auto').strip().lower()
    gk, ak = _lay_key_ai()
    if not gk and not ak:
        return {
            'ok': False,
            'nguon': 'Chưa cấu hình API Key AI',
            'noi_dung': 'Máy chủ chưa có GEMINI_API_KEY (Google) hoặc ANTHROPIC_API_KEY (Claude). Thêm vào file .env (hoặc data/ai_config.json) để bật AI đọc nến trực tiếp.',
        }

    key_cache = (sym, khung, chon)
    now = time.time()
    with _AI_LOCK:
        cu = _AI_LAST.get(key_cache)
        if cu and now - cu[0] < 12:
            return cu[1]

    nen = _tai_nen_binance(sym, khung, limit=85)
    pt = phan_tich_nen(nen, khung)
    prompt = _tao_prompt_ai(sym, khung, nen, pt)

    if chon == 'claude' and ak:
        txt, nguon = _goi_claude(ak, prompt), 'Claude (Anthropic)'
    elif chon == 'gemini' and gk:
        txt, nguon = _goi_gemini(gk, prompt), 'Google Gemini 2.5 Flash'
    elif gk:
        txt, nguon = _goi_gemini(gk, prompt), 'Google Gemini 2.5 Flash'
    else:
        txt, nguon = _goi_claude(ak, prompt), 'Claude (Anthropic)'

    kq = {'ok': True, 'nguon': nguon, 'noi_dung': txt, 'gio': time.strftime('%H:%M:%S', time.localtime())}
    with _AI_LOCK:
        _AI_LAST[key_cache] = (now, kq)
    return kq


HTML = r'''
<section class="page" id="p-nen-truc-tiep">
  <div class="top">
    <div>
      <h1>Nến trực tiếp & Tư vấn AI</h1>
      <span class="sub" id="ntSub">Giá thời gian thực Binance · Tự cập nhật 10 giây</span>
    </div>
    <span class="sp"></span>
    <button class="btn sm" onclick="ntTai()">Cập nhật</button>
  </div>
  <div class="wrap nh-wrap">
    <div class="card tv-loc">
      <div class="row" style="gap:8px;margin-bottom:8px">
        <input id="ntTim" type="search" placeholder="Tìm nhanh coin (vd: ZEC, SOL, SUI…)" style="flex:1;min-width:140px" oninput="ntLocCoin()">
        <select id="ntCoin" style="flex:1.4;min-width:160px" onchange="ntTai()"></select>
      </div>
      <div class="row" style="gap:8px;justify-content:space-between">
        <div class="seg" id="ntKhung" style="width:100%;justify-content:space-between">
          <button data-k="5m" onclick="ntChonKhung('5m')">5m</button>
          <button data-k="15m" class="on" onclick="ntChonKhung('15m')">15m</button>
          <button data-k="1h" onclick="ntChonKhung('1h')">1h</button>
          <button data-k="4h" onclick="ntChonKhung('4h')">4h</button>
          <button data-k="1d" onclick="ntChonKhung('1d')">1d</button>
        </div>
      </div>
    </div>

    <div class="card" style="padding:12px">
      <div class="nh-hero-top" style="margin-bottom:8px">
        <div>
          <div class="nh-sym" id="ntTen">BTCUSDT · 15m</div>
          <div class="nh-px" id="ntGia" style="font-size:26px">—</div>
        </div>
        <div style="text-align:right">
          <div id="ntDoi"></div>
          <div class="mu sm" id="ntDem">—</div>
        </div>
      </div>
      <canvas id="ntCanvas" style="width:100%;height:260px;display:block;border-radius:8px;background:var(--bg)"></canvas>
      <div class="mu sm" style="display:flex;justify-content:space-between;margin-top:6px">
        <span><span style="color:#f59e0b">●</span> EMA20 · <span style="color:#3b82f6">●</span> EMA50</span>
        <span id="ntGio">—</span>
      </div>
    </div>

    <div class="card" id="ntDocNen">
      <div class="mu sm">Đang đọc cây nến hiện tại…</div>
    </div>

    <div class="card">
      <div class="nh-hd" style="flex-wrap:wrap;gap:8px">
        <h2 style="margin:0">AI Đọc nến & Tư vấn</h2>
        <div class="row" style="gap:6px">
          <div class="seg" id="ntHang">
            <button data-h="gemini" class="on" onclick="ntChonHang('gemini')">Gemini</button>
            <button data-h="claude" onclick="ntChonHang('claude')">Claude</button>
          </div>
          <button class="btn pri sm" id="ntNutAi" onclick="ntHoiAi()">Hỏi AI ngay</button>
        </div>
      </div>
      <div id="ntAiKq" class="mu sm">Bấm <b>Hỏi AI ngay</b> để Google Gemini / Claude đọc trực tiếp 12 cây nến gần nhất và gợi ý kịch bản cho khung giờ đang chọn.</div>
    </div>
  </div>
</section>
'''

JS = r'''
let ntKhungChon = '15m';
let ntHangChon = 'gemini';
let ntTimer = null;
let ntLastData = null;
let ntAllCoins = [];

function ntChonHang(h){
  ntHangChon=h;
  $$('#ntHang button').forEach(b=>b.classList.toggle('on',b.dataset.h===h));
}
function ntVeDsCoin(ds, giu){
  const sel=$('#ntCoin');
  const cur=giu||sel.value||'BTCUSDT';
  sel.innerHTML=ds.map(x=>`<option value="${esc(x.symbol)}">${esc(x.nhan)}</option>`).join('');
  if(ds.some(x=>x.symbol===cur))sel.value=cur;
}
function ntLocCoin(){
  const q=($('#ntTim').value||'').trim().toUpperCase();
  if(!q){ntVeDsCoin(ntAllCoins);return}
  const f=ntAllCoins.filter(x=>x.ma.includes(q)||x.symbol.includes(q));
  ntVeDsCoin(f.length?f:[{symbol:q.endsWith('USDT')?q:q+'USDT',ma:q.replace('USDT',''),nhan:q+' (gõ tay)'}]);
  ntTai();
}
async function ntInitCoins(){
  if(ntAllCoins.length)return;
  try{
    const r=await api('/api/mr/nen-truc-tiep?lenh=ds_coin');
    ntAllCoins=r.coins||[];
  }catch(e){
    ntAllCoins=['BTCUSDT','ETHUSDT','SOLUSDT','BNBUSDT','ZECUSDT'].map(s=>({symbol:s,ma:s.replace('USDT',''),nhan:s.replace('USDT','')+' / USDT'}));
  }
  ntVeDsCoin(ntAllCoins,'BTCUSDT');
}
async function ntMo(){
  await ntInitCoins();
  ntTai();
  if(ntTimer)clearInterval(ntTimer);
  ntTimer=setInterval(()=>{if(trang==='nen-truc-tiep')ntTai(true)},10000);
}
function ntChonKhung(k){
  ntKhungChon=k;
  $$('#ntKhung button').forEach(b=>b.classList.toggle('on',b.dataset.k===k));
  ntTai();
}
function ntFmt(v){
  const n=Number(v);
  if(isNaN(n))return '—';
  if(n>=1000)return n.toLocaleString('vi-VN',{maximumFractionDigits:2});
  if(n>=10)return n.toLocaleString('vi-VN',{maximumFractionDigits:3});
  return n.toLocaleString('vi-VN',{maximumFractionDigits:5});
}
function ntVeCanvas(d){
  const cv=$('#ntCanvas');if(!cv)return;
  const dpr=window.devicePixelRatio||1;
  const W=cv.clientWidth||340, H=260;
  cv.width=Math.round(W*dpr); cv.height=Math.round(H*dpr);
  const ctx=cv.getContext('2d');
  ctx.scale(dpr,dpr);
  const nen=d.nen||[];if(!nen.length)return;
  const e20=d.ema20||[], e50=d.ema50||[];
  const padL=6, padR=54, padT=12, padB=18;
  const cw=W-padL-padR, ch=H-padT-padB;
  let lo=Infinity, hi=-Infinity, vmax=0;
  nen.forEach(x=>{if(x.l<lo)lo=x.l;if(x.h>hi)hi=x.h;if(x.v>vmax)vmax=x.v});
  const sp=Math.max(hi-lo,1e-9);
  lo-=sp*0.05; hi+=sp*0.05;
  const yOf=p=>padT+(hi-p)/(hi-lo)*ch;
  const step=cw/nen.length, bw=Math.max(2,step*0.64);

  // Luoi ngang + gia ben phai
  ctx.strokeStyle='rgba(148,163,184,0.16)'; ctx.lineWidth=1;
  ctx.fillStyle='#94a3b8'; ctx.font='11px system-ui';
  for(let i=0;i<=4;i++){
    const p=lo+(hi-lo)*i/4, y=yOf(p);
    ctx.beginPath(); ctx.moveTo(padL,y); ctx.lineTo(W-padR,y); ctx.stroke();
    ctx.fillText(ntFmt(p), W-padR+4, y+3);
  }
  // Volume + Nen
  nen.forEach((x,i)=>{
    const cx=padL+i*step+step/2;
    const up=x.c>=x.o;
    if(vmax>0){
      const vh=(x.v/vmax)*(ch*0.2);
      ctx.fillStyle=up?'rgba(31,138,86,0.18)':'rgba(192,57,43,0.18)';
      ctx.fillRect(cx-bw/2, padT+ch-vh, bw, vh);
    }
    ctx.strokeStyle=up?'#1f8a56':'#e0574b';
    ctx.fillStyle=up?'#1f8a56':'#e0574b';
    ctx.beginPath(); ctx.moveTo(cx,yOf(x.h)); ctx.lineTo(cx,yOf(x.l)); ctx.stroke();
    const y1=yOf(x.o), y2=yOf(x.c);
    ctx.fillRect(cx-bw/2, Math.min(y1,y2), bw, Math.max(1.5,Math.abs(y2-y1)));
  });
  // EMA20 & EMA50
  const veLine=(arr,col)=>{
    if(!arr.length)return;
    ctx.strokeStyle=col; ctx.lineWidth=1.4; ctx.beginPath();
    arr.forEach((v,i)=>{const cx=padL+i*step+step/2, y=yOf(v); if(i===0)ctx.moveTo(cx,y); else ctx.lineTo(cx,y)});
    ctx.stroke();
  };
  veLine(e20,'#f59e0b'); veLine(e50,'#3b82f6');
  // Duong gia hien tai
  const last=nen[nen.length-1], yl=yOf(last.c);
  ctx.setLineDash([4,3]); ctx.strokeStyle='#38bdf8'; ctx.beginPath(); ctx.moveTo(padL,yl); ctx.lineTo(W-padR,yl); ctx.stroke();
  ctx.setLineDash([]);
}
async function ntTai(imLang){
  const sym=$('#ntCoin').value||'BTCUSDT';
  try{
    const d=await api('/api/mr/nen-truc-tiep?lenh=nen&coin='+encodeURIComponent(sym)+'&khung='+encodeURIComponent(ntKhungChon));
    ntLastData=d;
    const pt=d.pt;
    $('#ntTen').textContent=`${d.symbol} · Khung ${d.khung}`;
    $('#ntGia').textContent='$'+ntFmt(pt.gia);
    $('#ntDoi').innerHTML=`<span class="pill ${pt.doi_nen_pt>=0?'ok':'er'}">${pt.doi_nen_pt>=0?'+':''}${pt.doi_nen_pt}% (nến này)</span>`;
    const m=Math.floor(pt.con_giay/60), s=pt.con_giay%60;
    $('#ntDem').textContent=`Đóng nến sau: ${m}p ${String(s).padStart(2,'0')}s`;
    $('#ntGio').textContent='Live '+d.gio;
    ntVeCanvas(d);
    $('#ntDocNen').innerHTML=`
      <div class="nh-hd"><h2 style="margin:0">Đọc nến hiện tại (${esc(d.khung)})</h2><span class="pill ${esc(pt.mau_nen_cls)}">${esc(pt.mau_nen)}</span></div>
      <div class="sm" style="margin:4px 0 8px">${esc(pt.mau_nen_giai_thich)}</div>
      <div class="tv-mini" style="margin-bottom:8px">
        <div><span>Xu hướng</span><b class="${esc(pt.xu_huong_mau)}">${esc(pt.xu_huong)}</b></div>
        <div><span>RSI(14) · Vol</span><b>${pt.rsi14} · ${pt.vol_x}x TB20</b></div>
        <div><span>Hỗ trợ / Kháng cự</span><b>${ntFmt(pt.ho_tro)} – ${ntFmt(pt.khang_cu)}</b></div>
      </div>
      <div style="font-weight:600;margin-bottom:4px">${esc(pt.ket_luan)}</div>
      ${(pt.goi_y||[]).map(g=>`<div class="mu sm">• ${esc(g)}</div>`).join('')}
    `;
  }catch(e){
    if(!imLang)$('#ntDocNen').innerHTML='<div class="empty" style="color:var(--er)">'+esc(e.message)+'</div>';
  }
}
async function ntHoiAi(){
  const sym=$('#ntCoin').value||'BTCUSDT';
  const nut=$('#ntNutAi');
  nut.disabled=true; nut.textContent='AI đang đọc…';
  $('#ntAiKq').innerHTML='<div class="mu sm">Đang gửi dữ liệu nến thật cho AI phân tích…</div>';
  try{
    const r=await api('/api/mr/nen-truc-tiep?lenh=tu_van_ai&coin='+encodeURIComponent(sym)+'&khung='+encodeURIComponent(ntKhungChon)+'&hang='+encodeURIComponent(ntHangChon));
    $('#ntAiKq').innerHTML=`
      <div class="mu sm" style="margin-bottom:6px">Nguồn: <b>${esc(r.nguon)}</b>${r.gio?' · '+esc(r.gio):''}</div>
      <div style="white-space:pre-wrap;line-height:1.55;font-size:13.5px">${esc(r.noi_dung)}</div>`;
  }catch(e){
    $('#ntAiKq').innerHTML='<div style="color:var(--er)">'+esc(e.message)+'</div>';
  }finally{
    nut.disabled=false; nut.textContent='Hỏi AI ngay';
  }
}
'''

TRANG = dict(
    ma='nen-truc-tiep',
    ten='Nến trực tiếp & AI',
    icon=ICON,
    thu_tu=3,
    html=HTML,
    js=JS,
    khi_mo='ntMo()',
    get={'ds_coin': api_ds_coin, 'nen': api_nen, 'tu_van_ai': api_tu_van_ai},
)
