# -*- coding: utf-8 -*-
r"""
P5 (20/11/2026) - CONG CU RA QUYET DINH: loc chon coin, mo phong quy tac tren qua khu, danh muc tu nhap.
KHONG noi tai khoan san, KHONG dat lenh: chi doc du lieu thi truong cong khai da tai (data\btc.sqlite, che do chi doc)
+ reports\rs_vs_btc.csv (manh/yeu so voi BTC) + reports\xu_huong_hien_tai.json (P1, co thi them loc xu huong, thieu van chay).
Danh muc anh tu nhap luu data\danh_muc.json (ngoai Git). Mo phong chay tien trinh con .venv (lavita_mo_phong.py, can pandas).
Module trang theo hop dong P4: TRANG = dict(ma='quyet-dinh', ...). Tam thoi ghep vao trang_coin.py:
  HTML_NOI (3 the), js_ghep('coin'), KHI_MO, GET, POST, QUYEN.
Tham khao, khong phai khuyen nghi dau tu.
"""
import csv, hashlib, json, math, os, re, sqlite3, subprocess, threading, time

KHUNG = ['1h', '4h', '8h', '1d', '1w', '1m']
TEN = {'1h': '1 giờ', '4h': '4 giờ', '8h': '8 giờ', '1d': '1 ngày', '1w': '1 tuần', '1m': '1 tháng'}
SO_GIO = {'1h': 1, '4h': 4, '8h': 8, '1d': 24, '1w': 168, '1m': 720}
GIO = 3600000
_G = dict(goc=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), py=None)
_KHOA = threading.Lock()
_CACHE = {}
RE_COIN = re.compile(r'[A-Z0-9]{2,20}USDT')


def gan(goc=None, py=None):
    """Trang chu goi (tuy chon): thu muc goc du an, duong dan python .venv cho mo phong."""
    if goc:
        _G['goc'] = goc
    if py:
        _G['py'] = py


def _p(*a):
    return os.path.join(_G['goc'], *a)


def _db():
    p = _p('data', 'btc.sqlite')
    if not os.path.isfile(p):
        return None
    c = sqlite3.connect('file:%s?mode=ro' % p.replace('\\', '/'), uri=True, timeout=5)
    c.row_factory = sqlite3.Row
    return c


def _so(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def _rs():
    """reports\\rs_vs_btc.csv -> {symbol: dict(score, rank, alpha_1d, alpha_1w, beta)}; thieu file -> {}."""
    out = {}
    try:
        with open(_p('reports', 'rs_vs_btc.csv'), encoding='utf-8') as f:
            for r in csv.DictReader(f):
                out[r.get('symbol', '')] = {k: _so(r.get(k)) for k in ('score', 'rank', 'alpha_1d', 'alpha_1w', 'beta')}
    except OSError:
        pass
    return out


def _xu_huong():
    """Trang thai xu huong hien tai cua P1 -> ({symbol: {khung: 1/0/-1}}, tao_luc). Thieu file / sai dang -> ({}, None)."""
    for ten in ('xu_huong_hien_tai.json', 'xu_huong.json'):
        try:
            with open(_p('reports', ten), encoding='utf-8') as f:
                d = json.load(f)
        except (OSError, ValueError):
            continue
        coin = d.get('coin') if isinstance(d, dict) else None
        if not isinstance(coin, dict):
            continue
        out = {}
        for s, kh in coin.items():
            if isinstance(kh, dict):
                out[s] = {k: v.get('state') for k, v in kh.items() if isinstance(v, dict) and v.get('state') in (-1, 0, 1)}
        if out:
            return out, d.get('tao_luc')
    return {}, None


def _du_bao_moi(c):
    """Du bao moi nhat moi coin x khung -> {symbol: {khung: dict(q05..q95, price_now, created_ts, target_ts)}}."""
    out = {}
    for r in c.execute('SELECT f.symbol, f.horizon, f.created_ts, f.target_ts, f.price_now, f.q05, f.q15, f.q50, f.q85, f.q95 FROM forecasts f '
                       'JOIN (SELECT symbol, horizon, MAX(created_ts) m FROM forecasts GROUP BY symbol, horizon) x '
                       'ON f.symbol = x.symbol AND f.horizon = x.horizon AND f.created_ts = x.m'):
        if r['horizon'] in TEN and r['price_now']:
            out.setdefault(r['symbol'], {})[r['horizon']] = {k: r[k] for k in ('q05', 'q15', 'q50', 'q85', 'q95', 'price_now', 'created_ts', 'target_ts')}
    return out


def _gia_cuoi(c, s, n=25):
    """(gia dong nen 1 gio moi nhat, ms dong nen, % doi 24 gio) - chi doc."""
    ds = c.execute("SELECT open_time, close FROM klines WHERE symbol=? AND interval='1h' ORDER BY open_time DESC LIMIT ?", (s, n)).fetchall()
    if not ds:
        return None, None, None
    t0, g = ds[0]['open_time'], ds[0]['close']
    cu = next((x['close'] for x in ds if x['open_time'] == t0 - 24 * GIO), None)
    return g, t0 + GIO, ((g / cu - 1) if cu else None)


def _ten_coin():
    try:
        with open(_p('data', 'universe.json'), encoding='utf-8') as f:
            return {x['symbol']: x for x in json.load(f).get('coins', [])}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


# ---------------- 1. bo loc chon coin ----------------
def loc(q=None):
    """Du lieu cho bo loc (loc o trinh duyet theo gia truc tiep). -> dict(co, coin=[...], co_xu_huong, ...)"""
    c = _db()
    if not c:
        return dict(co=False)
    try:
        db = _du_bao_moi(c)
        gia = {s: _gia_cuoi(c, s) for s in db}
    finally:
        c.close()
    if not db:
        return dict(co=False)
    rs, (xh, xh_luc), hang = _rs(), _xu_huong(), _ten_coin()
    ds = []
    for s, kh in db.items():
        g, g_luc, d24 = gia.get(s) or (None, None, None)
        ds.append(dict(symbol=s, ten=hang.get(s, {}).get('name', s[:-4]), hang=hang.get(s, {}).get('rank'), gia=g, gia_luc=g_luc, doi_24h=d24,
                       vung={k: {x: v[x] for x in ('q05', 'q15', 'q50', 'q85', 'q95', 'price_now')} for k, v in kh.items()},
                       rs=rs.get(s), xh=xh.get(s)))
    ds.sort(key=lambda x: (x['hang'] is None, x['hang'] or 0, x['symbol']))
    return dict(co=True, coin=ds, co_rs=bool(rs), co_xu_huong=bool(xh), xh_luc=xh_luc, ten_khung=TEN,
                tao_luc=max(v['created_ts'] for kh in db.values() for v in kh.values()))


# ---------------- 3. danh muc tu nhap ----------------
def _file_dm():
    return _p('data', 'danh_muc.json')


def _doc_dm():
    try:
        with open(_file_dm(), encoding='utf-8') as f:
            d = json.load(f)
        return [x for x in d.get('ds', []) if isinstance(x, dict) and RE_COIN.fullmatch(str(x.get('coin', '')))]
    except (OSError, ValueError, AttributeError):
        return []


def chuan_coin(s):
    s = re.sub(r'\s+', '', str(s or '')).upper()
    if s and not s.endswith('USDT'):
        s += 'USDT'
    return s


def danh_muc_luu(d):
    ds = d.get('ds')
    if not isinstance(ds, list) or len(ds) > 100:
        raise ValueError('Danh mục tối đa 100 dòng')
    out = []
    for i, x in enumerate(ds, 1):
        if not isinstance(x, dict):
            raise ValueError('Dòng %d sai dạng' % i)
        coin = chuan_coin(x.get('coin'))
        if not RE_COIN.fullmatch(coin):
            raise ValueError('Dòng %d: coin dạng BTC hoặc BTCUSDT' % i)
        sl, gv = _so(x.get('so_luong')), _so(x.get('gia_von'))
        if sl is None or sl <= 0:
            raise ValueError('Dòng %d (%s): số lượng phải > 0' % (i, coin))
        if gv is None or gv < 0:
            raise ValueError('Dòng %d (%s): giá vốn phải ≥ 0' % (i, coin))
        out.append(dict(coin=coin, so_luong=sl, gia_von=gv, ghi_chu=str(x.get('ghi_chu') or '')[:100]))
    os.makedirs(_p('data'), exist_ok=True)
    tam = _file_dm() + '.tam'
    with open(tam, 'w', encoding='utf-8') as f:
        json.dump(dict(phien_ban=1, luu_luc=int(time.time() * 1000), ds=out), f, ensure_ascii=False, indent=1)
    os.replace(tam, _file_dm())
    _CACHE.clear()
    return dict(thong_bao='Đã lưu danh mục (%d dòng)' % len(out), **danh_muc())


def _rui_ro_lich_su(c, ty_trong, ngay=730):
    """Loi suat danh muc (ty trong hien tai) qua cac cua so H gio trong ~2 nam -> {khung: dict(q05, n, doc_lap)}.
    Dung cung moc gio cho moi coin (bat duoc viec cac coin cung giam mot luc). Chi doc."""
    syms = [s for s, w in ty_trong.items() if w > 0]
    if not syms:
        return {}
    m = c.execute("SELECT MAX(open_time) FROM klines WHERE interval='1h' AND symbol IN (%s)" % ','.join('?' * len(syms)), syms).fetchone()[0]
    if m is None:
        return {}
    tu = m - ngay * 24 * GIO
    gia = {}
    for s in syms:
        gia[s] = dict(c.execute("SELECT open_time, close FROM klines WHERE symbol=? AND interval='1h' AND open_time>=?", (s, tu)).fetchall())
    chung = sorted(set.intersection(*(set(v) for v in gia.values())))
    if len(chung) < 500:
        return {}
    vt = {t: i for i, t in enumerate(chung)}
    out = {}
    for k in KHUNG:
        H = SO_GIO[k]
        r = []
        for t in chung:
            t0 = t - H * GIO
            if t0 in vt:
                r.append(sum(w * (gia[s][t] / gia[s][t0] - 1) for s, w in ty_trong.items() if w > 0))
        if len(r) < 100:
            continue
        r.sort()
        out[k] = dict(q05=r[int(0.05 * len(r))], n=len(r), doc_lap=len(r) // H, tu=chung[0], den=chung[-1] + GIO)
    return out


def danh_muc(q=None):
    """Danh muc + gia moi nhat + vung du bao tung khung + rui ro theo lich su (lai/lo truc tiep tinh o trinh duyet)."""
    ds = _doc_dm()
    c = _db()
    if not c:
        return dict(co_du_lieu=False, ds=ds, coin={}, lich_su={})
    try:
        db = _du_bao_moi(c)
        coin = {}
        for x in ds:
            s = x['coin']
            if s in coin:
                continue
            g, g_luc, d24 = _gia_cuoi(c, s)
            coin[s] = dict(gia=g, gia_luc=g_luc, doi_24h=d24,
                           vung={k: {z: v[z] for z in ('q05', 'q15', 'q50', 'q85', 'q95', 'price_now', 'target_ts')} for k, v in db.get(s, {}).items()})
        gt = {}
        for x in ds:
            g = coin[x['coin']]['gia']
            if g:
                gt[x['coin']] = gt.get(x['coin'], 0) + x['so_luong'] * g
        tong = sum(gt.values())
        khoa = hashlib.sha1(json.dumps(sorted((s, round(v / tong, 4)) for s, v in gt.items()) if tong else []).encode()).hexdigest()
        moc = c.execute("SELECT MAX(open_time) FROM klines WHERE interval='1h'").fetchone()[0]
        ls = _CACHE.get((khoa, moc))
        if ls is None:
            ls = _rui_ro_lich_su(c, {s: v / tong for s, v in gt.items()}) if tong else {}
            _CACHE[(khoa, moc)] = ls
    finally:
        c.close()
    return dict(co_du_lieu=True, ds=ds, coin=coin, lich_su=ls, ten_khung=TEN)


# ---------------- 2. mo phong quy tac ----------------
def _py():
    for p in (_G['py'], os.environ.get('LAVITA_COIN_PY', ''), _p('.venv', 'Scripts', 'python.exe')):
        if p and os.path.isfile(p):
            return p
    return None


def _da_thu(ch):
    """Dem so quy tac KHAC NHAU anh da thu (luu data\\mo_phong_da_thu.json) - de canh bao qua khop."""
    k = {x: v for x, v in ch.items() if x != 'ngau_nhien'}
    h = hashlib.sha1(json.dumps(k, sort_keys=True).encode()).hexdigest()[:16]
    p = _p('data', 'mo_phong_da_thu.json')
    with _KHOA:
        try:
            with open(p, encoding='utf-8') as f:
                ds = json.load(f).get('ds', [])
        except (OSError, ValueError, AttributeError):
            ds = []
        if h not in ds:
            ds = (ds + [h])[-5000:]
            try:
                os.makedirs(_p('data'), exist_ok=True)
                with open(p, 'w', encoding='utf-8') as f:
                    json.dump(dict(ds=ds), f)
            except OSError:
                pass
        return len(ds)


def mo_phong(d):
    py = _py()
    if not py:
        raise RuntimeError('Chưa cài môi trường .venv (cần pandas) – bấm "Cài đặt / cập nhật thư viện" ở thẻ Trạng thái.')
    vao = {k: d.get(k) for k in ('coin', 'vao', 'ngay', 'vung_khung', 'vung', 'vao_n', 'vao_pct', 'loc_tb', 'ra_giu', 'ra_cat_lo',
                                 'ra_chot_loi', 'ra_tb', 'ra_day', 'phi', 'truot', 'ngau_nhien') if d.get(k) not in (None, '')}
    if 'coin' in vao:
        vao['coin'] = chuan_coin(vao['coin'])
    r = subprocess.run([py, os.path.join(_G['goc'], 'lavita_mo_phong.py'), '--db', _p('data', 'btc.sqlite')], input=json.dumps(vao).encode('utf-8'),
                       capture_output=True, timeout=300, cwd=_G['goc'], env=dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1'),
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    try:
        kq = json.loads(r.stdout.decode('utf-8'))
    except ValueError:
        raise RuntimeError('Mô phỏng lỗi: ' + (r.stderr.decode('utf-8', 'replace').strip().splitlines() or ['không rõ'])[-1])
    if not kq.get('co'):
        raise ValueError(kq.get('loi') or 'Mô phỏng lỗi')
    kq['da_thu'] = _da_thu(kq['cau_hinh'])
    return kq


def xoa_da_thu(d):
    try:
        os.remove(_p('data', 'mo_phong_da_thu.json'))
    except OSError:
        pass
    return dict(thong_bao='Đã đặt lại bộ đếm số quy tắc đã thử')


# ---------------- giao dien ----------------
_O = 'style="width:auto;padding:4px 6px"'
HTML_NOI = r'''
  <div class="card" style="margin-top:16px" id="qdLocThe"><h2>Lọc chọn coin<span class="sp"></span><span class="mu sm" id="qdLocDem" style="font-weight:normal"></span>
    <button class="btn sm" id="qdLocMoi" style="margin-left:8px">Làm mới</button></h2>
   <div class="row sm" style="gap:6px 12px;align-items:center">
    <label>Khung vùng <select id="qdLKhung" OO></select></label>
    <label>Biên độ 70% từ <input type="number" id="qdLBMin" step="0.5" style="width:70px;padding:4px 6px"> đến <input type="number" id="qdLBMax" step="0.5" style="width:70px;padding:4px 6px"> %</label>
    <label>24 giờ từ <input type="number" id="qdL24Min" step="1" style="width:64px;padding:4px 6px"> đến <input type="number" id="qdL24Max" step="1" style="width:64px;padding:4px 6px"> %</label>
    <label>So với BTC <select id="qdLRS" OO><option value="">bất kỳ</option><option value="manh">mạnh hơn (điểm ≥ 60)</option><option value="tb">trung bình (40–60)</option><option value="yeu">yếu hơn (điểm &lt; 40)</option></select></label>
    <label>Vị trí giá trong vùng <select id="qdLVT" OO><option value="">bất kỳ</option><option value="duoi90">dưới vùng 90%</option><option value="duoi70">dưới vùng 70%</option>
     <option value="nua_duoi">nửa dưới (dưới trung vị)</option><option value="nua_tren">nửa trên</option><option value="tren70">trên vùng 70%</option><option value="tren90">trên vùng 90%</option></select></label>
    <label id="qdLXHO">Xu hướng <select id="qdLXH" OO><option value="">bất kỳ</option><option value="tang">TĂNG ở khung đã chọn</option><option value="giam">GIẢM ở khung đã chọn</option>
     <option value="ngang">ĐI NGANG ở khung đã chọn</option><option value="dt_tang">đồng thuận TĂNG 4 giờ + 1 ngày + 1 tuần</option><option value="dt_giam">đồng thuận GIẢM 4 giờ + 1 ngày + 1 tuần</option></select></label>
    <label>Xếp theo <select id="qdLXep" OO><option value="hang">vốn hóa</option><option value="bien">biên độ lớn → nhỏ</option><option value="bien_nho">biên độ nhỏ → lớn</option>
     <option value="rs">mạnh nhất so với BTC</option><option value="d24">24 giờ tăng nhiều</option><option value="d24_giam">24 giờ giảm nhiều</option><option value="vt">giá thấp nhất trong vùng</option></select></label>
    <button class="btn sm" id="qdLXoa">Bỏ lọc</button></div>
   <div id="qdLoc" class="sm" style="margin-top:8px"><span class="mu">…</span></div>
   <div class="hint sm">Lọc theo giá trực tiếp (khi có) trên dự báo mới nhất. Biên độ 70% = nửa độ rộng vùng 70% theo % giá; vị trí trong vùng = phân vị của giá hiện tại trong phân phối dự báo của khung đã chọn;
    so với BTC = điểm mạnh/yếu (0–100) từ lần chạy "Mạnh / yếu so với BTC"; xu hướng lấy từ trang Xu hướng (khi đã chạy). Đây là bộ lọc mô tả, không phải tín hiệu mua bán – tham khảo, không phải khuyến nghị đầu tư.</div></div>
  <div class="card" style="margin-top:16px" id="qdMPThe"><h2>Mô phỏng quy tắc trên dữ liệu quá khứ</h2>
   <div class="row sm" style="gap:6px 12px;align-items:center">
    <label>Coin <input type="text" id="qdMCoin" value="BTC" list="qdMDS" style="width:100px;padding:4px 6px"></label><datalist id="qdMDS"></datalist>
    <label>Giai đoạn <select id="qdMNgay" OO><option value="180">6 tháng</option><option value="365">1 năm</option><option value="730" selected>2 năm</option><option value="1095">3 năm</option><option value="1825">5 năm</option></select></label>
    <label>Phí mỗi chiều <input type="number" id="qdMPhi" value="0.1" step="0.01" min="0" style="width:64px;padding:4px 6px">%</label>
    <label>Trượt giá mỗi chiều <input type="number" id="qdMTruot" value="0.05" step="0.01" min="0" style="width:64px;padding:4px 6px">%</label></div>
   <div class="row sm" style="gap:6px 12px;align-items:center;margin-top:8px"><b>Vào khi</b>
    <select id="qdMVao" OO><option value="ngoai_vung_duoi">giá rơi xuống dưới vùng</option><option value="ngoai_vung_tren">giá vượt lên trên vùng</option>
     <option value="pha_dinh">phá đỉnh N giờ</option><option value="giam_manh">giảm ≥ X% trong N giờ</option><option value="tren_tb">cắt lên trung bình N giờ</option></select>
    <span id="qdMVung"><select id="qdMVungP" OO><option value="90">90%</option><option value="70">70%</option></select> khung <select id="qdMVungK" OO><option value="1">1 giờ</option><option value="4">4 giờ</option><option value="8">8 giờ</option><option value="24" selected>1 ngày</option><option value="168">1 tuần</option></select></span>
    <label id="qdMNO">N = <input type="number" id="qdMN" value="24" min="2" style="width:70px;padding:4px 6px"> giờ</label>
    <label id="qdMPctO">X = <input type="number" id="qdMPct" value="10" step="0.5" style="width:64px;padding:4px 6px">%</label>
    <label>chỉ khi giá trên trung bình <input type="number" id="qdMLoc" value="0" min="0" style="width:70px;padding:4px 6px"> giờ <span class="mu">(0 = không lọc)</span></label></div>
   <div class="row sm" style="gap:6px 12px;align-items:center;margin-top:8px"><b>Ra khi</b> (điều kiện nào đến trước)
    <label>giữ tối đa <input type="number" id="qdMGiu" value="72" min="1" style="width:70px;padding:4px 6px"> giờ</label>
    <label>cắt lỗ <input type="number" id="qdMSL" value="8" min="0" step="0.5" style="width:60px;padding:4px 6px">%</label>
    <label>chốt lời <input type="number" id="qdMTP" value="0" min="0" step="0.5" style="width:60px;padding:4px 6px">%</label>
    <label>giá đóng dưới trung bình <input type="number" id="qdMRaTB" value="0" min="0" style="width:64px;padding:4px 6px"> giờ</label>
    <label>thủng đáy (phá mốc) <input type="number" id="qdMRaDay" value="0" min="0" style="width:64px;padding:4px 6px"> giờ</label>
    <span class="mu">(0 = tắt)</span>
    <span class="sp"></span><button class="btn sm pri" id="qdMChay">Chạy mô phỏng</button></div>
   <div id="qdMP" class="sm" style="margin-top:10px"></div>
   <div class="hint sm">Chỉ đọc nến 1 giờ đã tải, không nối sàn, không đặt lệnh. Không nhìn trước: quyết định ở giá đóng cửa nến, khớp ở giá mở nến kế tiếp (cộng trượt giá + phí);
    vùng tại mỗi thời điểm ước lượng lại từ biến động 90 ngày trước đó (lịch sử dự báo thật còn quá ngắn). Cắt lỗ và chốt lời cùng chạm trong 1 nến → tính cắt lỗ. Chỉ mua (không bán khống), mỗi lần dùng toàn bộ vốn.
    Kết quả quá khứ không bảo đảm tương lai – tham khảo, không phải khuyến nghị đầu tư.</div></div>
  <div class="card" style="margin-top:16px" id="qdDMThe"><h2>Danh mục của anh<span class="sp"></span><button class="btn sm" id="qdDMSua">Sửa danh mục</button></h2>
   <div id="qdDMForm" style="display:none;margin-bottom:10px"><div style="overflow:auto"><table class="sm"><thead><tr><th>Coin</th><th>Số lượng</th><th>Giá vốn (USDT)</th><th>Ghi chú</th><th></th></tr></thead><tbody id="qdDMNhap"></tbody></table></div>
    <div class="row" style="gap:6px;margin-top:6px"><button class="btn sm" id="qdDMThem">+ Thêm dòng</button><button class="btn sm pri" id="qdDMLuu">Lưu</button><button class="btn sm" id="qdDMHuy">Hủy</button></div>
    <div class="hint sm">Lưu trên máy này (data\danh_muc.json, không vào Git, không gửi đi đâu). Không nối tài khoản sàn – anh tự nhập.</div></div>
   <div id="qdDM" class="sm"><span class="mu">…</span></div>
   <div class="hint sm">Lãi/lỗ theo giá trực tiếp (khi có) hoặc giá đóng nến 1 giờ gần nhất. Rủi ro: <b>theo vùng dự báo</b> = cộng cạnh dưới vùng 90% của từng coin (coi như mọi coin cùng rơi xuống đáy vùng một lúc – thận trọng);
    <b>theo lịch sử 2 năm</b> = 5% trường hợp xấu nhất của chính danh mục này (tỷ trọng hiện tại) qua mọi khoảng cùng độ dài trong 2 năm qua – khung tuần / tháng có ít khoảng độc lập nên kém chắc.
    Vùng 1 tháng đã đo hơi hẹp. Tham khảo, không phải khuyến nghị đầu tư.</div></div>
'''.replace('OO', _O)

JS = r'''
(function(QDM){
const api2=(l,b)=>b===undefined?api('/api/mr/'+QDM+'?lenh='+l):api('/api/mr/'+QDM,Object.assign({lenh:l},b));
const G=x=>x==null||!isFinite(x)?'–':(Math.abs(x)>=1000?x.toLocaleString('vi-VN',{maximumFractionDigits:0}):Math.abs(x)>=1?x.toLocaleString('vi-VN',{minimumFractionDigits:2,maximumFractionDigits:2}):x.toLocaleString('vi-VN',{maximumSignificantDigits:4}));
const P=(x,d)=>x==null||!isFinite(x)?'–':(x*100).toLocaleString('vi-VN',{maximumFractionDigits:d==null?1:d})+'%';
const PS=x=>x==null||!isFinite(x)?'–':`<span style="color:${x>0?'var(--ok)':x<0?'var(--er)':'inherit'}">${x>0?'+':''}${P(x)}</span>`;
const SO=v=>{const x=parseFloat(String(v).replace(',','.'));return isFinite(x)?x:null};
const ten=s=>String(s||'').replace(/USDT$/,'');
const live=s=>{try{const L=typeof cnLive!=='undefined'&&cnLive[s];return L&&L.c?L.c:null}catch(e){return null}};
const TK={'1h':'1 giờ','4h':'4 giờ','8h':'8 giờ','1d':'1 ngày','1w':'1 tuần','1m':'1 tháng'};
const XH={1:'<b style="color:var(--ok)">TĂNG</b>',0:'<span class="mu">NGANG</span>','-1':'<b style="color:var(--er)">GIẢM</b>'};
let LD=null,DM=null,MP=null;
// phan vi cua gia trong phan phoi du bao (noi suy tuyen tinh giua q05..q95)
function phanVi(g,v){if(!v||g==null)return null;const q=[[v.q05,5],[v.q15,15],[v.q50,50],[v.q85,85],[v.q95,95]];
 if(g<=q[0][0])return 2.5;if(g>=q[4][0])return 97.5;for(let i=1;i<5;i++)if(g<=q[i][0]){const a=q[i-1],b=q[i];return a[1]+(g-a[0])/((b[0]-a[0])||1)*(b[1]-a[1])}return 50}
function vtChu(p){return p==null?'–':p<5?'<b style="color:var(--er)">dưới vùng 90%</b>':p<15?'<span style="color:var(--wa)">dưới vùng 70%</span>':p>95?'<b style="color:var(--ok)">trên vùng 90%</b>':p>85?'<span style="color:var(--ok)">trên vùng 70%</span>':'phân vị '+Math.round(p)+'%'}
async function locTai(){try{LD=await api2('qd_loc');
 if(LD.co){$('#qdLKhung').innerHTML||($('#qdLKhung').innerHTML=Object.keys(LD.ten_khung).map(k=>`<option value="${k}"${k=='1d'?' selected':''}>${esc(LD.ten_khung[k])}</option>`).join(''));
  $('#qdMDS').innerHTML=LD.coin.map(c=>`<option value="${esc(ten(c.symbol))}">`).join('')}
 $('#qdLXHO').style.display=LD.co_xu_huong?'':'none';locVe()}catch(e){$('#qdLoc').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}}
function locVe(){const e=$('#qdLoc');if(!e||!LD)return;if(!LD.co){e.innerHTML='<span class="mu">Chưa có dự báo – chạy "Dự báo + báo cáo" trước.</span>';return}
 const k=$('#qdLKhung').value||'1d',bMin=SO($('#qdLBMin').value),bMax=SO($('#qdLBMax').value),dMin=SO($('#qdL24Min').value),dMax=SO($('#qdL24Max').value),
  rs=$('#qdLRS').value,vt=$('#qdLVT').value,xh=LD.co_xu_huong?$('#qdLXH').value:'',xep=$('#qdLXep').value;
 let ds=LD.coin.map(c=>{const v=c.vung[k],L=live(c.symbol),g=L||c.gia,b=v?(v.q85-v.q15)/2/v.price_now*100:null,o=c.gia&&L?L/c.gia:1,
  d=c.doi_24h==null?null:((1+c.doi_24h)*o-1)*100;return Object.assign({},c,{v,g,L,b,d,p:phanVi(g,v),sc:c.rs?c.rs.score:null})});
 ds=ds.filter(c=>{if(bMin!=null&&!(c.b>=bMin))return false;if(bMax!=null&&!(c.b<=bMax))return false;if(dMin!=null&&!(c.d>=dMin))return false;if(dMax!=null&&!(c.d<=dMax))return false;
  if(rs&&c.sc==null)return false;if(rs=='manh'&&c.sc<60)return false;if(rs=='tb'&&(c.sc<40||c.sc>=60))return false;if(rs=='yeu'&&c.sc>=40)return false;
  if(vt){const p=c.p;if(p==null)return false;if(vt=='duoi90'&&!(p<5))return false;if(vt=='duoi70'&&!(p<15))return false;if(vt=='nua_duoi'&&!(p<50))return false;if(vt=='nua_tren'&&!(p>=50))return false;if(vt=='tren70'&&!(p>85))return false;if(vt=='tren90'&&!(p>95))return false}
  if(xh){const x=c.xh||{};if(xh=='tang'&&x[k]!==1)return false;if(xh=='giam'&&x[k]!==-1)return false;if(xh=='ngang'&&x[k]!==0)return false;
   if(xh=='dt_tang'&&!['4h','1d','1w'].every(z=>x[z]===1))return false;if(xh=='dt_giam'&&!['4h','1d','1w'].every(z=>x[z]===-1))return false}return true});
 const f={hang:c=>c.hang==null?1e9:c.hang,bien:c=>-(c.b??-1e9),bien_nho:c=>c.b??1e9,rs:c=>-(c.sc??-1e9),d24:c=>-(c.d??-1e9),d24_giam:c=>c.d??1e9,vt:c=>c.p??1e9}[xep];
 ds.sort((a,b)=>f(a)-f(b));$('#qdLocDem').textContent=ds.length+' / '+LD.coin.length+' coin';
 const tk=LD.ten_khung[k];
 e.innerHTML=!ds.length?'<span class="mu">Không coin nào khớp bộ lọc.</span>':'<div style="overflow:auto;max-height:460px"><table><thead><tr><th>#</th><th>Coin</th><th>Giá</th><th>24 giờ</th><th>Biên độ 70%</th><th>Vùng 70% '+esc(tk)+'</th><th>Vị trí trong vùng</th><th>Mạnh/yếu so với BTC</th>'+(LD.co_xu_huong?'<th>Xu hướng</th>':'')+'</tr></thead><tbody>'+
  ds.map(c=>`<tr><td class="mu">${c.hang||''}</td><td class="nowrap"><b>${esc(ten(c.symbol))}</b> <span class="mu">${esc(c.ten||'')}</span></td><td class="nowrap">${G(c.g)}${c.L?'':' <span class="mu" title="giá đóng nến 1 giờ gần nhất">·</span>'}</td>
   <td>${c.d==null?'–':PS(c.d/100)}</td><td>${c.b==null?'–':'±'+c.b.toLocaleString('vi-VN',{maximumFractionDigits:1})+'%'}</td><td class="nowrap">${c.v?G(c.v.q15)+' – '+G(c.v.q85):'<span class="mu">chưa có</span>'}</td><td>${vtChu(c.p)}</td>
   <td>${c.sc==null?'<span class="mu">–</span>':`<span style="color:${c.sc>=60?'var(--ok)':c.sc<40?'var(--er)':'inherit'}">${Math.round(c.sc)}</span>`}</td>`+
   (LD.co_xu_huong?`<td class="nowrap">${c.xh?['4h','1d','1w'].map(z=>`<span title="${TK[z]}">${XH[c.xh[z]]??'–'}</span>`).join(' · '):'<span class="mu">–</span>'}</td>`:'')+'</tr>').join('')+'</tbody></table></div>'+
  (LD.co_xu_huong?'<div class="mu" style="margin-top:4px">Cột xu hướng: 4 giờ · 1 ngày · 1 tuần (trang thái mô tả từ trang Xu hướng, cập nhật '+(LD.xh_luc?new Date(LD.xh_luc).toLocaleString('vi-VN'):'–')+').</div>':'<div class="mu" style="margin-top:4px">Chưa có dữ liệu xu hướng (reports\\xu_huong_hien_tai.json) – lọc xu hướng sẽ hiện khi trang Xu hướng đã chạy.</div>')+
  (LD.co_rs?'':'<div class="mu">Chưa có điểm mạnh/yếu so với BTC – chạy "Mạnh / yếu so với BTC".</div>')}
// ---------- mo phong ----------
function mpHien(){const v=$('#qdMVao').value;$('#qdMVung').style.display=v.startsWith('ngoai_vung')?'':'none';$('#qdMNO').style.display=v.startsWith('ngoai_vung')?'none':'';$('#qdMPctO').style.display=v=='giam_manh'?'':'none'}
async function mpChay(){const b=$('#qdMChay');b.disabled=true;$('#qdMP').innerHTML='<span class="mu">Đang mô phỏng (vài giây, kèm 200 lần vào lệnh ngẫu nhiên để so)…</span>';
 const d={coin:$('#qdMCoin').value,ngay:$('#qdMNgay').value,vao:$('#qdMVao').value,vung:$('#qdMVungP').value,vung_khung:$('#qdMVungK').value,vao_n:$('#qdMN').value,vao_pct:$('#qdMPct').value,
  loc_tb:$('#qdMLoc').value,ra_giu:$('#qdMGiu').value,ra_cat_lo:$('#qdMSL').value,ra_chot_loi:$('#qdMTP').value,ra_tb:$('#qdMRaTB').value,ra_day:$('#qdMRaDay').value,phi:$('#qdMPhi').value,truot:$('#qdMTruot').value};
 try{MP=await api2('qd_mo_phong',d);mpVe()}catch(e){$('#qdMP').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}finally{b.disabled=false}}
function mpDuong(r){const s=r.duong;if(!s||s.length<2)return '';const W=640,H=220,L=48,R=10,T=10,B=26;let lo=1e9,hi=-1e9;s.forEach(p=>{lo=Math.min(lo,p[1],p[2]);hi=Math.max(hi,p[1],p[2])});
 const x=i=>L+(s[i][0]-s[0][0])/((s[s.length-1][0]-s[0][0])||1)*(W-L-R),y=v=>T+(hi-v)/((hi-lo)||1)*(H-T-B);let v=`<svg viewBox="0 0 ${W} ${H}" style="width:100%;max-width:760px;height:auto;display:block">`;
 for(let i=0;i<=4;i++){const z=lo+(hi-lo)*i/4;v+=`<line x1="${L}" x2="${W-R}" y1="${y(z)}" y2="${y(z)}" stroke="var(--bd)"/><text x="${L-4}" y="${y(z)+4}" text-anchor="end" font-size="10" fill="var(--mu)">${P(z-1,0)}</text>`}
 v+=`<line x1="${L}" x2="${W-R}" y1="${y(1)}" y2="${y(1)}" stroke="var(--mu)" stroke-dasharray="4 3"/>`;
 [0,.25,.5,.75,1].forEach(f=>{const i=Math.round(f*(s.length-1)),t=new Date(s[i][0]);v+=`<text x="${x(i)}" y="${H-8}" text-anchor="${f==0?'start':f==1?'end':'middle'}" font-size="10" fill="var(--mu)">${t.getMonth()+1}/${String(t.getFullYear()).slice(2)}</text>`});
 const pl=(k,m,w)=>`<polyline points="${s.map((p,i)=>x(i).toFixed(1)+','+y(p[k]).toFixed(1)).join(' ')}" fill="none" stroke="${m}" stroke-width="${w}"/>`;
 return v+pl(2,'var(--mu)',1.2)+pl(1,'var(--in)',2)+`<text x="${L+6}" y="${T+12}" font-size="11"><tspan fill="var(--in)">■ quy tắc</tspan> <tspan fill="var(--mu)">■ mua rồi giữ</tspan></text></svg>`}
function mpVe(){const r=MP,e=$('#qdMP');if(!r||!e)return;const q=r.quy_tac,m=r.mua_giu,n=r.ngau_nhien,ch=r.cau_hinh;
 let h=`<div><b>${esc(ten(ch.coin))}</b> · ${esc(r.ten_vao)} · ${new Date(r.tu).toLocaleDateString('vi-VN')} – ${new Date(r.den).toLocaleDateString('vi-VN')} (${Math.round(r.so_nen/24)} ngày) · phí ${ch.phi}% + trượt ${ch.truot}% mỗi chiều</div>`;
 h+='<div style="overflow:auto;margin-top:6px"><table><thead><tr><th></th><th>Lãi/lỗ</th><th>Sụt giảm lớn nhất</th><th>Số lệnh</th><th>Tỷ lệ thắng</th><th>Lãi TB mỗi lệnh</th><th>Thời gian cầm coin</th></tr></thead><tbody>'+
  `<tr><td><b>Quy tắc</b></td><td><b>${PS(q.lai)}</b></td><td>${P(q.sut_giam)}</td><td>${q.so_lenh}</td><td>${P(q.ty_le_thang)}</td><td>${PS(q.lai_tb)}</td><td>${P(q.thoi_gian_cam,0)}</td></tr>`+
  `<tr><td>Mua rồi giữ</td><td>${PS(m.lai)}</td><td>${P(m.sut_giam)}</td><td>1</td><td>–</td><td>–</td><td>100%</td></tr>`+
  (n?`<tr><td>Vào lệnh ngẫu nhiên <span class="mu">(${n.so_lan} lần)</span></td><td>trung vị ${PS(n.trung_vi)} <span class="mu">(80% trong ${P(n.p10)} … ${P(n.p90)})</span></td><td colspan="5" class="mu">cùng tần suất vào, cùng cách ra</td></tr>`:'')+'</tbody></table></div>';
 h+=`<div style="margin-top:4px">Hai nửa giai đoạn: `+r.nua.map(z=>`${new Date(z.tu).toLocaleDateString('vi-VN')}–${new Date(z.den).toLocaleDateString('vi-VN')}: quy tắc ${PS(z.lai)} (${z.so_lenh} lệnh), giữ ${PS(z.giu)}`).join(' · ')+'</div>';
 if(n)h+=`<div style="margin-top:4px"><b>So với ngẫu nhiên:</b> quy tắc tốt hơn <b>${P(n.phan_vi,0)}</b> số lần vào lệnh ngẫu nhiên ${n.phan_vi>=.95?'<span style="color:var(--ok)">(≥ 95% – có dấu hiệu hơn may rủi trên quá khứ)</span>':'<span style="color:var(--wa)">(dưới 95% – chưa phân biệt được với may rủi)</span>'}</div>`;
 const cb=r.canh_bao.slice();cb.push(`Anh đã thử <b>${r.da_thu}</b> quy tắc khác nhau trên máy này. Thử càng nhiều thì quy tắc tốt nhất càng dễ chỉ là may mắn (quá khớp): cứ ~20 quy tắc vô nghĩa sẽ có ~1 cái vượt mốc 95% so với ngẫu nhiên. Nên kiểm lại quy tắc ưng ý trên coin khác / giai đoạn khác trước khi tin.`);
 h+='<div style="margin-top:8px;padding:6px 10px;border-radius:8px;background:var(--wabg)"><b style="color:var(--wa)">⚠ Cảnh báo</b><ul style="margin:4px 0 0 18px;padding:0">'+cb.map(x=>`<li>${x.includes('<b>')?x:esc(x)}</li>`).join('')+'</ul></div>';
 h+='<div style="margin-top:8px">'+mpDuong(r)+'</div>';
 if(r.lenh.length)h+=`<details style="margin-top:6px"><summary style="cursor:pointer">${r.lenh.length<q.so_lenh?r.lenh.length+' lệnh gần nhất':'Danh sách lệnh'}</summary><div style="overflow:auto;max-height:320px"><table><thead><tr><th>Vào</th><th>Giá vào</th><th>Ra</th><th>Giá ra</th><th>Lãi/lỗ</th><th>Lý do ra</th></tr></thead><tbody>`+
  r.lenh.slice().reverse().map(x=>`<tr><td class="nowrap">${new Date(x.vao).toLocaleString('vi-VN')}</td><td>${G(x.p_vao)}</td><td class="nowrap">${new Date(x.ra).toLocaleString('vi-VN')}</td><td>${G(x.p_ra)}</td><td>${PS(x.lai)}</td><td>${esc(x.ly_do)}</td></tr>`).join('')+'</tbody></table></div></details>';
 e.innerHTML=h}
// ---------- danh muc ----------
async function dmTai(){try{DM=await api2('qd_danh_muc');dmVe()}catch(e){$('#qdDM').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}}
function dmVe(){const e=$('#qdDM');if(!e||!DM)return;if(!DM.ds.length){e.innerHTML='<span class="mu">Chưa có danh mục – bấm "Sửa danh mục" để nhập coin, số lượng, giá vốn.</span>';return}
 let tv=0,tg=0,thieu=[];const ds=DM.ds.map(x=>{const c=DM.coin[x.coin]||{},L=live(x.coin),g=L||c.gia,gt=g==null?null:g*x.so_luong,von=x.gia_von*x.so_luong;if(gt!=null){tg+=gt;tv+=von}else thieu.push(x.coin);
  return Object.assign({},x,{g,L,gt,von,c})});
 let h='<div style="overflow:auto"><table><thead><tr><th>Coin</th><th>Số lượng</th><th>Giá vốn</th><th>Giá hiện tại</th><th>Giá trị</th><th>Lãi/lỗ</th><th>%</th><th>Tỷ trọng</th></tr></thead><tbody>'+
  ds.map(x=>`<tr><td class="nowrap"><b>${esc(ten(x.coin))}</b>${x.ghi_chu?' <span class="mu">'+esc(x.ghi_chu)+'</span>':''}</td><td>${x.so_luong.toLocaleString('vi-VN',{maximumFractionDigits:8})}</td><td>${G(x.gia_von)}</td>
   <td class="nowrap">${x.g==null?'<span class="mu">không có giá</span>':G(x.g)+(x.L?'':' <span class="mu" title="giá đóng nến 1 giờ gần nhất">·</span>')}</td><td>${G(x.gt)}</td><td>${x.gt==null?'–':PS0(x.gt-x.von)}</td><td>${x.gt==null||!x.von?'–':PS(x.gt/x.von-1)}</td><td>${x.gt==null||!tg?'–':P(x.gt/tg,0)}</td></tr>`).join('')+
  `<tr style="border-top:2px solid var(--bd)"><td><b>Tổng</b></td><td></td><td>${G(tv)}</td><td></td><td><b>${G(tg)}</b></td><td><b>${PS0(tg-tv)}</b></td><td>${tv?PS(tg/tv-1):'–'}</td><td></td></tr></tbody></table></div>`;
 if(thieu.length)h+=`<div style="color:var(--wa)">Không có giá cho ${thieu.map(ten).map(esc).join(', ')} (coin chưa có trong dữ liệu đã tải) – không tính vào tổng.</div>`;
 // rui ro theo vung 90% tung khung
 const kh=Object.keys(TK);h+='<div style="overflow:auto;margin-top:10px"><table><thead><tr><th>Sau</th><th>Theo vùng dự báo (thận trọng)</th><th>Theo lịch sử 2 năm</th><th>Coin chưa có vùng</th></tr></thead><tbody>'+kh.map(k=>{
  let thap=0,co=0,thieuV=[];ds.forEach(x=>{if(x.gt==null)return;const v=x.c.vung&&x.c.vung[k];if(v&&v.q05&&v.price_now){thap+=x.gt*v.q05/v.price_now;co+=x.gt}else{thap+=x.gt;thieuV.push(x.coin)}});
  const ls=DM.lich_su&&DM.lich_su[k],o1=co?`90% khả năng không thấp hơn <b>${G(thap)}</b> <span style="color:var(--er)">(${G(thap-tg)} · ${P(thap/tg-1)})</span>`:'<span class="mu">–</span>',
   o2=ls&&tg?`không thấp hơn <b>${G(tg*(1+ls.q05))}</b> <span style="color:var(--er)">(${P(ls.q05)})</span> <span class="mu" title="số khoảng độc lập">· ${ls.doc_lap} khoảng</span>`:'<span class="mu">–</span>';
  return `<tr><td class="nowrap">${TK[k]}</td><td>${o1}</td><td>${o2}</td><td class="mu">${thieuV.length?thieuV.map(ten).map(esc).join(', ')+' (tính như giữ nguyên giá)':''}</td></tr>`}).join('')+'</tbody></table></div>';
 e.innerHTML=h}
const PS0=x=>x==null||!isFinite(x)?'–':`<span style="color:${x>0?'var(--ok)':x<0?'var(--er)':'inherit'}">${x>0?'+':''}${G(x)}</span>`;
function dmDong(x){x=x||{};return `<tr><td><input type="text" class="qdC" value="${esc(ten(x.coin||''))}" placeholder="BTC" style="width:90px;padding:4px 6px"></td><td><input type="text" class="qdS" value="${x.so_luong??''}" style="width:120px;padding:4px 6px"></td>
 <td><input type="text" class="qdG" value="${x.gia_von??''}" style="width:120px;padding:4px 6px"></td><td><input type="text" class="qdN" value="${esc(x.ghi_chu||'')}" maxlength="100" style="width:160px;padding:4px 6px"></td><td><button class="btn sm ghost" data-qdxoa="1" title="Xóa dòng">✕</button></td></tr>`}
$('#qdDMSua').onclick=()=>{const f=$('#qdDMForm');f.style.display=f.style.display=='none'?'':'none';if(f.style.display=='')$('#qdDMNhap').innerHTML=(DM&&DM.ds.length?DM.ds:[{}]).map(dmDong).join('')};
$('#qdDMThem').onclick=()=>$('#qdDMNhap').insertAdjacentHTML('beforeend',dmDong());
$('#qdDMHuy').onclick=()=>{$('#qdDMForm').style.display='none'};
$('#qdDMNhap').addEventListener('click',e=>{const b=e.target.closest('[data-qdxoa]');if(b)b.closest('tr').remove()});
$('#qdDMLuu').onclick=async()=>{const ds=$$('#qdDMNhap tr').map(r=>({coin:r.querySelector('.qdC').value.trim(),so_luong:SO(r.querySelector('.qdS').value),gia_von:SO(r.querySelector('.qdG').value)??0,ghi_chu:r.querySelector('.qdN').value})).filter(x=>x.coin);
 try{DM=await api2('qd_danh_muc_luu',{ds});toast(DM.thong_bao);$('#qdDMForm').style.display='none';dmVe()}catch(e){toast(e.message,1)}};
['#qdLKhung','#qdLRS','#qdLVT','#qdLXH','#qdLXep'].forEach(s=>$(s).addEventListener('change',locVe));
['#qdLBMin','#qdLBMax','#qdL24Min','#qdL24Max'].forEach(s=>$(s).addEventListener('input',locVe));
$('#qdLXoa').onclick=()=>{['#qdLBMin','#qdLBMax','#qdL24Min','#qdL24Max'].forEach(s=>$(s).value='');['#qdLRS','#qdLVT','#qdLXH'].forEach(s=>$(s).value='');$('#qdLXep').value='hang';locVe()};
$('#qdLocMoi').onclick=()=>{locTai();dmTai()};
$('#qdMVao').onchange=mpHien;$('#qdMChay').onclick=mpChay;mpHien();
setInterval(()=>{if(document.hidden||!$('#qdLoc')||!$('#qdLoc').offsetParent)return;if(document.activeElement&&document.activeElement.closest&&document.activeElement.closest('#qdLocThe,#qdDMThe'))return;locVe();dmVe()},10000);
window.qdTai=()=>{locTai();dmTai()};
})(__QDM__);
'''


def js_ghep(ma):
    """JS cua the, goi API cua trang 'ma' (vd 'coin' khi ghep tam vao trang_coin, 'quyet-dinh' khi la trang rieng P4)."""
    return JS.replace('__QDM__', json.dumps(ma))


KHI_MO = 'qdTai()'
GET = dict(qd_loc=loc, qd_danh_muc=danh_muc)
POST = dict(qd_danh_muc_luu=danh_muc_luu, qd_mo_phong=mo_phong, qd_xoa_da_thu=xoa_da_thu)
QUYEN = {k: ('SO_HOA', 'GHI') for k in POST}
ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 6h16M7 12h10M10 18h4"/></svg>')

TRANG = dict(ma='quyet-dinh', ten='Ra quyết định', icon=ICON,
             html='<section class="page" id="p-quyet-dinh"><div class="top"><div><h1>Công cụ ra quyết định</h1><div class="sub">Lọc chọn coin · mô phỏng quy tắc trên quá khứ · danh mục tự nhập. '
                  'Không nối sàn, không đặt lệnh. <b>Tham khảo, không phải khuyến nghị đầu tư.</b></div></div></div><div class="wrap">' + HTML_NOI + '</div></section>',
             js=js_ghep('quyet-dinh'), khi_mo=KHI_MO, get=GET, post=POST, quyen=QUYEN)
