# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - BOI CANH THI TRUONG (R3, 21/11/2026) - chi thu vien chuan.

Gom cac chi so boi canh + 1 cau dien giai + "dang o muc nao so voi lich su":
  da co san trong data\btc.sqlite (bang series / klines): funding, open interest, ty le long/short, DVOL (bien dong quyen chon BTC),
  dong tien ETF BTC, coin manh / yeu so voi BTC;
  tai them (cong khai, chi doc, toi da 6 gio 1 lan, luu data\boi_canh.json):
    chi so So hai - Tham lam  https://api.alternative.me/fng/
    do thong tri BTC          https://api.coingecko.com/api/v3/global  (chi co gia tri hien tai -> lich su tu tich luy tu ngay bat dau luu)
Day la BOI CANH de doc cung du bao, KHONG phai tin hieu mua ban: P2 da do, du lieu phai sinh chua du bang chung cai thien du bao.
Tham khao, khong phai khuyen nghi dau tu.
"""
import json, os, sqlite3, sys, time, urllib.request

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # goc repo (file nay nam trong lavita\<nhom>\)
GIO, NGAY = 3600000, 86400000
TAI_LAI_GIO = 6
URL_FNG = 'https://api.alternative.me/fng/?limit=400'
URL_CG = 'https://api.coingecko.com/api/v3/global'
GHI_CHU = ('Các chỉ số này là bối cảnh để đọc cùng dự báo, không phải tín hiệu mua bán: kiểm định của phần mềm chưa thấy chúng giúp đoán hướng giá. '
           'Tham khảo, không phải khuyến nghị đầu tư.')


# ---------- tai (mang) ----------
def _file(goc=None):
    return os.path.join(goc or GOC, 'data', 'boi_canh.json')


def doc_tep(goc=None):
    try:
        with open(_file(goc), encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _lay(url, _mo=None):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'})
    with (_mo or urllib.request.urlopen)(req, timeout=20) as r:
        return json.loads(r.read().decode('utf-8'))


def tai(goc=None, bay_gio=None, _mo=None, ep=False):
    """Tai 2 chi so ngoai. Moi nguon loi rieng -> ghi ten loi, giu so cu. Tra dict(tai, loi)."""
    bay_gio = bay_gio or int(time.time() * 1000)
    d = doc_tep(goc)
    if not ep and bay_gio - (d.get('tai_luc') or 0) < TAI_LAI_GIO * GIO:
        return dict(tai=False, loi=[])
    loi = []
    try:
        ds = _lay(URL_FNG, _mo).get('data') or []
        fng = sorted([int(x['timestamp']) * 1000, int(x['value'])] for x in ds)
        if fng:
            d['fng'] = fng[-400:]
    except Exception as e:
        loi.append('sợ hãi – tham lam: %s' % type(e).__name__)
    try:
        g = _lay(URL_CG, _mo)['data']
        dom = d.get('dom') or []
        dom.append([bay_gio, float(g['market_cap_percentage']['btc']), float(g['total_market_cap']['usd'])])
        d['dom'] = dom[-3000:]
    except Exception as e:
        loi.append('độ thống trị BTC: %s' % type(e).__name__)
    d['tai_luc'], d['loi'] = bay_gio, loi
    p = _file(goc)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tam', 'w', encoding='utf-8') as f:
        json.dump(d, f)
    os.replace(p + '.tam', p)
    return dict(tai=True, loi=loi)


# ---------- ham thuan ----------
def so(v, n=2):
    if v is None:
        return '–'
    return '{:,.{}f}'.format(v, n).replace(',', '§').replace('.', ',').replace('§', '.')


def pt(v, dau=True, n=1):
    return '–' if v is None else (('{:+.%df}' if dau else '{:.%df}') % n).format(v * 100).replace('.', ',') + '%'


def phan_vi(x, ds):
    """Ty le gia tri lich su <= x (0..1). It hon 20 diem -> None (khong ket luan)."""
    ds = [v for v in ds if v is not None]
    if x is None or len(ds) < 20:
        return None
    return sum(1 for v in ds if v <= x) / len(ds)


def muc(pv):
    if pv is None:
        return 'chưa đủ lịch sử để so'
    return ('rất thấp' if pv <= 0.1 else 'thấp' if pv <= 0.3 else 'bình thường' if pv < 0.7 else 'cao' if pv < 0.9 else 'rất cao') + \
        ' (cao hơn %s số lần đo)' % pt(pv, False, 0)


def nhan_fng(v):
    return 'sợ hãi cực độ' if v < 25 else 'sợ hãi' if v < 45 else 'trung tính' if v <= 55 else 'tham lam' if v <= 75 else 'tham lam cực độ'


def the_fng(fng, bay_gio):
    if not fng:
        return None
    t, v = fng[-1]
    nam = [x[1] for x in fng if x[0] >= t - 365 * NGAY]
    pv = phan_vi(v, nam)
    return dict(ma='fng', ten='Sợ hãi – Tham lam', gia_tri='%d / 100 – %s' % (v, nhan_fng(v)), luc=t, so_voi='So với 1 năm qua: ' + muc(pv), phan_vi=pv,
                y_nghia='Đo tâm lý đám đông trên thị trường coin (0 = sợ hãi cực độ, 100 = tham lam cực độ), tổng hợp từ biến động, khối lượng, mạng xã hội.',
                dien_giai='Hiện %d: %s. Tuần trước %s, tháng trước %s.' % (
                    v, nhan_fng(v), next((str(x[1]) for x in reversed(fng) if x[0] <= t - 7 * NGAY), '–'), next((str(x[1]) for x in reversed(fng) if x[0] <= t - 30 * NGAY), '–')),
                cu=bay_gio - t > 2 * NGAY)


def the_dom(dom, bay_gio):
    if not dom:
        return None
    t, v, tong = dom[-1]
    dau = dom[0]
    ngay = (t - dau[0]) / NGAY
    doi = ('Từ khi bắt đầu lưu (%s ngày trước): %s điểm %%.' % (so(ngay, 1), so(v - dau[1], 2))) if ngay >= 1 else 'Lịch sử mới bắt đầu lưu – chưa so được với trước đây.'
    return dict(ma='dom', ten='Độ thống trị BTC', gia_tri=so(v, 1) + '%', luc=t, so_voi=doi, phan_vi=phan_vi(v, [x[1] for x in dom]) if ngay >= 30 else None,
                y_nghia='Phần của Bitcoin trong tổng vốn hóa toàn thị trường coin. Tăng = tiền dồn về BTC nhiều hơn các coin khác; giảm = tiền chảy sang coin khác.',
                dien_giai='BTC chiếm %s%% tổng vốn hóa (%s tỷ USD).' % (so(v, 1), so(tong / 1e9, 0)), cu=bay_gio - t > 2 * NGAY)


def the_funding(ds, bay_gio, coin='BTC'):
    """ds = [(ts, rate)] tang dan."""
    if len(ds) < 2:
        return None
    t, r = ds[-1]
    ky = max(1, round((t - ds[-2][0]) / GIO))                       # so gio 1 ky (8 hoac 4)
    nam = r * (24 / ky) * 365
    pv = phan_vi(r, [x[1] for x in ds if x[0] >= t - 365 * NGAY])
    ben = 'bên mua (long) đang trả phí cho bên bán – nhiều tiền đòn bẩy đặt cược giá lên' if r > 0 else \
          'bên bán (short) đang trả phí cho bên mua – nhiều tiền đòn bẩy đặt cược giá xuống' if r < 0 else 'hai bên cân bằng'
    return dict(ma='funding', ten='Funding %s' % coin, gia_tri='%s / %d giờ (≈ %s / năm)' % (pt(r, True, 4), ky, pt(nam, True, 1)), luc=t,
                so_voi='So với 1 năm qua: ' + muc(pv), phan_vi=pv,
                y_nghia='Phí mà người giữ hợp đồng tương lai trả cho nhau mỗi %d giờ để giá hợp đồng bám giá thật.' % ky,
                dien_giai='Hiện %s: %s.' % (pt(r, True, 4), ben), cu=bay_gio - t > NGAY)


def the_oi(ds, bay_gio, coin='BTC'):
    if len(ds) < 30:
        return None
    t, v = ds[-1]
    truoc = lambda g: next((x[1] for x in reversed(ds) if x[0] <= t - g), None)           # noqa: E731
    d1, d7 = truoc(NGAY), truoc(7 * NGAY)
    c1, c7 = (v / d1 - 1) if d1 else None, (v / d7 - 1) if d7 else None
    return dict(ma='oi', ten='Open interest %s' % coin, gia_tri='%s %s' % (so(v, 0), coin), luc=t, so_voi='24 giờ: %s · 7 ngày: %s' % (pt(c1), pt(c7)), phan_vi=phan_vi(v, [x[1] for x in ds]),
                y_nghia='Tổng số hợp đồng tương lai đang mở (Binance). Tăng = thêm tiền đòn bẩy vào thị trường; giảm = vị thế đang được đóng bớt.',
                dien_giai='So với 30 ngày gần đây: %s.' % muc(phan_vi(v, [x[1] for x in ds])), cu=bay_gio - t > NGAY)


def the_ls(ds, bay_gio, coin='BTC'):
    if len(ds) < 30:
        return None
    t, v = ds[-1]
    pv = phan_vi(v, [x[1] for x in ds])
    return dict(ma='ls', ten='Tỷ lệ long / short %s' % coin, gia_tri=so(v, 2), luc=t, so_voi='So với 30 ngày gần đây: ' + muc(pv), phan_vi=pv,
                y_nghia='Số tài khoản đang đặt giá lên chia cho số tài khoản đặt giá xuống (hợp đồng tương lai Binance). Trên 1 = nhiều tài khoản long hơn.',
                dien_giai='Hiện %s: %s tài khoản long cho mỗi tài khoản short (đếm theo tài khoản, không theo số tiền).' % (so(v, 2), so(v, 2)), cu=bay_gio - t > NGAY)


def the_dvol(ds, bay_gio):
    if len(ds) < 30:
        return None
    t, v = ds[-1]
    pv = phan_vi(v, [x[1] for x in ds if x[0] >= t - 365 * NGAY])
    return dict(ma='dvol', ten='Biến động kỳ vọng BTC (DVOL)', gia_tri=so(v, 1) + '% / năm', luc=t, so_voi='So với 1 năm qua: ' + muc(pv), phan_vi=pv,
                y_nghia='Mức biến động 30 ngày tới mà thị trường quyền chọn (Deribit) đang định giá. Cao = thị trường chờ dao động mạnh; không nói chiều.',
                dien_giai='DVOL %s tương đương dao động thường gặp khoảng ±%s mỗi ngày.' % (so(v, 1), pt(v / 100 / 365 ** 0.5, False)), cu=bay_gio - t > NGAY)


def the_etf(ds, bay_gio):
    """ds = [(ts, dong tien ngay, trieu USD theo Farside)]."""
    if len(ds) < 10:
        return None
    t = ds[-1][0]
    tong = lambda n: sum(x[1] for x in ds if x[0] > t - n * NGAY)          # noqa: E731
    b7, b30 = tong(7), tong(30)
    return dict(ma='etf', ten='Dòng tiền quỹ ETF Bitcoin (Mỹ)', gia_tri='%s triệu USD / 7 ngày' % so(b7, 0), luc=t, so_voi='30 ngày: %s triệu USD' % so(b30, 0), phan_vi=None,
                y_nghia='Tiền ròng vào (+) hoặc ra (−) các quỹ ETF Bitcoin giao ngay ở Mỹ (nguồn Farside). Cho biết nhu cầu từ nhà đầu tư truyền thống.',
                dien_giai='7 ngày gần nhất: %s %s triệu USD.' % ('vào ròng' if b7 >= 0 else 'rút ròng', so(abs(b7), 0)), cu=bay_gio - t > 5 * NGAY)


def manh_yeu(gia, btc='BTCUSDT'):
    """gia = {sym: (nay, 7 ngay truoc, 30 ngay truoc)} -> ds xep theo loi suat 7 ngay tru BTC."""
    if btc not in gia or not all(gia[btc]):
        return []
    b7, b30 = gia[btc][0] / gia[btc][1] - 1, gia[btc][0] / gia[btc][2] - 1
    out = []
    for s, (a, g7, g30) in gia.items():
        if s == btc or not a or not g7:
            continue
        out.append(dict(coin=s, r7=a / g7 - 1, hon7=a / g7 - 1 - b7, hon30=(a / g30 - 1 - b30) if g30 else None))
    return sorted(out, key=lambda x: -x['hon7'])


# ---------- gom du lieu that ----------
def _series(c, ten, tu=None):
    return c.execute('SELECT ts, value FROM series WHERE name=? AND ts>=? ORDER BY ts', (ten, tu or 0)).fetchall()


def tong_hop(goc=None, coin='BTCUSDT', bay_gio=None, universe=None):
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    tep = doc_tep(goc)
    the = [the_fng(tep.get('fng'), bay_gio), the_dom(tep.get('dom'), bay_gio)]
    my, btc7 = [], None
    p = os.path.join(goc, 'data', 'btc.sqlite')
    if os.path.isfile(p):
        c = sqlite3.connect('file:%s?mode=ro' % p.replace('\\', '/'), uri=True, timeout=30)
        try:
            ten = coin[:-4] if coin.endswith('USDT') else coin
            tu = bay_gio - 400 * NGAY
            the += [the_funding(_series(c, coin + ':funding', tu), bay_gio, ten), the_oi(_series(c, coin + ':oi', tu), bay_gio, ten),
                    the_ls(_series(c, coin + ':ls_ratio', tu), bay_gio, ten), the_dvol(_series(c, 'BTCUSDT:dvol', tu), bay_gio),
                    the_etf(_series(c, 'BTCUSDT:etf_flow', tu), bay_gio)]
            gia = {}
            for s in universe or []:
                m = c.execute("SELECT open_time, close FROM klines WHERE symbol=? AND interval='1h' ORDER BY open_time DESC LIMIT 1", (s,)).fetchone()
                if not m:
                    continue
                g = lambda lui: (c.execute("SELECT close FROM klines WHERE symbol=? AND interval='1h' AND open_time=?", (s, m[0] - lui)).fetchone() or [None])[0]   # noqa: E731
                gia[s] = (m[1], g(7 * NGAY), g(30 * NGAY))
            my = manh_yeu(gia)
            if gia.get('BTCUSDT') and all(gia['BTCUSDT'][:2]):
                btc7 = gia['BTCUSDT'][0] / gia['BTCUSDT'][1] - 1
        finally:
            c.close()
    return dict(coin=coin, the=[x for x in the if x], manh=my[:5], yeu=my[-5:][::-1] if len(my) > 5 else [], btc_7_ngay=btc7, so_coin=len(my),
                tai_luc=tep.get('tai_luc'), loi_tai=tep.get('loi') or [], ghi_chu=GHI_CHU)


def van_ban(th):
    """Van ban thuan cho Telegram (/boicanh)."""
    d = ['BỐI CẢNH THỊ TRƯỜNG']
    for x in th['the']:
        d.append('• %s: %s%s. %s' % (x['ten'], x['gia_tri'], ' (SỐ CŨ)' if x.get('cu') else '', x['so_voi']))
    if th['manh']:
        d.append('• Mạnh hơn BTC 7 ngày: ' + ', '.join('%s %s' % (x['coin'][:-4], pt(x['hon7'])) for x in th['manh']))
        d.append('• Yếu hơn BTC 7 ngày: ' + ', '.join('%s %s' % (x['coin'][:-4], pt(x['hon7'])) for x in th['yeu']))
    return '\n'.join(d + ['', th['ghi_chu']])



NHOM_BC = (('TÂM LÝ VÀ ĐÒN BẨY', ('fng', 'funding', 'oi', 'ls')), ('DÒNG TIỀN', ('dom', 'etf')), ('BIẾN ĐỘNG', ('dvol',)))


def tin(th):
    """B2 (19/12/2026) /boicanh theo mau chung."""
    g = time.strftime('%H:%M %d/%m', time.localtime((th.get('tai_luc') or time.time() * 1000) / 1000))
    the = {x['ma']: x for x in th['the']}
    kl = []
    if 'fng' in the:
        kl.append('Tâm lý ' + the['fng']['gia_tri'].replace(' – ', ' (') + ')')
    if 'etf' in the:
        kl.append('quỹ ETF ' + ('rút ròng ' if the['etf']['gia_tri'].startswith('-') else 'vào ròng ') + the['etf']['gia_tri'].lstrip('+-'))
    ngan = {'funding': 'funding', 'oi': 'open interest', 'ls': 'tỷ lệ long / short', 'dvol': 'biến động kỳ vọng (DVOL)'}
    for muc, dk in (('cao bất thường', lambda v: v >= 0.9), ('thấp bất thường', lambda v: v <= 0.1)):
        cuc = [ngan.get(x['ma'], x['ten']) for x in th['the'] if x['ma'] != 'fng' and x.get('phan_vi') is not None and dk(x['phan_vi'])]
        if cuc:
            kl.append(' và '.join([', '.join(cuc[:-1]), cuc[-1]] if len(cuc) > 1 else cuc) + ' ' + muc)
    d = ['BỐI CẢNH THỊ TRƯỜNG – %s' % g, 'KẾT LUẬN: ' + ('; '.join(kl) or 'Không chỉ số nào ở mức bất thường') + '.']
    n = 0
    for ten_, mas in NHOM_BC:
        xs = [the[m] for m in mas if m in the]
        if xs:
            n += 1
            d += ['', '%d) %s' % (n, ten_)] + ['   • %s: %s%s. %s' % (x['ten'], x['gia_tri'], ' (SỐ CŨ)' if x.get('cu') else '', x['so_voi']) for x in xs]
    if th.get('manh'):
        n += 1
        d += ['', '%d) COIN MẠNH / YẾU HƠN BTC 7 NGÀY' % n,
              '   • Mạnh hơn: ' + ', '.join('%s %s' % (x['coin'][:-4], pt(x['hon7'])) for x in th['manh']),
              '   • Yếu hơn: ' + ', '.join('%s %s' % (x['coin'][:-4], pt(x['hon7'])) for x in th['yeu'])]
    d += ['', 'Bối cảnh để đọc cùng dự báo, không phải tín hiệu: kiểm định chưa thấy giúp đoán hướng giá. Giải thích: /giaithich',
          'Số liệu %s · Số liệu tham khảo, không phải khuyến nghị đầu tư.' % g[:5]]
    return '\n'.join(d)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if '--tai' in sys.argv:
        print(tai(ep=True))
    print(van_ban(tong_hop()))
