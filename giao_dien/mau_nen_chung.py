# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - KHUNG CHUNG cho 2 trang "Mau hinh nen tang" (Long) va "Mau hinh nen giam" (Short).
(29/12/2026: gop tu 2 file gan nhu trung nhau; moi trang chi con noi dung rieng + 1 dong tao_trang.)

  - Do lich su 4h/1d (data/btc.sqlite, mode=ro), tach 2025 / 2026 / gop 25-26 (15m/1h/4h/1d), cache theo mtime.
  - Moi so lieu theo CHIEU (huong=1 Long, -1 Short): lai = huong x (gia ra - gia vao) / gia vao, thang = SAU phi.
  - Moc so sanh "vao lenh moi nen" cung chieu.
  - HTML_MAU / JS_MAU: khuon giao dien, [[KHOA]] lay tu `chu` cua tung trang, tien to JS 'mnt' doi theo trang.
"""
import datetime, json, os, re, sqlite3, sys, threading, time, urllib.request

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_THU_MUC = os.path.dirname(os.path.abspath(__file__))
if _THU_MUC not in sys.path:
    sys.path.insert(0, _THU_MUC)
import mau_hinh_nen as MH  # noqa: E402
import bieu_do_mau_nen as BD  # noqa: E402

KHUNG_QUET = ('15m', '1h', '4h', '1d')
COINS_MAC_DINH = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'ZECUSDT', 'XRPUSDT', 'LINKUSDT', 'DOGEUSDT', 'AVAXUSDT', 'AAVEUSDT', 'NEARUSDT']
KY = ('2025', '2026', '25_26')

_CACHE_LOCK = threading.Lock()
_CACHE_HTF = {}   # huong -> {'mtime', 'data'}
_CACHE_NAM = {}   # huong -> {'sig', 'data'}

_T_BUF = int(datetime.datetime(2024, 11, 1, tzinfo=datetime.timezone.utc).timestamp() * 1000)
_T_2025 = int(datetime.datetime(2025, 1, 1, tzinfo=datetime.timezone.utc).timestamp() * 1000)
_T_2026 = int(datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc).timestamp() * 1000)
_T_2027 = int(datetime.datetime(2027, 1, 1, tzinfo=datetime.timezone.utc).timestamp() * 1000)
_LOC_KY = {'2025': lambda t: _T_2025 <= t < _T_2026, '2026': lambda t: _T_2026 <= t < _T_2027,
           '25_26': lambda t: _T_2025 <= t < _T_2027}


# ------------------------------------------------------------------ du lieu chung
def _doc_watchlist():
    try:
        with open(os.path.join(GOC, 'config.yaml'), encoding='utf-8') as f:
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
    uni = []
    try:
        with open(os.path.join(GOC, 'data', 'universe.json'), encoding='utf-8') as f:
            u = json.load(f) or {}
        for x in (u.get('coins') or []):
            sym = str(x.get('symbol') or '').strip().upper()
            if sym:
                uni.append(sym)
    except (OSError, ValueError):
        pass
    seen, ra = set(), []
    for sym in _doc_watchlist() + uni:
        if sym not in seen:
            seen.add(sym)
            ra.append(sym)
    return ra[:60]


def _gop_nen(nen_1h, buoc_gio):
    """Gop nen 1h thanh 4h hoac 1d."""
    buoc_ms = buoc_gio * 3600 * 1000
    ra, cur, cur_b = [], None, None
    for x in nen_1h:
        b = (x['t'] // buoc_ms) * buoc_ms
        if b != cur_b:
            if cur is not None:
                ra.append(cur)
            cur_b = b
            cur = {'t': b, 'o': x['o'], 'h': x['h'], 'l': x['l'], 'c': x['c'], 'v': x['v']}
        else:
            cur['h'] = max(cur['h'], x['h'])
            cur['l'] = min(cur['l'], x['l'])
            cur['c'] = x['c']
            cur['v'] += x['v']
    if cur is not None:
        ra.append(cur)
    return ra


def _doc_nen_db(path, interval, tu=None):
    if not os.path.isfile(path):
        return []
    try:
        c = sqlite3.connect('file:%s?mode=ro' % path.replace('\\', '/'), uri=True, timeout=5)
        sql = "SELECT open_time, open, high, low, close, volume FROM klines WHERE symbol='BTCUSDT' AND interval=?"
        rows = c.execute(sql + (" AND open_time>=? ORDER BY open_time" if tu else " ORDER BY open_time"),
                         (interval, tu) if tu else (interval,)).fetchall()
        c.close()
    except Exception:
        return []
    return [{'t': int(r[0]), 'o': float(r[1]), 'h': float(r[2]), 'l': float(r[3]), 'c': float(r[4]), 'v': float(r[5])} for r in rows]


def _lai(nen, i, huong):
    """Lai (truoc phi) neu vao o gia mo nen i+1, dong sau GIU nen, theo chieu huong. None neu gia hong."""
    vao = nen[i + 1]['o']
    if vao <= 0:
        return None
    return huong * (nen[i + MH.GIU]['c'] - vao) / vao


# ------------------------------------------------------------------ do lich su
def do_khung_lon(huong, goc=None):
    """Do toan lich su mau nen cung chieu tren 4h va 1d tu data/btc.sqlite (mode=ro), cache theo mtime."""
    g = goc or GOC
    db_path = os.path.join(g, 'data', 'btc.sqlite')
    try:
        mt = os.path.getmtime(db_path)
    except OSError:
        return {}
    with _CACHE_LOCK:
        c = _CACHE_HTF.get(huong)
        if g == GOC and c and c['mtime'] == mt and c['data']:
            return c['data']
    nen_1h = _doc_nen_db(db_path, '1h')
    if len(nen_1h) < 200:
        return {}
    kq = {}
    for tf, gio in (('4h', 4), ('1d', 24)):
        nen = _gop_nen(nen_1h, gio)
        if len(nen) < 60:
            continue
        atr = MH._atr_ds(nen)
        tat = {}
        for i in range(1, len(nen) - MH.GIU - 1):
            for ma in MH.mau_tai(nen, i, atr):
                if MH.MAU[ma][2] != huong:
                    continue
                ret = _lai(nen, i, huong)
                if ret is None:
                    continue
                st = tat.setdefault(ma, [0, 0, 0.0, 0])   # n, thang truoc phi, tong lai, thang sau phi
                st[0] += 1
                st[1] += ret > 0
                st[2] += ret
                st[3] += ret - MH.PHI > 0
        kq[tf] = {
            'so_nen': len(nen),
            'tat_ca': {ma: {'n': n, 'dung': w / n, 'dung_sau_phi': wsp / n, 'tb_truoc': s / n, 'tb_sau': s / n - MH.PHI}
                       for ma, (n, w, s, wsp) in tat.items()},
            'moc': MH.moc_moi_nen(nen, MH.GIU, MH.PHI, huong),
        }
    if g == GOC:
        with _CACHE_LOCK:
            _CACHE_HTF[huong] = {'mtime': mt, 'data': kq}
    return kq


def doc_thong_ke(huong, goc=None):
    """5m/15m/1h tu reports/nghien_cuu/mau_hinh_nen.json + 4h/1d do truc tiep."""
    g = goc or GOC
    out = {'coin': 'BTCUSDT', 'giu': 4, 'phi': 0.0012, 'khung': {}}
    try:
        with open(os.path.join(g, 'reports', 'nghien_cuu', 'mau_hinh_nen.json'), encoding='utf-8') as f:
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
    htf = do_khung_lon(huong, g)
    for tf in ('4h', '1d'):
        if tf in htf:
            out['khung'][tf] = htf[tf]
    return out


def do_theo_nam(huong, goc=None):
    """Kiem nghiem mau nen cung chieu tach 2025, 2026 va gop 25_26 cho 15m/1h/4h/1d (mode=ro, cache theo mtime)."""
    g = goc or GOC
    p_btc = os.path.join(g, 'data', 'btc.sqlite')
    p_ngan = os.path.join(g, 'data', 'nen_ngan.sqlite')
    sig = (os.path.getmtime(p_btc) if os.path.isfile(p_btc) else 0.0,
           os.path.getmtime(p_ngan) if os.path.isfile(p_ngan) else 0.0)
    if g == GOC:
        with _CACHE_LOCK:
            c = _CACHE_NAM.get(huong)
            if c and c['sig'] == sig and c['data']:
                return c['data']
    nen1h = _doc_nen_db(p_btc, '1h', _T_BUF)
    ds_khung = (('15m', _doc_nen_db(p_ngan, '15m', _T_BUF)), ('1h', nen1h),
                ('4h', _gop_nen(nen1h, 4) if len(nen1h) >= 80 else []),
                ('1d', _gop_nen(nen1h, 24) if len(nen1h) >= 480 else []))
    kq = {ky: {} for ky in KY}
    for tf, nen in ds_khung:
        if len(nen) < 40:
            continue
        atr = MH._atr_ds(nen)
        dem_nen = {ky: sum(1 for x in nen if _LOC_KY[ky](x['t'])) for ky in KY}
        st = {ky: {} for ky in KY}
        for i in range(1, len(nen) - MH.GIU - 1):
            t = nen[i]['t']
            if t < _T_2025 or t >= _T_2027:
                continue
            mas = [ma for ma in MH.mau_tai(nen, i, atr) if MH.MAU[ma][2] == huong]
            if not mas:
                continue
            raw = _lai(nen, i, huong)
            if raw is None:
                continue
            net = raw - MH.PHI
            for ma in mas:
                for ky in ('2025' if t < _T_2026 else '2026', '25_26'):
                    a = st[ky].setdefault(ma, [0, 0, 0.0, 0.0, 0.0, 0.0, 0])  # n, thang sau phi, raw, net, +, -, thang truoc phi
                    a[0] += 1
                    a[1] += net > 0
                    a[2] += raw
                    a[3] += net
                    if net > 0:
                        a[4] += net
                    else:
                        a[5] += -net
                    a[6] += raw > 0
        for ky in KY:
            mau_out = {}
            for ma, (cnt, win, sraw, snet, pos, neg, win_tr) in st[ky].items():
                mau_out[ma] = {
                    'n': cnt,
                    'win': round(win / cnt * 100.0, 1),
                    'win_truoc_phi': round(win_tr / cnt * 100.0, 1),
                    'raw': round(sraw / cnt * 100.0, 3),
                    'net': round(snet / cnt * 100.0, 3),
                    'pf': round(pos / neg, 2) if neg > 1e-12 else (9.99 if pos > 0 else 0.0),
                }
            kq[ky][tf] = {'so_nen': dem_nen[ky], 'mau': mau_out, 'moc': MH.moc_moi_nen(nen, MH.GIU, MH.PHI, huong, _LOC_KY[ky])}
    if g == GOC:
        with _CACHE_LOCK:
            _CACHE_NAM[huong] = {'sig': sig, 'data': kq}
    return kq


# ------------------------------------------------------------------ API
def api_du_lieu(q, huong, chi_tiet, ten_loai_md):
    tk = doc_thong_ke(huong)
    nam = do_theo_nam(huong)
    vd = BD.vi_du_thuc_te(GOC, huong=huong)
    ds = []
    for ma, (ten, en, h, so_nen, y_nghia, can_xh) in MH.MAU.items():
        if h != huong:
            continue
        ct = chi_tiet.get(ma, {})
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
        so_do_nam = {ky: {} for ky in KY}
        for ky in KY:
            for tf, obj in (nam.get(ky) or {}).items():
                m = (obj.get('mau') or {}).get(ma)
                if m:
                    so_do_nam[ky][tf] = m
        ds.append({
            'ma': ma, 'ten': ten, 'en': en, 'so_nen': so_nen, 'y_nghia': y_nghia,
            'can_xh': can_xh or 'bat_ky',
            'loai': ct.get('loai', 'dao_chieu'),
            'ten_loai': ct.get('ten_loai', ten_loai_md),
            'quy_tac': ct.get('quy_tac', ''),
            'diem_vao': ct.get('diem_vao', ''),
            'cat_lo': ct.get('cat_lo', ''),
            'luu_y': ct.get('luu_y', ''),
            'so_do': so_do,
            'so_do_nam': so_do_nam,
            'vi_du': vd.get(ma),
        })
    return {
        'mau': ds,
        'khung': {tf: {'so_nen': obj.get('so_nen', 0),
                       'moc': obj.get('moc') or MH.moc_tu_thong_ke((obj.get('tat_ca') or {}).get('_moi_nen'), huong, tk['phi'])}
                  for tf, obj in tk['khung'].items()},
        'khung_nam': {ky: {tf: {'so_nen': obj.get('so_nen', 0), 'moc': obj.get('moc')} for tf, obj in (nam.get(ky) or {}).items()}
                      for ky in KY},
        'meta': {'coin': tk['coin'], 'giu': tk['giu'], 'phi_pt': round(tk['phi'] * 100.0, 2)},
        'coins': _ds_coin(),
        'co_pdf_200': os.path.isfile(os.path.join(GOC, 'reports', 'bao_cao_kiem_thu_40_mau_hinh_nen_200_trang.pdf')),
        'mien_tru': MH.MIEN_TRU,
    }


def tai_nen_binance(sym, khung, limit=95):
    loi = ''
    for host in ('https://api.binance.com', 'https://data-api.binance.vision'):
        u = '%s/api/v3/klines?symbol=%s&interval=%s&limit=%d' % (host, sym, khung, limit)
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


def _doc_coin_khung(q):
    sym = (q.get('coin') or 'BTCUSDT').strip().upper()
    if not sym.isalnum():
        raise ValueError('Mã coin không hợp lệ')
    if not sym.endswith('USDT'):
        sym += 'USDT'
    khung = (q.get('khung') or '1h').strip().lower()
    return sym, (khung if khung in KHUNG_QUET else '1h')


def api_quet(q, huong, chi_tiet, tai_nen):
    sym, khung = _doc_coin_khung(q)
    nen = tai_nen(sym, khung, limit=95)
    nam = do_theo_nam(huong)
    nen_dong = nen[:-1] if len(nen) > 3 else nen
    kq = []
    for m in MH.quet(nen_dong):
        if m.get('huong') != huong:
            continue
        i, ma = m['i'], m['ma']
        ct = chi_tiet.get(ma, {})
        kn = {}
        for ky in KY:
            s = (((nam.get(ky) or {}).get(khung) or {}).get('mau') or {}).get(ma)
            if s:
                kn[ky] = s
        bd_cs = BD.cat_cua_so(nen_dong, i, m['so_nen'], truoc=10, sau=5, huong=huong)
        if bd_cs:
            bd_cs['symbol'] = sym
            bd_cs['khung'] = khung
        kq.append({
            'ma': ma, 'ten': m['ten'], 'en': m['en'], 'so_nen': m['so_nen'],
            'gio': time.strftime('%H:%M %d/%m', time.localtime(m['t'] / 1000.0)),
            'cach_nen': len(nen_dong) - 1 - i,
            'gia_dong': nen_dong[i]['c'],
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
    kq.sort(key=lambda x: (thu_tu_tt.get(x.get('trang_thai'), 9), x.get('cach_nen', 999)))
    return {
        'symbol': sym,
        'khung': khung,
        'gia_hien_tai': nen[-1]['c'],
        'so_nen_quet': len(nen_dong),
        'hien_tai': BD.phan_tich_hien_tai(nen, khung, sym),
        'ket_qua': kq[:15],
        'gio': time.strftime('%H:%M:%S', time.localtime()),
    }


def api_ai_nhan_dinh(q, tai_nen):
    sym, khung = _doc_coin_khung(q)
    chon = (q.get('hang') or 'auto').strip().lower()
    nen = tai_nen(sym, khung, limit=95)
    return BD.ai_nhan_dinh_mau(sym, khung, chon, nen, khach=q.get('_khach'), la_admin=bool(q.get('_la_admin')))


# ------------------------------------------------------------------ giao dien
def _ve(khuon, chu, tien_to):
    for k, v in chu.items():
        khuon = khuon.replace('[[%s]]' % k, v)
    if re.search(r'\[\[[A-Z_]+\]\]', khuon):
        raise KeyError('Thiếu nội dung cho: %s' % ', '.join(sorted(set(re.findall(r'\[\[([A-Z_]+)\]\]', khuon)))))
    return khuon.replace('mnt', tien_to).replace('MNT', tien_to.upper())


def tao_trang(ma, ten, icon, thu_tu, tien_to, chu, get):
    """Tao dict TRANG cho 1 trang mau nen tu khuon chung."""
    js_bd = (BD.JS_BIEU_DO_THUC_TE.replace('function veBieuDoNenThucTe', 'function %sVeBieuDoThucTe' % tien_to)
             .replace('function veKhoiNenHienTai', 'function %sVeKhoiHienTai' % tien_to))
    return dict(ma=ma, ten=ten, icon=icon, thu_tu=thu_tu,
                html=_ve(HTML_MAU, chu, tien_to),
                js=js_bd + '\n' + _ve(JS_MAU, chu, tien_to),
                khi_mo='%sTai()' % tien_to, get=get)


HTML_MAU = r'''
<section class="page" id="p-[[MA]]">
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
    .mnt-scan-act{font-size:12px;line-height:1.45;color:var(--mu);background:var(--card);border-radius:8px;padding:7px 9px;border-left:3px solid [[VIEN_QUET]]}
    .mnt-scan-act b{color:var(--fg)}
    .mnt-card-yr{display:grid;grid-template-columns:repeat(3,1fr);gap:5px;font-size:11.5px;border-top:1px dashed var(--bd);padding-top:8px}
    .mnt-card-yr>div{background:var(--bg);border-radius:7px;padding:5px 6px;line-height:1.35}
    .mnt-card-yr .y{font-weight:700;color:var(--mu);font-size:10.5px}
    .mnt-rules{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));gap:12px}
    .mnt-rule{background:var(--bg);border-left:3px solid [[VIEN_QT]];border-radius:8px;padding:10px 12px;font-size:13px;line-height:1.5}
    .mnt-rule b{display:block;margin-bottom:4px;color:var(--fg)}
    .mnt-tbl th{cursor:pointer;user-select:none}
    .mnt-tbl th:hover{color:var(--fg)}
  </style>

  <div class="top">
    <div>
      <h1>Mẫu hình nến [[TEN_HUONG]] (18 mẫu)</h1>
      <span class="sub">[[PHU_DE]]</span>
    </div>
    <span class="sp"></span>
    <a id="mntPdfBtn" class="btn sm" style="text-decoration:none;display:none" href="/tai-pdf?tep=bao_cao_kiem_thu_40_mau_hinh_nen_200_trang.pdf" target="_blank" rel="noopener">Mở báo cáo 200 trang PDF</a>
    <button class="btn pri sm" onclick="mntTai()">Làm mới</button>
  </div>

  <div class="wrap">
    <!-- 4 the tong quan -->
    <div class="grid g4" style="margin-bottom:16px" id="mntStats">
      <div class="stat"><div class="l">Tổng mẫu nến [[TEN_HUONG]]</div><div class="n" id="mntStTong">18</div><div class="sm mu">1n · 2n · 3n · 5n</div></div>
      <div class="stat"><div class="l">[[CHIEU_NGOAC]]cao nhất</div><div class="n mnt-ok" id="mntStWin">—</div><div class="sm mu" id="mntStWinTen">—</div></div>
      <div class="stat"><div class="l">Lợi nhuận sau phí tốt nhất</div><div class="n" id="mntStNet">—</div><div class="sm mu" id="mntStNetTen">—</div></div>
      <div class="stat"><div class="l">Dữ liệu kiểm thử BTC</div><div class="n" id="mntStNen">—</div><div class="sm mu" id="mntStMeta">[[GIU_NEN]] · phí 0,12%</div></div>
    </div>

    <!-- Quet truc tiep Binance -->
    <div class="card">
      <h2>
        <span>Quét trực tiếp mẫu hình nến [[TEN_HUONG]] (Binance live)</span>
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
      <div id="mntScanKq"><div class="mu sm">Bấm <b>Quét ngay</b> để tìm các mẫu hình nến [[TEN_HUONG]] vừa xuất hiện trên nến đã đóng [[KEM_SO_LIEU]]</div></div>
    </div>

    <!-- Bo loc & Thu vien 18 mau -->
    <div class="card">
      <h2>
        <span>Thư viện 18 mẫu hình nến [[TEN_HUONG]] &amp; số liệu [[KIEM_CHUNG]]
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
          <span class="chip" data-loc="dao_chieu">[[DAO_CHIEU]]</span>
          <span class="chip" data-loc="tiep_dien">Động lượng / Tiếp diễn</span>
          <span class="chip" data-loc="duong">Lãi dương sau phí</span>
        </div>
        [[O_TIM]]
      </div>
      <div id="mntThuVien" class="mnt-grid"><div class="empty">Đang tải dữ liệu 18 mẫu hình nến [[TEN_HUONG]]…</div></div>
    </div>

    <!-- Bang xep hang so sanh -->
    <div class="card">
      <h2>
        <span>Bảng xếp hạng 18 mẫu hình nến [[TEN_HUONG]] (khung <span id="mntTblTf">1h</span> · <span id="mntTblKy">2025–2026</span>)</span>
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

    <!-- 5 nguyen tac [[CMT_QT]]
    <div class="card">
      [[TIEU_DE_QT]]
      <div class="mnt-rules">
        [[QUY_TAC]]
      </div>
      <div class="hint" id="mntMienTru" style="margin-top:10px"></div>
    </div>
  </div>
</section>
'''

JS_MAU = r'''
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
  [[MUI_TEN]]
  const map = {
[[SVG_MAP]]
  };
  return `<svg viewBox="0 0 80 56" xmlns="http://www.w3.org/2000/svg">${map[ma] || C([[SVG_MD]])}</svg>`;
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
  if(sd.net > 0 && sd.n >= 100) return '<span class="pill [[SHORT]]Có lợi thế (đủ mẫu)</span>';
  if(sd.net > 0) return '<span class="pill [[SHORT]]Dương sau phí (ít mẫu)</span>';
  if(hon !== null && hon > 0) return '<span class="pill in">Hơn mốc nhưng vẫn âm sau phí</span>';
  return '<span class="pill er">Âm sau phí [[NEU]]đánh đơn lẻ</span>';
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
  if(a && b && a.net > 0 && b.net > 0) return '<span class="pill [[SHORT]]Dương cả 2025 &amp; 2026</span>';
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
    const d = await api('/api/mr/[[MA]]?lenh=du_lieu');
    mntData = d;
    if(d.co_pdf_200) $('#mntPdfBtn').style.display = '';
    $('#mntMienTru').textContent = (d.mien_tru || '') + ' [[QUY_TAC_DO]] ' + d.meta.giu + ' nến, phí + trượt giá khứ hồi ' + d.meta.phi_pt + '%.';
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
  $('#mntStMeta').textContent = `BTCUSDT ${tf} (${tenKy}) [[GIU]] ${mntData.meta.giu}n · phí ${mntData.meta.phi_pt}%`;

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
    $('#mntThuVien').innerHTML = '<div class="empty">Không có mẫu hình nến [[TEN_HUONG]] nào khớp bộ lọc hiện tại.</div>';
  }else{
    $('#mntThuVien').innerHTML = ds.map(x => {
      const sd = mntLaySd(x, tf, ky);
      const s25 = mntLaySd(x, tf, '2025');
      const s26 = mntLaySd(x, tf, '2026');
      const s2526 = mntLaySd(x, tf, '25_26');
      [[XH_TAG]]
      const knObj = {'2025': s25, '2026': s26, '25_26': s2526};
      return `<div class="mnt-card">
        <div class="mnt-head">
          <div class="mnt-svg">${mntVeSvg(x.ma)}</div>
          <div style="min-width:0;flex:1">
            <div class="mnt-title">${esc(x.ten)}</div>
            <div class="mnt-en">${esc(x.en)}</div>
            <div class="mnt-tags">
              <span class="pill [[PILL]]">${x.so_nen} nến</span>
              <span class="pill in">${esc(x.ten_loai)}</span>
              <span class="pill">${esc(xhTag)}</span>
              ${tf !== '5m' ? mntBadgeNam(knObj, tf) : ''}
            </div>
          </div>
        </div>
        <div class="sm">${esc(x.y_nghia)}</div>
        ${x.vi_du ? mntVeBieuDoThucTe(x.vi_du, [[LA_TANG]], 134) : ''}
        <div class="mnt-box">
          <div><b>Quy tắc:</b> ${esc(x.quy_tac)}</div>
          <div style="margin-top:4px"><b>[[DIEM_VAO]]</b> ${esc(x.diem_vao)}</div>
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
  $('#mntMoc').innerHTML = moc ? `Mốc so sánh – vào lệnh [[CHIEU]] ở <b>mọi nến</b> (${moc.n.toLocaleString('vi-VN')} lần): thắng sau phí <b>${moc.win==null?'—':moc.win.toFixed(1)+'%'}</b> · TB sau phí <b class="${mntClsNet(moc.net)}">${mntFmtPt(moc.net)}</b>. Mẫu hình chỉ có giá trị khi <b>hơn</b> mốc này.` : 'Chưa có mốc so sánh cho khung này.';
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
  return `<div class="mnt-yr-row">${[[BOX]]BTC 2025', kn['2025'])}${[[BOX]]BTC 2026', kn['2026'])}${box('Gộp 2025–2026', kn['25_26'])}</div>`;
}

async function mntQuet(){
  const btn = $('#mntScanBtn');
  const coin = $('#mntCoin').value || 'BTCUSDT';
  btn.disabled = true;
  $('#mntScanKq').innerHTML = '<div class="mu sm">Đang tải nến Binance và quét 18 mẫu hình nến [[TEN_HUONG]]…</div>';
  try{
    const d = await api(`/api/mr/[[MA]]?lenh=quet&coin=${encodeURIComponent(coin)}&khung=${encodeURIComponent(mntScanTfVal)}`);
    $('#mntScanGio').textContent = `${d.symbol} · ${d.khung} · giá ${d.gia_hien_tai} · lúc ${d.gio}`;
    const ds = d.ket_qua || [];
    const htHtml = d.hien_tai ? mntVeKhoiHienTai(d.hien_tai, mntVeBieuDoThucTe, '[[MA]]') : '';
    if(!ds.length){
      $('#mntScanKq').innerHTML = htHtml + `<div class="empty">Không có mẫu hình nến [[TEN_HUONG]] nào trong ${d.so_nen_quet} nến đã đóng gần nhất của ${esc(d.symbol)} (${esc(d.khung)}).</div>`;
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
        ${m.bieu_do ? mntVeBieuDoThucTe(m.bieu_do, [[LA_TANG]], 146) : ''}
        ${mntVeKnQuet(kn, d.khung)}
        <div class="mnt-scan-act">
          <div><b>[[DIEM_VAO]]</b> ${esc(m.diem_vao)}</div>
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
