# -*- coding: utf-8 -*-
"""LAVITA E1 (21/11/2026) - TU DIEN CHI SO: 1 noi duy nhat liet ke MOI chi so / con so cua phan mem, xep theo CAU HOI no tra loi,
moi muc co: do gi - cach tinh - cach doc - sai lam hay gap - xem o dau - BANG CHUNG da do (lay tu file ket qua, khong go tay).
Dung cho: trang "Tu dien chi so", bot /giaithich <ten>, tai lieu docs\\TU_DIEN_CHI_SO.md (sinh tu day - khong sua tay file do).
Chi thu vien chuan, chi doc. Tham khao, khong phai khuyen nghi dau tu.
"""
import json
import os
import re
import sys
import unicodedata

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # goc repo (file nay nam trong lavita\<nhom>\)
GHI_CHU = ('Bằng chứng đo trên quá khứ; quá khứ không bảo đảm tương lai. Chỉ số "có bằng chứng" vẫn chỉ hơn may rủi vài điểm % và chưa chắc bù được phí. '
           'Tham khảo, không phải khuyến nghị đầu tư.')

# Xep theo thu tu doc: tu "mo hinh noi gi" -> "gia dang the nao" -> "boi canh" -> "rui ro" -> "tin duoc den dau"
NHOM = [
    ('du_bao', 'Dự báo của mô hình', 'Mô hình nói giá sẽ nằm ở đâu?',
     'Kết quả của mô hình học máy chạy mỗi giờ. Nó không đoán một con số mà đưa ra một VÙNG giá kèm mức chắc chắn.'),
    ('xu_huong', 'Xu hướng', 'Giá đang đi theo hướng nào?',
     'Mô tả hướng đi ĐANG CÓ của giá. Nhóm này cho biết hiện trạng; phép đo cho thấy nó KHÔNG đoán được nến kế tiếp.'),
    ('dong_luong', 'Động lượng', 'Đà tăng / giảm đang mạnh hay yếu?',
     'Đo tốc độ thay đổi giá gần đây. Cũng là mô tả hiện trạng, không phải dự đoán.'),
    ('dao_chieu', 'Quá mua / quá bán', 'Giá đã đi quá xa chưa?',
     'Đo mức "căng" của giá so với mức thường. Đây là nhóm DUY NHẤT có bằng chứng đoán được chiều ở khung ngắn, nhưng chỉ ở mức cực đoan mới vượt phí.'),
    ('khoi_luong', 'Khối lượng', 'Có tiền thật đứng sau biến động không?',
     'Đo lượng giao dịch đi kèm biến động giá.'),
    ('phai_sinh', 'Phái sinh & tâm lý', 'Đám đông đang đặt cược thế nào?',
     'Số liệu từ thị trường hợp đồng tương lai, quyền chọn và chỉ số tâm lý. Thường đọc NGƯỢC: đám đông nghiêng hẳn một phía là lúc dễ đảo.'),
    ('thi_truong', 'Thị trường chung', 'Bối cảnh chung đang thuận hay nghịch?',
     'Những thứ nằm ngoài biểu đồ của riêng một coin: BTC đang làm gì, tiền đang chảy về đâu.'),
    ('moc_gia', 'Mốc giá', 'Giá đang ở đâu so với đáy / đỉnh gần đây?',
     'Sự việc khách quan: giá vừa thấp nhất / cao nhất trong bao lâu.'),
    ('rui_ro', 'Rủi ro', 'Nếu sai thì mất bao nhiêu?',
     'Các con số về mức thua lỗ có thể gặp. Nên xem TRƯỚC khi xem xác suất thắng.'),
    ('tin_cay', 'Đọc độ tin cậy', 'Con số này tin được đến đâu?',
     'Các thuật ngữ thống kê xuất hiện trên mọi trang. Hiểu nhóm này thì đọc được tất cả các bảng còn lại.'),
]
NHOM_TEN = {n[0]: n[1] for n in NHOM}

XEP = {   # xep hang bang chung
    'co': ('CÓ BẰNG CHỨNG', 'Đo được là hơn may rủi một cách ổn định.'),
    'yeu': ('BẰNG CHỨNG YẾU', 'Có vẻ hơn may rủi nhưng chưa đủ chắc hoặc ít lần.'),
    'khong': ('KHÔNG HƠN MAY RỦI', 'Đã đo: không khác đoán mò, hoặc không bù được phí.'),
    'nguoc': ('HAY NGƯỢC', 'Đã đo: ở tầm 1 nến tới, giá hay đi NGƯỢC chiều chỉ số báo.'),
    'chua': ('CHƯA ĐO', 'Chưa có phép đo trong phần mềm - chỉ dùng để đọc bối cảnh.'),
    'kn': ('KHÁI NIỆM', 'Thuật ngữ / cách đọc, không phải tín hiệu.'),
}

# (ma, nhom, ten, ten_khac, do_gi, cach_tinh, cach_doc, luu_y, o_dau, bang_chung)
# bang_chung: ('cs', ma chi so trong lavita_chi_so) | ('th', ma tinh huong) | ('dd',) | ('co dinh', xep, cau)
DS = [
    # ---------- du bao ----------
    ('vung_70', 'du_bao', 'Vùng 70%', 'vùng giá, khoảng dự báo',
     'Khoảng giá mà mô hình cho rằng giá sẽ nằm trong đó ở 70% số lần, tại thời điểm hết khung dự báo.',
     'Mô hình ước lượng phân phối của giá tương lai; vùng 70% là từ mức phân vị 15% đến 85%.',
     'Vùng càng hẹp = mô hình càng chắc. Giá hiện tại gần mép dưới của vùng = phần lớn kịch bản là đi lên, và ngược lại. 70% nghĩa là cứ 10 lần thì khoảng 3 lần giá VẪN ra ngoài.',
     'Không phải cam kết. Vùng hẹp bất thường sau một quãng yên ắng thường bị phá khi có tin lớn.',
     'Trang Tổng quan, Chi tiết coin · bot /btc, /btc 4h',
     ('co dinh', 'co', 'Được chấm liên tục: xem "Độ trúng" ở trang Sức khỏe mô hình - vùng 70% đúng thì tỷ lệ trúng phải quanh 70%.')),
    ('vung_90', 'du_bao', 'Vùng 90%', 'vùng rộng',
     'Như vùng 70% nhưng rộng hơn: giá nằm trong đó ở khoảng 90% số lần.',
     'Từ mức phân vị 5% đến 95% của phân phối dự báo.',
     'Giá ra NGOÀI vùng 90% là sự kiện hiếm (khoảng 1/10): thị trường đang đi khác hẳn điều mô hình thấy hôm qua. Phần mềm có cảnh báo riêng cho việc này.',
     'Ra ngoài vùng 90% không có nghĩa sẽ quay lại; đã kiểm chứng: sau cảnh báo này giá không khác lúc thường một cách rõ ràng.',
     'Trang Tổng quan, Chi tiết coin · cảnh báo "Giá ra ngoài vùng 90%"',
     ('co dinh', 'co', 'Được chấm liên tục ở trang Sức khỏe mô hình (tỷ lệ trúng phải quanh 90%).')),
    ('trung_vi', 'du_bao', 'Giá giữa (trung vị dự báo)', 'giá dự báo, median',
     'Mức giá mà mô hình cho rằng một nửa kịch bản cao hơn, một nửa thấp hơn.',
     'Phân vị 50% của phân phối dự báo.',
     'Chỉ là điểm giữa của vùng. Chênh lệch giữa giá giữa và giá hiện tại thường rất nhỏ so với độ rộng vùng - đừng đọc nó như "giá mục tiêu".',
     'Sai lầm hay gặp nhất: coi giá giữa là dự đoán chắc chắn. Hãy nhìn cả vùng.',
     'Trang Tổng quan, Chi tiết coin',
     ('co dinh', 'khong', 'Đoán hướng tăng / giảm từ giá giữa chỉ quanh 50% (xem "Đoán hướng" ở trang Sức khỏe mô hình).')),
    ('bien_do', 'du_bao', 'Biên độ dao động', 'vùng dao động, cao nhất thấp nhất trong khung, range',
     'Trong SUỐT khung thời gian tới, giá cao nhất và thấp nhất sẽ nằm trọn trong khoảng nào, với xác suất 50 / 70 / 80 / 90%.',
     'Lấy độ dao động hiện tại của coin (trung bình mũ 72 nến 1 giờ), kéo một phần về mức dao động bình thường của 30 ngày trước (vì sau cú biến động mạnh, dao động thường lùi dần; mức kéo học riêng cho từng khung), rồi nhân với hệ số học từ quá khứ: giá thường lên / xuống tối đa bao nhiêu lần mức dao động đó trong khung. Không dùng mô hình học máy.',
     'Khác vùng 70% của mô hình: vùng 70% chỉ nói GIÁ ĐÓNG ở cuối khung, còn biên độ nói giá KHÔNG RA KHỎI khoảng trong cả khung - nên rộng hơn. Dùng để biết mức giá nào là "xa bất thường" trong khung đó.',
     'Không cho biết hướng. Mép vùng không phải mốc hỗ trợ / kháng cự. 70% nghĩa là 3/10 lần giá VẪN ra ngoài, thường khi có tin lớn.',
     'Bot /biendo btc, /biendo eth 90',
     ('co dinh', 'co', 'Hệ số học trên dữ liệu trước 2024, kiểm trên 2024–nay (49 coin): mức 70% nằm trọn 69–71% số lần ở mọi khung 1 giờ → 1 tuần; mức 90% nằm trọn 90–91%. Sau khi kéo về mức thường, vùng giá đóng 70% khung 1 tuần trúng 65–69% ở cả lúc yên ắng lẫn lúc biến động rất mạnh (trước khi kéo: 53% lúc yên, 89% lúc rất mạnh).')),
    ('vung_dong_tk', 'du_bao', 'Vùng giá đóng thống kê (50 / 70 / 80 / 90%)', 'vùng 50%, vùng 80%, vùng giá đóng',
     'Giá ĐÓNG ở cuối khung sẽ nằm trong khoảng nào với xác suất 50 / 70 / 80 / 90% - tính bằng thống kê, không dùng mô hình học máy.',
     'Độ dao động hiện tại của coin nhân với phân vị của "giá đóng thay đổi bao nhiêu lần mức dao động" trong quá khứ.',
     'Đặt cạnh vùng 70% của mô hình để so: hai cách độc lập mà cho vùng gần nhau thì đáng tin hơn. Bốn mức cho anh chọn độ chắc: 50% hẹp nhất, 90% rộng nhất.',
     'Chỉ nói về giá đóng cuối khung; giữa chừng giá có thể ra ngoài - muốn biết giữa chừng thì xem Biên độ dao động.',
     'Trang Vùng giá & mốc · bot /moc btc',
     ('co dinh', 'co', 'Học trước 2024, kiểm 2024–nay (49 coin): mức 70% trúng 68–69%, mức 90% trúng 90–91%, mức 50% trúng 48–49% ở mọi khung.')),
    ('xs_cham', 'du_bao', 'Xác suất chạm một mức giá', 'touch probability, khả năng chạm',
     'Trong khung thời gian tới, khả năng giá CHẠM tới một mức cụ thể (ví dụ một mốc kháng cự, một giá đặt lệnh chờ) là bao nhiêu %.',
     'Đo khoảng cách từ giá hiện tại tới mức đó bằng số lần mức dao động của khung, rồi tra thống kê quá khứ: bao nhiêu % số lần giá đi được xa tới vậy.',
     'Dùng để biết một lệnh chờ có thực tế không: mức có xác suất chạm 5% trong 1 ngày gần như sẽ không khớp trong hôm đó.',
     'Chạm không có nghĩa là dừng ở đó hay quay đầu. Không cho biết hướng: xác suất chạm phía trên và phía dưới ở cùng khoảng cách gần bằng nhau.',
     'Trang Vùng giá & mốc · bot /moc btc',
     ('co dinh', 'co', 'Kiểm trên 2024–nay: dự báo và thực tế lệch nhau không quá 1–2 điểm % ở các khung 1 giờ → 1 ngày (ví dụ mức cách 1 lần dao động trong 1 ngày: dự báo 29%, thực tế 29–30%); khung 1 tuần phía trên dự báo hơi cao hơn thực tế 2–3 điểm.')),
    ('do_trung', 'du_bao', 'Độ trúng', 'coverage, tỷ lệ trúng',
     'Trong các dự báo đã đến hạn, bao nhiêu % có giá thật nằm trong vùng đã đưa ra.',
     'Mỗi dự báo đến hạn được chấm bằng giá đóng cửa thật.',
     'Vùng 70% mà độ trúng 70% = mô hình tự đánh giá đúng. Thấp hơn nhiều (ví dụ 55%) = mô hình đang QUÁ TỰ TIN, vùng nó đưa ra hẹp hơn thực tế. Cao hơn nhiều = vùng rộng thừa.',
     'Cần vài chục dự báo đã chấm mới có ý nghĩa.',
     'Trang Sức khỏe mô hình · bot /suckhoe',
     ('co dinh', 'kn', 'Đây là thước đo chất lượng của chính mô hình.')),
    ('kiem_dinh_lui', 'du_bao', 'Kiểm định lùi (XANH / VÀNG / ĐỎ)', 'backtest',
     'Giả lập mô hình chạy mỗi ngày trong khoảng 1 năm qua, mỗi lần chỉ dùng dữ liệu có trước thời điểm đó, rồi chấm bằng giá thật.',
     'Huấn luyện lại mỗi 30 ngày; so độ trúng của vùng 70% / 90% với mức danh nghĩa.',
     'XANH = vùng dự báo đáng tin cho coin × khung đó. VÀNG = lệch nhẹ. ĐỎ = đừng dựa vào vùng dự báo của ô đó.',
     'Coin mới niêm yết không đủ lịch sử để kiểm định.',
     'Trang Sức khỏe mô hình',
     ('co dinh', 'kn', 'Đây là phép kiểm tra, không phải tín hiệu.')),

    # ---------- xu huong ----------
    ('gia_ma50', 'xu_huong', 'Giá so với MA50', 'đường trung bình 50, SMA50',
     'Giá đang nằm trên hay dưới mức trung bình của 50 nến gần nhất.',
     'MA50 = trung bình cộng giá đóng của 50 nến. So giá đóng nến mới nhất với MA50.',
     'Trên MA50 = xu hướng của khung đó đang lên; dưới = đang xuống. Khung càng lớn thì ý nghĩa càng dài hạn (MA50 nến ngày ≈ 50 ngày).',
     'Là chỉ số ĐI SAU: giá đổi chiều một quãng dài rồi nó mới đổi. Không dùng để đoán nến kế tiếp.',
     'Trang Xu hướng, Chỉ số & xác suất đúng · bot /xuhuong, /chiso', ('cs', 'gia_ma50')),
    ('ma20_ma50', 'xu_huong', 'MA20 so với MA50', 'giao cắt đường trung bình, golden cross',
     'Xu hướng ngắn (20 nến) đang mạnh hơn hay yếu hơn xu hướng trung (50 nến).',
     'So trung bình 20 nến với trung bình 50 nến.',
     'MA20 trên MA50 = đà lên đang được duy trì. Lúc MA20 cắt lên / cắt xuống MA50 thường được gọi là tín hiệu, nhưng nó đến muộn.',
     'Trong thị trường đi ngang hai đường cắt nhau liên tục và cho tín hiệu sai.',
     'Trang Chỉ số & xác suất đúng · bot /chiso', ('cs', 'ma20_ma50')),
    ('macd', 'xu_huong', 'MACD (12, 26, 9)', 'moving average convergence divergence',
     'Khoảng cách giữa xu hướng nhanh và xu hướng chậm đang nới rộng hay thu hẹp.',
     'MACD = EMA12 − EMA26. Đường tín hiệu = EMA9 của MACD. So MACD với đường tín hiệu.',
     'MACD trên đường tín hiệu = đà tăng đang mạnh lên; dưới = đà đang yếu đi.',
     'Cũng là chỉ số đi sau, xây từ các đường trung bình.',
     'Trang Chỉ số & xác suất đúng · bot /chiso', ('cs', 'macd')),
    ('pha_20', 'xu_huong', 'Phá đỉnh / đáy 20 nến', 'breakout, kênh Donchian',
     'Giá vừa đóng cao hơn mọi đỉnh (hoặc thấp hơn mọi đáy) của 20 nến trước.',
     'So giá đóng nến mới nhất với giá cao nhất / thấp nhất của 20 nến liền trước.',
     'Thường được đọc là "bứt phá, sẽ đi tiếp". Phép đo cho thấy điều NGƯỢC LẠI ở tầm 1 nến: sau khi phá đỉnh, nến kế tiếp hay lùi lại.',
     'Đây là chỉ số bị hiểu sai nhiều nhất trong phần mềm - đừng mua đuổi theo nó ở khung ngắn.',
     'Trang Chỉ số & xác suất đúng · bot /chiso', ('cs', 'pha_20')),
    ('cau_truc', 'xu_huong', 'Cấu trúc đỉnh – đáy', 'higher high / higher low',
     'Các đỉnh và đáy gần nhất đang cao dần hay thấp dần.',
     'Tìm 2 đỉnh và 2 đáy gần nhất đã xác nhận. Đỉnh cao dần + đáy cao dần = tăng; thấp dần = giảm. Đóng nến dưới đáy gần nhất = gãy cấu trúc tăng ngay.',
     'Là định nghĩa cổ điển của xu hướng. "Gãy mốc" trên trang Xu hướng và trong cảnh báo chính là lúc cấu trúc này bị phá.',
     'Cần chờ đỉnh / đáy được xác nhận nên phản ứng chậm vài nến.',
     'Trang Xu hướng · cảnh báo "Gãy mốc xu hướng"', ('cs', 'cau_truc')),
    ('adx', 'xu_huong', 'ADX + DI (14)', 'average directional index',
     'Xu hướng hiện tại MẠNH hay yếu (ADX), và phe nào đang thắng (+DI / −DI).',
     'ADX tính từ biên độ dịch chuyển của đỉnh / đáy qua 14 nến. Báo khi ADX > 25 và một phe DI trội hơn.',
     'ADX dưới 20 = đi ngang, không có xu hướng. Trên 25 = có xu hướng rõ. ADX KHÔNG cho biết hướng - phải nhìn DI.',
     'ĐÃ CHỐT 22/11/2026: ADX báo TĂNG nghĩa là giá đã và đang đi lên mạnh trong 14 nến vừa qua - mô tả quá khứ gần, không phải dự báo. '
     'Đo trên 46 coin: sau khi báo TĂNG giá chỉ tăng 46–49% số lần, bằng lúc thường. ADX cao nhất thường xuất hiện ở cuối một đợt chạy.',
     'Trang ADX · trang Chỉ số & xác suất đúng · bot /chiso', ('cs', 'adx')),
    ('trang_thai', 'xu_huong', 'Trạng thái xu hướng 3 tiêu chí (TĂNG / ĐI NGANG / GIẢM)', 'state, trạng thái',
     'Kết luận gộp về xu hướng của một khung, là thứ hiện trên trang Xu hướng.',
     'Chấm 3 tiêu chí, mỗi cái −1 / 0 / +1: cấu trúc đỉnh–đáy, vị trí so với MA50, động lượng. Cộng lại ra TĂNG / ĐI NGANG / GIẢM.',
     'Dùng để biết "khung này đang ở chế độ nào" và nhiều khung có đồng thuận không.',
     'Mô tả hiện trạng. Phép đo: ở tầm 1 nến tới, trạng thái TĂNG không làm nến sau dễ tăng hơn.',
     'Trang Xu hướng · bot /xuhuong, /btc', ('cs', 'trang_thai')),

    # ---------- dong luong ----------
    ('dong_luong', 'dong_luong', 'Lợi nhuận 25 nến', 'momentum, ROC',
     'Giá đã thay đổi bao nhiêu % trong 25 nến qua, có vượt mức nhiễu thường gặp không.',
     'So thay đổi giá 25 nến với độ dao động thường của chính coin đó.',
     'Vượt vùng nhiễu theo chiều lên = đà tăng thật; trong vùng nhiễu = không có gì đáng nói.',
     'Đà mạnh ở khung ngắn hay bị đảo ngay sau đó.',
     'Trang Xu hướng, Chỉ số & xác suất đúng', ('cs', 'dong_luong')),
    ('rsi_50', 'dong_luong', 'RSI trên / dưới 50', 'relative strength index',
     'Trong 14 nến qua, phe mua hay phe bán đang trội.',
     'RSI(14) = 100 − 100 / (1 + trung bình mức tăng / trung bình mức giảm), làm trơn kiểu Wilder. Báo tăng khi > 55, báo giảm khi < 45.',
     'RSI quanh 50 = cân bằng. Trên 55 = phe mua trội. Đây là cách đọc RSI theo ĐÀ (khác với cách đọc quá mua / quá bán ở nhóm dưới).',
     'Cùng một chỉ số RSI nhưng hai cách đọc cho hai kết luận ngược nhau; phép đo ủng hộ cách đọc quá mua / quá bán.',
     'Trang Chỉ số & xác suất đúng · bot /chiso', ('cs', 'rsi_50')),
    ('stoch', 'dong_luong', 'Stochastic (14, 3)', '%K %D',
     'Giá đóng đang nằm gần đỉnh hay gần đáy của biên độ 14 nến qua, và đang đi lên hay đi xuống trong biên độ đó.',
     '%K = vị trí giá đóng trong khoảng thấp nhất–cao nhất 14 nến (làm trơn 3). %D = trung bình 3 của %K. So %K với %D.',
     '%K cắt lên %D = đà ngắn hạn quay lên.',
     'Rất nhạy, đổi chiều liên tục; ít giá trị khi đứng một mình.',
     'Trang Chỉ số & xác suất đúng · bot /chiso', ('cs', 'stoch')),

    # ---------- dao chieu ----------
    ('rsi_qua', 'dao_chieu', 'RSI quá bán / quá mua (30 / 70)', 'oversold, overbought',
     'Giá vừa giảm (hoặc tăng) liên tục đến mức hiếm gặp.',
     'RSI(14) dưới 30 = quá bán, trên 70 = quá mua.',
     'Quá bán → nến kế tiếp hay bật lên; quá mua → hay lùi lại. Đúng khoảng 53–54% ở khung 1 giờ.',
     'Đúng chiều nhưng mỗi lần chỉ được vài phần vạn - KHÔNG bù được phí 0,2%. Mức 30 / 70 đã mất tác dụng sau phí từ 2024; chỉ mức 20 / 80 mới còn.',
     'Trang Chỉ số & xác suất đúng · bot /chiso', ('cs', 'rsi_qua')),
    ('rsi_20', 'dao_chieu', 'RSI cực đoan: dưới 20', 'quá bán sâu',
     'Bán tháo hiếm gặp trên nến 1 giờ (mỗi coin khoảng 1 lần mỗi tháng).',
     'RSI(14) của nến 1 giờ vừa đóng dưới 20, và 24 nến trước đó chưa xảy ra.',
     'Tình huống duy nhất qua được kiểm chứng 2024–nay khi giữ 24 giờ. Phần mềm tự ghi sổ và tự chấm mỗi lần nó xảy ra.',
     'Tính trên nhiều coin gộp lại. Riêng BTC thì RSI dưới 20 một mình KHÔNG khác lúc thường - cần thêm điều kiện (đã rơi từ 7% trong 24 giờ, RSI 4 giờ cũng dưới 30). Chưa tính trượt giá, mà lúc bán tháo trượt giá lớn nhất.',
     'Bot /tinhhuong, /theodoi · cảnh báo "RSI cực đoan trên nến 1 giờ"', ('th', 'rsi_20')),
    ('rsi_80', 'dao_chieu', 'RSI cực đoan: trên 80', 'quá mua mạnh',
     'Tăng dồn dập hiếm gặp trên nến 1 giờ.',
     'RSI(14) của nến 1 giờ vừa đóng trên 80, và 24 nến trước đó chưa xảy ra.',
     'Trái với trực giác: sau đó giá hay TĂNG TIẾP trong 24 giờ chứ không quay đầu. Chỉ đạt kiểm chứng khi đặt sẵn giá bán +3%.',
     'Tỷ lệ đúng chiều chỉ khoảng một nửa; lời trung bình đến từ một số ít lần tăng rất mạnh.',
     'Bot /tinhhuong, /theodoi · cảnh báo "RSI cực đoan trên nến 1 giờ"', ('th', 'rsi_80')),
    ('bollinger', 'dao_chieu', 'Dải Bollinger (20, 2)', 'Bollinger bands',
     'Giá đã ra ngoài khoảng dao động thường của 20 nến qua chưa.',
     'Dải giữa = MA20. Dải trên / dưới = MA20 ± 2 lần độ lệch chuẩn của 20 nến. Báo khi giá ĐÓNG ngoài dải.',
     'Đóng dưới dải dưới → nến kế tiếp hay bật lên (đúng khoảng 54% ở khung 1 giờ).',
     'Trong xu hướng mạnh giá có thể "bám dải" rất lâu. Sau phí: không có lời.',
     'Trang Chỉ số & xác suất đúng · bot /chiso', ('cs', 'bollinger')),
    ('xa_ma', 'dao_chieu', 'Giá xa MA bất thường', 'overextension, độ lệch khỏi trung bình',
     'Giá đang cách MA50 xa hơn hẳn mức thường gặp.',
     'So khoảng cách giá – MA50 với phân phối khoảng cách đó trong quá khứ của chính coin.',
     'Xa bất thường về phía dưới → dễ hồi về trung bình; xa về phía trên → dễ lùi.',
     'Kém ổn định hơn RSI và Bollinger (với BTC có năm không có tác dụng).',
     'Trang Xu hướng, Chỉ số & xác suất đúng', ('cs', 'xa_ma')),
    ('phan_ky', 'dao_chieu', 'Phân kỳ RSI', 'divergence',
     'Giá tạo đáy thấp hơn nhưng RSI tạo đáy cao hơn (hoặc ngược lại ở đỉnh) - đà bán / mua đang yếu dần.',
     'So 2 đáy (đỉnh) gần nhất của giá với RSI tại 2 thời điểm đó.',
     'Sách kỹ thuật coi đây là tín hiệu đảo chiều mạnh.',
     'Phép đo trên 48 coin: KHÔNG coin nào đạt, ở mọi khung. Không nên dựa vào.',
     'Trang Chỉ số & xác suất đúng · bot /chiso', ('cs', 'phan_ky')),

    # ---------- khoi luong ----------
    ('obv', 'khoi_luong', 'OBV so với trung bình 20', 'on-balance volume',
     'Khối lượng đang dồn vào các nến tăng hay các nến giảm.',
     'OBV cộng khối lượng của nến tăng, trừ khối lượng của nến giảm, rồi so với trung bình 20 nến của chính nó.',
     'OBV trên trung bình = tiền đang vào theo chiều lên.',
     'Phép đo: hay ngược ở tầm 1 nến.',
     'Trang Chỉ số & xác suất đúng · bot /chiso', ('cs', 'obv')),
    ('kl_lon', 'khoi_luong', 'Nến khối lượng lớn', 'volume spike, bán tháo',
     'Nến vừa đóng có khối lượng gấp nhiều lần thường.',
     'Khối lượng nến > 2 lần trung bình 20 nến trước (trong phép đo tình huống dùng ngưỡng 3 lần).',
     'Thường được đọc là "có lực thật". Phép đo: không có lợi thế sau phí, kể cả khi đi kèm RSI quá bán của BTC.',
     '"Khối lượng bán tháo là đáy" không được dữ liệu ủng hộ.',
     'Trang Chỉ số & xác suất đúng · bot /chiso, /tinhhuong', ('cs', 'kl_lon')),
    ('mua_chu_dong', 'khoi_luong', 'Tỷ lệ mua chủ động', 'taker buy ratio',
     'Trong khối lượng giao dịch, phần do người MUA chủ động khớp vào lệnh chờ bán chiếm bao nhiêu.',
     'Khối lượng mua chủ động / tổng khối lượng trong 20 nến, so với mức thường của 200 nến.',
     'Cao bất thường = phe mua đang sốt ruột.',
     'Chỉ có với coin có đủ dữ liệu này.',
     'Trang Chỉ số & xác suất đúng · bot /chiso', ('cs', 'mua_chu_dong')),

    # ---------- phai sinh & tam ly ----------
    ('funding', 'phai_sinh', 'Funding', 'funding rate, phí qua đêm hợp đồng vĩnh cửu',
     'Người giữ vị thế mua (long) đang phải trả hay được nhận phí - tức đám đông đang nghiêng về phía nào.',
     'Phí trao đổi định kỳ (thường 8 giờ) giữa bên long và bên short trên sàn hợp đồng tương lai. Dương = long trả short.',
     'Funding dương cao = quá nhiều người đặt cược tăng (dễ bị rũ). Funding ÂM = đám đông nghiêng bán; phần mềm đọc NGƯỢC đám đông.',
     'Phép đo trên BTC: khi BTC quá bán mà funding âm thì hay bật lại hơn, nhưng mới vài chục lần.',
     'Trang Bối cảnh, Chỉ số & xác suất đúng · bot /boicanh', ('cs', 'funding')),
    ('oi', 'phai_sinh', 'Open interest (OI)', 'hợp đồng mở',
     'Tổng số hợp đồng tương lai đang mở - tức lượng đòn bẩy đang nằm trong thị trường.',
     'Lấy từ sàn; so thay đổi 24 giờ và 7 ngày.',
     'OI tăng nhanh cùng giá = tiền đòn bẩy đang đổ vào, biến động sắp tới dễ mạnh (cả hai chiều). OI giảm mạnh = vừa có đợt thanh lý.',
     'Không cho biết hướng.',
     'Trang Bối cảnh · bot /boicanh', ('co dinh', 'chua', 'Chưa có phép đo trong phần mềm.')),
    ('ls', 'phai_sinh', 'Tỷ lệ long / short', 'long-short ratio',
     'Số tài khoản đang đặt cược tăng so với số đặt cược giảm.',
     'Lấy từ sàn; so với 30 ngày gần đây.',
     'Rất lệch về long = đám đông lạc quan quá mức; thường đọc ngược.',
     'Đếm theo số tài khoản, không theo số tiền.',
     'Trang Bối cảnh · bot /boicanh', ('co dinh', 'chua', 'Chưa có phép đo trong phần mềm.')),
    ('fng', 'phai_sinh', 'Sợ hãi – Tham lam', 'fear & greed index',
     'Tâm lý chung của thị trường coin trên thang 0 (sợ hãi tột độ) đến 100 (tham lam tột độ).',
     'Chỉ số tổng hợp của bên ngoài (biến động, khối lượng, mạng xã hội, độ thống trị BTC…).',
     'Dưới 25 = sợ hãi tột độ; trên 75 = tham lam tột độ. Dùng để biết đám đông đang ở trạng thái nào.',
     'Có thể nằm ở vùng cực đoan nhiều tuần.',
     'Trang Bối cảnh · bot /boicanh', ('co dinh', 'chua', 'Chưa có phép đo trong phần mềm.')),
    ('dvol', 'phai_sinh', 'Biến động kỳ vọng BTC (DVOL)', 'implied volatility, IV',
     'Thị trường quyền chọn đang định giá BTC sẽ dao động bao nhiêu % một năm.',
     'Chỉ số DVOL của sàn Deribit.',
     'Cao = thị trường chờ biến động lớn (không nói hướng). Thấp kéo dài = yên ắng, thường kết thúc bằng một cú chạy mạnh.',
     'Chỉ có cho BTC.',
     'Trang Bối cảnh · bot /boicanh', ('co dinh', 'chua', 'Chưa có phép đo riêng; mô hình dự báo có dùng số này.')),

    # ---------- thi truong chung ----------
    ('dom', 'thi_truong', 'Độ thống trị BTC', 'BTC dominance',
     'BTC chiếm bao nhiêu % tổng vốn hóa thị trường coin.',
     'Số liệu bên ngoài, cập nhật tối đa 6 giờ một lần.',
     'Tăng = tiền đang rút khỏi các coin nhỏ về BTC (thận trọng). Giảm = tiền đang lan sang coin nhỏ.',
     'Thay đổi chậm.',
     'Trang Bối cảnh · bot /boicanh', ('co dinh', 'chua', 'Chưa có phép đo trong phần mềm.')),
    ('etf', 'thi_truong', 'Dòng tiền quỹ ETF Bitcoin (Mỹ)', 'ETF flow',
     'Các quỹ ETF Bitcoin ở Mỹ đang mua ròng hay bán ròng.',
     'Tổng dòng tiền 7 ngày và 30 ngày, triệu USD.',
     'Mua ròng đều = có lực cầu từ tổ chức.',
     'Số liệu trễ 1 ngày làm việc, không có cuối tuần.',
     'Trang Bối cảnh · bot /boicanh', ('co dinh', 'chua', 'Chưa có phép đo trong phần mềm.')),
    ('hon_btc', 'thi_truong', 'Mạnh / yếu so với BTC', 'relative strength, sức mạnh tương đối',
     'Coin tăng nhiều hơn hay ít hơn BTC trong cùng kỳ.',
     'Lợi suất của coin trừ lợi suất của BTC (7 ngày, 30 ngày).',
     'Cho biết coin nào đang được tiền chọn.',
     'Phép đo: lúc BTC quá bán sâu, coin vừa MẠNH hơn BTC lại hồi KÉM hơn coin vừa bị bán mạnh (trái với suy nghĩ thông thường). "Mạnh hơn" không có nghĩa sẽ tiếp tục mạnh.',
     'Trang Bối cảnh, Tổng quan (BTC hồi – chọn coin) · bot /boicanh',
     ('co dinh', 'nguoc', 'Khi BTC có RSI 1 giờ dưới 20 (109 lần): nhóm coin mạnh hơn BTC +0,87% sau 24 giờ, nhóm yếu hơn +1,88%; nhóm mạnh chỉ thắng nhóm yếu 33% số lần.')),
    ('btc_2pt', 'thi_truong', 'BTC biến động từ 2% trong 1 giờ', 'cú sốc BTC',
     'BTC vừa tăng hoặc rơi mạnh trong 1 giờ.',
     'Thay đổi giá 1 giờ của BTC ≥ +2% hoặc ≤ −2%.',
     'Sau cả hai trường hợp, các coin có xu hướng tăng nhẹ trong 24 giờ tới.',
     'Mỗi năm chỉ vài chục đợt nên chưa chắc.',
     'Bot /tinhhuong', ('th', 'btc_tang_2')),

    # ---------- moc gia ----------
    ('day_dinh', 'moc_gia', 'BTC chạm đáy / đỉnh các khung', 'thấp nhất, cao nhất, đáy 30 ngày, đỉnh 1 năm',
     'Giá BTC vừa thấp hơn (cao hơn) mọi mức của 24 giờ, 7 ngày, 30 ngày, 90 ngày hoặc 1 năm trước đó.',
     'So giá thấp nhất / cao nhất của nến 1 giờ vừa đóng với giá thấp nhất / cao nhất của cả khung trước đó. Chỉ tính khung lớn nhất bị chạm.',
     'Là sự việc khách quan, KHÔNG phải dự đoán đáy. Thủng đáy 30 ngày: một tuần sau giá thường thấp hơn nữa. Vượt đỉnh 1 năm: một tháng sau giá thường cao hơn.',
     '"Chạm đáy thì mua" không được dữ liệu ủng hộ. Giá thấp nhất tính đến giờ chưa chắc là đáy thật.',
     'Bot /daydinh · cảnh báo "BTC chạm đáy / đỉnh các khung"', ('dd',)),

    ('ho_tro_khang_cu', 'moc_gia', 'Mốc hỗ trợ / kháng cự', 'support, resistance, đáy đỉnh xoay, MA50 MA200',
     'Các mức giá mà thị trường hay nhìn vào: đáy / đỉnh của 24 giờ, 7 ngày, 30 ngày, 90 ngày; MA50, MA200 nến 1 giờ, MA 50 ngày; vùng đỉnh / đáy xoay của 30 ngày qua.',
     'Đáy / đỉnh: giá thấp / cao nhất của khung. Đỉnh (đáy) xoay: nến cao (thấp) nhất trong 12 nến mỗi bên, gom các điểm cách nhau dưới 0,4%, từ 2 lần chạm mới tính. Mốc dưới giá gọi là hỗ trợ, trên giá gọi là kháng cự.',
     'Dùng làm điểm tham chiếu: mốc cách bao xa, xác suất chạm trong khung là bao nhiêu, có nằm trong biên độ dao động 70% không.',
     'Phép đo cho thấy đáy / đỉnh các khung KHÔNG cản giá: giá chạm chúng nhiều đúng bằng một mức giá bất kỳ ở cùng khoảng cách. Chỉ MA 50 ngày có cản nhẹ. Đừng coi mốc là "tường".',
     'Trang Vùng giá & mốc · bot /moc btc, /moc eth 4h',
     ('co dinh', 'khong', 'Kiểm 2024–nay, khung 1 ngày, 49 coin - tỷ lệ chạm thật so với một mức giá bất kỳ cùng khoảng cách: đáy / đỉnh 7 ngày 0,99; đáy / đỉnh 30 ngày 0,97 / 1,01; đáy / đỉnh 90 ngày 0,98 / 1,02; MA 50 ngày 0,90–0,95 (có cản nhẹ).')),

    # ---------- rui ro ----------
    ('rui_ro_1_ngay', 'rui_ro', 'Rủi ro 1 ngày (mức 90%)', 'value at risk, VaR',
     'Trong 1 ngày tới, danh mục có thể mất tối đa bao nhiêu ở 9/10 trường hợp.',
     'Lấy từ mép dưới vùng dự báo 1 ngày của từng coin, nhân với giá trị đang giữ, có tính tương quan giữa các coin.',
     'Ví dụ "−6%" nghĩa là 9/10 ngày sẽ không lỗ quá 6%; 1/10 ngày CÓ THỂ lỗ hơn thế.',
     'Không phải mức lỗ tối đa. Cần nhập danh mục ở trang Ra quyết định.',
     'Trang Ra quyết định, Công cụ rủi ro · bot /danhmuc · cảnh báo "Rủi ro danh mục vượt ngưỡng"',
     ('co dinh', 'kn', 'Dựa trên vùng dự báo 90% (được chấm ở trang Sức khỏe mô hình).')),
    ('xau_nhat', 'rui_ro', '5% lần xấu nhất / 1% lần xấu nhất', 'tail risk, phân vị',
     'Trong những lần tình huống xảy ra, 5% (hoặc 1%) lần tệ nhất đã lỗ bao nhiêu.',
     'Xếp mọi kết quả từ xấu đến tốt, lấy mức ở vị trí 5% (1%).',
     'Cho biết một lần sai có thể đau đến đâu. Ví dụ mua khi RSI dưới 20: trung bình +0,8% nhưng 1% lần xấu nhất lỗ khoảng 15%.',
     'Quan trọng hơn tỷ lệ thắng khi quyết định bỏ bao nhiêu tiền.',
     'Bot /tinhhuong', ('co dinh', 'kn', 'Số đo có trong bảng tra /tinhhuong.')),
    ('phi', 'rui_ro', 'Phí và trượt giá', 'fee, slippage',
     'Chi phí của mỗi lần mua rồi bán.',
     'Phần mềm giả định 0,1% mỗi chiều = 0,2% một vòng. Trượt giá (khớp không đúng giá mong muốn) CHƯA được tính.',
     'Mọi tín hiệu chỉ được vài phần vạn mỗi lần đều thua phí. Đây là lý do không tình huống nào giữ dưới 4 giờ có lời.',
     'Lúc thị trường hoảng loạn trượt giá có thể lớn hơn cả phí.',
     'Mọi bảng có ghi "sau phí"', ('co dinh', 'kn', 'Mọi phép đo tình huống đều trừ 0,2%.')),

    # ---------- doc do tin cay ----------
    ('xac_suat_dung', 'tin_cay', 'Xác suất đúng (đúng chiều)', 'tỷ lệ đúng, hit rate',
     'Trong các lần chỉ số báo, bao nhiêu % lần giá sau đó đi đúng chiều nó báo.',
     'Báo tăng mà sau N nến giá đóng cao hơn = đúng; báo giảm mà giá thấp hơn = đúng.',
     'Phải so với "lúc thường / đoán mò" ngay bên cạnh. 54% so với 50% là có ý nghĩa nếu lặp lại hàng nghìn lần; 54% trên 50 lần thì chưa nói được gì.',
     'Đúng chiều nhiều KHÔNG có nghĩa là có lãi: còn phụ thuộc đúng được bao nhiêu và sai mất bao nhiêu.',
     'Trang Chỉ số & xác suất đúng · bot /chiso', ('co dinh', 'kn', '')),
    ('luc_thuong', 'tin_cay', 'Lúc thường / đoán mò', 'baseline, mức nền',
     'Kết quả nếu vào lệnh bất kỳ lúc nào, không cần tín hiệu gì.',
     'Tính trên mọi nến của cùng coin, cùng giai đoạn, cùng thời gian giữ.',
     'Mọi con số phải được so với cột này. Trong thị trường tăng, mua bừa cũng thắng nhiều - nên chỉ phần HƠN lúc thường mới là công của tín hiệu.',
     'Bảng nào không có cột này thì đừng tin.',
     'Mọi bảng thống kê', ('co dinh', 'kn', '')),
    ('co_loi_tb', 'tin_cay', 'Tỷ lệ có lời và lời trung bình mỗi lần', 'win rate, kỳ vọng',
     'Hai con số khác nhau: bao nhiêu % lần kết thúc có lời, và tính bình quân mỗi lần được / mất bao nhiêu.',
     'Lời trung bình = tổng lời lỗ của mọi lần chia cho số lần, đã trừ phí.',
     'Luôn nhìn LỜI TRUNG BÌNH trước. Mua bừa rồi đặt chốt lời +1%: 72% lần có lời nhưng trung bình −0,25% mỗi lần, vì 28% lần còn lại lỗ khoảng −3%.',
     'Cái bẫy phổ biến nhất: chọn cách có tỷ lệ thắng cao.',
     'Bot /tinhhuong', ('co dinh', 'kn', '')),
    ('khoang_95', 'tin_cay', 'Khoảng 95% và số lần', 'khoảng tin cậy, cỡ mẫu',
     'Với số lần đã quan sát, tỷ lệ thật có thể nằm trong khoảng nào.',
     'Khoảng Wilson cho tỷ lệ.',
     '"Đúng 67,7% (khoảng 95%: 50–81%)" trên 31 lần nghĩa là tỷ lệ thật có thể chỉ là 50%. Khoảng càng rộng = càng ít lần = càng chưa chắc.',
     'Dưới 30 lần: coi như chưa biết. Dưới 100 lần: chỉ là gợi ý.',
     'Bot /theodoi, /daydinh · trang Chỉ số & xác suất đúng', ('co dinh', 'kn', '')),
    ('nhan', 'tin_cay', 'Nhãn CÓ GIÁ TRỊ / NGƯỢC / ĐẠT / YẾU / MẤT TÁC DỤNG', 'nhãn đánh giá',
     'Kết luận ngắn mà phần mềm gắn cho từng chỉ số hoặc tình huống.',
     'CÓ GIÁ TRỊ: ≥ 100 lần, hơn đoán mò có ý nghĩa sau khi hiệu chỉnh vì thử nhiều, và cả hai nửa lịch sử đều hơn. NGƯỢC: như trên nhưng ngược chiều. '
     'ĐẠT (tình huống): ở phần kiểm có lời sau phí, hơn lúc thường rõ theo tháng, ≥ 60% coin có lời. YẾU: có lời nhưng chưa chắc khác lúc thường. '
     'MẤT TÁC DỤNG: có lời ở phần học, không còn ở phần kiểm.',
     'CÓ GIÁ TRỊ nói về ĐOÁN ĐÚNG CHIỀU; ĐẠT nói về CÓ LỜI SAU PHÍ. Một chỉ số có thể CÓ GIÁ TRỊ mà tình huống tương ứng vẫn không ĐẠT.',
     'Nhãn có thể đổi ở lần đo sau.',
     'Trang Chỉ số & xác suất đúng · bot /chiso, /tinhhuong', ('co dinh', 'kn', '')),
    ('hoc_kiem', 'tin_cay', 'Phần học và phần kiểm', 'in-sample, out-of-sample, ngoài mẫu',
     'Cách chống tự lừa mình: chọn quy tắc trên một nửa dữ liệu, kiểm trên nửa còn lại.',
     'Phép đo tình huống chọn chiều và thời gian giữ trên dữ liệu trước 2024, rồi chỉ báo kết quả của 2024–nay.',
     'Chỉ kết quả ở PHẦN KIỂM mới đáng tin. Thử đủ nhiều cách thì thế nào cũng có cách trông đẹp trên dữ liệu đã thấy.',
     'Vài phép đo (tiêu chí BTC quá bán, mua dần) chưa tách học / kiểm - đã ghi rõ ở từng chỗ.',
     'Bot /tinhhuong · docs\\D7_TINH_HUONG.md', ('co dinh', 'kn', '')),
    ('theo_doi', 'tin_cay', 'Sổ theo dõi (kết quả thật về sau)', 'forward test, paper trading',
     'Tín hiệu được ghi lại TRƯỚC khi biết kết quả, rồi tự chấm khi đến hạn.',
     'Mỗi giờ phần mềm ghi tín hiệu mới và chấm tín hiệu đến hạn bằng giá thật.',
     'Đây là bằng chứng mạnh nhất, vì không thể chỉnh sửa sau. So số ở đây với số quá khứ để biết quy luật còn đúng không.',
     'Cần vài tháng mới đủ lần.',
     'Bot /theodoi · trang Chỉ số & xác suất đúng', ('co dinh', 'kn', '')),
]
COT = ('ma', 'nhom', 'ten', 'ten_khac', 'do_gi', 'cach_tinh', 'cach_doc', 'luu_y', 'o_dau', 'bc')
MUC = [dict(zip(COT, x)) for x in DS]
THEO_MA = {m['ma']: m for m in MUC}


# ====================== BANG CHUNG (doc tu file ket qua) ======================
def _json(p):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _pt(v, so=1, dau=False):
    return '–' if v is None else (('%+.*f' if dau else '%.*f') % (so, v * 100)).replace('.', ',').replace('-', '−') + '%'


def _bc_cs(ma, th):
    """Chi so trong lavita_chi_so: dem coin CO GIA TRI / NGUOC o khung 1h, 4h, 1d (doan nen ke tiep)."""
    if not th:
        return 'chua', 'Chưa có số đo (chạy "Đo lại" ở trang Chỉ số & xác suất đúng).'
    cau, tot, xau = [], 0.0, 0.0
    for k, ten in (('1h', '1 giờ'), ('4h', '4 giờ'), ('1d', '1 ngày')):
        x = ((th.get('bang') or {}).get(k) or {}).get('N1', {}).get(ma)
        if not x or not x.get('so_coin'):
            continue
        n = x['so_coin']
        if k != '1d':
            tot, xau = max(tot, x['co_gia_tri'] / n), max(xau, x['nguoc'] / n)
        cau.append('khung %s đúng %s, %d/%d coin CÓ GIÁ TRỊ, %d/%d coin NGƯỢC' % (ten, _pt(x.get('dung')), x['co_gia_tri'], n, x['nguoc'], n))
    if not cau:
        return 'chua', 'Chưa đủ dữ liệu để đo chỉ số này.'
    xep = 'co' if tot >= 0.5 else 'nguoc' if xau >= 0.5 else 'yeu' if tot >= 0.25 else 'khong'
    return xep, 'Đoán chiều nến kế tiếp, so với đoán mò: ' + '; '.join(cau) + '.'


def _bc_th(ma, tk):
    d = next((x for x in ((tk or {}).get('khung', {}).get('1h', {}).get('tinh_huong') or []) if x['ma'] == ma), None)
    c = next((x for x in ((tk or {}).get('chot_loi') or {}).get('tinh_huong', []) if x['ma'] == ma), None)
    if not d or 'loi_kiem' not in d:
        return 'chua', 'Chưa có thống kê tình huống.'
    xep = {'dat': 'co', 'yeu': 'yeu'}.get(d['nhan'], 'khong')
    cau = 'Nến 1 giờ, kiểm trên %d–nay, đã trừ phí: giữ %d giờ - %d lần, đúng chiều %s (lúc thường %s), trung bình %s mỗi lần, %d/%d coin có lời.' % (
        tk['nam_kiem'], d['tam'], d['n'], _pt(d['dung']), _pt(d['dung_nen']), _pt(d['loi_kiem'], 2, True), d['coin_co_loi'], d['so_coin'])
    if c and c.get('nhan') in ('dat', 'yeu') and 'loi_kiem' in c:
        cau += ' Đặt sẵn giá bán +%d%% trong 24 giờ: có lời %s (lúc thường %s), trung bình %s.' % (
            round(c['tam'][0] * 100), _pt(c['dung']), _pt(c['dung_nen']), _pt(c['loi_kiem'], 2, True))
        if c['nhan'] == 'dat' and xep != 'co':
            xep = 'co'
    return xep, cau


def _bc_dd(dd):
    if not dd:
        return 'chua', 'Chưa có thống kê đáy / đỉnh.'
    def lay(phia, muc):
        return next((x for x in dd.get(phia, []) if x['muc'] == muc and x.get('n')), None)
    cau = []
    for phia, muc, ten in (('day', 2, 'thủng đáy 30 ngày'), ('dinh', 2, 'vượt đỉnh 30 ngày'), ('dinh', 4, 'vượt đỉnh 1 năm')):
        x = lay(phia, muc)
        if x:
            cau.append('sau khi %s (%d lần): %d ngày sau giá cao hơn %s (lúc thường %s), trung bình %s (lúc thường %s)' % (
                ten, x['n'], x['tam'] // 24, _pt(x['tang'], 0), _pt(x['nen_tang'], 0), _pt(x['tb'], 1, True), _pt(x['nen_tb'], 1, True)))
    return 'khong', 'BTC, %s năm, chưa trừ phí: ' % ('%.0f' % dd.get('so_nam', 0)) + '; '.join(cau) + '. Chạm đáy không phải tín hiệu bật lại.'


def du_lieu(goc=None):
    """-> dict(nhom=[...], muc=[... + xep, xep_ten, bang_chung], xep=..., ghi_chu) cho trang / tai lieu."""
    goc = goc or GOC
    th = _json(os.path.join(goc, 'reports', 'chi_so', 'tong_hop.json'))
    tk = _json(os.path.join(goc, 'thong_ke', 'tinh_huong.json'))
    dd = _json(os.path.join(goc, 'thong_ke', 'btc_day_dinh.json'))
    ra = []
    for m in MUC:
        bc = m['bc']
        if bc[0] == 'cs':
            xep, cau = _bc_cs(bc[1], th)
        elif bc[0] == 'th':
            xep, cau = _bc_th(bc[1], tk)
        elif bc[0] == 'dd':
            xep, cau = _bc_dd(dd)
        else:
            xep, cau = bc[1], bc[2]
        d = {k: v for k, v in m.items() if k != 'bc'}
        d.update(xep=xep, xep_ten=XEP[xep][0], bang_chung=cau, nhom_ten=NHOM_TEN[m['nhom']])
        ra.append(d)
    return dict(nhom=[dict(ma=n[0], ten=n[1], cau_hoi=n[2], mo_ta=n[3], so=sum(1 for m in MUC if m['nhom'] == n[0])) for n in NHOM],
                muc=ra, xep={k: dict(ten=v[0], y_nghia=v[1]) for k, v in XEP.items()}, ghi_chu=GHI_CHU,
                do_luc=(th or {}).get('tao_luc'))


# ====================== TIM + VAN BAN (bot) ======================
def _bo_dau(s):
    s = unicodedata.normalize('NFD', str(s).lower().replace('đ', 'd'))
    return re.sub(r'[^a-z0-9% ]+', ' ', ''.join(c for c in s if unicodedata.category(c) != 'Mn')).strip()


def tim(tu, ds=None):
    """Tim muc theo ten / ten khac / ma (khong dau, khong phan biet hoa thuong). -> danh sach muc, khop tot nhat truoc."""
    q = _bo_dau(tu)
    if not q:
        return []
    ra = []
    for m in ds or MUC:
        ten, khac, ma = _bo_dau(m['ten']), _bo_dau(m['ten_khac']), m['ma'].replace('_', ' ')
        diem = 0 if q in (ma, ten) else 1 if re.search(r'\b%s\b' % re.escape(q), ten) else 2 if q in ten else 3 if q in khac or q in ma else None
        if diem is None and all(t in ten + ' ' + khac for t in q.split()):
            diem = 4
        if diem is not None:
            ra.append((diem, len(ten), m))
    return [m for _, _, m in sorted(ra, key=lambda r: r[:2])]


def van_ban_muc(m):
    return '\n'.join(['%s  [%s – %s]' % (m['ten'], m['nhom_ten'], m['xep_ten']), '', 'ĐO GÌ: ' + m['do_gi'], 'CÁCH TÍNH: ' + m['cach_tinh'], 'CÁCH ĐỌC: ' + m['cach_doc'],
                      'LƯU Ý: ' + m['luu_y']] + (['BẰNG CHỨNG: ' + m['bang_chung']] if m['bang_chung'] else []) + ['XEM Ở: ' + m['o_dau']])


def van_ban(tu='', goc=None):
    """Bot /giaithich [ten]: khong co ten -> muc luc theo nhom; co ten -> giai thich muc khop nhat (+ goi y cac muc khac cung khop)."""
    d = du_lieu(goc)
    from lavita.tin import lavita_mau as M                                 # B5 (19/12/2026) mau chung
    ghi = 'Bằng chứng đo trên quá khứ; chỉ số "có bằng chứng" vẫn chỉ hơn may rủi vài điểm % và chưa chắc bù được phí.'
    if not str(tu).strip():
        muc = [('%s – %s' % (n['ten'], n['cau_hoi']), [' · '.join(m['ten'] for m in d['muc'] if m['nhom'] == n['ma'])]) for n in d['nhom']]
        return M.tin('TỪ ĐIỂN CHỈ SỐ', '%d chỉ số trong %d nhóm, xếp theo câu hỏi nên đọc; gõ /giaithich <tên>, ví dụ /giaithich rsi' % (
            len(d['muc']), len(d['nhom'])), muc, ghi=ghi).replace('TỪ ĐIỂN CHỈ SỐ – ', 'TỪ ĐIỂN CHỈ SỐ – ', 1)
    kq = tim(tu, d['muc'])
    if not kq:
        return 'Không tìm thấy "%s" trong từ điển. Gõ /giaithich để xem mục lục.' % str(tu)[:40]
    q = _bo_dau(tu)
    if len(kq) > 1 and q not in (_bo_dau(kq[0]['ten']), kq[0]['ma'].replace('_', ' ')):      # nhieu muc khop: liet ke de chon, khong doan ho
        ra = ['Có %d mục khớp "%s" – gõ rõ hơn để xem chi tiết (ví dụ: /giaithich %s):' % (len(kq), str(tu)[:30], _bo_dau(kq[0]['ten'])[:24]), '']
        for m in kq[:8]:
            ra.append('• %s  [%s]' % (m['ten'], m['xep_ten']))
            ra.append('  ' + m['do_gi'])
        return chr(10).join(ra + ['', M.MIEN_TRU])
    m = kq[0]
    muc = [('CÁCH TÍNH', [m['cach_tinh']]), ('CÁCH ĐỌC', [m['cach_doc']]), ('LƯU Ý', [m['luu_y']])]        # "do gi" da nam o KET LUAN
    if m['bang_chung']:
        muc.append(('BẰNG CHỨNG', [m['bang_chung']]))
    return M.tin('%s (%s)' % (m['ten'], m['nhom_ten']), '%s – %s' % (m['xep_ten'], m['do_gi']), muc, ghi=['Xem ở: ' + m['o_dau'], ghi])


# ====================== TAI LIEU ======================
def tai_lieu(goc=None):
    d = du_lieu(goc)
    ra = ['# Từ điển chỉ số', '',
          '> File này sinh tự động từ `lavita_tu_dien.py` (`python lavita_tu_dien.py --tai-lieu`). Không sửa tay.', '', GHI_CHU, '',
          '## Cách xếp', '', 'Các chỉ số xếp theo CÂU HỎI mà nó trả lời, theo thứ tự nên đọc:', '']
    for i, n in enumerate(d['nhom'], 1):
        ra.append('%d. **%s** – %s (%d mục)' % (i, n['ten'], n['cau_hoi'], n['so']))
    ra += ['', '## Xếp hạng bằng chứng', '']
    for k in ('co', 'yeu', 'khong', 'nguoc', 'chua', 'kn'):
        ra.append('- **%s** – %s' % (d['xep'][k]['ten'], d['xep'][k]['y_nghia']))
    ra += ['', '## Bảng tổng', '', '| Nhóm | Chỉ số | Bằng chứng |', '|---|---|---|']
    for m in d['muc']:
        ra.append('| %s | %s | %s |' % (m['nhom_ten'], m['ten'], m['xep_ten']))
    for n in d['nhom']:
        ra += ['', '## %s' % n['ten'], '', '*%s* %s' % (n['cau_hoi'], n['mo_ta'])]
        for m in d['muc']:
            if m['nhom'] != n['ma']:
                continue
            ra += ['', '### %s' % m['ten'], '', '- **Xếp hạng:** %s' % m['xep_ten'], '- **Tên khác:** %s' % m['ten_khac'], '- **Đo gì:** %s' % m['do_gi'],
                   '- **Cách tính:** %s' % m['cach_tinh'], '- **Cách đọc:** %s' % m['cach_doc'], '- **Lưu ý:** %s' % m['luu_y']]
            if m['bang_chung']:
                ra.append('- **Bằng chứng đã đo:** %s' % m['bang_chung'])
            ra.append('- **Xem ở:** %s' % m['o_dau'])
    return '\n'.join(ra) + '\n'


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    if '--tai-lieu' in argv:
        p = os.path.join(GOC, 'docs', 'TU_DIEN_CHI_SO.md')
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write(tai_lieu())
        print('Da ghi', p)
        return 0
    print(van_ban(' '.join(a for a in argv if not a.startswith('--'))))
    return 0


if __name__ == '__main__':
    sys.exit(main())
