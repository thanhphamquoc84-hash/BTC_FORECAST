# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - KET NOI TAI KHOAN BINANCE FUTURES USDS-M (chi thu vien chuan)

Cau hinh trong file .env (ngoai Git) - KHONG BAO GIO gui secret ra trinh duyet / nhat ky:
  BINANCE_API_KEY=...
  BINANCE_API_SECRET=...
  BINANCE_TESTNET=1               # 1 = san thu (mac dinh, tien ao); 0 = tai khoan THAT
  BINANCE_CHO_DAT_LENH=0          # 0 = chi xem so du / vi the (mac dinh); 1 = cho phep dat lenh
  BINANCE_CHO_DAT_LENH_TU_XA=0    # 1 = Admin dang nhap tu dien thoai (che do --public) cung duoc dat lenh
  BINANCE_GIOI_HAN_USD=200        # gia tri danh nghia toi da 1 lenh (USDT, da tinh don bay)
  BINANCE_DON_BAY_TOI_DA=5

An toan:
  - Dat lenh 2 buoc: xem_truoc -> tra ve ma xac nhan dung 1 lan, het han sau 60 giay -> xac_nhan.
  - newClientOrderId duy nhat cho moi lenh (bam 2 lan khong tao 2 lenh).
  - Moi lenh (ke ca loi) ghi vao data/lenh_binance.jsonl (khong co key / secret / chu ky).
  - Khuyen nghi: tao API key chi bat 'Futures', gioi han IP, KHONG bat quyen rut tien.
"""
import hashlib, hmac, json, os, secrets, threading, time, urllib.error, urllib.parse, urllib.request
from decimal import Decimal, ROUND_DOWN

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL_THAT = 'https://fapi.binance.com'
URL_THU = 'https://testnet.binancefuture.com'
HAN_XAC_NHAN = 60          # giay
RECV_WINDOW = 5000

LOI_MA = {
    -1021: 'Giờ máy tính lệch với giờ Binance – hãy đồng bộ giờ Windows rồi thử lại.',
    -1022: 'Chữ ký sai – kiểm tra lại BINANCE_API_SECRET.',
    -2014: 'API key sai định dạng.',
    -2015: 'API key sai, IP máy không nằm trong danh sách cho phép, hoặc key chưa bật quyền Futures.',
    -2019: 'Không đủ ký quỹ để mở lệnh.',
    -2022: 'Lệnh giảm vị thế bị từ chối (không còn vị thế để đóng).',
    -1111: 'Số lượng / giá sai số lẻ cho phép của cặp này.',
    -4164: 'Giá trị lệnh nhỏ hơn mức tối thiểu Binance cho phép.',
    -4061: 'Chế độ vị thế (One-way / Hedge) không khớp với lệnh.',
    -4003: 'Số lượng phải lớn hơn 0.',
    -4120: 'Binance yêu cầu đặt cắt lỗ / chốt lời qua API lệnh điều kiện (Algo).',
    -2021: 'Giá kích hoạt đã bị vượt qua – lệnh sẽ khớp ngay, hãy chọn giá khác.',
}


class LoiBinance(RuntimeError):
    def __init__(self, msg, ma=None):
        super().__init__(msg)
        self.ma = ma


# ------------------------------------------------------------------ cau hinh
def doc_cau_hinh(goc=None, env=None):
    """Doc .env + bien moi truong (bien moi truong uu tien). Tra dict da chuan hoa."""
    kq = {}
    p = os.path.join(goc or GOC, '.env')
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
    for k, v in (os.environ if env is None else env).items():
        if k.startswith('BINANCE_') and v:
            kq[k] = v

    def _so(k, md):
        try:
            return float(kq.get(k, md))
        except (TypeError, ValueError):
            return float(md)

    return {
        'key': kq.get('BINANCE_API_KEY', '').strip(),
        'secret': kq.get('BINANCE_API_SECRET', '').strip(),
        'testnet': kq.get('BINANCE_TESTNET', '1').strip() != '0',
        'cho_dat_lenh': kq.get('BINANCE_CHO_DAT_LENH', '0').strip() == '1',
        'cho_tu_xa': kq.get('BINANCE_CHO_DAT_LENH_TU_XA', '0').strip() == '1',
        'gioi_han_usd': max(5.0, _so('BINANCE_GIOI_HAN_USD', 200)),
        'don_bay_toi_da': int(max(1, min(125, _so('BINANCE_DON_BAY_TOI_DA', 5)))),
    }


def che_key(key):
    return ('…' + key[-4:]) if len(key) >= 8 else ('(chưa có)' if not key else '…')


# ------------------------------------------------------------------ HTTP
def _http_that(method, url, headers, timeout=10):
    req = urllib.request.Request(url, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode('utf-8') or 'null')
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode('utf-8') or 'null')
        except ValueError:
            return e.code, None


def ky(secret, query):
    return hmac.new(secret.encode('utf-8'), query.encode('utf-8'), hashlib.sha256).hexdigest()


def lam_tron_xuong(x, buoc):
    """Lam tron XUONG theo buoc (stepSize / tickSize) bang Decimal, tra chuoi khong mu khoa hoc."""
    b = Decimal(str(buoc))
    if b <= 0:
        return format(Decimal(str(x)).normalize(), 'f')
    v = (Decimal(str(x)) / b).to_integral_value(rounding=ROUND_DOWN) * b
    so_le = min(b.normalize().as_tuple().exponent, 0)          # '0.00100000' -> 3 chu so le (bo so 0 thua)
    return format(v.quantize(Decimal(1).scaleb(so_le)), 'f')


class SanBinance:
    """Goi API Binance Futures USDS-M. `http(method, url, headers)` -> (status, json) thay duoc khi kiem thu."""

    def __init__(self, key, secret, testnet=True, http=None, dong_ho=None):
        if not key or not secret:
            raise LoiBinance('Chưa cấu hình BINANCE_API_KEY / BINANCE_API_SECRET trong file .env')
        self.key, self.secret, self.testnet = key, secret, bool(testnet)
        self.url = URL_THU if testnet else URL_THAT
        self.http = http or _http_that
        self.dong_ho = dong_ho or time.time
        self.lech_ms = 0
        self._info = None
        self._info_ts = 0.0

    def _goi(self, method, path, params=None, can_ky=False, _lan=0):
        params = {k: v for k, v in (params or {}).items() if v is not None}
        headers = {'User-Agent': 'BTC_FORECAST/1.0'}
        q = urllib.parse.urlencode(params)
        if can_ky:
            params['recvWindow'] = RECV_WINDOW
            params['timestamp'] = int(self.dong_ho() * 1000) + self.lech_ms
            q = urllib.parse.urlencode(params)
            q += '&signature=' + ky(self.secret, q)
            headers['X-MBX-APIKEY'] = self.key
        url = self.url + path + ('?' + q if q else '')
        st, j = self.http(method, url, headers)
        if st == 200:
            return j
        ma = j.get('code') if isinstance(j, dict) else None
        if ma == -1021 and _lan == 0:                 # lenh bi tu choi vi lech gio -> chua thuc hien, dong bo roi thu lai 1 lan
            self.dong_bo_gio()
            return self._goi(method, path, {k: v for k, v in params.items() if k not in ('recvWindow', 'timestamp')}, can_ky, 1)
        msg = j.get('msg') if isinstance(j, dict) else ''
        raise LoiBinance('%s (Binance %s: %s)' % (LOI_MA.get(ma, 'Binance từ chối yêu cầu'), ma if ma is not None else 'HTTP %s' % st, msg or ''), ma)

    # ---- cong khai
    def dong_bo_gio(self):
        j = self._goi('GET', '/fapi/v1/time')
        self.lech_ms = int(j['serverTime']) - int(self.dong_ho() * 1000)
        return self.lech_ms

    def gia(self, sym):
        return float(self._goi('GET', '/fapi/v1/ticker/price', {'symbol': sym})['price'])

    def bo_loc(self, sym):
        """-> dict(step, min_qty, tick, min_notional) cua 1 cap (cache exchangeInfo 1 gio)."""
        if self._info is None or self.dong_ho() - self._info_ts > 3600:
            self._info = {s['symbol']: s for s in self._goi('GET', '/fapi/v1/exchangeInfo').get('symbols', [])}
            self._info_ts = self.dong_ho()
        s = self._info.get(sym)
        if not s or s.get('status') != 'TRADING':
            raise LoiBinance('Cặp %s không giao dịch được trên Binance Futures' % sym)
        f = {x['filterType']: x for x in s.get('filters', [])}
        lot = f.get('MARKET_LOT_SIZE') or f.get('LOT_SIZE') or {}
        lot2 = f.get('LOT_SIZE') or lot
        return {
            'step': lot2.get('stepSize', '0.001'),
            'step_market': lot.get('stepSize', lot2.get('stepSize', '0.001')),
            'min_qty': float(lot2.get('minQty', 0) or 0),
            'max_qty_market': float(lot.get('maxQty', 0) or 0),
            'tick': (f.get('PRICE_FILTER') or {}).get('tickSize', '0.01'),
            'min_notional': float((f.get('MIN_NOTIONAL') or {}).get('notional', 5) or 5),
        }

    # ---- can ky
    def tai_khoan(self):
        return self._goi('GET', '/fapi/v2/account', can_ky=True)

    def vi_the(self):
        return [p for p in self._goi('GET', '/fapi/v2/positionRisk', can_ky=True) if float(p.get('positionAmt') or 0) != 0]

    def lenh_cho(self):
        return self._goi('GET', '/fapi/v1/openOrders', can_ky=True)

    def hedge_mode(self):
        return bool(self._goi('GET', '/fapi/v1/positionSide/dual', can_ky=True).get('dualSidePosition'))

    def dat_don_bay(self, sym, lev):
        return self._goi('POST', '/fapi/v1/leverage', {'symbol': sym, 'leverage': int(lev)}, can_ky=True)

    def dat_lenh(self, p):
        return self._goi('POST', '/fapi/v1/order', p, can_ky=True)

    def huy_lenh(self, sym, order_id):
        return self._goi('DELETE', '/fapi/v1/order', {'symbol': sym, 'orderId': int(order_id)}, can_ky=True)

    def huy_tat_ca(self, sym):
        return self._goi('DELETE', '/fapi/v1/allOpenOrders', {'symbol': sym}, can_ky=True)

    # ---- lenh dieu kien (cat lo / chot loi): tu 09/12/2025 Binance chuyen sang Algo Service, /fapi/v1/order tra loi -4120
    def dat_lenh_dk(self, p):
        return self._goi('POST', '/fapi/v1/algoOrder', p, can_ky=True)

    def lenh_dk_cho(self, sym=None):
        r = self._goi('GET', '/fapi/v1/openAlgoOrders', {'symbol': sym} if sym else None, can_ky=True)
        return r.get('orders', []) if isinstance(r, dict) else (r or [])

    def huy_lenh_dk(self, algo_id):
        return self._goi('DELETE', '/fapi/v1/algoOrder', {'algoId': int(algo_id)}, can_ky=True)


# ------------------------------------------------------------------ nghiep vu (dat lenh 2 buoc)
_LOCK = threading.Lock()
_CHO = {}       # ma xac nhan -> (het_han, lenh)
_SAN = {}       # (key, testnet) -> SanBinance (giu cache exchangeInfo / lech gio)


def lay_san(cfg, http=None):
    if http is not None:
        return SanBinance(cfg['key'], cfg['secret'], cfg['testnet'], http=http)
    k = (cfg['key'], cfg['secret'], cfg['testnet'])
    with _LOCK:
        if k not in _SAN:
            _SAN.clear()
            _SAN[k] = SanBinance(cfg['key'], cfg['secret'], cfg['testnet'])
        return _SAN[k]


def _kiem_quyen(cfg, tu_may_nay):
    if not cfg['cho_dat_lenh']:
        raise LoiBinance('Đặt lệnh đang TẮT. Muốn bật: thêm BINANCE_CHO_DAT_LENH=1 vào file .env rồi khởi động lại phần mềm.')
    if not tu_may_nay and not cfg['cho_tu_xa']:
        raise LoiBinance('Đặt lệnh từ xa đang TẮT. Muốn bật: thêm BINANCE_CHO_DAT_LENH_TU_XA=1 vào file .env.')


def _chuan_sym(s):
    s = str(s or '').strip().upper().replace('/', '')
    if not s:
        raise LoiBinance('Chưa chọn coin')
    if not s.endswith('USDT'):
        s += 'USDT'
    if not s.replace('USDT', '').isalnum():
        raise LoiBinance('Mã coin không hợp lệ')
    return s


def _cat_cho(lenh, bay_gio):
    tk = secrets.token_urlsafe(16)
    with _LOCK:
        for k in [k for k, (h, _) in _CHO.items() if h < bay_gio]:
            _CHO.pop(k, None)
        _CHO[tk] = (bay_gio + HAN_XAC_NHAN, lenh)
    return tk


def _doc_gia(d, k):
    try:
        v = float(d.get(k) or 0)
    except (TypeError, ValueError):
        raise LoiBinance('Giá %s không hợp lệ' % ('cắt lỗ' if k == 'sl' else 'chốt lời'))
    return v if v > 0 else None


def _kiem_sl_tp(chieu, gia_ref, sl, tp):
    """LONG: cat lo < gia < chot loi; SHORT: chot loi < gia < cat lo. Lech toi da 50%."""
    for v, ten in ((sl, 'Cắt lỗ'), (tp, 'Chốt lời')):
        if v and abs(v / gia_ref - 1) > 0.5:
            raise LoiBinance('%s lệch quá 50%% so với giá %s – kiểm tra lại' % (ten, gia_ref))
    if chieu == 'LONG':
        if sl and sl >= gia_ref:
            raise LoiBinance('Lệnh LONG: giá cắt lỗ phải THẤP hơn giá hiện tại/giá vào (%s)' % gia_ref)
        if tp and tp <= gia_ref:
            raise LoiBinance('Lệnh LONG: giá chốt lời phải CAO hơn giá hiện tại/giá vào (%s)' % gia_ref)
    else:
        if sl and sl <= gia_ref:
            raise LoiBinance('Lệnh SHORT: giá cắt lỗ phải CAO hơn giá hiện tại/giá vào (%s)' % gia_ref)
        if tp and tp >= gia_ref:
            raise LoiBinance('Lệnh SHORT: giá chốt lời phải THẤP hơn giá hiện tại/giá vào (%s)' % gia_ref)


def _tham_so_dk(sym, chieu, loai_dk, gia_kich, qty_s, hedge):
    """Lenh dieu kien dong `qty_s` cua vi the `chieu`. Dung quantity (khong closePosition) de chi bao ve dung phan lenh nay."""
    p = {'algoType': 'CONDITIONAL', 'symbol': sym, 'side': 'SELL' if chieu == 'LONG' else 'BUY',
         'type': 'STOP_MARKET' if loai_dk == 'sl' else 'TAKE_PROFIT_MARKET', 'triggerPrice': gia_kich,
         'quantity': qty_s, 'workingType': 'MARK_PRICE', 'priceProtect': 'true',
         'clientAlgoId': 'btcf_%s_%s' % (loai_dk, secrets.token_hex(6))}
    if hedge:
        p['positionSide'] = chieu       # hedge mode: khong duoc gui reduceOnly
    else:
        p['reduceOnly'] = 'true'
    return p


def xem_truoc_mo(d, cfg, san, tu_may_nay=True, bay_gio=None):
    """Kiem tra & chuan hoa 1 lenh MO vi the -> {ma_xac_nhan, tom_tat}. CHUA gui len Binance."""
    _kiem_quyen(cfg, tu_may_nay)
    bay_gio = time.time() if bay_gio is None else bay_gio
    sym = _chuan_sym(d.get('sym'))
    chieu = str(d.get('chieu') or '').upper()
    if chieu not in ('LONG', 'SHORT'):
        raise LoiBinance('Chọn chiều LONG hoặc SHORT')
    loai = 'LIMIT' if str(d.get('loai') or '').upper() == 'LIMIT' else 'MARKET'
    try:
        usd = float(d.get('usd') or 0)
        lev = int(float(d.get('don_bay') or 1))
    except (TypeError, ValueError):
        raise LoiBinance('Số tiền / đòn bẩy không hợp lệ')
    if usd <= 0:
        raise LoiBinance('Nhập giá trị lệnh (USDT) lớn hơn 0')
    if not 1 <= lev <= cfg['don_bay_toi_da']:
        raise LoiBinance('Đòn bẩy phải từ 1 đến %d (giới hạn trong .env)' % cfg['don_bay_toi_da'])
    if usd > cfg['gioi_han_usd'] + 1e-9:
        raise LoiBinance('Giá trị lệnh %.2f USDT vượt giới hạn %.2f USDT/lệnh (BINANCE_GIOI_HAN_USD)' % (usd, cfg['gioi_han_usd']))
    bl = san.bo_loc(sym)
    gia_tt = san.gia(sym)
    gia_lenh = None
    if loai == 'LIMIT':
        try:
            gia_lenh = float(d.get('gia') or 0)
        except (TypeError, ValueError):
            gia_lenh = 0
        if gia_lenh <= 0:
            raise LoiBinance('Lệnh LIMIT cần nhập giá')
        if abs(gia_lenh / gia_tt - 1) > 0.2:
            raise LoiBinance('Giá LIMIT lệch quá 20%% so với giá hiện tại (%s) – kiểm tra lại' % gia_tt)
        gia_s = lam_tron_xuong(gia_lenh, bl['tick'])
        gia_lenh = float(gia_s)
    gia_tinh = gia_lenh or gia_tt
    qty_s = lam_tron_xuong(usd / gia_tinh, bl['step_market'] if loai == 'MARKET' else bl['step'])
    qty = float(qty_s)
    if qty <= 0 or qty < bl['min_qty']:
        raise LoiBinance('Số lượng %s nhỏ hơn mức tối thiểu %s của %s – tăng số tiền' % (qty_s, bl['min_qty'], sym))
    notional = qty * gia_tinh
    if notional < bl['min_notional']:
        raise LoiBinance('Giá trị lệnh %.2f USDT nhỏ hơn mức tối thiểu %.2f USDT của Binance' % (notional, bl['min_notional']))
    sl, tp = _doc_gia(d, 'sl'), _doc_gia(d, 'tp')
    if (sl or tp) and loai == 'LIMIT':
        raise LoiBinance('Cắt lỗ / chốt lời kèm theo chỉ dùng cho lệnh Thị trường. Với lệnh Giới hạn: chờ khớp rồi bấm "SL/TP" ở vị thế.')
    _kiem_sl_tp(chieu, gia_tt, sl, tp)
    sl_s = lam_tron_xuong(sl, bl['tick']) if sl else None
    tp_s = lam_tron_xuong(tp, bl['tick']) if tp else None
    hedge = san.hedge_mode()
    p = {'symbol': sym, 'side': 'BUY' if chieu == 'LONG' else 'SELL', 'type': loai, 'quantity': qty_s,
         'newClientOrderId': 'btcf_' + secrets.token_hex(8), 'newOrderRespType': 'RESULT'}
    if loai == 'LIMIT':
        p['price'] = gia_s
        p['timeInForce'] = 'GTC'
    if hedge:
        p['positionSide'] = chieu
    dk = [_tham_so_dk(sym, chieu, k, v, qty_s, hedge) for k, v in (('sl', sl_s), ('tp', tp_s)) if v]
    lenh = {'kieu': 'mo', 'sym': sym, 'chieu': chieu, 'loai': loai, 'don_bay': lev, 'params': p, 'dk': dk, 'hedge': hedge, 'testnet': cfg['testnet']}
    tom = {'sym': sym, 'chieu': chieu, 'loai': loai, 'so_luong': qty_s, 'gia': gia_lenh or gia_tt, 'gia_hien_tai': gia_tt,
           'gia_tri_usd': round(notional, 2), 'ky_quy_usd': round(notional / lev, 2), 'don_bay': lev,
           'testnet': cfg['testnet'], 'hedge': hedge, 'het_han_giay': HAN_XAC_NHAN,
           'sl': float(sl_s) if sl_s else None, 'tp': float(tp_s) if tp_s else None,
           'lo_khi_sl': round(abs(float(sl_s) - gia_tt) * qty, 2) if sl_s else None,
           'lai_khi_tp': round(abs(float(tp_s) - gia_tt) * qty, 2) if tp_s else None}
    return {'ma_xac_nhan': _cat_cho(lenh, bay_gio), 'tom_tat': tom}


def xem_truoc_sltp(d, cfg, san, tu_may_nay=True, bay_gio=None):
    """Dat cat lo / chot loi cho 1 vi the DANG MO (vd lenh Gioi han vua khop)."""
    _kiem_quyen(cfg, tu_may_nay)
    bay_gio = time.time() if bay_gio is None else bay_gio
    sym = _chuan_sym(d.get('sym'))
    ps = str(d.get('position_side') or 'BOTH').upper()
    vt = [x for x in san.vi_the() if x.get('symbol') == sym and str(x.get('positionSide', 'BOTH')).upper() == ps]
    if not vt:
        raise LoiBinance('Không thấy vị thế %s đang mở' % sym)
    amt = float(vt[0]['positionAmt'])
    chieu = 'LONG' if amt > 0 else 'SHORT'
    sl, tp = _doc_gia(d, 'sl'), _doc_gia(d, 'tp')
    if not sl and not tp:
        raise LoiBinance('Nhập ít nhất giá cắt lỗ hoặc chốt lời')
    gia_mark = float(vt[0].get('markPrice') or 0) or san.gia(sym)
    _kiem_sl_tp(chieu, gia_mark, sl, tp)
    bl = san.bo_loc(sym)
    qty_s = lam_tron_xuong(abs(amt), bl['step_market'])
    sl_s = lam_tron_xuong(sl, bl['tick']) if sl else None
    tp_s = lam_tron_xuong(tp, bl['tick']) if tp else None
    hedge = ps in ('LONG', 'SHORT')
    dk = [_tham_so_dk(sym, chieu, k, v, qty_s, hedge) for k, v in (('sl', sl_s), ('tp', tp_s)) if v]
    lenh = {'kieu': 'sltp', 'sym': sym, 'chieu': chieu, 'ps': ps, 'params': None, 'dk': dk, 'testnet': cfg['testnet']}
    gia_vao = float(vt[0].get('entryPrice') or 0)
    tom = {'sym': sym, 'chieu': chieu, 'so_luong': qty_s, 'gia_vao': gia_vao, 'gia_hien_tai': gia_mark,
           'sl': float(sl_s) if sl_s else None, 'tp': float(tp_s) if tp_s else None,
           'lo_khi_sl': round((float(sl_s) - gia_vao) * amt, 2) if sl_s and gia_vao else None,
           'lai_khi_tp': round((float(tp_s) - gia_vao) * amt, 2) if tp_s and gia_vao else None,
           'testnet': cfg['testnet'], 'het_han_giay': HAN_XAC_NHAN}
    return {'ma_xac_nhan': _cat_cho(lenh, bay_gio), 'tom_tat': tom}


def xem_truoc_dong(d, cfg, san, tu_may_nay=True, bay_gio=None):
    """Chuan bi lenh MARKET dong toan bo 1 vi the dang mo -> {ma_xac_nhan, tom_tat}."""
    _kiem_quyen(cfg, tu_may_nay)
    bay_gio = time.time() if bay_gio is None else bay_gio
    sym = _chuan_sym(d.get('sym'))
    ps = str(d.get('position_side') or 'BOTH').upper()
    vt = [x for x in san.vi_the() if x.get('symbol') == sym and str(x.get('positionSide', 'BOTH')).upper() == ps]
    if not vt:
        raise LoiBinance('Không thấy vị thế %s đang mở' % sym)
    amt = float(vt[0]['positionAmt'])
    bl = san.bo_loc(sym)
    qty_s = lam_tron_xuong(abs(amt), bl['step_market'])
    p = {'symbol': sym, 'side': 'SELL' if amt > 0 else 'BUY', 'type': 'MARKET', 'quantity': qty_s,
         'newClientOrderId': 'btcf_' + secrets.token_hex(8), 'newOrderRespType': 'RESULT'}
    if ps in ('LONG', 'SHORT'):
        p['positionSide'] = ps          # hedge mode: khong dung reduceOnly
    else:
        p['reduceOnly'] = 'true'
    lenh = {'kieu': 'dong', 'sym': sym, 'chieu': 'LONG' if amt > 0 else 'SHORT', 'loai': 'MARKET', 'params': p, 'testnet': cfg['testnet']}
    tom = {'sym': sym, 'dong': 'LONG' if amt > 0 else 'SHORT', 'so_luong': qty_s, 'gia_vao': float(vt[0].get('entryPrice') or 0),
           'gia_hien_tai': float(vt[0].get('markPrice') or 0), 'lai_lo_usd': round(float(vt[0].get('unRealizedProfit') or 0), 2),
           'testnet': cfg['testnet'], 'het_han_giay': HAN_XAC_NHAN}
    return {'ma_xac_nhan': _cat_cho(lenh, bay_gio), 'tom_tat': tom}


def ghi_nhat_ky(muc, goc=None):
    p = os.path.join(goc or GOC, 'data', 'lenh_binance.jsonl')
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'a', encoding='utf-8') as f:
            f.write(json.dumps(muc, ensure_ascii=False) + '\n')
    except OSError:
        pass


def xac_nhan(ma, cfg, san, tu_may_nay=True, nguoi='', bay_gio=None, goc=None):
    """Gui lenh da xem truoc len Binance. Ma xac nhan dung 1 lan."""
    _kiem_quyen(cfg, tu_may_nay)
    bay_gio = time.time() if bay_gio is None else bay_gio
    with _LOCK:
        muc = _CHO.pop(str(ma or ''), None)
    if not muc:
        raise LoiBinance('Mã xác nhận không đúng hoặc đã dùng – hãy bấm "Xem trước" lại')
    het_han, lenh = muc
    if bay_gio > het_han:
        raise LoiBinance('Đã quá %d giây kể từ lúc xem trước – giá có thể đã đổi, hãy xem trước lại' % HAN_XAC_NHAN)
    if lenh['testnet'] != cfg['testnet']:
        raise LoiBinance('Cấu hình sàn thật / sàn thử vừa thay đổi – hãy xem trước lại')
    nk = {'ts': int(bay_gio * 1000), 'nguoi': nguoi or 'may_chu', 'testnet': cfg['testnet'], 'kieu': lenh['kieu'],
          'params': lenh['params'] or {'symbol': lenh['sym'], 'side': 'SL/TP'}}
    kq = {}
    if lenh['params']:
        try:
            if lenh['kieu'] == 'mo':
                san.dat_don_bay(lenh['sym'], lenh['don_bay'])
            r = san.dat_lenh(lenh['params'])
        except LoiBinance as e:
            nk['loi'] = str(e)
            ghi_nhat_ky(nk, goc)
            raise
        kq = {k: r.get(k) for k in ('orderId', 'clientOrderId', 'status', 'executedQty', 'avgPrice', 'price', 'origQty', 'side', 'type', 'symbol')}
        nk['ket_qua'] = kq
    ra = {'ok': True, 'lenh': kq, 'testnet': cfg['testnet'], 'dk': [], 'canh_bao': []}
    # Cat lo / chot loi: theo so luong da khop that (neu co)
    da_khop = kq.get('executedQty')
    for p in lenh.get('dk') or []:
        p = dict(p)
        if lenh['kieu'] == 'mo' and da_khop and float(da_khop) > 0:
            p['quantity'] = da_khop
        ten = 'Cắt lỗ' if p['type'] == 'STOP_MARKET' else 'Chốt lời'
        try:
            rd = san.dat_lenh_dk(p)
            ra['dk'].append({'ten': ten, 'algoId': rd.get('algoId'), 'trigger': p['triggerPrice'], 'trang_thai': rd.get('algoStatus')})
        except LoiBinance as e:
            ra['canh_bao'].append('%s CHƯA đặt được: %s' % (ten, e))
    if lenh['kieu'] == 'dong':           # dong vi the -> huy SL/TP con treo cua vi the do (tranh kich hoat nham ve sau)
        try:
            ps = lenh['params'].get('positionSide', 'BOTH')
            for o in san.lenh_dk_cho(lenh['sym']):
                if str(o.get('positionSide', 'BOTH')).upper() == ps:
                    san.huy_lenh_dk(o['algoId'])
        except LoiBinance as e:
            ra['canh_bao'].append('Chưa hủy được cắt lỗ / chốt lời cũ của %s: %s – hãy hủy tay ở mục Lệnh điều kiện' % (lenh['sym'], e))
    if lenh.get('dk') and len(ra['dk']) < len(lenh['dk']) and lenh['kieu'] == 'mo':
        ra['canh_bao'].append('⚠ Vị thế %s ĐANG MỞ nhưng thiếu cắt lỗ / chốt lời – hãy đặt lại ngay bằng nút "SL/TP" ở vị thế.' % lenh['sym'])
    nk['dk'] = ra['dk']
    if ra['canh_bao']:
        nk['canh_bao'] = ra['canh_bao']
    ghi_nhat_ky(nk, goc)
    if lenh['kieu'] == 'sltp' and not ra['dk']:
        raise LoiBinance('; '.join(ra['canh_bao']) or 'Không đặt được cắt lỗ / chốt lời')
    return ra


def doc_nhat_ky(goc=None, so_dong=30):
    p = os.path.join(goc or GOC, 'data', 'lenh_binance.jsonl')
    try:
        with open(p, encoding='utf-8') as f:
            ds = f.readlines()[-so_dong:]
    except OSError:
        return []
    ra = []
    for d in reversed(ds):
        try:
            ra.append(json.loads(d))
        except ValueError:
            pass
    return ra
