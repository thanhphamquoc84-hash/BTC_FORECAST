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
    dict(ma='adx_ghep', ten='ADX báo TĂNG: ghép thêm 21 chỉ số khác', nhom='Xu hướng và ADX', nang=True, viet='23/11/2026',
         cau_hoi='Khi ADX báo TĂNG, ghép thêm các chỉ số khác (RSI, MACD, Bollinger, khối lượng, ADX của BTC…) thì có đoán được nến kế tiếp tăng hay giảm không?',
         nhan_dinh='Ghép thêm chỉ số chỉ nhích độ phân biệt lên khoảng 0,52 (0,50 là đoán mò). Nhóm được chấm cao nhất có nến kế tiếp tăng ở 51–57% số lần, so với 47–48% lúc thường. Ở khung 4 giờ mức lời đó không bù được phí. Ở khung ngày nhóm này có lời nhỏ sau phí (khoảng +0,4% một nến) '
                   'nhưng chỉ hơn mức chung ở khoảng một nửa số tháng, tức là không đều. Luật ghép 2–3 điều kiện: 62–70% ở phần trước 2024, sang phần từ 2024 còn 51–55%, mất gần hết lợi thế.',
         gioi_han='Chỉ nhìn một nến kế tiếp. Luật ghép được chọn từ hàng nghìn luật nên con số ở phần trước 2024 bị thổi lên; phần từ 2024 mới là số đáng tin. '
                  'Danh sách coin là top 50 hiện tại.'),
    dict(ma='adx_vung_gia', ten='ADX kết hợp vùng giá (khung ngày)', nhom='Xu hướng và ADX', nang=True, viet='23/11/2026',
         cau_hoi='Biết ADX của coin, ADX của BTC và vùng giá thống kê của ngày tới thì cách vào / cách ra nào cho kết quả khác lúc thường?',
         nhan_dinh='Lợi thế đến từ vùng giá (lệnh mua chờ đặt sâu dưới giá đóng), không phải từ ADX. Không lọc theo ADX, lệnh mua chờ ở cận dưới biên độ 70% đã cho trung bình khoảng +0,9% mỗi ngày có khớp (từ 2024), trong khi mua ngay ở giá đóng thì âm. '
                   'Thêm điều kiện BTC báo TĂNG thì lên khoảng +1,2%; ADX của riêng coin gần như không đổi kết quả. Tổ hợp coin TĂNG + BTC TĂNG có lời ở mọi năm nhưng mỏng dần (2026: +0,25% mỗi lần khớp) và có lần lỗ tới −14,6%. '
                   'Tổ hợp này đang được ghi trong sổ theo dõi.',
         gioi_han='Mô phỏng bằng nến 1 giờ, khớp đúng giá đặt, chưa tính trượt giá và không có cắt lỗ. Lệnh chờ chỉ khớp ở một phần nhỏ số ngày và hay khớp đúng hôm cả thị trường cùng rơi. '
                  'Danh sách coin là top 50 hiện tại.'),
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
    dict(ma='sut_giam_lon', ten='Cảnh báo trước đợt sụt giảm lớn (BTC)', nhom='Đỉnh và đáy', nang=False, viet='23/11/2026',
         cau_hoi='Có điều kiện nào (giá so với MA50, funding, Open Interest, Long/Short, biến động kỳ vọng, dòng tiền ETF…) hay bật trước khi BTC giảm từ 10% trong 3 ngày hoặc 15% trong 7 ngày không?',
         nhan_dinh='Không điều kiện nào về giá hay phái sinh báo trước được đợt sụt giảm lớn một cách ổn định. "Giá dưới MA50" bật gần một nửa thời gian nên bắt được khoảng một nửa số đợt, đúng bằng mức bắt được nhờ may. Funding nóng, Open Interest tăng mạnh, Long đông đều không hơn mức nền. '
                   '"Đã giảm từ 5% trong 3 ngày" và "RSI dưới 30" có tỷ lệ trúng cao nhưng gần như không bắt được ngày đầu của đợt nào: chúng bật khi đợt giảm đã chạy rồi. Riêng "ETF rút ròng từ 1 tỷ USD trong 5 phiên" hơn mức may rõ nhất (bắt 4/8 đợt từ 2024, trong khi chỉ bật 10% thời gian), '
                   'nhưng ETF mới có từ 2024 nên chưa có giai đoạn khác để kiểm lại.',
         gioi_han='Một coin; từ 2024 chỉ có 8 đợt, nên số của từng điều kiện có thể đổi nhiều khi thêm vài đợt. Mười sáu điều kiện cùng được thử, cái đứng đầu có phần may. Điều kiện ETF không có phần "trước 2024" để chọn trước rồi kiểm sau. '
                  'Các điều kiện cho biết mức rủi ro đang cao hay thấp, không cho biết thời điểm. Open Interest, Long/Short có từ 09/2020, DVOL từ 03/2021.'),
    dict(ma='trong_ngay', ten='5 mô hình giao dịch trong ngày (BTC, nến 5 và 15 phút)', nhom='Giao dịch trong ngày', nang=True, viet='16/12/2026',
         cau_hoi='Các mô hình giao dịch trong ngày hay gặp (phá biên đầu phiên, hồi quy về VWAP, quét thanh khoản, nén biến động, bộ 5 lớp, tự chuyển theo ADX) '
                 'chạy trên nến thật của BTC từ 2019 có lời sau phí không, và có hơn vào lệnh ngẫu nhiên cùng cách đặt cắt lỗ / chốt lời không?',
         nhan_dinh='Không mô hình nào có lời sau phí, ở cả nến 5 và 15 phút, cả trước và từ 2024: mỗi lệnh mất trung bình 0,07–0,16% sau phí, cộng dồn từ 2024 là âm vài trăm đến hơn chục nghìn R. '
                   'Phí là lý do chính: cắt lỗ đặt rất gần (thường 0,25–0,55% giá) nên phí 0,12% mỗi lệnh đã bằng 0,2–0,5R. Trước phí, các mô hình hồi quy về VWAP, quét thanh khoản, nén biến động và bộ 5 lớp '
                   'không hơn vào lệnh ngẫu nhiên cùng cách đặt. Riêng phá biên đầu phiên (ORB) có lời trước phí ở cả 8 năm (nến 15 phút, +0,01% đến +0,09% mỗi lệnh) và hơn ngẫu nhiên ở giai đoạn từ 2024, '
                   'nhưng mức đó chỉ bằng khoảng một nửa phí: phải có phí khứ hồi dưới khoảng 0,04% mới hòa vốn. Bộ tự chuyển theo ADX không tốt hơn ORB đứng riêng.',
         gioi_han='Một coin (BTC), nến giao ngay của Binance. Giữ nguyên tham số mặc định của trang gốc, không chỉnh trên dữ liệu này, nên cả hai giai đoạn đều là kiểm trên dữ liệu chưa thấy; '
                  'nhưng chính các tham số đó có thể đã được người viết trang gốc chọn sau khi nhìn thị trường. Giữ tối đa 1 ngày; không tính funding. '
                  'Không đo 3 mô hình cần OI / funding / basis / lịch tin và mô hình dòng lệnh (CVD) vì trang gốc dùng số tự sinh và CSDL nến chưa có khối lượng mua chủ động. '
                  'Nến 5 / 15 phút tải theo tháng, nên số chỉ đổi khi tải thêm tháng mới.'),
    dict(ma='orb', ten='Xem kỹ phá biên đầu phiên (ORB)', nhom='Giao dịch trong ngày', nang=True, viet='16/12/2026',
         cau_hoi='ORB là mô hình theo xu hướng: lấy biên độ 30 phút đầu phiên làm mốc, giá đóng ra ngoài phía nào thì vào lệnh theo phía đó. Lợi thế trước phí của nó nằm ở phiên nào, có thật không (so với đánh ngược chiều và vào ngẫu nhiên), '
                 'có giữ được qua các biến thể, các năm, các coin khác không, và phí phải thấp đến đâu mới có lời?',
         nhan_dinh='ORB là mô hình theo xu hướng (đánh theo đà phá vỡ), không phải đánh trong biên độ: biên độ 30 phút đầu phiên chỉ là mốc để biết giá thoát ra phía nào. Số liệu khớp với điều đó: đánh ngược chiều cùng lúc thì lỗ, '
                   'cắt lỗ xa (biên đối diện) và để lệnh chạy lâu thì lời trước phí cao hơn. Lợi thế có thật nhưng chỉ ở phiên New York: khoảng +0,08% mỗi lệnh trước phí ở cả hai giai đoạn, có lời ở cả 8 năm và cả lệnh mua lẫn lệnh bán, '
                   'hơn mọi lần vào ngẫu nhiên. Phiên London gần bằng 0. Gần 9/10 biến thể có lời trước phí, nên không phải nhờ một bộ tham số may mắn; nhưng lợi thế đang mỏng đi (trung bình mọi biến thể +0,10% trước 2024, +0,05% từ 2024), '
                   'nhất là kiểu "để lệnh chạy cả ngày" (+0,17% còn +0,05%). Các biến thể đứng đầu trước 2024 phần lớn rơi xuống giữa hoặc cuối bảng từ 2024. ETH giống BTC; các coin khác yếu hơn nhiều. '
                   'Với phí 0,12%, chỉ khoảng 7/100 biến thể còn lời từ 2024. Ở mức phí thường của Binance Futures (khoảng 0,10%), biến thể cắt lỗ biên đối diện chỉ quanh hòa vốn (BTC từ 2024: +3R, có lúc sụt 28R).',
         gioi_han='Lời tính theo từng lệnh, giữ tới 24 giờ có thể đè lên phiên hôm sau. Bảng biến thể thử hơn một nghìn tổ hợp nên biến thể đứng đầu có phần may; biến thể "cắt lỗ biên đối diện" được chọn sau khi xem bảng đó. '
                  'Mức phí maker / taker theo bậc thường của Binance Futures, chưa tính funding (dưới 1 ngày) và trượt giá lúc thị trường mạnh. Nến giao ngay, không phải nến hợp đồng.'),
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


# ------------------------------------------------------------------ 8. ADX bao TANG: ghep them cac chi so khac (H9)
def _adx_st(b):
    """b: nen khung (open, high, low, close, volume) -> (st, adx, +DI, -DI); st = 1 TANG / -1 GIAM / 0 KHONG RO (42 nen dau = 0)."""
    import numpy as np
    from lavita.tin_hieu import lavita_adx as AD
    a, p, m = (np.array(x, dtype=float) for x in AD.adx_day(list(b.high.values), list(b.low.values), list(b.close.values)))
    with np.errstate(invalid='ignore'):
        st = np.where((a > 25) & (p > m), 1, np.where((a > 25) & (m > p), -1, 0))
    st[:42] = 0
    return st, a, p, m


TEN_CS = dict(adx='ADX', adx_doi='ADX đổi 5 nến', di_lech='+DI trừ −DI', tu='số nến đã ở TĂNG', rsi='RSI 14', nen_cuoi='nến vừa đóng', lien_tang='số nến tăng liên tiếp',
              ma50='giá cách MA50', kl='khối lượng', rau_tren='râu trên', dao_dong='dao động', cach_dinh='cách đỉnh 20 nến', cach_day='cách đáy 20 nến', macd='MACD histogram',
              macd_doi='MACD histogram đổi', bb='vị trí trong dải Bollinger', stoch='Stochastic %K', ma20_50='MA20 cách MA50', loi5='lợi 5 nến', btc_nen='nến BTC vừa đóng',
              btc_rsi='RSI của BTC')


def _dac_diem(b):
    """21 chi so di kem tai moi nen (chi dung du lieu den nen do) + trang thai ADX + loi log cua tung nen."""
    import numpy as np
    import pandas as pd
    o, h, l, c, v = (b[x].values.astype(float) for x in ('open', 'high', 'low', 'close', 'volume'))
    st, a, p, m = _adx_st(b)
    r = np.r_[0.0, np.diff(np.log(c))]
    S_ = pd.Series
    ema = lambda x, n: S_(x).ewm(span=n, adjust=False).mean().values      # noqa: E731
    sig = S_(r).rolling(50, min_periods=30).std().values
    tu, lt = np.zeros(len(c)), np.zeros(len(c))
    for i in range(1, len(c)):
        tu[i] = tu[i - 1] + 1 if st[i] == st[i - 1] else 0
        lt[i] = lt[i - 1] + 1 if r[i] > 0 else 0
    ma50, ma20, sd20 = S_(c).rolling(50).mean().values, S_(c).rolling(20).mean().values, S_(c).rolling(20).std().values
    tr = np.r_[h[0] - l[0], np.maximum(h[1:] - l[1:], np.maximum(abs(h[1:] - c[:-1]), abs(l[1:] - c[:-1])))] / c
    mh = ema(c, 12) - ema(c, 26)
    mh = (mh - ema(mh, 9)) / c
    hh, ll = S_(h).rolling(14).max().values, S_(l).rolling(14).min().values
    rsi = _rsi(c)
    with np.errstate(divide='ignore', invalid='ignore'):
        f = dict(adx=a, adx_doi=a - np.r_[np.full(5, np.nan), a[:-5]], di_lech=p - m, tu=tu, rsi=rsi, nen_cuoi=r / sig, lien_tang=lt, ma50=np.log(c / ma50) / sig,
                 kl=v / S_(v).rolling(20).mean().values, rau_tren=(h - np.maximum(o, c)) / (h - l),
                 dao_dong=S_(tr).rolling(14).mean().values / S_(tr).rolling(100).mean().values,
                 cach_dinh=np.log(S_(h).rolling(20).max().values / c) / sig, cach_day=np.log(c / S_(l).rolling(20).min().values) / sig,
                 macd=mh / sig, macd_doi=(mh - np.r_[np.nan, mh[:-1]]) / sig, bb=(c - ma20) / (2 * sd20), stoch=100 * (c - ll) / (hh - ll),
                 ma20_50=np.log(ma20 / ma50) / sig, loi5=np.log(c / np.r_[np.full(5, np.nan), c[:-5]]) / sig)
    return st, f, r


def do_adx_ghep(goc, db, coins=None):
    import itertools
    import warnings
    import numpy as np
    import pandas as pd
    from btcf import trend
    from lavita.nghien_cuu import lavita_so_xu_huong as SX
    try:
        from sklearn.ensemble import HistGradientBoostingClassifier
        from sklearn.linear_model import LogisticRegression
        from sklearn.metrics import roc_auc_score
    except ImportError:
        LogisticRegression = None
    ds_coin = coins or _coins(goc)
    ds_coin = ['BTCUSDT'] + [s for s in ds_coin if s != 'BTCUSDT']                # BTC truoc: cac coin khac can ADX / RSI cua BTC
    KH = (('1d', '1 ngày'), ('4h', '4 giờ'))
    gom, btc = {k: [] for k, _ in KH}, {}
    for s in ds_coin:
        kl = SX.doc_nen(db, s)
        if len(kl) < 24 * 400:
            continue
        for key, _ in KH:
            tf = trend.FRAME_BY_KEY[key]
            b = trend.bars(kl, tf)
            if len(b) < 300:
                continue
            st, f, r = _dac_diem(b)
            ket = trend.bar_end(b.index, tf)
            if s == 'BTCUSDT':
                btc[key] = pd.DataFrame(dict(btc=st.astype(float), btc_nen=f['nen_cuoi'], btc_rsi=f['rsi']), index=ket)
            if key not in btc:
                continue
            for k in ('btc', 'btc_nen', 'btc_rsi'):
                f[k] = btc[key][k].reindex(ket).values
            i = np.where(st[:-1] == 1)[0]
            i = i[i >= 120]
            if not len(i):
                continue
            d = pd.DataFrame({k: f[k][i] for k in f})
            d['sau'] = r[i + 1]
            d['thang'] = np.asarray(ket.year * 12 + ket.month)[i]
            d['kiem'] = np.asarray(ket.year >= NAM_KIEM)[i]
            d['luc'] = np.asarray(ket.as_unit('ms').astype('int64'))[i]
            gom[key].append(d.replace([np.inf, -np.inf], np.nan))
    bang = []
    for key, ten_k in KH:
        if not gom[key]:
            continue
        d = pd.concat(gom[key], ignore_index=True)
        cot = [c for c in d.columns if c not in ('sau', 'thang', 'kiem', 'luc')]
        hoc, kiem = d[~d.kiem].reset_index(drop=True), d[d.kiem].reset_index(drop=True)
        if len(hoc) < 200 or len(kiem) < 100:
            continue
        co_so = float((kiem.sau > 0).mean())

        def dong(ten, chon, auc=''):
            x = kiem.sau.values[chon]
            if len(x) < 30:
                return [ten, S(len(x)), '–', '–', '–', auc]
            th = kiem.thang.values[chon]
            hon = [(x[th == t] > 0).mean() > co_so for t in np.unique(th) if (th == t).sum() >= 10]
            return [ten, S(len(x)), T((x > 0).mean()), P(float(np.exp(x).mean() - 1 - PHI), 2), T(np.mean(hon)) if hon else '–', auc]
        dg = [dong('Mọi lần ADX báo TĂNG (để so)', np.ones(len(kiem), bool))]
        if LogisticRegression is not None:
            tv = hoc[cot].median().fillna(0.0)
            lo, hi = hoc[cot].quantile(0.01), hoc[cot].quantile(0.99)
            xh = hoc[cot].fillna(tv).clip(lo, hi, axis=1)
            tb, dl = xh.mean(), xh.std().replace(0, 1.0).fillna(1.0)
            chuan = lambda p_: ((p_[cot].fillna(tv).clip(lo, hi, axis=1) - tb) / dl).values      # noqa: E731
            Xh, Xk, yh, yk = chuan(hoc), chuan(kiem), (hoc.sau > 0).values.astype(int), (kiem.sau > 0).values.astype(int)
            for ten_mh, mh in (('Ghép tuyến tính', LogisticRegression(C=0.1, max_iter=300)),
                               ('Ghép phi tuyến', HistGradientBoostingClassifier(max_depth=4, max_iter=150, learning_rate=0.05, min_samples_leaf=max(20, min(200, len(hoc) // 20), len(hoc) // 400), random_state=1))):
                try:
                    with warnings.catch_warnings():
                        warnings.simplefilter('ignore')
                        mh.fit(Xh, yh)
                        pk, ph = mh.predict_proba(Xk)[:, 1], mh.predict_proba(Xh)[:, 1]
                        auc = ('%.3f' % roc_auc_score(yk, pk)).replace('.', ',')
                except Exception:
                    continue
                dg.append(dong('%s: 10%% lần được chấm cao nhất' % ten_mh, pk >= np.quantile(ph, 0.9), auc))
                dg.append(dong('%s: 5%% lần được chấm cao nhất' % ten_mh, pk >= np.quantile(ph, 0.95)))
                dg.append(dong('%s: 10%% lần được chấm thấp nhất' % ten_mh, pk <= np.quantile(ph, 0.1)))
        # ---- luat ghep 2-3 dieu kien: chon o phan hoc, xem lai o phan kiem
        dk = {}
        for c in cot:
            if c == 'btc':
                for v_, t in ((1, 'BTC cũng báo TĂNG'), (-1, 'BTC báo GIẢM'), (0, 'BTC không rõ')):
                    dk[t] = (hoc[c].values == v_, kiem[c].values == v_)
                continue
            q1, q4 = hoc[c].quantile(0.2), hoc[c].quantile(0.8)
            if not (q1 < q4):
                continue
            dk['%s THẤP' % TEN_CS.get(c, c)] = (hoc[c].values <= q1, kiem[c].values <= q1)
            dk['%s CAO' % TEN_CS.get(c, c)] = (hoc[c].values >= q4, kiem[c].values >= q4)
        ten_dk = list(dk)
        nhom = [t.rsplit(' ', 1)[0] if not t.startswith('BTC ') else 'BTC ADX' for t in ten_dk]
        toi_thieu = max(300, len(hoc) // 150) if len(hoc) >= 6000 else max(30, len(hoc) // 20)
        yhb = hoc.sau.values > 0
        ds = []
        for k in (2, 3):
            for to in itertools.combinations(range(len(ten_dk)), k):
                if len({nhom[i] for i in to}) < k:
                    continue
                m = dk[ten_dk[to[0]]][0]
                for i in to[1:]:
                    m = m & dk[ten_dk[i]][0]
                    if m.sum() < toi_thieu:
                        break
                n = int(m.sum())
                if n >= toi_thieu:
                    ds.append((float(yhb[m].mean()), n, to))
        ds.sort(reverse=True)

        def mat_na(to):
            mk = dk[ten_dk[to[0]]][1]
            for i in to[1:]:
                mk = mk & dk[ten_dk[i]][1]
            return mk
        tot = [(ty, mat_na(to)) for ty, n, to in ds[:50]]
        tot = [(ty, mk) for ty, mk in tot if mk.sum() >= 30]
        if tot:
            sk = kiem.sau.values
            dg.append(['50 luật ghép 2–3 điều kiện tốt nhất ở phần trước %d (trung bình %d luật)' % (NAM_KIEM, len(tot)), S(np.mean([mk.sum() for _, mk in tot])),
                       T(np.mean([(sk[mk] > 0).mean() for _, mk in tot])), P(float(np.mean([np.exp(sk[mk]).mean() - 1 - PHI for _, mk in tot])), 2), '–',
                       'trước %d: %s' % (NAM_KIEM, T(np.mean([ty for ty, _ in tot])))])
        bang.append(dict(tieu_de='Khung %s – nến kế tiếp sau khi ADX báo TĂNG, phần từ %d (%s lần; học trên %s lần trước %d)' % (ten_k, NAM_KIEM, S(len(kiem)), S(len(hoc)), NAM_KIEM),
                         cot=['Cách chọn', 'Số lần', 'Nến kế tiếp tăng', 'Lợi trung bình sau phí', 'Số tháng hơn mức chung', 'Độ phân biệt (0,50 = đoán mò)'], dong=dg,
                         ghi_chu='Mô hình và luật đều chọn trên phần trước %d rồi mới xem phần từ %d. Lợi là của một nến kế tiếp, đã trừ phí 0,2%%. Đã thử %s luật có ít nhất %s lần ở phần học.' % (
                             NAM_KIEM, NAM_KIEM, S(len(ds)), S(toi_thieu))))
        d5 = []
        for ty, n, to in ds[:5]:
            mk = mat_na(to)
            z = kiem[mk]
            g = z.groupby('luc').sau.mean()
            d5.append([' + '.join(ten_dk[i] for i in to), S(n), T(ty), S(len(z)), T((z.sau > 0).mean()) if len(z) >= 30 else '–', T((g > 0).mean()) if len(g) >= 20 else '–',
                       P(float(np.exp(z.sau.values).mean() - 1 - PHI), 2) if len(z) >= 30 else '–'])
        if d5:
            bang.append(dict(tieu_de='Khung %s – 5 luật ghép tốt nhất ở phần trước %d, và kết quả từ %d' % (ten_k, NAM_KIEM, NAM_KIEM),
                             cot=['Luật (THẤP / CAO = nhóm 20%% thấp nhất / cao nhất)'.replace('%%', '%'), 'Trước %d: số lần' % NAM_KIEM, 'nến kế tiếp tăng', 'Từ %d: số lần' % NAM_KIEM, 'nến kế tiếp tăng',
                                  'tăng (đếm theo thời điểm)', 'lợi trung bình sau phí'], dong=d5))
    return dict(bang=bang)


# ------------------------------------------------------------------ 9. ADX x vung gia, khung ngay (H9)
VG_VAO = [('ngay', 'mua ngay ở giá đóng'), ('d70', 'mua chờ ở cận dưới vùng giá đóng 70%'), ('b50', 'mua chờ ở cận dưới biên độ 50%'), ('b70', 'mua chờ ở cận dưới biên độ 70%')]
VG_RA = [('cuoi', 'bán cuối ngày'), ('giua', 'đặt bán ở giá đóng cũ'), ('t70', 'đặt bán ở cận trên vùng giá đóng 70%'), ('bt70', 'đặt bán ở cận trên biên độ 70%')]
VG_ST = {1: 'TĂNG', -1: 'GIẢM', 0: 'KHÔNG RÕ', 9: 'bất kỳ'}


def _vg_mo_phong(hi, lo, cl, c0, gia_vao, gia_ra):
    """hi / lo / cl: [n, H] nen 1 gio cua khung toi. gia_vao None = mua ngay o c0; gia_ra None = ban cuoi khung. -> (khop, loi sau phi)."""
    import numpy as np
    n, H = hi.shape
    gio = np.arange(H)[None, :]
    if gia_vao is None:
        khop, k, vao = np.ones(n, bool), np.full(n, -1), c0
    else:
        m = lo <= gia_vao[:, None]
        khop, k, vao = m.any(1), m.argmax(1), gia_vao
    ban = cl[:, -1].copy()
    if gia_ra is not None:
        t = (hi >= gia_ra[:, None]) & (gio > k[:, None])           # chi tinh chot loi tu nen SAU nen khop (than trong)
        ban = np.where(t.any(1), gia_ra, ban)
    return khop, ban / vao - 1 - PHI


def do_adx_vung_gia(goc, db, coins=None):
    import numpy as np
    import pandas as pd
    from btcf import trend
    from lavita.nghien_cuu import lavita_so_xu_huong as SX
    from lavita.tin_hieu import lavita_bien_do as BD
    tk = None
    for g_ in (goc, GOC):
        p = os.path.join(g_, 'thong_ke', 'bien_do.json')
        if os.path.isfile(p):
            with open(p, encoding='utf-8') as f:
                tk = json.load(f)
            break
    if tk is None:
        raise RuntimeError('thiếu thong_ke\\bien_do.json')
    key, GIO = '1d', 3600 * 1000
    tf = trend.FRAME_BY_KEY[key]
    H = tf.bar_h
    hs70, hs50, g = tk['he_so'][key]['70'], tk['he_so'][key]['50'], BD.g_cua(tk, key)
    CL = [(v, r) for v, _ in VG_VAO for r, _ in VG_RA if not (v == 'ngay' and r == 'giua')]
    ds_coin = coins or _coins(goc)
    dong, btc = [], None
    for s in ['BTCUSDT'] + [x for x in ds_coin if x != 'BTCUSDT']:
        kl = SX.doc_nen(db, s)
        if len(kl) < 24 * 400:
            continue
        b = trend.bars(kl, tf)
        if len(b) < 300:
            continue
        st = _adx_st(b)[0]
        ket = trend.bar_end(b.index, tf).as_unit('ms').astype('int64')
        st = pd.Series(st[60:], index=ket[60:])
        if s == 'BTCUSDT':
            btc = st
            continue
        if btc is None:
            continue
        t = kl.index.as_unit('ms').astype('int64').values
        h, l, c = kl.high.values.astype(float), kl.low.values.astype(float), kl.close.values.astype(float)
        sg = BD.sigma_hc_np(c, g) * np.sqrt(H)
        vt = pd.Series(np.arange(len(t)), index=t + GIO)                        # gio DONG nen 1 gio -> vi tri
        i = vt.reindex(st.index).values
        ok = np.isfinite(i)
        i, stc, luc = i[ok].astype(int), st.values[ok], st.index.values[ok]
        ok = (i >= BD.CUA_SO_TV) & (i + H < len(t))
        i, stc, luc = i[ok], stc[ok], luc[ok]
        ok = (t[i + H] - t[i] == H * GIO) & np.isfinite(sg[i]) & (sg[i] > 0)   # khung toi khong thieu nen
        i, stc, luc = i[ok], stc[ok], luc[ok]
        if not len(i):
            continue
        w = i[:, None] + 1 + np.arange(H)[None, :]
        hi, lo, cl, c0, s0 = h[w], l[w], c[w], c[i], sg[i]
        muc = dict(d70=c0 * (1 + hs70['Zd'] * s0), b50=c0 * (1 - hs50['B'] * s0), b70=c0 * (1 - hs70['B'] * s0),
                   giua=c0, t70=c0 * (1 + hs70['Zt'] * s0), bt70=c0 * (1 + hs70['A'] * s0))
        sb = btc.reindex(luc).values
        for j, (v, r) in enumerate(CL):
            khop, loi = _vg_mo_phong(hi, lo, cl, c0, None if v == 'ngay' else muc[v], None if r == 'cuoi' else muc[r])
            dong.append(pd.DataFrame(dict(cl=j, st=stc, btc=sb, luc=luc, khop=khop, loi=np.where(khop, loi, np.nan))))
    if not dong:
        return dict(bang=[])
    d = pd.concat(dong, ignore_index=True).dropna(subset=['btc'])
    d['nam'] = pd.to_datetime(d.luc, unit='ms').dt.year
    d['kiem'] = d.nam >= NAM_KIEM

    def loc(j, sc, sb_):
        x = d[d.cl == j]
        return x[((x.st == sc) | (sc == 9)) & ((x.btc == sb_) | (sb_ == 9))]

    def o4(x):
        """-> [so thoi diem co lenh khop, ty le khop, ty le thoi diem co loi, loi tb theo thoi diem]"""
        k = x[x.khop]
        if len(k) < 30:
            return ['–', '–', '–', '–']
        gm = k.groupby('luc').loi.mean()
        return [S(len(gm)), T(x.khop.mean()), T((gm > 0).mean()), P(float(gm.mean()), 2)]
    cot = ['Trước %d: thời điểm' % NAM_KIEM, 'khớp', 'có lời', 'trung bình sau phí', 'Từ %d: thời điểm' % NAM_KIEM, 'khớp', 'có lời', 'trung bình sau phí']
    ten = lambda j: '%s → %s' % (dict(VG_VAO)[CL[j][0]], dict(VG_RA)[CL[j][1]])      # noqa: E731
    so_coin = int(d[d.cl == 0].groupby('luc').size().max()) if len(d) else 0
    b1 = dict(tieu_de='Khung ngày, không lọc theo ADX – các cách vào và ra (tối đa %d coin một ngày, không tính BTC)' % so_coin, cot=['Cách vào → cách ra'] + cot,
              dong=[[ten(j)] + o4(loc(j, 9, 9)[lambda x: ~x.kiem]) + o4(loc(j, 9, 9)[lambda x: x.kiem]) for j in range(len(CL))],
              ghi_chu='Vùng giá tính như trang Vùng giá & mốc (cận dưới biên độ 70%% = giá đóng trừ %s lần mức dao động một ngày). Mô phỏng bằng nến 1 giờ, phí 0,2%% mỗi vòng. '
                      'Thời điểm = số ngày có ít nhất một lệnh khớp; "có lời" và "trung bình" đếm theo ngày (nhiều coin cùng ngày là một phiếu).' % ('%.2f' % hs70['B']).replace('.', ','))
    j0 = CL.index(('b70', 'giua'))
    d2 = []
    for sc in (9, 1, 0, -1):
        for sb_ in (9, 1, 0, -1):
            x = loc(j0, sc, sb_)
            a, b_ = o4(x[~x.kiem]), o4(x[x.kiem])
            if a[0] != '–' or b_[0] != '–':
                d2.append(['Coin %s, BTC %s' % (VG_ST[sc], VG_ST[sb_])] + a + b_)
    bang = [b1]
    if d2:
        bang.append(dict(tieu_de='Mua chờ ở cận dưới biên độ 70%, đặt bán ở giá đóng cũ – theo ADX của coin và của BTC', cot=['ADX lúc nến ngày đóng'] + cot, dong=d2,
                         ghi_chu='Dòng "Coin TĂNG, BTC TĂNG" là tổ hợp đang được ghi trong sổ theo dõi.'))
    y = loc(j0, 1, 1)
    y = y[y.khop]
    d3 = [[str(n), S(len(z)), S(z.luc.nunique()), T((z.loi > 0).mean()), P(float(z.loi.mean()), 2), P(float(z.loi.median()), 2), P(float(z.loi.min()), 1)] for n, z in y.groupby('nam') if len(z) >= 10]
    if d3:
        bang.append(dict(tieu_de='Tổ hợp coin TĂNG + BTC TĂNG (mua chờ ở cận dưới biên độ 70%, đặt bán ở giá đóng cũ) – theo năm, tính theo lần khớp',
                         cot=['Năm', 'Số lần khớp', 'Số ngày', 'Có lời', 'Trung bình sau phí', 'Lần ở giữa', 'Lần xấu nhất'], dong=d3,
                         ghi_chu='Không có cắt lỗ: lệnh không chạm giá bán thì bán ở giá đóng cuối ngày.'))
    return dict(bang=bang)


# ------------------------------------------------------------------ 10. canh bao truoc dot sut giam lon cua BTC (H10)
SG_3, SG_7 = -0.10, -0.15          # "sut giam lon": gia dong thap nhat trong 3 ngay toi <= -10% HOAC trong 7 ngay toi <= -15%
SG_TRUOC = 3                       # "bat duoc" = dieu kien da bat trong 3 ngay truoc ngay dau dot (tinh ca ngay dau)


def _chuoi(db, ten):
    """Chuoi `series` cua CSDL -> (ts ms tang dan, gia tri) dang numpy; thieu bang / thieu chuoi -> 2 mang rong."""
    import sqlite3
    import numpy as np
    try:
        c = sqlite3.connect('file:%s?mode=ro' % str(db).replace(chr(92), '/'), uri=True, timeout=30)
        try:
            r = c.execute('SELECT ts, value FROM series WHERE name=? AND value IS NOT NULL ORDER BY ts', (ten,)).fetchall()
        finally:
            c.close()
    except Exception:
        r = []
    if not r:
        return np.array([], dtype='int64'), np.array([], dtype=float)
    a = np.array(r, dtype=float)
    return a[:, 0].astype('int64'), a[:, 1]


def _tai_luc(ts, v, luc):
    """Gia tri MOI NHAT da co tai tung moc `luc` (ms) - khong nhin truoc; chua co -> nan."""
    import numpy as np
    if not len(ts):
        return np.full(len(luc), np.nan)
    i = np.searchsorted(ts, luc, side='right') - 1
    return np.where(i >= 0, v[np.clip(i, 0, len(v) - 1)], np.nan)


def _nhan_sut_giam(c):
    """c: gia dong nen ngay -> mang bool: tu ngay t, dot sut giam lon xay ra trong nhung ngay toi (7 ngay cuoi chua biet = False)."""
    import numpy as np
    n = len(c)
    y = np.zeros(n, bool)
    for i in range(n - 1):
        m3 = c[i + 1:i + 4].min() / c[i] - 1
        m7 = c[i + 1:i + 8].min() / c[i] - 1
        y[i] = (m3 <= SG_3) or (m7 <= SG_7)
    return y


def _cac_dot(y, cach=7):
    """-> [(vi tri ngay dau, vi tri ngay cuoi)] ; 2 ngay canh bao cach nhau > `cach` ngay la 2 dot."""
    import numpy as np
    ds, dau, truoc = [], None, None
    for i in np.where(y)[0]:
        if dau is None or i - truoc > cach:
            if dau is not None:
                ds.append((int(dau), int(truoc)))
            dau = i
        truoc = i
    if dau is not None:
        ds.append((int(dau), int(truoc)))
    return ds


def do_sut_giam_lon(goc, db, coins=None):
    import numpy as np
    import pandas as pd
    d = _nen_ngay(db, 'BTCUSDT')
    c = d.c.values.astype(float)
    n = len(c)
    luc = np.asarray(d.luc.dt.tz_localize(None) if getattr(d.luc.dt, 'tz', None) is not None else d.luc).astype('datetime64[ms]').astype('int64')
    nam = d.luc.dt.year.values
    S_ = pd.Series
    y = _nhan_sut_giam(c)

    def pv(s, w):                                   # phan vi cua gia tri hom nay trong w ngay gan nhat (0-100)
        return S_(s).rolling(w).apply(lambda x: (x <= x[-1]).mean() * 100, raw=True).values
    ma20, ma50 = S_(c).rolling(20).mean().values, S_(c).rolling(50).mean().values
    r = np.r_[np.nan, np.diff(np.log(c))]
    rv30 = S_(r).rolling(30).std().values
    rsi = _rsi(c)
    b = pd.DataFrame(dict(open=d.o.values, high=d.h.values, low=d.l.values, close=c, volume=d.v.values))
    adx_st = _adx_st(b)[0]
    NGAY = 86400000
    # --- chuoi ngoai gia (co the thieu o CSDL nho / giai doan dau): thieu -> nan -> dieu kien khong tinh cho ngay do
    f_ts, f_v = _chuoi(db, 'BTCUSDT:funding')
    f7 = _tai_luc(f_ts, S_(f_v).rolling(21, min_periods=15).mean().values, luc) if len(f_ts) else np.full(n, np.nan)      # 21 lan = 7 ngay
    o_ts, o_v = _chuoi(db, 'BTCUSDT:oi_arc')
    oi, oi7 = _tai_luc(o_ts, o_v, luc), _tai_luc(o_ts, o_v, luc - 7 * NGAY)
    l_ts, l_v = _chuoi(db, 'BTCUSDT:ls_ratio_arc')
    ls = _tai_luc(l_ts, l_v, luc)
    v_ts, v_v = _chuoi(db, 'BTCUSDT:dvol')
    dvol = _tai_luc(v_ts, v_v, luc)
    e_ts, e_v = _chuoi(db, 'BTCUSDT:etf_flow')                                        # trieu USD / phien, moc = 00:00 UTC hom sau (khong dung som)
    e5 = _tai_luc(e_ts, S_(e_v).rolling(5).sum().values, luc) if len(e_ts) else np.full(n, np.nan)
    e3 = _tai_luc(e_ts, S_((e_v < 0).astype(float)).rolling(3).sum().values, luc) if len(e_ts) else np.full(n, np.nan)
    if len(e_ts):                                                                    # so ETF cu hon 4 ngay (nghi le / ngung cap nhat) -> khong dung
        cu = luc - _tai_luc(e_ts, e_ts.astype(float), luc) > 4 * NGAY
        e5[cu], e3[cu] = np.nan, np.nan
    with np.errstate(invalid='ignore', divide='ignore'):
        DK = [
            ('Giá dưới MA50', c < ma50, ma50),
            ('MA20 dưới MA50', ma20 < ma50, ma50),
            ('Giá cao hơn MA50 từ 10% (kéo căng)', c > ma50 * 1.10, ma50),
            ('Đã giảm từ 5% trong 3 ngày qua', np.r_[np.full(3, np.nan), c[3:] / c[:-3] - 1] <= -0.05, np.r_[np.full(3, np.nan), c[3:]]),
            ('RSI nến ngày dưới 30', rsi < 30, rsi),
            ('ADX nến ngày báo GIẢM', adx_st == -1, np.where(np.arange(n) >= 60, 1.0, np.nan)),
            ('Biến động 30 ngày trong 20% thấp nhất của 180 ngày (lặng sóng)', pv(rv30, 180) <= 20, pv(rv30, 180)),
            ('Biến động 30 ngày trong 20% cao nhất của 180 ngày', pv(rv30, 180) >= 80, pv(rv30, 180)),
            ('Funding nóng (trung bình 7 ngày trên 0,01% và trong 10% cao nhất của 90 ngày)', (f7 > 0.0001) & (pv(f7, 90) >= 90), pv(f7, 90)),
            ('Funding âm (trung bình 7 ngày dưới 0)', f7 < 0, f7),
            ('Open Interest tăng từ 10% trong 7 ngày', oi / oi7 - 1 >= 0.10, oi / oi7),
            ('Long/Short trong 10% cao nhất của 90 ngày (Long đông)', pv(ls, 90) >= 90, pv(ls, 90)),
            ('Biến động kỳ vọng (DVOL) cao hơn biến động thực 30 ngày từ 1,3 lần', dvol / (rv30 * np.sqrt(365) * 100) >= 1.3, dvol / rv30),
            ('ETF rút ròng từ 1 tỷ USD trong 5 phiên', e5 <= -1000, e5),
            ('ETF rút ròng 3 phiên liên tiếp', e3 >= 3, e3),
            ('Giá dưới MA50 và đã giảm từ 5% trong 3 ngày qua', (c < ma50) & (np.r_[np.full(3, np.nan), c[3:] / c[:-3] - 1] <= -0.05), ma50),
        ]
    hop_le = np.zeros(n, bool)
    hop_le[200:n - 7] = True                          # bo doan chua du lich su va 7 ngay cuoi chua co ket qua
    dot = [(a, z) for a, z in _cac_dot(y) if hop_le[a]]
    kiem = nam >= NAM_KIEM

    def do(bat, co, ky):
        """ky: mang bool chon giai doan. -> [bat % thoi gian, trung khi bat, so voi nen, bat duoc dot (ngau nhien cung bat)]"""
        m = hop_le & ky & np.isfinite(np.where(np.isfinite(co), 1.0, np.nan))
        if m.sum() < 100:
            return ['–', '–', '–', '–']
        on = bat & m
        nen = y[m].mean()
        gan = S_(on.astype(float)).rolling(SG_TRUOC + 1, min_periods=1).max().values > 0          # da bat trong 3 ngay truoc (tinh ca hom do)
        ds = [a for a, _ in dot if m[a]]
        bat_duoc = '%d/%d' % (sum(bool(gan[a]) for a in ds), len(ds)) if ds else '0/0'
        trung = y[on].mean() if on.sum() >= 10 else np.nan
        return [T(on.sum() / m.sum()), '–' if trung != trung else P(trung, 1, False), '–' if trung != trung or not nen else ('%.1f lần' % (trung / nen)).replace('.', ','),
                '%s (ngẫu nhiên: %s)' % (bat_duoc, T(gan[m].mean()))]
    dong = [[ten] + do(bat, co, ~kiem) + do(bat, co, kiem) for ten, bat, co in DK]
    nen_h, nen_k = y[hop_le & ~kiem].mean() if (hop_le & ~kiem).any() else np.nan, y[hop_le & kiem].mean() if (hop_le & kiem).any() else np.nan
    b_dk = dict(tieu_de='Các điều kiện cảnh báo – trước %d và từ %d' % (NAM_KIEM, NAM_KIEM),
                cot=['Điều kiện (xét lúc nến ngày đóng)', 'Trước %d: bật' % NAM_KIEM, 'trúng khi bật', 'so với nền', 'bắt được đợt', 'Từ %d: bật' % NAM_KIEM, 'trúng khi bật', 'so với nền', 'bắt được đợt'],
                dong=dong,
                ghi_chu='Sụt giảm lớn = giá đóng thấp nhất trong 3 ngày tới giảm từ 10%%, hoặc trong 7 ngày tới giảm từ 15%%. Tỷ lệ nền (ngày bất kỳ nằm ngay trước một đợt): trước %d là %s, từ %d là %s. '
                        '"Trúng khi bật" = trong các ngày điều kiện bật, bao nhiêu ngày nằm ngay trước một đợt. "So với nền" bằng 1 lần nghĩa là điều kiện không có giá trị. '
                        '"Bắt được đợt" = điều kiện đã bật trong 3 ngày trước ngày đầu của đợt; số trong ngoặc là tỷ lệ một ngày bất kỳ cũng thỏa điều đó, tức mức bắt được nhờ may. '
                        'Dấu – là chưa có dữ liệu ở giai đoạn đó hoặc bật dưới 10 ngày.' % (NAM_KIEM, P(nen_h, 1, False), NAM_KIEM, P(nen_k, 1, False)))
    d_nam = []
    for nm in sorted(set(nam[hop_le])):
        m = hop_le & (nam == nm)
        d_nam.append([str(nm), S(m.sum()), S(sum(1 for a, _ in dot if nam[a] == nm)), S(y[m].sum()), P(y[m].mean(), 1, False)])
    b_nam = dict(tieu_de='Số đợt sụt giảm lớn của BTC theo năm', cot=['Năm', 'Số ngày xét', 'Số đợt', 'Số ngày nằm ngay trước một đợt', 'Tỷ lệ nền'], dong=d_nam)
    bang = [b_dk, b_nam]
    d_dot = []
    for a, z in dot:
        if nam[a] < NAM_KIEM:
            continue
        day = c[a:min(n, z + 8)].min()
        bat = [ten.split(' (')[0] for ten, bt, co in DK if bool(S_((bt & np.isfinite(np.where(np.isfinite(co), 1.0, np.nan))).astype(float)).iloc[max(0, a - SG_TRUOC):a + 1].max() > 0)]
        d_dot.append([_ngay(d.luc.iloc[a]), S(c[a]), S(day), P(day / c[a] - 1), '%d/%d' % (len(bat), len(DK)), '; '.join(bat) or '(không điều kiện nào)'])
    if d_dot:
        bang.append(dict(tieu_de='Các đợt từ %d và những điều kiện đã bật trong 3 ngày trước đó' % NAM_KIEM,
                         cot=['Ngày đầu đợt', 'Giá đóng', 'Đáy sau đó', 'Mức giảm', 'Số điều kiện bật', 'Điều kiện đã bật'], dong=d_dot))
    dang = [ten.split(' (')[0] for ten, bt, co in DK if bool(bt[-1]) and np.isfinite(co[-1])]
    return dict(bang=bang, hien_tai='Nến ngày đóng %s, giá %s: đang bật %d/%d điều kiện%s' % (_ngay(d.luc.iloc[-1]), S(c[-1]), len(dang), len(DK), (' – ' + '; '.join(dang)) if dang else ''))


# ------------------------------------------------------------------ 11. mo hinh giao dich trong ngay (L1, tham khao trang "BTC Intraday Quant Arena")
def _P3(v):
    return P(v, 3)


def do_trong_ngay(goc, db, coins=None, so_lap=None):
    import numpy as np
    import pandas as pd
    from lavita.nghien_cuu import lavita_trong_ngay as TN
    p = os.path.join(os.path.dirname(os.path.abspath(db)), 'nen_ngan.sqlite')
    if not os.path.isfile(p):
        raise RuntimeError('chưa có data\\nen_ngan.sqlite (chạy lavita_tai_nen_ngan.py để tải nến 5 / 15 phút)')
    kq = TN.do_tat_ca(p, so_lap=so_lap or TN.SO_LAP)
    if not kq:
        raise RuntimeError('nen_ngan.sqlite chưa có nến 5 / 15 phút của BTC')
    GD = (('truoc', 'Trước %d' % NAM_KIEM), ('tu', 'Từ %d' % NAM_KIEM))

    def tach(L):
        ny = pd.to_datetime(L.t_vao.values, unit='ms').year.values if len(L) else np.array([])
        return {'truoc': L[ny < NAM_KIEM] if len(L) else L, 'tu': L[ny >= NAM_KIEM] if len(L) else L}

    bang, co_loi = [], []
    for k, v in kq.items():
        dong = []
        for ma, ten in TN.MO_HINH:
            r = [ten]
            for gd, _ in GD:
                s = TN.thong_ke(tach(v['lenh'][ma])[gd])
                nn = v['nn'][(ma, gd)]
                if not s:
                    r += ['0', '–', '–', '–', '–']
                    continue
                hon = len(nn) and s['truoc'] > nn.max()
                r += [S(s['so']), T(s['thang']), _P3(s['truoc']), '%s · %s' % (_P3(nn.mean()) if len(nn) else '–', 'mô hình hơn' if hon else 'không hơn'), _P3(s['sau'])]
                if gd == 'tu' and s['sau'] > 0:
                    co_loi.append('%s (%s)' % (ten, k))
            dong.append(r)
        cot = ['Mô hình (nến %s)' % k]
        for _, t in GD:
            cot += ['%s: số lệnh' % t, 'thắng', 'lời TB/lệnh trước phí', 'ngẫu nhiên cùng cách đặt', 'lời TB/lệnh sau phí']
        bang.append(dict(tieu_de='Nến %s của BTC – trước %d và từ %d' % (k, NAM_KIEM, NAM_KIEM), cot=cot, dong=dong,
                         ghi_chu='"Lời TB/lệnh" tính theo %% giá. Phí + trượt giá %s mỗi lệnh (khứ hồi, 0,06%% mỗi chiều). "Ngẫu nhiên cùng cách đặt" = vào ở nến ngẫu nhiên cùng giai đoạn, cùng chiều, '
                                 'cùng khoảng cắt lỗ / chốt lời, lặp %d lần; "mô hình hơn" nghĩa là lời trước phí của mô hình cao hơn cả %d lần ngẫu nhiên.' % (P(TN.PHI, 2, False), TN.SO_LAP if not so_lap else so_lap, TN.SO_LAP if not so_lap else so_lap)))
    d_r = []
    for k, v in kq.items():
        for ma, ten in TN.MO_HINH:
            s = TN.thong_ke(tach(v['lenh'][ma])['tu'])
            if s:
                d_r.append([ten, k, S(s['so']), S(s['tong_R'], 0).replace('-', '−'), S(s['sut_R'], 0), ('%.2f' % s['pf']).replace('.', ','), T(s['thang_loi'])])
    bang.append(dict(tieu_de='Cộng dồn từ %d, mỗi lệnh rủi ro 1R (sau phí)' % NAM_KIEM, cot=['Mô hình', 'Nến', 'Số lệnh', 'Tổng (R)', 'Sụt sâu nhất (R)', 'Profit factor', 'Tháng có lời'],
                     dong=d_r, ghi_chu='1R = số tiền chấp nhận mất nếu chạm cắt lỗ (ví dụ 1% vốn). Phí tính theo R nặng hơn khi cắt lỗ gần: cắt lỗ cách 0,4% thì phí 0,12% đã bằng 0,3R. Profit factor dưới 1 là lỗ.'))
    k0 = '15m' if '15m' in kq else next(iter(kq))
    v = kq[k0]
    nam_l = {ma: pd.to_datetime(v['lenh'][ma].t_vao.values, unit='ms').year.values for ma, _ in TN.MO_HINH}
    d_nam = []
    for nm in sorted(set(np.concatenate([x for x in nam_l.values() if len(x)]).tolist())):
        r = [str(nm)]
        for ma, _ in TN.MO_HINH:
            L = v['lenh'][ma][nam_l[ma] == nm]
            r.append('%s (%s)' % (_P3(L.loi.mean()), S(len(L))) if len(L) else '–')
        d_nam.append(r)
    bang.append(dict(tieu_de='Lời TB/lệnh TRƯỚC phí theo năm (nến %s), trong ngoặc là số lệnh' % k0, cot=['Năm'] + [t for _, t in TN.MO_HINH], dong=d_nam,
                     ghi_chu='Trước phí để thấy mô hình có bắt được gì không; trừ thêm %s mỗi lệnh là số thực nhận.' % P(TN.PHI, 2, False)))
    den = max(x['den'] for x in kq.values())
    ht = 'Nến 5 / 15 phút có đến %s. Từ %d, %s' % (time.strftime('%d/%m/%Y', time.gmtime(den / 1000)), NAM_KIEM,
                                                 ('có lời sau phí: ' + '; '.join(co_loi)) if co_loi else 'không mô hình nào có lời sau phí')
    return dict(bang=bang, hien_tai=ht)


# ------------------------------------------------------------------ 12. xem ky ORB (L3)
def _mo_ta_orb(p):
    return 'khung %d phút, chờ %s phút, %s, cắt lỗ %s, %s, giữ %d giờ, %s' % (
        p['cua_so'], p['cho'], 'lọc khối lượng' if p['vol'] else 'không lọc khối lượng',
        {'mid': 'giữa biên', 'opp': 'biên đối diện', 'atr': '1,5 ATR'}[p['sl']],
        ('chốt %sR' % ('%g' % p['rr']).replace('.', ',')) if p['rr'] == p['rr'] and p['rr'] else 'không chốt lời', p['giu_h'],
        'vào giá mở nến sau' if p['vao'] == 'mo' else 'lệnh dừng ở biên')


def do_orb(goc, db, coins=None, lap=40, chi_coin=None):
    import numpy as np
    import pandas as pd
    from lavita.nghien_cuu import lavita_orb as OR
    from lavita.nghien_cuu import lavita_trong_ngay as TN
    p_ngan = os.path.join(os.path.dirname(os.path.abspath(db)), 'nen_ngan.sqlite')
    d = TN.doc_nen(p_ngan, 'BTCUSDT', '15m')
    if d is None:
        raise RuntimeError('chưa có nến 15 phút của BTC trong data\\nen_ngan.sqlite (chạy lavita_tai_nen_ngan.py)')
    cb = TN.chi_bao(d)
    nam_nen = pd.to_datetime(d.t.values, unit='ms').year.values
    GD = (('truoc', 'Trước %d' % NAM_KIEM, lambda x: x < NAM_KIEM), ('tu', 'Từ %d' % NAM_KIEM, lambda x: x >= NAM_KIEM))
    md = OR.MAC_DINH
    # --- 1. theo phien
    d1 = []
    tat = OR.orb(d, cb, ('L', 'N'), **md)
    for ten, X0 in (('London (08:00 giờ Anh)', tat[tat.phien == 'L']), ('New York (09:30 giờ Mỹ)', tat[tat.phien == 'N']), ('Cả hai phiên', tat)):
        r = [ten]
        for _, _, f in GD:
            X = X0[f(X0.nam.values)]
            nn = OR.ngau_nhien(d, X, md['rr'], md['giu_h'], f(nam_nen), lap)
            r += [S(len(X)), _P3(X.loi.mean()) if len(X) else '–', '%s / %s' % (_P3(X[X.ch > 0].loi.mean()), _P3(X[X.ch < 0].loi.mean())),
                  _P3(OR.nguoc_chieu(d, X, md['rr'], md['giu_h'])), ('%s · cao nhất %s' % (_P3(nn.mean()), _P3(nn.max()))) if len(nn) else '–']
        d1.append(r)
    cot = ['Phiên']
    for _, t, _ in GD:
        cot += ['%s: số lệnh' % t, 'lời TB/lệnh trước phí', 'lệnh mua / lệnh bán', 'đánh ngược chiều', 'vào ngẫu nhiên (%d lần)' % lap]
    b1 = dict(tieu_de='BTC nến 15 phút, tham số của trang gốc: tách theo phiên', cot=cot, dong=d1,
              ghi_chu='Tham số trang gốc: khung 30 phút đầu phiên, chờ phá biên tối đa 2 giờ, khối lượng nến phá > 1,2 lần trung bình 20 nến, cắt lỗ 0,55 lần biên độ, chốt 2R, vào ở giá mở nến sau. '
                      '"Đánh ngược chiều" = cùng lúc vào, chiều ngược lại, cùng khoảng cắt lỗ / chốt: âm nghĩa là mô hình đoán đúng chiều. "Vào ngẫu nhiên" = cùng chiều, cùng khoảng cắt lỗ / chốt, nến ngẫu nhiên cùng giai đoạn. '
                      'Phí + trượt %s mỗi lệnh chưa trừ.' % P(OR.PHI, 2, False))
    # --- 2. theo nam
    N = tat[tat.phien == 'N']
    d2 = []
    for nm in sorted(set(tat.nam.tolist())):
        x, y = tat[(tat.nam == nm) & (tat.phien == 'L')], N[N.nam == nm]
        d2.append([str(nm), _P3(x.loi.mean()) if len(x) else '–', _P3(y.loi.mean()) if len(y) else '–', _P3(y[y.ch > 0].loi.mean()) if (y.ch > 0).any() else '–',
                   _P3(y[y.ch < 0].loi.mean()) if (y.ch < 0).any() else '–', S(len(y))])
    b2 = dict(tieu_de='Theo năm: lời TB/lệnh trước phí', cot=['Năm', 'London', 'New York', 'New York: lệnh mua', 'New York: lệnh bán', 'Số lệnh New York'], dong=d2)
    # --- 3, 4. luoi bien the phien NY
    R = OR.luoi(d, cb)
    ten_ts = dict(cua_so='Khung đầu phiên', cho='Chờ phá biên tối đa', vol='Lọc khối lượng', sl='Cắt lỗ', rr='Chốt lời', giu_h='Giữ tối đa', vao='Cách vào')
    gt = dict(cua_so=lambda v: '%d phút' % v, cho=lambda v: '%d phút' % v, vol=lambda v: 'có (> 1,2 lần TB20)' if v else 'không',
              sl=lambda v: {'mid': 'giữa biên', 'opp': 'biên đối diện', 'atr': '1,5 ATR'}[v], rr=lambda v: ('%gR' % v).replace('.', ',') if v == v and v else 'không đặt',
              giu_h=lambda v: '%d giờ' % v, vao=lambda v: 'giá mở nến sau' if v == 'mo' else 'lệnh dừng ở biên')
    d3 = [['Số biến thể đo được', S(len(R)), S(len(R))],
          ['Biến thể có lời trước phí', T((R.g1 > 0).mean()), T((R.g2 > 0).mean())],
          ['Biến thể có lời sau phí %s' % P(OR.PHI, 2, False), T((R.g1 > OR.PHI).mean()), T((R.g2 > OR.PHI).mean())],
          ['Lời TB/lệnh trước phí, trung bình mọi biến thể', _P3(R.g1.mean()), _P3(R.g2.mean())]]
    for k in OR.LUOI:
        for v_, g in R.groupby(R[k].fillna(0) if k == 'rr' else R[k]):
            d3.append(['%s: %s' % (ten_ts[k], gt[k](v_ if not (k == 'rr' and v_ == 0) else None)), _P3(g.g1.mean()), _P3(g.g2.mean())])
    b3 = dict(tieu_de='%s biến thể ORB phiên New York (BTC, nến 15 phút)' % S(len(R)), cot=['Mục', 'Trước %d' % NAM_KIEM, 'Từ %d' % NAM_KIEM], dong=d3,
              ghi_chu='Mỗi dòng tham số là lời TB/lệnh trước phí, lấy trung bình qua mọi biến thể có giá trị đó. "Lệnh dừng ở biên" chỉ dùng khối lượng / ATR của nến trước nến phá biên (nến phá chưa đóng thì chưa biết).')
    R['h2'] = R.g2.rank(ascending=False, method='min')
    top = R.sort_values('g1', ascending=False).head(8)
    d4 = [[_mo_ta_orb(r._asdict()), _P3(r.g1), _P3(r.g2), '%d / %d' % (r.h2, len(R))] for r in top.itertuples()]
    b4 = dict(tieu_de='8 biến thể tốt nhất trước %d và kết quả của chúng từ %d' % (NAM_KIEM, NAM_KIEM), cot=['Biến thể', 'Trước %d: lời TB/lệnh trước phí' % NAM_KIEM, 'Từ %d' % NAM_KIEM, 'Hạng từ %d' % NAM_KIEM],
              dong=d4, ghi_chu='Chọn trên giai đoạn trước rồi xem giai đoạn sau: nếu biến thể tốt thật thì hạng từ %d phải vẫn cao.' % NAM_KIEM)
    # --- 5. coin khac
    ds_coin = chi_coin or OR.coin_co_lich_su(p_ngan)
    d5, mang = [], {k: [] for k in ('a', 'b', 'c', 'e')}
    for s in ['BTCUSDT'] + sorted(x for x in ds_coin if x != 'BTCUSDT'):
        dd = d if s == 'BTCUSDT' else TN.doc_nen(p_ngan, s, '15m')
        if dd is None:
            continue
        cc = cb if s == 'BTCUSDT' else TN.chi_bao(dd)
        X, Y, Z = OR.orb(dd, cc, ('N',), **md), OR.orb(dd, cc, ('N',), **OR.V2), OR.orb(dd, cc, ('L',), **md)
        val = []
        for k, L, f in (('a', X, GD[0][2]), ('b', X, GD[1][2]), ('c', Y, GD[1][2]), ('e', Z, GD[1][2])):
            m = f(L.nam.values) if len(L) else np.array([], bool)
            g = L[m].loi.mean() if m.sum() >= 50 else np.nan
            val.append(g)
            if s != 'BTCUSDT':
                mang[k].append(g)
        d5.append([s.replace('USDT', '')] + [_P3(x) for x in val])
    if len(d5) > 1:
        tb = [np.nanmean(mang[k]) if np.isfinite(mang[k]).any() else np.nan for k in ('a', 'b', 'c', 'e')]
        d5.append(['Trung bình các coin khác (%d)' % (len(d5) - 1)] + [_P3(x) for x in tb])
        d5.append(['Số coin khác có lời trước phí'] + ['%d / %d' % (np.sum(np.array(mang[k]) > 0), np.isfinite(mang[k]).sum()) for k in ('a', 'b', 'c', 'e')])
        d5.append(['Số coin khác có lời sau phí %s' % P(OR.PHI, 2, False)] + ['%d / %d' % (np.sum(np.array(mang[k]) > OR.PHI), np.isfinite(mang[k]).sum()) for k in ('a', 'b', 'c', 'e')])
    b5 = dict(tieu_de='Các coin khác (nến 15 phút): lời TB/lệnh trước phí', cot=['Coin', 'New York, tham số gốc, trước %d' % NAM_KIEM, 'New York, tham số gốc, từ %d' % NAM_KIEM,
                                                                            'New York, cắt lỗ biên đối diện + chốt 3R, từ %d' % NAM_KIEM, 'London, tham số gốc, từ %d' % NAM_KIEM],
              dong=d5, ghi_chu='Chỉ các coin có nến 15 phút từ trước 2022. Ô có dưới 50 lệnh để trống.')
    # --- 6. muc phi
    d6 = []
    for s in ('BTCUSDT', 'ETHUSDT'):
        dd = d if s == 'BTCUSDT' else TN.doc_nen(p_ngan, s, '15m')
        if dd is None:
            continue
        cc = cb if s == 'BTCUSDT' else TN.chi_bao(dd)
        for ten_v, p in (('tham số gốc', md), ('cắt lỗ biên đối diện, chốt 3R, giữ 4 giờ', OR.V2)):
            L = OR.orb(dd, cc, ('N',), **p)
            for _, tgd, f in GD:
                X = L[f(L.nam.values)]
                if not len(X):
                    continue
                for cach, ten_p in (('0,12', '0,12% mỗi lệnh'), ('0,10', '0,10% (taker 0,045% hai chiều + trượt)'), ('maker', 'vào taker, chốt lời bằng lệnh giới hạn')):
                    sau, tong, sut, q, nq = OR.theo_R(X, OR.phi_thuc(X, cach))
                    d6.append([s.replace('USDT', ''), ten_v, tgd, ten_p, _P3(X.loi.mean()), _P3(sau), S(tong, 0).replace('-', '−'), S(sut, 0), '%d / %d' % (q, nq)])
    b6 = dict(tieu_de='Mức phí: phiên New York, BTC và ETH', cot=['Coin', 'Biến thể', 'Giai đoạn', 'Phí', 'Trước phí', 'Sau phí', 'Tổng (R)', 'Sụt sâu nhất (R)', 'Quý có lời'], dong=d6,
              ghi_chu='1R = số tiền chấp nhận mất khi chạm cắt lỗ. Biên mở phiên hẹp thì cắt lỗ gần, phí chiếm phần lớn của 1R: vì vậy lời theo % có thể dương mà tổng R vẫn âm. '
                      'Biến thể "cắt lỗ biên đối diện" được chọn sau khi xem bảng biến thể, nên số của nó có phần may.')
    Nt = N[N.nam >= NAM_KIEM]
    ht = 'ORB phiên New York (BTC, nến 15 phút, tham số gốc) từ %d: %s lệnh, lời TB %s/lệnh trước phí, %s sau phí %s' % (
        NAM_KIEM, S(len(Nt)), _P3(Nt.loi.mean()) if len(Nt) else '–', _P3(Nt.loi.mean() - OR.PHI) if len(Nt) else '–', P(OR.PHI, 2, False))
    return dict(bang=[b1, b2, b3, b4, b5, b6], hien_tai=ht)


HAM = dict(xu_huong_adx=do_xu_huong_adx, sut_giam_lon=do_sut_giam_lon, trong_ngay=do_trong_ngay, orb=do_orb, adx_ghep=do_adx_ghep, adx_vung_gia=do_adx_vung_gia, rsi_btc_ngay=do_rsi_btc_ngay, rsi_su_kien=do_rsi_su_kien, rsi_qua_ban_ngay=do_rsi_qua_ban_ngay, dinh_day=do_dinh_day,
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
