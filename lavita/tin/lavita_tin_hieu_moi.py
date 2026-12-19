# -*- coding: utf-8 -*-
r"""LAVITA N6 (19/12/2026) - DO TIN HIEU 30 PHUT VUA QUA cho 36 chien luoc BTC cua /chienluoc (cung ham tin hieu, cung so thu tu):
  1-6   trong ngay: nen 15 phut (duoi nen_ngan.sqlite + nen moi Binance) -> lavita_trong_ngay.tin_hieu
  7-33  quy tac vai ngay: nen 1 gio (btc.sqlite + nen moi Binance) -> lavita_mo_phong.chi_bao (sig tai gia dong)
  34-36 giu 3 ngay: moc 4 gio, BTC 30 ngay + long/short -> lavita_chien_luoc_giai_doan.tin_hieu_ls
"Co tin hieu" = co nen DA DONG trong (bay_gio - 30 phut, bay_gio] thoa dieu kien vao lenh. Khong xet chien luoc dang giu lenh truoc hay chua
(mo phong chi nhan 1 lenh mot luc) -> ghi ro "tin hieu", khong phai "lenh". Nen moi lay tu API cong khai Binance (spot, nhu du lieu trong may);
mat mang -> chi dung du lieu trong may (co the tre). Khong khuyen mua / ban.
"""
import json, os, sqlite3, sys, time, urllib.request

import numpy as np
import pandas as pd

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for p in (GOC, os.path.join(GOC, 'giao_dien')):
    if p not in sys.path:
        sys.path.insert(0, p)
CUA_SO = 30 * 60000
MS = {'15m': 900000, '1h': 3600000}
API = ('https://api.binance.com', 'https://data-api.binance.vision')


def nen_binance(khung, so=1000, bay_gio=None, _mo=None):
    """Nen BTCUSDT spot DA DONG gan nhat -> DataFrame t, o, h, l, c, v (rong neu loi mang)."""
    bay_gio = bay_gio or int(time.time() * 1000)
    for g in API:
        try:
            with (_mo or urllib.request.urlopen)('%s/api/v3/klines?symbol=BTCUSDT&interval=%s&limit=%d' % (g, khung, so), timeout=15) as r:
                a = json.loads(r.read().decode('utf-8'))
            d = pd.DataFrame([[int(x[0]), float(x[1]), float(x[2]), float(x[3]), float(x[4]), float(x[5])] for x in a], columns=['t', 'o', 'h', 'l', 'c', 'v'])
            return d[d.t + MS[khung] <= bay_gio].reset_index(drop=True)
        except Exception:                                                   # noqa: BLE001 - thu dia chi du phong
            continue
    return pd.DataFrame(columns=['t', 'o', 'h', 'l', 'c', 'v'])


def _db_nen(p, khung, so):
    if not os.path.isfile(p):
        return pd.DataFrame(columns=['t', 'o', 'h', 'l', 'c', 'v'])
    c = sqlite3.connect('file:%s?mode=ro' % p.replace('\\', '/'), uri=True, timeout=30)
    try:
        r = c.execute("SELECT open_time, open, high, low, close, volume FROM klines WHERE symbol='BTCUSDT' AND interval=? ORDER BY open_time DESC LIMIT ?", (khung, so)).fetchall()
    finally:
        c.close()
    return pd.DataFrame(r[::-1], columns=['t', 'o', 'h', 'l', 'c', 'v'])


def ghep(cu, moi, khung_ms=None):
    """Noi nen trong may voi nen moi; neu giua hai phan co khoang trong (may chua tai) -> chi dung nen moi (tranh chi bao tinh qua cho dut)."""
    if len(cu) and len(moi) and khung_ms and int(cu.t.max()) + khung_ms < int(moi.t.min()):
        cu = cu.iloc[0:0]
    d = pd.concat([cu, moi], ignore_index=True) if len(moi) else cu
    d = d.astype(dict(t='int64', o=float, h=float, l=float, c=float, v=float))
    return d.drop_duplicates('t', keep='last').sort_values('t').reset_index(drop=True)


def _trong(t_dong, bay_gio):
    return (t_dong > bay_gio - CUA_SO) & (t_dong <= bay_gio)


def quet(goc=None, bay_gio=None, _nen=None):
    """-> dict(luc, tu, ds={so: dict(dat, luc=[ms dong nen], chieu=[+1/-1], gia=[gia dong])}, loi=[...], nguon={khung: ms nen cuoi})."""
    from lavita.nghien_cuu import lavita_trong_ngay as TN
    from lavita.nghien_cuu import lavita_chien_luoc_giai_doan as GD
    import lavita_mo_phong as MP
    from lavita.quyet_dinh import lavita_chien_luoc as CL
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    db = os.path.join(goc, 'data', 'btc.sqlite')
    lay = _nen or (lambda k, so: nen_binance(k, so, bay_gio))
    ra = dict(luc=bay_gio, tu=bay_gio - CUA_SO, ds={}, loi=[], nguon={})

    def ghi(so, i, t_dong, chieu, gia):
        m = _trong(t_dong[i], bay_gio)
        k = np.asarray(i)[m]
        ra['ds'][so] = dict(dat=bool(len(k)), luc=[int(x) for x in t_dong[i][m]], chieu=[int(x) for x in np.asarray(chieu)[m]], gia=[float(gia[x]) for x in k])
    # ---- 1-6: 15 phut
    try:
        d = ghep(_db_nen(os.path.join(goc, 'data', 'nen_ngan.sqlite'), '15m', 3000), lay('15m', 1000), MS['15m'])
        d = d[d.t + MS['15m'] <= bay_gio].reset_index(drop=True)
        ra['nguon']['15m'] = int(d.t.iloc[-1]) + MS['15m'] if len(d) else None
        if len(d) < 300:
            raise ValueError('thiếu nến 15 phút')
        cb = TN.chi_bao(d)
        td = d.t.values + MS['15m']
        for so, (ma, _) in enumerate(TN.MO_HINH, 1):
            s = TN.tin_hieu(ma, d, cb, MS['15m'])
            ghi(so, np.array([x[0] for x in s], dtype=np.int64), td, [x[1] for x in s], d.c.values)
    except Exception as e:                                                   # noqa: BLE001
        ra['loi'].append('trong ngày (1–6): %s' % e)
    # ---- 7-36: 1 gio
    try:
        g = ghep(_db_nen(db, '1h', MP.CUA_SO_VUNG + 2 * 168 + 400), lay('1h', 1000), MS['1h'])
        g = g[g.t + MS['1h'] <= bay_gio].reset_index(drop=True)
        ra['nguon']['1h'] = int(g.t.iloc[-1]) + MS['1h'] if len(g) else None
        if len(g) < 500:
            raise ValueError('thiếu nến 1 giờ')
        td = g.t.values + MS['1h']
        for so, r in enumerate(CL.QUY_TAC, 7):
            sig, _ = MP.chi_bao(g, MP.chuan_hoa(dict(r, coin='BTCUSDT', ngau_nhien=0)))
            i = np.where(sig)[0]
            ghi(so, i, td, np.ones(len(i)), g.c.values)
        try:
            ngay = GD.bang_ngay(db)
            ls_ts, ls_v = GD.doc_ls(db)
            i, r30, ls = GD.tin_hieu_ls(g.t.values, ngay, ls_ts, ls_v)
            co = ~np.isnan(r30) & ~np.isnan(ls)
            with np.errstate(invalid='ignore'):
                for so, _, _, _, dk in GD.QUY_TAC_LS:
                    m = co & dk(r30, ls)
                    ghi(so, i[m], td, np.ones(int(m.sum())), g.c.values)
        except Exception as e:                                               # noqa: BLE001
            ra['loi'].append('long/short (34–36): %s' % e)
    except Exception as e:                                                   # noqa: BLE001
        ra['loi'].append('nến 1 giờ (7–36): %s' % e)
    return ra


def lenh_trong(goc=None, tu=None, den=None, bay_gio=None, _nen=None):
    """LENH cua 36 chien luoc co TIN HIEU (nen dong) trong [tu, den), mo phong dung cach thoat cua tung nhom toi bay_gio.
    1 lenh mot luc TRONG khung (lenh mo tu truoc `tu` khong tinh). -> dict(tu, den, luc, ds={so: [lenh]}, loi, nguon);
    lenh = dict(t_th (ms dong nen tin hieu), t_vao, chieu, gia_vao, lai (sau phi; dang mo = tam tinh theo gia dong cuoi), dong (bool), t_ra, ly_do, nn = nguyen_nhan(...) vi sao thang / thua)."""
    from lavita.nghien_cuu import lavita_trong_ngay as TN
    from lavita.nghien_cuu import lavita_chien_luoc_giai_doan as GD
    import lavita_mo_phong as MP
    from lavita.quyet_dinh import lavita_chien_luoc as CL
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    db = os.path.join(goc, 'data', 'btc.sqlite')
    lay = _nen or (lambda k, so: nen_binance(k, so, bay_gio))
    ra = dict(tu=tu, den=den, luc=bay_gio, ds={}, loi=[], nguon={})

    def trong(t_dong):
        return (t_dong >= tu) & (t_dong < den)
    # ---- 1-6: 15 phut, cat lo / chot loi / giu toi da 1 ngay nhu lavita_trong_ngay
    try:
        d = ghep(_db_nen(os.path.join(goc, 'data', 'nen_ngan.sqlite'), '15m', 3000), lay('15m', 1000), MS['15m'])
        d = d[d.t + MS['15m'] <= bay_gio].reset_index(drop=True)
        ra['nguon']['15m'] = int(d.t.iloc[-1]) + MS['15m'] if len(d) else None
        if len(d) < 300:
            raise ValueError('thiếu nến 15 phút')
        cb = TN.chi_bao(d)
        o, h, l, c, t = d.o.values, d.h.values, d.l.values, d.c.values, d.t.values
        n, giu = len(c), int(86400000 // MS['15m'])
        for so, (ma, _) in enumerate(TN.MO_HINH, 1):
            s = [x for x in TN.tin_hieu(ma, d, cb, MS['15m']) if x[0] + 1 < n and x[2] > 0 and trong(t[x[0]] + MS['15m'])]
            ds = []
            if s:
                vao, ch, kc, sl, tp = TN._gia_lenh(o, s)
                ri, rp = TN.mo_phong(o, h, l, c, vao, ch, sl, tp, giu)
                ranh = -1
                for k in range(len(vao)):
                    if vao[k] - 1 <= ranh:
                        continue
                    ranh = ri[k] + TN.COOLDOWN
                    cham = (ch[k] > 0 and (l[ri[k]] <= sl[k] or (not np.isnan(tp[k]) and h[ri[k]] >= tp[k]))) or \
                           (ch[k] < 0 and (h[ri[k]] >= sl[k] or (not np.isnan(tp[k]) and l[ri[k]] <= tp[k])))
                    dong_ = bool(cham or vao[k] + giu - 1 <= n - 1)
                    ly = ('cắt lỗ' if (ch[k] > 0 and l[ri[k]] <= sl[k]) or (ch[k] < 0 and h[ri[k]] >= sl[k]) else 'chốt lời') if cham else ('hết 1 ngày' if dong_ else 'còn mở')
                    ds.append(dict(t_th=int(t[vao[k] - 1] + MS['15m']), t_vao=int(t[vao[k]]), chieu=int(ch[k]), gia_vao=float(o[vao[k]]),
                                   lai=float(ch[k] * (rp[k] / o[vao[k]] - 1) - TN.PHI), dong=dong_, t_ra=int(t[ri[k]] + MS['15m']), ly_do=ly))
                    ds[-1]['nn'] = nguyen_nhan(o, h, l, c, t, vao[k], ri[k], ch[k], ds[-1]['lai'], dong_, ly, MS['15m'])
            ra['ds'][so] = ds
    except Exception as e:                                                   # noqa: BLE001
        ra['loi'].append('trong ngày (1–6): %s' % e)
    # ---- 7-36: 1 gio
    try:
        g = ghep(_db_nen(db, '1h', MP.CUA_SO_VUNG + 2 * 168 + 400), lay('1h', 1000), MS['1h'])
        g = g[g.t + MS['1h'] <= bay_gio].reset_index(drop=True)
        ra['nguon']['1h'] = int(g.t.iloc[-1]) + MS['1h'] if len(g) else None
        if len(g) < 500:
            raise ValueError('thiếu nến 1 giờ')
        o, h, l, c, t = (g[k].values for k in ('o', 'h', 'l', 'c', 't'))
        w = trong(t + MS['1h'])
        for so, r in enumerate(CL.QUY_TAC, 7):
            chh = MP.chuan_hoa(dict(r, coin='BTCUSDT', ngau_nhien=0))
            sig, tin_ra = MP.chi_bao(g, chh)
            ds, _, _ = MP.chay_lenh(o, h, l, c, sig & w, tin_ra, 0, chh)
            ra['ds'][so] = [dict(t_th=int(t[z['vao'] - 1] + MS['1h']), t_vao=int(t[z['vao']]), chieu=1, gia_vao=float(z['p_vao']), lai=float(z['lai']),
                                 dong=not z['mo'], t_ra=int(t[z['ra']] + MS['1h']), ly_do=z['ly_do'],
                                 nn=nguyen_nhan(o, h, l, c, t, z['vao'], z['ra'], 1, float(z['lai']), not z['mo'], z['ly_do'], MS['1h'])) for z in ds]
        try:
            ngay = GD.bang_ngay(db)
            ls_ts, ls_v = GD.doc_ls(db)
            i, r30, ls = GD.tin_hieu_ls(t, ngay, ls_ts, ls_v)
            co = ~np.isnan(r30) & ~np.isnan(ls) & w[i]
            with np.errstate(invalid='ignore'):
                for so, _, _, _, dk in GD.QUY_TAC_LS:
                    ds, ranh = [], -1
                    for k in i[co & dk(r30, ls)]:
                        if k <= ranh or k + 1 >= len(c):
                            continue
                        het = k + GD.GIU_LS
                        dong_ = het < len(c)
                        kr = het if dong_ else len(c) - 1
                        ds.append(dict(t_th=int(t[k] + MS['1h']), t_vao=int(t[k + 1]), chieu=1, gia_vao=float(o[k + 1]), lai=float(c[kr] / o[k + 1] - 1 - GD.PHI_LS),
                                       dong=bool(dong_), t_ra=int(t[kr] + MS['1h']), ly_do='hết 3 ngày' if dong_ else 'còn mở'))
                        ds[-1]['nn'] = nguyen_nhan(o, h, l, c, t, k + 1, kr, 1, ds[-1]['lai'], bool(dong_), ds[-1]['ly_do'], MS['1h'])
                        ranh = het
                    ra['ds'][so] = ds
        except Exception as e:                                               # noqa: BLE001
            ra['loi'].append('long/short (34–36): %s' % e)
    except Exception as e:                                                   # noqa: BLE001
        ra['loi'].append('nến 1 giờ (7–36): %s' % e)
    return ra


SAI_HUONG = 0.0025          # lenh chua bao gio di dung huong qua 0,25% -> "sai huong ngay"
DUNG_HUONG = 0.005          # da co luc lai >= 0,5% roi moi thua -> "dung huong roi dao chieu"
LO_TAM_NHO = 0.003          # thang ma lo tam toi da < 0,3% -> "dung huong ngay"
XU_HUONG = 0.01             # BTC 24 gio truoc lenh doi >= 1% moi tinh la co xu huong


def _p(x):
    return ('%+.2f%%' % (x * 100)).replace('.', ',').replace('-', '−')


def _tg(gio):
    return ('%.0f phút' % (gio * 60)) if gio < 1 else ('%.0f giờ' % gio)


def nguyen_nhan(o, h, l, c, t, iv, ir, chieu, lai, dong_, ly_do, khung_ms):
    """Phan tich VI SAO lenh thang / thua tu duong gia (chi dung nen tu luc vao; nen sau luc ra chi de xem 'bi quet' / 'con chay tiep').
    iv, ir: chi so nen vao / nen ra. -> dict(nhan, cau=[...], mfe, mae, gio_mfe, gio_mae, r24, bd, sau)."""
    n = len(c)
    ir = max(iv, min(ir, n - 1))
    gv = float(o[iv])
    hh, ll = np.max(h[iv:ir + 1]), np.min(l[iv:ir + 1])
    mfe = (hh / gv - 1) if chieu > 0 else (1 - ll / gv)
    mae = (1 - ll / gv) if chieu > 0 else (hh / gv - 1)
    gio = khung_ms / 3600000.0
    k_mfe = int(np.argmax(h[iv:ir + 1] if chieu > 0 else -l[iv:ir + 1]))
    k_mae = int(np.argmax(-l[iv:ir + 1] if chieu > 0 else h[iv:ir + 1]))
    b24 = max(1, int(round(24 / gio)))
    r24 = float(c[iv - 1] / c[iv - 1 - b24] - 1) if iv - 1 - b24 >= 0 else float('nan')
    b7 = int(round(168 / gio))
    bt = (h[max(0, iv - b7):iv] - l[max(0, iv - b7):iv]) / c[max(0, iv - b7):iv]
    bl = (h[iv:ir + 1] - l[iv:ir + 1]) / c[iv:ir + 1]
    bd = float(np.mean(bl) / np.median(bt)) if len(bt) > 10 and np.median(bt) > 0 else float('nan')
    sau = None                                     # sau khi ra: trong khoang = thoi gian giu (toi thieu 4 gio) gia di toi dau so voi gia vao
    if dong_:
        dai = max(ir - iv + 1, int(round(4 / gio)))
        a, b = ir + 1, min(n, ir + 1 + dai)
        if b - a >= max(1, dai // 2):
            tot = (np.max(h[a:b]) / gv - 1) if chieu > 0 else (1 - np.min(l[a:b]) / gv)
            xau = (1 - np.min(l[a:b]) / gv) if chieu > 0 else (np.max(h[a:b]) / gv - 1)
            sau = dict(tot=float(tot), xau=float(xau), gio=(b - a) * gio)
    cau = []
    huong = 'tăng' if chieu > 0 else 'giảm'
    if not dong_:
        nhan = 'ĐANG MỞ'
        cau.append('Đến lúc lập báo cáo: có lúc lãi tạm %s, có lúc lỗ tạm %s.' % (_p(mfe), _p(-mae)))
    elif lai > 0:
        nhan = 'ĐÚNG HƯỚNG NGAY' if mae < LO_TAM_NHO else 'THẮNG SAU KHI CHỊU LỖ TẠM'
        cau.append('Giá đi đúng hướng %s: lãi tạm cao nhất %s sau %s; lỗ tạm sâu nhất chỉ %s.' % (huong, _p(mfe), _tg((k_mfe + 1) * gio), _p(-mae))
                   if mae < LO_TAM_NHO else
                   'Trước khi thắng phải chịu lỗ tạm %s (sau %s), rồi giá mới quay đúng hướng (lãi tạm cao nhất %s) – thắng nhưng rủi ro cao.' % (_p(-mae), _tg((k_mae + 1) * gio), _p(mfe)))
        if ly_do != 'chốt lời' and mfe - (lai + 0.0012) > 0.005:
            cau.append('Có lúc lãi %s nhưng thoát theo "%s" chỉ còn %s – trả lại phần lớn lãi.' % (_p(mfe), ly_do, _p(lai)))
        if sau and ly_do == 'chốt lời' and sau['tot'] > mfe + 0.005:
            cau.append('Sau khi chốt lời, giá còn đi tiếp tới %s trong %s – chốt hơi sớm.' % (_p(sau['tot']), _tg(sau['gio'])))
    else:
        if mfe < SAI_HUONG:
            nhan = 'SAI HƯỚNG NGAY'
            cau.append('Giá chưa lúc nào đi đúng hướng %s quá %s; lỗ tạm sâu nhất %s sau %s – tín hiệu sai ngay từ đầu.' % (huong, _p(mfe), _p(-mae), _tg((k_mae + 1) * gio)))
        elif mfe >= DUNG_HUONG:
            nhan = 'ĐÚNG HƯỚNG RỒI ĐẢO CHIỀU'
            cau.append('Đã có lúc lãi tạm %s (sau %s) rồi giá đảo chiều, lỗ tạm %s – đúng hướng nhưng không giữ được lãi.' % (_p(mfe), _tg((k_mfe + 1) * gio), _p(-mae)))
        else:
            nhan = 'ĐI NGANG RỒI NGƯỢC'
            cau.append('Giá chỉ nhích đúng hướng %s rồi đi ngược, lỗ tạm %s – không có lực.' % (_p(mfe), _p(-mae)))
        if sau and sau['tot'] > 0.002:
            nhan += ' + BỊ QUÉT'
            cau.append('Sau khi %s, trong %s giá quay lại đúng hướng tới %s so với giá vào – điểm cắt lỗ / thoát bị quét.' % (ly_do, _tg(sau['gio']), _p(sau['tot'])))
        elif sau and sau['xau'] > mae + 0.005:
            cau.append('Sau khi %s, giá còn đi ngược thêm tới %s – thoát là đúng.' % (ly_do, _p(-sau['xau'])))
    if not np.isnan(r24) and abs(r24) >= XU_HUONG:
        cung = (r24 > 0) == (chieu > 0)
        cau.append('Lúc vào, BTC 24 giờ trước %s → lệnh %s xu hướng ngắn.' % (_p(r24), 'CÙNG' if cung else 'NGƯỢC'))
    elif not np.isnan(r24):
        cau.append('Lúc vào, BTC 24 giờ trước gần như đi ngang (%s).' % _p(r24))
    if not np.isnan(bd):
        if bd >= 1.5:
            cau.append('Biến động lúc giữ lệnh gấp %s lần bình thường 7 ngày trước – thị trường giật mạnh.' % ('%.1f' % bd).replace('.', ','))
        elif bd <= 0.7:
            cau.append('Biến động lúc giữ lệnh chỉ bằng %s lần bình thường – thị trường lặng, khó chạm chốt lời.' % ('%.1f' % bd).replace('.', ','))
    return dict(nhan=nhan, cau=cau, mfe=float(mfe), mae=float(mae), gio_mfe=(k_mfe + 1) * gio, gio_mae=(k_mae + 1) * gio, r24=r24, bd=bd, sau=sau)


def hom_qua(bay_gio):
    """-> (ms 00:00 hom qua, ms 00:00 hom nay) theo gio may (Viet Nam)."""
    lt = time.localtime(bay_gio / 1000)
    nay = int(time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1)) * 1000)
    qua = time.localtime(nay / 1000 - 12 * 3600)
    return int(time.mktime((qua.tm_year, qua.tm_mon, qua.tm_mday, 0, 0, 0, 0, 0, -1)) * 1000), nay


_NHO = {}


def quet_luot(goc=None, bay_gio=None):
    """quet() nho theo luot :00 / :30 - ban tin 30 phut va PDF cung luot dung chung 1 lan do."""
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    lt = time.localtime(bay_gio / 1000)
    k = (goc, time.strftime('%Y%m%d%H', lt) + ('00' if lt.tm_min < 30 else '30'))
    if k not in _NHO:
        _NHO.clear()
        _NHO[k] = quet(goc, bay_gio)
    return _NHO[k]


def dong(q, so):
    """Chu ngan cho 1 chien luoc: 'CÓ: mua 06:15 (giá 87.123)' / 'không' / 'không dò được'."""
    x = (q or {}).get('ds', {}).get(so) or (q or {}).get('ds', {}).get(str(so))
    if x is None:
        return 'không dò được'
    if not x['dat']:
        return 'không'
    return 'CÓ: ' + ', '.join('%s %s (%s)' % ('mua' if c > 0 else 'bán', time.strftime('%H:%M', time.localtime(t / 1000)), ('{:,.0f}'.format(p)).replace(',', '.'))
                              for t, c, p in zip(x['luc'], x['chieu'], x['gia']))


def dong_ngan(q, so):
    """Ban gon cho bang tong quan: 'CÓ mua 06:00, 06:15' / 'không' / 'không dò được'."""
    x = (q or {}).get('ds', {}).get(so) or (q or {}).get('ds', {}).get(str(so))
    if x is None:
        return 'không dò được'
    if not x['dat']:
        return 'không'
    ch = set(x['chieu'])
    return 'CÓ %s %s' % ('mua' if ch == {1} else ('bán' if ch == {-1} else 'mua/bán'), ', '.join(time.strftime('%H:%M', time.localtime(t / 1000)) for t in x['luc']))


def co_tin_hieu(q):
    return sorted(int(k) for k, v in (q or {}).get('ds', {}).items() if v['dat'])


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass
    t0 = time.time()
    q = quet()
    for so in range(1, 37):
        print(so, dong(q, so))
    print('loi:', q['loi'], 'nguon:', {k: time.strftime('%H:%M', time.localtime(v / 1000)) for k, v in q['nguon'].items() if v}, '(%.1fs)' % (time.time() - t0))
