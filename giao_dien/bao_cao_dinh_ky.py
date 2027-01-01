# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - BAO CAO GIO / BAO CAO NGAY ve BTC va thi truong + CHAM DIEM cac loai bao cao (01/01/2027).

  - Bao cao GIO: gia, vung gia du bao, dong tien BTC, coin manh hon BTC. Khong goi Google AI (de danh luot mien phi).
  - Bao cao NGAY: them bo loc xu huong 50 ngay, tam ly, OI 100 coin, lich su kien, ket qua cham 24 gio qua, Google AI doc doc lap.
  - Moi bao cao ghi san dieu SE cham (vung gia 1 / 4 / 24 gio; nhom manh hon BTC sau 24 gio; huong Google AI) roi tu cham khi den han.
    Khong ghi huong tang / giam cua phan mem: do 01/01/2027 phan mem doan huong khong hon tung dong xu.
  - danh_gia(): cham lai moi loai bao cao phan mem dang co bang gia that.
Tep: reports/dinh_ky/GIO-YYYYMMDD-HHMM.json, NGAY-YYYYMMDD-HHMM.json. Lich: lavita_cap_nhat.py goi '--lich' moi gio. Khong gui Telegram.
Chay: _python\python.exe -X utf8 giao_dien\bao_cao_dinh_ky.py gio | ngay [--khong_ai] | --lich | --danh_gia
"""
import json, math, os, re, sqlite3, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from html import escape as e

import bao_cao_da_thi_truong as B
import manh_hon_btc as M
import nhan_dinh_coin as N

THU_MUC = os.path.join(N.GOC, 'reports', 'dinh_ky')
TEP_NC = os.path.join(N.GOC, 'reports', 'nghien_cuu', 'rut_chien_luoc.json')
TEP_BC = os.path.join(N.GOC, 'data', 'boi_canh.json')
DB_100 = os.path.join(N.GOC, 'data', 'top_100.sqlite')
DB_4H = os.path.join(N.GOC, 'data', 'doan_nen_4h.sqlite')
TEP_DRIVE = 'BAO_CAO_NGAY.md'
GIO, NGAY = N.GIO, 24 * N.GIO
KHUNG_DB = (('1h', '1 giờ', 1), ('4h', '4 giờ', 4), ('1d', '24 giờ', 24))
TEN = {'gio': 'Báo cáo giờ', 'ngay': 'Báo cáo ngày'}
GIO_NGAY = 7                    # lan chay dau tien tu 07:00 lap bao cao ngay
IT_MAU = 30
_MA = re.compile(r'(GIO|NGAY)-\d{8}-\d{4}')
_KHOA = threading.Lock()
gia, pt, so, gio = N.gia, N.pt, N.so, N.gio


def _ro(db):
    return sqlite3.connect('file:%s?mode=ro' % db.replace('\\', '/'), uri=True, timeout=30)


def _hoi(db, lenh, ts=()):
    """Doc CSDL; tep chua co -> []."""
    if not os.path.isfile(db):
        return []
    c = _ro(db)
    try:
        return c.execute(lenh, ts).fetchall()
    finally:
        c.close()


def _so_khoa(d):
    """JSON doi khoa so thanh chu ('24'); doi lai de dung chung ham doc."""
    return {int(k) if k.isdigit() else k: v for k, v in d.items()}


def _doc_json(tep):
    try:
        with open(tep, encoding='utf-8') as f:
            return json.load(f, object_hook=_so_khoa)
    except (OSError, ValueError):
        return None


# ------------------------------------------------------------------ lay so lieu
def vung_du_bao(now, db=None):
    """Vung gia du bao BTC moi nhat; ban cu hon 2,5 gio thi khong dung."""
    ra = []
    for h, ten, _ in KHUNG_DB:
        r = _hoi(db or M.DB, 'SELECT created_ts,target_ts,price_now,q05,q15,q50,q85,q95 FROM forecasts WHERE symbol=? AND horizon=? ORDER BY created_ts DESC LIMIT 1', (N.BTC, h))
        if r and now - r[0][0] <= 2.5 * GIO and r[0][1] > now:          # vung da het han thi khong dua vao bao cao moi
            ra.append(dict(zip(('tu', 'den', 'gia', 'q05', 'q15', 'q50', 'q85', 'q95'), r[0]), khung=h, ten=ten))
    if not ra:
        raise RuntimeError('chưa có dự báo trong 2,5 giờ gần nhất')
    return ra


def xu_huong_ngay(get):
    """Gia dong ngay (nen da dong) so voi trung binh 50 / 200 ngay; bien do 24 gio."""
    ng = N._nen(get, N.BTC, '1d', 260)
    c = [x['c'] for x in ng[:-1]]
    h = N._nen(get, N.BTC, '1h', 25)
    ra = dict(dong=c[-1], ma50=sum(c[-50:]) / 50, ma200=sum(c[-200:]) / 200 if len(c) >= 200 else None, cao=max(x['h'] for x in h), thap=min(x['l'] for x in h))
    tren, n = c[-1] > ra['ma50'], 0
    for i in range(len(c), 50, -1):
        if (c[i - 1] > sum(c[i - 50:i]) / 50) != tren:
            break
        n += 1
    return dict(ra, tren=tren, so_ngay=n)


def boi_canh(now, tep=None):
    d = _doc_json(tep or TEP_BC) or {}
    f, m = d.get('fng') or [], d.get('dom') or []
    if not f or now - f[-1][0] > 2.5 * NGAY:
        raise RuntimeError('chỉ số tâm lý cũ hoặc chưa có')
    dom = m[-1] if m and now - m[-1][0] <= NGAY else None
    return dict(fng=f[-1][1], fng_truoc=f[-2][1] if len(f) > 1 else None, dom=dom[1] if dom else None, von=dom[2] if dom else None)


def thi_truong_100(now, doc=None):
    import top_100 as T
    kq = (doc or T.doc)()
    if not kq or now - kq['luc'] > 2.5 * GIO:
        raise RuntimeError('bảng 100 coin cũ hơn 2,5 giờ')
    v = [x['gia_24h'] for x in kq['coin'] if x.get('gia_24h') is not None]
    return dict(kq['tong'], luc=kq['luc'], so=len(kq['coin']), tang=sum(x > 0 for x in v), co=len(v))


def lay(loai, get=M._get, db=None, tep_bang=None, chay_bang=None, doc_100=None, tep_bc=None):
    """-> so lieu tho cua 1 bao cao. Moi phan tu bat loi; loi hien trong bao cao."""
    kho = {}
    if chay_bang is None:
        chu = M.lam()                     # ghi luon anh chup cho trang Manh hon BTC
        bang = M.doc_bang_tin(tep_bang)
    else:
        chu, bang = chay_bang()
    bang = json.loads(json.dumps(bang), object_hook=_so_khoa)
    x = bang['x']
    now = int(x['luc'] * 1000)
    loi = [d.replace(': KHÔNG LẤY ĐƯỢC', '') for d in chu.splitlines() if 'KHÔNG LẤY ĐƯỢC' in d]

    def phan(ma, ten, ham):
        try:
            kho[ma] = ham()
        except Exception as x:      # noqa: BLE001 - thieu 1 phan van ra bao cao
            kho[ma] = None
            loi.append('%s: %s' % (ten, x))
    phan('vung', 'Vùng giá dự báo', lambda: vung_du_bao(now, db))
    phan('xh', 'Xu hướng ngày', lambda: xu_huong_ngay(get))
    if loai == 'ngay':
        phan('bc', 'Tâm lý thị trường', lambda: boi_canh(now, tep_bc))
        phan('t100', '100 coin', lambda: thi_truong_100(now, doc_100))
        phan('lich', 'Lịch sự kiện', lambda: [z for z in N.sap_toi(now) if z['con_gio'] <= 7 * 24])
    _, manh, dem = M.xep_hang(x['coin'])
    return dict(loai=loai, luc=now, gia=x['gia_btc'], btc=x['coin'][M.BTC], dem={k: list(v) for k, v in dem.items()}, so_coin=len(x['coin']) - 1,
                manh=[dict(ma=s, **x['coin'][s]) for s in manh], dt=bang['dong_tien'], coin=x['coin'], k11=gon_11(x.get('k11')), loi=loi, **kho)


def gon_11(D, n=5):
    """Bang 11 khung rut gon de luu cung bao cao: moi khung n coin vua hon BTC nhieu nhat vua tang gia."""
    return D and {k: dict(v, ds=[x for x in v['ds'] if x[1] > 0][:n]) for k, v in M.xep_11(D).items()}


# ------------------------------------------------------------------ Google AI (chi bao cao ngay)
PROMPT = ('Bạn là chuyên viên phân tích thị trường crypto, làm việc ĐỘC LẬP. Dựa trên SỐ LIỆU THÔ bên dưới hãy tự nhận định BTC và thị trường cho 24 giờ tới. '
          'Chỉ dùng số có trong số liệu và chép đúng, không tự tính số mới, viết số bằng chữ số. '
          'Dòng đầu tiên đúng 1 trong 3 mẫu: "HƯỚNG: TĂNG", "HƯỚNG: GIẢM" hoặc "HƯỚNG: LẪN LỘN". '
          'Sau đó viết tiếng Việt, văn bản thuần, 120–200 chữ, 3 đoạn mở đầu bằng tiêu đề riêng 1 dòng: "BTC", "Thị trường", "Rủi ro". Chỉ mô tả, không khuyên mua bán.\n\nSỐ LIỆU:\n')


def dong_tho(S):
    """Bang so tho cho Google AI: khong co vung du bao, nhom hay ket luan cua phan mem."""
    kh = [k for k, _, _ in M.KHUNG]
    ds = lambda c: ' / '.join('thiếu' if c[k] is None else pt(c[k]) for k in kh)
    d = ['Lúc %s giờ Việt Nam. Giá BTC %s USD.' % (gio(S['luc'], '%H:%M %d/%m/%Y'), gia(S['gia'])), 'BTC đổi 1 giờ / 4 giờ / 24 giờ / 7 ngày / 30 ngày: ' + ds(S['btc'])]
    x, b, bc = S.get('xh'), S['dt'].get('btc'), S.get('bc')
    if x:
        d.append('Cao / thấp 24 giờ: %s / %s. Giá đóng ngày gần nhất %s; trung bình 50 ngày %s%s.' % (gia(x['cao']), gia(x['thap']), gia(x['dong']), gia(x['ma50']), '; trung bình 200 ngày ' + gia(x['ma200']) if x['ma200'] else ''))
    if b:
        t = lambda v, n=2: 'thiếu' if v is None else so(v, n)
        q = lambda v: 'thiếu' if v is None else pt(v)
        o, l, tp, tk = b['oi_doi'], b['ls_cu'], b['top_cu'], b['taker']
        d.append('OI BTC đổi 1 / 4 / 24 giờ: %s / %s / %s. Tỷ lệ số tài khoản long/short: %s (24 giờ trước %s). Top trader theo vị thế: %s (24 giờ trước %s). Taker mua/bán 24 giờ: %s. Funding %s%%.' % (
            q(o[1]), q(o[4]), q(o[24]), t(b['ls']), t(l[24]), t(b['top']), t(tp[24]), t(tk[24]), t(b['funding'], 4)))
    f = S['dt'].get('etf')
    if f:
        d.append('ETF BTC giao ngay, triệu USD: ' + ', '.join('%s: %s' % (a, so(v, 1)) for a, v in f['phien']))
    if bc:
        d.append('Chỉ số sợ hãi và tham lam %s (hôm trước %s).%s' % (bc['fng'], bc['fng_truoc'], ' Tỷ trọng BTC %s%%.' % so(bc['dom'], 1) if bc['dom'] else ''))
    d.append('Các coin khối lượng lớn, cùng thứ tự 5 khung:\n' + '\n'.join('%s: %s' % (s[:-4], ds(c)) for s, c in S['coin'].items() if s != M.BTC))
    return '\n'.join(d)


def goi_ai(S, goi=None):
    goc = dong_tho(S)
    if goi is None:
        import trang_nen_truc_tiep as NT
        khoa, _ = NT._lay_key_ai()
        if not khoa:
            raise RuntimeError('Máy chủ chưa có khoá Google Gemini')
        ds = ['gemini-pro-latest'] + sorted(NT.GEMINI_MODELS, key=lambda m: 'lite' in m)
        goi = lambda p: NT._goi_gemini_nguon(khoa, p, models=ds, max_token=8192, timeout=60)
    txt, nguon = goi(PROMPT + goc)
    huong, txt = N.tach_huong(re.sub(r'[*#`]+', '', txt or ''))
    if not txt:
        raise RuntimeError('Google AI trả về trống')
    return dict(nguon=nguon, huong=huong, text=txt[:4000], ra=N.ra_gia(txt, goc, S['gia']))


# ------------------------------------------------------------------ cham bao cao da lap
def gia_luc(sym, ms, db=None, db_100=None):
    """Gia that tai 1 thoi diem: BTC dong nen 1 gio; coin khac lay tu so do 100 coin (lech toi da 40 phut). Khong co -> None."""
    if sym == N.BTC:
        r = _hoi(db or M.DB, "SELECT close FROM klines WHERE symbol=? AND interval='1h' AND open_time=?", (sym, ms // GIO * GIO - GIO))
    else:
        r = _hoi(db_100 or DB_100, 'SELECT gia FROM do WHERE sym=? AND luc BETWEEN ? AND ? ORDER BY abs(luc-?) LIMIT 1', (sym, ms - 40 * 60000, ms + 40 * 60000, ms))
    return r[0][0] if r and r[0][0] else None


def cham(S, now, db=None, db_100=None):
    """Bo sung S['cham'] cho phan da den han. Tra True neu co thay doi."""
    c, cu = S.setdefault('cham', {}), json.dumps(S.get('cham') or {})
    for v in S.get('vung') or []:
        if v['khung'] not in c and now >= v['den'] + 5 * 60000:
            g = gia_luc(N.BTC, v['den'], db)
            if g:
                c[v['khung']] = dict(gia=g, v70=v['q15'] <= g <= v['q85'], v90=v['q05'] <= g <= v['q95'])
    den = S['luc'] + NGAY
    if now >= den + 45 * 60000:
        g = gia_luc(N.BTC, den, db)
        if g and 'manh' not in c and S['manh']:
            ds = [(x['ma'], gia_luc(x['ma'], S['luc'], db, db_100), gia_luc(x['ma'], den, db, db_100)) for x in S['manh']]
            r = [(b / a - 1) * 100 for _, a, b in ds if a and b]
            btc = (g / S['gia'] - 1) * 100
            c['manh'] = dict(n=len(r), thieu=len(ds) - len(r), tb=sum(r) / len(r) if r else None, btc=btc)
        h = (S.get('ai') or {}).get('huong')
        if g and 'ai' not in c and h in ('tang', 'giam'):
            c['ai'] = dict(doi=(g / S['gia'] - 1) * 100, dung=(g > S['gia']) == (h == 'tang'))
    return json.dumps(c) != cu


def _tep(ma, muc=None):
    if not _MA.fullmatch(str(ma or '')):
        raise ValueError('Mã báo cáo không hợp lệ')
    return os.path.join(muc or THU_MUC, ma + '.json')


def _ghi(S, muc=None):
    t = _tep(S['ma'], muc)
    os.makedirs(os.path.dirname(t), exist_ok=True)
    M._ghi(t, S)


def tat_ca(muc=None):
    muc = muc or THU_MUC
    ds = [_doc_json(os.path.join(muc, t)) for t in os.listdir(muc) if _MA.fullmatch(t[:-5]) and t.endswith('.json')] if os.path.isdir(muc) else []
    return sorted((x for x in ds if x), key=lambda x: -x['luc'])


def cham_het(now=None, muc=None, db=None, db_100=None):
    now, n = now or int(time.time() * 1000), 0
    for S in tat_ca(muc):
        if now - S['luc'] < 10 * NGAY and cham(S, now, db, db_100):
            _ghi(S, muc)
            n += 1
    return n


# ------------------------------------------------------------------ danh gia cac loai bao cao
def wilson(k, n):
    """Khoang tin cay 95% cua ty le k / n (%)."""
    p, z = k / n, 1.96
    d, m = 1 + z * z / n, p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (m - r) / d * 100, (m + r) / d * 100


def _huong(ten, do, k, n, moc=50.0, them=''):
    """Xep loai 1 ty le dung huong so voi moc."""
    x = dict(ten=ten, do=do, n=n)
    if not n:
        return dict(x, kq='chưa có kết quả', muc='it', nx='Chưa có lần nào đến hạn chấm.')
    a, b = wilson(k, n)
    muc = 'it' if n < IT_MAU else 'tot' if a > moc else 'kem'
    nx = {'it': 'Dưới %d lần, chưa kết luận được.' % IT_MAU, 'tot': 'Hơn mốc %s%% một cách rõ ràng.' % so(moc, 0), 'kem': 'Chưa chứng tỏ được là hơn mốc %s%%.' % so(moc, 0)}[muc]
    return dict(x, kq='đúng %d/%d (%s%%, khoảng tin cậy %s–%s%%)' % (k, n, so(k / n * 100, 0), so(a, 0), so(b, 0)), muc=muc, nx=(nx + ' ' + them).strip())


def _vung(ten, do, ds):
    """ds = [(trung 70, trung 90)]."""
    n = len(ds)
    if not n:
        return dict(ten=ten, do=do, n=0, kq='chưa có kết quả', muc='it', nx='Chưa có lần nào đến hạn chấm.')
    a, b = (sum(x[i] for x in ds) for i in (0, 1))
    (a1, a2), (b1, b2) = wilson(a, n), wilson(b, n)
    muc = 'it' if n < IT_MAU else 'tot' if a1 <= 70 <= a2 and b1 <= 90 <= b2 else 'kem'
    return dict(ten=ten, do=do, n=n, kq='vùng 70%%: trúng %s%%; vùng 90%%: trúng %s%%' % (so(a / n * 100, 0), so(b / n * 100, 0)), muc=muc,
                nx={'it': 'Dưới %d lần, chưa kết luận được.' % IT_MAU, 'tot': 'Khớp với tỷ lệ đã ghi, dùng được để biết giá có thể đi xa tới đâu.', 'kem': 'Lệch so với tỷ lệ đã ghi.'}[muc])


def danh_gia(now=None, db=None, db_nd=None, db_4h=None, muc=None):
    """Cham lai moi loai bao cao. Cac lan du bao chong gio nhau chi tinh 1 lan."""
    now, db = now or int(time.time() * 1000), db or M.DB
    ra, tu = [], now - 60 * NGAY
    fc = {h: _hoi(db, 'SELECT hit70,hit90,up_correct,actual>price_now FROM forecasts WHERE symbol=? AND horizon=? AND actual IS NOT NULL AND created_ts>=? AND (created_ts/3600000)%?=0', (N.BTC, h, tu, b)) for h, _, b in KHUNG_DB}
    for h, ten, _ in KHUNG_DB:
        ra.append(_vung('Vùng giá dự báo BTC %s' % ten, '60 ngày gần nhất', fc[h]))
    for h, ten, _ in KHUNG_DB:
        r = fc[h]
        len_ = sum(x[3] for x in r)
        ra.append(_huong('Hướng tăng / giảm dự báo BTC %s' % ten, '60 ngày gần nhất', sum(x[2] for x in r), len(r), 50.0, 'Cùng lúc đó giá tăng %s%% số lần.' % so(len_ / len(r) * 100, 0) if r else ''))
    nk = N.nhat_ky(db=db_nd, gioi_han=0) if db_nd or os.path.isfile(N.DB) else dict(tk_24h=dict(n=0, dung=0), tk_ai_24h=dict(n=0, dung=0))
    for ten, k in (('Nhận định coin: phần mềm nghiêng tăng / giảm', 'tk_24h'), ('Nhận định coin: Google AI', 'tk_ai_24h')):
        ra.append(_huong(ten, 'sau 24 giờ, mỗi coin 1 lần/ngày', nk[k]['dung'], nk[k]['n']))
    d4 = _hoi(db_4h or DB_4H, 'SELECT p, gia, gia_mo, dong FROM doan WHERE dong IS NOT NULL')
    goc = sum((g > m) == (d > m) for _, g, m, d in d4)
    x = _huong('Đoán nến 4 giờ', 'mọi mốc 1, 2, 3 giờ', sum((p > .5) == (d > m) for p, _, m, d in d4), len(d4), round(goc / len(d4) * 100, 1) if d4 else 50.0)
    ra.append(dict(x, nx=x['nx'] + (' Mốc này là cách đơn giản: chỉ nhìn giá đang trên hay dưới giá mở nến.' if d4 else '')))
    cb = []
    for k, ts, m in _hoi(db, "SELECT key, ts, message FROM alerts_log WHERE kind='trend' AND key LIKE '%:1d:%' AND ts BETWEEN ? AND ?", (tu, now - 7 * NGAY)):
        h = 1 if re.search(r'→\s*TĂNG', m) else -1 if re.search(r'→\s*GIẢM', m) else 0
        g = [_hoi(db, "SELECT close FROM klines WHERE symbol=? AND interval='1h' AND open_time=?", (k.split(':')[1], t // GIO * GIO - GIO)) for t in (ts, ts + 7 * NGAY)] if h else []
        if h and all(g):
            cb.append((g[1][0][0] / g[0][0][0] - 1) * h > 0)
    ra.append(_huong('Cảnh báo đổi xu hướng khung ngày', 'sau 7 ngày, mọi coin', sum(cb), len(cb), 50.0, 'Nhiều coin đổi cùng lúc nên số lần độc lập ít hơn con số này.' if cb else ''))
    bc = tat_ca(muc)
    for loai, h, ten in (('gio', '1h', '1 giờ'), ('ngay', '1d', '24 giờ')):
        c = {v['den']: x['cham'][h] for x in bc if x['loai'] == loai and h in (x.get('cham') or {}) for v in x['vung'] if v['khung'] == h}      # cung 1 du bao chi tinh 1 lan
        ra.append(_vung('%s: vùng giá %s' % (TEN[loai], ten), 'từ khi bắt đầu lập', [(z['v70'], z['v90']) for z in c.values()]))
    ng = {}
    for x in reversed(bc):                       # 1 lan / ngay vi cac bao cao sat gio la cung 1 ket qua
        z = (x.get('cham') or {}).get('manh')
        if z and z['tb'] is not None:
            ng.setdefault(gio(x['luc'], '%Y%m%d'), z['tb'] > z['btc'])
    ra.append(_huong('Nhóm mạnh hơn BTC ở cả 5 khung', 'sau 24 giờ có hơn BTC không, 1 lần/ngày', sum(ng.values()), len(ng)))
    a = [x['cham']['ai']['dung'] for x in bc if x['loai'] == 'ngay' and 'ai' in (x.get('cham') or {})]
    ra.append(_huong('Báo cáo ngày: hướng Google AI', 'sau 24 giờ', sum(a), len(a)))
    return dict(luc=now, ds=ra)


NHAN_MUC = {'tot': '<span class="pill g">Dùng được</span>', 'kem': '<span class="pill">Chưa hơn mốc</span>', 'it': '<span class="pill tt">Ít mẫu</span>'}
KET = {'loc': '<span class="pill g">Dùng để lọc rủi ro</span>', 'dat': '<span class="pill g">Đạt cả hai giai đoạn</span>', 'khong': '<span class="pill">Không đạt</span>'}


def _so_quy_tac(x):
    if x['kieu'] == 'loc':
        d = ['%s: lãi %s, sụt sâu nhất %s; giữ suốt %s, sụt %s' % (z['gd'], pt(z['lai'] * 100, 0), pt(z['sut'] * 100, 0), pt(z['lai_giu'] * 100, 0), pt(z['sut_giu'] * 100, 0)) for z in x['so']]
        c = x.get('coin')
        return d + (['Thử trên %d coin khác từ 2025: %d coin sụt nhẹ hơn, nhưng chỉ %d coin có lãi' % (c['n'], c['nhe'], c['co_lai'])] if c else [])
    return ['%s: ' % z['gd'] + ('quá ít mẫu (%d)' % z['n'] if z['tb'] is None else 'trung bình %s mỗi lần, khoảng %s đến %s (%d ngày)' % (pt(z['tb'] * 100, 2), pt(z['duoi'] * 100, 2), pt(z['tren'] * 100, 2), z['n'])) for z in x['so']]


def chien_luoc(tep=None):
    """Ket qua thu cac quy tac (lavita_rut_chien_luoc.py) da viet thanh cau; None neu chua chay."""
    d = _doc_json(tep or TEP_NC)
    return d and dict(luc=d['luc'], tu=d['tu'], den=d['den'], so_coin=d['so_coin'], ds=[dict(ten=x['ten'], tu=x['tu'], ket=x['ket'], dong=_so_quy_tac(x)) for x in d['ds']])


# ------------------------------------------------------------------ dung HTML
def ket_luan(S):
    b, x, dt = S['btc'], S.get('xh'), S['dt'].get('btc')
    d = ['BTC %s USD, 24 giờ %s.' % (gia(S['gia']), pt(b['24h']) if b['24h'] is not None else 'thiếu số')]
    v = next((z for z in S.get('vung') or [] if z['khung'] == ('1d' if S['loai'] == 'ngay' else '4h')), None)
    if v:
        d.append('Vùng ước lượng 70%% đến %s: %s–%s.' % (gio(v['den']), gia(v['q15']), gia(v['q85'])))
    if x:
        d.append('Giá đóng ngày đang %s trung bình 50 ngày (%s).' % ('trên' if x['tren'] else 'dưới', gia(x['ma50'])))
    if dt and b['24h'] is not None and dt['oi_doi'][24] is not None:
        o = dt['oi_doi'][24]
        d.append('OI 24 giờ %s%s.' % (pt(o), '' if abs(o) < 1 or abs(b['24h']) < .5 else ', nghiêng về ' + B.DONG_TIEN[1 if b['24h'] > 0 else -1, 1 if o > 0 else -1]))
    n, t = S['dem']['24h']
    d.append('%d/%d coin mạnh hơn BTC trong 24 giờ.' % (n, t))
    return ' '.join(d)


def _cham_html(S):
    c, d = S.get('cham') or {}, []
    for v in S.get('vung') or []:
        z = c.get(v['khung'])
        d.append([v['ten'], gio(v['den']), 'chưa đến hạn' if not z else gia(z['gia']), '' if not z else 'trong vùng 70%' if z['v70'] else 'ngoài 70%, trong 90%' if z['v90'] else 'ngoài vùng 90%'])
    h = B.bang(('Vùng', 'Đến hạn', 'Giá thật', 'Kết quả'), d) if d else ''
    m, a = c.get('manh'), c.get('ai')
    return h + B.ul(m and m['tb'] is not None and 'Nhóm mạnh hơn BTC sau 24 giờ: trung bình %s, BTC %s (%d coin có số, thiếu %d).' % (pt(m['tb']), pt(m['btc']), m['n'], m['thieu']),
                    a and 'Google AI %s: BTC sau 24 giờ %s.' % ('đúng hướng' if a['dung'] else 'sai hướng', pt(a['doi'])))


def _dong_tien(S):
    dt, d = S['dt'], []
    b = dt.get('btc')
    v = lambda x, n=2: '–' if x is None else so(x, n)
    if b:
        q = lambda x: '–' if x is None else pt(x)
        d = [['OI đổi', q(b['oi_doi'][1]), q(b['oi_doi'][4]), q(b['oi_doi'][24])], ['Taker mua/bán', *(v(b['taker'][n]) for n in (1, 4, 24))]]
        h = B.bang(('Chỉ số', '1 giờ', '4 giờ', '24 giờ'), d) + B.bang(('Long/short', 'Nay', '4 giờ trước', '24 giờ trước'), [
            ['Đám đông (số tài khoản)', v(b['ls']), v(b['ls_cu'][4]), v(b['ls_cu'][24])], ['Top trader (vị thế)', v(b['top']), v(b['top_cu'][4]), v(b['top_cu'][24])]])
    else:
        h = B.p('Không lấy được số phái sinh BTC.')
    t, f, sl = dt.get('thanh_ly'), dt.get('etf'), dt.get('so_lenh') or {}
    return h + B.ul(b and 'Funding %s%%.' % so(b['funding'], 4), t and 'Cụm thanh lý ước lượng từ mô hình: long phía dưới %s, short phía trên %s.' % (gia(t['long']), gia(t['short'])),
                    *('Sổ lệnh %s quanh giá ±%s%%: mua %s, bán %s triệu USD.' % ({'futures': 'futures', 'spot': 'giao ngay'}[k], so(m[-1][0], 1), so(m[-1][1] / 1e6, 1), so(m[-1][2] / 1e6, 1)) for k, m in sl.items() if m),
                    f and 'ETF BTC giao ngay (triệu USD): %s.' % ', '.join('%s: %s' % (a, so(x, 1)) for a, x in f['phien']))


def _coin_manh(S):
    q = lambda x: '–' if x is None else pt(x)
    kh = [(k, t) for k, t, _ in M.KHUNG]
    h = B.bang(('Khung', 'BTC', 'Số coin mạnh hơn'), [[t, q(S['btc'][k]), '%d/%d' % tuple(S['dem'][k])] for k, t in kh])
    if S['manh']:
        h += '<h3>Mạnh hơn BTC ở cả 5 khung</h3>' + B.bang(('Coin', '4 giờ', '24 giờ', '7 ngày'), [[e(x['ma'][:-4]) + (' ⚠️' if (x['7d'] or 0) > M.SOC_7D else ''), q(x['4h']), q(x['24h']), q(x['7d'])] for x in S['manh'][:12]])
        if len(S['manh']) > 12:
            h += B.mu('Còn %d coin nữa.' % (len(S['manh']) - 12))
        if any((x['7d'] or 0) > M.SOC_7D for x in S['manh']):
            h += B.mu('⚠️ tăng trên 60% trong 7 ngày.')
    else:
        h += B.p('Không có coin nào mạnh hơn BTC ở cả 5 khung.')
    return h + B.mu('Danh sách này tả việc đã qua. Khi thử trên dữ liệu cũ, mua theo nó không cho lợi thế rõ so với BTC sau phí.')


def ve(S):
    ngay, muc = S['loai'] == 'ngay', []
    muc.append(('Kết luận', '<p><b>%s</b></p>' % e(ket_luan(S))))
    if S.get('vung'):
        muc.append(('Vùng giá BTC ước lượng', B.bang(('Khung', 'Vùng 70%', 'Vùng 90%'), [['%s, đến %s' % (v['ten'], gio(v['den'])), '%s–%s' % (gia(v['q15']), gia(v['q85'])), '%s–%s' % (gia(v['q05']), gia(v['q95']))] for v in S['vung']])
                    + B.mu('Mô hình tính, không phải mốc chắc chắn: vùng 70% nghĩa là khoảng 3 lần trong 10 giá sẽ ra ngoài.')))
    x = S.get('xh')
    if x and ngay:
        muc.append(('Xu hướng BTC', B.ul('Giá đóng ngày gần nhất %s, <b>%s</b> trung bình 50 ngày %s (%d ngày liền).' % (gia(x['dong']), 'trên' if x['tren'] else 'dưới', gia(x['ma50']), x['so_ngay']),
                                              x['ma200'] and 'Trung bình 200 ngày: %s.' % gia(x['ma200']), 'Cao / thấp 24 giờ: %s / %s.' % (gia(x['cao']), gia(x['thap'])))
                    + B.mu('Trên dữ liệu cũ, giai đoạn giá dưới trung bình 50 ngày có các cú sụt sâu hơn. Đây là bộ lọc rủi ro, không phải tín hiệu báo giá sắp giảm.')))
    muc.append(('Dòng tiền BTC', _dong_tien(S)))
    muc.append(('Coin so với BTC', _coin_manh(S)))
    if S.get('k11'):
        q = lambda v: '–' if v is None else pt(v)
        muc.append(('Mạnh hơn BTC và tự tăng giá, 11 khung', B.bang(('Khung', 'BTC', 'Dẫn đầu (tự tăng)'), [['%s<br><small>%d/%d coin</small>' % (ten, S['k11'][k]['tang'], S['k11'][k]['co']), q(S['k11'][k]['btc']),
                    ', '.join('%s %s' % (e(s[:-4]), pt(v)) for s, v, _ in S['k11'][k]['ds']) or 'không có'] for k, ten, _, _ in M.KHUNG_11])
                    + B.mu('Đếm coin vừa hơn BTC vừa có giá cao hơn chính nó lúc đầu khung. Coin mới niêm yết không có số ở khung dài.')))
    if S.get('nx'):
        muc.append(('Nhận xét rút ra', B.ul(*map(e, S['nx']))))
    if ngay:
        bc, t = S.get('bc'), S.get('t100')
        muc.append(('Toàn thị trường', B.ul(bc and 'Sợ hãi và tham lam: %s%s.' % (bc['fng'], '' if bc['fng_truoc'] is None else ', hôm trước %s' % bc['fng_truoc']), bc and bc['dom'] and 'Tỷ trọng vốn hóa của BTC: %s%%.' % so(bc['dom'], 1),
                                              t and '%d/%d coin khối lượng lớn tăng giá trong 24 giờ.' % (t['tang'], t['co']), t and t['oi_24h'] is not None and 'Tổng OI %d coin: %s, 24 giờ %s.' % (t['so'], N.usd(t['oi_usd']), pt(t['oi_24h'])),
                                              t and t['ls_giua'] is not None and 'Long/short trung vị theo số tài khoản: %s.' % so(t['ls_giua'], 2)) or B.p('Không lấy được.')))
        a = S.get('ai')
        muc.append(('Google AI đọc độc lập', (B.p('<b>Hướng: %s</b> (%s)' % ({'tang': 'tăng', 'giam': 'giảm', 'lan': 'lẫn lộn'}.get(a['huong'], 'không nêu rõ'), e(a['nguon']))) + ''.join(B.p(e(z)) for z in a['text'].split('\n') if z.strip())
                                              + B.mu('Phần mềm dò số: %d số khớp%s. Claude chưa kiểm lại.' % (a['ra']['khop'], '; số không có trong bảng gốc: ' + e(', '.join(a['ra']['khong_khop'])) if a['ra']['khong_khop'] else ''))) if a else B.p(e(S.get('ai_loi') or 'Lần này không gọi Google AI.'))))
        if S.get('lich'):
            muc.append(('Sự kiện 7 ngày tới', B.ul(*('%s: %s' % (gio(z['t']), e(z['ten'])) for z in S['lich']))))
        if S.get('qua'):
            muc.append(('Chấm các báo cáo 24 giờ qua', B.p(e(S['qua']))))
    muc.append(('Chấm báo cáo này', _cham_html(S) or B.p('Chưa có phần nào để chấm.')))
    muc.append(('Nguồn và phần thiếu', B.ul('Giá, OI, long/short: Binance. ETF: Farside, phần mềm đã lưu. Vùng giá: mô hình của phần mềm.', *(e('Không lấy được: ' + z) for z in S['loi']))))
    return ('<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>%s %s</title><style>%s</style></head><body><div class="wrap">'
            '<header><div class="brand">BTC_FORECAST</div><h1>%s: BTC và thị trường</h1><div class="time">Chốt số: %s (giờ Việt Nam)</div></header>%s<footer>%s</footer></div></body></html>') % (
        TEN[S['loai']], S['ma'], B.CSS, TEN[S['loai']], gio(S['luc'], '%H:%M %d/%m/%Y'), ''.join('<section><h2>%s</h2>%s</section>' % z for z in muc), N.MIEN_TRU)


def tom_tat_cham(ds, now):
    """1 cau ve cac bao cao gio den han trong 24 gio qua."""
    k = list({v['den']: x['cham']['1h'] for x in ds if x['loai'] == 'gio' and now - NGAY <= x['luc'] and '1h' in (x.get('cham') or {}) for v in x['vung'] if v['khung'] == '1h'}.values())
    return 'Vùng giá 1 giờ: %d lần đến hạn, %d lần trong vùng 70%%, %d lần trong vùng 90%%.' % (len(k), sum(z['v70'] for z in k), sum(z['v90'] for z in k)) if k else ''


def nhan_xet(S, muc=None):
    """Nhan xet sau moi lan lap: so voi bao cao cung loai lan truoc; bao cao ngay con cap nhat so bai hoc."""
    cu, ra = next((x for x in tat_ca(muc) if x['loai'] == S['loai'] and x['luc'] < S['luc']), None), []
    if cu:
        ra.append('So với %s: BTC %s.' % (gio(cu['luc']), pt((S['gia'] / cu['gia'] - 1) * 100)))
        h = '1h' if S['loai'] == 'gio' else '1d'
        z = (cu.get('cham') or {}).get(h)
        if z:
            ra.append('Vùng giá lần trước: giá thật %s, %s.' % (gia(z['gia']), 'nằm trong vùng 70%' if z['v70'] else 'ra ngoài vùng 70% nhưng còn trong vùng 90%' if z['v90'] else 'ra ngoài cả vùng 90%'))
        a, b = ({x['ma'][:-4] for x in y['manh']} for y in (S, cu))
        if a - b or b - a:
            ra.append('Nhóm mạnh hơn BTC cả 5 khung: %s.' % '; '.join(x for x in (a - b and 'mới vào ' + ', '.join(sorted(a - b)[:8]), b - a and 'rời đi ' + ', '.join(sorted(b - a)[:8])) if x))
    if S['loai'] == 'ngay':
        import so_bai_hoc as BH
        try:
            ra += BH.dong_bo(danh_gia(S['luc'], muc=muc)['ds'], chien_luoc(), S['luc'], tep=os.path.join(muc, 'so_bai_hoc.json') if muc else None)
        except Exception as x:      # noqa: BLE001
            S['loi'].append('Sổ bài học: %s' % x)
    return ra


# ------------------------------------------------------------------ lap + lich
def lap(loai, ai=True, buoc=lambda s: None, muc=None, drive=True, goi=None, **kw):
    """Lap 1 bao cao moi, luu JSON. kw: tham so cua lay() cho kiem thu."""
    if loai not in TEN:
        raise ValueError('Loại báo cáo không hợp lệ')
    with _KHOA:
        buoc('Đang lấy số liệu từ Binance')
        S = lay(loai, **kw)
        with ThreadPoolExecutor(1) as ex:               # Google AI chi nhan so tho, chay song song voi phan cham cua phan mem
            viec = ex.submit(goi_ai, json.loads(json.dumps(S), object_hook=_so_khoa), goi) if ai and loai == 'ngay' else None
            buoc('Đang chấm các báo cáo cũ' + (' và chờ Google AI' if viec else ''))
            cham_het(S['luc'], muc, kw.get('db'))
            S['qua'] = tom_tat_cham(tat_ca(muc), S['luc']) if loai == 'ngay' else ''
            if viec:
                try:
                    S['ai'] = viec.result()
                except Exception as x:      # noqa: BLE001 - AI loi thi phan so lieu van ra
                    S['ai_loi'] = 'Google AI lỗi: %s' % str(x)[:200]
        S['nx'] = nhan_xet(S, muc)
        S['ma'] = '%s-%s' % (loai.upper(), gio(S['luc'], '%Y%m%d-%H%M'))
        del S['coin']                                   # bang 60 coin chi dung de tinh, khong luu lai moi gio
        _ghi(S, muc)
        ra = tom_luoc(S)
        if loai == 'ngay' and drive:
            import ho_so_coin as HS
            if HS.thu_muc() and not HS.luu_tep(TEP_DRIVE, lambda: van_ban(S, muc)):
                ra['loi_drive'] = 'Chưa ghi được lên Google Drive cho NotebookLM'
        return ra


def van_ban(S, muc=None):
    """Ban .md cho NotebookLM: bao cao + bang danh gia + chien luoc."""
    d = [B.sang_md(ve(S)).replace(N.MIEN_TRU, '').strip(), 'Số liệu do phần mềm lấy và chấm tự động; Claude chưa kiểm lại bản này.', '## Loại báo cáo nào đáng tin']
    d.append('\n'.join('- %s (%s): %s. %s' % (x['ten'], x['do'], x['kq'], x['nx']) for x in danh_gia(S['luc'], muc=muc)['ds']))
    c = chien_luoc()
    if c:
        d += ['## Các quy tắc đã thử trên dữ liệu %s đến %s' % (c['tu'], c['den']), '\n'.join('- %s: %s. %s.' % (x['ten'], re.sub('<[^>]+>', '', KET[x['ket']]).lower(), '; '.join(x['dong'])) for x in c['ds'])]
    return '\n\n'.join(d) + '\n\n' + N.MIEN_TRU + '\n'


def tom_luoc(S):
    c = S.get('cham') or {}
    return dict(ma=S['ma'], loai=S['loai'], luc=S['luc'], gia=S['gia'], ket=ket_luan(S), thieu=len(S['loi']), ai_loi=S.get('ai_loi'), den=len([1 for v in S.get('vung') or [] if v['khung'] in c]),
                trung=sum(c[v['khung']]['v70'] for v in S.get('vung') or [] if v['khung'] in c))


def danh_sach(loai=None, so_ban=48, muc=None):
    return [tom_luoc(S) for S in tat_ca(muc) if not loai or S['loai'] == loai][:so_ban]


def doc(ma, muc=None):
    S = _doc_json(_tep(ma, muc))
    if not S:
        raise ValueError('Không tìm thấy báo cáo %s' % ma)
    return ve(S).encode('utf-8')


def theo_lich(now=None, muc=None, lam=None):
    """Moi gio 1 bao cao gio; lan dau tu 07:00 lap them bao cao ngay."""
    now, lam = now or int(time.time() * 1000), lam or lap
    ra = [lam('gio', muc=muc)]
    co = any(x['loai'] == 'ngay' and gio(x['luc'], '%Y%m%d') == gio(now, '%Y%m%d') and int(gio(x['luc'], '%H')) >= GIO_NGAY for x in tat_ca(muc))
    if int(gio(now, '%H')) >= GIO_NGAY and not co:
        ra.append(lam('ngay', muc=muc))
    return ra


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    a = sys.argv[1:]
    if a == ['--lich']:
        r = theo_lich()
    elif a == ['--danh_gia']:
        r = danh_gia()
    elif a and a[0] in TEN and not set(a[1:]) - {'--khong_ai'}:
        r = lap(a[0], '--khong_ai' not in a, lambda s: print(s, file=sys.stderr))
    else:
        sys.exit(__doc__)
    print(json.dumps(r, ensure_ascii=False, indent=1))
