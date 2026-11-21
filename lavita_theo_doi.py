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

GOC = os.path.dirname(os.path.abspath(__file__))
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
    for k, v in (('cho', []), ('xong', []), ('dem', {}), ('dem_nen', {}), ('dem_cl', {}), ('da_ghi', {})):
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
                                    e.get('ten', ''), ten, q.get('so_lenh', '–'), CSO._pt(q.get('ty_le_thang'), so=0) + '%', CSO._pt(q.get('lai_tb'), True, 2) + '%')))
    return ra


# ---------- chay moi gio ----------
def _watchlist(goc):
    try:
        import lavita_canh_bao_tm as CB
        return CB._watchlist(goc)
    except Exception:
        return ['BTCUSDT']


def chay(goc=None, db_path=None, bay_gio=None, coins=None, dk_vao=_dk_vao, cham_cl=_cham_cl):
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
        if log and any(kq.get(k) for k in ('moi_cs', 'cham_cs', 'moi_cl', 'cham_cl')):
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
                cs=bang, cl=cl, gan_day=d['xong'][-12:][::-1], mau_ket_luan=MAU_KET_LUAN, ghi_chu=GHI_CHU)


def van_ban(goc=None):
    t = tom_tat(goc)
    if not t['co']:
        return 'Chưa bắt đầu theo dõi tín hiệu (tự chạy trong lần cập nhật mỗi giờ).'
    ngay = time.strftime('%d/%m/%Y', time.localtime(t['bat_dau'] / 1000))
    ten_nh = {'co_gia_tri': 'Chỉ số CÓ GIÁ TRỊ', 'nguoc': 'Chỉ số hay NGƯỢC (đọc ngược lại)'}
    ra = ['THEO DÕI TÍN HIỆU VỀ SAU – từ %s' % ngay]
    tong = [x for x in t['cs'] if x['coin'] == 'tat_ca']
    if not tong:
        ra.append('• Chỉ số: chưa có tín hiệu nào đến hạn chấm (đang chờ %d).' % t['cho_cs'])
    for x in tong:
        ra.append('• %s: %d nến có tín hiệu đã chấm, đúng %s%% (khoảng 95%%: %s–%s%%)%s.' % (
            ten_nh[x['nhan']], x['n'], CSO._pt(x['ty_le']), CSO._pt(x['lo']), CSO._pt(x['hi']), '' if x['du'] else ' – còn ít, chưa kết luận'))
    if t['cl']:
        for x in t['cl']:
            ra.append('• Chiến lược %s (%s): %d lệnh mô phỏng đã đóng, thắng %d, lãi TB mỗi lệnh %s%%.' % (
                x['coin'].replace('USDT', ''), 'ĐẠT' if x['nhan'] == 'dat' else 'chưa đủ bằng chứng', x['n'], x['thang'], CSO._pt(x['lai_tb'], True, 2)))
    else:
        ra.append('• Chiến lược: chưa có lệnh mô phỏng nào đóng.')
    if t['cho_cl']:
        ra.append('• Đang theo dõi lệnh mô phỏng: ' + ', '.join(x['coin'].replace('USDT', '') for x in t['cho_cl']) + '.')
    return '\n'.join(ra + ['', t['ghi_chu']])


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass
    print(chay())
    print(van_ban())
