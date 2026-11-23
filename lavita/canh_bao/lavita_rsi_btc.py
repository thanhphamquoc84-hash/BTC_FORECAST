# -*- coding: utf-8 -*-
"""LAVITA H7 (22/11/2026) - RSI(14) NEN NGAY cua BTC: so lieu hien tai + tien le trong lich su + CANH BAO khi nen ngay vua dong vuot 1 moc.
Chi thu vien chuan, chi DOC data\\btc.sqlite. Nen ngay gop tu nen 1 gio, dong luc 00:00 UTC (07:00 gio Viet Nam).

Moc canh bao (so sanh nen ngay vua dong voi nen truoc do):
  xuong_30   RSI vua xuong duoi 30          xuong_20   RSI vua xuong duoi 20 (ke ca lan thu hai)
  len_30     RSI tro lai tren 30            len_70     RSI vua len tren 70
  tang_10    nen ngay tang tu 10%           giam_10    nen ngay giam tu 10%
Moi ngay toi da 1 tin (gop cac moc cung xay ra). Cau "da tung ra sao" lay tu phep do ngay 22/11/2026 (docs\\H_ADX_QUA_TRINH.md buoc 18-22).
Tham khao, khong phai khuyen nghi dau tu. Phan mem KHONG dat lenh.
"""
import os
import sqlite3
import sys
import time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
GIO = 3600000
COIN = 'BTCUSDT'
BO_DAU = 70                 # so nen ngay dau bo qua (RSI chua on dinh)
NGAY_LON = 0.10             # nen ngay tang / giam tu 10%
MOI_TRONG_GIO = 30          # chi bao khi nen ngay vua dong trong vong 30 gio (lan cap nhat co the cham / bi bo)
TEN_MOC = dict(xuong_30='RSI nến ngày xuống dưới 30', xuong_20='RSI nến ngày xuống dưới 20', len_30='RSI nến ngày trở lại trên 30', len_70='RSI nến ngày lên trên 70',
               tang_10='nến ngày tăng từ 10%', giam_10='nến ngày giảm từ 10%')
TEN_GON = dict(xuong_30='BTC bắt đầu bị bán quá mức', xuong_20='BTC bị bán rất mạnh (hiếm gặp)', len_30='BTC hết bị bán quá mức', len_70='BTC đang được mua mạnh',
               tang_10='BTC tăng từ 10% trong một ngày', giam_10='BTC giảm từ 10% trong một ngày')       # K2: tieu de de hieu
# Da tung ra sao (do ngay 22/11/2026, BTC nen ngay tu 11/2019; rat it lan - chi de biet, khong phai du bao)
DA_TUNG = dict(
    xuong_30='Trong 22 đợt RSI nến ngày của BTC xuống dưới 30, sau 7 ngày giá cao hơn ở 12 đợt; đáy thường sâu thêm khoảng 8% trước khi hồi; 4 đợt gần nhất (2025–2026) đều thấp hơn sau 30 ngày.',
    xuong_20='RSI nến ngày của BTC dưới 20 rất hiếm (5 đợt từ 2019). Hai đợt bật trên 10% ngay hôm sau thì đáy đúng ở ngày đó; hai đợt hôm sau gần như đứng im thì đáy thật đến sau 24–27 ngày.',
    len_30='Trong 4 đợt RSI dưới 20 trước đây, RSI trở lại trên 30 sau 1–11 ngày. Ở hai đợt, giá sau đó vẫn tạo đáy thấp hơn – RSI hết quá bán KHÔNG có nghĩa giá đã lên lại.',
    len_70='RSI cao là giá ĐANG mạnh, không phải tín hiệu sắp giảm: trong 17 đợt RSI nến ngày lên trên 75, có 13 đợt giá cao hơn sau 30 ngày.',
    tang_10='Hai đợt quá bán hồi tốt (3/2020, 2/2026) đều có một ngày bật trên 10% ngay sau ngày thấp nhất, và đáy không bị phá trong 30 ngày sau. Chỉ có 2 tiền lệ.',
    giam_10='Hai lần BTC giảm trên 10% trong một ngày khi đang quá bán (3/2020, 2/2026), hôm sau đều bật trên 12%. Chỉ có 2 tiền lệ.')
GHI_CHU = 'Tiền lệ rất ít lần – chỉ để biết đã từng ra sao, không phải dự báo. Tham khảo, không phải khuyến nghị đầu tư. Phần mềm KHÔNG đặt lệnh.'


def rsi_ngay(c, bay_gio, coin=COIN):
    """c: ket noi sqlite (chi doc). -> dict RSI nen ngay DA DONG moi nhat + chuoi ngay duoi 30 / tren 70 + tien le; None neu thieu du lieu."""
    import lavita_adx as AD
    import lavita_theo_doi as TD
    r = c.execute("SELECT open_time, high, low, close FROM klines WHERE symbol=? AND interval='1h' AND open_time<=? ORDER BY open_time", (coin, bay_gio - GIO)).fetchall()
    nen = AD.gop([(int(t), float(h), float(l), float(cl)) for t, h, l, cl in r], 24)
    if len(nen) < BO_DAU + 30:
        return None
    gia = [x[3] for x in nen]
    rsi = TD.rsi_wilder(gia)
    duoi, tren, k1, k2 = [0] * len(gia), [0] * len(gia), 0, 0
    for i in range(BO_DAU, len(gia)):
        k1 = k1 + 1 if rsi[i] < 30 else 0
        k2 = k2 + 1 if rsi[i] > 70 else 0
        duoi[i], tren[i] = k1, k2
    ra = dict(rsi=rsi[-1], rsi_truoc=rsi[-2], gia=gia[-1], gia_truoc=gia[-2], thay_doi=gia[-1] / gia[-2] - 1, luc=nen[-1][0], duoi_30=duoi[-1], tren_70=tren[-1],
              so_ngay=len(gia) - BO_DAU, ngay_duoi_20=sum(1 for v in rsi[BO_DAU:] if v < 20), tu_nam=time.gmtime(nen[BO_DAU][0] / 1000).tm_year, tien_le=None)
    ds, ten = (duoi, 'dưới 30') if duoi[-1] else (tren, 'trên 70') if tren[-1] else (None, None)
    if ds:
        moc = min(ds[-1], 7)                              # dot hien tai da sang ngay thu k: lay tien le o ngay thu min(k, 7) de con du so lan
        dau_dot = len(gia) - ds[-1]                       # vi tri ngay dau cua dot hien tai -> khong lay chinh dot nay lam tien le
        vt = [i for i in range(BO_DAU, dau_dot) if ds[i] == moc]
        s7 = sorted(gia[i + 7] / gia[i] - 1 for i in vt if i + 7 < len(gia))
        s30 = [gia[i + 30] / gia[i] - 1 for i in vt if i + 30 < len(gia)]
        ra['tien_le'] = dict(ten=ten, moc=moc, n7=len(s7), len7=sum(1 for v in s7 if v > 0), giua7=(s7[len(s7) // 2] if len(s7) % 2 else (s7[len(s7) // 2 - 1] + s7[len(s7) // 2]) / 2) if s7 else None,
                             n30=len(s30), len30=sum(1 for v in s30 if v > 0))
    return ra


def cac_moc(rsi_truoc, rsi, thay_doi):
    """-> danh sach ma moc vua vuot o nen ngay vua dong."""
    ra = []
    if rsi < 20 <= rsi_truoc:
        ra.append('xuong_20')
    elif rsi < 30 <= rsi_truoc:
        ra.append('xuong_30')
    if rsi >= 30 > rsi_truoc:
        ra.append('len_30')
    if rsi > 70 >= rsi_truoc:
        ra.append('len_70')
    if thay_doi >= NGAY_LON:
        ra.append('tang_10')
    elif thay_doi <= -NGAY_LON:
        ra.append('giam_10')
    return ra


def _so(v, so=1):
    return ('%.*f' % (so, v)).replace('.', ',')


def _pt(v, so=1):
    return ('%+.*f' % (so, v * 100)).replace('.', ',').replace('-', '−') + '%'


def _gia(v):
    return ('{:,.%df}' % (0 if v >= 1000 else 2)).format(v).replace(',', '.')


def cau_tien_le(x):
    t = x.get('tien_le')
    if not t:
        return ''
    if not t['n7']:
        return 'Chưa có tiền lệ "ngày thứ %d liên tiếp %s" trong lịch sử có trong máy.' % (t['moc'], t['ten'])
    return 'Tiền lệ "ngày thứ %d liên tiếp %s": %d lần; sau 7 ngày giá cao hơn %d/%d lần (lần ở giữa %s)%s.' % (
        t['moc'], t['ten'], t['n7'], t['len7'], t['n7'], _pt(t['giua7']), '; sau 30 ngày %d/%d lần' % (t['len30'], t['n30']) if t['n30'] else '')


def su_kien(goc=None, bay_gio=None, db_path=None):
    """Su kien cho lavita_canh_bao_tm (chong trung o do): nen ngay cua BTC vua dong vuot it nhat 1 moc -> 1 su kien gop."""
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    p = db_path or os.path.join(goc, 'data', 'btc.sqlite')
    if not os.path.isfile(p):
        return []
    c = sqlite3.connect('file:%s?mode=ro' % p.replace(chr(92), '/'), uri=True, timeout=30)
    try:
        x = rsi_ngay(c, bay_gio)
    finally:
        c.close()
    if not x or bay_gio - x['luc'] > MOI_TRONG_GIO * GIO:
        return []
    moc = cac_moc(x['rsi_truoc'], x['rsi'], x['thay_doi'])
    if not moc:
        return []
    chuoi = ', ngày thứ %d liên tiếp dưới 30' % x['duoi_30'] if x['duoi_30'] else ', ngày thứ %d liên tiếp trên 70' % x['tren_70'] if x['tren_70'] else ''
    nd = ['Nến ngày của BTC vừa đóng ở %s (%s so với hôm trước). RSI %s, hôm trước %s%s.' % (_gia(x['gia']), _pt(x['thay_doi']), _so(x['rsi']), _so(x['rsi_truoc']), chuoi)]
    nd += ['Đã từng ra sao: ' + DA_TUNG[m] for m in moc]
    tl = cau_tien_le(x)
    if tl:
        nd.append(tl)
    nd.append(GHI_CHU.replace(' Tham khảo, không phải khuyến nghị đầu tư.', ''))
    thap = x['rsi'] < 50
    gon = dict(td=' + '.join(TEN_GON[m] for m in moc),                                # K2: ban de hieu gui Telegram
               chuyen='nến ngày của BTC vừa đóng ở %s (%s so với hôm trước). Chỉ số RSI ngày là %s, hôm trước %s (dưới 30 là bị bán quá mức, trên 70 là được mua quá mức)%s.' % (
                   _gia(x['gia']), _pt(x['thay_doi']), _so(x['rsi']), _so(x['rsi_truoc']),
                   '; đây là ngày thứ %d liên tiếp %s' % (x['duoi_30'] or x['tren_70'], 'dưới 30' if thap else 'trên 70') if (x['duoi_30'] or x['tren_70']) else ''),
               qua_khu=' '.join(DA_TUNG[m] for m in moc),
               nghia='số lần giống vậy rất ít, chỉ để biết đã từng ra sao, không phải dự báo. Phần mềm KHÔNG đặt lệnh.')
    return [dict(loai='rsi_btc', coin=COIN, khoa='%d|%s' % (x['luc'], '+'.join(moc)), tieu_de='BTC: ' + ' + '.join(TEN_MOC[m] for m in moc), noi_dung=' '.join(nd), moc=moc, gon=gon)]


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass
    for s in su_kien() or [dict(tieu_de='Không có mốc nào vừa vượt', noi_dung='')]:
        print(s['tieu_de'] + '\n' + s['noi_dung'])
