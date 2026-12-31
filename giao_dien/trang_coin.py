# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG "DU BAO COIN" (giao_dien/khung.py, cong 8766; tach khoi LAVITA v47 20/11/2026)
Gan he thong btc_forecast v1.5 (goc du an, giu nguyen ma goc) vao giao dien:
  cai dat moi truong rieng (.venv, Python goc _python\), tu kiem tra, tai lich su, huan luyen,
  du bao, manh/yeu so voi BTC, chon coin khi BTC hoi, xu huong, kiem dinh; xem bao cao HTML.
Moi lenh chay thanh TIEN TRINH RIENG (khong chiem hang doi viec NAS cua giao dien), 1 lenh 1 luc, co nut Dung.
Nhat ky: btc_forecast\logs\giao_dien_<lenh>_<YYMMDD_HHMMSS>.log.
Telegram: token + chat_id nhap tren trang -> Windows Credential Manager (btc_forecast\lavita_bi_mat.py); lenh run.py chay qua
  btc_forecast\lavita_run.py (nap token trong tien trinh con, che token trong nhat ky). Token KHONG tra ve trinh duyet / file / Git.
Chay 24/7: btc_forecast\deploy\run_daemon_windows.bat (ngoai giao dien).
Ket qua chi la vung gia / xac suat tham khao - KHONG phai khuyen nghi dau tu.
"""
import glob, importlib.util, os, re, subprocess, sys, threading, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coin_chi_tiet as CT   # noqa: E402  chi tiet coin, nen, dien giai, canh bao tu dat

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # goc du an BTC_FORECAST
GOC_MA = GOC


def _nap_bi_mat():
    sp = importlib.util.spec_from_file_location('lavita_bi_mat', os.path.join(GOC, 'lavita_bi_mat.py'))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


BM = _nap_bi_mat()     # Windows Credential Manager (chi stdlib); test thay BM._KHO bang kho gia
LENH = {   # ma -> (ten, doi so run.py)
    'init': ('Tải lịch sử (lần đầu 15 phút – 2 giờ)', ['init']),
    'train': ('Huấn luyện mô hình', ['train']),
    'forecast': ('Dự báo + báo cáo', ['forecast']),
    'rs': ('Mạnh / yếu so với BTC', ['rs']),
    'rebound': ('BTC hồi từ đáy 24 giờ – chọn coin', ['rebound']),
    'trend': ('Xu hướng 4 khung', ['trend']),
    'coins': ('Danh sách coin', ['coins']),
    'rsstudy': ('Kiểm định mạnh / yếu', ['rsstudy']),
    'reboundstudy': ('Kiểm định chọn coin khi BTC hồi', ['reboundstudy']),
    'trendstudy': ('Kiểm định xu hướng', ['trendstudy']),
    'testtg': ('Gửi thử Telegram', ['testtg']),
}
TU_KIEM = ['selftest', 'trendselftest', 'rsselftest', 'reboundselftest', 'liqselftest']
_V = dict(proc=None, ten='', log='', bat_dau=0, ket_thuc=0, ma_thoat=None, dung=False)
_KHOA = threading.Lock()


def _py():
    return os.path.join(GOC, '.venv', 'Scripts', 'python.exe')


def _dang_chay():
    return _V['proc'] is not None and _V['ket_thuc'] == 0


def _duoi(p, n=60):
    try:
        with open(p, encoding='utf-8', errors='replace') as f:
            return f.read()[-20000:].splitlines()[-n:]
    except OSError:
        return []


def _ds_bao_cao():
    out = []
    for p in glob.glob(os.path.join(GOC, 'reports', '*.html')) + glob.glob(os.path.join(GOC, 'docs', '*.html')):
        out.append(dict(ten=os.path.relpath(p, GOC).replace('\\', '/'), ngay=time.strftime('%d/%m/%Y %H:%M', time.localtime(os.path.getmtime(p))),
                        kb=round(os.path.getsize(p) / 1024), mau=os.sep + 'docs' + os.sep in p))
    return sorted(out, key=lambda x: (x['mau'], x['ten']))


def tom_tat(q=None):
    db = os.path.join(GOC, 'data', 'btc.sqlite')
    pb = ''
    try:
        with open(os.path.join(GOC, 'btcf', '__init__.py'), encoding='utf-8') as f:
            m = re.search(r'__version__\s*=\s*["\']([^"\']+)', f.read())
            pb = m.group(1) if m else ''
    except OSError:
        pass
    return dict(phien_ban=pb, co_goi=os.path.isfile(os.path.join(GOC, 'run.py')), co_venv=os.path.isfile(_py()),
                co_env=os.path.isfile(os.path.join(GOC, '.env')), tg=BM.trang_thai(),
                db=dict(mb=round(os.path.getsize(db) / 1048576, 1), ngay=time.strftime('%d/%m/%Y %H:%M', time.localtime(os.path.getmtime(db)))) if os.path.isfile(db) else None,
                so_model=len(glob.glob(os.path.join(GOC, 'models', '*.joblib'))) + len(glob.glob(os.path.join(GOC, 'models', '*', '*.joblib'))),
                bao_cao=_ds_bao_cao(), lenh=[dict(ma=k, ten=v[0]) for k, v in LENH.items()],
                viec=dict(dang_chay=_dang_chay(), ten=_V['ten'], bat_dau=_V['bat_dau'], ket_thuc=_V['ket_thuc'], ma_thoat=_V['ma_thoat'],
                          dung=_V['dung'], log=os.path.basename(_V['log']), dong=_duoi(_V['log']) if _V['log'] else []))


KHUNG = ['1h', '4h', '8h', '1d', '1w', '1m']
TEN_KHUNG = {'1h': '1 giờ', '4h': '4 giờ', '8h': '8 giờ', '1d': '1 ngày', '1w': '1 tuần', '1m': '1 tháng'}


def _watchlist():
    """Doc watchlist trong config.yaml (khong can thu vien yaml). BTC luon dung dau."""
    ds = []
    try:
        with open(os.path.join(GOC, 'config.yaml'), encoding='utf-8') as f:
            m = re.search(r'^watchlist:\s*\[([^\]]*)\]', f.read(), re.M)
        ds = [x.strip().strip('"\'').upper() for x in (m.group(1).split(',') if m else []) if x.strip()]
    except OSError:
        pass
    ds = ds or ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT']
    return ['BTCUSDT'] + [s for s in ds if s != 'BTCUSDT']


def _mo_db():
    import sqlite3
    p = os.path.join(GOC, 'data', 'btc.sqlite')
    if not os.path.isfile(p):
        return None
    c = sqlite3.connect('file:%s?mode=ro' % p.replace('\\', '/'), uri=True, timeout=5)
    c.row_factory = sqlite3.Row
    return c


def _gia_ngay(c, syms, ngay=90):
    """Gia dong cua cuoi moi ngay (tu nen 1 gio) - cho bieu do. -> {sym: [[ms, close], ...]}"""
    out = {}
    for s in syms:
        r = c.execute("SELECT MAX(open_time) m FROM klines WHERE symbol=? AND interval='1h'", (s,)).fetchone()
        if not r or r['m'] is None:
            continue
        tu = r['m'] - ngay * 86400000
        ngay_cuoi = {}                                   # 20/11: doc nen gio theo khoa chinh roi lay nen cuoi moi ngay (truy van GROUP BY cu mat ~30 giay/coin)
        for x in c.execute("SELECT open_time t, close FROM klines WHERE symbol=? AND interval='1h' AND open_time>=? ORDER BY open_time", (s, tu)):
            ngay_cuoi[x['t'] // 86400000] = [x['t'] + 3600000, x['close']]
        out[s] = [ngay_cuoi[k] for k in sorted(ngay_cuoi)]
    return out


def _gia_gio(c, s='BTCUSDT', gio=72):
    """[[ms dong nen, high, low, close], ...] gio gan nhat."""
    ds = [[x['open_time'] + 3600000, x['high'], x['low'], x['close']] for x in c.execute(
        "SELECT open_time, high, low, close FROM klines WHERE symbol=? AND interval='1h' ORDER BY open_time DESC LIMIT ?", (s, gio))]
    return ds[::-1]


def do_trung(q=None):
    """Do trung theo thoi gian (chi doc): moi du bao da den han -> gia thuc te = cot actual (btc_forecast cham)
    hoac gia dong nen 1 gio ket thuc dung target_ts (tu cham). Gom theo ngay den han + khung.
    -> dict(co, tong={khung: n, hit70, hit90, huong}, ngay={khung: [[ms ngay, n, hit70, hit90, huong]]}, cho={khung: so du bao chua den han}, dau, cuoi)"""
    c = _mo_db()
    if not c:
        return dict(co=False)
    try:
        moi_nhat = c.execute("SELECT MAX(open_time) m FROM klines WHERE interval='1h'").fetchone()['m'] or 0
        moc = moi_nhat + 3600000                                       # gio dong cua nen moi nhat
        rows = [dict(r) for r in c.execute('SELECT symbol, created_ts, horizon, target_ts, price_now, q05, q15, q85, q95, p_up, actual FROM forecasts')]
        gia = {}
        for r in rows:
            if r['actual'] is None and r['target_ts'] <= moc:
                k = (r['symbol'], r['target_ts'])
                if k not in gia:
                    x = c.execute("SELECT close FROM klines WHERE symbol=? AND interval='1h' AND open_time=?", (r['symbol'], r['target_ts'] - 3600000)).fetchone()
                    gia[k] = x['close'] if x else None
                r['actual'] = gia[k]
    finally:
        c.close()
    if not rows:
        return dict(co=False)
    tong, ngay, cho, tc = {}, {}, {}, {}
    moc30 = moc - 30 * 86400000
    for r in rows:
        h = r['horizon']
        if r['actual'] is None:
            cho[h] = cho.get(h, 0) + 1
            continue
        a = r['actual']
        v = (int(r['q15'] <= a <= r['q85']), int(r['q05'] <= a <= r['q95']), int((a > r['price_now']) == ((r['p_up'] or 0.5) > 0.5)))
        s = tc.setdefault((r['symbol'], h), [0, 0, 0, 0, 0, 0])            # theo coin: tat ca + 30 ngay gan nhat (theo ngay den han)
        s[0] += 1; s[1] += v[0]; s[2] += v[1]
        if r['target_ts'] >= moc30:
            s[3] += 1; s[4] += v[0]; s[5] += v[1]
        for dich, khoa in ((tong, h), (ngay, (h, r['target_ts'] // 86400000))):
            s = dich.setdefault(khoa, [0, 0, 0, 0])
            s[0] += 1; s[1] += v[0]; s[2] += v[1]; s[3] += v[2]
    ra_ngay = {}
    for (h, d), s in sorted(ngay.items()):
        ra_ngay.setdefault(h, []).append([d * 86400000, s[0], s[1] / s[0], s[2] / s[0], s[3] / s[0]])
    return dict(co=True, tong={h: dict(n=s[0], hit70=s[1] / s[0], hit90=s[2] / s[0], huong=s[3] / s[0]) for h, s in tong.items()},
                ngay=ra_ngay, cho=cho, dau=min(r['created_ts'] for r in rows), cuoi=max(r['created_ts'] for r in rows),
                so_lan=len({r['created_ts'] for r in rows}), gia_den=moc, ten_khung=TEN_KHUNG, theo_coin=_theo_coin(tc))


def _theo_coin(tc):
    out = {}
    for (sym, h), s in tc.items():
        out.setdefault(sym, {})[h] = dict(n=s[0], hit70=s[1] / s[0], hit90=s[2] / s[0], n30=s[3],
                                          hit70_30=s[4] / s[3] if s[3] else None, hit90_30=s[5] / s[3] if s[3] else None)
    return out


# ---------- Suc khoe mo hinh: kiem dinh lui (btc_forecast\lavita_kiem_dinh_lui.py) + do trung thuc te ----------
MAU_XEP = {'xam': 0, 'xanh': 1, 'vang': 2, 'do': 3}


def danh_gia_thuc_te(t):
    """Do trung thuc te 30 ngay gan nhat (du bao den han) -> (mau, canh bao). Can >= 20 du bao da cham."""
    if not t or (t.get('n30') or 0) < 20:
        return 'xam', ''
    h70, h90 = t['hit70_30'], t['hit90_30']
    if h90 < 0.80 or h70 < 0.55:
        return 'do', 'Độ trúng 30 ngày tụt (70%%: %.0f%%, 90%%: %.0f%%) – đề xuất huấn luyện lại' % (h70 * 100, h90 * 100)
    if h90 < 0.85 or h70 < 0.62:
        return 'vang', 'Độ trúng 30 ngày hơi thấp (70%%: %.0f%%, 90%%: %.0f%%)' % (h70 * 100, h90 * 100)
    return 'xanh', ''


def suc_khoe(q=None):
    """Bang coin x khung: mau kiem dinh lui (reports/kiem_dinh_lui.json) gop voi do trung thuc te 30 ngay -> mau chung (lay muc xau hon)."""
    import json
    kd = None
    p = os.path.join(GOC, 'reports', 'kiem_dinh_lui.json')
    if os.path.isfile(p):
        try:
            with open(p, encoding='utf-8') as f:
                kd = json.load(f)
            kd['file_luc'] = int(os.path.getmtime(p) * 1000)
        except (OSError, ValueError):
            kd = None
    try:
        tt = do_trung().get('theo_coin', {})
    except Exception:
        tt = {}
    kq = (kd or {}).get('ket_qua', {})
    coins = [s for s in _watchlist() if s in kq or s in tt] + [s for s in kq if s not in _watchlist()]
    o, canh_bao = {}, []
    for s in coins:
        for h in KHUNG:
            k = kq.get(s, {}).get(h)
            t = tt.get(s, {}).get(h)
            if not k and not t:
                continue
            mk = k.get('mau', 'xam') if k else 'xam'
            mt, cb = danh_gia_thuc_te(t)
            mau = max(mk, mt, key=lambda m: MAU_XEP.get(m, 0))
            if cb:
                canh_bao.append('%s %s: %s' % (s[:-4] if s.endswith('USDT') else s, TEN_KHUNG[h], cb))
            o.setdefault(s, {})[h] = dict(mau=mau, mau_kd=mk, mau_tt=mt, kd=k, tt=t)
    return dict(co=bool(o), coin=coins, o=o, canh_bao=canh_bao, ten_khung=TEN_KHUNG,
                kiem_dinh=dict(tao_luc=kd.get('tao_luc'), cau_hinh=kd.get('cau_hinh', {}), ghi_chu=kd.get('ghi_chu', '')) if kd else None)


_RE_WATCH = re.compile(r'^(watchlist:\s*)\[[^\]]*\]', re.M)


def ds_coin(q=None):
    """Danh sach coin chon duoc (top 50 da tai) + dang theo doi + da co du bao."""
    import json
    try:
        with open(os.path.join(GOC, 'data', 'universe.json'), encoding='utf-8') as f:
            uni = json.load(f).get('coins', [])
    except (OSError, ValueError):
        uni = []
    co_db = set()
    c = _mo_db()
    if c:
        try:
            co_db = {r['symbol'] for r in c.execute('SELECT DISTINCT symbol FROM forecasts')}
        finally:
            c.close()
    w = _watchlist()
    return dict(theo_doi=w, coin=[dict(symbol=u['symbol'], ten=u.get('name', ''), hang=u.get('rank'), co_du_bao=u['symbol'] in co_db) for u in uni],
                co_du_bao=sorted(co_db))


def theo_doi(d):
    """Them / bo coin khoi watchlist trong btc_forecast\\config.yaml (BTC luon giu). Coin chua co du bao -> tai lich su + huan luyen + du bao rieng coin do."""
    s = re.sub(r'\s+', '', (d.get('symbol') or '').upper())
    if s and not s.endswith('USDT'):
        s += 'USDT'
    if not re.fullmatch(r'[A-Z0-9]{2,15}USDT', s):
        raise ValueError('Mã coin không hợp lệ (vd XRP hoặc XRPUSDT)')
    them = bool(d.get('them'))
    if not them and s == 'BTCUSDT':
        raise ValueError('BTC luôn được theo dõi (các coin khác cần BTC làm mốc)')
    can_viec = them and s not in set(ds_coin()['co_du_bao'])
    if can_viec:
        _can_venv()                                      # kiem truoc khi ghi config
    p = os.path.join(GOC, 'config.yaml')
    with open(p, encoding='utf-8') as f:
        t = f.read()
    w = _watchlist()
    moi = (w if s in w else w + [s]) if them else [x for x in w if x != s]
    if not _RE_WATCH.search(t):
        raise RuntimeError('config.yaml không có dòng watchlist: [...]')
    t = _RE_WATCH.sub(lambda m: m.group(1) + '[' + ', '.join(moi) + ']', t, count=1)
    with open(p + '.tmp', 'w', encoding='utf-8', newline='') as f:
        f.write(t)
    os.replace(p + '.tmp', p)
    tb = ('Đã thêm %s vào danh sách theo dõi' if them else 'Đã bỏ %s khỏi danh sách theo dõi') % s[:-4]
    if can_viec:
        py = _py()
        _bat_dau('Thêm coin %s: tải lịch sử → huấn luyện → dự báo' % s[:-4],
                 [[py, 'lavita_run.py', x, '--only', s] for x in ('init', 'train', 'forecast')])
        tb += ' – đang tải lịch sử + huấn luyện riêng coin này (vài phút, xem "Việc đang chạy")'
    return dict(thong_bao=tb, theo_doi=moi)


def du_bao(q=None):
    """Du bao moi nhat tu btc_forecast\\data\\btc.sqlite (chi doc, sqlite3 co san - khong can pandas).
    -> dict(tao_luc, watch=[...], top=[...], diem={khung: n, hit70, hit90, huong})"""
    import json, sqlite3
    p = os.path.join(GOC, 'data', 'btc.sqlite')
    if not os.path.isfile(p):
        return dict(co=False)
    c = sqlite3.connect('file:%s?mode=ro' % p.replace('\\', '/'), uri=True, timeout=5)
    try:
        c.row_factory = sqlite3.Row
        rows = [dict(r) for r in c.execute(
            'SELECT f.* FROM forecasts f JOIN (SELECT symbol, horizon, MAX(created_ts) m FROM forecasts GROUP BY symbol, horizon) x '
            'ON f.symbol = x.symbol AND f.horizon = x.horizon AND f.created_ts = x.m')]
        moc = int(time.time() * 1000) - 60 * 86400 * 1000                 # do trung 60 ngay gan nhat
        diem = {}
        for r in c.execute('SELECT horizon, COUNT(*) n, AVG(hit70) h70, AVG(hit90) h90, AVG(up_correct) h FROM forecasts '
                           'WHERE actual IS NOT NULL AND target_ts >= ? GROUP BY horizon', (moc,)):
            diem[r['horizon']] = dict(n=r['n'], hit70=r['h70'], hit90=r['h90'], huong=r['h'])
    finally:
        c.close()
    if not rows:
        return dict(co=False)
    hang = {}
    try:
        with open(os.path.join(GOC, 'data', 'universe.json'), encoding='utf-8') as f:
            hang = {x['symbol']: x for x in json.load(f).get('coins', [])}
    except (OSError, ValueError):
        pass
    kq_kd = {}                                                         # 20/11: xac suat tang chi hien khi DAT kiem dinh lui
    try:
        with open(os.path.join(GOC, 'reports', 'kiem_dinh_lui.json'), encoding='utf-8') as f:
            kq_kd = json.load(f).get('ket_qua', {})
    except (OSError, ValueError):
        kq_kd = {}
    theo = {}
    for r in rows:
        r['ky_nang'] = (r.get('model') or '').endswith('+p')          # xac suat tang co ich tren du lieu ngoai mau (theo luc huan luyen)
        r['nen'] = not (r.get('model') or '').startswith('ml')         # vung tu mo hinh nen (GARCH), chua co ML
        x = ((kq_kd.get(r['symbol']) or {}).get(r['horizon']) or {}).get('xs_tang') or {}
        r['xs_dat'] = x.get('dat') if 'dat' in x else None             # True dat / False khong dat / None chua kiem dinh
        r['hien_xs'] = r['xs_dat'] is True
        theo.setdefault(r['symbol'], {})[r['horizon']] = r
    gon = lambda r: {k: r.get(k) for k in ('q05', 'q15', 'q50', 'q85', 'q95', 'p_up', 'ky_nang', 'nen', 'price_now', 'target_ts', 'xs_dat', 'hien_xs')}
    watch = [dict(symbol=s, ten=hang.get(s, {}).get('name', s[:-4]), gia=next(iter(theo[s].values()))['price_now'],
                  khung=[dict(gon(theo[s][h]), hz=h, ten=TEN_KHUNG[h]) for h in KHUNG if h in theo[s]])
             for s in _watchlist() if s in theo]
    top = []
    for s, d in theo.items():
        gia = next(iter(d.values()))['price_now'] or 0
        nua = lambda h: ((d[h]['q85'] - d[h]['q15']) / 2 / gia * 100) if h in d and gia else None
        w = d.get('1w')
        v1 = d.get('1d')
        top.append(dict(symbol=s, ten=hang.get(s, {}).get('name', s[:-4]), hang=hang.get(s, {}).get('rank'), gia=gia,
                        bien_1d=nua('1d'), bien_1w=nua('1w'), tang_1w=(w['p_up'] if w and w['hien_xs'] else None),
                        vung_1d=({k: v1[k] for k in ('q05', 'q15', 'q85', 'q95')} if v1 else None)))
    top.sort(key=lambda x: (x['hang'] is None, x['hang'] or 0, x['symbol']))
    lich_su = {}
    c = _mo_db()
    if c:
        try:
            lich_su = _gia_ngay(c, [w['symbol'] for w in watch])
            for w in watch:
                w['gio48'] = [[p[0], p[3]] for p in _gia_gio(c, w['symbol'], 48)]
        except Exception:
            lich_su = {}
        finally:
            c.close()
    return dict(co=True, tao_luc=max(r['created_ts'] for r in rows), watch=watch, top=top, lich_su=lich_su,
                diem={h: diem[h] for h in KHUNG if h in diem}, ten_khung=TEN_KHUNG)


_HOI = dict(luc=0, kq=None)


def btc_hoi(q=None):
    """Trang thai 'BTC hoi tu day 24 gio - chon coin' (btc_forecast\\lavita_btc_hoi.py qua .venv, chi doc sqlite).
    Nho 10 phut; q['lam_moi'] = '1' -> tinh lai."""
    import json
    if _HOI['kq'] and time.time() - _HOI['luc'] < 600 and (q or {}).get('lam_moi') != '1':
        return _HOI['kq']
    if not os.path.isfile(_py()):
        return dict(co=False, ly_do='Chưa cài môi trường – bấm "Cài đặt / cập nhật thư viện".')
    if not os.path.isfile(os.path.join(GOC, 'data', 'btc.sqlite')):
        return dict(co=False, ly_do='Chưa có dữ liệu – chạy Tải lịch sử → Dự báo.')
    r = subprocess.run([_py(), 'lavita_btc_hoi.py'], cwd=GOC, capture_output=True, timeout=180, stdin=subprocess.DEVNULL,
                       env=dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1'), creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    ra = r.stdout.decode('utf-8', 'replace').strip().splitlines()
    if r.returncode != 0 or not ra:
        loi = r.stderr.decode('utf-8', 'replace').strip().splitlines()
        return dict(co=False, ly_do='Lỗi tính: ' + (loi[-1] if loi else 'mã thoát %s' % r.returncode))
    kq = dict(json.loads(ra[-1]), co=True, tinh_luc=int(time.time() * 1000))
    c = _mo_db()
    if c:
        try:
            kq['gio'] = _gia_gio(c, 'BTCUSDT', 96)
        except Exception:
            kq['gio'] = []
        finally:
            c.close()
    _HOI.update(luc=time.time(), kq=kq)
    return kq


def bao_cao(q):
    ten = (q.get('ten') or '').replace('\\', '/')
    hop_le = {b['ten'] for b in _ds_bao_cao()}
    if ten not in hop_le:
        raise ValueError('Không có báo cáo này')
    with open(os.path.join(GOC, *ten.split('/')), encoding='utf-8', errors='replace') as f:
        return dict(ten=ten, html=f.read())


def _bat_dau(ten, cac_buoc):
    """cac_buoc: [argv, ...] chay lan luot trong thu muc btc_forecast, ghi chung 1 file log."""
    with _KHOA:
        if _dang_chay():
            raise RuntimeError('Đang chạy "%s" – đợi xong hoặc bấm Dừng.' % _V['ten'])
        os.makedirs(os.path.join(GOC, 'logs'), exist_ok=True)
        ma = re.sub(r'[^a-z0-9]+', '_', cac_buoc[0][-1].lower()) if cac_buoc else 'viec'
        log = os.path.join(GOC, 'logs', 'giao_dien_%s_%s.log' % (ma, time.strftime('%y%m%d_%H%M%S')))
        _V.update(proc=False, ten=ten, log=log, bat_dau=time.time(), ket_thuc=0, ma_thoat=None, dung=False)
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1')
    co = getattr(subprocess, 'CREATE_NO_WINDOW', 0)

    def run():
        rc = 0
        with open(log, 'a', encoding='utf-8') as f:
            for argv in cac_buoc:
                if _V['dung']:
                    break
                f.write('\n$ %s\n' % ' '.join(argv)); f.flush()
                try:
                    _V['proc'] = subprocess.Popen(argv, cwd=GOC, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env, creationflags=co)
                    rc = _V['proc'].wait()
                except OSError as e:
                    f.write('LỖI: %s\n' % e); rc = -1
                if rc != 0:
                    f.write('\n== Dừng: mã thoát %s ==\n' % rc)
                    break
            f.write('\n== %s ==\n' % ('Đã dừng theo yêu cầu' if _V['dung'] else ('XONG' if rc == 0 else 'LỖI')))
        _V.update(ma_thoat=rc, ket_thuc=time.time())
    threading.Thread(target=run, daemon=True).start()
    return dict(thong_bao='Đã bắt đầu: ' + ten)


def _can_venv():
    if not os.path.isfile(_py()):
        raise RuntimeError('Chưa cài môi trường – bấm "Cài đặt / cập nhật thư viện" trước.')


def cai_dat(d):
    py = _py()
    buoc = [] if os.path.isfile(py) else [[sys.executable, '-m', 'venv', os.path.join(GOC, '.venv')]]
    buoc += [[py, '-m', 'pip', 'install', '--disable-pip-version-check', '-r', 'requirements.txt', 'matplotlib']]
    return _bat_dau('Cài đặt thư viện (môi trường riêng .venv)', buoc)


def tu_kiem(d):
    _can_venv()
    return _bat_dau('Tự kiểm tra (dữ liệu giả, không cần mạng)', [[_py(), 'run.py', x] for x in TU_KIEM])


def chay(d):
    _can_venv()
    ma = d.get('ma', '')
    if ma not in LENH:
        raise ValueError('Lệnh không hợp lệ')
    argv = [_py(), 'lavita_run.py'] + LENH[ma][1]     # qua lavita_run.py: co token Credential Manager
    only = re.sub(r'\s+', '', (d.get('chi_coin') or '').upper())
    if only:
        if not re.fullmatch(r'[A-Z0-9]{2,20}(,[A-Z0-9]{2,20}){0,49}', only):
            raise ValueError('Ô "Chỉ coin": dạng ETHUSDT,SOLUSDT')
        argv += ['--only', only]
    return _bat_dau(LENH[ma][0], [argv])


def kiem_dinh_lui(d):
    """Chay nen btc_forecast/lavita_kiem_dinh_lui.py (~1 nam, huan luyen lai moi 30 ngay; 4 coin x 4 khung mat 30-90 phut)."""
    _can_venv()
    argv = [_py(), 'lavita_kiem_dinh_lui.py']
    only = re.sub(r'\s+', '', (d.get('chi_coin') or '').upper())
    if only:
        if not re.fullmatch(r'[A-Z0-9]{2,20}(,[A-Z0-9]{2,20}){0,49}', only):
            raise ValueError('Ô "Chỉ coin": dạng ETHUSDT,SOLUSDT')
        argv += ['--coin', only]
    return _bat_dau('Kiểm định lùi ~1 năm (30–90 phút)', [argv])


def nen(q):
    """Nen 1h/4h/1d + du bao moi nhat + manh/yeu so voi BTC cua 1 coin (chi doc)."""
    return CT.nen(GOC, q or {})


_CB = {}


def _cb():
    """btc_forecast/lavita_canh_bao_rieng.py (chi thu vien chuan) - nap 1 lan, tro vao GOC hien tai."""
    if 'm' not in _CB:
        import importlib.util
        spec = importlib.util.spec_from_file_location('lavita_canh_bao_rieng', os.path.join(GOC_MA, 'lavita_canh_bao_rieng.py'))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _CB['m'] = m
    _CB['m'].GOC = GOC
    return _CB['m']


def canh_bao_ds(q=None):
    return _cb().danh_sach()


def canh_bao_luu(d):
    return _cb().luu(d)


def canh_bao_bao(d):
    return _cb().bao(d.get('id'), str(d.get('noi_dung') or '')[:300], 'trang')


def tg_luu(d):
    """Luu token + chat_id vao Credential Manager. Tra ve CHI ban che."""
    che = BM.luu(d.pop('token', None), d.get('chat_id'))
    return dict(thong_bao='Đã lưu token Telegram (%s) vào Windows Credential Manager – bấm "Gửi thử".' % che, tg=BM.trang_thai())


def tg_xoa(d):
    co = BM.xoa()
    return dict(thong_bao='Đã xóa token Telegram khỏi Credential Manager' if co else 'Chưa có token để xóa', tg=BM.trang_thai())


def tg_thu(d):
    _can_venv()
    if BM.tg_tat():
        raise RuntimeError(BM.TB_TAT)
    if not BM.trang_thai()['da_luu']:
        raise RuntimeError('Chưa lưu token Telegram – nhập token + chat_id rồi bấm Lưu.')
    return _bat_dau('Gửi thử Telegram', [[_py(), 'lavita_run.py', 'testtg']])


TEN_LICH = 'LAVITA_DU_BAO_COIN'
CHE_DO_LICH = {'gio': ('mỗi giờ (phút 05)', ['/SC', 'HOURLY', '/MO', '1', '/ST', '00:05']),
               'ngay': ('mỗi ngày 07:05', ['/SC', 'DAILY', '/ST', '07:05'])}


_LICH_NHO = {}            # trang thai lich doc duoc lan gan nhat (dung khi schtasks qua gio)


def _schtasks(*a):
    r = subprocess.run(['schtasks'] + list(a), capture_output=True, stdin=subprocess.DEVNULL, timeout=30,
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    ma = 'oem' if os.name == 'nt' else 'utf-8'
    return r.returncode, r.stdout.decode(ma, 'replace').strip(), r.stderr.decode(ma, 'replace').strip()


def lich_xem(q=None):
    """Trang thai lich Windows LAVITA_DU_BAO_COIN (chi doc) + cuoi logs\\lich.log."""
    import csv, io
    nk = dict(nhat_ky=_duoi(os.path.join(GOC, 'logs', 'lich.log'), 12), che_do_ten={k: v[0] for k, v in CHE_DO_LICH.items()})
    try:
        rc, ra, _ = _schtasks('/Query', '/TN', TEN_LICH, '/FO', 'CSV', '/V', '/NH')
    except (subprocess.TimeoutExpired, OSError):        # may qua tai: schtasks qua 30 giay -> tra lan doc gan nhat, khong bao loi 400
        return dict(_LICH_NHO or dict(co=False), chua_doc_duoc=True, **nk)
    co, tt = rc == 0 and bool(ra), {}
    if co:
        r = next(csv.reader(io.StringIO(ra.splitlines()[0])), [])
        if len(r) > 8:
            tt = dict(lan_toi=r[2], trang_thai=r[3], lan_truoc=r[5], ket_qua=r[6], lenh=r[8])
        for dong in ra.splitlines():
            if 'HOURLY' in dong.upper() or 'Hourly' in dong:
                tt['che_do'] = 'gio'
            elif 'DAILY' in dong.upper():
                tt['che_do'] = tt.get('che_do') or 'ngay'
    _LICH_NHO.clear()
    _LICH_NHO.update(co=co, **tt)
    return dict(co=co, **tt, **nk)


def lich_bat(d):
    """Tao / thay lich Windows chay btc_forecast\\lavita_cap_nhat.bat (thay doi cau hinh may - giao dien hoi xac nhan truoc)."""
    _can_venv()
    cd = d.get('che_do', 'gio')
    if cd not in CHE_DO_LICH:
        raise ValueError('Chế độ lịch không hợp lệ')
    bat = os.path.join(GOC, 'lavita_cap_nhat.bat')
    if not os.path.isfile(bat):
        raise RuntimeError('Thiếu ' + bat)
    rc, ra, loi = _schtasks('/Create', '/TN', TEN_LICH, '/TR', '"%s"' % bat, *CHE_DO_LICH[cd][1], '/F')
    if rc != 0:
        raise RuntimeError('Không tạo được lịch: ' + (loi or ra))
    return dict(thong_bao='Đã bật tự chạy %s' % CHE_DO_LICH[cd][0])


def lich_tat(d):
    rc, ra, loi = _schtasks('/Delete', '/TN', TEN_LICH, '/F')
    if rc != 0:
        raise RuntimeError('Không xóa được lịch: ' + (loi or ra))
    return dict(thong_bao='Đã tắt tự chạy')


def lich_chay_ngay(d):
    rc, ra, loi = _schtasks('/Run', '/TN', TEN_LICH)
    if rc != 0:
        raise RuntimeError('Chưa có lịch hoặc không chạy được: ' + (loi or ra))
    return dict(thong_bao='Đã chạy 1 lần (xem nhật ký lịch sau vài phút)')


def dung(d):
    if not _dang_chay():
        return dict(thong_bao='Không có việc đang chạy')
    _V['dung'] = True
    p = _V['proc']
    if p:
        p.terminate()
    return dict(thong_bao='Đã yêu cầu dừng')



SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
_LUOI = 'display:grid;grid-template-columns:repeat(auto-fit,minmax(min(380px,100%),1fr));gap:16px;align-items:start'


def _top(ten, sub, nut=''):
    return '<div class="top"><div><h1>%s</h1><div class="sub">%s</div></div><span class="sp"></span>%s</div>' % (ten, sub, nut)


# P4 (20/11/2026): trang coin chia thanh cac trang con tren menu ben - giu nguyen moi id phan tu + API /api/mr/coin.
HTML_TONG_QUAN = r'''<section class="page" id="p-coin">
 ''' + _top('Bảng giá &amp; Dự báo', 'btc_forecast <span id="cnPB"></span> · vùng giá theo xác suất BTC / ETH / SOL / BNB + top 50 · chọn coin khi BTC hồi. '
            '<b>Chỉ là số liệu tham khảo, không phải khuyến nghị đầu tư.</b>', '<button class="btn sm" id="cnLamMoi">Làm mới</button>') + r'''
 <style>#cnTQ .cn-o{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(330px,100%),1fr));gap:10px}#cnTQ .cn-o>div{border:1px solid var(--bd);border-radius:8px;padding:6px 8px}</style>
 <div class="wrap">
  <div class="card"><h2>Coin theo dõi</h2>
   <div id="cnTD" class="sm" style="margin-bottom:8px"></div>
   <div id="cnTQ" class="sm"><span class="mu">…</span></div>
   <div id="cnDGN" class="sm" style="margin-top:8px;border-top:1px solid var(--bd);padding-top:6px"></div></div>
  <div class="card"><h2>Dự báo mới nhất<span class="sp"></span><span class="sm" id="cnLiveTT" style="margin-right:10px"></span><span class="mu sm" id="cnDBLuc"></span></h2>
   <div id="cnDB" class="sm"><span class="mu">…</span></div>
   <div class="hint sm">Vùng 70% / 90%: xác suất giá cuối khung nằm trong vùng. Xác suất tăng chỉ hiện ở ô ĐẠT kiểm định lùi (trang Sức khỏe mô hình); "hướng: không đoán được" = kiểm định cho thấy đoán hướng không hơn tung đồng xu.
    ±% = nửa độ rộng vùng 70% quanh giá hiện tại. Số liệu tham khảo, không phải khuyến nghị đầu tư.</div></div>
  <div class="card"><h2>BTC hồi từ đáy 24 giờ – chọn coin<span class="sp"></span><button class="btn sm" id="cnHoiMoi">Tính lại</button></h2>
   <div id="cnHoi" class="sm"><span class="mu">…</span></div>
   <div class="hint sm">Tính trên dữ liệu đã tải (không gọi mạng) – muốn giá mới bấm "Dự báo + báo cáo" (trang Cài đặt / Chạy) trước. Tự tính lại mỗi giờ khi ứng dụng đang mở.
    Danh sách xếp theo cách chọn đã kiểm định trên lịch sử; kiểm định chỉ cho thấy chênh lệch nhỏ so với rổ mua đều. Tham khảo, không phải khuyến nghị đầu tư.</div></div>
 </div>
</section>'''

HTML_CHI_TIET_TRANG = ('<section class="page" id="p-chi-tiet">' + _top('Chi tiết coin', 'Nến, vùng dự báo theo khung, diễn giải. Tham khảo, không phải khuyến nghị đầu tư.') +
                       '<div class="wrap">' + CT.HTML_CHI_TIET + '</div></section>')

HTML_CANH_BAO_TRANG = ('<section class="page" id="p-canh-bao">' + _top('Cảnh báo', 'Cảnh báo giá / ra ngoài vùng / BTC hồi do anh tự đặt.') +
                       '<div class="wrap">' + CT.HTML_CANH_BAO.replace('8 · Cảnh báo của anh', 'Cảnh báo của anh') + '</div></section>')

HTML_Y_NGHIA_TRANG = ('<section class="page" id="p-y-nghia">' + _top('Ý nghĩa chỉ số', 'Giải thích các con số trên các trang.') +
                      '<div class="wrap">' + CT.HTML_Y_NGHIA + '</div></section>')

HTML_SUC_KHOE = r'''<section class="page" id="p-suc-khoe">
 ''' + _top('Sức khỏe mô hình', 'Độ trúng thực tế theo thời gian + kiểm định lùi từng coin × khung.') + r'''
 <div class="wrap">
  <div class="card"><h2>Độ trúng theo thời gian<span class="sp"></span><button class="btn sm" id="cnDTMoi">Làm mới</button></h2>
   <div id="cnDT" class="sm"><span class="mu">…</span></div>
   <div class="hint sm">Mỗi dự báo đến hạn được chấm bằng giá đóng cửa thật: vùng 70% đúng thì đường xanh phải quanh 70%, vùng 90% quanh 90% – thấp hơn nhiều là mô hình đang tự tin quá. Đoán hướng (tăng/giảm) quanh 50% = không hơn tung đồng xu.
    Chỉ chấm được khi có giá mới: chạy "Dự báo + báo cáo" đều đặn (mỗi giờ / mỗi ngày).</div></div>
  <div class="card"><h2>Sức khỏe mô hình<span class="sp"></span><button class="btn sm" data-cn="kiem_dinh_lui">Chạy kiểm định lùi</button><button class="btn sm" id="cnSKMoi" style="margin-left:6px">Làm mới</button></h2>
   <div id="cnSK" class="sm"><span class="mu">…</span></div>
   <div class="hint sm">Kiểm định lùi: giả lập chạy dự báo hằng ngày ~1 năm qua, mỗi lần chỉ dùng dữ liệu có trước thời điểm đó (huấn luyện lại mỗi 30 ngày), rồi chấm bằng giá thật.
    <b style="color:var(--ok)">Xanh</b> = trúng gần đúng 70% / 90% và không kém mô hình nền; <b style="color:var(--wa)">vàng</b> = lệch vừa; <b style="color:var(--er)">đỏ</b> = lệch nhiều hoặc độ trúng 30 ngày thực tế tụt → nên huấn luyện lại.
    Khung tuần / tháng có ít mẫu độc lập nên sai số lớn. Ô "Chỉ coin" ở trang Cài đặt / Chạy dùng chung. Tham khảo, không phải khuyến nghị đầu tư.</div></div>
 </div>
</section>'''

HTML_CAI_DAT = r'''<section class="page" id="p-cai-dat">
 ''' + _top('Cài đặt / Chạy', 'Môi trường, lịch tự chạy, Telegram, chạy lệnh, báo cáo.') + r'''
 <div class="wrap">
  <div style="''' + _LUOI + r'''">
   <div class="card"><h2>Trạng thái</h2><div id="cnTT" class="sm mu">…</div>
    <div class="row" style="margin-top:8px;gap:6px;flex-wrap:wrap"><button class="btn sm" data-cn="cai_dat">Cài đặt / cập nhật thư viện</button><button class="btn sm" data-cn="tu_kiem">Tự kiểm tra</button></div>
    <div style="margin-top:10px;border-top:1px solid var(--bd);padding-top:8px"><b>Tự chạy dự báo (Lịch Windows)</b> <span id="cnLich" class="mu">…</span>
     <div class="row" style="gap:6px;margin-top:6px;flex-wrap:wrap"><button class="btn sm pri" data-lich="gio">Bật mỗi giờ</button><button class="btn sm" data-lich="ngay">Bật mỗi ngày 07:05</button>
      <button class="btn sm" data-lich="chay">Chạy 1 lần ngay</button><button class="btn sm" data-lich="tat">Tắt</button></div>
     <div class="console" id="cnLichNK" style="max-height:120px;margin-top:6px;display:none"></div>
     <div class="hint sm">Mỗi lần: tải giá mới → chấm dự báo đến hạn → dự báo lại → cảnh báo; 07 giờ gửi báo cáo ngày (Telegram nếu đã lưu token); Chủ nhật 03 giờ huấn luyện lại. Chạy khi máy bật và anh đăng nhập Windows.</div></div>
    <div style="margin-top:10px;border-top:1px solid var(--bd);padding-top:8px"><b>Telegram</b> <span id="cnTG" class="mu">…</span>
     <form id="cnTGF" autocomplete="off" onsubmit="return false" class="row" style="gap:6px;margin-top:6px;flex-wrap:wrap;align-items:center">
      <input id="cnTGTok" type="password" autocomplete="new-password" placeholder="Bot token (123456789:AAE…)" style="flex:2;min-width:180px">
      <input id="cnTGChat" autocomplete="off" placeholder="chat_id (vd 123456789)" style="flex:1;min-width:120px">
      <button class="btn sm pri" id="cnTGLuu" type="button">Lưu</button><button class="btn sm" id="cnTGThu" type="button">Gửi thử</button><button class="btn sm" id="cnTGXoa" type="button">Xóa</button></form>
     <div class="hint sm">Token cất trong <b>Windows Credential Manager</b> của máy này (không ghi file, không hiện lại – chỉ thấy dạng che <code>1234…abcd</code>); lịch mỗi giờ tự dùng để gửi báo cáo 07:00 và các cảnh báo.
      Lấy token: Telegram → <b>@BotFather</b> → <code>/newbot</code> → chép token. Lấy chat_id: nhắn 1 tin bất kỳ cho bot, mở <code>https://api.telegram.org/bot&lt;TOKEN&gt;/getUpdates</code> trên trình duyệt, tìm <code>"chat":{"id":…</code> (nhóm: số âm -100…).
      Lộ token → @BotFather <code>/revoke</code> rồi lưu token mới.</div></div>
    <div class="hint sm">Thư viện cài vào môi trường riêng <code>.venv</code> (tải từ PyPI, vài trăm MB), không đụng phần mềm LAVITA.
     Chạy 24/7: <code>deploy\run_daemon_windows.bat</code> (cách cũ, đọc <code>.env</code>; lịch Windows ở trên dùng Credential Manager).</div></div>
   <div>
    <div class="card"><h2>Chạy</h2>
     <div class="row" style="gap:6px;flex-wrap:wrap" id="cnLenh"></div>
     <div class="row" style="gap:6px;margin-top:8px;align-items:center"><span class="sm">Chỉ coin:</span><input id="cnOnly" placeholder="trống = tất cả · vd ETHUSDT,SOLUSDT" style="flex:1;min-width:0"></div>
     <div class="hint sm">Thứ tự lần đầu: Tải lịch sử → Huấn luyện → Dự báo. Mỗi lần chỉ chạy 1 lệnh; chạy riêng, không chặn việc khác.</div></div>
    <div class="card"><h2>Báo cáo</h2><div id="cnBC" class="sm">…</div></div>
   </div>
  </div>
  <div class="card"><h2><span id="cnVTen">Việc đang chạy</span><span class="sp"></span><span id="cnVPill"></span><button class="btn sm" id="cnDung" style="margin-left:8px">Dừng</button></h2>
   <div class="console" id="cnLog" style="max-height:320px"><span class="t">Nhật ký sẽ hiện ở đây.</span></div></div>
 </div>
</section>'''

HTML = '\n'.join([HTML_TONG_QUAN, HTML_CHI_TIET_TRANG, HTML_CANH_BAO_TRANG, HTML_SUC_KHOE, HTML_CAI_DAT, HTML_Y_NGHIA_TRANG])

JS = r'''
const CNM='coin';let cnT=null;
const cnMo=()=>true;   // P4: moi trang con deu cua ung dung coin -> gia truc tiep / canh bao / tai lai chay nen o moi trang
async function cnTai(){try{const d=await api('/api/mr/'+CNM+'?lenh=tom_tat');
 $('#cnPB').textContent=d.phien_ban?'v'+d.phien_ban:'';
 $('#cnTT').innerHTML=!d.co_goi?'<b style="color:var(--er)">Thiếu mã btc_forecast (run.py)</b>':
  `Môi trường: ${d.co_venv?'<b style="color:var(--ok)">đã cài</b>':'<b style="color:var(--wa)">chưa cài</b>'} · Telegram: ${d.tg&&d.tg.da_luu?'<b style="color:var(--ok)">đã lưu</b>':(d.co_env?'có .env (cũ)':'<span class="mu">chưa – báo cáo chỉ in ở đây</span>')}<br>
  Dữ liệu: ${d.db?d.db.mb+' MB, cập nhật '+esc(d.db.ngay):'<span class="mu">chưa tải</span>'} · mô hình: ${d.so_model}`;
 if(!$('#cnLenh').children.length)$('#cnLenh').innerHTML=d.lenh.map(x=>`<button class="btn sm${x.ma=='forecast'||x.ma=='rebound'?' pri':''}" data-cn="chay" data-ma="${x.ma}">${esc(x.ten)}</button>`).join('');
 $('#cnBC').innerHTML=d.bao_cao.length?'<table><tbody>'+d.bao_cao.map(b=>`<tr><td><a href="#" data-bc="${esc(b.ten)}">${esc(b.ten.split('/').pop())}</a>${b.mau?' <span class="pill">mẫu</span>':''}</td><td class="nowrap mu">${esc(b.ngay)}</td><td class="nowrap mu">${b.kb} KB</td></tr>`).join('')+'</tbody></table>':'<span class="mu">Chưa có báo cáo.</span>';
 const v=d.viec;if(v.ten){$('#cnVTen').textContent=v.ten;$('#cnVPill').innerHTML=v.dang_chay?'<span class="pill in">đang chạy</span>':(v.dung?'<span class="pill">đã dừng</span>':(v.ma_thoat===0?'<span class="pill ok">xong</span>':'<span class="pill er">lỗi</span>'));
  $('#cnLog').textContent=v.dong.join('\n');$('#cnLog').scrollTop=1e9}
 $('#cnDung').disabled=!v.dang_chay;cnVeTG(d.tg,d.co_env);
 const sv=$('#sideViec');if(sv)sv.innerHTML=v.dang_chay?'<span class="dot pulse"></span><span class="txt">Đang chạy: '+esc(v.ten)+'</span>':'';
 if(v.dang_chay&&!cnT)cnT=setInterval(()=>{if(!cnMo()){clearInterval(cnT);cnT=null;return}cnTai()},2000);
 if(!v.dang_chay&&cnT){clearInterval(cnT);cnT=null;cnDuBao();cnDoTrung();cnSK()}
}catch(e){toast(e.message,1)}}
document.addEventListener('click',async e=>{
 const bc=e.target.closest('[data-bc]');if(bc){e.preventDefault();try{const r=await api('/api/mr/'+CNM+'?lenh=bao_cao&ten='+encodeURIComponent(bc.dataset.bc));
  const u=URL.createObjectURL(new Blob([r.html],{type:'text/html'}));window.open(u,'_blank')}catch(x){toast(x.message,1)}return}
 const b=e.target.closest('[data-cn]');if(!b)return;
 try{await api('/api/mr/'+CNM,{lenh:b.dataset.cn,ma:b.dataset.ma||'',chi_coin:$('#cnOnly').value}).then(r=>toast(r.thong_bao||'Đã gửi'));cnTai()}catch(x){toast(x.message,1)}});
function cnVeTG(t,env){t=t||{};$('#cnTG').innerHTML=(t.tat?'<b style="color:var(--er)">ĐANG TẮT GỬI</b> · ':'')+(t.da_luu?`<b style="color:var(--ok)">đã lưu</b> · token <code>${esc(t.che)}</code> · chat_id <code>${esc(t.chat_id)}</code>`:
 '<span style="color:var(--wa)">chưa lưu</span>'+(env?' · đang dùng file .env cũ (nên lưu vào đây rồi xóa .env)':'')+(t.loi?' · '+esc(t.loi):''))}
$('#cnTGLuu').onclick=async()=>{const tk=$('#cnTGTok').value.trim(),ch=$('#cnTGChat').value.trim();if(!tk||!ch){toast('Nhập token và chat_id',1);return}
 try{const r=await api('/api/mr/'+CNM,{lenh:'tg_luu',token:tk,chat_id:ch});$('#cnTGTok').value='';toast(r.thong_bao);cnVeTG(r.tg)}catch(x){toast(x.message,1)}};
$('#cnTGXoa').onclick=async()=>{if(!confirm('Xóa token Telegram khỏi Credential Manager? Lịch sẽ không gửi Telegram nữa.'))return;
 try{const r=await api('/api/mr/'+CNM,{lenh:'tg_xoa'});toast(r.thong_bao);cnVeTG(r.tg)}catch(x){toast(x.message,1)}};
$('#cnTGThu').onclick=async()=>{try{const r=await api('/api/mr/'+CNM,{lenh:'tg_thu'});toast(r.thong_bao);cnTai()}catch(x){toast(x.message,1)}};
$('#cnDung').onclick=async()=>{try{const r=await api('/api/mr/'+CNM,{lenh:'dung'});toast(r.thong_bao);cnTai()}catch(x){toast(x.message,1)}};
$('#cnLamMoi').onclick=()=>{cnTai();cnDuBao()};
const cnG=x=>x==null?'–':(Math.abs(x)>=1000?x.toLocaleString('vi-VN',{maximumFractionDigits:0}):Math.abs(x)>=1?x.toLocaleString('vi-VN',{minimumFractionDigits:2,maximumFractionDigits:2}):x.toLocaleString('vi-VN',{maximumSignificantDigits:4}));
const cnP=(x,d)=>x==null?'–':(x*(d?1:100)).toLocaleString('vi-VN',{maximumFractionDigits:1})+'%';
const cnTang=k=>k.hien_xs?`<span style="color:${k.p_up>=.55?'var(--ok)':k.p_up<=.45?'var(--er)':'inherit'}">tăng ${cnP(k.p_up)}</span>`:
 `<span class="mu" title="${k.xs_dat===false?'Kiểm định lùi: đoán hướng không hơn tung đồng xu – không dùng':'Chưa kiểm định lùi cho coin / khung này'}">hướng: ${k.xs_dat===false?'không đoán được':'chưa kiểm định'}</span>`;
async function cnDuBao(){try{const d=await api('/api/mr/'+CNM+'?lenh=du_bao');
 if(!d.co){$('#cnDB').innerHTML='<span class="mu">Chưa có dự báo – chạy Tải lịch sử → Huấn luyện → Dự báo.</span>';$('#cnDBLuc').textContent='';return}
 $('#cnDBLuc').textContent='lập lúc '+new Date(d.tao_luc).toLocaleString('vi-VN');
 const kh=Object.keys(d.ten_khung);cnDL=d;
 let h='<div id="cnQuatO" style="margin-bottom:10px">'+cnQuat()+'</div><div id="cnLiveO" style="margin-bottom:10px">'+cnBangLive()+'</div><div class="mu" style="margin:4px 0">Bảng dự báo (lần chạy gần nhất):</div><div style="overflow:auto"><table><thead><tr><th>Coin</th><th>Giá</th>'+kh.map(k=>`<th>${esc(d.ten_khung[k])}</th>`).join('')+'</tr></thead><tbody>'+
  d.watch.map(w=>{const m=Object.fromEntries(w.khung.map(k=>[k.hz,k]));return `<tr><td class="nowrap"><b>${esc(w.symbol.replace(/USDT$/,''))}</b></td><td class="nowrap">${cnG(w.gia)}</td>`+
   kh.map(z=>{const k=m[z];return k?`<td class="nowrap">${cnG(k.q15)} – ${cnG(k.q85)} <span class="mu">70%</span><br>${cnG(k.q05)} – ${cnG(k.q95)} <span class="mu">90%</span><br>${cnTang(k)}${k.nen?' <span class="pill">nền</span>':''}</td>`:'<td class="mu">chưa đủ lịch sử</td>'}).join('')+'</tr>'}).join('')+'</tbody></table></div>';
 const dz=Object.entries(d.diem);
 h+=dz.length?'<div style="margin-top:6px">🎯 Độ trúng 60 ngày (vùng 70% / 90% / đoán hướng): '+dz.map(([k,s])=>`${esc(d.ten_khung[k])} ${cnP(s.hit70)}/${cnP(s.hit90)}/${cnP(s.huong)} <span class="mu">(${s.n})</span>`).join(' · ')+'</div>':
  '<div class="mu" style="margin-top:6px">🎯 Chưa chấm được độ trúng (dự báo chưa đến hạn). Chạy Dự báo hằng ngày để có số liệu.</div>';
 h+=`<details style="margin-top:8px"><summary style="cursor:pointer"><b>Top ${d.top.length} coin</b> – biên độ dự kiến &amp; xác suất tăng 1 tuần</summary>`+cnThanh(d.top)+`<div style="overflow:auto;max-height:420px;margin-top:8px"><table><thead><tr><th>#</th><th>Coin</th><th>Giá</th><th>±1 ngày</th><th>±1 tuần</th><th>↑1 tuần</th></tr></thead><tbody>`+
  d.top.map(t=>`<tr><td class="mu">${t.hang||''}</td><td class="nowrap"><b>${esc(t.symbol.replace(/USDT$/,''))}</b> <span class="mu">${esc(t.ten||'')}</span></td><td class="nowrap">${cnG(t.gia)}</td><td>${t.bien_1d==null?'–':'±'+cnP(t.bien_1d,1)}</td><td>${t.bien_1w==null?'–':'±'+cnP(t.bien_1w,1)}</td><td>${t.tang_1w==null?'<span class="mu">–</span>':cnP(t.tang_1w)}</td></tr>`).join('')+'</tbody></table></div></details>';
 $('#cnDB').innerHTML=h;cnTrangThaiLive();cnKetNoi();cnVeTQ();cnCTSelVe();cnCTTai();cnDienGiaiVe()}catch(e){$('#cnDB').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}}
// ---------- bieu do SVG (khong thu vien ngoai) ----------
const cnTl=(a,b,c,d)=>x=>c+(x-a)/((b-a)||1)*(d-c);
const cnNg=ms=>{const t=new Date(ms);return ('0'+t.getDate()).slice(-2)+'/'+('0'+(t.getMonth()+1)).slice(-2)};
const cnGio=ms=>{const t=new Date(ms);return ('0'+t.getHours()).slice(-2)+'h '+cnNg(ms)};
function cnTrucY(y,lo,hi,W,L,R){let s='';for(let i=0;i<=4;i++){const v=lo+(hi-lo)*i/4,yy=y(v);s+=`<line x1="${L}" x2="${W-R}" y1="${yy}" y2="${yy}" stroke="var(--bd)"/><text x="${L-4}" y="${yy+4}" text-anchor="end" font-size="10" fill="var(--mu)">${cnG(v)}</text>`}return s}
let cnCoin=null,cnDL=null,cnKhoang='48g';
// ---------- gia truc tiep (WebSocket du lieu thi truong cong khai Binance, chi doc gia) ----------
let cnNhanArr=0,cnWs=null,cnWsOK=false,cnLive={},cnLS={},cnPhut=[],cnVe=null,cnHoiDL=null,cnDaBao={};
function cnMuon(){const d=cnDL;return new Set([...(d?[...d.watch.map(w=>w.symbol),...d.top.map(t=>t.symbol)]:['BTCUSDT']),...cnCBCoins(),...(cnCT.sym?[cnCT.sym]:[])])}
function cnKetNoi(){if(cnWs&&cnWs.readyState<2)return;
 try{cnWs=new WebSocket('wss://data-stream.binance.vision/stream?streams=!miniTicker@arr/btcusdt@kline_1m')}catch(e){cnTrangThaiLive();return}
 cnWs.onopen=()=>{cnWsOK=true;cnTrangThaiLive()};
 cnWs.onclose=()=>{cnWsOK=false;cnTrangThaiLive();if(cnMo())setTimeout(cnKetNoi,10000)};
 cnWs.onerror=()=>{cnWsOK=false;cnTrangThaiLive()};
 cnWs.onmessage=ev=>{if(nhe()&&ev.data.lastIndexOf('!miniTicker@arr',40)>=0){const t=Date.now();if(document.hidden||t-cnNhanArr<3000)return;cnNhanArr=t}
 let m;try{m=JSON.parse(ev.data)}catch(e){return}
  if(m.stream=='!miniTicker@arr'){const muon=cnMuon();for(const x of m.data){if(!muon.has(x.s))continue;const c=+x.c;cnLive[x.s]={c,o:+x.o,t:x.E};
    const a=cnLS[x.s]||(cnLS[x.s]=[]);if(!a.length||x.E-a[a.length-1][0]>=5000)a.push([x.E,c]);else a[a.length-1][1]=c;if(a.length>5000)a.shift()}}
  else if(m.data&&m.data.k){const k=m.data.k,p=[k.t+60000,+k.h,+k.l,+k.c];if(cnPhut.length&&cnPhut[cnPhut.length-1][0]==p[0])cnPhut[cnPhut.length-1]=p;else cnPhut.push(p);if(cnPhut.length>600)cnPhut.shift();
   cnLive.BTCUSDT=Object.assign(cnLive.BTCUSDT||{},{c:+k.c,t:m.data.E})}
  if(!cnVe)cnVe=setTimeout(cnVeLai,nhe()?4000:1500)}}
function cnTrangThaiLive(){const e=$('#cnLiveTT');if(e)e.innerHTML=cnWsOK?'<span style="color:var(--ok)">● trực tiếp</span>':'<span class="mu">○ chưa kết nối giá trực tiếp</span>'}
function cnVeLai(){cnVe=null;if(nhe()&&document.hidden)return;if(!cnMo()){if(cnWs){cnWs.onclose=null;cnWs.close();cnWs=null;cnWsOK=false}return}
 const q=$('#cnQuatO');if(q)q.innerHTML=cnQuat();const l=$('#cnLiveO');if(l)l.innerHTML=cnBangLive();
 if(cnHoiDL){const v=$('#cnHoiVe');if(v)v.innerHTML=cnVeHoi(cnHoiDL);cnCanhBaoHoi()}cnTrangThaiLive();cnVeTQ();cnCTBangVe();
 if(Date.now()-cnDGLuc>300000||(!cnDGLive&&Object.keys(cnLive).length)){cnDGLive=1;cnDienGiaiVe()}}
let cnDGLive=0;
// che do nhe: tat man hinh / chuyen ung dung -> ngat gia truc tiep; mo lai -> noi lai va ve ngay
document.addEventListener('visibilitychange',()=>{if(!nhe())return;if(document.hidden){if(cnWs){cnWs.onclose=null;cnWs.close();cnWs=null;cnWsOK=false}}else{cnKetNoi();cnVeLai()}});
function cnViTri(c,v){if(!v||c==null)return null;return c<v.q05?-2:c<v.q15?-1:c>v.q95?2:c>v.q85?1:0}
const cnTenViTri={'-2':'dưới vùng 90%','-1':'dưới vùng 70%','0':'trong vùng 70%','1':'trên vùng 70%','2':'trên vùng 90%'};
function cnBangLive(){const d=cnDL;if(!d)return '';if(!Object.keys(cnLive).length)return '<div class="mu">Chưa nhận được giá trực tiếp.</div>';
 const pc=(c,o)=>o?((c/o-1)*100):null,mau=v=>v==null?'var(--mu)':v>0?'var(--ok)':v<0?'var(--er)':'inherit';
 let h='<table><thead><tr><th>Coin</th><th>Giá trực tiếp</th><th>24 giờ</th><th>So với vùng dự báo 1 ngày</th></tr></thead><tbody>'+d.watch.map(w=>{const L=cnLive[w.symbol],t=d.top.find(x=>x.symbol==w.symbol),v=t&&t.vung_1d;if(!L)return '';const p=pc(L.c,L.o),vt=cnViTri(L.c,v);
  return `<tr><td><b>${esc(w.symbol.replace(/USDT$/,''))}</b></td><td class="nowrap"><b>${cnG(L.c)}</b></td><td style="color:${mau(p)}">${p==null?'–':(p>0?'+':'')+p.toFixed(2).replace('.',',')+'%'}</td><td style="color:${vt==null?'inherit':vt==0?'var(--ok)':Math.abs(vt)==1?'var(--wa)':'var(--er)'}">${vt==null?'–':cnTenViTri[vt]}${v?' <span class="mu">('+cnG(v.q15)+' – '+cnG(v.q85)+')</span>':''}</td></tr>`}).join('')+'</tbody></table>';
 h+='<div style="display:flex;flex-wrap:wrap;gap:4px;margin-top:8px">'+d.top.map(t=>{const L=cnLive[t.symbol];if(!L)return '';const p=pc(L.c,L.o),vt=cnViTri(L.c,t.vung_1d);
  const vien=vt==null||vt==0?'var(--bd)':vt>0?'var(--ok)':'var(--er)';
  return `<span title="${esc(t.ten||'')}${vt==null?'':' – '+cnTenViTri[vt]+' (1 ngày)'}" style="border:${Math.abs(vt||0)==2?2:1}px solid ${vien};border-radius:6px;padding:2px 6px;white-space:nowrap"><b>${esc(t.symbol.replace(/USDT$/,''))}</b> ${cnG(L.c)} <span style="color:${mau(p)}">${p==null?'':(p>0?'+':'')+p.toFixed(1).replace('.',',')+'%'}</span></span>`}).join('')+'</div>';
 return h+'<div class="mu" style="margin-top:4px">Viền xanh / đỏ: giá đang trên / dưới vùng 70% của dự báo 1 ngày (viền đậm: ra ngoài vùng 90%). % = thay đổi 24 giờ.</div>'}
function cnQuatSvg(w,gio,W,H){const d=cnDL,t0=d.tao_luc,g=w.gia,sym=w.symbol;
 const hs=gio?(w.gio48||[]):((d.lich_su||{})[sym]||[]),k=w.khung.filter(z=>!gio||z.hz=='1h'||z.hz=='1d').sort((a,b)=>a.target_ts-b.target_ts);
 const lv=(cnLS[sym]||[]).filter(p=>p[0]>t0);
 const L=62,R=70,T=12,B=26;
 const xs=[...hs.map(p=>p[0]),t0,...k.map(x=>x.target_ts),...lv.map(p=>p[0])],ys=[...hs.map(p=>p[1]),g,...k.flatMap(x=>[x.q05,x.q95]),...lv.map(p=>p[1])];
 let lo=Math.min(...ys),hi=Math.max(...ys);const pad=(hi-lo)*.06||g*.02;lo-=pad;hi+=pad;
 const x=cnTl(Math.min(...xs),Math.max(...xs),L,W-R),y=cnTl(lo,hi,H-B,T);
 const tren=(a)=>[[t0,g],...k.map(z=>[z.target_ts,z[a]])].map(p=>x(p[0]).toFixed(1)+','+y(p[1]).toFixed(1));
 const vung=(a,b)=>tren(a).concat(tren(b).reverse()).join(' ');
 let s=`<svg viewBox="0 0 ${W} ${H}" style="width:100%;max-width:${W}px;height:auto;display:block">`+cnTrucY(y,lo,hi,W,L,R);
 const x0=Math.min(...xs),x1=Math.max(...xs),buoc=gio?12*3600000:15*86400000;for(let t=x0;t<=x1;t+=buoc){const xx=x(t);s+=`<text x="${xx}" y="${H-8}" text-anchor="middle" font-size="10" fill="var(--mu)">${gio?cnGio(t):cnNg(t)}</text>`}
 s+=`<polygon points="${vung('q95','q05')}" fill="var(--in)" opacity=".14"/><polygon points="${vung('q85','q15')}" fill="var(--in)" opacity=".28"/>`;
 s+=`<polyline points="${tren('q50').join(' ')}" fill="none" stroke="var(--in)" stroke-dasharray="4 3" stroke-width="1.5"/>`;
 if(hs.length)s+=`<polyline points="${hs.map(p=>x(p[0]).toFixed(1)+','+y(p[1]).toFixed(1)).join(' ')} ${x(t0).toFixed(1)},${y(g).toFixed(1)}" fill="none" stroke="var(--fg)" stroke-width="1.6"/>`;
 s+=`<line x1="${x(t0)}" x2="${x(t0)}" y1="${T}" y2="${H-B}" stroke="var(--mu)" stroke-dasharray="2 3"/><text x="${x(t0)+3}" y="${T+10}" font-size="10" fill="var(--mu)">lúc dự báo</text>`;
 s+=`<circle cx="${x(t0)}" cy="${y(g)}" r="3.5" fill="var(--fg)"/>`;
 k.forEach(z=>{const xx=x(z.target_ts);s+=`<line x1="${xx}" x2="${xx}" y1="${y(z.q95)}" y2="${y(z.q05)}" stroke="var(--in)" opacity=".5"/>`});
 const c=k[k.length-1];if(c)s+=`<text x="${x(c.target_ts)+4}" y="${y(c.q95)+4}" font-size="10" fill="var(--in)">${cnG(c.q95)}</text><text x="${x(c.target_ts)+4}" y="${y(c.q05)+4}" font-size="10" fill="var(--in)">${cnG(c.q05)}</text><text x="${x(c.target_ts)+4}" y="${y(c.q50)+4}" font-size="10" fill="var(--in)">${cnG(c.q50)}</text>`;
 if(lv.length){s+=`<polyline points="${x(t0).toFixed(1)},${y(g).toFixed(1)} ${lv.map(p=>x(p[0]).toFixed(1)+','+y(p[1]).toFixed(1)).join(' ')}" fill="none" stroke="var(--wa)" stroke-width="2"/>`;
  const e=lv[lv.length-1];s+=`<circle cx="${x(e[0])}" cy="${y(e[1])}" r="4.5" fill="var(--wa)"><animate attributeName="r" values="3;6;3" dur="1.5s" repeatCount="indefinite"/></circle><text x="${x(e[0])+6}" y="${y(e[1])-6}" font-size="11" font-weight="bold" fill="var(--wa)">${cnG(e[1])}</text>`}
 return s+'</svg>'}
function cnQuat(){const d=cnDL;if(!d||!d.watch.length)return '';cnCoin=cnCoin&&d.watch.some(w=>w.symbol==cnCoin)?cnCoin:d.watch[0].symbol;
 const w=d.watch.find(x=>x.symbol==cnCoin),gio=cnKhoang=='48g',Lc=cnLive[cnCoin],k=w.khung.filter(z=>!gio||z.hz=='1h'||z.hz=='1d').sort((a,b)=>a.target_ts-b.target_ts),c=k[k.length-1];
 const s=cnQuatSvg(w,gio,720,270);
 const nut=d.watch.map(v=>`<button class="btn sm${v.symbol==cnCoin?' pri':''}" data-coin="${esc(v.symbol)}">${esc(v.symbol.replace(/USDT$/,''))}</button>`).join(' ');
 const kh=`<button class="btn sm${gio?' pri':''}" data-khoang="48g">48 giờ</button><button class="btn sm${gio?'':' pri'}" data-khoang="90n">90 ngày</button>`;
 const t1d=d.top.find(x=>x.symbol==cnCoin),vt=Lc?cnViTri(Lc.c,t1d&&t1d.vung_1d):null;
 const tt=Lc?`<div style="margin-top:2px">Giá trực tiếp <b style="color:var(--wa)">${cnG(Lc.c)}</b>${vt==null?'':' – <b>'+cnTenViTri[vt]+'</b> của dự báo 1 ngày'} <span class="mu">(${new Date(Lc.t).toLocaleTimeString('vi-VN')})</span></div>`:'';
 return `<div class="row" style="gap:4px;margin-bottom:4px;flex-wrap:wrap">${nut}<span style="width:12px"></span>${kh}<span class="mu" style="margin-left:8px">${gio?'giá theo giờ 48 giờ qua → vùng 1 giờ, 1 ngày':'giá ngày 90 ngày qua → vùng đến '+(c?esc(c.ten):'')} · đậm = 70%, nhạt = 90%, nét đứt = trung vị, <span style="color:var(--wa)">cam = giá trực tiếp</span></span></div>`+s+tt}
function cnThanh(top){const ds=top.filter(t=>t.bien_1w!=null).sort((a,b)=>b.bien_1w-a.bien_1w);if(!ds.length)return '';
 const W=720,h=15,L=70,R=60,H=ds.length*h+18,mx=Math.max(...ds.map(t=>t.bien_1w)),x=cnTl(0,mx,L,W-R);
 let s=`<svg viewBox="0 0 ${W} ${H}" style="width:100%;max-width:${W}px;height:auto;display:block">`;
 ds.forEach((t,i)=>{const yy=i*h+4,mau=t.tang_1w==null?'var(--mu)':t.tang_1w>=.55?'var(--ok)':t.tang_1w<=.45?'var(--er)':'var(--in)';
  s+=`<text x="${L-6}" y="${yy+10}" text-anchor="end" font-size="10" fill="var(--fg)">${esc(t.symbol.replace(/USDT$/,''))}</text><rect x="${L}" y="${yy+1}" width="${Math.max(1,x(t.bien_1w)-L).toFixed(1)}" height="${h-4}" fill="${mau}" opacity=".75"/><text x="${x(t.bien_1w)+4}" y="${yy+10}" font-size="10" fill="var(--mu)">±${cnP(t.bien_1w,1)}${t.tang_1w==null?'':' · ↑'+cnP(t.tang_1w)}</text>`});
 s+=`<text x="${L}" y="${H-2}" font-size="10" fill="var(--mu)">Biên độ dự kiến 1 tuần (±% vùng 70%) – màu chỉ khi xác suất tăng đạt kiểm định lùi (xanh lá ≥ 55%, đỏ ≤ 45%); xám: chưa đạt → chỉ xem biên độ</text></svg>`;return s}
function cnCanhBaoHoi(){const d=cnHoiDL,e=$('#cnHoiCB'),L=cnLive.BTCUSDT;if(!d||!e||!L)return;const b=d.btc;if(!(b.dinh>b.day)){e.innerHTML='';return}
 const r=(L.c-b.day)/(b.dinh-b.day),som=b.day+(b.dinh-b.day)*d.nguong.som,xn=b.day+(b.dinh-b.day)*d.nguong.xac_nhan;let h,cap=0;
 if(L.c<b.day)h=`<b style="color:var(--er)">▼ Giá trực tiếp ${cnG(L.c)} thủng đáy 24 giờ ${cnG(b.day)}</b> – đáy mới, bấm "Tính lại" sau khi nến giờ đóng.`;
 else if(L.c>=xn){cap=2;h=`<b style="color:var(--ok)">▲ Tạm tính: giá ${cnG(L.c)} đã vượt ngưỡng XÁC NHẬN ${cnG(xn)}</b> (lấy lại ${cnS(r)} nhịp giảm).`}
 else if(L.c>=som){cap=1;h=`<b style="color:var(--wa)">▲ Tạm tính: giá ${cnG(L.c)} đã vượt ngưỡng DẤU HIỆU SỚM ${cnG(som)}</b> (lấy lại ${cnS(r)} nhịp giảm).`}
 else h=`Giá trực tiếp ${cnG(L.c)} – lấy lại ${cnS(r)} nhịp giảm; cần ${cnG(som)} cho dấu hiệu sớm, ${cnG(xn)} cho xác nhận.`;
 e.innerHTML='<div style="padding:6px 8px;border-radius:6px;background:var(--bg,#f3f4f7);margin-top:4px">'+h+(cap?' <span class="mu">Tín hiệu chính thức chỉ tính khi nến giờ đóng – bấm "Tính lại" sau giờ tròn.</span>':'')+'</div>';
 const k=d.du_lieu_den+':'+cap;if(cap&&!cnDaBao[k]){cnDaBao[k]=1;toast('BTC: '+(cap==2?'vượt ngưỡng xác nhận':'vượt ngưỡng dấu hiệu sớm')+' (tạm tính)')}}
function cnVeHoi(d){const g0=d.gio||[];if(g0.length<2)return '';const b=d.btc,W=720,H=230,L=62,R=110,T=12,B=26;
 const ph=cnPhut.filter(p=>p[0]>g0[g0.length-1][0]),g=g0.concat(ph),Lc=cnLive.BTCUSDT;
 const ys=[...g.flatMap(p=>[p[1],p[2]]),b.dinh,b.day];let lo=Math.min(...ys),hi=Math.max(...ys);const pad=(hi-lo)*.06;lo-=pad;hi+=pad;
 const x0=Math.min(g[0][0],b.luc_dinh||g[0][0]),x=cnTl(x0,g[g.length-1][0],L,W-R),y=cnTl(lo,hi,H-B,T);
 let s=`<svg viewBox="0 0 ${W} ${H}" style="width:100%;max-width:${W}px;height:auto;display:block">`+cnTrucY(y,lo,hi,W,L,R);
 for(let i=0;i<g.length;i+=24){s+=`<text x="${x(g[i][0])}" y="${H-8}" text-anchor="middle" font-size="10" fill="var(--mu)">${cnGio(g[i][0])}</text>`}
 s+=`<polygon points="${g.map(p=>x(p[0]).toFixed(1)+','+y(p[1]).toFixed(1)).concat(g.slice().reverse().map(p=>x(p[0]).toFixed(1)+','+y(p[2]).toFixed(1))).join(' ')}" fill="var(--fg)" opacity=".08"/>`;
 s+=`<polyline points="${g0.map(p=>x(p[0]).toFixed(1)+','+y(p[3]).toFixed(1)).join(' ')}" fill="none" stroke="var(--fg)" stroke-width="1.5"/>`;
 if(ph.length)s+=`<polyline points="${[g0[g0.length-1]].concat(ph).map(p=>x(p[0]).toFixed(1)+','+y(p[3]).toFixed(1)).join(' ')}" fill="none" stroke="var(--wa)" stroke-width="2"/>`;
 const ng=(v,ten,mau,dash)=>`<line x1="${L}" x2="${W-R}" y1="${y(v)}" y2="${y(v)}" stroke="${mau}" stroke-dasharray="${dash}"/><text x="${W-R+4}" y="${y(v)+4}" font-size="10" fill="${mau}">${ten} ${cnG(v)}</text>`;
 if(b.dinh>b.day){s+=ng(b.dinh,'đỉnh','var(--er)','2 2')+ng(b.day+(b.dinh-b.day)*d.nguong.xac_nhan,'xác nhận','var(--ok)','5 3')+ng(b.day+(b.dinh-b.day)*d.nguong.som,'dấu hiệu sớm','var(--wa)','5 3')+ng(b.day,'đáy 24h','var(--in)','2 2')}
 if(b.luc_dinh>=x0)s+=`<circle cx="${x(b.luc_dinh-3600000)}" cy="${y(b.dinh)}" r="4" fill="var(--er)"/>`;
 if(b.luc_day)s+=`<circle cx="${x(b.luc_day-3600000)}" cy="${y(b.day)}" r="4" fill="var(--in)"/>`;
 s+=ph.length&&Lc?`<circle cx="${x(g[g.length-1][0])}" cy="${y(Lc.c)}" r="4.5" fill="var(--wa)"><animate attributeName="r" values="3;6;3" dur="1.5s" repeatCount="indefinite"/></circle><text x="${x(g[g.length-1][0])-4}" y="${y(Lc.c)-8}" text-anchor="end" font-size="11" font-weight="bold" fill="var(--wa)">${cnG(Lc.c)}</text></svg>`:
  `<circle cx="${x(g0[g0.length-1][0])}" cy="${y(b.gia)}" r="4" fill="var(--fg)"/></svg>`;
 return '<div class="mu" style="margin:6px 0 2px">BTC theo giờ (vùng mờ = cao–thấp mỗi giờ), <span style="color:var(--wa)">cam = nến 1 phút trực tiếp</span> – giá phải vượt đường "dấu hiệu sớm" / "xác nhận" mới có tín hiệu</div>'+s}
const cnS=(x,s)=>x==null?'–':((s&&x>0?'+':'')+(x*100).toLocaleString('vi-VN',{maximumFractionDigits:1})+'%');
let cnHoiT=null;
async function cnBtcHoi(moi){$('#cnHoi').innerHTML='<span class="mu">Đang tính…</span>';try{const d=await api('/api/mr/'+CNM+'?lenh=btc_hoi'+(moi?'&lam_moi=1':''));
 if(!d.co){$('#cnHoi').innerHTML='<span class="mu">'+esc(d.ly_do||'Chưa có dữ liệu')+'</span>';return}
 const b=d.btc,t=new Date(d.du_lieu_den).toLocaleString('vi-VN');
 let h=d.tin_hieu?`<div style="font-size:15px"><b style="color:var(--ok)">● ${esc(d.tin_hieu.ten)}</b> ở nến vừa đóng (${t})</div>`:`<div><b>Chưa có tín hiệu</b> ở nến vừa đóng <span class="mu">(dữ liệu đến ${t})</span></div>`;
 h+=`<div style="margin-top:4px">BTC ${cnG(b.gia)} · đáy 24 giờ ${cnG(b.day)} (${b.gio_tu_day} giờ trước) · giảm ${cnS(b.giam,1)} từ đỉnh ${cnG(b.dinh)} · đã lấy lại <b>${cnS(b.lay_lai)}</b> nhịp giảm
  <span class="mu">(ngưỡng: giảm ≥ ${cnS(d.nguong.giam_toi_thieu)}; dấu hiệu sớm ≥ ${cnS(d.nguong.som)}, xác nhận ≥ ${cnS(d.nguong.xac_nhan)})</span></div><div id="cnHoiCB"></div><div id="cnHoiVe">`+cnVeHoi(d)+'</div>';cnHoiDL=d;
 h+=`<div style="margin-top:6px">Xếp theo <b>${esc(d.ten_cach_chon)}</b> ${d.da_kiem_dinh?'<span class="pill ok">đã kiểm định</span>':'<span class="pill">chưa kiểm định</span>'}${d.tin_hieu?'':' <span class="mu">– bảng tham khảo khi chưa có tín hiệu</span>'}</div>`;
 h+=d.ds.length?'<div style="overflow:auto"><table><thead><tr><th>#</th><th>Coin</th><th>Giá</th><th>Beta</th><th>Giảm (nhịp)</th><th>α khi giảm</th><th>Hồi</th><th>Mạnh/BTC</th></tr></thead><tbody>'+
  d.ds.map((x,i)=>`<tr><td class="mu">${i+1}</td><td><b>${esc(x.symbol.replace(/USDT$/,''))}</b></td><td class="nowrap">${cnG(x.gia)}</td><td>${x.beta==null?'–':x.beta.toLocaleString('vi-VN',{maximumFractionDigits:2})}</td><td>${cnS(x.giam,1)}</td><td>${cnS(x.alpha_giam,1)}</td><td>${cnS(x.hoi,1)}</td><td>${x.rs==null?'–':Math.round(x.rs)}</td></tr>`).join('')+'</tbody></table></div>':'<div class="mu">Không đủ coin để xếp hạng.</div>';
 if(d.gan_day.length)h+='<div class="mu" style="margin-top:4px">Tín hiệu 60 ngày gần đây: '+d.gan_day.map(g=>esc(g.ten)+' '+new Date(g.luc).toLocaleString('vi-VN',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'})).join(' · ')+'</div>';
 $('#cnHoi').innerHTML=h;cnCanhBaoHoi();cnKetNoi();cnVeTQ()}catch(e){$('#cnHoi').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}
 if(!cnHoiT)cnHoiT=setInterval(()=>{if(!cnMo()){clearInterval(cnHoiT);cnHoiT=null;return}cnBtcHoi(1)},3600000)}
$('#cnHoiMoi').onclick=()=>cnBtcHoi(1);
// ---------- tong quan 1 man hinh + them / bo coin theo doi ----------
function cnVeTQ(){const e=$('#cnTQ'),d=cnDL;if(!e)return;if(!d){e.innerHTML='<span class="mu">Chưa có dự báo.</span>';return}
 const pc=L=>L&&L.o?(L.c/L.o-1)*100:null,mau=v=>v==null?'var(--mu)':v>0?'var(--ok)':v<0?'var(--er)':'inherit';
 let h='<div class="cn-o">'+d.watch.map(w=>{const L=cnLive[w.symbol],t=d.top.find(x=>x.symbol==w.symbol),vt=L?cnViTri(L.c,t&&t.vung_1d):null,p=pc(L);
  const k1=w.khung.find(z=>z.hz=='1d');
  return `<div><div class="row" style="gap:6px;align-items:baseline;flex-wrap:wrap"><b style="font-size:15px">${esc(w.symbol.replace(/USDT$/,''))}</b>
   <b style="color:var(--wa);font-size:15px">${cnG(L?L.c:w.gia)}</b>${p==null?'':`<span style="color:${mau(p)}">${p>0?'+':''}${p.toFixed(2).replace('.',',')}%</span>`}
   ${vt==null?'':`<span style="color:${vt==0?'var(--ok)':Math.abs(vt)==1?'var(--wa)':'var(--er)'}">${cnTenViTri[vt]}</span>`}
   ${k1?`<span class="mu">· 1 ngày ${cnG(k1.q15)}–${cnG(k1.q85)}</span>`:''}</div>`+cnQuatSvg(w,true,420,190)+'</div>'}).join('')+'</div>';
 const b=cnHoiDL&&cnHoiDL.btc;
 if(b){const cb=$('#cnHoiCB');h+=`<div style="margin-top:8px"><b>BTC hồi:</b> ${cnHoiDL.tin_hieu?'<b style="color:var(--ok)">'+esc(cnHoiDL.tin_hieu.ten)+'</b>':'chưa có tín hiệu'} · đáy 24h ${cnG(b.day)} · đỉnh ${cnG(b.dinh)} · ngưỡng sớm ${cnG(b.day+(b.dinh-b.day)*cnHoiDL.nguong.som)} / xác nhận ${cnG(b.day+(b.dinh-b.day)*cnHoiDL.nguong.xac_nhan)}
   ${cnHoiDL.ds&&cnHoiDL.ds.length?' · xếp đầu: '+cnHoiDL.ds.slice(0,5).map(x=>esc(x.symbol.replace(/USDT$/,''))).join(', '):''}</div>${cb?cb.innerHTML:''}`}
 const mv=d.top.map(t=>({s:t.symbol,p:pc(cnLive[t.symbol]),vt:cnLive[t.symbol]?cnViTri(cnLive[t.symbol].c,t.vung_1d):null})).filter(x=>x.p!=null).sort((a,b)=>b.p-a.p);
 if(mv.length){const chip=x=>`<span style="border:1px solid ${x.vt==null||x.vt==0?'var(--bd)':x.vt>0?'var(--ok)':'var(--er)'};border-radius:6px;padding:1px 6px;white-space:nowrap"><b>${esc(x.s.replace(/USDT$/,''))}</b> <span style="color:${mau(x.p)}">${x.p>0?'+':''}${x.p.toFixed(1).replace('.',',')}%</span></span>`;
  const ra=mv.filter(x=>x.vt&&Math.abs(x.vt)==2);
  h+=`<div style="margin-top:8px;display:flex;flex-wrap:wrap;gap:4px;align-items:center"><b>Tăng mạnh 24h:</b> ${mv.slice(0,5).map(chip).join(' ')} <b style="margin-left:8px">Giảm mạnh:</b> ${mv.slice(-5).reverse().map(chip).join(' ')}</div>`;
  if(ra.length)h+=`<div style="margin-top:4px"><b style="color:var(--er)">Ngoài vùng 90% (1 ngày):</b> ${ra.map(chip).join(' ')}</div>`}
 const tg=cnDTDL&&cnDTDL.tong?Object.entries(cnDTDL.tong):[];
 h+=`<div style="margin-top:8px"><b>Độ trúng:</b> ${tg.length?tg.map(([k,s])=>`${esc(cnDTDL.ten_khung[k])} ${cnP(s.hit70)}/${cnP(s.hit90)} <span class="mu">(${s.n})</span>`).join(' · ')+' <span class="mu">(vùng 70% / 90%)</span>':'<span class="mu">chưa có dự báo đến hạn</span>'}
  · <span id="cnTQLich">${$('#cnLich')?$('#cnLich').innerHTML:''}</span> · ${cnWsOK?'<span style="color:var(--ok)">● giá trực tiếp</span>':'<span class="mu">○ chưa có giá trực tiếp</span>'}</div>`;
 e.innerHTML=h}
let cnDSC=null;
async function cnTheoDoiTai(){try{cnDSC=await api('/api/mr/'+CNM+'?lenh=ds_coin');const w=cnDSC.theo_doi,ch=cnDSC.coin.filter(c=>!w.includes(c.symbol));
 $('#cnTD').innerHTML='<b>Theo dõi:</b> '+w.map(s=>`<span style="border:1px solid var(--bd);border-radius:12px;padding:1px 4px 1px 8px;white-space:nowrap">${esc(s.replace(/USDT$/,''))}${s=='BTCUSDT'?'':` <a href="#" data-bo="${esc(s)}" title="Bỏ theo dõi" style="text-decoration:none;color:var(--er)">✕</a>`}</span>`).join(' ')+
  ` <select id="cnThemSel" style="width:auto"><option value="">+ thêm coin top 50…</option>${ch.map(c=>`<option value="${esc(c.symbol)}">${c.hang?c.hang+'. ':''}${esc(c.symbol.replace(/USDT$/,''))} ${esc(c.ten||'')}</option>`).join('')}</select>`+
  ` <input id="cnThemMa" placeholder="hoặc gõ mã khác (vd PEPE)" style="width:170px"> <button class="btn sm" id="cnThemNut">Thêm</button>`}catch(e){$('#cnTD').textContent=e.message}}
async function cnTheoDoi(s,them){try{const r=await api('/api/mr/'+CNM,{lenh:'theo_doi',symbol:s,them:them?1:0});toast(r.thong_bao);await cnTheoDoiTai();cnDuBao();cnTai()}catch(e){toast(e.message,1)}}
$('#cnTD').addEventListener('click',e=>{const b=e.target.closest('[data-bo]');if(b){e.preventDefault();return cnTheoDoi(b.dataset.bo,0)}
 if(e.target.id=='cnThemNut'){const s=$('#cnThemSel').value||$('#cnThemMa').value.trim();if(!s)return toast('Chọn hoặc gõ mã coin',1);cnTheoDoi(s,1)}});
$('#cnTD').addEventListener('change',e=>{if(e.target.id=='cnThemSel'&&e.target.value)cnTheoDoi(e.target.value,1)});
async function cnLichTai(){try{const d=await api('/api/mr/'+CNM+'?lenh=lich_xem');
 $('#cnLich').innerHTML=d.co?`<span style="color:var(--ok)">● đang bật</span> ${d.che_do?esc(d.che_do_ten[d.che_do]):''} · lần tới ${esc(d.lan_toi||'')} · lần trước ${esc(d.lan_truoc||'')}${d.ket_qua&&d.ket_qua!='0'&&d.ket_qua!='267011'?' <span style="color:var(--er)">(mã '+esc(d.ket_qua)+')</span>':''}`:'<span class="mu">○ chưa bật</span>';
 const nk=$('#cnLichNK');if(d.nhat_ky&&d.nhat_ky.length){nk.style.display='';nk.textContent=d.nhat_ky.join('\n');nk.scrollTop=1e9}else nk.style.display='none'}catch(e){$('#cnLich').textContent=e.message}}
document.addEventListener('click',e=>{const b=e.target.closest('[data-lich]');if(!b)return;const l=b.dataset.lich;
 const lam=async(lenh,du)=>{try{const r=await api('/api/mr/'+CNM,Object.assign({lenh},du||{}));toast(r.thong_bao);cnLichTai()}catch(x){toast(x.message,1)}};
 if(l=='tat')return lam('lich_tat');if(l=='chay')return lam('lich_chay_ngay');
 hoi('Bật tự chạy dự báo coin?',`Tạo lịch Windows "LAVITA_DU_BAO_COIN" chạy ${l=='gio'?'mỗi giờ (phút 05)':'mỗi ngày 07:05'}: tải giá, chấm, dự báo lại (mỗi lần ~2–5 phút, dùng mạng). Tắt được bằng nút Tắt.`,()=>lam('lich_bat',{che_do:l}))});
let cnDTK=null,cnDTDL=null;
function cnVeDT(){const d=cnDTDL;if(!d)return '';const kh=Object.keys(d.ten_khung).filter(k=>(d.ngay[k]||[]).length||d.tong[k]||d.cho[k]);
 if(!cnDTK||!kh.includes(cnDTK))cnDTK=kh.find(k=>(d.ngay[k]||[]).length)||kh[0];
 const nut=kh.map(k=>`<button class="btn sm${k==cnDTK?' pri':''}" data-dtk="${k}">${esc(d.ten_khung[k])}${d.tong[k]?' ('+d.tong[k].n+')':''}</button>`).join(' ');
 let h=`<div class="row" style="gap:4px;margin-bottom:6px;flex-wrap:wrap">${nut}</div>`;
 const tg=Object.entries(d.tong);
 h+=tg.length?'<table><thead><tr><th>Khung</th><th>Đã chấm</th><th>Trúng vùng 70%</th><th>Trúng vùng 90%</th><th>Đoán đúng hướng</th><th>Chờ đến hạn</th></tr></thead><tbody>'+
  Object.keys(d.ten_khung).filter(k=>d.tong[k]||d.cho[k]).map(k=>{const s=d.tong[k];const m=(v,ch)=>s?`<td style="color:${Math.abs(v-ch)<=.08?'var(--ok)':v<ch-.15?'var(--er)':'var(--wa)'}"><b>${cnP(v)}</b> <span class="mu">/ ${cnP(ch)}</span></td>`:'<td class="mu">–</td>';
   return `<tr><td>${esc(d.ten_khung[k])}</td><td>${s?s.n:0}</td>${m(s&&s.hit70,.7)}${m(s&&s.hit90,.9)}${m(s&&s.huong,.5)}<td class="mu">${d.cho[k]||0}</td></tr>`}).join('')+'</tbody></table>':
  `<div class="mu">Chưa có dự báo nào đến hạn có giá thật để chấm (${d.so_lan} lần dự báo, ${Object.values(d.cho).reduce((a,b)=>a+b,0)} dự báo đang chờ; giá trong máy đến ${new Date(d.gia_den).toLocaleString('vi-VN')}).</div>`;
 const s=(d.ngay[cnDTK]||[]);if(s.length){const W=720,H=220,L=44,R=20,T=12,B=40,x0=s[0][0],x1=Math.max(s[s.length-1][0],x0+86400000),x=cnTl(x0,x1,L,W-R),y=cnTl(0,1,H-B,T),nmax=Math.max(...s.map(p=>p[1])),yb=cnTl(0,nmax,H-B,H-B-30);
  let v=`<svg viewBox="0 0 ${W} ${H}" style="width:100%;max-width:${W}px;height:auto;display:block;margin-top:8px">`;
  [0,.25,.5,.7,.9,1].forEach(t=>{v+=`<line x1="${L}" x2="${W-R}" y1="${y(t)}" y2="${y(t)}" stroke="${t==.7||t==.9||t==.5?'var(--mu)':'var(--bd)'}" stroke-dasharray="${t==.7||t==.9||t==.5?'4 3':''}"/><text x="${L-4}" y="${y(t)+4}" text-anchor="end" font-size="10" fill="var(--mu)">${t*100}%</text>`});
  s.forEach(p=>{v+=`<rect x="${x(p[0])-4}" y="${yb(p[1])}" width="8" height="${H-B-yb(p[1])}" fill="var(--mu)" opacity=".25"/>`});
  const duong=(i,mau)=>s.length>1?`<polyline points="${s.map(p=>x(p[0]).toFixed(1)+','+y(p[i]).toFixed(1)).join(' ')}" fill="none" stroke="${mau}" stroke-width="2"/>`:'';
  v+=duong(2,'var(--in)')+duong(3,'var(--ok)')+duong(4,'var(--wa)');
  s.forEach(p=>{v+=`<circle cx="${x(p[0])}" cy="${y(p[2])}" r="3" fill="var(--in)"/><circle cx="${x(p[0])}" cy="${y(p[3])}" r="3" fill="var(--ok)"/><circle cx="${x(p[0])}" cy="${y(p[4])}" r="3" fill="var(--wa)"/>`});
  const buoc=Math.max(1,Math.ceil(s.length/10));s.forEach((p,i)=>{if(i%buoc==0)v+=`<text x="${x(p[0])}" y="${H-B+14}" text-anchor="middle" font-size="10" fill="var(--mu)">${cnNg(p[0])}</text>`});
  v+=`<text x="${L}" y="${H-6}" font-size="10" fill="var(--mu)"><tspan fill="var(--in)">■ trúng vùng 70%</tspan>  <tspan fill="var(--ok)">■ trúng vùng 90%</tspan>  <tspan fill="var(--wa)">■ đúng hướng</tspan>  ▮ số dự báo chấm trong ngày · nét đứt: mốc 50% / 70% / 90%</text></svg>`;h+=v}
 else if(tg.length)h+='<div class="mu" style="margin-top:6px">Khung này chưa có dự báo đến hạn.</div>';
 return h}
async function cnDoTrung(){try{cnDTDL=await api('/api/mr/'+CNM+'?lenh=do_trung');$('#cnDT').innerHTML=cnDTDL.co?cnVeDT():'<span class="mu">Chưa có dự báo.</span>';cnVeTQ()}catch(e){$('#cnDT').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}}
$('#cnDTMoi').onclick=cnDoTrung;
let cnSKD=null,cnSKC=null;const CN_MAU={xanh:'var(--ok)',vang:'var(--wa)',do:'var(--er)',xam:'var(--mu)'},CN_TMAU={xanh:'tốt',vang:'cần theo dõi',do:'kém',xam:'chưa đủ số liệu'},CN_GD={tang:'Tăng (>+10%/30 ngày)',giam:'Giảm (<−10%)',ngang:'Đi ngang'};
const cnTen=s=>s.endsWith('USDT')?s.slice(0,-4):s;
async function cnSK(){try{cnSKD=await api('/api/mr/'+CNM+'?lenh=suc_khoe');$('#cnSK').innerHTML=cnVeSK();cnDienGiaiVe();cnCTBangVe()}catch(e){$('#cnSK').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}}
function cnVeSK(){const d=cnSKD;if(!d||!d.co)return '<span class="mu">Chưa có kết quả kiểm định lùi – bấm "Chạy kiểm định lùi" (30–90 phút, chạy nền).</span>';
 const kh=Object.keys(d.ten_khung);if(!cnSKC||!d.o[cnSKC.split('|')[0]]||!d.o[cnSKC.split('|')[0]][cnSKC.split('|')[1]]){const s=d.coin.find(s=>d.o[s]);cnSKC=s+'|'+(kh.find(h=>d.o[s][h])||kh[0])}
 const kd=d.kiem_dinh;let h=kd?`<div class="mu" style="margin-bottom:6px">Kiểm định lùi lập ${new Date(kd.tao_luc).toLocaleString('vi-VN')} · ${kd.cau_hinh.ngay||'?'} ngày, huấn luyện lại mỗi ${kd.cau_hinh.huan_luyen_lai_ngay||'?'} ngày</div>`:'<div class="mu" style="margin-bottom:6px">Chưa chạy kiểm định lùi – bảng chỉ có độ trúng thực tế.</div>';
 if(d.canh_bao.length)h+='<div style="color:var(--er);margin-bottom:6px">⚠ '+d.canh_bao.map(esc).join('<br>⚠ ')+'</div>';
 const o=(s,k)=>{const c=d.o[s]&&d.o[s][k];if(!c)return '<td class="mu">–</td>';const a=c.kd&&c.kd.chon,t=c.tt,sel=cnSKC==s+'|'+k;
  return `<td data-skc="${s}|${k}" style="cursor:pointer;border-left:4px solid ${CN_MAU[c.mau]};background:color-mix(in srgb,${CN_MAU[c.mau]} ${sel?28:12}%,transparent)${sel?';outline:2px solid '+CN_MAU[c.mau]:''}" title="${esc(CN_TMAU[c.mau]+(c.kd?' – '+c.kd.nhan_xet:''))}">`+
   (a&&a.n?`<b>${cnP(a.hit70)}</b> / <b>${cnP(a.hit90)}</b>${c.kd.xs_tang&&c.kd.xs_tang.dat?' <span class="pill ok" title="xác suất tăng đã hiệu chuẩn">xs↑</span>':''}`:'<span class="mu">chưa kiểm định</span>')+
   (t&&t.n30?`<br><span class="mu">30 ngày thật: ${cnP(t.hit70_30)} / ${cnP(t.hit90_30)} (${t.n30})</span>`:'')+'</td>'};
 h+='<table><thead><tr><th>Coin</th>'+kh.map(k=>`<th>${esc(d.ten_khung[k])}</th>`).join('')+'</tr></thead><tbody>'+d.coin.filter(s=>d.o[s]).map(s=>`<tr><td><b>${esc(cnTen(s))}</b></td>${kh.map(k=>o(s,k)).join('')}</tr>`).join('')+'</tbody></table>';
 h+='<div class="mu" style="margin-top:4px">Mỗi ô: trúng vùng 70% / 90% trong kiểm định lùi (mục tiêu 70% / 90%) · dòng dưới: độ trúng thực tế 30 ngày gần nhất. Bấm ô để xem chi tiết.</div>';
 const [cs,ck]=cnSKC.split('|'),c=d.o[cs][ck],k=c.kd;h+=`<div style="margin-top:12px;border-top:1px solid var(--bd);padding-top:8px"><b>${esc(cnTen(cs))} · ${esc(d.ten_khung[ck])}</b> – <b style="color:${CN_MAU[c.mau]}">${CN_TMAU[c.mau]}</b>`;
 if(!k){return h+' <span class="mu">(chưa có kiểm định lùi)</span></div>'}
 h+=` <span class="mu">· ${esc(k.nhan_xet)}</span><div class="mu">${k.n} lần dự báo ${new Date(k.tu).toLocaleDateString("vi-VN")} – ${new Date(k.den).toLocaleDateString("vi-VN")} · ${k.so_lan_hl} lần huấn luyện · dùng học máy ${cnP(k.dung_ml)} số lần (còn lại dùng mô hình nền)</div>`;
 const r=(t,a,b)=>`<tr><td>${t}</td><td>${a.n||0}</td><td>${cnP(a.hit70)}</td><td>${cnP(a.hit90)}</td><td class="mu">${b&&b.n?cnP(b.hit70)+' / '+cnP(b.hit90):'–'}</td><td class="mu">${a.n?'±'+cnP(a.rong70/2)+' / ±'+cnP(a.rong90/2):'–'}</td></tr>`;
 h+='<table style="margin-top:6px"><thead><tr><th>Giai đoạn</th><th>n</th><th>Trúng 70%</th><th>Trúng 90%</th><th>Mô hình nền 70/90</th><th>Nửa rộng vùng 70/90</th></tr></thead><tbody>'+
  r('Tất cả',k.chon,k.nen)+Object.keys(CN_GD).map(g=>r(CN_GD[g],k.giai_doan[g].chon,k.giai_doan[g].nen)).join('')+'</tbody></table>';
 h+=`<div class="mu" style="margin-top:4px">Interval score (thấp = tốt) mô hình / nền = <b>${k.ty_le_is==null?'–':k.ty_le_is.toLocaleString('vi-VN',{maximumFractionDigits:3})}</b> (dưới 1 là mô hình hơn nền) · pinball ${k.chon.pinball} / ${k.nen.pinball}</div>`;
 h+='<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:12px;margin-top:8px">'+cnVeSKThang(k.thang)+cnVeTinCay(k.xs_tang)+'</div></div>';
 return h}
function cnVeSKThang(s){if(!s||!s.length)return '<div class="mu">Không có số liệu theo tháng.</div>';const W=420,H=200,L=40,R=10,T=10,B=36,x=cnTl(0,Math.max(1,s.length-1),L+8,W-R-8),y=cnTl(.3,1,H-B,T),yy=v=>y(Math.max(.3,v));
 let v=`<div><b>Trúng vùng theo tháng</b><svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;display:block">`;
 [.4,.5,.6,.7,.8,.9,1].forEach(t=>{v+=`<line x1="${L}" x2="${W-R}" y1="${y(t)}" y2="${y(t)}" stroke="${t==.7||t==.9?'var(--mu)':'var(--bd)'}" stroke-dasharray="${t==.7||t==.9?'4 3':''}"/><text x="${L-4}" y="${y(t)+4}" text-anchor="end" font-size="10" fill="var(--mu)">${Math.round(t*100)}%</text>`});
 const d=(i,m,n)=>`<polyline points="${s.map((p,j)=>x(j).toFixed(1)+','+yy(p[i]).toFixed(1)).join(' ')}" fill="none" stroke="${m}" stroke-width="${n?1.5:2}"${n?' stroke-dasharray="5 3" opacity=".7"':''}/>`;
 v+=d(4,'var(--in)',1)+d(5,'var(--ok)',1)+d(2,'var(--in)')+d(3,'var(--ok)');
 s.forEach((p,j)=>{v+=`<circle cx="${x(j)}" cy="${yy(p[2])}" r="2.5" fill="var(--in)"><title>${p[1]} dự báo · 70%: ${cnP(p[2])} · 90%: ${cnP(p[3])}</title></circle><circle cx="${x(j)}" cy="${yy(p[3])}" r="2.5" fill="var(--ok)"/>`;
  if(j%Math.max(1,Math.ceil(s.length/8))==0){const t=new Date(p[0]);v+=`<text x="${x(j)}" y="${H-B+14}" text-anchor="middle" font-size="10" fill="var(--mu)">${t.getMonth()+1}/${String(t.getFullYear()).slice(2)}</text>`}});
 return v+`<text x="${L}" y="${H-6}" font-size="10" fill="var(--mu)"><tspan fill="var(--in)">■ 70%</tspan> <tspan fill="var(--ok)">■ 90%</tspan> · liền: mô hình · đứt: nền</text></svg></div>`}
function cnVeTinCay(xs){if(!xs||!xs.n)return '';const W=260,H=200,L=40,R=10,T=10,B=36,a=.3,b=.7,x=cnTl(a,b,L,W-R),y=cnTl(a,b,H-B,T),c=v=>Math.min(b,Math.max(a,v));
 let v=`<div><b>Hiệu chuẩn xác suất tăng</b> – <span style="color:${xs.dat?'var(--ok)':'var(--wa)'}">${esc(xs.ket_luan)}</span><svg viewBox="0 0 ${W} ${H}" style="width:100%;max-width:${W}px;height:auto;display:block">`;
 [.3,.4,.5,.6,.7].forEach(t=>{v+=`<line x1="${L}" x2="${W-R}" y1="${y(t)}" y2="${y(t)}" stroke="var(--bd)"/><text x="${L-4}" y="${y(t)+4}" text-anchor="end" font-size="10" fill="var(--mu)">${t*100}%</text><text x="${x(t)}" y="${H-B+14}" text-anchor="middle" font-size="10" fill="var(--mu)">${t*100}%</text>`});
 v+=`<line x1="${x(a)}" y1="${y(a)}" x2="${x(b)}" y2="${y(b)}" stroke="var(--mu)" stroke-dasharray="4 3"/>`;
 const nm=Math.max(...xs.bins.map(q=>q.n));xs.bins.forEach(q=>{v+=`<circle cx="${x(c(q.p_tb))}" cy="${y(c(q.tan_suat))}" r="${3+7*Math.sqrt(q.n/nm)}" fill="var(--in)" opacity=".6"><title>Dự báo ~${cnP(q.p_tb)} · thực tế tăng ${cnP(q.tan_suat)} · ${q.n} lần</title></circle>`});
 return v+`<text x="${L}" y="${H-6}" font-size="10" fill="var(--mu)">ngang: xác suất dự báo · dọc: tỷ lệ tăng thật</text></svg><div class="mu">Brier ${xs.brier} (nền ${xs.brier_nen}) · đúng hướng ${cnP(xs.dung_huong)} · ECE ${xs.ece}</div></div>`}
$('#cnSKMoi').onclick=cnSK;
$('#cnSK').addEventListener('click',e=>{const b=e.target.closest('[data-skc]');if(!b)return;cnSKC=b.dataset.skc;$('#cnSK').innerHTML=cnVeSK()});
$('#cnDT').addEventListener('click',e=>{const b=e.target.closest('[data-dtk]');if(!b)return;cnDTK=b.dataset.dtk;$('#cnDT').innerHTML=cnVeDT()});
$('#cnDB').addEventListener('click',e=>{const b=e.target.closest('[data-coin]'),k=e.target.closest('[data-khoang]');if(b)cnCoin=b.dataset.coin;else if(k)cnKhoang=k.dataset.khoang;else return;$('#cnQuatO').innerHTML=cnQuat()});
''' + CT.JS

ICON = SVG % '<rect x="3" y="3" width="7" height="9"/><rect x="14" y="3" width="7" height="5"/><rect x="14" y="12" width="7" height="9"/><rect x="3" y="16" width="7" height="5"/>'
TRANG = dict(
    ma='coin', ten='Tổng quan', icon=ICON, thu_tu=10, html=HTML, js=JS,
    khoi_dong="cnTai();cnTheoDoiTai();cnDuBao();cnBtcHoi();cnDoTrung();cnLichTai();cnSK();cnCBTai();cnDG5Bat();$('#sideViec').onclick=()=>di('cai-dat')",
    khi_mo='',
    trang_con=[      # P4: cac <section id="p-<ma>"> trong HTML -> muc menu rieng (dung chung API /api/mr/coin)
        dict(ma='chi-tiet', ten='Chi tiết coin', thu_tu=20, icon=SVG % '<path d="M9 5v14M15 3v18"/><rect x="7" y="8" width="4" height="7"/><rect x="13" y="6" width="4" height="9"/>'),
        dict(ma='canh-bao', ten='Cảnh báo', thu_tu=40, khi_mo='cnCBTai()', icon=SVG % '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.9 1.9 0 0 0 3.4 0"/>'),
        dict(ma='suc-khoe', ten='Sức khỏe mô hình', thu_tu=50, icon=SVG % '<path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 21l8.8-8.6a5.5 5.5 0 0 0 0-7.8z"/>'),
        dict(ma='cai-dat', ten='Cài đặt / Chạy', thu_tu=70, khi_mo='cnTai();cnLichTai()', icon=SVG % '<circle cx="12" cy="12" r="3"/><path d="M12 1v4M12 19v4M4.2 4.2l2.8 2.8M17 17l2.8 2.8M1 12h4M19 12h4M4.2 19.8L7 17M17 7l2.8-2.8"/>'),
        dict(ma='y-nghia', ten='Ý nghĩa chỉ số', thu_tu=90, icon=SVG % '<circle cx="12" cy="12" r="10"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3"/><path d="M12 17h.01"/>'),
    ],
    get=dict(tom_tat=tom_tat, bao_cao=bao_cao, du_bao=du_bao, btc_hoi=btc_hoi, do_trung=do_trung, lich_xem=lich_xem, ds_coin=ds_coin, suc_khoe=suc_khoe, nen=nen, canh_bao_ds=canh_bao_ds),
    post=dict(cai_dat=cai_dat, tu_kiem=tu_kiem, chay=chay, dung=dung, lich_bat=lich_bat, lich_tat=lich_tat, lich_chay_ngay=lich_chay_ngay,
              theo_doi=theo_doi, kiem_dinh_lui=kiem_dinh_lui, canh_bao_luu=canh_bao_luu, canh_bao_bao=canh_bao_bao,
              tg_luu=tg_luu, tg_xoa=tg_xoa, tg_thu=tg_thu),
    quyen=dict(cai_dat=('SO_HOA', 'GHI'), tu_kiem=('SO_HOA', 'GHI'), chay=('SO_HOA', 'GHI'), dung=('SO_HOA', 'GHI'),
               lich_bat=('SO_HOA', 'GHI'), lich_tat=('SO_HOA', 'GHI'), lich_chay_ngay=('SO_HOA', 'GHI'), theo_doi=('SO_HOA', 'GHI'),
               kiem_dinh_lui=('SO_HOA', 'GHI'), canh_bao_luu=('SO_HOA', 'GHI'), canh_bao_bao=('SO_HOA', 'GHI'),
               tg_luu=('SO_HOA', 'GHI'), tg_xoa=('SO_HOA', 'GHI'), tg_thu=('SO_HOA', 'GHI')),
)
