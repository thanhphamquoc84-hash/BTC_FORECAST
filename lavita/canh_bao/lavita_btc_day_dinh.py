# -*- coding: utf-8 -*-
"""LAVITA D9 (21/11/2026) - canh bao BTC CHAM DAY / CHAM DINH theo cac khung thoi gian (nen 1 gio, chi doc CSDL, khong goi mang).

"Cham day W" = gia THAP NHAT cua nen 1 gio vua dong thap hon moi gia thap nhat cua W nen truoc do (24 gio, 7 ngay, 30 ngay, 90 ngay, 1 nam).
"Cham dinh W" = tuong tu voi gia cao nhat. Day la su viec KHACH QUAN (gia thap / cao nhat TINH DEN GIO), khong phai du doan "day that".
1 nen cham nhieu muc cung luc -> chi tinh MUC LON NHAT. Su kien = trong YEN nen truoc do chua co lan cham nao cung phia o muc bang hoac lon hon
(vua chong don dap, vua cho phep bao tiep khi gia thung muc lon hon).
Thong ke qua khu (sau khi cham thi gia di dau, so voi luc thuong) luu trong Git: thong_ke\\btc_day_dinh.json - cau canh bao lay so tu do.
Phan mem KHONG dat lenh. Tham khao, khong phai khuyen nghi dau tu.
"""
import json
import os
import sqlite3
import sys
import time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # goc repo (file nay nam trong lavita\<nhom>\)
GIO = 3600000
COIN = 'BTCUSDT'
YEN = 12
MUC = [   # (so nen 1 gio nhin lai, ten, so gio nhin toi de thong ke)
    (24, '24 giờ', 24),
    (168, '7 ngày', 72),
    (720, '30 ngày', 168),
    (2160, '90 ngày', 336),
    (8760, '1 năm', 720),
]
MUC_BAO = 1                   # chi GUI canh bao tu muc nay tro len (0 = ca muc 24 gio; 1 = tu 7 ngay)
GHI_CHU = ('Giá thấp nhất / cao nhất tính đến giờ chưa chắc là đáy / đỉnh thật. Số liệu đo trên quá khứ của BTC, chưa trừ phí; '
           'quá khứ không bảo đảm tương lai. Tham khảo, không phải khuyến nghị đầu tư.')


def _tg(gio):
    return '%d giờ' % gio if gio < 48 else '%d ngày' % (gio // 24)


# ====================== TINH ======================
def muc_cham(h, l):
    """h, l: mang gia cao / thap nhat cua nen 1 gio. -> (day, dinh): mang int, chi so MUC lon nhat ma nen do cham (-1 = khong cham)."""
    import numpy as np
    import pandas as pd
    day, dinh = np.full(len(l), -1), np.full(len(h), -1)
    L, H = pd.Series(l), pd.Series(h)
    for i, (w, _, _) in enumerate(MUC):
        day[np.asarray(L < L.rolling(w).min().shift(1))] = i          # thieu lich su -> NaN -> False
        dinh[np.asarray(H > H.rolling(w).max().shift(1))] = i
    return day, dinh


def loc_su_kien(muc):
    """Vi tri su kien: nen co muc >= 0 va trong YEN nen truoc khong co nen nao muc >= muc cua no."""
    import numpy as np
    ra = []
    for i in np.flatnonzero(muc >= 0):
        if not (muc[max(0, i - YEN):i] >= muc[i]).any():
            ra.append(int(i))
    return np.array(ra, dtype=int)


def _doc_nen(db_path, so=None):
    import pandas as pd
    c = sqlite3.connect('file:%s?mode=ro' % str(db_path).replace('\\', '/'), uri=True, timeout=30)
    try:
        q = "SELECT open_time, open, high, low, close FROM klines WHERE symbol=? AND interval='1h' ORDER BY open_time"
        if so:
            q = "SELECT * FROM (%s DESC LIMIT %d) ORDER BY open_time" % (q, int(so))
        df = pd.read_sql_query(q, c, params=(COIN,))
    finally:
        c.close()
    return df


def thong_ke(df):
    """Do tren toan bo lich su: sau moi lan cham day / dinh o tung muc, gia sau H gio the nao; so voi luc thuong (moi nen)."""
    import numpy as np
    h, l, c = (df[k].astype(float).values for k in ('high', 'low', 'close'))
    t = df['open_time'].values
    day, dinh = muc_cham(h, l)
    so_nam = (t[-1] - t[0]) / (365.25 * 24 * GIO)
    ra = dict(lap_luc=int(time.time() * 1000), tu=int(t[0]), den=int(t[-1]), so_nam=round(float(so_nam), 2), day=[], dinh=[], ghi_chu=GHI_CHU)
    for phia, muc in (('day', day), ('dinh', dinh)):
        sk = loc_su_kien(muc)
        for i, (w, ten, H) in enumerate(MUC):
            tat = np.arange(w + 1, len(c) - H)
            nen = c[tat + H] / c[tat] - 1
            vt = sk[(muc[sk] == i) & (sk + H < len(c))]
            d = dict(muc=i, ten=ten, tam=H, n=int(len(vt)), moi_nam=round(float(((muc[sk] == i).sum()) / so_nam), 1),
                     nen_tang=float((nen > 0).mean()) if len(nen) else None, nen_tb=float(nen.mean()) if len(nen) else None)
            if len(vt):
                f = c[vt + H] / c[vt] - 1
                f24 = c[vt + 24] / c[vt] - 1
                d.update(tang=float((f > 0).mean()), tb=float(f.mean()), tv=float(np.median(f)), xau_5=float(np.percentile(f, 5)),
                         tot_5=float(np.percentile(f, 95)), tang_24=float((f24 > 0).mean()), tb_24=float(f24.mean()),
                         tiep=float(np.mean([(l[j + 1:j + 1 + H].min() < l[j] * 0.97) if phia == 'day' else (h[j + 1:j + 1 + H].max() > h[j] * 1.03)
                                             for j in vt])))                     # di tiep them tu 3% cung chieu trong H gio
            ra[phia].append(d)
    return ra


def _file_tk(goc=None):
    return os.path.join(goc or GOC, 'thong_ke', 'btc_day_dinh.json')


def doc_thong_ke(goc=None):
    try:
        with open(_file_tk(goc), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def luu_thong_ke(goc=None, db_path=None):
    goc = goc or GOC
    tk = thong_ke(_doc_nen(db_path or os.path.join(goc, 'data', 'btc.sqlite')))
    p = _file_tk(goc)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(tk, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)
    return tk


# ====================== HIEN TAI + CANH BAO ======================
def _p(v, so=1, dau=False):
    return '–' if v is None else (('%+.*f' if dau else '%.*f') % (so, v * 100)).replace('.', ',').replace('-', '−') + '%'


def _gia(v):
    return ('{:,.0f}'.format(v)).replace(',', '.')


def _doc_dong(db_path, so):
    """`so` nen 1 gio gan nhat cua BTC: danh sach (open_time, open, high, low, close), cu -> moi. Chi thu vien chuan (giao dien chay khong co pandas)."""
    c = sqlite3.connect('file:%s?mode=ro' % str(db_path).replace(chr(92), '/'), uri=True, timeout=30)
    try:
        r = c.execute("SELECT open_time, open, high, low, close FROM klines WHERE symbol=? AND interval='1h' ORDER BY open_time DESC LIMIT ?", (COIN, int(so))).fetchall()
    finally:
        c.close()
    return r[::-1]


def hien_tai(dong, bay_gio=None):
    """dong: tu _doc_dong (can 8761 nen moi du muc 1 nam). -> dict: gia, luc, tung muc: day / dinh cu + khoang cach, va su kien cua nen cuoi.
    Chi thu vien chuan; cung dinh nghia voi muc_cham + loc_su_kien (co test doi chieu)."""
    bay_gio = bay_gio or int(time.time() * 1000)
    dong = [r for r in dong if r[0] + GIO <= bay_gio]
    if len(dong) < 30:
        return None
    h, l, c = [float(r[2]) for r in dong], [float(r[3]) for r in dong], [float(r[4]) for r in dong]
    n = len(c) - 1

    def muc_tai(j):
        """(muc day, muc dinh) lon nhat ma nen j cham; -1 = khong."""
        d = t = -1
        for i, (w, _, _) in enumerate(MUC):
            if j >= w:
                if l[j] < min(l[j - w:j]):
                    d = i
                if h[j] > max(h[j - w:j]):
                    t = i
        return d, t
    cuoi = muc_tai(n)
    truoc = [muc_tai(j) for j in range(max(0, n - YEN), n)]
    ra = dict(gia=c[n], thap=l[n], cao=h[n], luc=int(dong[n][0]) + GIO, muc=[], su_kien=[])
    for i, (w, ten, H) in enumerate(MUC):
        if n < w:
            continue
        d0, d1 = min(l[n - w:n]), max(h[n - w:n])                # day / dinh cua w nen TRUOC nen vua dong
        ra['muc'].append(dict(muc=i, ten=ten, day=d0, dinh=d1, cach_day=c[n] / d0 - 1, cach_dinh=c[n] / d1 - 1))
    for k, phia in ((0, 'day'), (1, 'dinh')):
        i = cuoi[k]
        if i >= 0 and not any(x[k] >= i for x in truoc):
            w = MUC[i][0]
            ra['su_kien'].append(dict(phia=phia, muc=i, ten=MUC[i][1], gia=l[n] if phia == 'day' else h[n],
                                      cu=min(l[n - w:n]) if phia == 'day' else max(h[n - w:n])))
    ra['thay_doi_24'] = c[n] / c[n - 24] - 1 if n >= 24 else None
    return ra


def _cau_qua_khu(tk, phia, muc):
    x = next((d for d in (tk or {}).get(phia, []) if d['muc'] == muc), None)
    if not x or not x.get('n'):
        return 'Chưa có thống kê quá khứ cho mức này.'
    it = ' (ÍT LẦN – chỉ để biết, chưa kết luận được)' if x['n'] < 30 else ''
    return ('Trong quá khứ (%s năm, %d lần, khoảng %s lần mỗi năm)%s: sau %s giá CAO HƠN ở %s số lần (lúc thường %s), trung bình %s (lúc thường %s), '
            'trung vị %s; 5%% lần xấu nhất %s, 5%% lần tốt nhất %s; %s số lần giá đi tiếp thêm từ 3%% cùng chiều.' % (
                ('%.0f' % tk['so_nam']), x['n'], ('%.0f' % x['moi_nam']), it, _tg(x['tam']), _p(x['tang'], 0), _p(x['nen_tang'], 0), _p(x['tb'], 1, True),
                _p(x['nen_tb'], 1, True), _p(x['tv'], 1, True), _p(x['xau_5'], 1, True), _p(x['tot_5'], 1, True), _p(x['tiep'], 0)))


def _cau_gon(tk, phia, muc):
    """K2: cau 'truoc day' ngan cho tin de hieu (so day du van o _cau_qua_khu / lenh /daydinh)."""
    x = next((d for d in (tk or {}).get(phia, []) if d['muc'] == muc), None)
    if not x or not x.get('n'):
        return 'chưa có số liệu cũ cho mức này.'
    return '%d lần giống vậy: sau %s giá cao hơn ở %s số lần (lúc thường %s)%s.' % (
        x['n'], _tg(x['tam']), _p(x['tang'], 0), _p(x['nen_tang'], 0), ' – ít lần, chỉ để biết' if x['n'] < 30 else '')


def su_kien(goc=None, bay_gio=None, db_path=None, muc_bao=None):
    """Su kien cho lavita_canh_bao_tm (chong trung o do). Chi bao khi nen 1 gio cuoi con moi (<= 2 gio) va muc >= MUC_BAO."""
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    muc_bao = MUC_BAO if muc_bao is None else muc_bao
    ht = hien_tai(_doc_dong(db_path or os.path.join(goc, 'data', 'btc.sqlite'), MUC[-1][0] + 50), bay_gio)
    if not ht or bay_gio - ht['luc'] > 2 * GIO:
        return []
    tk = doc_thong_ke(goc)
    ra = []
    for s in ht['su_kien']:
        if s['muc'] < muc_bao:
            continue
        day = s['phia'] == 'day'
        ra.append(dict(loai='btc_day' if day else 'btc_dinh', coin=COIN, khoa='%d|%d' % (s['muc'], ht['luc']),
                       tieu_de='BTC chạm mức %s %s' % ('THẤP NHẤT' if day else 'CAO NHẤT', s['ten']),
                       noi_dung='Nến 1 giờ vừa đóng của BTC có giá %s %s, %s mức %s của %s trước đó (%s). Giá đóng nến %s%s. %s %s Phần mềm KHÔNG đặt lệnh.' % (
                           'thấp nhất' if day else 'cao nhất', _gia(s['gia']), 'thấp hơn' if day else 'cao hơn', 'thấp nhất' if day else 'cao nhất',
                           s['ten'], _gia(s['cu']), _gia(ht['gia']),
                           '' if ht['thay_doi_24'] is None else ', thay đổi 24 giờ %s' % _p(ht['thay_doi_24'], 1, True),
                           _cau_qua_khu(tk, s['phia'], s['muc']), GHI_CHU),
                       gon=dict(td='BTC vừa %s trong %s' % ('xuống mức THẤP NHẤT' if day else 'lên mức CAO NHẤT', s['ten']),
                                chuyen='giá vừa chạm %s, %s mức %s cũ của %s (%s). Giá hiện %s%s.' % (
                                    _gia(s['gia']), 'thấp hơn' if day else 'cao hơn', 'thấp nhất' if day else 'cao nhất', s['ten'], _gia(s['cu']), _gia(ht['gia']),
                                    '' if ht['thay_doi_24'] is None else ', %s %s trong 24 giờ' % ('tăng' if ht['thay_doi_24'] >= 0 else 'giảm', _p(abs(ht['thay_doi_24']), 1))),
                                qua_khu=_cau_gon(tk, s['phia'], s['muc']),
                                nghia='mức %s tính đến giờ chưa chắc là %s thật. Tin này báo việc vừa xảy ra; phần mềm KHÔNG đặt lệnh. Xem /daydinh.' % (
                                    'thấp nhất' if day else 'cao nhất', 'đáy' if day else 'đỉnh'))))
    return ra


def van_ban(goc=None, bay_gio=None, db_path=None):
    """Bot /daydinh: BTC dang cach day / dinh tung khung bao xa + thong ke qua khu."""
    goc = goc or GOC
    try:
        ht = hien_tai(_doc_dong(db_path or os.path.join(goc, 'data', 'btc.sqlite'), MUC[-1][0] + 50), bay_gio)
    except Exception:
        ht = None
    if not ht:
        return 'Chưa có dữ liệu nến 1 giờ của BTC.'
    tk = doc_thong_ke(goc)
    g = time.strftime('%H:%M %d/%m', time.localtime(ht['luc'] / 1000))
    # B3 (19/12/2026) mau chung: KET LUAN = vi tri gan nhat + qua khu co khac thuong khong
    gan = min(([m['ten'], 'đáy', m['cach_day']] for m in ht['muc']) , key=lambda x: abs(x[2]))
    gan2 = min(([m['ten'], 'đỉnh', m['cach_dinh']] for m in ht['muc']), key=lambda x: abs(x[2]))
    g_ = min((gan, gan2), key=lambda x: abs(x[2]))
    kl = ['Giá %s %s %s %s (%s)' % (_gia(ht['gia']), 'sát' if abs(g_[2]) < 0.01 else 'gần nhất là', g_[1], g_[0],
                                    ('cao hơn ' + _p(g_[2], 1)) if g_[1] == 'đáy' else ('thấp hơn ' + _p(-g_[2], 1)))]
    m30 = next((m for m in ht['muc'] if m['ten'] == '30 ngày'), None)
    if m30:
        kl.append('so với 30 ngày: trên đáy %s, dưới đỉnh %s' % (_p(m30['cach_day'], 1), _p(-m30['cach_dinh'], 1)))
    for s_ in ht['su_kien']:
        kl.insert(0, 'Nến vừa đóng CHẠM mức %s %s' % ('thấp nhất' if s_['phia'] == 'day' else 'cao nhất', s_['ten']))
    khac = []
    if tk:
        for phia, ten_ in (('day', 'chạm đáy'), ('dinh', 'chạm đỉnh')):
            for x in tk[phia]:
                if x.get('n', 0) >= 30 and abs(x['tang'] - x['nen_tang']) >= 0.08:
                    khac.append('sau %s %s cao hơn %s số lần (thường %s)' % (ten_, x['ten'], _p(x['tang'], 0), _p(x['nen_tang'], 0)))
    kl.append(('trước đây: ' + '; '.join(khac)) if khac else 'trước đây chạm đáy / đỉnh không cho hướng rõ (gần như lúc thường)')
    ra = ['BTC – ĐÁY / ĐỈNH CÁC KHUNG – %s' % g, 'KẾT LUẬN: ' + '; '.join(kl) + '.', '', '1) VỊ TRÍ HIỆN TẠI (giá %s)' % _gia(ht['gia'])]
    for m in ht['muc']:
        ra.append('   • %s: đáy %s (đang cao hơn %s) · đỉnh %s (đang thấp hơn %s)' % (
            m['ten'], _gia(m['day']), _p(m['cach_day'], 1), _gia(m['dinh']), _p(-m['cach_dinh'], 1)))
    if tk:
        for i, (phia, ten) in enumerate((('day', 'SAU KHI CHẠM ĐÁY'), ('dinh', 'SAU KHI CHẠM ĐỈNH')), 2):
            ra += ['', '%d) %s (quá khứ %s năm)' % (i, ten, '%.0f' % tk['so_nam'])]
            for x in tk[phia]:
                if not x.get('n'):
                    continue
                ra.append('   • %s – %d lần: sau %s cao hơn %s (thường %s), TB %s (thường %s)%s' % (
                    x['ten'], x['n'], _tg(x['tam']), _p(x['tang'], 0), _p(x['nen_tang'], 0), _p(x['tb'], 1, True), _p(x['nen_tb'], 1, True),
                    ' – ít lần' if x['n'] < 30 else ''))
    ra += ['', 'Giá thấp / cao nhất tới giờ chưa chắc là đáy / đỉnh thật; chưa trừ phí. Tự cảnh báo khi chạm đáy / đỉnh từ %s.' % MUC[MUC_BAO][1],
           'Số liệu %s · %s' % (g[:5], 'Số liệu tham khảo, không phải khuyến nghị đầu tư.')]
    return '\n'.join(ra)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description='BTC cham day / dinh cac khung (chi doc CSDL)')
    ap.add_argument('--goc', default=GOC)
    ap.add_argument('--db')
    ap.add_argument('--luu-thong-ke', action='store_true', help='do lai qua khu -> thong_ke\\btc_day_dinh.json')
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    db = a.db or os.path.join(a.goc, 'data', 'btc.sqlite')
    if a.luu_thong_ke:
        luu_thong_ke(a.goc, db)
    print(van_ban(a.goc, db_path=db))
    for s in su_kien(a.goc, db_path=db, muc_bao=0):
        print('\n' + s['tieu_de'] + '\n' + s['noi_dung'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
