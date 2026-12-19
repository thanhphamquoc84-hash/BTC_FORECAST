# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - THEO DOI TIN HIEU VE SAU (D1, dot 4, 21/11/2026): ghi tin hieu LUC NO XUAT HIEN, den han tu cham dung / sai.
Khac kiem thu qua khu: day la so lieu "tu khi bat dau theo doi", khong the chinh sua sau - de biet chi so / quy tac con dung o hien tai khong.

Hai nguon tin hieu (moi gio, sau khi cap nhat du lieu):
  cs - chi so (D0) co nhan CO GIA TRI hoac NGUOC cua coin dang theo doi, khung 1h / 4h / 8h / 1 ngay, vua bao o nen moi dong.
       Du doan = chieu chi so bao (CO GIA TRI) hoac nguoc lai (NGUOC). Cham sau dung 1 nen: gia dong nen sau so voi gia dong nen bao.
  cl - quy tac chien luoc (R1) co nhan DAT / CHUA DU BANG CHUNG vua thoa dieu kien vao. Cham bang dung bo mo phong (lavita_mo_phong: khop nen sau,
       cat lo / chot loi / het thoi gian giu, co phi va truot gia). Moi coin 1 lenh mot luc. Quy tac DAT -> canh bao Telegram (qua lavita_canh_bao_tm).
So: data\tin_hieu_theo_doi.json (cho = chua den han, xong = 300 tin gan nhat, dem = bo dem cong don). Chi DOC data\btc.sqlite. Khong dat lenh.
Tham khao, khong phai khuyen nghi dau tu.
"""
import json, os, sqlite3, sys, time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # goc repo (file nay nam trong lavita\<nhom>\)
sys.path.insert(0, GOC)
import lavita_chi_so as CSO      # noqa: E402  (phan doc: thu vien chuan)

GIO = 3600000
KHUNG_GIO = {'1h': 1, '4h': 4, '8h': 8, '1d': 24}
NHAN_CS = ('co_gia_tri', 'nguoc')
NHAN_CL = ('dat', 'chua_du')
GIU_XONG, HET_HAN_NGAY, MAU_KET_LUAN = 300, 3, 100
GHI_CHU = 'Số liệu từ khi bắt đầu theo dõi, tự chấm khi đến hạn. Ít tín hiệu thì chưa kết luận được. Tham khảo, không phải khuyến nghị đầu tư.'


def _file(goc=None):
    return os.path.join(goc or GOC, 'data', 'tin_hieu_theo_doi.json')


def doc(goc=None):
    try:
        with open(_file(goc), encoding='utf-8') as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {}
    for k, v in (('cho', []), ('xong', []), ('dem', {}), ('dem_nen', {}), ('dem_cl', {}), ('dem_th', {}), ('dem_adx', {}), ('dem_vg', {}), ('da_ghi', {})):
        d.setdefault(k, v)
    return d


def _ghi(d, goc=None):
    p = _file(goc)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tam', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(p + '.tam', p)


def _gia_dong(c, coin, luc_dong):
    """Gia dong cua nen 1 gio DONG luc luc_dong (ms). Chua co -> None."""
    r = c.execute("SELECT close FROM klines WHERE symbol=? AND interval='1h' AND open_time=?", (coin, luc_dong - GIO)).fetchone()
    return float(r[0]) if r and r[0] else None


# ---------- chi so ----------
def ghi_chi_so(d, c, goc, coins, bay_gio):
    """Them vao d['cho'] cac chi so CO GIA TRI / NGUOC vua bao o nen moi dong. -> so tin moi."""
    th, ht = CSO.doc_tong_hop(goc), (CSO.doc_hien_tai(goc) or {}).get('coin') or {}
    if not th:
        return 0
    moi = 0
    for coin in coins:
        dc = CSO.doc_coin(goc, coin) or {}
        for key, gio in KHUNG_GIO.items():
            t = ((dc.get('khung') or {}).get(key) or {}).get('N1')
            h = (ht.get(coin) or {}).get(key)
            if not t or not h or bay_gio - h['luc'] > gio * GIO:         # tin hieu cua nen cu (lich nghi / may tat): khong ghi bu
                continue
            for ma, sig in h['cs'].items():
                x = t['cs'].get(ma)
                nh = CSO.nhan(x, th['nguong_p']) if x else None
                khoa = 'cs|%s|%s|%s|%d' % (coin, key, ma, h['luc'])
                if not sig or nh not in NHAN_CS or khoa in d['da_ghi']:
                    continue
                gia = _gia_dong(c, coin, h['luc'])
                if not gia:
                    continue
                d['da_ghi'][khoa] = bay_gio
                d['cho'].append(dict(k='cs', coin=coin, khung=key, ma=ma, bao=int(sig), nhan=nh, du_doan=int(sig if nh == 'co_gia_tri' else -sig),
                                     luc=h['luc'], han=h['luc'] + gio * GIO, gia=gia, qua_khu=x['dung'] if nh == 'co_gia_tri' else round(1 - x['dung'], 4)))
                moi += 1
    return moi


def cham_chi_so(d, c, bay_gio):
    """Cham cac tin chi so da den han. -> so tin da cham."""
    con, so, phieu = [], 0, {}
    for e in d['cho']:
        if e['k'] != 'cs' or bay_gio < e['han']:
            con.append(e)
            continue
        g = _gia_dong(c, e['coin'], e['han'])
        if g is None:
            if bay_gio - e['han'] <= HET_HAN_NGAY * 24 * GIO:            # nen chua ve: cho them; qua 3 ngay: bo (khong doan)
                con.append(e)
            continue
        dung = g != e['gia'] and (g > e['gia']) == (e['du_doan'] > 0)
        dem = d['dem'].setdefault('%s|%s|%s|%s' % (e['nhan'], e['coin'], e['khung'], e['ma']), [0, 0])
        dem[0] += 1
        dem[1] += int(dung)
        d['xong'].append(dict(e, gia_sau=g, dung=bool(dung), cham_luc=bay_gio))
        so += 1
        p = phieu.setdefault((e['nhan'], e['coin'], e['khung'], e['luc']), [0, g - e['gia']])
        p[0] += e['du_doan']
    for (nh, coin, key, _), (tong, chenh) in phieu.items():       # 1 NEN = 1 phieu theo da so (cac chi so cung nen tuong quan nhau, khong dem rieng)
        if tong and chenh:
            dem = d['dem_nen'].setdefault('%s|%s|%s' % (nh, coin, key), [0, 0])
            dem[0] += 1
            dem[1] += int((chenh > 0) == (tong > 0))
    d['cho'] = con
    return so


# ---------- chien luoc ----------
def _dk_vao(db_path, coin, cau_hinh):
    """Dieu kien vao cua quy tac co thoa o nen 1 gio moi dong khong. -> (bool, gio dong nen ms). Can pandas."""
    import lavita_mo_phong as MP
    df = MP.doc_nen(db_path, coin, 5, MP.CUA_SO_VUNG + 2 * 168 + 48)
    sig, _ = MP.chi_bao(df, MP.chuan_hoa(dict(cau_hinh, coin='BTCUSDT', ngau_nhien=0)))
    return bool(sig[-1]), int(df['t'].iloc[-1]) + GIO


def _cham_cl(db_path, e, bay_gio):
    """Lenh cua tin hieu e da dong chua. -> None (chua) | dict(lai, ly_do, ra_luc). Can pandas."""
    import numpy as np
    import lavita_mo_phong as MP
    ngay = int((bay_gio - e['luc']) / (24 * GIO)) + 3
    df = MP.doc_nen(db_path, e['coin'], ngay, MP.CUA_SO_VUNG + 2 * 168 + 48)
    ch = MP.chuan_hoa(dict(e['cau_hinh'], coin='BTCUSDT', ngau_nhien=0))
    t = df['t'].to_numpy()
    vt = np.flatnonzero(t == e['luc'] - GIO)
    if not len(vt) or vt[0] + 1 >= len(df):
        return None
    _, tin_ra = MP.chi_bao(df, ch)
    sig = np.zeros(len(df), bool)
    sig[vt[0]] = True
    o, h, l, c = (df[k].to_numpy(float) for k in ('o', 'h', 'l', 'c'))
    lenh = MP.chay_lenh(o, h, l, c, sig, tin_ra, int(vt[0]), ch)[0]
    if not lenh or lenh[0]['mo'] or str(lenh[0].get('ly_do', '')).startswith('hết dữ liệu'):
        return None                                                      # lenh con mo / chua co nen ke tiep de khop: cho gio sau
    x = lenh[0]
    return dict(lai=float(x['lai']), ly_do=x.get('ly_do', ''), ra_luc=int(t[x['ra']]) + GIO)


def ghi_chien_luoc(d, goc, db_path, bay_gio, dk_vao=_dk_vao):
    try:
        with open(os.path.join(goc, 'reports', 'chien_luoc', 'ket_qua.json'), encoding='utf-8') as f:
            ds = json.load(f).get('ds') or []
    except (OSError, ValueError):
        return 0
    dang = {e['coin'] for e in d['cho'] if e['k'] == 'cl'}
    moi = 0
    for x in ds:
        h = x.get('hien_tai') or {}
        if x.get('nhan') not in NHAN_CL or not h.get('cau_hinh') or x['coin'] in dang:
            continue
        try:
            thoa, luc = dk_vao(db_path, x['coin'], h['cau_hinh'])
        except Exception:
            continue
        khoa = 'cl|%s|%d' % (x['coin'], luc)
        if not thoa or khoa in d['da_ghi'] or bay_gio - luc > 2 * GIO:
            continue
        m = x.get('ngoai_mau') or {}
        d['da_ghi'][khoa] = bay_gio
        d['cho'].append(dict(k='cl', coin=x['coin'], nhan=x['nhan'], ten=h.get('ten', ''), cau_hinh=h['cau_hinh'], luc=luc,
                             qua_khu=dict(so_lenh=m.get('so_lenh'), ty_le_thang=m.get('ty_le_thang'), lai_tb=m.get('lai_tb'))))
        moi += 1
    return moi


def cham_chien_luoc(d, db_path, bay_gio, cham_cl=_cham_cl):
    con, so = [], 0
    for e in d['cho']:
        if e['k'] != 'cl':
            con.append(e)
            continue
        try:
            kq = cham_cl(db_path, e, bay_gio)
        except Exception:
            kq = None
        if kq is None:
            if bay_gio - e['luc'] <= (int(e['cau_hinh'].get('ra_giu', 72)) + HET_HAN_NGAY * 24) * GIO:
                con.append(e)
            continue
        dem = d['dem_cl'].setdefault('%s|%s' % (e['nhan'], e['coin']), [0, 0, 0.0])
        dem[0] += 1
        dem[1] += int(kq['lai'] > 0)
        dem[2] += kq['lai']
        d['xong'].append(dict(e, cham_luc=bay_gio, dung=kq['lai'] > 0, **kq))
        so += 1
    d['cho'] = con
    return so


def su_kien_dat(goc=None, bay_gio=None):
    """Quy tac DAT vua thoa dieu kien vao (trong 3 gio qua) -> su kien cho lavita_canh_bao_tm (chong trung o do)."""
    bay_gio = bay_gio or int(time.time() * 1000)
    ra = []
    for e in doc(goc)['cho']:
        if e['k'] != 'cl' or e['nhan'] != 'dat' or bay_gio - e['luc'] > 3 * GIO:
            continue
        q, ten = e.get('qua_khu') or {}, e['coin'].replace('USDT', '')
        ra.append(dict(loai='chien_luoc_vao', coin=e['coin'], khoa='%s|%d' % (e['coin'], e['luc']),
                       tieu_de='%s: quy tắc đã qua kiểm thử vừa thỏa điều kiện vào' % ten,
                       noi_dung='Quy tắc "%s" của %s vừa thỏa điều kiện vào ở nến 1 giờ mới đóng. Kết quả kiểm thử ngoài mẫu trong quá khứ: %s lệnh, thắng %s, '
                                'lãi trung bình mỗi lệnh %s (đã trừ phí). Phần mềm KHÔNG đặt lệnh; tín hiệu này được ghi sổ và tự chấm khi lệnh mô phỏng đóng '
                                '(xem /theodoi). Quá khứ không bảo đảm tương lai.' % (
                                    e.get('ten', ''), ten, q.get('so_lenh', '–'), CSO._pt(q.get('ty_le_thang'), so=0) + '%', CSO._pt(q.get('lai_tb'), True, 2) + '%'),
                       gon=dict(td='%s: một quy tắc đã kiểm thử vừa thỏa điều kiện' % ten,
                                chuyen='quy tắc "%s" vừa thỏa ở nến 1 giờ mới đóng của %s.' % (e.get('ten', ''), ten),
                                qua_khu='khi kiểm thử có %s lần, có lời ở %s số lần, trung bình %s mỗi lần sau phí.' % (
                                    q.get('so_lenh', '–'), CSO._pt(q.get('ty_le_thang'), so=0) + '%', CSO._pt(q.get('lai_tb'), True, 2) + '%'),
                                nghia='phần mềm chỉ ghi sổ để chấm kết quả thật, KHÔNG đặt lệnh. Kết quả cũ không bảo đảm lần này. Xem /theodoi.')))
    return ra


# ---------- tinh huong RSI cuc doan (D7) ----------
PHI_TH, CHOT_TH, GIU_TH, YEN_TH = 0.002, 0.03, 24, 24      # phi vao + ra; muc chot loi sau phi; so gio giu; so nen yen truoc do
# Ket qua do tren QUA KHU ngay 21/11/2026 (lavita_tinh_huong.py, phan kiem 2024-2026, nen 1 gio, da tru phi 0,2%)
TH_QK = {
    'rsi_20': dict(ten='RSI(14) nến 1 giờ dưới 20 (quá bán sâu)', n=1589, co_loi=0.636, lai_chot=0.0028, dung_giu=0.563, lai_giu=0.0083),
    'rsi_80': dict(ten='RSI(14) nến 1 giờ trên 80 (quá mua mạnh)', n=1728, co_loi=0.618, lai_chot=0.0032, dung_giu=0.493, lai_giu=0.0070),
}


def rsi_wilder(dong, n=14):
    """RSI kieu Wilder cho day gia dong (giong lavita_tinh_huong.dieu_kien). -> list cung do dai, None o doan dau."""
    ra = [None] * len(dong)
    len_ = xuong = None
    for i in range(1, len(dong)):
        d = dong[i] - dong[i - 1]
        a, b = max(d, 0.0), max(-d, 0.0)
        len_, xuong = (a, b) if len_ is None else (len_ + (a - len_) / n, xuong + (b - xuong) / n)
        if i >= n:
            ra[i] = 100.0 if xuong <= 0 else 100 - 100 / (1 + len_ / xuong)
    return ra


def _ma_th(r):
    return None if r is None else 'rsi_20' if r < 20 else 'rsi_80' if r > 80 else None


def _universe(goc):
    try:
        with open(os.path.join(goc, 'data', 'universe.json'), encoding='utf-8') as f:
            return [x['symbol'] for x in json.load(f)['coins']]
    except (OSError, ValueError, KeyError):
        return ['BTCUSDT']


def ghi_tinh_huong(d, c, coins, bay_gio):
    """Nen 1 gio vua dong co RSI < 20 / > 80, va 24 nen truoc do khong co cung tinh huong -> ghi so (gia vao = gia dong nen do)."""
    moi = 0
    for coin in coins:
        rows = c.execute("SELECT open_time, close FROM klines WHERE symbol=? AND interval='1h' AND open_time<=? ORDER BY open_time DESC LIMIT 400",
                         (coin, bay_gio - GIO)).fetchall()[::-1]
        if len(rows) < 100 or bay_gio - (rows[-1][0] + GIO) > 2 * GIO:
            continue                                                     # thieu du lieu / nen cuoi qua cu
        r = rsi_wilder([float(x[1]) for x in rows])
        ma = _ma_th(r[-1])
        if not ma or any(_ma_th(x) == ma for x in r[-1 - YEN_TH:-1]):
            continue
        luc = rows[-1][0] + GIO
        khoa = 'th|%s|%s|%d' % (ma, coin, luc)
        if khoa in d['da_ghi']:
            continue
        d['da_ghi'][khoa] = bay_gio
        d['cho'].append(dict(k='th', coin=coin, ma=ma, luc=luc, gia=float(rows[-1][1]), rsi=round(r[-1], 1)))
        moi += 1
    return moi


def cham_tinh_huong(d, c, bay_gio):
    """Du 24 nen sau khi vao: (a) giu du 24 gio roi ban; (b) dat san lenh ban +3% sau phi, khong cham thi ban cuoi 24 gio."""
    con, so = [], 0
    for e in d['cho']:
        if e['k'] != 'th':
            con.append(e)
            continue
        rows = c.execute("SELECT high, close FROM klines WHERE symbol=? AND interval='1h' AND open_time>=? AND open_time<? ORDER BY open_time",
                         (e['coin'], e['luc'], e['luc'] + GIU_TH * GIO)).fetchall()
        if len(rows) < GIU_TH:
            if bay_gio - e['luc'] <= (GIU_TH + HET_HAN_NGAY * 24) * GIO:
                con.append(e)
            continue
        lai_giu = float(rows[-1][1]) / e['gia'] - 1 - PHI_TH
        cham = max(float(x[0]) for x in rows) >= e['gia'] * (1 + CHOT_TH + PHI_TH)
        lai = CHOT_TH if cham else lai_giu
        dem = d['dem_th'].setdefault(e['ma'], [0, 0, 0.0, 0, 0.0, 0])     # n, thang (giu), tong (giu), thang (chot), tong (chot), so lan cham
        dem[0] += 1
        dem[1] += int(lai_giu > 0)
        dem[2] += lai_giu
        dem[3] += int(lai > 0)
        dem[4] += lai
        dem[5] += int(cham)
        d['xong'].append(dict(e, cham_luc=bay_gio, dung=lai > 0, lai=lai, lai_giu=lai_giu, cham=bool(cham)))
        so += 1
    d['cho'] = con
    return so


def su_kien_tinh_huong(goc=None, bay_gio=None):
    """Tinh huong vua xay ra (trong 3 gio qua) -> su kien cho lavita_canh_bao_tm (chong trung o do)."""
    bay_gio = bay_gio or int(time.time() * 1000)
    ra = []
    for e in doc(goc)['cho']:
        if e['k'] != 'th' or bay_gio - e['luc'] > 3 * GIO or e['ma'] not in TH_QK:
            continue
        q, ten = TH_QK[e['ma']], e['coin'].replace('USDT', '')
        ra.append(dict(loai='tinh_huong', coin=e['coin'], khoa='%s|%s|%d' % (e['ma'], e['coin'], e['luc']),
                       tieu_de='%s: %s' % (ten, q['ten']),
                       noi_dung='%s vừa đóng nến 1 giờ với RSI %s. Trong quá khứ (2024–2026, %d lần, nhiều coin, đã trừ phí 0,2%%): giữ 24 giờ thì %s số lần có lời, '
                                'trung bình %s mỗi lần; đặt sẵn lệnh bán +3%% thì %s số lần có lời, trung bình %s mỗi lần. Lúc thường (vào bất kỳ lúc nào) trung bình lỗ nhẹ. '
                                'Chưa tính trượt giá; một lần sai có thể lỗ sâu. Phần mềm KHÔNG đặt lệnh; tình huống này được ghi sổ và tự chấm sau 24 giờ (xem /theodoi; bảng tra đầy đủ: /tinhhuong). '
                                'Quá khứ không bảo đảm tương lai.' % (
                                    ten, ('%.1f' % e['rsi']).replace('.', ','), q['n'], CSO._pt(q['dung_giu'], so=0) + '%', CSO._pt(q['lai_giu'], True, 2) + '%',
                                    CSO._pt(q['co_loi'], so=0) + '%', CSO._pt(q['lai_chot'], True, 2) + '%'),
                       gon=dict(td='%s đang bị %s rất mạnh (nến 1 giờ)' % (ten, 'BÁN' if e['ma'] == 'rsi_20' else 'MUA'),
                                chuyen='chỉ số RSI nến 1 giờ của %s là %s (%s).' % (
                                    ten, ('%.1f' % e['rsi']).replace('.', ','), 'dưới 20 là bán rất mạnh' if e['ma'] == 'rsi_20' else 'trên 80 là mua rất mạnh'),
                                qua_khu='%d lần giống vậy (nhiều coin, 2024–2026): giữ 24 giờ thì có lời ở %s số lần, trung bình %s mỗi lần sau phí.' % (
                                    q['n'], CSO._pt(q['dung_giu'], so=0) + '%', CSO._pt(q['lai_giu'], True, 2) + '%'),
                                nghia='đây là tình huống hiếm; một lần sai có thể lỗ sâu. Phần mềm chỉ ghi sổ và chấm sau 24 giờ, KHÔNG đặt lệnh. Xem /theodoi.')))
    return ra


# ---------- luat ADX "coin dang tang, vua lui manh, BTC khoe" - khung ngay (H3, 22/11/2026) ----------
NGAY = 24 * GIO
ADX_MA = 'adx_lui_manh'
ADX_MUC, ADX_SIGMA, ADX_SO_NEN = 0.01, 1.0, 110     # muc dat san ban (+1% tren gia vao); nen vua dong giam hon 1 lan muc dao dong thuong; so nen ngay de tinh
# Ket qua do tren QUA KHU ngay 22/11/2026 (45 coin khong tinh BTC, nen ngay, phi 0,2%): (truoc 2024, tu 2024)
ADX_QK = dict(ten='Coin đang tăng, vừa lùi mạnh một nến ngày, BTC đang tăng', so_lan=1351, thoi_diem=273, thoi_diem_kiem=115, cham=(0.90, 0.87), lai=(0.0028, 0.0031),
              tang=(0.59, 0.54), khong_cham_dong=(-0.0428, -0.0293), thuong_cham=(0.78, 0.76), thuong_lai=(-0.0017, -0.0019),
              # chay lai bang chinh ham ghi_adx_lui / cham_adx_lui tren du lieu 01/01-20/11/2026: nam yeu hon han so trung binh tu 2024
              nam_2026=dict(so_lan=365, so_ngay=54, cham=0.80, lai=0.0000, tang=0.56, dong=0.0071))
ADX_CHOT = ('ĐANG THEO DÕI (chốt 22/11/2026): khi BTC đang báo TĂNG ở khung ngày (ADX trên 25, +DI lớn hơn −DI), coin cũng đang báo TĂNG mà nến ngày vừa đóng GIẢM MẠNH '
            '(giảm nhiều hơn mức dao động thường của coin đó), thì đỉnh nến ngày kế tiếp cao hơn giá đóng từ 1% ở gần 9 trong 10 lần (lúc thường khoảng 7,5 trong 10). '
            'Những lần không chạm, giá đóng thấp hơn khoảng 3–4%. Không có BTC tăng thì luật này không đúng. Lợi thế nhỏ, chỉ cho 1 nến ngày.')


def _nen_ngay(c, coin, bay_gio):
    import lavita_adx as AD
    r = c.execute("SELECT open_time, high, low, close FROM klines WHERE symbol=? AND interval='1h' AND open_time<=? ORDER BY open_time DESC LIMIT ?",
                  (coin, bay_gio - GIO, (ADX_SO_NEN + 1) * 24)).fetchall()[::-1]
    return AD.gop([(int(t), float(h), float(l), float(cl)) for t, h, l, cl in r], 24)[-ADX_SO_NEN:] if r else []


def _adx_ngay(nen):
    """-> (ket luan ADX +1/0/-1, ADX, nen vua dong tang giam bao nhieu lan muc dao dong thuong 50 nen) ; None neu chua du nen."""
    import math
    import lavita_adx as AD
    x = AD.tinh_khung(nen)
    if not x or len(nen) < 52:
        return None
    c = [n[3] for n in nen]
    r = [math.log(c[i] / c[i - 1]) for i in range(len(c) - 50, len(c))]
    tb = sum(r) / len(r)
    sig = math.sqrt(sum((v - tb) ** 2 for v in r) / (len(r) - 1))
    return (x['tt'], x['adx'], r[-1] / sig) if sig > 0 else None


def ghi_adx_lui(d, c, coins, bay_gio, vg=None):
    """Moi ngay 1 lan, khi nen ngay (UTC) vua dong: BTC bao TANG + coin bao TANG + nen ngay vua dong giam hon 1 sigma -> ghi so (gia vao = gia dong nen ngay)."""
    ngay = bay_gio // NGAY * NGAY                       # gio DONG cua nen ngay moi nhat
    if d.get('adx_ngay') == ngay:
        return 0
    btc = _nen_ngay(c, 'BTCUSDT', bay_gio)
    if not btc or btc[-1][0] != ngay:
        return 0                                        # nen ngay cua BTC chua du 24 gio -> lan sau thu lai (chua danh dau)
    d['adx_ngay'] = ngay
    b = _adx_ngay(btc)
    if not b or b[0] != 1:
        return 0
    moi = 0
    for coin in coins:
        if coin == 'BTCUSDT':
            continue
        nen = _nen_ngay(c, coin, bay_gio)
        if not nen or nen[-1][0] != ngay:
            continue
        x = _adx_ngay(nen)
        if vg and x and x[0] == 1:                      # H5: to hop ADX + vung gia (coin TANG + BTC TANG) - ghi lenh cho mo phong
            try:
                ghi_vung_gia(d, c, coin, ngay, nen[-1][3], x[1], vg, bay_gio)
            except Exception:
                pass
        if not x or x[0] != 1 or x[2] >= -ADX_SIGMA:
            continue
        khoa = 'adx|%s|%s|%d' % (ADX_MA, coin, ngay)
        if khoa in d['da_ghi']:
            continue
        d['da_ghi'][khoa] = bay_gio
        d['cho'].append(dict(k='adx', coin=coin, ma=ADX_MA, luc=ngay, gia=nen[-1][3], adx=round(x[1], 1), lui=round(x[2], 2), btc_adx=round(b[1], 1)))
        moi += 1
    return moi


def cham_adx_lui(d, c, bay_gio):
    """Du nen ngay ke tiep: dinh >= gia vao + 1% -> coi nhu ban duoc o +1%; khong thi tinh gia dong nen ngay ke tiep. Tru phi PHI_TH."""
    con, so = [], 0
    for e in d['cho']:
        if e['k'] != 'adx':
            con.append(e)
            continue
        rows = c.execute("SELECT high, close FROM klines WHERE symbol=? AND interval='1h' AND open_time>=? AND open_time<? ORDER BY open_time",
                         (e['coin'], e['luc'], e['luc'] + NGAY)).fetchall() if bay_gio >= e['luc'] + NGAY else []
        if len(rows) < 22:
            if bay_gio - e['luc'] <= (24 + HET_HAN_NGAY * 24) * GIO:
                con.append(e)
            continue
        dong = float(rows[-1][1]) / e['gia'] - 1
        cham = max(float(x[0]) for x in rows) >= e['gia'] * (1 + ADX_MUC)
        lai = (ADX_MUC if cham else dong) - PHI_TH
        dem = d['dem_adx'].setdefault(e['ma'], [0, 0, 0.0, 0, 0.0])      # n, so lan cham +1%, tong lai dat san ban (sau phi), so lan nen sau tang, tong gia dong nen sau
        dem[0] += 1
        dem[1] += int(cham)
        dem[2] += lai
        dem[3] += int(dong > 0)
        dem[4] += dong
        d['xong'].append(dict(e, cham_luc=bay_gio, dung=bool(cham), lai=lai, dong=dong, cham=bool(cham)))
        so += 1
    d['cho'] = con
    return so


# ---------- to hop ADX + VUNG GIA khung ngay (H5, 22/11/2026): coin TANG + BTC TANG, dat mua cho o can duoi bien do 70%, ban o gia dong cu ----------
VG_MA = 'vg_tang_can_duoi'
VG_MUC = '70'
# Ket qua do tren QUA KHU ngay 22/11/2026 (45 coin khong tinh BTC, mo phong bang nen 1 gio, phi 0,2%, tinh THEO LAN KHOP): nam -> (so lan khop, ty le co loi, loi tb)
VG_QK = dict(ten='Coin TĂNG + BTC TĂNG: đặt mua chờ ở cận dưới biên độ 70%, bán ở giá đóng cũ', khop=0.15, so_lan_kiem=791, so_ngay_kiem=119, lai_kiem=0.0053, giua_kiem=0.0040,
             te_5=-0.053, te_nhat=-0.146, ngay_te_nhat=-0.070,
             nam={'2020': (251, 0.59, 0.0107), '2021': (225, 0.66, 0.0289), '2022': (23, 0.52, 0.0072), '2023': (431, 0.59, 0.0078),
                  '2024': (254, 0.60, 0.0102), '2025': (161, 0.58, 0.0041), '2026': (376, 0.55, 0.0025)})
VG_CHOT = ('ĐANG THEO DÕI (22/11/2026): khi nến ngày đóng mà cả BTC và coin đều báo TĂNG (ADX), một lệnh mua chờ đặt ở cận dưới biên độ 70% của ngày tới '
           '(thấp hơn giá đóng khoảng 1,45 lần mức dao động một ngày) khớp khoảng 15% số lần; khớp rồi thì đặt bán ở giá đóng cũ, không chạm thì bán cuối ngày. '
           'Trong quá khứ mỗi lần khớp trung bình có lời nhỏ sau phí ở mọi năm 2020–2026, nhưng mỏng dần (2026: +0,25%) và không có cắt lỗ (lần xấu nhất −14,6%). '
           'Lợi thế đến từ vùng giá; ADX chỉ giúp kết quả đều hơn.')


def _can_duoi(c, coin, luc, gia, tk):
    """Can duoi bien do 70% cua ngay toi, tinh tu nen 1 gio DONG truoc `luc` (giong lavita_bien_do.tinh_hien_tai). -> gia dat mua hoac None."""
    import lavita_bien_do as BD
    r = c.execute("SELECT close FROM klines WHERE symbol=? AND interval='1h' AND open_time<? ORDER BY open_time DESC LIMIT ?", (coin, luc, BD.CUA_SO_TV + BD.SPAN * 6)).fetchall()[::-1]
    hs = ((tk.get('he_so') or {}).get('1d') or {}).get(VG_MUC)
    if len(r) < BD.SPAN * 3 or not hs:
        return None
    s, tv = BD.sigma_hien_tai([float(x[0]) for x in r], None)
    s = BD.keo(s, tv, BD.g_cua(tk, '1d')) * 24 ** 0.5
    return gia * (1 - hs['B'] * s) if 0 < hs['B'] * s < 0.9 else None


def ghi_vung_gia(d, c, coin, ngay, gia, adx, tk, bay_gio):
    """Ghi 1 lenh cho mo phong (goi tu ghi_adx_lui khi BTC TANG va coin TANG). -> True neu ghi moi."""
    khoa = 'vg|%s|%s|%d' % (VG_MA, coin, ngay)
    if khoa in d['da_ghi']:
        return False
    mua = _can_duoi(c, coin, ngay, gia, tk)
    if not mua:
        return False
    d['da_ghi'][khoa] = bay_gio
    d['cho'].append(dict(k='vg', coin=coin, ma=VG_MA, luc=ngay, gia=gia, mua=mua, ban=gia, adx=round(adx, 1)))
    return True


def cham_vung_gia(d, c, bay_gio):
    """Het ngay ke tiep: lenh mua khop khi day 1 nen gio <= gia dat; chi tinh ban o gia dong cu tu nen SAU nen khop; khong cham thi ban o gia dong cuoi ngay. Tru phi."""
    con, so = [], 0
    for e in d['cho']:
        if e['k'] != 'vg':
            con.append(e)
            continue
        rows = c.execute("SELECT high, low, close FROM klines WHERE symbol=? AND interval='1h' AND open_time>=? AND open_time<? ORDER BY open_time",
                         (e['coin'], e['luc'], e['luc'] + NGAY)).fetchall() if bay_gio >= e['luc'] + NGAY else []
        if len(rows) < 22:
            if bay_gio - e['luc'] <= (24 + HET_HAN_NGAY * 24) * GIO:
                con.append(e)
            continue
        k = next((i for i, x in enumerate(rows) if float(x[1]) <= e['mua']), None)
        dem = d['dem_vg'].setdefault(e['ma'], [0, 0, 0, 0.0, 0])          # so lenh dat, so lan khop, so lan co loi, tong loi (sau phi), so lan ban duoc o gia dong cu
        dem[0] += 1
        if k is None:
            d['xong'].append(dict(e, cham_luc=bay_gio, khop=False, dung=False, lai=0.0))
        else:
            cham = any(float(x[0]) >= e['ban'] for x in rows[k + 1:])
            lai = (e['ban'] if cham else float(rows[-1][2])) / e['mua'] - 1 - PHI_TH
            dem[1] += 1
            dem[2] += int(lai > 0)
            dem[3] += lai
            dem[4] += int(cham)
            d['xong'].append(dict(e, cham_luc=bay_gio, khop=True, dung=lai > 0, lai=lai, cham=bool(cham)))
        so += 1
    d['cho'] = con
    return so


def tom_tat_vg(goc=None):
    """To hop ADX + vung gia dang theo doi: cau chot + so qua khu + so tu khi theo doi + lenh cho dang dat. Cho trang ADX, ban tin, bot."""
    d = doc(goc)
    v = d['dem_vg'].get(VG_MA) or [0, 0, 0, 0.0, 0]
    xong = [e for e in d['xong'] if e.get('k') == 'vg']
    return dict(ma=VG_MA, chot=VG_CHOT, qua_khu=VG_QK, phi=PHI_TH, dat=v[0], khop=v[1], thang=v[2], lai_tb=v[3] / v[1] if v[1] else None, cham=v[4], du=v[1] >= MAU_KET_LUAN,
                so_ngay=len({e['luc'] for e in xong if e.get('khop')}),
                cho=[dict(coin=e['coin'], luc=e['luc'], gia=e['gia'], mua=e['mua'], ban=e['ban']) for e in d['cho'] if e['k'] == 'vg'],
                gan_day=[dict(coin=e['coin'], luc=e['luc'], mua=e['mua'], khop=e['khop'], lai=e['lai'], cham=e.get('cham', False)) for e in xong][-40:][::-1])


def tom_tat_adx(goc=None):
    """Luat ADX dang theo doi: cau chot + so qua khu + so tu khi theo doi + cac lan dang cho cham. Cho trang ADX va bot."""
    d = doc(goc)
    v = d['dem_adx'].get(ADX_MA) or [0, 0, 0.0, 0, 0.0]
    ngay = sorted({e['luc'] for e in d['xong'] if e.get('k') == 'adx'})
    return dict(ma=ADX_MA, chot=ADX_CHOT, qua_khu=ADX_QK, muc=ADX_MUC, phi=PHI_TH, bat_dau=d.get('adx_bat_dau'), kiem_luc=d.get('adx_ngay'),
                n=v[0], cham=v[1], lai_tb=v[2] / v[0] if v[0] else None, tang=v[3], dong_tb=v[4] / v[0] if v[0] else None, so_ngay=len(ngay), du=v[0] >= MAU_KET_LUAN,
                cho=[dict(coin=e['coin'], luc=e['luc'], gia=e['gia'], adx=e.get('adx'), lui=e.get('lui')) for e in d['cho'] if e['k'] == 'adx'],
                gan_day=[dict(coin=e['coin'], luc=e['luc'], gia=e['gia'], cham=e['cham'], lai=e['lai'], dong=e['dong']) for e in d['xong'] if e.get('k') == 'adx'][-10:][::-1])


# ---------- chay moi gio ----------
def _watchlist(goc):
    try:
        import lavita_canh_bao_tm as CB
        return CB._watchlist(goc)
    except Exception:
        return ['BTCUSDT']


def chay(goc=None, db_path=None, bay_gio=None, coins=None, dk_vao=_dk_vao, cham_cl=_cham_cl, coins_adx=None):
    """1 lan: cham tin den han + ghi tin moi. -> dict(moi_cs, cham_cs, moi_cl, cham_cl)."""
    goc = goc or GOC
    db_path = db_path or os.path.join(goc, 'data', 'btc.sqlite')
    bay_gio = bay_gio or int(time.time() * 1000)
    if not os.path.isfile(db_path):
        return dict(loi='chưa có dữ liệu')
    d = doc(goc)
    d.setdefault('bat_dau', bay_gio)
    c = sqlite3.connect('file:%s?mode=ro' % db_path.replace('\\', '/'), uri=True, timeout=30)
    try:
        kq = dict(cham_cs=cham_chi_so(d, c, bay_gio), moi_cs=ghi_chi_so(d, c, goc, coins or _watchlist(goc), bay_gio))
        kq.update(cham_th=cham_tinh_huong(d, c, bay_gio), moi_th=ghi_tinh_huong(d, c, coins or _universe(goc), bay_gio))
        d.setdefault('adx_bat_dau', bay_gio)
        try:                                         # H3: luat ADX khung ngay - loi rieng khong lam hong so
            kq.update(cham_adx=cham_adx_lui(d, c, bay_gio), cham_vg=cham_vung_gia(d, c, bay_gio))
            so_vg = sum(1 for e in d['cho'] if e['k'] == 'vg')
            kq.update(moi_adx=ghi_adx_lui(d, c, coins_adx or _universe(goc), bay_gio, vg=__import__('lavita_bien_do').doc_thong_ke(goc)))
            kq['moi_vg'] = sum(1 for e in d['cho'] if e['k'] == 'vg') - so_vg
        except Exception as e:
            kq['loi_adx'] = '%s: %s' % (type(e).__name__, e)
    finally:
        c.close()
    kq.update(cham_cl=cham_chien_luoc(d, db_path, bay_gio, cham_cl), moi_cl=ghi_chien_luoc(d, goc, db_path, bay_gio, dk_vao))
    d['xong'] = d['xong'][-GIU_XONG:]
    moc = bay_gio - 14 * 24 * GIO
    d['da_ghi'] = {k: v for k, v in d['da_ghi'].items() if v >= moc}
    d['cap_nhat'] = bay_gio
    _ghi(d, goc)
    return kq


def moi_gio(goc=None, db_path=None, log=None):
    """Goi tu lich moi gio. Khong bao gio nem loi."""
    try:
        kq = chay(goc, db_path)
        if log and any(kq.get(k) for k in ('moi_cs', 'cham_cs', 'moi_cl', 'cham_cl', 'moi_th', 'cham_th', 'moi_adx', 'cham_adx', 'moi_vg', 'cham_vg', 'loi_adx')):
            log('Theo doi tin hieu: %s' % kq)
    except Exception as e:
        if log:
            log('Theo doi tin hieu loi: %s' % e)


# ---------- tom tat (trang + bot) ----------
def tom_tat(goc=None):
    d = doc(goc)
    cs = {}
    for k, (n, dg) in d['dem_nen'].items():
        nh, coin, key = k.split('|')
        for khoa in ((nh, 'tat_ca', 'tat_ca'), (nh, coin, key)):
            o = cs.setdefault(khoa, [0, 0])
            o[0] += n
            o[1] += dg

    def dong(nh, coin, key, v):
        lo, hi = CSO.wilson(v[1], v[0])
        return dict(nhan=nh, coin=coin, khung=key, n=v[0], dung=v[1], ty_le=v[1] / v[0] if v[0] else None, lo=lo, hi=hi, du=v[0] >= MAU_KET_LUAN)
    bang = [dong(*k, v) for k, v in sorted(cs.items(), key=lambda r: (r[0][0], r[0][1] != 'tat_ca', r[0][1], list(KHUNG_GIO).index(r[0][2]) if r[0][2] in KHUNG_GIO else -1))]
    cl = [dict(nhan=k.split('|')[0], coin=k.split('|')[1], n=v[0], thang=v[1], lai_tb=v[2] / v[0] if v[0] else None) for k, v in sorted(d['dem_cl'].items())]
    return dict(co=bool(d.get('bat_dau')), bat_dau=d.get('bat_dau'), cap_nhat=d.get('cap_nhat'), cho_cs=sum(1 for e in d['cho'] if e['k'] == 'cs'),
                cho_cl=[dict(coin=e['coin'], ten=e.get('ten', ''), nhan=e['nhan'], luc=e['luc']) for e in d['cho'] if e['k'] == 'cl'],
                th=[dict(ma=k, ten=TH_QK.get(k, {}).get('ten', k), n=v[0], thang_giu=v[1], lai_giu=v[2] / v[0] if v[0] else None, thang_chot=v[3],
                         lai_chot=v[4] / v[0] if v[0] else None, cham=v[5], qua_khu=TH_QK.get(k)) for k, v in sorted(d['dem_th'].items())],
                cho_th=[dict(coin=e['coin'], ma=e['ma'], luc=e['luc'], gia=e['gia'], rsi=e.get('rsi')) for e in d['cho'] if e['k'] == 'th'],
                cs=bang, cl=cl, gan_day=d['xong'][-12:][::-1], mau_ket_luan=MAU_KET_LUAN, ghi_chu=GHI_CHU)


def van_ban(goc=None):
    t = tom_tat(goc)
    if not t['co']:
        return 'Chưa bắt đầu theo dõi tín hiệu (tự chạy trong lần cập nhật mỗi giờ).'
    ngay = time.strftime('%d/%m/%Y', time.localtime(t['bat_dau'] / 1000))
    ten_nh = {'co_gia_tri': 'Chỉ số CÓ GIÁ TRỊ', 'nguoc': 'Chỉ số hay NGƯỢC (đọc ngược lại)'}
    # B5 (19/12/2026): chia muc theo mau chung
    m_cs, m_cl, m_th, m_adx = [], [], [], []
    tong = [x for x in t['cs'] if x['coin'] == 'tat_ca']
    if not tong:
        m_cs.append('Chỉ số: chưa có tín hiệu nào đến hạn chấm (đang chờ %d).' % t['cho_cs'])
    for x in tong:
        m_cs.append('%s: %d nến có tín hiệu đã chấm, đúng %s%% (khoảng 95%%: %s–%s%%)%s.' % (
            ten_nh[x['nhan']], x['n'], CSO._pt(x['ty_le']), CSO._pt(x['lo']), CSO._pt(x['hi']), '' if x['du'] else ' – còn ít, chưa kết luận'))
    if t['cl']:
        for x in t['cl']:
            m_cl.append('Chiến lược %s (%s): %d lệnh mô phỏng đã đóng, thắng %d, lãi TB mỗi lệnh %s%%.' % (
                x['coin'].replace('USDT', ''), 'ĐẠT' if x['nhan'] == 'dat' else 'chưa đủ bằng chứng', x['n'], x['thang'], CSO._pt(x['lai_tb'], True, 2)))
    else:
        m_cl.append('Chiến lược: chưa có lệnh mô phỏng nào đóng.')
    if t['cho_cl']:
        m_cl.append('Đang theo dõi lệnh mô phỏng: ' + ', '.join(x['coin'].replace('USDT', '') for x in t['cho_cl']) + '.')
    for x in t['th']:
        m_th.append('Tình huống %s: %d lần đã chấm; giữ 24 giờ: %d lần có lời, trung bình %s%% mỗi lần; đặt sẵn bán +3%%: %d lần có lời (%d lần chạm), trung bình %s%%%s.' % (
            x['ten'], x['n'], x['thang_giu'], CSO._pt(x['lai_giu'], True, 2), x['thang_chot'], x['cham'], CSO._pt(x['lai_chot'], True, 2),
            '' if x['n'] >= MAU_KET_LUAN else ' – còn ít, chưa kết luận'))
    if not t['th']:
        m_th.append('Tình huống RSI cực đoan (dưới 20 / trên 80, nến 1 giờ): chưa có lần nào đủ 24 giờ để chấm.')
    if t['cho_th']:
        m_th.append('Tình huống đang chờ chấm: ' + ', '.join('%s (RSI %s)' % (x['coin'].replace('USDT', ''), ('%.0f' % x['rsi']) if x.get('rsi') is not None else '?')
                                                              for x in t['cho_th']) + '.')
    a = tom_tat_adx(goc)
    if a['n']:
        m_adx.append('Luật ADX (coin đang tăng, vừa lùi mạnh, BTC tăng – khung ngày): %d lần đã chấm trong %d ngày; đỉnh nến ngày kế tiếp chạm +1%%: %d lần; '
                  'đặt sẵn bán +1%%: trung bình %s%% mỗi lần sau phí%s.' % (a['n'], a['so_ngay'], a['cham'], CSO._pt(a['lai_tb'], True, 2), '' if a['du'] else ' – còn ít, chưa kết luận'))
    else:
        m_adx.append('Luật ADX (coin đang tăng, vừa lùi mạnh, BTC tăng – khung ngày): chưa có lần nào được chấm.')
    g = tom_tat_vg(goc)
    if g['dat']:
        m_adx.append('ADX + vùng giá (coin TĂNG + BTC TĂNG, mua chờ ở cận dưới biên độ 70%%): %d lệnh chờ đã chấm, khớp %d; %d lần có lời, trung bình %s%% mỗi lần khớp sau phí%s.' % (
            g['dat'], g['khop'], g['thang'], CSO._pt(g['lai_tb'], True, 2) if g['khop'] else '–', '' if g['du'] else ' – còn ít, chưa kết luận'))
    if g['cho']:
        m_adx.append('ADX + vùng giá: đang có %d lệnh chờ mô phỏng (%s).' % (len(g['cho']), ', '.join(x['coin'].replace('USDT', '') for x in g['cho'][:12])))
    if a['cho']:
        m_adx.append('Luật ADX đang chờ chấm: ' + ', '.join(x['coin'].replace('USDT', '') for x in a['cho']) + '.')
    from lavita.tin import lavita_mau as M
    co = next((x for x in tong if x['nhan'] == 'co_gia_tri'), None)
    kl = []
    if co:
        kl.append('chỉ số CÓ GIÁ TRỊ đúng %s%% (%d lần, khoảng 95%%: %s–%s%%) – %s' % (
            CSO._pt(co['ty_le']), co['n'], CSO._pt(co['lo']), CSO._pt(co['hi']),
            'hơn đoán mò thật' if co['lo'] > 0.5 else ('chưa đủ để kết luận' if not co['du'] else 'chưa chắc hơn đoán mò')))
    if t['cl']:
        n_ = sum(x['n'] for x in t['cl'])
        kl.append('chiến lược theo coin (mô phỏng): %d lệnh đã đóng, thắng %d, TB %s%%/lệnh' % (
            n_, sum(x['thang'] for x in t['cl']), CSO._pt(sum(x['lai_tb'] * x['n'] for x in t['cl']) / n_, True, 2)))
    muc = [(ten, ds) for ten, ds in (('CHỈ SỐ', m_cs), ('CHIẾN LƯỢC THEO COIN (lệnh mô phỏng)', m_cl), ('TÌNH HUỐNG RSI CỰC ĐOAN', m_th), ('LUẬT ADX', m_adx)) if ds]
    kq = M.tin('THEO DÕI TÍN HIỆU VỀ SAU (từ %s)' % ngay[:5], (lambda k: k[:1].upper() + k[1:])('; '.join(kl) or 'chưa có gì đến hạn chấm'), muc,
               ghi='Tự chấm khi đến hạn; ít tín hiệu thì chưa kết luận.', luc_so_lieu=int(time.time() * 1000))
    return kq.replace('(TỪ %s)' % ngay[:5], '(từ %s)' % ngay[:5])


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass
    print(chay())
    print(van_ban())
