# -*- coding: utf-8 -*-
"""LAVITA H2 (22/11/2026) - ADX + DI (14) cua 50 coin o 5 khung (1 gio, 4 gio, 8 gio, 1 ngay, 1 tuan). CHI THU VIEN CHUAN (trang giao dien goi duoc),
chi DOC data\\btc.sqlite, khong goi mang.

  .venv\\Scripts\\python.exe lavita_adx.py                 # tinh hien tai -> reports\\adx\\hien_tai.json
  .venv\\Scripts\\python.exe lavita_adx.py --coin ETHUSDT  # in ra man hinh

Cach tinh (Wilder 1978, so mac dinh): +DM / -DM / TR tung nen -> lam tron Wilder 14 nen -> +DI, -DI; DX = 100 x |+DI - -DI| / (+DI + -DI); ADX = Wilder 14 cua DX.
Ket luan: ADX > 25 va +DI > -DI -> TANG (+1); ADX > 25 va -DI > +DI -> GIAM (-1); con lai KHONG RO (0). Chi dung nen DA DONG; nen gop tu nen 1 gio
(4h / 8h / ngay moc 00:00 UTC, tuan bat dau thu Hai) - giong btcf.trend.bars.
Ket qua so voi cach 3 tieu chi: thong_ke\\so_xu_huong.json (lavita_so_xu_huong.py). Tham khao, khong phai khuyen nghi dau tu.
"""
import json
import math
import os
import sqlite3
import sys
import time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GIO = 3600 * 1000
KHUNG = [('1h', '1 giờ', 1), ('4h', '4 giờ', 4), ('8h', '8 giờ', 8), ('1d', '1 ngày', 24), ('1w', '1 tuần', 168)]
N = 14
NGUONG = 25.0
NGUONG_YEU = 20.0
SO_NEN = 110            # so nen moi khung dung de tinh (du de lam tron Wilder hoi tu)
CHUOI = 60              # so nen gan nhat luu de ve do thi
LUI = 5                 # so voi ADX 5 nen truoc: dang manh len / yeu di
LECH_TUAN = 4 * 24 * GIO     # 01/01/1970 la thu Nam -> thu Hai dau tien = +4 ngay
TEN_TT = {1: 'TĂNG', -1: 'GIẢM', 0: 'KHÔNG RÕ'}
# Nhan dinh anh Thanh CHOT ngay 22/11/2026 (sau phep do: sau ADX bao TANG gia chi tang 46-49% so lan, bang luc thuong; ghep voi du bao mo hinh cung khong hon)
NHAN_DINH = ('ADX báo TĂNG nghĩa là giá ĐÃ VÀ ĐANG đi lên mạnh trong 14 nến vừa qua (báo GIẢM: đã và đang đi xuống mạnh). '
             'Đây là mô tả quá khứ gần, KHÔNG phải dự báo giá sắp tới.')
GHI_CHU = ('ADX đo xu hướng MẠNH hay yếu, không đo hướng; hướng xem +DI / −DI. Phép so trên 46 coin từ 2024: ADX không dự báo được giá tăng hay giảm, '
           'nhưng đổi trạng thái ít hơn và mức sụt thấp hơn cách 3 tiêu chí. Tham khảo, không phải khuyến nghị đầu tư.')


# ------------------------------------------------------------------ tinh
def gop(dong, gio):
    """dong: [(open_time ms, high, low, close)] nen 1 gio tang dan. -> [(gio DONG nen ms, high, low, close)] nen `gio` gio DA DONG, du >= 90% so gio."""
    if gio == 1:
        return [(t + GIO, h, l, c) for t, h, l, c in dong]
    span = gio * GIO
    lech = LECH_TUAN if gio == 168 else 0
    ra, k_truoc, x = [], None, None
    for t, h, l, c in dong:
        k = (t - lech) // span
        if k != k_truoc:
            if x:
                ra.append(x)
            x = [k * span + lech + span, h, l, c, 0]
            k_truoc = k
        x[1] = max(x[1], h)
        x[2] = min(x[2], l)
        x[3] = c
        x[4] += 1
    if x:
        ra.append(x)
    het = dong[-1][0] + GIO if dong else 0
    return [(e, h, l, c) for e, h, l, c, n in ra if e <= het and n >= 0.9 * gio]


def _wilder(x, n=N):
    ra, s, a = [], x[0], 1.0 / n
    for v in x:
        s += a * (v - s)
        ra.append(s)
    return ra


def adx_day(h, l, c, n=N):
    """-> (adx, +DI, -DI) cung do dai voi dau vao (may nen dau chua on dinh)."""
    pdm, mdm, tr = [0.0], [0.0], [h[0] - l[0]]
    for i in range(1, len(c)):
        len_, xuong = h[i] - h[i - 1], l[i - 1] - l[i]
        pdm.append(len_ if len_ > xuong and len_ > 0 else 0.0)
        mdm.append(xuong if xuong > len_ and xuong > 0 else 0.0)
        tr.append(max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])))
    atr, sp, sm = _wilder(tr, n), _wilder(pdm, n), _wilder(mdm, n)
    pdi = [100 * p / a if a > 0 else 0.0 for p, a in zip(sp, atr)]
    mdi = [100 * m / a if a > 0 else 0.0 for m, a in zip(sm, atr)]
    dx = [100 * abs(p - m) / (p + m) if p + m > 1e-9 else 0.0 for p, m in zip(pdi, mdi)]     # gia dung im (DI ~ 0): khong coi la co xu huong
    return _wilder(dx, n), pdi, mdi


def ket_luan(adx, pdi, mdi, nguong=NGUONG):
    return 0 if adx <= nguong or pdi == mdi else 1 if pdi > mdi else -1


def tinh_khung(nen):
    """nen: [(gio dong, h, l, c)] -> dict hien tai + chuoi de ve; None neu chua du nen."""
    if len(nen) < 3 * N + LUI + 1:
        return None
    h, l, c = [x[1] for x in nen], [x[2] for x in nen], [x[3] for x in nen]
    a, p, m = adx_day(h, l, c)
    tt = [ket_luan(a[i], p[i], m[i]) if i >= 3 * N else 0 for i in range(len(c))]
    tu = 1
    while tu < len(tt) - 3 * N and tt[-1 - tu] == tt[-1]:
        tu += 1
    k = min(CHUOI, len(c) - 3 * N)
    lam = lambda ds: [round(v, 1) for v in ds[-k:]]     # noqa: E731
    return dict(adx=a[-1], pdi=p[-1], mdi=m[-1], adx_truoc=a[-1 - LUI], tt=tt[-1], tu=tu, luc=nen[-1][0], gia=c[-1],
                chuoi=dict(adx=lam(a), pdi=lam(p), mdi=lam(m), gia=[float('%.6g' % v) for v in c[-k:]], tt=tt[-k:]))


def tinh_coin(dong):
    """dong: nen 1 gio [(open_time, high, low, close)] -> {khung: dict}."""
    ra = {}
    for key, _, gio in KHUNG:
        x = tinh_khung(gop(dong[-(SO_NEN + 1) * gio:], gio)[-SO_NEN:])
        if x:
            ra[key] = x
    return ra


# ------------------------------------------------------------------ doc / ghi
def _file_ht(goc):
    return os.path.join(goc, 'reports', 'adx', 'hien_tai.json')


def _ghi(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tam = path + '.tmp'
    with open(tam, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(tam, path)


def _doc(path):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def doc_hien_tai(goc=None):
    return _doc(_file_ht(goc or GOC))


def tinh_hien_tai(goc=None, db_path=None, coins=None, bay_gio=None, ghi=True):
    """ADX hien tai cua tung coin tu nen 1 gio DA DONG. -> dict (cung ghi reports\\adx\\hien_tai.json)."""
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    db_path = db_path or os.path.join(goc, 'data', 'btc.sqlite')
    if not coins:
        try:
            with open(os.path.join(goc, 'data', 'universe.json'), encoding='utf-8') as f:
                coins = [x['symbol'] for x in json.load(f)['coins']]
        except (OSError, ValueError, KeyError):
            coins = ['BTCUSDT']
        if 'BTCUSDT' not in coins:
            coins = ['BTCUSDT'] + coins
    can = (SO_NEN + 1) * KHUNG[-1][2]
    ra = dict(tao_luc=bay_gio, n=N, nguong=NGUONG, coin={})
    c = sqlite3.connect('file:%s?mode=ro' % str(db_path).replace(chr(92), '/'), uri=True, timeout=30)
    try:
        for coin in coins:
            r = c.execute("SELECT open_time, high, low, close FROM klines WHERE symbol=? AND interval='1h' AND open_time<=? ORDER BY open_time DESC LIMIT ?",
                          (coin, bay_gio - GIO, can)).fetchall()[::-1]
            x = tinh_coin([(int(t), float(h), float(l), float(cl)) for t, h, l, cl in r]) if r else {}
            if x:
                ra['coin'][coin] = x
    finally:
        c.close()
    if ghi:
        _ghi(_file_ht(goc), ra)
    return ra


def moi_gio(goc=None, db_path=None, log=None):
    """Goi tu lich moi gio. Khong bao gio nem loi."""
    try:
        ra = tinh_hien_tai(goc, db_path)
        if log and ra:
            log('ADX: %d coin' % len(ra['coin']))
    except Exception as e:
        if log:
            log('ADX loi: %s' % e)


def so_sanh(goc=None):
    """Ket qua phep so ADX voi cach 3 tieu chi (thong_ke\\so_xu_huong.json), doi sang % thuong. -> dict hoac None."""
    d = _doc(os.path.join(goc or GOC, 'thong_ke', 'so_xu_huong.json'))
    if not d:
        return None
    pt = lambda v: None if v is None else math.exp(v) - 1          # noqa: E731
    sut = lambda v: None if v is None else 1 - math.exp(-v)        # noqa: E731
    ra = dict(tao_luc=d.get('tao_luc'), nam_kiem=d.get('nam_kiem'), so_coin=d.get('so_coin'), phi=d.get('phi'), khung={})
    for key, o in (d.get('khung') or {}).items():
        dong = {}
        for ma in ('adx', 'hien_tai'):
            x = o.get(ma) or {}
            m, e = x.get('mt') or {}, (x.get('dbe') or {})
            k = e.get('kiem') or {}
            dong[ma] = dict(theo=pt(m.get('theo')), suot=pt(m.get('suot')), hon=m.get('hon'), sut_theo=sut(m.get('sut_theo')), sut_suot=sut(m.get('sut_suot')),
                            doi=m.get('doi'), t=k.get('t'), coin_duong=k.get('coin_duong'), dat=e.get('dat'), nguoc=e.get('nguoc'))
        ra['khung'][key] = dong
    return ra


def van_ban(goc=None, coin='BTCUSDT'):
    x = ((doc_hien_tai(goc) or {}).get('coin') or {}).get(coin)
    if not x:
        return 'Chưa có số liệu ADX của %s.' % coin.replace('USDT', '')
    ra = ['ADX + DI (14) – %s' % coin.replace('USDT', '')]
    for key, ten, _ in KHUNG:
        k = x.get(key)
        if k:
            ra.append('• %s: ADX %.0f (5 nến trước %.0f) · +DI %.0f · −DI %.0f → %s' % (ten, k['adx'], k['adx_truoc'], k['pdi'], k['mdi'], TEN_TT[k['tt']]))
    return '\n'.join(ra + ['', 'Cách hiểu đã chốt: ' + NHAN_DINH, GHI_CHU])



def tin(goc=None, coin='BTCUSDT', luat=None):
    """B2 (19/12/2026) /adx theo mau chung. luat = lavita_theo_doi.tom_tat_adx(goc) (tuy chon)."""
    h = doc_hien_tai(goc) or {}
    x = (h.get('coin') or {}).get(coin)
    ten = coin.replace('USDT', '')
    if not x:
        return 'Chưa có số liệu ADX của %s.' % ten
    lap = h.get('tao_luc') or max((x.get(k) or {}).get('luc') or 0 for k, _, _ in KHUNG)
    g = time.strftime('%H:%M %d/%m', time.localtime(lap / 1000))
    nhom = {}
    for key, tk, _ in KHUNG:
        if x.get(key):
            nhom.setdefault(x[key]['tt'], []).append(tk)
    kl = '; '.join('%s: %s' % (TEN_TT[t], ', '.join(nhom[t])) for t in (1, -1, 0) if nhom.get(t))
    ra = ['ADX + DI (14) – %s – %s' % (ten, g), 'KẾT LUẬN: %s – mô tả 14 nến vừa qua, không dự báo.' % kl, '', '1) THEO KHUNG']
    for key, tk, _ in KHUNG:
        k = x.get(key)
        if k:
            ra.append('   • %s: ADX %.0f (5 nến trước %.0f) · +DI %.0f · −DI %.0f → %s' % (tk, k['adx'], k['adx_truoc'], k['pdi'], k['mdi'], TEN_TT[k['tt']]))
    if luat:
        q = luat.get('qua_khu') or {}
        ra += ['', '2) LUẬT ĐANG THEO DÕI']
        if q.get('cham') and q.get('thuong_cham'):
            ra.append('   • %s → đỉnh nến ngày kế tiếp cao hơn giá đóng từ %d%%: %d%% số lần (lúc thường %d%%)' % (
                q.get('ten', 'Luật ADX'), round((luat.get('muc') or 0.01) * 100), round(q['cham'][0] * 100), round(q['thuong_cham'][0] * 100)))
        cho = luat.get('cho') or []
        ra.append('   • ' + (('Đang chờ chấm: ' + ', '.join(c['coin'][:-4] for c in cho)) if cho else 'Hiện không có coin nào đang chờ chấm'))
    ra += ['', 'ADX đo độ mạnh, hướng xem ±DI; không dự báo được giá. Chi tiết: /giaithich adx',
           'Số liệu %s · %s' % (g[:5], 'Số liệu tham khảo, không phải khuyến nghị đầu tư.')]
    return '\n'.join(ra)


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--coin')
    ap.add_argument('--db')
    a = ap.parse_args()
    if a.coin:
        tinh_hien_tai(db_path=a.db, coins=[a.coin])
        sys.stdout.reconfigure(encoding='utf-8')
        print(van_ban(coin=a.coin))
    else:
        t0 = time.time()
        r = tinh_hien_tai(db_path=a.db)
        print('ADX: %d coin, %.1f giay -> %s' % (len(r['coin']), time.time() - t0, _file_ht(GOC)))
