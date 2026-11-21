# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - R5 THU NGHIEM VUNG GIA (21/11/2026): HAR-RV thay GARCH? Hieu chuan CHUNG 50 coin thay cho rieng tung coin?

Chi la THU NGHIEM (champion / challenger): khong sua mo hinh dang chay, khong ghi CSDL. Chi doc nen 1 gio trong data\btc.sqlite.
Vung gia nen cua phan mem = sigma (do lon bien dong du bao cho khung H) x phan vi cua z = loi suat / sigma hoc tu cac du bao da den han.
4 bien the, kiem dinh lui di toi (moi du bao chi dung du lieu truoc thoi diem do):
  garch_rieng  GARCH(1,1) + phan vi z cua RIENG coin            = cach lam nen hien tai (khong tron IV, khong hoc may) -> champion
  garch_chung  GARCH(1,1) + phan vi z GOP moi coin              = "mo hinh chung" (nhieu mau hon; giup coin moi)
  har_rieng    HAR-RV (bien dong thuc te 1 ngay / 1 tuan / 1 thang, hoi quy log) + phan vi z rieng coin
  har_chung    HAR-RV + phan vi z gop moi coin
Hoc lai: GARCH moi 180 ngay, HAR + phan vi z moi 30 ngay. Diem du bao: moi 24 gio. Do: trung 70% / 90%, interval score (log gia).
Thang / thua: quy tac btcf.phien_ban.quyet_dinh (nhu P2). Chay:
  .venv\Scripts\python.exe lavita_r5_thu_nghiem.py [--coin BTCUSDT,ETHUSDT] [--ngay 1095]   -> reports\r5\ket_qua.json
"""
import json, os, sqlite3, sys, time

import numpy as np
import pandas as pd

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # goc repo (file nay nam trong lavita\<nhom>\)
sys.path.insert(0, GOC)
from btcf import models as M            # noqa: E402
from btcf.phien_ban import quyet_dinh   # noqa: E402

GIO, NGAY = 3600000, 86400000
KHUNG = {'4h': 4, '8h': 8, '1d': 24, '1w': 168, '1m': 720}
CUA_SO_Z = {'4h': 60, '8h': 90, '1d': 120, '1w': 365, '1m': 540}        # ngay, nhu calib_days cua mo hinh
BUOC, HOC_HAR, HOC_GARCH, KHOI_DONG = 24, 30, 180, 400                   # gio / ngay / ngay / ngay
QS = [0.05, 0.15, 0.85, 0.95]
BIEN_THE = ['garch_rieng', 'garch_chung', 'har_rieng', 'har_chung']
TEN = {'garch_rieng': 'GARCH + hiệu chuẩn riêng coin (như hiện tại)', 'garch_chung': 'GARCH + hiệu chuẩn chung mọi coin',
       'har_rieng': 'HAR-RV + hiệu chuẩn riêng coin', 'har_chung': 'HAR-RV + hiệu chuẩn chung mọi coin'}
EPS = 1e-10


def doc_gia(db_path, coin, ngay):
    c = sqlite3.connect('file:%s?mode=ro' % str(db_path).replace('\\', '/'), uri=True, timeout=30)
    try:
        m = c.execute("SELECT MAX(open_time) FROM klines WHERE symbol=? AND interval='1h'", (coin,)).fetchone()[0]
        if m is None:
            return None
        return pd.read_sql_query("SELECT open_time t, close c FROM klines WHERE symbol=? AND interval='1h' AND open_time>=? ORDER BY open_time",
                                 c, params=(coin, m - (ngay + KHOI_DONG + 760) * NGAY))
    finally:
        c.close()


# ---------- HAR-RV ----------
def dac_trung_har(cum, i):
    """log bien dong thuc te / ngay cua 1 ngay, 7 ngay, 30 ngay ket thuc tai i (chi dung du lieu <= i)."""
    f = lambda n: np.log(np.maximum((cum[i] - cum[i - n]) / (n / 24.0), EPS))        # noqa: E731
    return np.column_stack([np.ones(len(i)), f(24), f(168), f(720)])


def hoc_har(cum, den, h, cua_so=730 * 24, buoc=6):
    """Hoi quy log(RV h gio toi) theo 3 dac trung, chi dung mau co DICH <= den. -> (he so, phuong sai phan du) | None."""
    j = np.arange(max(720, den - cua_so), den - h + 1, buoc)
    if len(j) < 200:
        return None
    X = dac_trung_har(cum, j)
    y = np.log(np.maximum(cum[j + h] - cum[j], EPS))
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    return b, float(np.var(y - X @ b))


def sigma_har(cum, idx, h, hoc_ngay=HOC_HAR):
    """sigma du bao cho tung diem idx (tang dan); hoc lai moi hoc_ngay."""
    sig = np.full(len(idx), np.nan)
    k = 0
    while k < len(idx):
        den = idx[k]
        ket = np.searchsorted(idx, den + hoc_ngay * 24)
        fit = hoc_har(cum, den, h)
        if fit is not None:
            b, s2 = fit
            sig[k:ket] = np.sqrt(np.exp(dac_trung_har(cum, idx[k:ket]) @ b + 0.5 * s2))
        k = ket
    return sig


def sigma_garch(r, idx, h, hoc_ngay=HOC_GARCH, cua_so=730 * 24):
    sig = np.full(len(idx), np.nan)
    k = 0
    while k < len(idx):
        den = idx[k]
        ket = np.searchsorted(idx, den + hoc_ngay * 24)
        try:
            g = M.fit_garch(r.iloc[max(1, den - cua_so):den + 1])
            nv = M.garch_next_var(r.iloc[max(1, den - 5000):idx[ket - 1] + 1], g)        # 5000 gio du de GARCH on dinh (nhu forecast.py)
            v = M.garch_h_var(nv, g, h)
            sig[k:ket] = np.sqrt(v.reindex(r.index[idx[k:ket]]).to_numpy())
        except Exception:
            pass
        k = ket
    return sig


def tinh_coin(df, ngay):
    """-> {khung: DataFrame(t, y, garch, har)} | None neu thieu lich su."""
    c = df['c'].to_numpy(float)
    n = len(c)
    if n < (KHOI_DONG + 120) * 24:
        return None
    r = pd.Series(np.concatenate(([0.0], np.diff(np.log(c)))))
    cum = np.concatenate(([0.0], np.cumsum(r.to_numpy() ** 2)))[1:]             # cum[i] = tong r^2 den het nen i
    t = df['t'].to_numpy(np.int64)
    bd = max(KHOI_DONG * 24, n - ngay * 24)
    out = {}
    for ten, h in KHUNG.items():
        idx = np.arange(bd, n - h, BUOC)
        if len(idx) < 150:
            continue
        out[ten] = pd.DataFrame(dict(t=t[idx], y=np.log(c[idx + h] / c[idx]), garch=sigma_garch(r, idx, h), har=sigma_har(cum, idx, h)))
    return out or None


# ---------- hieu chuan phan vi z + cham ----------
def phan_vi(z):
    z = z[np.isfinite(z)]
    return np.quantile(z, QS) if len(z) >= 60 else None


def cham(bang, khung):
    """bang = {coin: DataFrame(t, y, garch, har)} cua 1 khung -> {coin: {bien_the: dict(n, hit70, hit90, is70, is90)}} + dong 'TAT_CA'."""
    h, W = KHUNG[khung], CUA_SO_Z[khung] * NGAY
    tat = pd.concat([d.assign(coin=s) for s, d in bang.items()], ignore_index=True)
    t0, t1 = tat['t'].min() + W // 2, tat['t'].max()
    tich = {s: {b: [] for b in BIEN_THE} for s in bang}
    T = t0
    while T <= t1:
        cu = tat[(tat['t'] + h * GIO <= T) & (tat['t'] >= T - W)]                 # du bao da DEN HAN truoc T, trong cua so
        moi = tat[(tat['t'] >= T) & (tat['t'] < T + HOC_HAR * NGAY)]
        for sg in ('garch', 'har'):
            q_chung = phan_vi((cu['y'] / cu[sg]).to_numpy())
            for s, m in moi.groupby('coin'):
                rieng = cu[cu['coin'] == s]
                q_rieng = phan_vi((rieng['y'] / rieng[sg]).to_numpy())
                for ten, q in ((sg + '_rieng', q_rieng), (sg + '_chung', q_chung)):
                    if q is None:
                        continue
                    ok = np.isfinite(m[sg].to_numpy())
                    if ok.any():
                        tich[s][ten].append((m['t'].to_numpy()[ok], m['y'].to_numpy()[ok], m[sg].to_numpy()[ok][:, None] * q[None, :]))
        T += HOC_HAR * NGAY
    ra = {}
    for s in bang:
        ds = {b: tich[s][b] for b in BIEN_THE}
        chung_t = None                                                            # chi cham tren cac moc ma CA 4 bien the deu co du bao
        for b in BIEN_THE:
            tt = set(np.concatenate([x[0] for x in ds[b]]).tolist()) if ds[b] else set()
            chung_t = tt if chung_t is None else chung_t & tt
        ra[s] = {b: _do(ds[b], chung_t) for b in BIEN_THE} if chung_t else {}
    gop = {}
    for b in BIEN_THE:
        co = [ra[s][b] for s in ra if ra[s].get(b)]
        nn = sum(x['n'] for x in co)
        gop[b] = {k: (nn if k == 'n' else sum(x[k] * x['n'] for x in co) / nn) for k in ('n', 'hit70', 'hit90', 'is70', 'is90')} if nn else None
    ra['TAT_CA'] = gop
    return ra


def _do(ds, chung_t):
    t = np.concatenate([x[0] for x in ds])
    y = np.concatenate([x[1] for x in ds])
    q = np.vstack([x[2] for x in ds])
    ok = np.isin(t, list(chung_t))
    y, q = y[ok], q[ok]
    return dict(n=int(len(y)), hit70=float(((y >= q[:, 1]) & (y <= q[:, 2])).mean()), hit90=float(((y >= q[:, 0]) & (y <= q[:, 3])).mean()),
                is70=float(M.interval_score(q[:, 1], q[:, 2], y, 0.30)), is90=float(M.interval_score(q[:, 0], q[:, 3], y, 0.10)))


def ket_luan(kq):
    """kq = {khung: cham(...)} -> bang tong hop: moi khung x bien the: so coin thang / tong, quyet dinh tren so gop."""
    out = {}
    for khung, r in kq.items():
        dong = {}
        for b in BIEN_THE[1:]:
            thang = [s for s, x in r.items() if s != 'TAT_CA' and x.get(b) and x.get('garch_rieng') and quyet_dinh(x['garch_rieng'], x[b], khung)['thang']]
            so = [s for s, x in r.items() if s != 'TAT_CA' and x.get(b) and x.get('garch_rieng')]
            g = r['TAT_CA']
            qd = quyet_dinh(g['garch_rieng'], g[b], khung) if g.get('garch_rieng') and g.get(b) else dict(thang=False, ly_do='thiếu số đo')
            dong[b] = dict(coin_thang=len(thang), so_coin=len(so), gop_thang=qd['thang'], ly_do=qd['ly_do'],
                           is_ty=((g[b]['is70'] + g[b]['is90']) / (g['garch_rieng']['is70'] + g['garch_rieng']['is90'])) if g.get(b) and g.get('garch_rieng') else None)
        out[khung] = dong
    return out


def chay(coins, goc=None, db_path=None, ngay=1095, in_ra=print):
    goc = goc or GOC
    db_path = db_path or os.path.join(goc, 'data', 'btc.sqlite')
    bang, thieu = {k: {} for k in KHUNG}, []
    for i, s in enumerate(coins, 1):
        t0 = time.time()
        df = doc_gia(db_path, s, ngay)
        x = tinh_coin(df, ngay) if df is not None else None
        if not x:
            thieu.append(s)
        else:
            for k, d in x.items():
                bang[k][s] = d
        in_ra('%d/%d %s %s (%.0fs)' % (i, len(coins), s, 'thieu lich su' if not x else ','.join(x), time.time() - t0))
    kq = {k: cham(b, k) for k, b in bang.items() if b}
    d = dict(tao_luc=int(time.time() * 1000), ngay=ngay, coins=[s for s in coins if s not in thieu], thieu=thieu, ten=TEN, khung=kq, ket_luan=ket_luan(kq),
             ghi_chu='Thử nghiệm trên vùng nền (không trộn IV, không học máy). Chỉ thay mô hình đang chạy khi challenger thắng theo quy tắc champion / challenger và anh duyệt.')
    p = os.path.join(goc, 'reports', 'r5', 'ket_qua.json')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tam', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(p + '.tam', p)
    return d


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass
    if '--coin' in argv:
        coins = [s.strip().upper() for s in argv[argv.index('--coin') + 1].split(',') if s.strip()]
    else:
        with open(os.path.join(GOC, 'data', 'universe.json'), encoding='utf-8') as f:
            coins = [c['symbol'] for c in json.load(f)['coins']]
    d = chay(coins, ngay=int(argv[argv.index('--ngay') + 1]) if '--ngay' in argv else 1095)
    for k, r in d['ket_luan'].items():
        print(k, {b: '%d/%d coin, gop %s (IS x%.3f)' % (x['coin_thang'], x['so_coin'], 'THANG' if x['gop_thang'] else 'khong', x['is_ty'] or 0) for b, x in r.items()})
    return 0


if __name__ == '__main__':
    sys.exit(main())
