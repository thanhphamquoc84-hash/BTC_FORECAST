# -*- coding: utf-8 -*-
r"""LAVITA N6 (19/12/2026) - QUY LUAT DUNG / SAI CUA TUNG CHIEN LUOC: moi lenh (tu reports\nghien_cuu\chien_luoc_giai_doan.json, truong "lenh")
duoc gan ~22 chi so LUC VAO LENH (chi dung du lieu da co truoc gio vao), roi tim khoang gia tri chi so ma lenh thang / thua nhieu.

Chi so (BO_CHI_SO): khung ngay (den het ngay truoc) BTC 7 / 30 ngay, RSI ngay, cach MA50 / MA200, bien dong 30 ngay;
  khung 1 gio (nen da DONG truoc gio vao): RSI 1h, doi 4h / 24h, ATR 1h, khoi luong / TB20, vi tri trong bien 24h, cach EMA50;
  phai sinh (diem co ts <= gio vao - 1 gio): funding, funding TB 7 ngay, DVOL, long/short tai khoan, top trader L/S, taker mua/ban, OI doi 24h;
  thoi gian: gio Viet Nam, thu.
Cach tim (moi chien luoc, moi chi so): xep lenh theo thoi gian, 60% dau = TIM, 40% sau = KIEM.
  Chia 5 khoang (3 neu it lenh) theo phan vi tren TIM; khoang TOT = lai TB cao nhat, XAU = thap nhat (tren TIM).
  "Giu duoc" = tren KIEM: khoang tot van hon muc chung, khoang xau van kem muc chung, va chenh lech tot - xau >= 1/2 chenh lech tren TIM.
  Muc may rui: xao tron ket qua lenh tren KIEM SO_XAO lan -> so chi so "giu duoc" trung binh do may. Chien luoc chi co quy luat dang tin
  khi so "giu duoc" vuot ro muc may rui.
Ghi reports\nghien_cuu\quy_luat_lenh.json. Chi doc CSDL. So do qua khu, khong phai khuyen nghi dau tu.
Chay: .venv\Scripts\python.exe -m lavita.nghien_cuu.lavita_quy_luat_lenh
"""
import json, os, sqlite3, sys, time

import numpy as np
import pandas as pd

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
GIO, NGAY = 3600000, 86400000
TY_LE_TIM = 0.6
IT_NHAT = 40                    # it hon -> khong tim quy luat
SO_XAO = 50
BO_CHI_SO = [   # (ma, ten, don vi in: pt = %, so = so, x = so 2 chu so)
    ('r7', 'BTC 7 ngày', 'pt'), ('r30', 'BTC 30 ngày', 'pt'), ('rsi_ngay', 'RSI ngày', 'so'), ('ma50', 'cách MA50 ngày', 'pt'),
    ('ma200', 'cách MA200 ngày', 'pt'), ('bd30', 'biến động ngày 30 ngày', 'pt'),
    ('rsi_1h', 'RSI 1 giờ', 'so'), ('r4h', 'đổi 4 giờ', 'pt'), ('r24h', 'đổi 24 giờ', 'pt'), ('atr_1h', 'ATR 1 giờ', 'pt'),
    ('kl', 'khối lượng / TB20', 'x'), ('vi_tri_24h', 'vị trí trong biên 24 giờ (0 = đáy, 1 = đỉnh)', 'x'), ('ema50', 'cách EMA50 1 giờ (ATR)', 'x'),
    ('fund', 'funding (mỗi 8 giờ)', 'pt3'), ('fund7', 'funding TB 7 ngày', 'pt3'), ('dvol', 'DVOL', 'so'), ('ls', 'long/short tài khoản', 'x'),
    ('top_ls', 'long/short top trader', 'x'), ('taker', 'taker mua / bán', 'x'), ('oi24', 'OI đổi 24 giờ', 'pt'),
    ('gio', 'giờ Việt Nam lúc vào', 'so'), ('thu', 'thứ (2 = thứ Hai … 8 = CN)', 'so')]
TEN_CS = {m: t for m, t, _ in BO_CHI_SO}
KIEU_CS = {m: k for m, _, k in BO_CHI_SO}


def _rsi(x, n=14):
    d = np.diff(x, prepend=x[0])
    up = pd.Series(np.clip(d, 0, None)).ewm(alpha=1 / n, adjust=False).mean().values
    dn = pd.Series(np.clip(-d, 0, None)).ewm(alpha=1 / n, adjust=False).mean().values
    with np.errstate(divide='ignore', invalid='ignore'):
        return np.nan_to_num(100 - 100 / (1 + up / dn), nan=50.0, posinf=100.0)


def _series(c, ten):
    r = c.execute('SELECT ts, value FROM series WHERE name=? ORDER BY ts', ('BTCUSDT:' + ten,)).fetchall()
    a = np.array(r, dtype=float).reshape(-1, 2)
    return a[:, 0].astype(np.int64), a[:, 1]


def _asof(ts, v, t_can, cu_toi_da=None):
    if not len(ts):                                       # CSDL chua co chuoi nay -> chi so trong
        return np.full(len(t_can), np.nan)
    j = np.searchsorted(ts, t_can, side='right') - 1
    ok = j >= 0
    if cu_toi_da is not None:
        ok &= (t_can - ts[np.maximum(j, 0)]) <= cu_toi_da
    return np.where(ok, v[np.maximum(j, 0)] if len(v) else np.nan, np.nan)


def bang_gio(db_path):
    """-> DataFrame chi so theo nen 1 gio (index = open_time). Hang k = gia tri biet duoc khi nen k DONG (open_time + 1 gio)."""
    c = sqlite3.connect('file:%s?mode=ro' % db_path.replace('\\', '/'), uri=True, timeout=30)
    try:
        k = np.array(c.execute("SELECT open_time, open, high, low, close, volume FROM klines WHERE symbol='BTCUSDT' AND interval='1h' ORDER BY open_time").fetchall(), dtype=float)
        ss = {ten: _series(c, ten) for ten in ('funding', 'dvol', 'taker_ratio_arc', 'top_ls_arc', 'oi_usd_arc')}
    finally:
        c.close()
    from lavita.nghien_cuu import lavita_chien_luoc_giai_doan as GD
    t = k[:, 0].astype(np.int64)
    h, l, cl, v = k[:, 2], k[:, 3], k[:, 4], k[:, 5]
    tdong = t + GIO
    F = pd.DataFrame(index=t)
    F['rsi_1h'] = _rsi(cl)
    pc = np.r_[cl[0], cl[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    atr = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values
    F['atr_1h'] = atr / cl
    s = pd.Series(cl)
    F['r4h'] = (s / s.shift(4) - 1).values
    F['r24h'] = (s / s.shift(24) - 1).values
    F['kl'] = (v / pd.Series(v).rolling(20, min_periods=5).mean()).values
    hi, lo = pd.Series(h).rolling(24).max().values, pd.Series(l).rolling(24).min().values
    with np.errstate(invalid='ignore', divide='ignore'):
        F['vi_tri_24h'] = (cl - lo) / (hi - lo)
    F['ema50'] = (cl - s.ewm(span=50, adjust=False).mean().values) / atr
    # khung ngay: den het ngay truoc
    d = t // NGAY * NGAY
    dong = pd.Series(cl).groupby(d).last()
    ngay = pd.DataFrame(dict(r7=dong / dong.shift(7) - 1, r30=dong / dong.shift(30) - 1, rsi_ngay=_rsi(dong.values),
                             ma50=dong / dong.rolling(50).mean() - 1, ma200=dong / dong.rolling(200).mean() - 1,
                             bd30=np.log(dong).diff().rolling(30).std()), index=dong.index)
    ngay.index = ngay.index + NGAY
    F = F.join(ngay.reindex(d).set_index(F.index))
    # phai sinh
    fts, fv = ss['funding']
    F['fund'] = _asof(fts, fv, tdong - GIO, 9 * GIO)
    F['fund7'] = pd.Series(_asof(fts, fv, tdong - GIO)).rolling(168, min_periods=48).mean().values
    F['dvol'] = _asof(*ss['dvol'], tdong - GIO, 3 * GIO)
    lts, lv = GD.doc_ls(db_path)
    F['ls'] = _asof(lts, lv, tdong - GIO, 6 * GIO)
    F['top_ls'] = _asof(*ss['top_ls_arc'], tdong - GIO, 6 * GIO)
    F['taker'] = _asof(*ss['taker_ratio_arc'], tdong - GIO, 6 * GIO)
    oi = _asof(*ss['oi_usd_arc'], tdong - GIO, 6 * GIO)
    with np.errstate(invalid='ignore', divide='ignore'):
        F['oi24'] = oi / np.r_[np.full(24, np.nan), oi[:-24]] - 1
    lt = pd.to_datetime(tdong, unit='ms') + pd.Timedelta(hours=7)                      # gio VN luc nen dong ~ luc vao
    F['gio'] = lt.hour.values
    F['thu'] = lt.dayofweek.values + 2
    return F.replace([np.inf, -np.inf], np.nan)


def gan_chi_so(F, t_vao):
    """Chi so cua nen 1 gio DA DONG gan nhat truoc gio vao (open_time <= t_vao - 1 gio)."""
    idx = F.index.values
    j = np.searchsorted(idx, np.asarray(t_vao, dtype=np.int64) - GIO, side='right') - 1
    X = F.iloc[np.maximum(j, 0)].reset_index(drop=True)
    X.loc[j < 0, :] = np.nan
    return X


def _khoang(x_tim, so):
    q = np.unique(np.nanquantile(x_tim, np.linspace(0, 1, so + 1)[1:-1]))
    return q


def _nhom(x, q):
    return np.where(np.isnan(x), -1, np.searchsorted(q, x, side='right'))


def tim_quy_luat(X, lai, so_xao=SO_XAO, hat=5):
    """X: chi so tung lenh (theo thu tu thoi gian), lai: mang lai sau phi. -> dict(tim, kiem, ds, giu, may)."""
    n = len(lai)
    k = int(n * TY_LE_TIM)
    lai = np.asarray(lai, dtype=float)
    lt, lk = lai[:k], lai[k:]
    so = 5 if k >= 150 else 3
    ra = []
    cau_hinh = []
    for ma in X.columns:
        x = X[ma].values.astype(float)
        xt, xk = x[:k], x[k:]
        if np.isnan(xt).mean() > 0.5 or np.isnan(xk).mean() > 0.5 or len(np.unique(xt[~np.isnan(xt)])) < so:
            continue
        q = _khoang(xt, so)
        gt, gk = _nhom(xt, q), _nhom(xk, q)
        o = []
        for b in range(len(q) + 1):
            mt, mk = gt == b, gk == b
            if mt.sum() < 8:
                continue
            o.append(dict(b=b, tu=float(q[b - 1]) if b > 0 else None, den=float(q[b]) if b < len(q) else None,
                          so_tim=int(mt.sum()), thang_tim=float((lt[mt] > 0).mean()), tb_tim=float(lt[mt].mean()),
                          so_kiem=int(mk.sum()), thang_kiem=float((lk[mk] > 0).mean()) if mk.sum() else None, tb_kiem=float(lk[mk].mean()) if mk.sum() else None))
        if len(o) < 2:
            continue
        tot = max(o, key=lambda z: z['tb_tim'])
        xau = min(o, key=lambda z: z['tb_tim'])
        cau_hinh.append((ma, q, tot['b'], xau['b'], gk))
        ra.append(dict(ma=ma, ten=TEN_CS[ma], khoang=o, tot=tot, xau=xau, chenh_tim=tot['tb_tim'] - xau['tb_tim'],
                       giu=_giu(tot['b'], xau['b'], gk, lk, tot['tb_tim'] - xau['tb_tim'])))
    rg = np.random.default_rng(hat)
    may = []
    for _ in range(so_xao):
        p = rg.permutation(lk)
        may.append(sum(_giu(bt, bx, gk, p, next(z['chenh_tim'] for z in ra if z['ma'] == ma)) for ma, q, bt, bx, gk in cau_hinh))
    ra.sort(key=lambda z: (not z['giu'], -z['chenh_tim']))
    return dict(so_tim=k, so_kiem=n - k, tim=dict(thang=float((lt > 0).mean()), tb=float(lt.mean())),
                kiem=dict(thang=float((lk > 0).mean()) if len(lk) else None, tb=float(lk.mean()) if len(lk) else None),
                ds=ra, so_giu=int(sum(z['giu'] for z in ra)), so_cs=len(ra),
                may=float(np.mean(may)) if may else 0.0, may_95=float(np.quantile(may, 0.95)) if may else 0.0)


def _giu(bt, bx, gk, lk, chenh_tim, it=5):
    mt, mx = gk == bt, gk == bx
    if mt.sum() < it or mx.sum() < it or not len(lk):
        return False
    a, b, m = lk[mt].mean(), lk[mx].mean(), lk.mean()
    return bool(a > m and b < m and (a - b) >= 0.5 * chenh_tim)


def danh_dau_lenh(X_dong, qlt, toi_da=4):
    """1 lenh: chi so nao (trong cac chi so 'giu duoc', roi den chenh lon) roi vao khoang TOT / XAU. -> (ds tot, ds xau)."""
    tot, xau = [], []
    for z in qlt['ds']:
        v = X_dong.get(z['ma'])
        if v is None or (isinstance(v, float) and np.isnan(v)):
            continue
        for nhan, o, ds in (('tot', z['tot'], tot), ('xau', z['xau'], xau)):
            if (o['tu'] is None or v >= o['tu']) and (o['den'] is None or v < o['den']) and len(ds) < toi_da:
                ds.append(dict(ma=z['ma'], v=float(v), giu=z['giu']))
    return tot, xau


def _file(goc):
    return os.path.join(goc, 'reports', 'nghien_cuu', 'quy_luat_lenh.json')


def chay(goc=None, db_path=None, log=None):
    from lavita.nghien_cuu import lavita_chien_luoc_giai_doan as GD
    goc = goc or GOC
    db_path = db_path or os.path.join(goc, 'data', 'btc.sqlite')
    kq_cl = GD.doc(goc)
    if not kq_cl:
        return None
    F = bang_gio(db_path)
    ra = {}
    for x in kq_cl['ds']:
        L = np.array(x.get('lenh') or [], dtype=float).reshape(-1, 3)
        if not len(L):
            continue
        X = gan_chi_so(F, L[:, 0].astype(np.int64))
        mot = dict(so=int(x['so']), n=len(L))
        if len(L) >= IT_NHAT:
            mot['ql'] = tim_quy_luat(X, L[:, 1])
        gan = []
        for i in range(len(L) - 1, max(-1, len(L) - 11), -1):                         # 10 lenh gan nhat, moi nhat truoc
            dong = {m: (None if pd.isna(X[m].iloc[i]) else float(X[m].iloc[i])) for m in X.columns}
            tot, xau = danh_dau_lenh(dong, mot['ql']) if 'ql' in mot else ([], [])
            gan.append(dict(t=int(L[i, 0]), lai=float(L[i, 1]), chieu=int(L[i, 2]), cs=dong, tot=tot, xau=xau))
        mot['gan'] = gan
        ra[str(x['so'])] = mot
        if log:
            log('quy luat %s: %d lenh%s' % (x['so'], len(L), (', giu duoc %d/%d (may %.1f)' % (mot['ql']['so_giu'], mot['ql']['so_cs'], mot['ql']['may'])) if 'ql' in mot else ''))
    kq = dict(tao_luc=int(time.time() * 1000), nguon_tao_luc=kq_cl['tao_luc'], cl=ra)
    p = _file(goc)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tam', 'w', encoding='utf-8') as f:
        json.dump(kq, f, ensure_ascii=False)
    os.replace(p + '.tam', p)
    return kq


def doc(goc=None):
    try:
        with open(_file(goc or GOC), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass
    t0 = time.time()
    chay(log=print)
    print('Xong (%.0fs)' % (time.time() - t0))
