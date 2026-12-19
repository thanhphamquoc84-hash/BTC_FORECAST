# -*- coding: utf-8 -*-
"""LAVITA F3 (21/11/2026) - MOC HO TRO / KHANG CU ghep voi VUNG GIA: moc nao dang o gan, cach bao xa, xac suat gia cham moc do trong tung khung,
va moc do co nam trong bien do dao dong 70% khong. Kem phep do: cac loai moc co THAT SU can gia khong (so voi 1 muc gia bat ky cung khoang cach).

Moc (deu la su viec khach quan, tinh tu nen 1 gio DA DONG):
  - day / dinh cua 24 gio, 7 ngay, 30 ngay, 90 ngay gan nhat
  - duong trung binh: MA50 va MA200 nen 1 gio, MA 50 ngay (1200 nen 1 gio)
  - vung dinh / day xoay: dinh (day) cuc bo cua 30 ngay qua (cao / thap nhat trong 12 nen moi ben), gom cac diem cach nhau duoi 0,4%; >= 2 lan cham moi tinh
Xac suat cham: lavita_bien_do.xs_cham (da kiem chung). Phan "hien tai" chi dung thu vien chuan.
Ket qua do "moc co can gia khong" luu trong Git: thong_ke\\moc_gia.json. Hien tai: reports\\moc_gia\\hien_tai.json (moi gio).
Tham khao, khong phai khuyen nghi dau tu.
"""
import json
import os
import sqlite3
import sys
import time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # goc repo (file nay nam trong lavita\<nhom>\)
sys.path.insert(0, GOC)
import lavita_bien_do as BD      # noqa: E402

GIO = BD.GIO
CUA_SO = [(24, '24 giờ'), (168, '7 ngày'), (720, '30 ngày'), (2160, '90 ngày')]
MA = [(50, 'MA50 (1 giờ)'), (200, 'MA200 (1 giờ)'), (1200, 'MA 50 ngày')]
XOAY_NUA, XOAY_NHIN, XOAY_GOM, XOAY_TOI_THIEU = 12, 720, 0.004, 2
SO_NEN = 2200
GHI_CHU = ('Mốc hỗ trợ / kháng cự là mức giá khách quan trong quá khứ, không bảo đảm giá sẽ dừng ở đó. Xác suất chạm tính từ độ dao động hiện tại và thống kê quá khứ, '
           'không dự đoán hướng. Quá khứ không bảo đảm tương lai. Tham khảo, không phải khuyến nghị đầu tư.')


# ====================== TIM MOC (chi thu vien chuan) ======================
def tim_moc(h, l, c):
    """h, l, c: danh sach gia cao / thap / dong cua nen 1 gio da dong (cu -> moi). -> danh sach moc dict(gia, ten, nguon, so_lan)."""
    n = len(c)
    ra = []
    for w, ten in CUA_SO:
        if n >= w:
            ra.append(dict(gia=min(l[-w:]), ten='Đáy %s' % ten, nguon='day_%d' % w))
            ra.append(dict(gia=max(h[-w:]), ten='Đỉnh %s' % ten, nguon='dinh_%d' % w))
    for w, ten in MA:
        if n >= w:
            ra.append(dict(gia=sum(c[-w:]) / w, ten=ten, nguon='ma_%d' % w))
    dau = max(XOAY_NUA, n - XOAY_NHIN)
    dinh, day = [], []
    for i in range(dau, n - XOAY_NUA):                         # can du 12 nen SAU de xac nhan -> khong nhin truoc
        if h[i] >= max(h[i - XOAY_NUA:i + XOAY_NUA + 1]):
            dinh.append(h[i])
        if l[i] <= min(l[i - XOAY_NUA:i + XOAY_NUA + 1]):
            day.append(l[i])
    for ds, ten, nguon in ((dinh, 'Vùng đỉnh xoay', 'xoay_dinh'), (day, 'Vùng đáy xoay', 'xoay_day')):
        cum = []
        for x in sorted(ds):
            if cum and x <= cum[-1][-1] * (1 + XOAY_GOM):
                cum[-1].append(x)
            else:
                cum.append([x])
        for g in cum:
            if len(g) >= XOAY_TOI_THIEU:
                ra.append(dict(gia=sum(g) / len(g), ten='%s (%d lần)' % (ten, len(g)), nguon=nguon, so_lan=len(g)))
    return ra


def ghep(gia, sigma, moc, tk, P='70', sigma_goc=None):
    """Gan cho tung moc: vai tro (ho tro / khang cu), cach %, xac suat cham theo khung, co nam trong bien do P% cua khung do khong. Xep tu cao xuong thap."""
    bd = BD.bien_do(gia, sigma, tk)
    gop = []
    for m in sorted(moc, key=lambda m: m['gia']):                 # moc trung gia (lech < 0,05%) -> 1 dong, noi ten
        if gop and abs(m['gia'] / gop[-1]['gia'] - 1) < 0.0005 and m['nguon'].split('_')[0] == gop[-1]['nguon'].split('_')[0]:
            gop[-1] = dict(gop[-1], ten=gop[-1]['ten'] + ' = ' + m['ten'].split(' ', 1)[1] if ' ' in m['ten'] else gop[-1]['ten'], nguon=m['nguon'])
        else:
            gop.append(dict(m))
    ra = []
    for m in gop:
        d = m['gia'] / gia - 1
        if abs(d) < 1e-9:
            continue
        x = dict(m, cach=d, vai_tro='kháng cự' if d > 0 else 'hỗ trợ', khung={})
        for key, ten, H in BD.KHUNG:
            s = (sigma[key] if isinstance(sigma, dict) else sigma) * H ** 0.5
            b = (bd.get(key) or {}).get(P) or {}
            x['khung'][key] = dict(xs=BD.xs_cham(tk, key, abs(d) / s, 'len' if d > 0 else 'xuong') if s > 0 else None,
                                   xs_chua_dc=BD.xs_cham(tk['chua_dc'], key, abs(d) / (sigma_goc * H ** 0.5), 'len' if d > 0 else 'xuong')
                                   if sigma_goc and tk.get('chua_dc') else None,
                                   trong=bool(b) and b['duoi'] <= m['gia'] <= b['tren'])
        ra.append(x)
    ra.sort(key=lambda x: -x['gia'])
    return ra


def _doc_nen(c, coin, bay_gio, so=SO_NEN):
    r = c.execute("SELECT open_time, high, low, close FROM klines WHERE symbol=? AND interval='1h' AND open_time<=? ORDER BY open_time DESC LIMIT ?",
                  (coin, bay_gio - GIO, so)).fetchall()[::-1]
    return r


def _file_ht(goc=None):
    return os.path.join(goc or GOC, 'reports', 'moc_gia', 'hien_tai.json')


def _file_tk(goc=None):
    return os.path.join(goc or GOC, 'thong_ke', 'moc_gia.json')


def doc_hien_tai(goc=None):
    return BD._doc(_file_ht(goc))


def doc_thong_ke(goc=None):
    return BD._doc(_file_tk(goc))


def tinh_coin(c, coin, tk, bay_gio):
    r = _doc_nen(c, coin, bay_gio)
    if len(r) < BD.SPAN * 3:
        return None
    h, l, d = [float(x[1]) for x in r], [float(x[2]) for x in r], [float(x[3]) for x in r]
    gia, (s, tv) = d[-1], BD.sigma_hien_tai(d[-(BD.CUA_SO_TV + BD.SPAN * 6):], None)
    if s <= 0:
        return None
    sk = BD.sigma_khung(s, tv, tk)
    return dict(gia=gia, luc=int(r[-1][0]) + GIO, sigma=s, sigma_thuong=tv, so_nen=len(r), bien_do=BD.bien_do(gia, sk, tk),
                bien_do_chua_dc=BD.bien_do(gia, s, tk['chua_dc']) if tk.get('chua_dc') else None, moc=ghep(gia, sk, tim_moc(h, l, d), tk, sigma_goc=s))


def tinh_hien_tai(goc=None, db_path=None, coins=None, bay_gio=None):
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    tk = BD.doc_thong_ke(goc)
    if not tk or 'pv' not in tk:
        return None
    db_path = db_path or os.path.join(goc, 'data', 'btc.sqlite')
    if not coins:
        try:
            with open(os.path.join(goc, 'data', 'universe.json'), encoding='utf-8') as f:
                coins = [x['symbol'] for x in json.load(f)['coins']]
        except (OSError, ValueError, KeyError):
            coins = ['BTCUSDT']
    c = sqlite3.connect('file:%s?mode=ro' % str(db_path).replace(chr(92), '/'), uri=True, timeout=30)
    ra = dict(tao_luc=bay_gio, coin={})
    try:
        for coin in coins:
            x = tinh_coin(c, coin, tk, bay_gio)
            if x:
                ra['coin'][coin] = x
    finally:
        c.close()
    BD._ghi(_file_ht(goc), ra)
    return ra


def moi_gio(goc=None, db_path=None, log=None):
    """Goi tu lich moi gio. Khong bao gio nem loi."""
    try:
        ra = tinh_hien_tai(goc, db_path)
        if log and ra:
            log('Moc gia: %d coin' % len(ra['coin']))
    except Exception as e:
        if log:
            log('Moc gia loi: %s' % e)


# ====================== DO: MOC CO CAN GIA KHONG (numpy / pandas) ======================
def do_moc(coin_nen, tk, H=24, in_ra=None):
    """Voi tung loai moc: trong cac lan moc nam cach gia 0,3 - 2,5 lan (sigma x can(H)), ty le gia CHAM moc trong H gio la bao nhieu,
    so voi xac suat cham cua 1 muc gia BAT KY cung khoang cach (du bao tu luoi phan vi). ty_le < 1 = moc co can gia; ~1 = khong khac gi.
    Chi tinh phan KIEM (tu NAM_KIEM)."""
    import numpy as np
    import pandas as pd
    key = next(k for k, _, h in BD.KHUNG if h == H)
    pa, pb = np.array(tk['pv'][key]['a']), np.array(tk['pv'][key]['b'])
    pv = np.array(BD.PV)

    def xs(k, g):
        return 1 - np.interp(k, g, pv, left=0.005, right=0.995)
    gom = {}
    for coin, kl in coin_nen.items():
        h, l, c = (kl[x].astype(float).values for x in ('high', 'low', 'close'))
        g = BD.g_cua(tk, key)
        a, b, ok = BD.chuan_hoa(h, l, c, H, g)
        s = BD.sigma_hc_np(c, g) * np.sqrt(H)
        ok = ok & (kl.index.year.values >= BD.NAM_KIEM)
        H_, L_, C_ = pd.Series(h), pd.Series(l), pd.Series(c)
        ds = []
        for w, ten in CUA_SO[1:]:
            ds.append(('Đáy %s' % ten, L_.rolling(w).min().values, 'xuong'))
            ds.append(('Đỉnh %s' % ten, H_.rolling(w).max().values, 'len'))
        ma = C_.rolling(1200).mean().values
        ds += [('MA 50 ngày (giá đang ở trên)', np.where(ma < c, ma, np.nan), 'xuong'), ('MA 50 ngày (giá đang ở dưới)', np.where(ma > c, ma, np.nan), 'len')]
        for ten, muc, phia in ds:
            with np.errstate(divide='ignore', invalid='ignore'):
                k = np.abs(muc / c - 1) / s
            m = ok & np.isfinite(k) & (k >= 0.3) & (k <= 2.5)
            vt = np.flatnonzero(m)[::max(1, H // 4)]
            if not len(vt):
                continue
            that = (b[vt] >= k[vt]) if phia == 'xuong' else (a[vt] >= k[vt])
            du = xs(k[vt], pb if phia == 'xuong' else pa)
            o = gom.setdefault(ten, [0, 0.0, 0.0, 0, phia])
            o[0] += len(vt)
            o[1] += float(that.sum())
            o[2] += float(du.sum())
            o[3] += 1
        if in_ra:
            in_ra(coin)
    ra = []
    for ten, (n, that, du, so_coin, phia) in gom.items():
        ra.append(dict(ten=ten, phia=phia, n=int(n), so_coin=so_coin, that=that / n, du_bao=du / n, ty_le=(that / n) / (du / n) if du else None))
    return dict(lap_luc=int(time.time() * 1000), khung=key, gio=H, nam_kiem=BD.NAM_KIEM, moc=ra, ghi_chu=GHI_CHU)


# ====================== VAN BAN (bot) ======================
def _p(v, so=0):
    return '–' if v is None else ('%.*f' % (so, v * 100)).replace('.', ',') + '%'


def _xs(v):
    return '–' if v is None else 'dưới 1%' if v < 0.01 else 'trên 99%' if v > 0.99 else _p(v)


def van_ban(goc=None, coin='BTCUSDT', key='1d'):
    """Bot /moc [coin] [1h|4h|8h|1d|1w]: moc ho tro / khang cu gan nhat + xac suat cham trong khung."""
    goc = goc or GOC
    x = ((doc_hien_tai(goc) or {}).get('coin') or {}).get(coin)
    ten_c = coin.replace('USDT', '')
    if not x:
        return 'Chưa có mốc giá của %s (tự tính trong lần cập nhật mỗi giờ).' % ten_c
    kh = {k: t for k, t, _ in BD.KHUNG}
    if key not in kh:
        key = '1d'
    b = (x['bien_do'].get(key) or {}).get('70') or {}
    g = time.strftime('%H:%M %d/%m', time.localtime(x['luc'] / 1000))
    tren = [m for m in x['moc'] if m['cach'] > 0][-6:]
    duoi = [m for m in x['moc'] if m['cach'] < 0][:6]
    tk = doc_thong_ke(goc)
    # B3 (19/12/2026) mau chung
    kl = ['Giá %s' % BD._gia(x['gia'])]
    for ten, m in (('kháng cự gần nhất', tren[-1] if tren else None), ('hỗ trợ gần nhất', duoi[0] if duoi else None)):
        if m:
            kl.append('%s %s (%s%s, chạm %s)' % (ten, BD._gia(m['gia']), '+' if m['cach'] > 0 else '−', _p(abs(m['cach']), 1), _xs(m['khung'][key]['xs'])))
    tl = [m['ty_le'] for m in ((tk or {}).get('moc') or []) if m.get('ty_le') is not None]
    if tl:
        kl.append('đo từ %d: các mốc %s (tỷ lệ %s – %s)' % (tk['nam_kiem'], 'gần như không cản giá' if min(tl) >= 0.9 else 'có cản giá ở vài loại',
                                                            ('%.2f' % min(tl)).replace('.', ','), ('%.2f' % max(tl)).replace('.', ',')))
    ra = ['MỐC GIÁ %s – khung %s tới – %s' % (ten_c, kh[key], g), 'KẾT LUẬN: ' + '; '.join(kl) + '.']
    n = 0
    if b:
        n += 1
        ra += ['', '%d) BIÊN ĐỘ 70%%' % n,
               '   • Cao / thấp nhất: %s – %s · giá đóng: %s – %s' % (BD._gia(b['duoi']), BD._gia(b['tren']), BD._gia(b.get('dong_duoi', b['duoi'])), BD._gia(b.get('dong_tren', b['tren'])))]
        c0 = ((x.get('bien_do_chua_dc') or {}).get(key) or {}).get('70')
        if c0 and abs(c0['tren'] / b['tren'] - 1) + abs(c0['duoi'] / b['duoi'] - 1) > 0.0005:
            ra.append('   • Chưa điều chỉnh theo mức dao động: %s – %s · giá đóng %s – %s' % (
                BD._gia(c0['duoi']), BD._gia(c0['tren']), BD._gia(c0.get('dong_duoi', c0['duoi'])), BD._gia(c0.get('dong_tren', c0['tren']))))
    for ten, ds in (('KHÁNG CỰ (phía trên)', tren), ('HỖ TRỢ (phía dưới)', duoi)):
        n += 1
        ra += ['', '%d) %s' % (n, ten)]
        for m in ds:
            k = m['khung'][key]
            cd = '' if k.get('xs_chua_dc') is None or _xs(k['xs_chua_dc']) == _xs(k['xs']) else ' (chưa điều chỉnh: %s)' % _xs(k['xs_chua_dc'])
            ra.append('   • %s – %s (%s%s) · chạm: %s%s%s' % (BD._gia(m['gia']), m['ten'], '+' if m['cach'] > 0 else '−', _p(abs(m['cach']), 1), _xs(k['xs']), cd,
                                                          '' if k['trong'] else ' · ngoài biên độ 70%'))
        if not ds:
            ra.append('   • (không có mốc nào)')
    if tk and tk.get('moc'):
        n += 1
        ra += ['', '%d) MỐC CÓ CẢN GIÁ KHÔNG (đo %d–nay, khung %s)' % (n, tk['nam_kiem'], kh.get(tk['khung'], tk['khung']))]
        ra += ['   • %s: %s' % (m['ten'], ('%.2f' % m['ty_le']).replace('.', ',')) for m in tk['moc'] if m.get('ty_le') is not None]
    ra += ['', 'Tỷ lệ = chạm thật / chạm của mức giá bất kỳ cùng khoảng cách (dưới 1 = có cản). Mốc là mức giá quá khứ, không bảo đảm giá dừng ở đó.',
           'Khung khác: /moc %s 4h · 1h · 8h · 1w' % ten_c.lower(),
           'Số liệu %s · %s' % (g[:5], 'Số liệu tham khảo, không phải khuyến nghị đầu tư.')]
    return '\n'.join(ra)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description='Moc ho tro / khang cu + xac suat cham (chi doc CSDL)')
    ap.add_argument('--goc', default=GOC)
    ap.add_argument('--db')
    ap.add_argument('--do', action='store_true', help='do "moc co can gia khong" tren lich su -> thong_ke\\moc_gia.json')
    ap.add_argument('--coin', default='BTCUSDT')
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    db = a.db or os.path.join(a.goc, 'data', 'btc.sqlite')
    if a.do:
        import pandas as pd
        with open(os.path.join(os.path.dirname(db), 'universe.json'), encoding='utf-8') as f:
            coins = [x['symbol'] for x in json.load(f)['coins']]
        c = sqlite3.connect('file:%s?mode=ro' % db.replace(chr(92), '/'), uri=True, timeout=30)
        nen = {}
        for coin in coins:
            df = pd.read_sql_query("SELECT open_time, high, low, close FROM klines WHERE symbol=? AND interval='1h' ORDER BY open_time", c, params=(coin,))
            if len(df) >= 3000:
                df.index = pd.to_datetime(df.pop('open_time'), unit='ms')
                nen[coin] = df
        c.close()
        BD._ghi(_file_tk(a.goc), do_moc(nen, BD.doc_thong_ke(a.goc)), indent=1)
    tinh_hien_tai(a.goc, db)
    print(van_ban(a.goc, a.coin))
    return 0


if __name__ == '__main__':
    sys.exit(main())
