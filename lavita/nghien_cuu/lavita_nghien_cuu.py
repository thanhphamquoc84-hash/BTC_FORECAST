# -*- coding: utf-8 -*-
"""LAVITA H8 (22/11/2026) - KHO NGHIEN CUU: moi nghien cuu la 1 ham DO LAI DUOC, ket qua (bang so da dinh dang) luu thanh JSON cho trang "Nghien cuu".

  .venv\\Scripts\\python.exe lavita_nghien_cuu.py --tat-ca            # do lai tat ca -> reports\\nghien_cuu\\<ma>.json
  .venv\\Scripts\\python.exe lavita_nghien_cuu.py rsi_btc_ngay        # do lai 1 nghien cuu
  .venv\\Scripts\\python.exe lavita_nghien_cuu.py --tat-ca --luu-mau  # ghi ban mau di kem ma nguon -> thong_ke\\nghien_cuu\\<ma>.json

Doc (trang giao dien, CHI thu vien chuan): doc_tat_ca(goc) -> lay ban moi hon giua reports\\nghien_cuu (do lai tren may) va thong_ke\\nghien_cuu (ban mau).
Tu do lai hang tuan: lavita_cap_nhat (Chu nhat 05 gio). Nut "Do lai" tren trang goi dung lenh o tren.
"NHAN DINH" la loi viet tay kem NGAY VIET - so trong bang tu cap nhat, nhan dinh thi khong; trang hien ca hai ngay de biet.
Chi DOC data\\btc.sqlite, khong goi mang. Tham khao, khong phai khuyen nghi dau tu.
"""
import json
import os
import sys
import time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
NAM_KIEM = 2024
PHI = 0.002
GHI_CHU = 'Số trong bảng tự đo lại hằng tuần; phần nhận định là lời viết tay, kèm ngày viết. Tham khảo, không phải khuyến nghị đầu tư.'

# ma -> thong tin co dinh. nang = can doc nhieu coin (vai phut) ; nhe = chi BTC (vai giay)
DS = [
    dict(ma='xu_huong_adx', ten='Xu hướng: so 7 cách tính, ADX so với cách 3 tiêu chí', nhom='Xu hướng và ADX', nang=True, viet='22/11/2026',
         cau_hoi='Cách tính xu hướng đang dùng có kém các cách thông dụng không? Trạng thái TĂNG / GIẢM có dự báo được giá không?',
         nhan_dinh='Không cách nào trong 7 cách dự báo được giá. Cách 3 tiêu chí không kém các cách thông dụng. Giá trị của xu hướng là né đợt giảm (mức sụt giảm gần một nửa), '
                   'không phải kiếm thêm lời. ADX ít đổi trạng thái nhất. Đã chốt: ADX báo TĂNG là mô tả 14 nến vừa qua, không phải dự báo.',
         gioi_han='Chỉ một giai đoạn, phần lớn coin trong đó giảm giá. Số là coin ở giữa. "Chỉ giữ khi TĂNG" là phép đo để so các cách, không phải chiến lược đã kiểm chứng.'),
    dict(ma='rsi_btc_ngay', ten='RSI nến ngày của BTC', nhom='RSI', nang=False, viet='22/11/2026',
         cau_hoi='Với BTC, RSI nến ngày ở từng mức thì sau đó giá ra sao? Các đợt quá bán đã diễn ra thế nào?',
         nhan_dinh='Vùng 30–40 là vùng yếu nhất. RSI cao là giá đang mạnh, không phải sắp giảm. RSI dưới 30 từng hay hồi nhưng 4 đợt gần nhất (2025–2026) đều giảm tiếp; '
                   'giá thường xuống thêm khoảng 8% trước khi hồi. RSI dưới 20 rất hiếm (5 đợt từ 2019).',
         gioi_han='Một coin, vài chục đợt; các đợt dưới 20 chỉ đếm trên đầu ngón tay. Chưa trừ phí vì quãng giữ dài.'),
    dict(ma='rsi_su_kien', ten='RSI trên 45 coin: sự kiện nào có ý nghĩa', nhom='RSI', nang=True, viet='22/11/2026',
         cau_hoi='RSI xuống dưới 30 / 20, lên trên 70 / 80, cắt mốc 50… thì sau đó giá đi thế nào, ở từng khung?',
         nhan_dinh='Vùng giữa 30–70 không cho thông tin. Quá bán chỉ ổn định ở nến 1 giờ dưới 20. RSI rất cao không phải tín hiệu giảm. '
                   'RSI cắt mốc 50 và "thoát lên khỏi 30" không có tác dụng.',
         gioi_han='Danh sách coin là top 50 hiện tại (những coin đã sống sót) nên phần "tăng tiếp sau RSI cao" bị thổi lên. Kết quả khung 4 giờ trở lên đổi mạnh theo năm.'),
    dict(ma='rsi_qua_ban_ngay', ten='Đợt quá bán kéo dài (nến ngày, 45 coin)', nhom='RSI', nang=True, viet='22/11/2026',
         cau_hoi='Khi RSI nến ngày dưới 20 kéo dài nhiều ngày thì nên đọc thế nào? BTC khỏe hay yếu có quan trọng không?',
         nhan_dinh='Lợi thế chỉ còn ở ngày thứ 1–2 của đợt; từ ngày thứ 5 thì xấu. Cả thị trường cùng quá bán (BTC cũng dưới 30) tốt hơn hẳn một coin sụt riêng.',
         gioi_han='Các nhóm "ngày thứ 3 trở đi" chỉ có chục lần. Danh sách coin là top 50 hiện tại.'),
    dict(ma='dinh_day', ten='Giá từ đỉnh giảm có nhanh hơn từ đáy đi lên không', nhom='Đỉnh và đáy', nang=True, viet='22/11/2026',
         cau_hoi='Trong thị trường coin, giá rơi từ đỉnh có nhanh hơn giá đi lên từ đáy không?',
         nhan_dinh='Chỉ đúng một phần. Trên thang cân đối hai chiều, tốc độ gần bằng nhau; giảm nhanh hơn rõ chỉ ở ngưỡng 30% và ở cú sập một ngày của BTC. '
                   'Sau ngày giảm trên 10%, hôm sau hay bật lại; sau ngày tăng trên 10% thì không.',
         gioi_han='Đỉnh và đáy chỉ biết sau khi giá đã đảo chiều đủ ngưỡng: đây là mô tả hình dạng thị trường, không dùng để vào lệnh. BTC chỉ có 5–15 sóng tùy ngưỡng.'),
    dict(ma='ban_gan_dinh', ten='Bán gần đỉnh (BTC)', nhom='Đỉnh và đáy', nang=False, viet='22/11/2026',
         cau_hoi='Có cách báo nào giúp bán BTC gần đỉnh không?',
         nhan_dinh='Không cách nào làm được ổn định. Các cách báo "quá nóng" (RSI cao) báo quá sớm. Các cách đi sau giá (giảm 5% từ đỉnh 90 ngày, đóng dưới MA20) '
                   'có mặt ở gần hết các đỉnh lớn với giá bán thấp hơn đỉnh 7–10%, nhưng báo giả nhiều khi thị trường đang tăng.',
         gioi_han='"Gần đỉnh" được chấm bằng dữ liệu về sau, chỉ dùng để so các cách với nhau. Một coin, khoảng chục đỉnh lớn. Chưa trừ phí.'),
    dict(ma='ban_mua_lai', ten='Bán rồi mua lại so với giữ suốt (BTC)', nhom='Đỉnh và đáy', nang=False, viet='22/11/2026',
         cau_hoi='Nếu bán theo một quy tắc đi sau giá rồi mua lại theo một quy tắc khác thì so với giữ suốt ra sao?',
         nhan_dinh='Là cách giảm rủi ro, không phải kiếm thêm: gần như tổ hợp nào cũng giảm mức sụt, nhưng rất ít tổ hợp lời hơn giữ suốt ở cả hai giai đoạn. '
                   'Năm tăng mạnh chỉ được khoảng một nửa giữ suốt; năm giảm thì né được phần lớn. Đa số lần bán là bán hớ nhẹ.',
         gioi_han='Tổ hợp đứng đầu được chọn từ 120 tổ hợp nên có phần may mắn. Một coin, một đoạn lịch sử. Khớp ở giá đóng nến ngày; chưa tính thuế và trượt giá.'),
]
THEO_MA = {x['ma']: x for x in DS}


# ------------------------------------------------------------------ dinh dang
def P(v, so=1, dau=True):
    if v is None or v != v:
        return '–'
    return (('%+.*f' if dau else '%.*f') % (so, v * 100)).replace('.', ',').replace('-', '−') + '%'


def T(v):
    return '–' if v is None or v != v else '%.0f%%' % (v * 100)


def S(v, so=0):
    if v is None or v != v:
        return '–'
    return ('{:,.%df}' % so).format(v).replace(',', ' ').replace('.', ',').replace(' ', '.')


def _ngay(t):
    return t.strftime('%d/%m/%Y')


# ------------------------------------------------------------------ doc du lieu (pandas - chi dung khi DO)
def _nen_ngay(db, sym, key='1d'):
    """-> DataFrame (luc = gio DONG nen, o, h, l, c, v) hoac None."""
    import pandas as pd
    from btcf import trend
    from lavita.nghien_cuu import lavita_so_xu_huong as SX
    kl = SX.doc_nen(db, sym)
    if len(kl) < 24 * 400:
        return None
    tf = trend.FRAME_BY_KEY[key]
    b = trend.bars(kl, tf)
    return pd.DataFrame(dict(luc=trend.bar_end(b.index, tf), o=b.open.values, h=b.high.values, l=b.low.values, c=b.close.values, v=b.volume.values))


def _rsi(c, n=14):
    import numpy as np
    import pandas as pd
    d = np.diff(c, prepend=c[0])
    up = pd.Series(np.clip(d, 0, None)).ewm(alpha=1 / n, adjust=False).mean().values
    dn = pd.Series(np.clip(-d, 0, None)).ewm(alpha=1 / n, adjust=False).mean().values
    with np.errstate(divide='ignore', invalid='ignore'):
        r = np.nan_to_num(100 - 100 / (1 + up / dn), nan=50.0)
    r[:70] = np.nan
    return r


def _coins(goc):
    try:
        with open(os.path.join(goc, 'data', 'universe.json'), encoding='utf-8') as f:
            uni = [c['symbol'] for c in json.load(f).get('coins', [])]
    except (OSError, ValueError):
        uni = []
    return ['BTCUSDT'] + [s for s in uni if s != 'BTCUSDT']


def _dot(m, cach=7):
    """m: mang bool -> vi tri ngay DAU cua tung dot (2 dot cach nhau > `cach` nen)."""
    import numpy as np
    ds, cuoi = [], -10**9
    for i in np.where(m)[0]:
        if i - cuoi > cach:
            ds.append(int(i))
        cuoi = i
    return ds


# ------------------------------------------------------------------ 1. xu huong / ADX (doc ket qua cua lavita_so_xu_huong)
def do_xu_huong_adx(goc, db, coins=None):
    from lavita.nghien_cuu import lavita_so_xu_huong as SX
    import math
    p = os.path.join(goc, 'reports', 'nghien_cuu', '_so_xu_huong.json')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    SX.main(['--db', db, '--ra', p] + (['--coin', ','.join(coins)] if coins else []))
    with open(p, encoding='utf-8') as f:
        d = json.load(f)
    ten = {c['ma']: c['ten'] for c in d['cach']}
    kh = {'1h': '1 giờ', '4h': '4 giờ', '8h': '8 giờ', '1d': '1 ngày', '1w': '1 tuần'}
    bang = []
    for key in ('1d', '8h', '4h', '1h', '1w'):
        o = (d.get('khung') or {}).get(key)
        if not o:
            continue
        dong = []
        suot = None
        for ma in ten:
            x = o.get(ma) or {}
            m, e = x.get('mt') or {}, (x.get('dbe') or {})
            k = e.get('kiem') or {}
            if not m:
                continue
            suot = m
            dong.append([ten[ma], 'có' if e.get('dat') else 'ngược' if e.get('nguoc') else 'không', '–' if k.get('t') is None else ('%+.1f' % k['t']).replace('.', ','),
                         P(math.exp(m['theo']) - 1, 0), P(-(1 - math.exp(-m['sut_theo'])), 0), S(m['doi']), T(m['hon'])])
        if suot:
            dong.append(['Giữ suốt (để so)', '', '', P(math.exp(suot['suot']) - 1, 0), P(-(1 - math.exp(-suot['sut_suot'])), 0), '0', ''])
        bang.append(dict(tieu_de='Khung %s – %d coin, từ %d' % (kh[key], d['so_coin'], d['nam_kiem']),
                         cot=['Cách tính', 'Dự báo được giá?', 'Mức tin cậy t', 'Chỉ giữ khi TĂNG: mỗi năm', 'Lần sụt lớn nhất', 'Đổi trạng thái / năm', 'Coin hơn giữ suốt'], dong=dong,
                         ghi_chu='Dự báo được khi t ≥ 2. Số là coin ở giữa, đã trừ phí 0,2% mỗi vòng.' if key == '1d' else ''))
    return dict(bang=bang)


# ------------------------------------------------------------------ 2. RSI nen ngay cua BTC
def do_rsi_btc_ngay(goc, db, coins=None):
    import numpy as np
    d = _nen_ngay(db, 'BTCUSDT')
    c, r = d.c.values, _rsi(d.c.values)
    n = len(c)
    sau = lambda N: np.r_[c[N:] / c[:-N] - 1, np.full(N, np.nan)]      # noqa: E731
    s7, s30 = sau(7), sau(30)
    ok = ~np.isnan(r)
    dong = []
    for lo, hi, ten in ((0, 20, 'Dưới 20'), (20, 30, '20–30'), (30, 40, '30–40'), (40, 50, '40–50'), (50, 60, '50–60'), (60, 70, '60–70'), (70, 80, '70–80'), (80, 101, 'Trên 80'), (0, 101, 'Mọi lúc')):
        m = ok & (r >= lo) & (r < hi)
        a, b_ = s7[m], s30[m]
        a, b_ = a[~np.isnan(a)], b_[~np.isnan(b_)]
        dong.append([ten, S(m.sum()), T((a > 0).mean()) if len(a) else '–', P(a.mean()) if len(a) else '–', T((b_ > 0).mean()) if len(b_) else '–', P(b_.mean()) if len(b_) else '–'])
    bang = [dict(tieu_de='Theo mức RSI nến ngày (toàn bộ lịch sử từ %s)' % _ngay(d.luc.iloc[70]), cot=['RSI', 'Số ngày', '7 ngày sau: tỷ lệ tăng', 'trung bình', '30 ngày sau: tỷ lệ tăng', 'trung bình'], dong=dong)]
    lo_ = d.l.values
    for nguong, ten in ((30, 'dưới 30'), (20, 'dưới 20')):
        ds = _dot(ok & (r < nguong))
        dong, a7, a30 = [], [], []
        for i in ds:
            day = lo_[i + 1:i + 8].min() / c[i] - 1 if i + 1 < n else np.nan
            dong.append([_ngay(d.luc.iloc[i]), S(c[i]), ('%.1f' % r[i]).replace('.', ','), P(s7[i]), P(s30[i]), P(day)])
            a7.append(s7[i])
            a30.append(s30[i])
        a7, a30 = np.array(a7), np.array(a30)
        b7, b30 = a7[~np.isnan(a7)], a30[~np.isnan(a30)]
        tom = '%d đợt. Sau 7 ngày giá cao hơn ở %d/%d đợt; sau 30 ngày %d/%d đợt, đợt ở giữa %s.' % (
            len(ds), (b7 > 0).sum(), len(b7), (b30 > 0).sum(), len(b30), P(float(np.median(b30))) if len(b30) else '–')
        bang.append(dict(tieu_de='Các đợt RSI xuống %s (ngày đầu đợt; hai đợt cách nhau hơn 7 ngày)' % ten, cot=['Ngày', 'Giá', 'RSI', 'Sau 7 ngày', 'Sau 30 ngày', 'Đáy trong 7 ngày'],
                         dong=dong[-12:] if nguong == 30 else dong, ghi_chu=tom + (' Bảng hiện 12 đợt gần nhất.' if nguong == 30 and len(dong) > 12 else '')))
    return dict(bang=bang, hien_tai='RSI nến ngày %s, giá %s (nến đóng %s)' % (('%.1f' % r[-1]).replace('.', ','), S(c[-1]), _ngay(d.luc.iloc[-1])))


# ------------------------------------------------------------------ 3. RSI su kien 45 coin
def do_rsi_su_kien(goc, db, coins=None):
    import numpy as np
    import pandas as pd
    SAU = {'1h': (24, '24 giờ', 24), '4h': (18, '3 ngày', 12), '8h': (9, '3 ngày', 9), '1d': (7, '7 ngày', 7)}
    TEN = [('xuong_30', 'RSI xuống dưới 30'), ('xuong_20', 'RSI xuống dưới 20'), ('len_70', 'RSI lên trên 70'), ('len_80', 'RSI lên trên 80'),
           ('thoat_30', 'RSI thoát lên khỏi 30'), ('roi_70', 'RSI rơi xuống khỏi 70'), ('cat_len_50', 'RSI cắt lên 50'), ('cat_xuong_50', 'RSI cắt xuống 50')]
    bang = []
    for key, ten_k in (('1d', '1 ngày'), ('8h', '8 giờ'), ('4h', '4 giờ'), ('1h', '1 giờ')):
        N, ten_n, yen = SAU[key]
        ds = []
        for s in (coins or _coins(goc)):
            if s == 'BTCUSDT':
                continue
            d = _nen_ngay(db, s, key)
            if d is None or len(d) < 300:
                continue
            c, r = d.c.values, _rsi(d.c.values)
            p = np.r_[np.nan, r[:-1]]

            def dau(m):
                truoc = pd.Series(m.astype(float)).rolling(yen).sum().shift(1).fillna(1).values
                return m & (truoc == 0)
            x = pd.DataFrame(dict(luc=d.luc, nam=d.luc.dt.year, s=np.r_[np.log(c[N:] / c[:-N]), np.full(N, np.nan)],
                                  xuong_30=dau(r < 30), xuong_20=dau(r < 20), len_70=dau(r > 70), len_80=dau(r > 80), thoat_30=(p < 30) & (r >= 30),
                                  roi_70=(p > 70) & (r <= 70), cat_len_50=dau((p < 50) & (r >= 50)), cat_xuong_50=dau((p > 50) & (r <= 50))))
            ds.append(x.iloc[120:].dropna(subset=['s']))
        if not ds:
            continue
        t = pd.concat(ds, ignore_index=True)
        dong = []
        for ma, ten in TEN:
            o = [ten]
            for z in (t[(t.nam < NAM_KIEM) & t[ma]], t[(t.nam >= NAM_KIEM) & t[ma]]):
                if len(z) < 20:
                    o += ['–', '–', '–']
                    continue
                g = z.groupby('luc').s.mean()
                o += [S(len(z)), T((g > 0).mean()), P(float(np.exp(z.s).mean() - 1 - PHI), 2)]
            dong.append(o)
        g = t[t.nam >= NAM_KIEM]
        dong.append(['Mọi lúc (để so)', '', '', '', S(len(g)), T((g.groupby('luc').s.mean() > 0).mean()), P(float(np.exp(g.s).mean() - 1 - PHI), 2)])
        bang.append(dict(tieu_de='Khung %s – giữ %s sau sự kiện' % (ten_k, ten_n),
                         cot=['Sự kiện', 'Trước %d: số lần' % NAM_KIEM, 'tỷ lệ tăng', 'trung bình sau phí', 'Từ %d: số lần' % NAM_KIEM, 'tỷ lệ tăng', 'trung bình sau phí'], dong=dong,
                         ghi_chu='Sự kiện tính lần đầu sau %d nến yên. Tỷ lệ tăng đếm theo thời điểm (nhiều coin cùng lúc là một phiếu); trung bình tính theo lần, đã trừ phí 0,2%%.' % yen if key == '1d' else ''))
    return dict(bang=bang)


# ------------------------------------------------------------------ 4. dot qua ban keo dai (nen ngay)
def do_rsi_qua_ban_ngay(goc, db, coins=None):
    import numpy as np
    import pandas as pd
    btc = _nen_ngay(db, 'BTCUSDT')
    btc_rsi = pd.Series(_rsi(btc.c.values), index=btc.luc)
    ds = []
    for s in (coins or _coins(goc)):
        if s == 'BTCUSDT':
            continue
        d = _nen_ngay(db, s)
        if d is None:
            continue
        c, r = d.c.values, _rsi(d.c.values)
        k = np.zeros(len(c), int)
        for i in range(1, len(c)):
            k[i] = k[i - 1] + 1 if r[i] < 20 else 0
        ds.append(pd.DataFrame(dict(luc=d.luc, k=k, s1=np.r_[c[1:] / c[:-1] - 1, [np.nan]], s7=np.r_[c[7:] / c[:-7] - 1, np.full(7, np.nan)],
                                    s30=np.r_[c[30:] / c[:-30] - 1, np.full(30, np.nan)], btc=btc_rsi.reindex(d.luc).values)).iloc[70:])
    t = pd.concat(ds, ignore_index=True)

    def dong(ten, z):
        a, b_ = z.s7.dropna(), z.s30.dropna()
        return [ten, S(len(z)), S(z.luc.nunique()), T((a > 0).mean()) if len(a) else '–', P(a.median()) if len(a) else '–', T((b_ > 0).mean()) if len(b_) else '–', P(b_.median()) if len(b_) else '–']
    cot = ['Trường hợp', 'Số lần', 'Số ngày khác nhau', '7 ngày sau: tỷ lệ tăng', 'lần ở giữa', '30 ngày sau: tỷ lệ tăng', 'lần ở giữa']
    b1 = dict(tieu_de='RSI nến ngày dưới 20, theo ngày thứ mấy liên tiếp (45 coin)', cot=cot,
              dong=[dong('Ngày thứ %d' % i, t[t.k == i]) for i in (1, 2, 3, 4)] + [dong('Ngày thứ 5 trở đi', t[t.k >= 5]), dong('Mọi ngày (để so)', t)])
    b2 = dict(tieu_de='Ngày thứ 1 và thứ 2: BTC cũng quá bán hay coin sụt riêng', cot=cot,
              dong=[dong('Ngày thứ %d, BTC cũng quá bán (RSI dưới 30)' % i if q else 'Ngày thứ %d, BTC không quá bán' % i, t[(t.k == i) & ((t.btc < 30) == q)]) for i in (1, 2) for q in (True, False)])
    return dict(bang=[b1, b2])


# ------------------------------------------------------------------ 5. dinh / day: toc do
def _zigzag(lc, L):
    ra, huong, i_max, i_min = [], 0, 0, 0
    for i in range(1, len(lc)):
        if lc[i] > lc[i_max]:
            i_max = i
        if lc[i] < lc[i_min]:
            i_min = i
        if huong >= 0 and lc[i_max] - lc[i] >= L and i_max > (ra[-1][0] if ra else -1):
            ra.append((i_max, 'dinh', i))
            huong, i_min = -1, i
        elif huong <= 0 and lc[i] - lc[i_min] >= L and i_min > (ra[-1][0] if ra else -1):
            ra.append((i_min, 'day', i))
            huong, i_max = 1, i
    return ra


def do_dinh_day(goc, db, coins=None):
    import numpy as np
    dl = {}
    for s in (coins or _coins(goc)):
        d = _nen_ngay(db, s)
        if d is not None:
            dl[s] = np.log(d.c.values)
    dong = []
    for L, ten in ((0.2231, 'giảm 20% / tăng 25%'), (0.3567, 'giảm 30% / tăng 43%'), (0.6931, 'giảm 50% / tăng 100%')):
        o = [ten]
        for nhom in ([k for k in dl if k != 'BTCUSDT'], ['BTCUSDT'] if 'BTCUSDT' in dl else []):
            x, l_ = [], []
            for s in nhom:
                for i, loai, xn in _zigzag(dl[s], L):
                    (x if loai == 'dinh' else l_).append(xn - i)
            o += ['%s ngày (%s sóng)' % (S(float(np.median(x))), S(len(x))) if len(x) >= 5 else 'quá ít', '%s ngày (%s sóng)' % (S(float(np.median(l_))), S(len(l_))) if len(l_) >= 5 else 'quá ít']
        dong.append(o)
    b1 = dict(tieu_de='Số ngày để đi hết ngưỡng, tính từ đỉnh hoặc từ đáy (sóng ở giữa)', cot=['Ngưỡng', 'Các coin: từ đỉnh xuống', 'Các coin: từ đáy lên', 'BTC: từ đỉnh xuống', 'BTC: từ đáy lên'], dong=dong,
              ghi_chu='Hai chiều được đặt cân nhau trên thang log: giảm 50% tương đương tăng 100%.')
    dong, dong3 = [], []
    for ten, nhom in (('Các coin (không tính BTC)', [k for k in dl if k != 'BTCUSDT']), ('BTC', ['BTCUSDT'] if 'BTCUSDT' in dl else [])):
        if not nhom:
            continue
        r = np.concatenate([np.diff(dl[s]) for s in nhom])
        dong.append([ten, S(len(r)), S((r < -0.10).sum()), S((r > 0.10).sum()), P(float(np.exp(r.min()) - 1), 0), P(float(np.exp(r.max()) - 1), 0)])
        x = np.concatenate([np.c_[np.diff(dl[s])[:-1], np.diff(dl[s])[1:]] for s in nhom])
        for chieu, m in (('giảm', x[:, 0] <= -0.10), ('tăng', x[:, 0] >= 0.10)):
            g = x[m]
            dong3.append(['%s, sau ngày %s trên 10%%' % (ten, chieu), S(len(g)), T((g[:, 1] > 0).mean()) if len(g) else '–', P(float(np.exp(g[:, 1]).mean() - 1), 2) if len(g) else '–'])
    b2 = dict(tieu_de='Ngày biến động lớn', cot=['', 'Số ngày', 'Ngày giảm trên 10%', 'Ngày tăng trên 10%', 'Ngày xấu nhất', 'Ngày tốt nhất'], dong=dong)
    b3 = dict(tieu_de='Hôm sau một ngày biến động trên 10%', cot=['Trường hợp', 'Số ngày', 'Hôm sau tăng', 'Trung bình hôm sau'], dong=dong3)
    return dict(bang=[b1, b2, b3])


# ------------------------------------------------------------------ 6. ban gan dinh (BTC)
def _chi_so_btc(db):
    import numpy as np
    import pandas as pd
    import lavita_adx as AD
    d = _nen_ngay(db, 'BTCUSDT')
    c = d.c.values
    Sr = pd.Series
    r = _rsi(c)
    r[np.isnan(r)] = 50.0
    ma = {k: Sr(c).rolling(k).mean().values for k in (20, 50, 200)}
    adx, pdi, mdi = (np.array(x) for x in AD.adx_day(list(d.h.values), list(d.l.values), list(c)))
    cao90 = Sr(c).rolling(90).max().values
    tu_dinh = np.array([i - (max(0, i - 89) + int(np.argmax(c[max(0, i - 89):i + 1]))) for i in range(len(c))])
    return d, c, r, ma, adx, pdi, mdi, cao90, tu_dinh


def do_ban_gan_dinh(goc, db, coins=None):
    import numpy as np
    import pandas as pd
    d, c, r, ma, adx, pdi, mdi, cao90, tu_dinh = _chi_so_btc(db)
    n = len(c)
    tr = lambda x: np.r_[np.nan, x[:-1]]                 # noqa: E731
    cao30 = pd.Series(c).rolling(30).max().values
    pk = np.zeros(n, bool)
    for i in range(60, n):
        if c[i] >= cao30[i] and r[i] > 55:
            j = i - 30 + int(np.argmax(c[i - 30:i - 4]))
            if c[j] >= c[max(0, j - 10):j + 1].max() and r[i] < r[j] - 5 and c[i] > c[j]:
                pk[i] = True
    q200 = c / ma[200]
    DK = [('RSI ngày lên trên 70', (r > 70) & (tr(r) <= 70)), ('RSI ngày lên trên 80', (r > 80) & (tr(r) <= 80)), ('RSI ngày rơi xuống khỏi 70', (r <= 70) & (tr(r) > 70)),
          ('Giá cao hơn MA200 từ 30%', (q200 > 1.3) & (tr(q200) <= 1.3)), ('Phân kỳ âm RSI', pk)]
    for x in (0.05, 0.08, 0.10, 0.15):
        DK.append(('Giảm %d%% từ đỉnh 90 ngày' % (x * 100), (c <= cao90 * (1 - x)) & (tr(c) > tr(cao90) * (1 - x)) & (tu_dinh <= 30)))
    DK += [('Đóng dưới MA20 sau khi lập đỉnh 90 ngày', (c < ma[20]) & (tr(c) >= tr(ma[20])) & (tu_dinh <= 20)), ('Đóng dưới MA50 sau khi lập đỉnh 90 ngày', (c < ma[50]) & (tr(c) >= tr(ma[50])) & (tu_dinh <= 45)),
           ('MA20 cắt xuống MA50', (ma[20] < ma[50]) & (tr(ma[20]) >= tr(ma[50]))), ('+DI cắt xuống −DI khi ADX trên 25', (pdi < mdi) & (tr(pdi) >= tr(mdi)) & (adx > 25))]

    def cham(i):
        cd = c[i] / c[max(0, i - 90):min(n, i + 91)].max() - 1
        j, dinh_sau = i + 1, c[i]
        while j < n and c[j] > c[i] * 0.8:
            dinh_sau = max(dinh_sau, c[j])
            j += 1
        return cd, dinh_sau / c[i] - 1
    dinh = [i for i, loai, _ in _zigzag(np.log(c), 0.2231) if loai == 'dinh' and i > 200]
    moi = np.array([cham(i) for i in range(200, n - 30)])
    dong = [['Bán vào một ngày bất kỳ (để so)', '', T(((moi[:, 0] >= -0.10) & (moi[:, 1] <= 0.10)).mean()), P(float(np.median(moi[:, 1])), 0), '', '', '']]
    for ten, m in DK:
        m = np.nan_to_num(m.astype(float)).astype(bool)
        m[:200] = False
        vt = np.where(m)[0]
        giu = [i for i in _dot(m, 9) if i + 30 < n]
        if len(giu) < 3:
            continue
        x = np.array([cham(i) for i in giu])
        bat, lech, gia = 0, [], []
        for i in dinh:
            g = [j for j in vt if i - 21 <= j <= i + 21]
            if g:
                j = min(g, key=lambda t: abs(t - i))
                bat += 1
                lech.append(j - i)
                gia.append(c[j] / c[i] - 1)
        ml = float(np.median(lech)) if lech else None
        dong.append([ten, S(len(giu)), T(((x[:, 0] >= -0.10) & (x[:, 1] <= 0.10)).mean()), P(float(np.median(x[:, 1])), 0), '%d/%d' % (bat, len(dinh)), P(float(np.median(gia))) if gia else '–',
                     '–' if ml is None else 'đúng ngày' if abs(ml) < 0.5 else ('sớm %d ngày' % -ml if ml < 0 else 'muộn %d ngày' % ml)])
    b1 = dict(tieu_de='25 đỉnh? Không – %d đỉnh lớn của BTC và các cách báo bán' % len(dinh), cot=['Cách báo', 'Số lần báo', 'Gần đỉnh', 'Bỏ lỡ (lần ở giữa)', 'Có mặt ở đỉnh lớn', 'Giá bán so với đỉnh', 'Sớm / muộn'], dong=dong,
              ghi_chu='Gần đỉnh = giá lúc báo không thấp hơn đỉnh (90 ngày trước và sau) quá 10% và sau đó giá không lên thêm quá 10%. Bỏ lỡ = giá còn lên thêm bao nhiêu trước khi rơi 20% dưới giá báo. '
                      'Đỉnh lớn = sau đó giá giảm từ 20%.')
    b1['tieu_de'] = '%d đỉnh lớn của BTC và các cách báo bán (nến ngày)' % len(dinh)
    dong = [[_ngay(d.luc.iloc[i]), S(c[i]), ('%.0f' % r[i]), P(c[i] / ma[200][i] - 1, 0) if ma[200][i] == ma[200][i] else '–', '%.0f' % adx[i]] for i in dinh]
    b2 = dict(tieu_de='Các đỉnh lớn trông thế nào lúc tạo đỉnh', cot=['Ngày đỉnh', 'Giá', 'RSI ngày', 'So với MA200', 'ADX'], dong=dong)
    return dict(bang=[b1, b2])


# ------------------------------------------------------------------ 7. ban roi mua lai (BTC)
def do_ban_mua_lai(goc, db, coins=None):
    import numpy as np
    import pandas as pd
    d, c, r, ma, adx, pdi, mdi, cao90, tu_dinh = _chi_so_btc(db)
    n, BAT, phi = len(c), 200, PHI / 2
    nam = d.luc.dt.year.values
    cao30t = pd.Series(c).rolling(30).max().shift(1).values
    BAN = [('giảm 5% từ đỉnh 90 ngày', c <= cao90 * 0.95), ('giảm 8% từ đỉnh 90 ngày', c <= cao90 * 0.92), ('giảm 10% từ đỉnh 90 ngày', c <= cao90 * 0.90), ('giảm 15% từ đỉnh 90 ngày', c <= cao90 * 0.85),
           ('giảm 20% từ đỉnh 90 ngày', c <= cao90 * 0.80), ('đóng dưới MA20', c < ma[20]), ('đóng dưới MA50', c < ma[50]), ('đóng dưới MA200', c < ma[200]), ('MA20 dưới MA50', ma[20] < ma[50]),
           ('ADX báo GIẢM', (adx > 25) & (mdi > pdi))]
    MUA = [('đóng trên MA20', c > ma[20]), ('đóng trên MA50', c > ma[50]), ('đóng trên MA200', c > ma[200]), ('MA20 trên MA50', ma[20] > ma[50]), ('ADX báo TĂNG', (adx > 25) & (pdi > mdi)),
           ('lập đỉnh 30 ngày mới', c > cao30t), ('RSI ngày dưới 30', r < 30), ('hồi 5% từ đáy sau khi bán', ('hoi', 0.05)), ('hồi 10% từ đáy sau khi bán', ('hoi', 0.10)),
           ('hồi 15% từ đáy sau khi bán', ('hoi', 0.15)), ('hồi 20% từ đáy sau khi bán', ('hoi', 0.20)), ('giá vượt lại giá đã bán', ('vuot',))]

    def chay(ban, mua):
        ban = np.nan_to_num(ban.astype(float)).astype(bool)
        vt, giu, gia_ban, day, lenh, i_ban = np.zeros(n), True, None, None, [], None
        for i in range(BAT, n):
            if giu:
                if ban[i]:
                    giu, gia_ban, day, i_ban = False, c[i], c[i], i
            else:
                day = min(day, c[i])
                ok = (c[i] >= day * (1 + mua[1]) if mua[0] == 'hoi' else c[i] > gia_ban) if isinstance(mua, tuple) else (bool(mua[i]) if mua[i] == mua[i] else False)
                if ok and not ban[i]:
                    giu = True
                    lenh.append((i_ban, i))
            vt[i] = 1.0 if giu else 0.0
        if not giu:
            lenh.append((i_ban, None))
        return vt, lenh

    lr = np.diff(np.log(c))

    def do(vt, tu, den):
        p = vt[tu - 1:den - 1]
        loi = p * lr[tu - 1:den - 1] - np.abs(np.diff(np.r_[vt[tu - 2], p])) * phi
        t = np.cumsum(loi)
        sut = float((np.maximum.accumulate(np.r_[0.0, t])[1:] - t).max())
        return float(np.exp(t[-1] / ((den - tu) / 365.25)) - 1), float(1 - np.exp(-sut)), float(np.exp(t[-1]))
    i24 = int(np.argmax(nam >= NAM_KIEM)) if (nam >= NAM_KIEM).any() else n
    co_kiem = n - i24 > 60 and i24 - BAT > 200
    khoang = [(BAT + 1, i24), (i24, n)] if co_kiem else [(BAT + 1, n), (BAT + 1, n)]
    suot = np.ones(n)
    gs = [do(suot, *k) for k in khoang] + [do(suot, BAT + 1, n)]
    kq = []
    for tb, mb in BAN:
        for tm, mm in MUA:
            vt, lenh = chay(mb, mm)
            kq.append(dict(ban=tb, mua=tm, vt=vt, lenh=lenh, hoc=do(vt, *khoang[0]), kiem=do(vt, *khoang[1]), ca=do(vt, BAT + 1, n)))
    o = lambda x: '%s/năm, sụt %s' % (P(x[0], 0), T(x[1]))        # noqa: E731
    top = sorted(kq, key=lambda x: -x['hoc'][0] / max(x['hoc'][1], 0.01))[:8]
    dong = [['(giữ suốt)', '', o(gs[0]), o(gs[1]), '×%s, sụt %s' % (S(gs[2][2], 1), T(gs[2][1])), '0', '100%']]
    for x in top:
        dong.append([x['ban'], x['mua'], o(x['hoc']), o(x['kiem']), '×%s, sụt %s' % (S(x['ca'][2], 1), T(x['ca'][1])), S(len(x['lenh'])), T(float(x['vt'][BAT:].mean()))])
    b1 = dict(tieu_de='Giữ suốt và 8 tổ hợp đứng đầu (chọn theo lời chia mức sụt, trước %d)' % NAM_KIEM,
              cot=['Bán khi', 'Mua lại khi', 'Trước %d' % NAM_KIEM, 'Từ %d' % NAM_KIEM, 'Cả kỳ', 'Số lần bán', 'Thời gian giữ coin'], dong=dong,
              ghi_chu='BTC nến ngày từ %s. Khớp ở giá đóng nến ngày có tín hiệu, phí 0,1%% mỗi lần mua hoặc bán. %d tổ hợp: sụt nhỏ hơn giữ suốt ở cả hai giai đoạn %d; lời mỗi năm cao hơn giữ suốt ở cả hai giai đoạn %d.' % (
                  _ngay(d.luc.iloc[BAT]), len(kq), sum(x['hoc'][1] < gs[0][1] and x['kiem'][1] < gs[1][1] for x in kq), sum(x['hoc'][0] > gs[0][0] and x['kiem'][0] > gs[1][0] for x in kq)))
    x = top[0]
    dong = []
    for y in sorted(set(nam[BAT + 1:])):
        i0, i1 = max(int(np.argmax(nam >= y)), BAT + 1), (int(np.argmax(nam > y)) if (nam > y).any() else n)
        if i1 - i0 < 20:
            continue
        a, b_ = do(suot, i0, i1), do(x['vt'], i0, i1)
        dong.append([str(y), P(a[2] - 1, 0), P(b_[2] - 1, 0), T(b_[1])])
    b2 = dict(tieu_de='Theo từng năm: giữ suốt so với "bán khi %s, mua lại khi %s"' % (x['ban'], x['mua']), cot=['Năm', 'Giữ suốt', 'Chiến lược', 'Sụt trong năm'], dong=dong)
    dong = [[_ngay(d.luc.iloc[a]), S(c[a]), _ngay(d.luc.iloc[z]) if z is not None else 'chưa (đang đứng ngoài)', S(c[z]) if z is not None else '–', P(c[z] / c[a] - 1) if z is not None else '–',
             S((z if z is not None else n - 1) - a)] for a, z in x['lenh']]
    b3 = dict(tieu_de='Từng lần bán và mua lại của tổ hợp đứng đầu', cot=['Bán ngày', 'Giá bán', 'Mua lại ngày', 'Giá mua lại', 'Mua lại so với giá bán', 'Số ngày đứng ngoài'], dong=dong[-15:],
              ghi_chu='Bảng hiện 15 lần gần nhất.' if len(dong) > 15 else '')
    return dict(bang=[b1, b2, b3], hien_tai='Tổ hợp đứng đầu hiện %s (giá %s, nến đóng %s)' % ('ĐANG GIỮ' if x['vt'][-1] else 'ĐANG ĐỨNG NGOÀI', S(c[-1]), _ngay(d.luc.iloc[-1])))


HAM = dict(xu_huong_adx=do_xu_huong_adx, rsi_btc_ngay=do_rsi_btc_ngay, rsi_su_kien=do_rsi_su_kien, rsi_qua_ban_ngay=do_rsi_qua_ban_ngay, dinh_day=do_dinh_day,
           ban_gan_dinh=do_ban_gan_dinh, ban_mua_lai=do_ban_mua_lai)


# ------------------------------------------------------------------ chay / luu / doc
def _thu_muc(goc, mau=False):
    return os.path.join(goc, 'thong_ke' if mau else 'reports', 'nghien_cuu')


def _du_lieu_den(db):
    import sqlite3
    try:
        c = sqlite3.connect('file:%s?mode=ro' % str(db).replace(chr(92), '/'), uri=True, timeout=30)
        try:
            r = c.execute("SELECT MAX(open_time) FROM klines WHERE symbol='BTCUSDT' AND interval='1h'").fetchone()
        finally:
            c.close()
        return int(r[0]) + 3600000 if r and r[0] else None
    except Exception:
        return None


def chay(ma, goc=None, db=None, mau=False, coins=None):
    """Do lai 1 nghien cuu va ghi file. -> dict da ghi. Nem loi neu do hong (file cu duoc giu nguyen)."""
    goc = goc or GOC
    db = db or os.path.join(goc, 'data', 'btc.sqlite')
    t0 = time.time()
    coins = coins or _coins(os.path.dirname(os.path.dirname(os.path.abspath(db))))      # danh sach coin di theo CSDL dang doc (khi do tu thu muc khac)
    kq = HAM[ma](goc, db, coins)
    if not kq.get('bang') or not all(b.get('dong') for b in kq['bang']):
        raise RuntimeError('không đo được bảng nào (thiếu dữ liệu?) - giữ nguyên số cũ')
    obj = dict(ma=ma, do_luc=int(time.time() * 1000), giay=round(time.time() - t0, 1), du_lieu_den=_du_lieu_den(db), bang=kq['bang'], hien_tai=kq.get('hien_tai'))
    tm = _thu_muc(goc, mau)
    os.makedirs(tm, exist_ok=True)
    p = os.path.join(tm, ma + '.json')
    with open(p + '.tam', 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=None if not mau else 1)
    os.replace(p + '.tam', p)
    return obj


def chay_tat_ca(goc=None, db=None, mau=False, chi_nhe=False, log=None):
    """-> {ma: so giay | 'LOI: ...'}. Loi 1 nghien cuu khong lam hong cac nghien cuu khac."""
    ra = {}
    for x in DS:
        if chi_nhe and x['nang']:
            continue
        try:
            ra[x['ma']] = chay(x['ma'], goc, db, mau)['giay']
        except Exception as e:
            ra[x['ma']] = 'LOI: %s: %s' % (type(e).__name__, str(e)[:120])
        if log:
            log('Nghien cuu %s: %s' % (x['ma'], ra[x['ma']]))
    return ra


def _doc(p):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def doc_tat_ca(goc=None):
    """Cho trang (chi thu vien chuan): moi nghien cuu = thong tin co dinh + ban so lieu MOI HON giua reports\\ va thong_ke\\."""
    goc = goc or GOC
    ra = []
    for x in DS:
        a, b_ = _doc(os.path.join(_thu_muc(goc), x['ma'] + '.json')), _doc(os.path.join(_thu_muc(goc, True), x['ma'] + '.json'))
        d = max((v for v in (a, b_) if v), key=lambda v: v.get('do_luc') or 0, default=None)
        ra.append(dict(x, co=bool(d), do_luc=(d or {}).get('do_luc'), giay=(d or {}).get('giay'), du_lieu_den=(d or {}).get('du_lieu_den'), bang=(d or {}).get('bang') or [],
                       hien_tai=(d or {}).get('hien_tai'), nguon='đo lại trên máy' if d is a and d else 'bản mẫu kèm phần mềm' if d else None))
    return ra


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('ma', nargs='?')
    ap.add_argument('--tat-ca', action='store_true')
    ap.add_argument('--chi-nhe', action='store_true')
    ap.add_argument('--luu-mau', action='store_true')
    ap.add_argument('--db')
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass
    if a.ma:
        if a.ma not in HAM:
            print('Không có nghiên cứu "%s". Có: %s' % (a.ma, ', '.join(HAM)))
            return 2
        o = chay(a.ma, db=a.db, mau=a.luu_mau)
        print('Đã đo %s: %d bảng, %.1f giây' % (a.ma, len(o['bang']), o['giay']))
        return 0
    if a.tat_ca or a.chi_nhe:
        kq = chay_tat_ca(db=a.db, mau=a.luu_mau, chi_nhe=a.chi_nhe, log=print)
        return 1 if any(isinstance(v, str) for v in kq.values()) else 0
    for x in doc_tat_ca():
        print('%-18s %-5s %s' % (x['ma'], 'nặng' if x['nang'] else 'nhẹ', 'đo lúc ' + time.strftime('%d/%m/%Y %H:%M', time.localtime(x['do_luc'] / 1000)) if x['co'] else 'CHƯA ĐO'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
