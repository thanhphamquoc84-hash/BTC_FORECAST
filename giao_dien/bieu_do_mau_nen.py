# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRICH XUAT VI DU NEN THUC TE TU BINANCE & VE BIEU DO SVG (chi thu vien chuan)

Dung chung cho trang_mau_nen_tang.py va trang_mau_nen_giam.py:
  - cat_cua_so(nen, i, so_nen): cat ~18 cay nen that quanh vi tri mau (truoc + mau + sau) de ve bieu do.
  - vi_du_thuc_te(goc, huong): quet nguoc tu moi nhat ve cu tren BTCUSDT khung 1h (du lieu Binance trong data/btc.sqlite,
    che do chi doc mode=ro, cache theo mtime) de tim 1 vi du thuc te gan nhat cho moi mau trong 18 mau tang / 18 mau giam.
  - JS_BIEU_DO_THUC_TE: ham JS ve bieu do nen thuc te dang SVG sac net, co khung highlight cum nen mau + luoi gia + dien bien 4 nen sau.
"""
import os, sqlite3, sys, threading, time

_LOCK = threading.Lock()
_CACHE = {'mtime': 0.0, 'data': {1: {}, -1: {}}}


def _nap_mh():
    thu_muc = os.path.dirname(os.path.abspath(__file__))
    if thu_muc not in sys.path:
        sys.path.insert(0, thu_muc)
    import mau_hinh_nen as MH
    return MH


def cat_cua_so(nen, i, so_nen, truoc=9, sau=5, huong=1):
    """Cat cua so nen thuc te quanh mau ket thuc tai chi so i (do dai so_nen)."""
    n_len = len(nen)
    s_mau = max(0, i - so_nen + 1)
    bd = max(0, s_mau - truoc)
    kt = min(n_len, i + 1 + sau)
    sub = nen[bd:kt]
    if not sub:
        return None
    ret_4n = None
    if i + 4 < n_len and nen[i + 1]['o'] > 0:
        vao = nen[i + 1]['o']
        ra = nen[i + 4]['c']
        r = (ra - vao) / vao if huong > 0 else (vao - ra) / vao
        ret_4n = round(r * 100.0, 2)
    return {
        'nen': [[int(x['t']), round(x['o'], 4), round(x['h'], 4), round(x['l'], 4), round(x['c'], 4)] for x in sub],
        'bat_dau': s_mau - bd,
        'ket_thuc': i - bd,
        'gio': time.strftime('%H:%M %d/%m/%Y', time.localtime(nen[i]['t'] / 1000.0)),
        'gia_dong': round(nen[i]['c'], 4),
        'ret_4n': ret_4n,
    }


def vi_du_thuc_te(goc, huong=1):
    """Tra dict ma -> vi du nen thuc te (BTCUSDT 1h tu Binance) cho 18 mau tang (huong=1) hoac giam (huong=-1)."""
    db_path = os.path.join(goc, 'data', 'btc.sqlite')
    if not os.path.isfile(db_path):
        return {}
    try:
        mt = os.path.getmtime(db_path)
    except OSError:
        return {}
    with _LOCK:
        if _CACHE['mtime'] == mt and _CACHE['data'].get(huong):
            return _CACHE['data'][huong]

    MH = _nap_mh()
    can_tim = {1: {ma for ma, v in MH.MAU.items() if v[2] == 1}, -1: {ma for ma, v in MH.MAU.items() if v[2] == -1}}
    kq = {1: {}, -1: {}}

    try:
        uri = 'file:%s?mode=ro' % db_path.replace('\\', '/')
        c = sqlite3.connect(uri, uri=True, timeout=5)
        rows = c.execute(
            "SELECT open_time, open, high, low, close, volume FROM klines "
            "WHERE symbol='BTCUSDT' AND interval='1h' ORDER BY open_time"
        ).fetchall()
        c.close()
    except Exception:
        return {}

    if len(rows) < 60:
        return {}

    nen = [{'t': int(r[0]), 'o': float(r[1]), 'h': float(r[2]), 'l': float(r[3]), 'c': float(r[4]), 'v': float(r[5])} for r in rows]
    atr = MH._atr_ds(nen)
    n_len = len(nen)

    # Quet nguoc tu moi nhat ve cu: uu tien chon vi du chuan da duoc XAC NHAN (di dung huong); fallback lay mau gan nhat
    du_phong = {1: {}, -1: {}}
    for i in range(n_len - 6, 20, -1):
        if not can_tim[1] and not can_tim[-1]:
            break
        mas = MH.mau_tai(nen, i, atr)
        if not mas:
            continue
        for ma in mas:
            h = MH.MAU[ma][2]
            if h not in (1, -1) or ma not in can_tim[h]:
                continue
            so_nen = MH.MAU[ma][3]
            tt = MH._trang_thai(nen, i, h, so_nen)
            cs = cat_cua_so(nen, i, so_nen, truoc=9, sau=5, huong=h)
            if not cs:
                continue
            cs['symbol'] = 'BTCUSDT'
            cs['khung'] = '1h'
            cs['trang_thai'] = tt
            if ma not in du_phong[h]:
                du_phong[h][ma] = cs
            if tt == 'xac_nhan' and (cs['ret_4n'] is None or cs['ret_4n'] > 0):
                kq[h][ma] = cs
                can_tim[h].discard(ma)

    for h in (1, -1):
        for ma, cs in du_phong[h].items():
            kq[h].setdefault(ma, cs)

    with _LOCK:
        _CACHE['mtime'] = mt
        _CACHE['data'] = kq
    return kq.get(huong, {})


def _nap_nt():
    thu_muc = os.path.dirname(os.path.abspath(__file__))
    if thu_muc not in sys.path:
        sys.path.insert(0, thu_muc)
    import trang_nen_truc_tiep as NT
    return NT


def _fmt_g(v, ref):
    return round(v, 4 if ref < 10 else (3 if ref < 100 else 2))


def _nhan_dinh_phan_mem(nen, khung, dang_tao, vua_dong, atr):
    """Tong hop nhan dinh tu dong cua Phan mem (EMA20/50, RSI14, ATR14, Vol, HT/KC 24 nen + mau hinh) va 2 kich ban Mua/Ban."""
    NT = _nap_nt()
    closes = [x['c'] for x in nen]
    e20 = NT._ema(closes, 20)[-1]
    e50 = NT._ema(closes, 50)[-1]
    rsi = NT._rsi(closes, 14)
    a = atr[-1] if atr else max(nen[-1]['h'] - nen[-1]['l'], 1e-8)
    cur = nen[-1]
    gia = cur['c']
    vols = [x['v'] for x in nen[-21:-1]]
    v_tb = (sum(vols) / len(vols)) if vols else (cur['v'] or 1.0)
    vol_x = cur['v'] / v_tb if v_tb > 0 else 1.0
    win = nen[-25:-1] if len(nen) > 25 else nen[:-1]
    ht24 = min(x['l'] for x in win) if win else cur['l']
    kc24 = max(x['h'] for x in win) if win else cur['h']

    if gia > e20 and e20 > e50:
        xh, xh_cls, diem = 'TĂNG (giá > EMA20 > EMA50)', 'ok', 1
    elif gia < e20 and e20 < e50:
        xh, xh_cls, diem = 'GIẢM (giá < EMA20 < EMA50)', 'er', -1
    else:
        xh, xh_cls, diem = 'ĐI NGANG / CHUYỂN PHA', 'wa', 0

    for m in dang_tao:
        if m['huong'] > 0:
            diem += 1
        elif m['huong'] < 0:
            diem -= 1
    for m in vua_dong:
        if 'XÁC NHẬN tăng' in m.get('dien_bien', ''):
            diem += 1
        elif 'XÁC NHẬN giảm' in m.get('dien_bien', ''):
            diem -= 1

    ly_do = []
    if rsi >= 70:
        ly_do.append('RSI %.1f đang vùng quá mua – tránh FOMO mua đuổi.' % rsi)
    elif rsi <= 30:
        ly_do.append('RSI %.1f đang vùng quá bán – tránh đuổi Short sát đáy.' % rsi)
    else:
        ly_do.append('RSI %.1f ở vùng trung tính.' % rsi)
    if kc24 - gia <= 0.45 * a:
        ly_do.append('Giá đang áp sát kháng cự 24 nến (%s) – dễ có nhịp chốt lời / rút râu.' % _fmt_g(kc24, gia))
    elif gia - ht24 <= 0.45 * a:
        ly_do.append('Giá đang sát hỗ trợ 24 nến (%s) – dễ có lực cầu bắt đáy.' % _fmt_g(ht24, gia))
    if vol_x >= 1.5:
        ly_do.append('Khối lượng %.2fx TB20 – dòng tiền tham gia mạnh.' % vol_x)
    elif vol_x < 0.7:
        ly_do.append('Khối lượng còn thấp (%.2fx TB20) – tín hiệu dễ nhiễu.' % vol_x)

    if diem >= 1 and rsi < 70 and (kc24 - gia) > 0.35 * a:
        hanh_dong, hd_cls = 'ƯU TIÊN CANH MUA (LONG) KHI HỒI NHẸ', 'ok'
    elif diem <= -1 and rsi > 30 and (gia - ht24) > 0.35 * a:
        hanh_dong, hd_cls = 'ƯU TIÊN CANH BÁN (SHORT) KHI HỒI TEST', 'er'
    elif diem >= 1 and (rsi >= 70 or (kc24 - gia) <= 0.35 * a):
        hanh_dong, hd_cls = 'KHÔNG MUA ĐUỔI – CHỜ HỒI HOẶC ĐÓNG NẾN XÁC NHẬN', 'wa'
    elif diem <= -1 and (rsi <= 30 or (gia - ht24) <= 0.35 * a):
        hanh_dong, hd_cls = 'KHÔNG BÁN ĐUỔI – CHỜ HỒI TEST KHÁNG CỰ', 'wa'
    else:
        hanh_dong, hd_cls = 'ĐỨNG NGOÀI – CHỜ ĐÓNG NẾN PHÁ BIÊN', 'wa'

    lo3 = min(x['l'] for x in nen[-3:])
    hi3 = max(x['h'] for x in nen[-3:])
    l_v1, l_v2 = _fmt_g(gia - 0.45 * a, gia), _fmt_g(gia - 0.1 * a, gia)
    l_sl = _fmt_g(min(lo3, e20) - 0.25 * a, gia)
    l_tp1, l_tp2 = _fmt_g(gia + 1.2 * a, gia), _fmt_g(max(kc24, gia + 2.2 * a), gia)

    s_v1, s_v2 = _fmt_g(gia + 0.1 * a, gia), _fmt_g(gia + 0.45 * a, gia)
    s_sl = _fmt_g(max(hi3, e20) + 0.25 * a, gia)
    s_tp1, s_tp2 = _fmt_g(gia - 1.2 * a, gia), _fmt_g(min(ht24, gia - 2.2 * a), gia)

    gk, ak = NT._lay_key_ai()
    return {
        'xu_huong': xh, 'xu_huong_cls': xh_cls,
        'ema20': _fmt_g(e20, gia), 'ema50': _fmt_g(e50, gia),
        'rsi14': round(rsi, 1), 'atr14': _fmt_g(a, gia), 'vol_x': round(vol_x, 2),
        'ht24': _fmt_g(ht24, gia), 'kc24': _fmt_g(kc24, gia),
        'hanh_dong': hanh_dong, 'hanh_dong_cls': hd_cls,
        'ly_do': ly_do,
        'kb_mua': 'Vùng chờ mua: %s – %s | SL dưới %s | TP1 %s · TP2 %s' % (l_v1, l_v2, l_sl, l_tp1, l_tp2),
        'kb_ban': 'Vùng chờ bán (khi có nến đỏ từ chối): %s – %s | SL trên %s | TP1 %s · TP2 %s' % (s_v1, s_v2, s_sl, s_tp1, s_tp2),
        'ai_san_sang': {'gemini': bool(gk), 'claude': bool(ak)},
    }


def ai_nhan_dinh_mau(sym, khung, chon, nen, khach=None, la_admin=False):
    """Goi Google Gemini hoac Claude nhan dinh truc tiep 3 nen hien tai & chien luoc mua/ban (dung chung rate-limit)."""
    NT = _nap_nt()
    gk, ak = NT._lay_key_ai()
    if not gk and not ak:
        return {
            'ok': False,
            'nguon': 'Chưa cấu hình API Key AI',
            'noi_dung': 'Máy chủ chưa có GEMINI_API_KEY hoặc ANTHROPIC_API_KEY trong file .env (hoặc data/ai_config.json).',
        }
    key_cache = ('mau_nen', sym, khung, chon)
    now = time.time()
    with NT._AI_LOCK:
        cu = NT._AI_LAST.get(key_cache)
        if cu and now - cu[0] < 12:
            return cu[1]
    NT._kiem_gioi_han_ai(khach, la_admin, now=now)
    ht = phan_tich_hien_tai(nen, khung, sym)
    cl = ht['chien_luoc']
    ba_txt = '\n'.join(
        '  - %s (%s): %s %+.2f%% | O=%s H=%s L=%s C=%s | Thân %d%% RâuTrên %d%% RâuDưới %d%%' % (
            b['nhan'], b['gio'], 'XANH' if b['tang'] else 'ĐỎ', b['doi_pt'], b['o'], b['h'], b['l'], b['c'],
            int(b['than_pt']), int(b['rau_tren_pt']), int(b['rau_duoi_pt'])
        ) for b in ht['ba_nen']
    )
    dt_txt = ', '.join('%s (%s)' % (m['ten'], 'Tăng' if m['huong'] > 0 else ('Giảm' if m['huong'] < 0 else 'Trung tính')) for m in ht['dang_tao']) or 'chưa tạo mẫu cứng'
    vd_txt = '; '.join('%s (%s – %s)' % (m['ten'], m['vi_tri_nen'], m['dien_bien']) for m in ht['vua_dong']) or 'không có'
    prompt = (
        'Bạn là chuyên gia phân tích hành động giá (Price Action) và mẫu hình nến tiền mã hóa. '
        'Hãy dựa trên dữ liệu THẬT sau từ Binance để đưa ra nhận định chiến lược ngắn gọn bằng tiếng Việt (tối đa 12 dòng):\n'
        '- Coin: %s | Khung: %s | Giá hiện tại: %s (còn %d phút đóng nến)\n'
        '- Xu hướng EMA: %s | EMA20=%s | EMA50=%s | RSI(14)=%s | ATR(14)=%s | Vol=%.2fx TB20\n'
        '- Hỗ trợ 24 nến: %s | Kháng cự 24 nến: %s\n'
        '- Mẫu trên cây nến đang chạy: %s\n'
        '- Mẫu ở 2 nến vừa đóng: %s\n'
        '- 3 cây nến mới nhất:\n%s\n'
        '- Nhận định tự động của Phần mềm: %s\n\n'
        'Trả lời đúng 4 mục ngắn gọn, rõ ràng:\n'
        '1. ĐỌC 3 NẾN HIỆN TẠI: phe mua hay phe bán đang kiểm soát?\n'
        '2. CHIẾN LƯỢC ƯU TIÊN: nên MUA (Long), BÁN (Short) hay ĐỨNG NGOÀI chờ đóng nến?\n'
        '3. KẾ HOẠCH LỆNH THAM KHẢO: vùng vào hợp lý, mức cắt lỗ (SL) và mục tiêu gần (TP).\n'
        '4. RỦI RO CẦN NÉ: 1 cảnh báo cụ thể theo RSI/kháng cự/xu hướng hiện tại.'
    ) % (
        sym, khung, ht['gia'], ht['con_giay'] // 60,
        cl['xu_huong'], cl['ema20'], cl['ema50'], cl['rsi14'], cl['atr14'], cl['vol_x'],
        cl['ht24'], cl['kc24'], dt_txt, vd_txt, ba_txt, cl['hanh_dong']
    )
    if chon == 'claude' and ak:
        txt, nguon = NT._goi_claude(ak, prompt), 'Claude (Anthropic)'
    elif chon == 'gemini' and gk:
        txt, nguon = NT._goi_gemini(gk, prompt), 'Google Gemini 2.5 Flash'
    elif gk:
        txt, nguon = NT._goi_gemini(gk, prompt), 'Google Gemini 2.5 Flash'
    else:
        txt, nguon = NT._goi_claude(ak, prompt), 'Claude (Anthropic)'
    kq = {'ok': True, 'nguon': nguon, 'noi_dung': txt, 'gio': time.strftime('%H:%M:%S', time.localtime())}
    with NT._AI_LOCK:
        NT._AI_LAST[key_cache] = (now, kq)
    return kq


KHUNG_MS = {'5m': 300000, '15m': 900000, '1h': 3600000, '4h': 14400000, '1d': 86400000}


def phan_tich_hien_tai(nen, khung, sym='BTCUSDT'):
    """Phan tich 2-3 nen moi nhat (gom ca cay nen DANG CHAY) xem dang hinh thanh / chay theo mo hinh nao."""
    if not nen or len(nen) < 6:
        return None
    MH = _nap_mh()
    atr = MH._atr_ds(nen)
    n = len(nen)
    cur = nen[-1]
    now_ms = int(time.time() * 1000)
    con_giay = max(0, int((cur['t'] + KHUNG_MS.get(khung, 3600000) - now_ms) // 1000))

    # 1. Mau dang hinh thanh tren chinh cay nen DANG CHAY (neu dong nen o gia hien tai)
    dang_tao = []
    for ma in MH.mau_tai(nen, n - 1, atr):
        ten, en, huong, so_nen, y_nghia, _ = MH.MAU[ma]
        dang_tao.append({
            'ma': ma, 'ten': ten, 'en': en, 'huong': huong, 'so_nen': so_nen, 'y_nghia': y_nghia,
            'vi_tri_nen': 'đang chạy (chưa đóng)',
        })

    # 2. Mau o 2 nen VUA DONG gan nhat (n-2 va n-3) + cay dang chay dang xac nhan hay phu dinh
    vua_dong = []
    for idx, nhan in ((n - 2, 'nến vừa đóng (-1)'), (n - 3, '2 nến trước (-2)')):
        if idx < 2:
            continue
        for ma in MH.mau_tai(nen, idx, atr):
            ten, en, huong, so_nen, y_nghia, _ = MH.MAU[ma]
            lo = min(z['l'] for z in nen[max(0, idx - so_nen + 1):idx + 1])
            hi = max(z['h'] for z in nen[max(0, idx - so_nen + 1):idx + 1])
            if huong > 0:
                dien_bien = 'nến đang chạy đang XÁC NHẬN tăng' if cur['c'] > nen[idx]['c'] else ('nến đang chạy đang PHỦ ĐỊNH' if cur['c'] < lo else 'đang đi ngang trong vùng mẫu')
            elif huong < 0:
                dien_bien = 'nến đang chạy đang XÁC NHẬN giảm' if cur['c'] < nen[idx]['c'] else ('nến đang chạy đang PHỦ ĐỊNH' if cur['c'] > hi else 'đang đi ngang trong vùng mẫu')
            else:
                dien_bien = 'mẫu trung tính – chờ phá biên'
            vua_dong.append({
                'ma': ma, 'ten': ten, 'en': en, 'huong': huong, 'so_nen': so_nen, 'y_nghia': y_nghia,
                'vi_tri_nen': nhan, 'dien_bien': dien_bien,
                'gio': time.strftime('%H:%M %d/%m', time.localtime(nen[idx]['t'] / 1000.0)),
            })

    # 3. Tom tat 3 cay nen cuoi (o, h, l, c, doi %, mau, ty le rau)
    ba_nen = []
    for offset, nhan in ((-3, 'Nến -2 (đã đóng)'), (-2, 'Nến -1 (vừa đóng)'), (-1, 'Nến hiện tại (đang chạy)')):
        x = nen[offset]
        doi = ((x['c'] - x['o']) / x['o'] * 100.0) if x['o'] else 0.0
        rg = max(x['h'] - x['l'], 1e-12)
        th = abs(x['c'] - x['o'])
        r_tren = (x['h'] - max(x['o'], x['c'])) / rg * 100.0
        r_duoi = (min(x['o'], x['c']) - x['l']) / rg * 100.0
        ba_nen.append({
            'nhan': nhan,
            'gio': time.strftime('%H:%M %d/%m', time.localtime(x['t'] / 1000.0)),
            'o': round(x['o'], 4), 'h': round(x['h'], 4), 'l': round(x['l'], 4), 'c': round(x['c'], 4),
            'doi_pt': round(doi, 2),
            'tang': x['c'] >= x['o'],
            'than_pt': round(th / rg * 100.0, 0),
            'rau_tren_pt': round(r_tren, 0),
            'rau_duoi_pt': round(r_duoi, 0),
        })

    # Bieu do 16 nen cuoi cung (highlight 3 nen moi nhat)
    sub = nen[-16:]
    bd = {
        'nen': [[int(x['t']), round(x['o'], 4), round(x['h'], 4), round(x['l'], 4), round(x['c'], 4)] for x in sub],
        'bat_dau': max(0, len(sub) - 3),
        'ket_thuc': len(sub) - 1,
        'gio': time.strftime('%H:%M %d/%m/%Y', time.localtime(cur['t'] / 1000.0)) + ' (đang chạy)',
        'gia_dong': round(cur['c'], 4),
        'ret_4n': None,
        'symbol': sym,
        'khung': khung,
    }
    xu = MH.TEN_XH.get(MH._xu_huong(nen, n - 1, atr[n - 2] if n >= 2 else atr[-1]), '')
    return {
        'symbol': sym,
        'khung': khung,
        'gia': cur['c'],
        'con_giay': con_giay,
        'xu_huong': xu,
        'dang_tao': dang_tao,
        'vua_dong': vua_dong,
        'ba_nen': ba_nen,
        'bieu_do': bd,
        'chien_luoc': _nhan_dinh_phan_mem(nen, khung, dang_tao, vua_dong, atr),
    }


JS_BIEU_DO_THUC_TE = r'''
function veBieuDoNenThucTe(bd, laTang, cao){
  if(!bd || !bd.nen || !bd.nen.length) return '';
  const nen = bd.nen;
  const W = 420, H = cao || 138;
  const padL = 8, padR = 54, padT = 16, padB = 18;
  const cw = W - padL - padR, ch = H - padT - padB;
  let lo = Infinity, hi = -Infinity;
  for(const x of nen){ if(x[3] < lo) lo = x[3]; if(x[2] > hi) hi = x[2]; }
  const rng = Math.max(hi - lo, 1e-8);
  lo -= rng * 0.08; hi += rng * 0.08;
  const yOf = p => padT + (hi - p) / (hi - lo) * ch;
  const step = cw / nen.length;
  const bw = Math.max(3, Math.min(13, step * 0.62));
  const xOf = idx => padL + (idx + 0.5) * step;

  const hlCol = laTang ? 'rgba(31,138,86,0.13)' : 'rgba(192,57,43,0.13)';
  const hlBd = laTang ? '#1f8a56' : '#c0392b';
  const i0 = Math.max(0, bd.bat_dau || 0), i1 = Math.min(nen.length - 1, bd.ket_thuc || 0);
  const hx = padL + i0 * step + 1;
  const hw = Math.max(step - 2, (i1 - i0 + 1) * step - 2);

  let out = `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:${H}px;display:block" xmlns="http://www.w3.org/2000/svg">`;
  // Luoi gia 3 muc
  for(let k = 0; k <= 2; k++){
    const p = hi - (hi - lo) * (k / 2);
    const y = padT + ch * (k / 2);
    out += `<line x1="${padL}" y1="${y.toFixed(1)}" x2="${W - padR}" y2="${y.toFixed(1)}" stroke="var(--bd)" stroke-dasharray="2,3" stroke-width="1"/>`;
    const pTxt = p >= 1000 ? p.toFixed(0) : (p >= 10 ? p.toFixed(2) : p.toFixed(4));
    out += `<text x="${W - padR + 4}" y="${(y + 3.5).toFixed(1)}" fill="var(--mu)" font-size="9.5">${pTxt}</text>`;
  }
  // Khung highlight cum nen mau
  out += `<rect x="${hx.toFixed(1)}" y="${padT - 2}" width="${hw.toFixed(1)}" height="${ch + 4}" rx="4" fill="${hlCol}" stroke="${hlBd}" stroke-dasharray="3,2" stroke-width="1.1"/>`;

  // Ve tung cay nen that
  for(let idx = 0; idx < nen.length; idx++){
    const [, o, h, l, c] = nen[idx];
    const up = c >= o;
    const col = up ? '#1f8a56' : '#c0392b';
    const x = xOf(idx);
    const yh = yOf(h), yl = yOf(l), yo = yOf(o), yc = yOf(c);
    const top = Math.min(yo, yc), bh = Math.max(Math.abs(yc - yo), 1.5);
    const inMau = idx >= i0 && idx <= i1;
    out += `<line x1="${x.toFixed(1)}" y1="${yh.toFixed(1)}" x2="${x.toFixed(1)}" y2="${yl.toFixed(1)}" stroke="${col}" stroke-width="${inMau ? 1.7 : 1.2}"/>`;
    out += `<rect x="${(x - bw/2).toFixed(1)}" y="${top.toFixed(1)}" width="${bw.toFixed(1)}" height="${bh.toFixed(1)}" rx="1" fill="${col}" ${inMau ? 'stroke="var(--fg)" stroke-opacity="0.35" stroke-width="0.7"' : ''}/>`;
  }

  // Mui ten chi vao nen ket thuc mau
  const xm = xOf(i1);
  if(laTang){
    const ym = Math.min(H - 6, yOf(nen[i1][3]) + 11);
    out += `<text x="${xm.toFixed(1)}" y="${ym.toFixed(1)}" text-anchor="middle" fill="#1f8a56" font-size="11" font-weight="700">▲</text>`;
  }else{
    const ym = Math.max(11, yOf(nen[i1][2]) - 4);
    out += `<text x="${xm.toFixed(1)}" y="${ym.toFixed(1)}" text-anchor="middle" fill="#c0392b" font-size="11" font-weight="700">▼</text>`;
  }

  // Tieu de goc trai & moc thoi gian
  const sym = bd.symbol || 'BTCUSDT', kf = bd.khung || '1h';
  const retTxt = (bd.ret_4n !== null && bd.ret_4n !== undefined)
    ? ` · Sau 4 nến (${laTang ? 'Long' : 'Short'}): ${bd.ret_4n > 0 ? '+' : ''}${bd.ret_4n.toFixed(2)}%`
    : '';
  out += `<text x="${padL + 2}" y="11" fill="var(--mu)" font-size="9.5" font-weight="600">Biểu đồ thật Binance: ${esc(sym)} (${esc(kf)}) · ${esc(bd.gio || '')}${esc(retTxt)}</text>`;
  out += `<text x="${padL + 2}" y="${H - 4}" fill="var(--mu)" font-size="9">← ${i0} nến trước</text>`;
  out += `<text x="${W - padR - 2}" y="${H - 4}" text-anchor="end" fill="var(--mu)" font-size="9">${nen.length - 1 - i1} nến sau →</text>`;
  out += '</svg>';
  return `<div style="background:var(--bg);border:1px solid var(--bd);border-radius:9px;padding:4px 6px;overflow:hidden">${out}</div>`;
}

function veKhoiNenHienTai(ht, hamVeBd, maTrang){
  if(!ht) return '';
  const phut = Math.floor((ht.con_giay || 0) / 60), giay = (ht.con_giay || 0) % 60;
  const conTxt = phut >= 60 ? `${Math.floor(phut/60)}g ${phut%60}p` : `${phut}p ${giay}s`;
  const tagHuong = h => h > 0 ? '<span class="pill ok">TĂNG</span>' : (h < 0 ? '<span class="pill er">GIẢM</span>' : '<span class="pill wa">TRUNG TÍNH</span>');
  let mauHtml = '';
  if(ht.dang_tao && ht.dang_tao.length){
    mauHtml += ht.dang_tao.map(m =>
      `<div style="padding:6px 9px;border-radius:8px;background:var(--bg);margin-top:6px">` +
      `${tagHuong(m.huong)} <b>${esc(m.ten)}</b> <span class="sm mu">(${esc(m.en)} · ${m.so_nen} nến · <i>đang hình thành trên nến chạy</i>)</span>` +
      `<div class="sm" style="margin-top:2px">${esc(m.y_nghia)}</div></div>`
    ).join('');
  }else{
    mauHtml += `<div class="sm mu" style="margin-top:6px">• Cây nến đang chạy <b>chưa tạo thành mẫu hình hoàn chỉnh</b> tại mức giá hiện tại (${esc(ht.xu_huong || '')}).</div>`;
  }
  if(ht.vua_dong && ht.vua_dong.length){
    mauHtml += ht.vua_dong.map(m =>
      `<div style="padding:6px 9px;border-radius:8px;background:var(--bg);margin-top:6px">` +
      `${tagHuong(m.huong)} <b>${esc(m.ten)}</b> <span class="sm mu">(${esc(m.vi_tri_nen)} · ${esc(m.gio)})</span>` +
      `<div class="sm" style="margin-top:2px"><b>Diễn biến hiện tại:</b> ${esc(m.dien_bien)}</div></div>`
    ).join('');
  }else{
    mauHtml += `<div class="sm mu" style="margin-top:4px">• 2 nến vừa đóng gần nhất cũng không nằm trong mẫu hình kinh điển nào (thị trường đang đi bình thường).</div>`;
  }
  const baHtml = (ht.ba_nen || []).map(x => {
    const col = x.tang ? 'var(--ok)' : 'var(--er)';
    return `<div style="background:var(--bg);border:1px solid var(--bd);border-radius:8px;padding:6px 8px;font-size:12px">` +
      `<div style="font-weight:700;font-size:11px;color:var(--mu)">${esc(x.nhan)} · ${esc(x.gio)}</div>` +
      `<div style="color:${col};font-weight:700">${x.tang ? 'XANH' : 'ĐỎ'} (${x.doi_pt > 0 ? '+' : ''}${x.doi_pt.toFixed(2)}%) · Đóng: ${x.c}</div>` +
      `<div class="sm mu">Thân ${x.than_pt}% · Râu trên ${x.rau_tren_pt}% · Râu dưới ${x.rau_duoi_pt}%</div></div>`;
  }).join('');

  // Khoi nhan dinh tu dong cua Phan mem + Nut hoi AI Gemini / Claude
  let clHtml = '';
  if(ht.chien_luoc){
    const cl = ht.chien_luoc;
    const aiId = 'aiBox_' + (maTrang || 'mnt').replace(/[^a-z0-9]/gi, '');
    const gk = cl.ai_san_sang && cl.ai_san_sang.gemini;
    const ak = cl.ai_san_sang && cl.ai_san_sang.claude;
    const lyDo = (cl.ly_do || []).map(t => `<li>${esc(t)}</li>`).join('');
    clHtml = `<div style="margin-top:10px;border-top:1px dashed var(--bd);padding-top:10px">` +
      `<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">` +
        `<div><b>Nhận định chiến lược của Phần mềm</b> <span class="pill ${esc(cl.hanh_dong_cls)}">${esc(cl.hanh_dong)}</span></div>` +
        `<div class="sm mu">EMA20: <b>${cl.ema20}</b> · EMA50: <b>${cl.ema50}</b> · RSI: <b>${cl.rsi14}</b> · Vol: <b>${cl.vol_x}x</b> · HT/KC: <b>${cl.ht24} – ${cl.kc24}</b></div>` +
      `</div>` +
      `<ul style="margin:6px 0 8px 18px;padding:0;font-size:12.5px;line-height:1.5;color:var(--mu)">${lyDo}</ul>` +
      `<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(280px,100%),1fr));gap:8px;font-size:12.5px">` +
        `<div style="background:var(--bg);border-left:3px solid var(--ok);border-radius:8px;padding:8px 10px"><b>Kịch bản MUA (Long):</b><div style="margin-top:2px">${esc(cl.kb_mua)}</div></div>` +
        `<div style="background:var(--bg);border-left:3px solid var(--er);border-radius:8px;padding:8px 10px"><b>Kịch bản BÁN (Short):</b><div style="margin-top:2px">${esc(cl.kb_ban)}</div></div>` +
      `</div>` +
      `<div style="margin-top:10px;display:flex;align-items:center;gap:8px;flex-wrap:wrap">` +
        `<b class="sm">Nhận định từ AI:</b>` +
        `<button class="btn pri sm" onclick="hoiAiMau('${esc(maTrang || 'mau-nen-tang')}','${esc(ht.symbol)}','${esc(ht.khung)}','gemini','${aiId}',this)">${gk ? 'Hỏi AI Gemini nhận định' : 'AI Gemini (chưa có key)'}</button>` +
        `<button class="btn sm" onclick="hoiAiMau('${esc(maTrang || 'mau-nen-tang')}','${esc(ht.symbol)}','${esc(ht.khung)}','claude','${aiId}',this)">${ak ? 'Hỏi AI Claude nhận định' : 'AI Claude (chưa có key)'}</button>` +
        `<span class="sm mu">Tham khảo, không phải khuyến nghị đầu tư</span>` +
      `</div>` +
      `<div id="${aiId}" style="margin-top:8px"></div>` +
    `</div>`;
  }

  const laTang = (ht.dang_tao && ht.dang_tao[0]) ? ht.dang_tao[0].huong >= 0 : (ht.ba_nen && ht.ba_nen[2] ? ht.ba_nen[2].tang : true);
  return `<div style="border:2px solid var(--in);border-radius:12px;padding:12px 14px;margin-bottom:12px;background:var(--card)">` +
    `<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">` +
      `<div><b>3 nến hiện tại đang chạy (${esc(ht.symbol)} · ${esc(ht.khung)})</b> <span class="sm mu">· ${esc(ht.xu_huong || '')}</span></div>` +
      `<span class="pill in">Còn ${esc(conTxt)} đóng nến · Giá ${ht.gia}</span>` +
    `</div>` +
    `<div style="margin-top:8px">${hamVeBd(ht.bieu_do, laTang, 150)}</div>` +
    `<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:6px;margin-top:8px">${baHtml}</div>` +
    `${mauHtml}${clHtml}</div>`;
}

async function hoiAiMau(maTrang, coin, khung, hang, boxId, btn){
  const box = document.getElementById(boxId);
  if(!box) return;
  if(btn) btn.disabled = true;
  box.innerHTML = `<div class="sm mu" style="padding:8px 10px;background:var(--bg);border-radius:8px">Đang gửi dữ liệu 3 nến hiện tại &amp; chỉ báo cho AI (${esc(hang.toUpperCase())}) phân tích…</div>`;
  try{
    const d = await api(`/api/mr/${encodeURIComponent(maTrang)}?lenh=ai_nhan_dinh&coin=${encodeURIComponent(coin)}&khung=${encodeURIComponent(khung)}&hang=${encodeURIComponent(hang)}`);
    const cls = d.ok ? 'var(--in)' : 'var(--wa)';
    box.innerHTML = `<div style="background:var(--bg);border:1px solid var(--bd);border-left:3px solid ${cls};border-radius:9px;padding:10px 12px">` +
      `<div style="display:flex;justify-content:space-between;font-size:12px;color:var(--mu);margin-bottom:6px"><b>Nhận định của ${esc(d.nguon || 'AI')}</b><span>${esc(d.gio || '')}</span></div>` +
      `<div style="white-space:pre-wrap;font-size:13px;line-height:1.55">${esc(d.noi_dung || '')}</div></div>`;
  }catch(e){
    box.innerHTML = `<div style="background:var(--erbg);color:var(--er);border-radius:8px;padding:8px 10px;font-size:12.5px">${esc(e.message)}</div>`;
  }finally{
    if(btn) btn.disabled = false;
  }
}
'''
