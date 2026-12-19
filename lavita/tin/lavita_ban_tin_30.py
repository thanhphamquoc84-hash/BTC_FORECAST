# -*- coding: utf-8 -*-
r"""LAVITA M1 (16/12/2026) - BAN TIN GON 30 PHUT qua Telegram cho cac coin dang theo doi (gui luc :00 va :30, do bot Telegram dang chay 24/7 gui).

Moi coin 1 dong: gia LUC NAY (Binance, 1 lan goi cong khai cho ca danh sach), doi so voi ban tin truoc va 24 gio,
vi tri so voi KHOANG GIA NGAY (bien do 1 ngay 70% tinh moi gio: reports\moc_gia\hien_tai.json), xu huong 4 gio / 1 ngay (reports\xu_huong_hien_tai.json).
Muc "dang chu y" chi neu co: chay >= NGUONG_30P trong 30 phut, moi ra ngoai / quay lai khoang ngay, xu huong 4 gio vua doi.
KHONG chay mo hinh, khong khuyen mua / ban. Gio yen lang dung chung cau hinh canh bao tu dong (mac dinh 22-7 gio: khong gui).
Bat / tat: data\ban_tin_30.json {"bat": false} (mac dinh bat). Lo gio (may tat, mat mang) qua TRE_TOI_DA phut -> bo luot do, khong gui bu.
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
NGUONG_30P = 0.015                 # chay tu 1,5% trong 30 phut -> dang chu y
TRE_TOI_DA = 10                    # phut
MUI = {1: '▲', 0: '▬', -1: '▼'}
from lavita.tin.lavita_mau import MIEN_TRU as GHI_CHU   # noqa: E402  mau chung 19/12/2026
THU = ['thứ Hai', 'thứ Ba', 'thứ Tư', 'thứ Năm', 'thứ Sáu', 'thứ Bảy', 'Chủ nhật']


def _file(goc):
    return os.path.join(goc, 'data', 'ban_tin_30.json')


def doc(goc=None):
    try:
        with open(_file(goc or GOC), encoding='utf-8') as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {}
    return dict(dict(bat=True, luot='', coin={}), **d)


def _ghi(d, goc):
    p = _file(goc)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tam', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(p + '.tam', p)


def _pt(v, so=1):
    return '–' if v is None else ('+' if v >= 0 else '−') + ('%.*f' % (so, abs(v) * 100)).replace('.', ',') + '%'


def _gia(v):
    from lavita.tin.lavita_ban_tin import _gia as g
    return g(v)


# ---------- nguon so lieu ----------
def gia_truc_tiep(coins, _mo=None):
    """-> {sym: (gia, doi 24 gio)} tu Binance (1 lan goi). Loi mang -> {}."""
    if not coins:
        return {}
    url = 'https://api.binance.com/api/v3/ticker/24hr?symbols=' + urllib.parse.quote(json.dumps(list(coins), separators=(',', ':')))
    try:
        rq = urllib.request.Request(url, headers={'User-Agent': 'python-urllib'})
        with (_mo or urllib.request.urlopen)(rq, timeout=15) as r:
            ds = json.loads(r.read().decode('utf-8'))
        return {x['symbol']: (float(x['lastPrice']), float(x['priceChangePercent']) / 100) for x in ds}
    except Exception:
        return {}


def gia_trong_may(goc, coins):
    """Du phong khi mat mang: gia dong nen 1 gio moi nhat trong CSDL -> {sym: (gia, doi 24 gio, luc ms)}."""
    import sqlite3
    p = os.path.join(goc, 'data', 'btc.sqlite')
    if not os.path.isfile(p):
        return {}
    c = sqlite3.connect('file:%s?mode=ro' % p.replace('\\', '/'), uri=True, timeout=30)
    ra = {}
    try:
        for s in coins:
            r = c.execute("SELECT open_time, close FROM klines WHERE symbol=? AND interval='1h' ORDER BY open_time DESC LIMIT 1", (s,)).fetchone()
            if not r:
                continue
            x = c.execute("SELECT close FROM klines WHERE symbol=? AND interval='1h' AND open_time=?", (s, r[0] - 24 * 3600000)).fetchone()
            ra[s] = (r[1], (r[1] / x[0] - 1) if x and x[0] else None, r[0] + 3600000)
    finally:
        c.close()
    return ra


def _khoang_ngay(goc):
    try:
        import lavita_moc_gia as MG
        tat = (MG.doc_hien_tai(goc) or {}).get('coin') or {}
    except Exception:
        return {}
    ra = {}
    for s, x in tat.items():
        b = ((x.get('bien_do') or {}).get('1d') or {}).get('70')
        if b:
            ra[s] = (b['duoi'], b['tren'])
    return ra


def _xu_huong(goc):
    try:
        with open(os.path.join(goc, 'reports', 'xu_huong_hien_tai.json'), encoding='utf-8') as f:
            tat = json.load(f).get('coin') or {}
    except (OSError, ValueError):
        return {}
    return {s: tuple(((v.get(k) or {}).get('state')) for k in ('4h', '1d')) for s, v in tat.items()}


# ---------- noi dung (ham thuan: de test) ----------
def vi_tri(gia, khoang):
    """-> 'tren' / 'duoi' / 'gan_tren' / 'gan_duoi' / 'giua' / None (gan = trong 15% be rong khoang, sat bien)."""
    if not khoang:
        return None
    d, t = khoang
    if gia > t:
        return 'tren'
    if gia < d:
        return 'duoi'
    w = (t - d) or 1e-12
    return 'gan_tren' if (t - gia) / w <= 0.15 else 'gan_duoi' if (gia - d) / w <= 0.15 else 'giua'


TEN_VT = dict(tren='VƯỢT TRÊN khoảng ngày', duoi='THỦNG DƯỚI khoảng ngày', gan_tren='sát cận trên khoảng ngày', gan_duoi='sát cận dưới khoảng ngày', giua='trong khoảng ngày')


def muc_tin_hieu(th, cl=None):
    """A2: dong muc TIN HIEU CHIEN LUOC tu ket qua lavita_tin_hieu_moi.quet. cl: {so: (ten, nhan danh gia)}. -> (dong, so co tin hieu)."""
    from lavita.tin import lavita_tin_hieu_moi as TM
    cl = cl or {}
    co = TM.co_tin_hieu(th)
    ra = []
    for so in co:
        ten, nhan = cl.get(so, ('', ''))
        ra.append('• %d %s: %s%s' % (so, ten, TM.dong(th, so).replace('CÓ: ', ''), (' – ' + nhan.lower()) if nhan else ''))
    ra.append('• %s: không có tín hiệu' % ('%d chiến lược còn lại' % (len(th['ds']) - len(co)) if co else 'Cả %d chiến lược' % len(th['ds'])))
    if th.get('loi'):
        ra.append('• Lỗi dò: ' + '; '.join(th['loi']))
    if co:
        ra.append('→ PDF phân tích các chiến lược có tín hiệu gửi kèm.')
    return ra, len(co)


def noi_dung(bay_gio, coins, gia, khoang, xh, truoc, cu_luc=None, th=None, cl=None):
    """gia: {sym: (gia, doi24)} ; khoang: {sym: (duoi, tren)} ; xh: {sym: (tt 4h, tt 1d)} ; truoc: {sym: dict(gia, vt, xh4)} cua ban tin truoc.
    th: ket qua do tin hieu 36 chien luoc (None = khong co muc tin hieu). Mau chung (19/12/2026): tieu de, KET LUAN, muc danh so, so lieu + mien tru.
    -> (van ban, trang thai moi {sym: dict(gia, vt, xh4)})."""
    lt = time.localtime(bay_gio / 1000)
    dau = 'BẢN TIN 30 PHÚT – %s %s' % (time.strftime('%H:%M', lt), time.strftime('%d/%m', lt))
    dong, chu_y, moi = [], [], {}
    for s in coins:
        if s not in gia:
            continue
        g, d24 = gia[s][0], gia[s][1]
        ten = s[:-4] if s.endswith('USDT') else s
        tr = truoc.get(s) or {}
        d30 = (g / tr['gia'] - 1) if tr.get('gia') else None
        vt = vi_tri(g, khoang.get(s))
        x4, x1 = (xh.get(s) or (None, None))
        moi[s] = dict(gia=g, vt=vt, xh4=x4)
        phan = ['%s %s' % (ten, _gia(g)), '30p %s' % _pt(d30) if d30 is not None else None, '24h %s' % _pt(d24) if d24 is not None else None]
        if vt:
            phan.append({'tren': 'trên khoảng', 'duoi': 'dưới khoảng', 'gan_tren': 'sát trên', 'gan_duoi': 'sát dưới', 'giua': 'giữa khoảng'}[vt])
        if x4 in MUI or x1 in MUI:
            phan.append('XH %s%s' % ('4h' + MUI[x4] if x4 in MUI else '', (' 1d' + MUI[x1]) if x1 in MUI else ''))
        dong.append('• ' + ' · '.join(p for p in phan if p))
        if d30 is not None and abs(d30) >= NGUONG_30P:
            chu_y.append('%s %s %s trong 30 phút.' % (ten, 'TĂNG' if d30 > 0 else 'GIẢM', _pt(abs(d30)).lstrip('+')))
        if vt in ('tren', 'duoi') and tr.get('vt') not in ('tren', 'duoi', None):
            chu_y.append('%s vừa %s (%s – %s).' % (ten, TEN_VT[vt], _gia(khoang[s][0]), _gia(khoang[s][1])))
        elif tr.get('vt') in ('tren', 'duoi') and vt not in ('tren', 'duoi', None):
            chu_y.append('%s đã quay lại trong khoảng ngày.' % ten)
        if x4 in MUI and tr.get('xh4') in MUI and x4 != tr['xh4']:
            chu_y.append('%s: xu hướng 4 giờ đổi từ %s sang %s.' % (ten, {1: 'tăng', 0: 'đi ngang', -1: 'giảm'}[tr['xh4']], {1: 'tăng', 0: 'đi ngang', -1: 'giảm'}[x4]))
    muc_th, so_th = (None, 0)
    if th is not None:
        try:
            muc_th, so_th = muc_tin_hieu(th, cl)
        except Exception:                                                    # noqa: BLE001
            muc_th = None
    kl = ['%d điều đáng chú ý: %s' % (len(chu_y), chu_y[0].rstrip('.')) if chu_y else 'Không có gì khác thường so với 30 phút trước']
    b = gia.get('BTCUSDT')
    if b:
        tr = (truoc.get('BTCUSDT') or {}).get('gia')
        kl.append('BTC %s%s' % (('%s (30 phút), ' % _pt(b[0] / tr - 1)) if tr else '', ('%s (24 giờ)' % _pt(b[1])) if b[1] is not None else ''))
    if muc_th is not None:
        kl.append('%d/%d chiến lược có tín hiệu' % (so_th, len(th['ds'])))
    ra = [dau, 'KẾT LUẬN: ' + ' · '.join(k for k in kl if k)]
    if cu_luc:
        ra.append('(Mất mạng: dùng giá trong máy lúc %s)' % time.strftime('%H:%M', time.localtime(cu_luc / 1000)))
    so = 0
    if chu_y:
        so += 1
        ra += ['', '%d) ĐÁNG CHÚ Ý' % so] + ['   • ' + c for c in chu_y]
    if muc_th is not None:
        so += 1
        ra += ['', '%d) TÍN HIỆU CHIẾN LƯỢC (30 phút qua)' % so] + ['   ' + d for d in muc_th]
    so += 1
    ra += ['', '%d) GIÁ %d COIN' % (so, len(dong))] + ['   ' + d for d in dong]
    ra += ['', '30p = so với bản tin trước · khoảng = khoảng giá ngày (7/10 ngày) · XH ▲ tăng ▬ ngang ▼ giảm',
           'Số liệu %s · %s' % (time.strftime('%H:%M', time.localtime((cu_luc or bay_gio) / 1000)), GHI_CHU)]
    return '\n'.join(ra), moi


# ---------- lich ----------
def luot(bay_gio):
    """-> (khoa luot 'YYYYmmddHHMM' cua moc :00 / :30 vua qua, so phut tre)."""
    lt = time.localtime(bay_gio / 1000)
    m = 0 if lt.tm_min < 30 else 30
    return time.strftime('%Y%m%d%H', lt) + '%02d' % m, lt.tm_min - m


def _th(goc, bay_gio):
    """Tin hieu 36 chien luoc 30 phut qua (dung chung voi PDF cung luot). Thieu pandas / loi -> None (bo muc)."""
    try:
        from lavita.tin import lavita_tin_hieu_moi as TM
        return TM.quet_luot(goc, bay_gio)
    except Exception:                                                        # noqa: BLE001
        return None


def _ten_cl(goc):
    try:
        from lavita.nghien_cuu import lavita_chien_luoc_giai_doan as GD
        from lavita.tin import lavita_tu_van as TV
        return {x['so']: (x['ten'], TV.danh_gia(x)[0]) for x in (GD.doc(goc) or {}).get('ds') or []}
    except Exception:                                                        # noqa: BLE001
        return None


def moi_vong(goc=None, gui=None, bay_gio=None, coins=None, _gia_tt=None, _quet=None):
    """Goi moi vong lap cua bot. Den moc :00 / :30 (tre <= TRE_TOI_DA phut, chua gui luot nay, ngoai gio yen lang) -> gui. -> 'da_gui' / ly do khong gui."""
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    d = doc(goc)
    if not d.get('bat'):
        return 'tat'
    k, tre = luot(bay_gio)
    if d.get('luot') == k:
        return 'da_gui_luot_nay'
    if tre > TRE_TOI_DA:
        return 'qua_tre'
    import lavita_canh_bao_tm as CB
    d['luot'] = k
    if CB.trong_yen_lang(CB.doc(goc)['cau_hinh']['yen_lang'], bay_gio):
        _ghi(d, goc)
        return 'yen_lang'
    coins = coins or CB._watchlist(goc)
    gia, cu = (_gia_tt or gia_truc_tiep)(coins), None
    if not gia:
        tm = gia_trong_may(goc, coins)
        gia = {s: v[:2] for s, v in tm.items()}
        cu = max((v[2] for v in tm.values()), default=None)
    if not gia:
        _ghi(d, goc)
        return 'khong_co_gia'
    th, cl = (_th(goc, bay_gio) if _quet is None else _quet(goc, bay_gio)), None
    if th is not None:
        cl = _ten_cl(goc)
    text, moi = noi_dung(bay_gio, coins, gia, _khoang_ngay(goc), _xu_huong(goc), d.get('coin') or {}, cu, th, cl)
    (gui or _gui_mac_dinh)(text)
    d['coin'] = moi
    _ghi(d, goc)
    return 'da_gui'


def _gui_mac_dinh(text):
    import lavita_van_hanh as VH
    return VH.gui_telegram(VH._html(text))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    g = GOC
    import lavita_canh_bao_tm as CB
    cs = CB._watchlist(g)
    print(noi_dung(int(time.time() * 1000), cs, gia_truc_tiep(cs) or {s: v[:2] for s, v in gia_trong_may(g, cs).items()}, _khoang_ngay(g), _xu_huong(g), doc(g).get('coin') or {})[0])
