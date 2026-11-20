# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - MO PHONG QUY TAC VAO / RA TREN DU LIEU QUA KHU (P5, 20/11/2026)

Chi DOC data\btc.sqlite (nen 1 gio, mo che do chi doc). Khong noi san, khong dat lenh. Chi mua (spot), khong ban khong.
Khong nhin truoc:
  - quyet dinh tai GIA DONG CUA nen t chi dung du lieu <= t; khop lenh o GIA MO nen t+1 (+ truot gia + phi);
  - "vung 70/90%" cua khung H tai t = vung lap tu luc t-H: gia dong t-H x phan vi loi suat H gio trong 90 ngay
    truoc t-H (cung kieu mo hinh nen - lich su du bao that chi moi vai gio nen khong dung duoc);
  - cat lo / chot loi trong nen: neu ca hai cung cham trong 1 nen -> coi nhu cat lo truoc (than trong).
Luon so voi "mua roi giu" va voi vao lenh NGAU NHIEN cung tan suat (de biet ket qua co phai may man).
Chay: .venv\Scripts\python.exe lavita_mo_phong.py < cau_hinh.json   (in JSON ket qua)
      .venv\Scripts\python.exe lavita_mo_phong.py --tu_kiem          (du lieu gia, kiem khong nhin truoc)
Tham khao, khong phai khuyen nghi dau tu.
"""
import json, math, os, re, sqlite3, sys

import numpy as np
import pandas as pd

GOC = os.path.dirname(os.path.abspath(__file__))
GIO = 3600000
CUA_SO_VUNG = 90 * 24          # so gio loi suat dung de uoc luong vung (90 ngay)
VAO = {
    'ngoai_vung_duoi': 'Giá đóng cửa dưới cạnh dưới vùng (mua khi rơi quá sâu)',
    'ngoai_vung_tren': 'Giá đóng cửa trên cạnh trên vùng (mua theo đà)',
    'pha_dinh': 'Giá đóng cửa vượt đỉnh N giờ trước (phá mốc lên)',
    'giam_manh': 'Giảm ≥ X% trong N giờ (bắt đáy)',
    'tren_tb': 'Giá cắt lên đường trung bình N giờ',
}
KHUNG_VUNG = {1: '1 giờ', 4: '4 giờ', 8: '8 giờ', 24: '1 ngày', 168: '1 tuần'}


def _so(d, k, mac, lo, hi, nguyen=False):
    v = d.get(k, mac)
    if v in (None, ''):
        v = mac
    try:
        v = float(v)
    except (TypeError, ValueError):
        raise ValueError('Ô "%s" phải là số' % k)
    if not (lo <= v <= hi) or math.isnan(v):
        raise ValueError('Ô "%s" phải trong khoảng %s – %s' % (k, lo, hi))
    return int(round(v)) if nguyen else v


def chuan_hoa(d):
    """Kiem + chuan hoa cau hinh quy tac (dung chung cho giao dien). Loi -> ValueError tieng Viet."""
    coin = str(d.get('coin') or 'BTCUSDT').upper().strip()
    if not re.fullmatch(r'[A-Z0-9]{2,20}USDT', coin):
        raise ValueError('Coin dạng BTCUSDT')
    vao = d.get('vao') or 'ngoai_vung_duoi'
    if vao not in VAO:
        raise ValueError('Điều kiện vào không hợp lệ')
    ch = dict(coin=coin, vao=vao,
              ngay=_so(d, 'ngay', 365, 30, 3000, True),
              vung_khung=_so(d, 'vung_khung', 24, 1, 168, True),
              vung=_so(d, 'vung', 90, 70, 90, True),
              vao_n=_so(d, 'vao_n', 24, 2, 2160, True),
              vao_pct=_so(d, 'vao_pct', 10, 0.5, 90),
              loc_tb=_so(d, 'loc_tb', 0, 0, 2160, True),
              ra_giu=_so(d, 'ra_giu', 72, 1, 2160, True),
              ra_cat_lo=_so(d, 'ra_cat_lo', 0, 0, 90),
              ra_chot_loi=_so(d, 'ra_chot_loi', 0, 0, 1000),
              ra_tb=_so(d, 'ra_tb', 0, 0, 2160, True),
              ra_day=_so(d, 'ra_day', 0, 0, 2160, True),
              phi=_so(d, 'phi', 0.1, 0, 2),
              truot=_so(d, 'truot', 0.05, 0, 2),
              ngau_nhien=_so(d, 'ngau_nhien', 200, 0, 1000, True))
    if ch['vung_khung'] not in KHUNG_VUNG:
        raise ValueError('Khung vùng: 1, 4, 8, 24 hoặc 168 giờ')
    if ch['vung'] not in (70, 90):
        raise ValueError('Vùng 70 hoặc 90')
    return ch


def doc_nen(db_path, coin, ngay, them_gio):
    """Nen 1 gio (chi doc): ngay can mo phong + them_gio de khoi dong chi bao. -> DataFrame t, o, h, l, c."""
    if not os.path.isfile(db_path):
        raise ValueError('Chưa có dữ liệu (data\\btc.sqlite)')
    c = sqlite3.connect('file:%s?mode=ro' % db_path.replace('\\', '/'), uri=True, timeout=10)
    try:
        m = c.execute("SELECT MAX(open_time) FROM klines WHERE symbol=? AND interval='1h'", (coin,)).fetchone()[0]
        if m is None:
            raise ValueError('Không có nến 1 giờ của ' + coin)
        tu = m - (ngay * 24 + them_gio) * GIO
        df = pd.read_sql_query("SELECT open_time t, open o, high h, low l, close c FROM klines WHERE symbol=? AND interval='1h' "
                               "AND open_time>=? ORDER BY open_time", c, params=(coin, tu))
    finally:
        c.close()
    return df


def chi_bao(df, ch):
    """Tin hieu vao / ra (bool, tai gia dong cua nen t, chi dung du lieu <= t)."""
    c, h, l = df['c'], df['h'], df['l']
    n = ch['vao_n']
    vao = ch['vao']
    if vao in ('ngoai_vung_duoi', 'ngoai_vung_tren'):
        H = ch['vung_khung']
        a = (100 - ch['vung']) / 200.0
        r = np.log(c / c.shift(H))                                   # loi suat H gio ket thuc o t (biet tai t)
        q_lo = r.rolling(CUA_SO_VUNG, min_periods=CUA_SO_VUNG // 3).quantile(a)
        q_hi = r.rolling(CUA_SO_VUNG, min_periods=CUA_SO_VUNG // 3).quantile(1 - a)
        duoi = c.shift(H) * np.exp(q_lo.shift(H))                    # vung lap luc t-H, dung du lieu <= t-H
        tren = c.shift(H) * np.exp(q_hi.shift(H))
        sig = (c < duoi) if vao == 'ngoai_vung_duoi' else (c > tren)
    elif vao == 'pha_dinh':
        sig = c > h.shift(1).rolling(n, min_periods=n).max()
    elif vao == 'giam_manh':
        sig = (c / c.shift(n) - 1) <= -ch['vao_pct'] / 100.0
    else:                                                            # tren_tb: cat len
        ma = c.rolling(n, min_periods=n).mean()
        sig = (c > ma) & (c.shift(1) <= ma.shift(1))
    if ch['loc_tb']:
        sig = sig & (c > c.rolling(ch['loc_tb'], min_periods=ch['loc_tb']).mean())
    ra = pd.Series(False, index=df.index)
    if ch['ra_tb']:
        ra = ra | (c < c.rolling(ch['ra_tb'], min_periods=ch['ra_tb']).mean())
    if ch['ra_day']:
        ra = ra | (c < l.shift(1).rolling(ch['ra_day'], min_periods=ch['ra_day']).min())
    return sig.fillna(False).to_numpy(bool), ra.fillna(False).to_numpy(bool)


def chay_lenh(o, h, l, c, sig, ra, bd, ch):
    """Mo phong lenh khong chong nhau tu chi so bd. -> (ds lenh, duong von theo nen tu bd, so nen dung ngoai)."""
    n = len(c)
    phi, tr = ch['phi'] / 100.0, ch['truot'] / 100.0
    sl, tp, giu = ch['ra_cat_lo'] / 100.0, ch['ra_chot_loi'] / 100.0, ch['ra_giu']
    von = np.ones(n - bd)
    lenh = []
    t, eq, ngoai = bd, 1.0, 0
    cho = np.flatnonzero(sig[bd:n - 1]) + bd
    k = 0
    while k < len(cho):
        t = cho[k]
        e = t + 1
        p_vao = o[e] * (1 + tr)
        cuoi = min(n - 1, e + giu - 1)
        sl_gia = p_vao * (1 - sl) if sl else None
        tp_gia = p_vao * (1 + tp) if tp else None
        ung = []                                                     # (nen, thu tu uu tien, gia ra, ly do, nen khop)
        if sl_gia is not None:
            j = np.flatnonzero(l[e:cuoi + 1] <= sl_gia)
            if len(j):
                j = e + j[0]
                ung.append((j, 0, min(o[j], sl_gia), 'cắt lỗ', j))
        if tp_gia is not None:
            j = np.flatnonzero(h[e:cuoi + 1] >= tp_gia)
            if len(j):
                j = e + j[0]
                ung.append((j, 1, max(o[j], tp_gia), 'chốt lời', j))
        j = np.flatnonzero(ra[e:cuoi + 1])
        if len(j):
            j = e + j[0]
            if j + 1 < n:
                ung.append((j, 2, o[j + 1], 'tín hiệu ra', j + 1))
            else:
                ung.append((j, 2, c[j], 'hết dữ liệu', j))
        mo = cuoi == n - 1 and cuoi - e + 1 < giu
        ung.append((cuoi, 3, c[cuoi], 'hết dữ liệu (còn mở)' if mo else 'hết thời gian giữ', cuoi))
        j, _, p_ra, ly_do, x = min(ung, key=lambda u: (u[0], u[1]))
        p_ra *= (1 - tr)
        lai = p_ra * (1 - phi) / (p_vao * (1 + phi)) - 1
        g0 = eq
        von[e - bd:x - bd] = g0 * c[e:x] * (1 - tr) * (1 - phi) / (p_vao * (1 + phi))
        eq = g0 * (1 + lai)
        von[x - bd:] = eq
        lenh.append(dict(vao=int(e), ra=int(x), p_vao=float(p_vao), p_ra=float(p_ra), lai=float(lai), ly_do=ly_do, mo=bool(mo and x == cuoi)))
        ngoai += x - e
        k = int(np.searchsorted(cho, x))                             # quyet dinh tiep theo: tu gia dong cua nen ra lenh (x > t)
    return lenh, von, ngoai


def sut_giam(v):
    if not len(v):
        return 0.0
    dinh = np.maximum.accumulate(v)
    return float(np.min(v / dinh - 1))


def tom_tat_lenh(lenh, von):
    if not lenh:
        return dict(so_lenh=0, lai=0.0, sut_giam=0.0, ty_le_thang=None, lai_tb=None, tot=None, xau=None)
    r = np.array([x['lai'] for x in lenh])
    return dict(so_lenh=len(lenh), lai=float(von[-1] - 1), sut_giam=sut_giam(von), ty_le_thang=float((r > 0).mean()),
                lai_tb=float(r.mean()), tot=float(r.max()), xau=float(r.min()))


def mo_phong(df, ch):
    """df nen 1 gio (da gom phan khoi dong). Mo phong ch['ngay'] ngay cuoi."""
    if len(df) < 200:
        raise ValueError('Quá ít dữ liệu nến 1 giờ (%d nến)' % len(df))
    o, h, l, c, t = (df[k].to_numpy(float) for k in ('o', 'h', 'l', 'c', 't'))
    t = df['t'].to_numpy(np.int64)
    bd = int(np.searchsorted(t, t[-1] - ch['ngay'] * 24 * GIO + GIO))
    sig, ra = chi_bao(df, ch)
    lenh, von, ngoai = chay_lenh(o, h, l, c, sig, ra, bd, ch)
    phi, tr = ch['phi'] / 100.0, ch['truot'] / 100.0
    p0 = o[bd] * (1 + tr) * (1 + phi)
    giu = c[bd:] * (1 - tr) * (1 - phi) / p0                         # mua roi giu (co phi + truot 2 dau)
    so_nen = len(c) - bd
    kq = tom_tat_lenh(lenh, von)
    kq.update(thoi_gian_cam=ngoai / max(1, so_nen))
    # chia doi giai doan: quy tac co on dinh khong?
    giua = bd + so_nen // 2
    nua = []
    for a, b in ((bd, giua), (giua, len(c))):
        ds = [x for x in lenh if a <= x['vao'] < b]
        lai = float(np.prod([1 + x['lai'] for x in ds]) - 1) if ds else 0.0
        nua.append(dict(tu=int(t[a]), den=int(t[b - 1]), so_lenh=len(ds), lai=lai, giu=float(c[b - 1] / (o[a]) - 1)))
    # vao ngau nhien cung tan suat, cung cach ra -> phan vi cua quy tac
    nn = None
    if ch['ngau_nhien'] and lenh:
        p = len(lenh) / max(1, so_nen - ngoai)
        rng = np.random.default_rng(12345)
        ds_lai = []
        for _ in range(ch['ngau_nhien']):
            s2 = np.zeros(len(c), bool)
            s2[bd:] = rng.random(so_nen) < p
            l2, v2, _ = chay_lenh(o, h, l, c, s2, ra, bd, ch)
            ds_lai.append(float(v2[-1] - 1) if l2 else 0.0)
        ds_lai = np.array(ds_lai)
        nn = dict(so_lan=len(ds_lai), trung_vi=float(np.median(ds_lai)), p10=float(np.quantile(ds_lai, .1)),
                  p90=float(np.quantile(ds_lai, .9)), phan_vi=float((ds_lai < kq['lai']).mean() + 0.5 * (ds_lai == kq['lai']).mean()))
    buoc = max(1, so_nen // 300)
    idx = list(range(0, so_nen, buoc)) + ([so_nen - 1] if (so_nen - 1) % buoc else [])
    duong = [[int(t[bd + i] + GIO), round(float(von[i]), 5), round(float(giu[i]), 5)] for i in idx]
    canh_bao = []
    if kq['so_lenh'] < 30:
        canh_bao.append('Chỉ %d lệnh – quá ít để tin, kết quả có thể do vài lệnh may.' % kq['so_lenh'])
    if nn and nn['phan_vi'] < 0.95:
        canh_bao.append('Quy tắc chỉ hơn %.0f%% số lần vào lệnh ngẫu nhiên cùng tần suất – chưa chứng minh được hơn may rủi (cần ≥ 95%%).' % (nn['phan_vi'] * 100))
    if kq['so_lenh'] and kq['lai'] <= float(giu[-1] - 1):
        canh_bao.append('Thua "mua rồi giữ" trong cùng giai đoạn.')
    if len(lenh) >= 4 and (nua[0]['lai'] > 0) != (nua[1]['lai'] > 0):
        canh_bao.append('Hai nửa giai đoạn cho kết quả trái chiều – quy tắc không ổn định.')
    return dict(co=True, cau_hinh=ch, ten_vao=VAO[ch['vao']], tu=int(t[bd]), den=int(t[-1] + GIO), so_nen=so_nen,
                quy_tac=kq, mua_giu=dict(lai=float(giu[-1] - 1), sut_giam=sut_giam(giu)), nua=nua, ngau_nhien=nn,
                duong=duong, canh_bao=canh_bao,
                lenh=[dict(x, vao=int(t[x['vao']]), ra=int(t[x['ra']])) for x in lenh[-60:]])


def chay(d, db_path=None):
    ch = chuan_hoa(d)
    them = CUA_SO_VUNG + 2 * max(ch['vung_khung'], ch['vao_n'], ch['loc_tb'], ch['ra_tb'], ch['ra_day']) + 48
    df = doc_nen(db_path or os.path.join(GOC, 'data', 'btc.sqlite'), ch['coin'], ch['ngay'], them)
    return mo_phong(df, ch)


# ---------------- tu kiem (du lieu gia, khong can mang) ----------------
def _gia(n=6000, seed=1):
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) * (1 + rng.uniform(0, 0.004, n))
    l = np.minimum(o, c) * (1 - rng.uniform(0, 0.004, n))
    return pd.DataFrame(dict(t=np.arange(n, dtype=np.int64) * GIO + 1700000000000 // GIO * GIO, o=o, h=h, l=l, c=c))


def tu_kiem():
    ok = True

    def kiem(dk, ten):
        nonlocal ok
        print(('  DAT  ' if dk else '  LOI  ') + ten)
        ok = ok and bool(dk)
    df = _gia()
    for vao in VAO:
        ch = chuan_hoa(dict(vao=vao, ngay=150, vao_n=24, ra_giu=48, ra_cat_lo=3, ra_chot_loi=5, ra_tb=48, ngau_nhien=20))
        s1, r1 = chi_bao(df, ch)
        df2 = df.copy()
        cat = 4000
        df2.loc[cat:, ['o', 'h', 'l', 'c']] *= 1.5                    # sua gia tuong lai
        s2, r2 = chi_bao(df2, ch)
        kiem((s1[:cat] == s2[:cat]).all() and (r1[:cat] == r2[:cat]).all(), 'không nhìn trước: tín hiệu %s trước nến %d không đổi khi sửa giá sau đó' % (vao, cat))
        kq = mo_phong(df, ch)
        kiem(kq['quy_tac']['so_lenh'] > 0, '%s: có lệnh (%d)' % (vao, kq['quy_tac']['so_lenh']))
        kiem(all(x['ra'] >= x['vao'] for x in kq['lenh']), '%s: lệnh ra sau khi vào' % vao)
    # 1 lenh tay: giu 3 gio, khong phi
    df = pd.DataFrame(dict(t=np.arange(10, dtype=np.int64) * GIO, o=[10, 10, 11, 12, 13, 14, 15, 16, 17, 18.],
                           h=[10, 11, 12, 13, 14, 15, 16, 17, 18, 19.], l=[10, 10, 11, 12, 13, 14, 15, 16, 17, 18.], c=[10, 11, 12, 13, 14, 15, 16, 17, 18, 19.]))
    ch = chuan_hoa(dict(ra_giu=3, phi=0, truot=0))
    sig = np.zeros(10, bool)
    sig[1] = True
    lenh, von, _ = chay_lenh(*(df[k].to_numpy(float) for k in 'ohlc'), sig, np.zeros(10, bool), 0, ch)
    kiem(len(lenh) == 1 and lenh[0]['p_vao'] == 11 and lenh[0]['p_ra'] == 14 and abs(von[-1] - 14 / 11) < 1e-9, 'vào giá mở nến sau, ra giá đóng sau 3 giờ: 11 → 14')
    ch = chuan_hoa(dict(ra_giu=3, phi=0.1, truot=0))
    lenh, _, _ = chay_lenh(*(df[k].to_numpy(float) for k in 'ohlc'), sig, np.zeros(10, bool), 0, ch)
    kiem(abs(lenh[0]['lai'] - (14 * 0.999 / (11 * 1.001) - 1)) < 1e-12, 'phí 0,1% mỗi chiều được trừ')
    ch = chuan_hoa(dict(ra_giu=5, ra_cat_lo=5, ra_chot_loi=5, phi=0, truot=0))
    df.loc[3, 'l'] = 10                                              # nen 3 cham ca cat lo lan chot loi
    lenh, _, _ = chay_lenh(*(df[k].to_numpy(float) for k in 'ohlc'), sig, np.zeros(10, bool), 0, ch)
    kiem(lenh[0]['ly_do'] == 'chốt lời' and lenh[0]['ra'] == 2, 'chốt lời 5%% ở nến 2 (%s)' % lenh[0]['ly_do'])
    df.loc[2, 'l'] = 10
    lenh, _, _ = chay_lenh(*(df[k].to_numpy(float) for k in 'ohlc'), sig, np.zeros(10, bool), 0, ch)
    kiem(lenh[0]['ly_do'] == 'cắt lỗ', 'cùng nến chạm cả cắt lỗ và chốt lời → tính cắt lỗ (thận trọng)')
    try:
        chuan_hoa(dict(coin="BTC';--"))
        kiem(False, 'chặn coin sai dạng')
    except ValueError:
        kiem(True, 'chặn coin sai dạng')
    print('TU KIEM DAT' if ok else 'TU KIEM CO LOI')
    return ok


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass
    if '--tu_kiem' in argv:
        return 0 if tu_kiem() else 1
    try:
        d = json.loads(sys.stdin.read() or '{}')
        db = argv[argv.index('--db') + 1] if '--db' in argv else None
        kq = chay(d, db)
    except ValueError as e:
        kq = dict(co=False, loi=str(e))
    sys.stdout.write(json.dumps(kq, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
