# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - RUT CHIEN LUOC TU CAC BAO CAO (01/01/2027).

Moi dieu bao cao hay noi ("coin manh hon BTC", "gia vuot vung", "BTC dang tang"...) duoc doi thanh 1 quy tac roi thu tren nen 1 gio trong
data\btc.sqlite. Chia 2 giai doan truoc / tu 01/01/2025; quy tac chi "dat" khi dat o CA HAI. Phi + truot gia 0,1% moi chieu.
Danh sach coin la coin dang theo doi hom nay nen altcoin co thien lech song sot (ket qua dep hon that).
Ket qua: reports\nghien_cuu\rut_chien_luoc.json (trang Bao cao gio & ngay doc). Mo ta qua khu, khong khuyen nghi.
Chay (can numpy, pandas): .venv\Scripts\python.exe -X utf8 lavita\nghien_cuu\lavita_rut_chien_luoc.py
"""
import json, os, sqlite3, sys, time

import numpy as np
import pandas as pd

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RA = os.path.join(GOC, 'reports', 'nghien_cuu', 'rut_chien_luoc.json')
PHI, H = 0.001, 3600000
CAT = pd.Timestamp('2025-01-01')
GD = (('Trước 2025', lambda s: s[s.index < CAT]), ('Từ 2025', lambda s: s[s.index >= CAT]))
BTC, BO = 'BTCUSDT', ('UUSDT',)              # UUSDT: stablecoin


def doc(db):
    c = sqlite3.connect('file:%s?mode=ro' % db.replace('\\', '/'), uri=True)
    try:
        k = pd.read_sql("select symbol,open_time t,close from klines where interval='1h'", c)
    finally:
        c.close()
    P = k.pivot(index='t', columns='symbol', values='close').sort_index()
    P = P.reindex(range(int(P.index[0]), int(P.index[-1]) + H, H)).astype(float)
    P.index = pd.to_datetime(P.index, unit='ms') + pd.Timedelta(hours=1)          # moc = luc nen dong (UTC)
    return P.drop(columns=[x for x in BO if x in P])


def khoang(x, khoi, lan=2000):
    """(n, trung binh, can duoi, can tren 95%) - boc mau lai theo khoi vi cac ngay lien nhau khong doc lap."""
    x = np.asarray(x, float)
    x, rng = x[~np.isnan(x)], np.random.default_rng(1)
    n = len(x)
    if n < 20:
        return n, None, None, None
    i = (rng.integers(0, n, (lan, -(-n // khoi)))[:, :, None] + np.arange(khoi)) % n
    b = x[i.reshape(lan, -1)[:, :n]].mean(1)
    return n, float(x.mean()), float(np.quantile(b, .025)), float(np.quantile(b, .975))


def su_kien(s, khoi):
    ra = []
    for ten, f in GD:
        n, tb, a, b = khoang(f(s), khoi)
        ra.append(dict(gd=ten, n=n, tb=tb, duoi=a, tren=b))
    return ra, all(x['duoi'] is not None and x['duoi'] > 0 for x in ra)


def lai_sut(x):
    v = (1 + x).cumprod()
    return float(v.iloc[-1] - 1), float((v / v.cummax().clip(lower=1) - 1).min())


def tren_tb(D, N):
    """-> (loi nhuan ngay khi chi giu luc gia dong tren trung binh N ngay, loi nhuan giu suot). Tin hieu hom truoc ap cho hom sau."""
    r = D.pct_change()
    v = (D > D.rolling(N).mean()).astype(float)
    return tuple(x.iloc[201:].fillna(0) for x in (v.shift(1) * r - v.diff().abs().shift(1) * PHI, r))


def loc_xu_huong(P, N=50):
    B = P[BTC].ffill()
    so, dat = [], True
    for ten, f in GD:
        k = [(lai_sut(f(x)), lai_sut(f(r))) for x, r in (tren_tb(B[B.index.hour == g], N) for g in range(0, 24, 3))]
        nhe = sum(a[1] > b[1] for a, b in k)
        dat &= nhe >= 6
        so.append(dict(gd=ten, lai=float(np.median([a[0] for a, _ in k])), sut=float(np.median([a[1] for a, _ in k])),
                       lai_giu=float(np.median([b[0] for _, b in k])), sut_giu=float(np.median([b[1] for _, b in k])), nhe=nhe, gio=len(k)))
    coin = []
    for s in P:
        D = P[s][P.index.hour == 0].dropna()
        if s != BTC and len(D) >= 900:
            x, r = (GD[1][1](z) for z in tren_tb(D, N))
            coin.append((*lai_sut(x), *lai_sut(r)))
    c = np.array(coin) if coin else np.empty((0, 4))
    return so, dat, dict(n=len(c), nhe=int((c[:, 1] > c[:, 3]).sum()), co_lai=int((c[:, 0] > 0).sum())) if len(c) else None


def lam(P):
    ngay = P.index[P.index.hour == 0]
    R = {h: P / P.shift(h) - 1 for h in (1, 4, 24, 168, 720)}
    manh = None
    for r in R.values():
        d = r.gt(r[BTC], axis=0) & r.notna()
        manh = d if manh is None else manh & d
    manh[BTC] = False
    ds = []

    def them(ma, ten, tu, s, khoi):
        so, dat = su_kien(s, khoi)
        ds.append(dict(ma=ma, ten=ten, tu=tu, kieu='su_kien', so=so, ket='dat' if dat else 'khong'))
    so, dat, coin = loc_xu_huong(P)
    ds.append(dict(ma='ma50', ten='Chỉ giữ BTC khi giá đóng ngày trên trung bình 50 ngày', tu='Mục xu hướng', kieu='loc', so=so, coin=coin, ket='loc' if dat else 'khong'))
    for w, ten in ((24, '24 giờ'), (168, '7 ngày')):
        f = P.shift(-w) / P - 1
        s = f.sub(f[BTC], axis=0).where(manh).mean(axis=1).loc[ngay] - 2 * PHI
        them('manh%d' % w, 'Mua nhóm mạnh hơn BTC ở cả 5 khung, giữ %s (so với BTC)' % ten, 'Báo cáo giờ', s, 5 * w // 24)
    B = P[BTC].ffill()
    f24, sg = (B.shift(-24) / B - 1).loc[ngay], B.pct_change().rolling(720).std() * 24 ** .5
    z = ((B / B.shift(24) - 1) / sg.shift(24)).loc[ngay]
    them('vuot', 'Mua theo khi BTC vượt lên khỏi vùng 90% của 24 giờ', 'Cảnh báo phá vùng', f24[z > 1.64] - 2 * PHI, 1)
    them('thung', 'Bán theo khi BTC thủng xuống dưới vùng 90% của 24 giờ', 'Cảnh báo phá vùng', -f24[z < -1.64] - 2 * PHI, 1)
    them('bat_day', 'Mua ngược khi BTC thủng xuống dưới vùng 90% của 24 giờ', 'Cảnh báo phá vùng', f24[z < -1.64] - 2 * PHI, 1)
    r24 = (B / B.shift(24) - 1).loc[ngay]
    them('theo24', 'Đi theo chiều 24 giờ vừa qua của BTC', 'Báo cáo ngày', np.sign(r24) * f24 - 2 * PHI, 5)
    return ds


def main():
    P = doc(os.path.join(GOC, 'data', 'btc.sqlite'))
    kq = dict(luc=int(time.time() * 1000), tu=str(P.index[0].date()), den=str(P.index[-1].date()), so_coin=P.shape[1], phi=PHI, ds=lam(P))
    os.makedirs(os.path.dirname(RA), exist_ok=True)
    with open(RA, 'w', encoding='utf-8') as f:
        json.dump(kq, f, ensure_ascii=False, indent=1)
    print(json.dumps(kq, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
