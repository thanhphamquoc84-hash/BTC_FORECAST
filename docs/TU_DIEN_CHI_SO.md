# Từ điển chỉ số

> File này sinh tự động từ `lavita_tu_dien.py` (`python lavita_tu_dien.py --tai-lieu`). Không sửa tay.

Bằng chứng đo trên quá khứ; quá khứ không bảo đảm tương lai. Chỉ số "có bằng chứng" vẫn chỉ hơn may rủi vài điểm % và chưa chắc bù được phí. Tham khảo, không phải khuyến nghị đầu tư.

## Cách xếp

Các chỉ số xếp theo CÂU HỎI mà nó trả lời, theo thứ tự nên đọc:

1. **Dự báo của mô hình** – Mô hình nói giá sẽ nằm ở đâu? (8 mục)
2. **Xu hướng** – Giá đang đi theo hướng nào? (7 mục)
3. **Động lượng** – Đà tăng / giảm đang mạnh hay yếu? (3 mục)
4. **Quá mua / quá bán** – Giá đã đi quá xa chưa? (6 mục)
5. **Khối lượng** – Có tiền thật đứng sau biến động không? (3 mục)
6. **Phái sinh & tâm lý** – Đám đông đang đặt cược thế nào? (5 mục)
7. **Thị trường chung** – Bối cảnh chung đang thuận hay nghịch? (4 mục)
8. **Mốc giá** – Giá đang ở đâu so với đáy / đỉnh gần đây? (2 mục)
9. **Rủi ro** – Nếu sai thì mất bao nhiêu? (3 mục)
10. **Đọc độ tin cậy** – Con số này tin được đến đâu? (7 mục)

## Xếp hạng bằng chứng

- **CÓ BẰNG CHỨNG** – Đo được là hơn may rủi một cách ổn định.
- **BẰNG CHỨNG YẾU** – Có vẻ hơn may rủi nhưng chưa đủ chắc hoặc ít lần.
- **KHÔNG HƠN MAY RỦI** – Đã đo: không khác đoán mò, hoặc không bù được phí.
- **HAY NGƯỢC** – Đã đo: ở tầm 1 nến tới, giá hay đi NGƯỢC chiều chỉ số báo.
- **CHƯA ĐO** – Chưa có phép đo trong phần mềm - chỉ dùng để đọc bối cảnh.
- **KHÁI NIỆM** – Thuật ngữ / cách đọc, không phải tín hiệu.

## Bảng tổng

| Nhóm | Chỉ số | Bằng chứng |
|---|---|---|
| Dự báo của mô hình | Vùng 70% | CÓ BẰNG CHỨNG |
| Dự báo của mô hình | Vùng 90% | CÓ BẰNG CHỨNG |
| Dự báo của mô hình | Giá giữa (trung vị dự báo) | KHÔNG HƠN MAY RỦI |
| Dự báo của mô hình | Biên độ dao động | CÓ BẰNG CHỨNG |
| Dự báo của mô hình | Vùng giá đóng thống kê (50 / 70 / 80 / 90%) | CÓ BẰNG CHỨNG |
| Dự báo của mô hình | Xác suất chạm một mức giá | CÓ BẰNG CHỨNG |
| Dự báo của mô hình | Độ trúng | KHÁI NIỆM |
| Dự báo của mô hình | Kiểm định lùi (XANH / VÀNG / ĐỎ) | KHÁI NIỆM |
| Xu hướng | Giá so với MA50 | HAY NGƯỢC |
| Xu hướng | MA20 so với MA50 | KHÔNG HƠN MAY RỦI |
| Xu hướng | MACD (12, 26, 9) | HAY NGƯỢC |
| Xu hướng | Phá đỉnh / đáy 20 nến | HAY NGƯỢC |
| Xu hướng | Cấu trúc đỉnh – đáy | HAY NGƯỢC |
| Xu hướng | ADX + DI (14) | HAY NGƯỢC |
| Xu hướng | Trạng thái xu hướng 3 tiêu chí (TĂNG / ĐI NGANG / GIẢM) | HAY NGƯỢC |
| Động lượng | Lợi nhuận 25 nến | HAY NGƯỢC |
| Động lượng | RSI trên / dưới 50 | HAY NGƯỢC |
| Động lượng | Stochastic (14, 3) | HAY NGƯỢC |
| Quá mua / quá bán | RSI quá bán / quá mua (30 / 70) | CÓ BẰNG CHỨNG |
| Quá mua / quá bán | RSI cực đoan: dưới 20 | CÓ BẰNG CHỨNG |
| Quá mua / quá bán | RSI cực đoan: trên 80 | CÓ BẰNG CHỨNG |
| Quá mua / quá bán | Dải Bollinger (20, 2) | CÓ BẰNG CHỨNG |
| Quá mua / quá bán | Giá xa MA bất thường | CÓ BẰNG CHỨNG |
| Quá mua / quá bán | Phân kỳ RSI | KHÔNG HƠN MAY RỦI |
| Khối lượng | OBV so với trung bình 20 | HAY NGƯỢC |
| Khối lượng | Nến khối lượng lớn | HAY NGƯỢC |
| Khối lượng | Tỷ lệ mua chủ động | HAY NGƯỢC |
| Phái sinh & tâm lý | Funding | KHÔNG HƠN MAY RỦI |
| Phái sinh & tâm lý | Open interest (OI) | CHƯA ĐO |
| Phái sinh & tâm lý | Tỷ lệ long / short | CHƯA ĐO |
| Phái sinh & tâm lý | Sợ hãi – Tham lam | CHƯA ĐO |
| Phái sinh & tâm lý | Biến động kỳ vọng BTC (DVOL) | CHƯA ĐO |
| Thị trường chung | Độ thống trị BTC | CHƯA ĐO |
| Thị trường chung | Dòng tiền quỹ ETF Bitcoin (Mỹ) | CHƯA ĐO |
| Thị trường chung | Mạnh / yếu so với BTC | HAY NGƯỢC |
| Thị trường chung | BTC biến động từ 2% trong 1 giờ | BẰNG CHỨNG YẾU |
| Mốc giá | BTC chạm đáy / đỉnh các khung | KHÔNG HƠN MAY RỦI |
| Mốc giá | Mốc hỗ trợ / kháng cự | KHÔNG HƠN MAY RỦI |
| Rủi ro | Rủi ro 1 ngày (mức 90%) | KHÁI NIỆM |
| Rủi ro | 5% lần xấu nhất / 1% lần xấu nhất | KHÁI NIỆM |
| Rủi ro | Phí và trượt giá | KHÁI NIỆM |
| Đọc độ tin cậy | Xác suất đúng (đúng chiều) | KHÁI NIỆM |
| Đọc độ tin cậy | Lúc thường / đoán mò | KHÁI NIỆM |
| Đọc độ tin cậy | Tỷ lệ có lời và lời trung bình mỗi lần | KHÁI NIỆM |
| Đọc độ tin cậy | Khoảng 95% và số lần | KHÁI NIỆM |
| Đọc độ tin cậy | Nhãn CÓ GIÁ TRỊ / NGƯỢC / ĐẠT / YẾU / MẤT TÁC DỤNG | KHÁI NIỆM |
| Đọc độ tin cậy | Phần học và phần kiểm | KHÁI NIỆM |
| Đọc độ tin cậy | Sổ theo dõi (kết quả thật về sau) | KHÁI NIỆM |

## Dự báo của mô hình

*Mô hình nói giá sẽ nằm ở đâu?* Kết quả của mô hình học máy chạy mỗi giờ. Nó không đoán một con số mà đưa ra một VÙNG giá kèm mức chắc chắn.

### Vùng 70%

- **Xếp hạng:** CÓ BẰNG CHỨNG
- **Tên khác:** vùng giá, khoảng dự báo
- **Đo gì:** Khoảng giá mà mô hình cho rằng giá sẽ nằm trong đó ở 70% số lần, tại thời điểm hết khung dự báo.
- **Cách tính:** Mô hình ước lượng phân phối của giá tương lai; vùng 70% là từ mức phân vị 15% đến 85%.
- **Cách đọc:** Vùng càng hẹp = mô hình càng chắc. Giá hiện tại gần mép dưới của vùng = phần lớn kịch bản là đi lên, và ngược lại. 70% nghĩa là cứ 10 lần thì khoảng 3 lần giá VẪN ra ngoài.
- **Lưu ý:** Không phải cam kết. Vùng hẹp bất thường sau một quãng yên ắng thường bị phá khi có tin lớn.
- **Bằng chứng đã đo:** Được chấm liên tục: xem "Độ trúng" ở trang Sức khỏe mô hình - vùng 70% đúng thì tỷ lệ trúng phải quanh 70%.
- **Xem ở:** Trang Tổng quan, Chi tiết coin · bot /btc, /btc 4h

### Vùng 90%

- **Xếp hạng:** CÓ BẰNG CHỨNG
- **Tên khác:** vùng rộng
- **Đo gì:** Như vùng 70% nhưng rộng hơn: giá nằm trong đó ở khoảng 90% số lần.
- **Cách tính:** Từ mức phân vị 5% đến 95% của phân phối dự báo.
- **Cách đọc:** Giá ra NGOÀI vùng 90% là sự kiện hiếm (khoảng 1/10): thị trường đang đi khác hẳn điều mô hình thấy hôm qua. Phần mềm có cảnh báo riêng cho việc này.
- **Lưu ý:** Ra ngoài vùng 90% không có nghĩa sẽ quay lại; đã kiểm chứng: sau cảnh báo này giá không khác lúc thường một cách rõ ràng.
- **Bằng chứng đã đo:** Được chấm liên tục ở trang Sức khỏe mô hình (tỷ lệ trúng phải quanh 90%).
- **Xem ở:** Trang Tổng quan, Chi tiết coin · cảnh báo "Giá ra ngoài vùng 90%"

### Giá giữa (trung vị dự báo)

- **Xếp hạng:** KHÔNG HƠN MAY RỦI
- **Tên khác:** giá dự báo, median
- **Đo gì:** Mức giá mà mô hình cho rằng một nửa kịch bản cao hơn, một nửa thấp hơn.
- **Cách tính:** Phân vị 50% của phân phối dự báo.
- **Cách đọc:** Chỉ là điểm giữa của vùng. Chênh lệch giữa giá giữa và giá hiện tại thường rất nhỏ so với độ rộng vùng - đừng đọc nó như "giá mục tiêu".
- **Lưu ý:** Sai lầm hay gặp nhất: coi giá giữa là dự đoán chắc chắn. Hãy nhìn cả vùng.
- **Bằng chứng đã đo:** Đoán hướng tăng / giảm từ giá giữa chỉ quanh 50% (xem "Đoán hướng" ở trang Sức khỏe mô hình).
- **Xem ở:** Trang Tổng quan, Chi tiết coin

### Biên độ dao động

- **Xếp hạng:** CÓ BẰNG CHỨNG
- **Tên khác:** vùng dao động, cao nhất thấp nhất trong khung, range
- **Đo gì:** Trong SUỐT khung thời gian tới, giá cao nhất và thấp nhất sẽ nằm trọn trong khoảng nào, với xác suất 50 / 70 / 80 / 90%.
- **Cách tính:** Lấy độ dao động hiện tại của coin (trung bình mũ 72 nến 1 giờ), kéo một phần về mức dao động bình thường của 30 ngày trước (vì sau cú biến động mạnh, dao động thường lùi dần; mức kéo học riêng cho từng khung), rồi nhân với hệ số học từ quá khứ: giá thường lên / xuống tối đa bao nhiêu lần mức dao động đó trong khung. Không dùng mô hình học máy.
- **Cách đọc:** Khác vùng 70% của mô hình: vùng 70% chỉ nói GIÁ ĐÓNG ở cuối khung, còn biên độ nói giá KHÔNG RA KHỎI khoảng trong cả khung - nên rộng hơn. Dùng để biết mức giá nào là "xa bất thường" trong khung đó.
- **Lưu ý:** Không cho biết hướng. Mép vùng không phải mốc hỗ trợ / kháng cự. 70% nghĩa là 3/10 lần giá VẪN ra ngoài, thường khi có tin lớn.
- **Bằng chứng đã đo:** Hệ số học trên dữ liệu trước 2024, kiểm trên 2024–nay (49 coin): mức 70% nằm trọn 69–71% số lần ở mọi khung 1 giờ → 1 tuần; mức 90% nằm trọn 90–91%. Sau khi kéo về mức thường, vùng giá đóng 70% khung 1 tuần trúng 65–69% ở cả lúc yên ắng lẫn lúc biến động rất mạnh (trước khi kéo: 53% lúc yên, 89% lúc rất mạnh).
- **Xem ở:** Bot /biendo btc, /biendo eth 90

### Vùng giá đóng thống kê (50 / 70 / 80 / 90%)

- **Xếp hạng:** CÓ BẰNG CHỨNG
- **Tên khác:** vùng 50%, vùng 80%, vùng giá đóng
- **Đo gì:** Giá ĐÓNG ở cuối khung sẽ nằm trong khoảng nào với xác suất 50 / 70 / 80 / 90% - tính bằng thống kê, không dùng mô hình học máy.
- **Cách tính:** Độ dao động hiện tại của coin nhân với phân vị của "giá đóng thay đổi bao nhiêu lần mức dao động" trong quá khứ.
- **Cách đọc:** Đặt cạnh vùng 70% của mô hình để so: hai cách độc lập mà cho vùng gần nhau thì đáng tin hơn. Bốn mức cho anh chọn độ chắc: 50% hẹp nhất, 90% rộng nhất.
- **Lưu ý:** Chỉ nói về giá đóng cuối khung; giữa chừng giá có thể ra ngoài - muốn biết giữa chừng thì xem Biên độ dao động.
- **Bằng chứng đã đo:** Học trước 2024, kiểm 2024–nay (49 coin): mức 70% trúng 68–69%, mức 90% trúng 90–91%, mức 50% trúng 48–49% ở mọi khung.
- **Xem ở:** Trang Vùng giá & mốc · bot /moc btc

### Xác suất chạm một mức giá

- **Xếp hạng:** CÓ BẰNG CHỨNG
- **Tên khác:** touch probability, khả năng chạm
- **Đo gì:** Trong khung thời gian tới, khả năng giá CHẠM tới một mức cụ thể (ví dụ một mốc kháng cự, một giá đặt lệnh chờ) là bao nhiêu %.
- **Cách tính:** Đo khoảng cách từ giá hiện tại tới mức đó bằng số lần mức dao động của khung, rồi tra thống kê quá khứ: bao nhiêu % số lần giá đi được xa tới vậy.
- **Cách đọc:** Dùng để biết một lệnh chờ có thực tế không: mức có xác suất chạm 5% trong 1 ngày gần như sẽ không khớp trong hôm đó.
- **Lưu ý:** Chạm không có nghĩa là dừng ở đó hay quay đầu. Không cho biết hướng: xác suất chạm phía trên và phía dưới ở cùng khoảng cách gần bằng nhau.
- **Bằng chứng đã đo:** Kiểm trên 2024–nay: dự báo và thực tế lệch nhau không quá 1–2 điểm % ở các khung 1 giờ → 1 ngày (ví dụ mức cách 1 lần dao động trong 1 ngày: dự báo 29%, thực tế 29–30%); khung 1 tuần phía trên dự báo hơi cao hơn thực tế 2–3 điểm.
- **Xem ở:** Trang Vùng giá & mốc · bot /moc btc

### Độ trúng

- **Xếp hạng:** KHÁI NIỆM
- **Tên khác:** coverage, tỷ lệ trúng
- **Đo gì:** Trong các dự báo đã đến hạn, bao nhiêu % có giá thật nằm trong vùng đã đưa ra.
- **Cách tính:** Mỗi dự báo đến hạn được chấm bằng giá đóng cửa thật.
- **Cách đọc:** Vùng 70% mà độ trúng 70% = mô hình tự đánh giá đúng. Thấp hơn nhiều (ví dụ 55%) = mô hình đang QUÁ TỰ TIN, vùng nó đưa ra hẹp hơn thực tế. Cao hơn nhiều = vùng rộng thừa.
- **Lưu ý:** Cần vài chục dự báo đã chấm mới có ý nghĩa.
- **Bằng chứng đã đo:** Đây là thước đo chất lượng của chính mô hình.
- **Xem ở:** Trang Sức khỏe mô hình · bot /suckhoe

### Kiểm định lùi (XANH / VÀNG / ĐỎ)

- **Xếp hạng:** KHÁI NIỆM
- **Tên khác:** backtest
- **Đo gì:** Giả lập mô hình chạy mỗi ngày trong khoảng 1 năm qua, mỗi lần chỉ dùng dữ liệu có trước thời điểm đó, rồi chấm bằng giá thật.
- **Cách tính:** Huấn luyện lại mỗi 30 ngày; so độ trúng của vùng 70% / 90% với mức danh nghĩa.
- **Cách đọc:** XANH = vùng dự báo đáng tin cho coin × khung đó. VÀNG = lệch nhẹ. ĐỎ = đừng dựa vào vùng dự báo của ô đó.
- **Lưu ý:** Coin mới niêm yết không đủ lịch sử để kiểm định.
- **Bằng chứng đã đo:** Đây là phép kiểm tra, không phải tín hiệu.
- **Xem ở:** Trang Sức khỏe mô hình

## Xu hướng

*Giá đang đi theo hướng nào?* Mô tả hướng đi ĐANG CÓ của giá. Nhóm này cho biết hiện trạng; phép đo cho thấy nó KHÔNG đoán được nến kế tiếp.

### Giá so với MA50

- **Xếp hạng:** HAY NGƯỢC
- **Tên khác:** đường trung bình 50, SMA50
- **Đo gì:** Giá đang nằm trên hay dưới mức trung bình của 50 nến gần nhất.
- **Cách tính:** MA50 = trung bình cộng giá đóng của 50 nến. So giá đóng nến mới nhất với MA50.
- **Cách đọc:** Trên MA50 = xu hướng của khung đó đang lên; dưới = đang xuống. Khung càng lớn thì ý nghĩa càng dài hạn (MA50 nến ngày ≈ 50 ngày).
- **Lưu ý:** Là chỉ số ĐI SAU: giá đổi chiều một quãng dài rồi nó mới đổi. Không dùng để đoán nến kế tiếp.
- **Bằng chứng đã đo:** Đoán chiều nến kế tiếp, so với đoán mò: khung 1 giờ đúng 47,6%, 0/48 coin CÓ GIÁ TRỊ, 41/48 coin NGƯỢC; khung 4 giờ đúng 48,7%, 0/48 coin CÓ GIÁ TRỊ, 14/48 coin NGƯỢC; khung 1 ngày đúng 50,0%, 0/47 coin CÓ GIÁ TRỊ, 2/47 coin NGƯỢC.
- **Xem ở:** Trang Xu hướng, Chỉ số & xác suất đúng · bot /xuhuong, /chiso

### MA20 so với MA50

- **Xếp hạng:** KHÔNG HƠN MAY RỦI
- **Tên khác:** giao cắt đường trung bình, golden cross
- **Đo gì:** Xu hướng ngắn (20 nến) đang mạnh hơn hay yếu hơn xu hướng trung (50 nến).
- **Cách tính:** So trung bình 20 nến với trung bình 50 nến.
- **Cách đọc:** MA20 trên MA50 = đà lên đang được duy trì. Lúc MA20 cắt lên / cắt xuống MA50 thường được gọi là tín hiệu, nhưng nó đến muộn.
- **Lưu ý:** Trong thị trường đi ngang hai đường cắt nhau liên tục và cho tín hiệu sai.
- **Bằng chứng đã đo:** Đoán chiều nến kế tiếp, so với đoán mò: khung 1 giờ đúng 48,5%, 0/48 coin CÓ GIÁ TRỊ, 12/48 coin NGƯỢC; khung 4 giờ đúng 49,1%, 0/48 coin CÓ GIÁ TRỊ, 1/48 coin NGƯỢC; khung 1 ngày đúng 49,9%, 0/47 coin CÓ GIÁ TRỊ, 1/47 coin NGƯỢC.
- **Xem ở:** Trang Chỉ số & xác suất đúng · bot /chiso

### MACD (12, 26, 9)

- **Xếp hạng:** HAY NGƯỢC
- **Tên khác:** moving average convergence divergence
- **Đo gì:** Khoảng cách giữa xu hướng nhanh và xu hướng chậm đang nới rộng hay thu hẹp.
- **Cách tính:** MACD = EMA12 − EMA26. Đường tín hiệu = EMA9 của MACD. So MACD với đường tín hiệu.
- **Cách đọc:** MACD trên đường tín hiệu = đà tăng đang mạnh lên; dưới = đà đang yếu đi.
- **Lưu ý:** Cũng là chỉ số đi sau, xây từ các đường trung bình.
- **Bằng chứng đã đo:** Đoán chiều nến kế tiếp, so với đoán mò: khung 1 giờ đúng 47,6%, 0/48 coin CÓ GIÁ TRỊ, 42/48 coin NGƯỢC; khung 4 giờ đúng 48,4%, 0/48 coin CÓ GIÁ TRỊ, 19/48 coin NGƯỢC; khung 1 ngày đúng 48,9%, 0/47 coin CÓ GIÁ TRỊ, 1/47 coin NGƯỢC.
- **Xem ở:** Trang Chỉ số & xác suất đúng · bot /chiso

### Phá đỉnh / đáy 20 nến

- **Xếp hạng:** HAY NGƯỢC
- **Tên khác:** breakout, kênh Donchian
- **Đo gì:** Giá vừa đóng cao hơn mọi đỉnh (hoặc thấp hơn mọi đáy) của 20 nến trước.
- **Cách tính:** So giá đóng nến mới nhất với giá cao nhất / thấp nhất của 20 nến liền trước.
- **Cách đọc:** Thường được đọc là "bứt phá, sẽ đi tiếp". Phép đo cho thấy điều NGƯỢC LẠI ở tầm 1 nến: sau khi phá đỉnh, nến kế tiếp hay lùi lại.
- **Lưu ý:** Đây là chỉ số bị hiểu sai nhiều nhất trong phần mềm - đừng mua đuổi theo nó ở khung ngắn.
- **Bằng chứng đã đo:** Đoán chiều nến kế tiếp, so với đoán mò: khung 1 giờ đúng 43,5%, 0/48 coin CÓ GIÁ TRỊ, 40/48 coin NGƯỢC; khung 4 giờ đúng 45,4%, 0/47 coin CÓ GIÁ TRỊ, 24/47 coin NGƯỢC; khung 1 ngày đúng 45,5%, 0/33 coin CÓ GIÁ TRỊ, 6/33 coin NGƯỢC.
- **Xem ở:** Trang Chỉ số & xác suất đúng · bot /chiso

### Cấu trúc đỉnh – đáy

- **Xếp hạng:** HAY NGƯỢC
- **Tên khác:** higher high / higher low
- **Đo gì:** Các đỉnh và đáy gần nhất đang cao dần hay thấp dần.
- **Cách tính:** Tìm 2 đỉnh và 2 đáy gần nhất đã xác nhận. Đỉnh cao dần + đáy cao dần = tăng; thấp dần = giảm. Đóng nến dưới đáy gần nhất = gãy cấu trúc tăng ngay.
- **Cách đọc:** Là định nghĩa cổ điển của xu hướng. "Gãy mốc" trên trang Xu hướng và trong cảnh báo chính là lúc cấu trúc này bị phá.
- **Lưu ý:** Cần chờ đỉnh / đáy được xác nhận nên phản ứng chậm vài nến.
- **Bằng chứng đã đo:** Đoán chiều nến kế tiếp, so với đoán mò: khung 1 giờ đúng 47,9%, 0/48 coin CÓ GIÁ TRỊ, 37/48 coin NGƯỢC; khung 4 giờ đúng 48,7%, 0/48 coin CÓ GIÁ TRỊ, 14/48 coin NGƯỢC; khung 1 ngày đúng 49,0%, 0/47 coin CÓ GIÁ TRỊ, 2/47 coin NGƯỢC.
- **Xem ở:** Trang Xu hướng · cảnh báo "Gãy mốc xu hướng"

### ADX + DI (14)

- **Xếp hạng:** HAY NGƯỢC
- **Tên khác:** average directional index
- **Đo gì:** Xu hướng hiện tại MẠNH hay yếu (ADX), và phe nào đang thắng (+DI / −DI).
- **Cách tính:** ADX tính từ biên độ dịch chuyển của đỉnh / đáy qua 14 nến. Báo khi ADX > 25 và một phe DI trội hơn.
- **Cách đọc:** ADX dưới 20 = đi ngang, không có xu hướng. Trên 25 = có xu hướng rõ. ADX KHÔNG cho biết hướng - phải nhìn DI.
- **Lưu ý:** ĐÃ CHỐT 22/11/2026: ADX báo TĂNG nghĩa là giá đã và đang đi lên mạnh trong 14 nến vừa qua - mô tả quá khứ gần, không phải dự báo. Đo trên 46 coin: sau khi báo TĂNG giá chỉ tăng 46–49% số lần, bằng lúc thường. ADX cao nhất thường xuất hiện ở cuối một đợt chạy.
- **Bằng chứng đã đo:** Đoán chiều nến kế tiếp, so với đoán mò: khung 1 giờ đúng 47,5%, 0/48 coin CÓ GIÁ TRỊ, 35/48 coin NGƯỢC; khung 4 giờ đúng 48,3%, 0/48 coin CÓ GIÁ TRỊ, 9/48 coin NGƯỢC; khung 1 ngày đúng 49,0%, 0/45 coin CÓ GIÁ TRỊ, 1/45 coin NGƯỢC.
- **Xem ở:** Trang ADX · trang Chỉ số & xác suất đúng · bot /chiso

### Trạng thái xu hướng 3 tiêu chí (TĂNG / ĐI NGANG / GIẢM)

- **Xếp hạng:** HAY NGƯỢC
- **Tên khác:** state, trạng thái
- **Đo gì:** Kết luận gộp về xu hướng của một khung, là thứ hiện trên trang Xu hướng.
- **Cách tính:** Chấm 3 tiêu chí, mỗi cái −1 / 0 / +1: cấu trúc đỉnh–đáy, vị trí so với MA50, động lượng. Cộng lại ra TĂNG / ĐI NGANG / GIẢM.
- **Cách đọc:** Dùng để biết "khung này đang ở chế độ nào" và nhiều khung có đồng thuận không.
- **Lưu ý:** Mô tả hiện trạng. Phép đo: ở tầm 1 nến tới, trạng thái TĂNG không làm nến sau dễ tăng hơn.
- **Bằng chứng đã đo:** Đoán chiều nến kế tiếp, so với đoán mò: khung 1 giờ đúng 47,3%, 0/48 coin CÓ GIÁ TRỊ, 40/48 coin NGƯỢC; khung 4 giờ đúng 48,5%, 0/48 coin CÓ GIÁ TRỊ, 16/48 coin NGƯỢC; khung 1 ngày đúng 49,2%, 0/47 coin CÓ GIÁ TRỊ, 1/47 coin NGƯỢC.
- **Xem ở:** Trang Xu hướng · bot /xuhuong, /btc

## Động lượng

*Đà tăng / giảm đang mạnh hay yếu?* Đo tốc độ thay đổi giá gần đây. Cũng là mô tả hiện trạng, không phải dự đoán.

### Lợi nhuận 25 nến

- **Xếp hạng:** HAY NGƯỢC
- **Tên khác:** momentum, ROC
- **Đo gì:** Giá đã thay đổi bao nhiêu % trong 25 nến qua, có vượt mức nhiễu thường gặp không.
- **Cách tính:** So thay đổi giá 25 nến với độ dao động thường của chính coin đó.
- **Cách đọc:** Vượt vùng nhiễu theo chiều lên = đà tăng thật; trong vùng nhiễu = không có gì đáng nói.
- **Lưu ý:** Đà mạnh ở khung ngắn hay bị đảo ngay sau đó.
- **Bằng chứng đã đo:** Đoán chiều nến kế tiếp, so với đoán mò: khung 1 giờ đúng 47,0%, 0/48 coin CÓ GIÁ TRỊ, 42/48 coin NGƯỢC; khung 4 giờ đúng 48,3%, 0/48 coin CÓ GIÁ TRỊ, 17/48 coin NGƯỢC; khung 1 ngày đúng 49,2%, 0/47 coin CÓ GIÁ TRỊ, 1/47 coin NGƯỢC.
- **Xem ở:** Trang Xu hướng, Chỉ số & xác suất đúng

### RSI trên / dưới 50

- **Xếp hạng:** HAY NGƯỢC
- **Tên khác:** relative strength index
- **Đo gì:** Trong 14 nến qua, phe mua hay phe bán đang trội.
- **Cách tính:** RSI(14) = 100 − 100 / (1 + trung bình mức tăng / trung bình mức giảm), làm trơn kiểu Wilder. Báo tăng khi > 55, báo giảm khi < 45.
- **Cách đọc:** RSI quanh 50 = cân bằng. Trên 55 = phe mua trội. Đây là cách đọc RSI theo ĐÀ (khác với cách đọc quá mua / quá bán ở nhóm dưới).
- **Lưu ý:** Cùng một chỉ số RSI nhưng hai cách đọc cho hai kết luận ngược nhau; phép đo ủng hộ cách đọc quá mua / quá bán.
- **Bằng chứng đã đo:** Đoán chiều nến kế tiếp, so với đoán mò: khung 1 giờ đúng 46,5%, 0/48 coin CÓ GIÁ TRỊ, 44/48 coin NGƯỢC; khung 4 giờ đúng 47,7%, 0/48 coin CÓ GIÁ TRỊ, 34/48 coin NGƯỢC; khung 1 ngày đúng 49,0%, 0/47 coin CÓ GIÁ TRỊ, 3/47 coin NGƯỢC.
- **Xem ở:** Trang Chỉ số & xác suất đúng · bot /chiso

### Stochastic (14, 3)

- **Xếp hạng:** HAY NGƯỢC
- **Tên khác:** %K %D
- **Đo gì:** Giá đóng đang nằm gần đỉnh hay gần đáy của biên độ 14 nến qua, và đang đi lên hay đi xuống trong biên độ đó.
- **Cách tính:** %K = vị trí giá đóng trong khoảng thấp nhất–cao nhất 14 nến (làm trơn 3). %D = trung bình 3 của %K. So %K với %D.
- **Cách đọc:** %K cắt lên %D = đà ngắn hạn quay lên.
- **Lưu ý:** Rất nhạy, đổi chiều liên tục; ít giá trị khi đứng một mình.
- **Bằng chứng đã đo:** Đoán chiều nến kế tiếp, so với đoán mò: khung 1 giờ đúng 47,0%, 0/48 coin CÓ GIÁ TRỊ, 43/48 coin NGƯỢC; khung 4 giờ đúng 48,4%, 0/48 coin CÓ GIÁ TRỊ, 22/48 coin NGƯỢC; khung 1 ngày đúng 48,4%, 0/47 coin CÓ GIÁ TRỊ, 3/47 coin NGƯỢC.
- **Xem ở:** Trang Chỉ số & xác suất đúng · bot /chiso

## Quá mua / quá bán

*Giá đã đi quá xa chưa?* Đo mức "căng" của giá so với mức thường. Đây là nhóm DUY NHẤT có bằng chứng đoán được chiều ở khung ngắn, nhưng chỉ ở mức cực đoan mới vượt phí.

### RSI quá bán / quá mua (30 / 70)

- **Xếp hạng:** CÓ BẰNG CHỨNG
- **Tên khác:** oversold, overbought
- **Đo gì:** Giá vừa giảm (hoặc tăng) liên tục đến mức hiếm gặp.
- **Cách tính:** RSI(14) dưới 30 = quá bán, trên 70 = quá mua.
- **Cách đọc:** Quá bán → nến kế tiếp hay bật lên; quá mua → hay lùi lại. Đúng khoảng 53–54% ở khung 1 giờ.
- **Lưu ý:** Đúng chiều nhưng mỗi lần chỉ được vài phần vạn - KHÔNG bù được phí 0,2%. Mức 30 / 70 đã mất tác dụng sau phí từ 2024; chỉ mức 20 / 80 mới còn.
- **Bằng chứng đã đo:** Đoán chiều nến kế tiếp, so với đoán mò: khung 1 giờ đúng 53,9%, 42/47 coin CÓ GIÁ TRỊ, 0/47 coin NGƯỢC; khung 4 giờ đúng 53,4%, 27/46 coin CÓ GIÁ TRỊ, 0/46 coin NGƯỢC; khung 1 ngày đúng 54,3%, 3/34 coin CÓ GIÁ TRỊ, 0/34 coin NGƯỢC.
- **Xem ở:** Trang Chỉ số & xác suất đúng · bot /chiso

### RSI cực đoan: dưới 20

- **Xếp hạng:** CÓ BẰNG CHỨNG
- **Tên khác:** quá bán sâu
- **Đo gì:** Bán tháo hiếm gặp trên nến 1 giờ (mỗi coin khoảng 1 lần mỗi tháng).
- **Cách tính:** RSI(14) của nến 1 giờ vừa đóng dưới 20, và 24 nến trước đó chưa xảy ra.
- **Cách đọc:** Tình huống duy nhất qua được kiểm chứng 2024–nay khi giữ 24 giờ. Phần mềm tự ghi sổ và tự chấm mỗi lần nó xảy ra.
- **Lưu ý:** Tính trên nhiều coin gộp lại. Riêng BTC thì RSI dưới 20 một mình KHÔNG khác lúc thường - cần thêm điều kiện (đã rơi từ 7% trong 24 giờ, RSI 4 giờ cũng dưới 30). Chưa tính trượt giá, mà lúc bán tháo trượt giá lớn nhất.
- **Bằng chứng đã đo:** Nến 1 giờ, kiểm trên 2024–nay, đã trừ phí: giữ 24 giờ - 1589 lần, đúng chiều 56,3% (lúc thường 47,8%), trung bình +0,83% mỗi lần, 26/39 coin có lời. Đặt sẵn giá bán +3% trong 24 giờ: có lời 63,6% (lúc thường 52,7%), trung bình +0,28%.
- **Xem ở:** Bot /tinhhuong, /theodoi · cảnh báo "RSI cực đoan trên nến 1 giờ"

### RSI cực đoan: trên 80

- **Xếp hạng:** CÓ BẰNG CHỨNG
- **Tên khác:** quá mua mạnh
- **Đo gì:** Tăng dồn dập hiếm gặp trên nến 1 giờ.
- **Cách tính:** RSI(14) của nến 1 giờ vừa đóng trên 80, và 24 nến trước đó chưa xảy ra.
- **Cách đọc:** Trái với trực giác: sau đó giá hay TĂNG TIẾP trong 24 giờ chứ không quay đầu. Chỉ đạt kiểm chứng khi đặt sẵn giá bán +3%.
- **Lưu ý:** Tỷ lệ đúng chiều chỉ khoảng một nửa; lời trung bình đến từ một số ít lần tăng rất mạnh.
- **Bằng chứng đã đo:** Nến 1 giờ, kiểm trên 2024–nay, đã trừ phí: giữ 24 giờ - 1728 lần, đúng chiều 49,3% (lúc thường 47,8%), trung bình +0,70% mỗi lần, 33/41 coin có lời. Đặt sẵn giá bán +3% trong 24 giờ: có lời 61,8% (lúc thường 52,7%), trung bình +0,32%.
- **Xem ở:** Bot /tinhhuong, /theodoi · cảnh báo "RSI cực đoan trên nến 1 giờ"

### Dải Bollinger (20, 2)

- **Xếp hạng:** CÓ BẰNG CHỨNG
- **Tên khác:** Bollinger bands
- **Đo gì:** Giá đã ra ngoài khoảng dao động thường của 20 nến qua chưa.
- **Cách tính:** Dải giữa = MA20. Dải trên / dưới = MA20 ± 2 lần độ lệch chuẩn của 20 nến. Báo khi giá ĐÓNG ngoài dải.
- **Cách đọc:** Đóng dưới dải dưới → nến kế tiếp hay bật lên (đúng khoảng 54% ở khung 1 giờ).
- **Lưu ý:** Trong xu hướng mạnh giá có thể "bám dải" rất lâu. Sau phí: không có lời.
- **Bằng chứng đã đo:** Đoán chiều nến kế tiếp, so với đoán mò: khung 1 giờ đúng 54,1%, 43/48 coin CÓ GIÁ TRỊ, 0/48 coin NGƯỢC; khung 4 giờ đúng 53,3%, 28/48 coin CÓ GIÁ TRỊ, 0/48 coin NGƯỢC; khung 1 ngày đúng 54,1%, 9/36 coin CÓ GIÁ TRỊ, 0/36 coin NGƯỢC.
- **Xem ở:** Trang Chỉ số & xác suất đúng · bot /chiso

### Giá xa MA bất thường

- **Xếp hạng:** CÓ BẰNG CHỨNG
- **Tên khác:** overextension, độ lệch khỏi trung bình
- **Đo gì:** Giá đang cách MA50 xa hơn hẳn mức thường gặp.
- **Cách tính:** So khoảng cách giá – MA50 với phân phối khoảng cách đó trong quá khứ của chính coin.
- **Cách đọc:** Xa bất thường về phía dưới → dễ hồi về trung bình; xa về phía trên → dễ lùi.
- **Lưu ý:** Kém ổn định hơn RSI và Bollinger (với BTC có năm không có tác dụng).
- **Bằng chứng đã đo:** Đoán chiều nến kế tiếp, so với đoán mò: khung 1 giờ đúng 52,5%, 38/48 coin CÓ GIÁ TRỊ, 0/48 coin NGƯỢC; khung 4 giờ đúng 53,8%, 21/46 coin CÓ GIÁ TRỊ, 0/46 coin NGƯỢC; khung 1 ngày đúng 53,9%, 3/14 coin CÓ GIÁ TRỊ, 0/14 coin NGƯỢC.
- **Xem ở:** Trang Xu hướng, Chỉ số & xác suất đúng

### Phân kỳ RSI

- **Xếp hạng:** KHÔNG HƠN MAY RỦI
- **Tên khác:** divergence
- **Đo gì:** Giá tạo đáy thấp hơn nhưng RSI tạo đáy cao hơn (hoặc ngược lại ở đỉnh) - đà bán / mua đang yếu dần.
- **Cách tính:** So 2 đáy (đỉnh) gần nhất của giá với RSI tại 2 thời điểm đó.
- **Cách đọc:** Sách kỹ thuật coi đây là tín hiệu đảo chiều mạnh.
- **Lưu ý:** Phép đo trên 48 coin: KHÔNG coin nào đạt, ở mọi khung. Không nên dựa vào.
- **Bằng chứng đã đo:** Đoán chiều nến kế tiếp, so với đoán mò: khung 1 giờ đúng 48,9%, 0/48 coin CÓ GIÁ TRỊ, 0/48 coin NGƯỢC; khung 4 giờ đúng 49,2%, 1/48 coin CÓ GIÁ TRỊ, 0/48 coin NGƯỢC; khung 1 ngày đúng 50,0%, 1/36 coin CÓ GIÁ TRỊ, 0/36 coin NGƯỢC.
- **Xem ở:** Trang Chỉ số & xác suất đúng · bot /chiso

## Khối lượng

*Có tiền thật đứng sau biến động không?* Đo lượng giao dịch đi kèm biến động giá.

### OBV so với trung bình 20

- **Xếp hạng:** HAY NGƯỢC
- **Tên khác:** on-balance volume
- **Đo gì:** Khối lượng đang dồn vào các nến tăng hay các nến giảm.
- **Cách tính:** OBV cộng khối lượng của nến tăng, trừ khối lượng của nến giảm, rồi so với trung bình 20 nến của chính nó.
- **Cách đọc:** OBV trên trung bình = tiền đang vào theo chiều lên.
- **Lưu ý:** Phép đo: hay ngược ở tầm 1 nến.
- **Bằng chứng đã đo:** Đoán chiều nến kế tiếp, so với đoán mò: khung 1 giờ đúng 47,4%, 0/48 coin CÓ GIÁ TRỊ, 42/48 coin NGƯỢC; khung 4 giờ đúng 48,1%, 0/48 coin CÓ GIÁ TRỊ, 30/48 coin NGƯỢC; khung 1 ngày đúng 48,6%, 0/47 coin CÓ GIÁ TRỊ, 2/47 coin NGƯỢC.
- **Xem ở:** Trang Chỉ số & xác suất đúng · bot /chiso

### Nến khối lượng lớn

- **Xếp hạng:** HAY NGƯỢC
- **Tên khác:** volume spike, bán tháo
- **Đo gì:** Nến vừa đóng có khối lượng gấp nhiều lần thường.
- **Cách tính:** Khối lượng nến > 2 lần trung bình 20 nến trước (trong phép đo tình huống dùng ngưỡng 3 lần).
- **Cách đọc:** Thường được đọc là "có lực thật". Phép đo: không có lợi thế sau phí, kể cả khi đi kèm RSI quá bán của BTC.
- **Lưu ý:** "Khối lượng bán tháo là đáy" không được dữ liệu ủng hộ.
- **Bằng chứng đã đo:** Đoán chiều nến kế tiếp, so với đoán mò: khung 1 giờ đúng 46,2%, 0/48 coin CÓ GIÁ TRỊ, 33/48 coin NGƯỢC; khung 4 giờ đúng 47,8%, 0/48 coin CÓ GIÁ TRỊ, 6/48 coin NGƯỢC; khung 1 ngày đúng 45,1%, 0/29 coin CÓ GIÁ TRỊ, 2/29 coin NGƯỢC.
- **Xem ở:** Trang Chỉ số & xác suất đúng · bot /chiso, /tinhhuong

### Tỷ lệ mua chủ động

- **Xếp hạng:** HAY NGƯỢC
- **Tên khác:** taker buy ratio
- **Đo gì:** Trong khối lượng giao dịch, phần do người MUA chủ động khớp vào lệnh chờ bán chiếm bao nhiêu.
- **Cách tính:** Khối lượng mua chủ động / tổng khối lượng trong 20 nến, so với mức thường của 200 nến.
- **Cách đọc:** Cao bất thường = phe mua đang sốt ruột.
- **Lưu ý:** Chỉ có với coin có đủ dữ liệu này.
- **Bằng chứng đã đo:** Đoán chiều nến kế tiếp, so với đoán mò: khung 1 giờ đúng 47,9%, 1/48 coin CÓ GIÁ TRỊ, 26/48 coin NGƯỢC; khung 4 giờ đúng 48,8%, 0/48 coin CÓ GIÁ TRỊ, 3/48 coin NGƯỢC; khung 1 ngày đúng 49,0%, 0/45 coin CÓ GIÁ TRỊ, 3/45 coin NGƯỢC.
- **Xem ở:** Trang Chỉ số & xác suất đúng · bot /chiso

## Phái sinh & tâm lý

*Đám đông đang đặt cược thế nào?* Số liệu từ thị trường hợp đồng tương lai, quyền chọn và chỉ số tâm lý. Thường đọc NGƯỢC: đám đông nghiêng hẳn một phía là lúc dễ đảo.

### Funding

- **Xếp hạng:** KHÔNG HƠN MAY RỦI
- **Tên khác:** funding rate, phí qua đêm hợp đồng vĩnh cửu
- **Đo gì:** Người giữ vị thế mua (long) đang phải trả hay được nhận phí - tức đám đông đang nghiêng về phía nào.
- **Cách tính:** Phí trao đổi định kỳ (thường 8 giờ) giữa bên long và bên short trên sàn hợp đồng tương lai. Dương = long trả short.
- **Cách đọc:** Funding dương cao = quá nhiều người đặt cược tăng (dễ bị rũ). Funding ÂM = đám đông nghiêng bán; phần mềm đọc NGƯỢC đám đông.
- **Lưu ý:** Phép đo trên BTC: khi BTC quá bán mà funding âm thì hay bật lại hơn, nhưng mới vài chục lần.
- **Bằng chứng đã đo:** Đoán chiều nến kế tiếp, so với đoán mò: khung 1 giờ đúng 49,1%, 0/44 coin CÓ GIÁ TRỊ, 0/44 coin NGƯỢC; khung 4 giờ đúng 50,3%, 2/44 coin CÓ GIÁ TRỊ, 0/44 coin NGƯỢC; khung 1 ngày đúng 50,5%, 1/35 coin CÓ GIÁ TRỊ, 0/35 coin NGƯỢC.
- **Xem ở:** Trang Bối cảnh, Chỉ số & xác suất đúng · bot /boicanh

### Open interest (OI)

- **Xếp hạng:** CHƯA ĐO
- **Tên khác:** hợp đồng mở
- **Đo gì:** Tổng số hợp đồng tương lai đang mở - tức lượng đòn bẩy đang nằm trong thị trường.
- **Cách tính:** Lấy từ sàn; so thay đổi 24 giờ và 7 ngày.
- **Cách đọc:** OI tăng nhanh cùng giá = tiền đòn bẩy đang đổ vào, biến động sắp tới dễ mạnh (cả hai chiều). OI giảm mạnh = vừa có đợt thanh lý.
- **Lưu ý:** Không cho biết hướng.
- **Bằng chứng đã đo:** Chưa có phép đo trong phần mềm.
- **Xem ở:** Trang Bối cảnh · bot /boicanh

### Tỷ lệ long / short

- **Xếp hạng:** CHƯA ĐO
- **Tên khác:** long-short ratio
- **Đo gì:** Số tài khoản đang đặt cược tăng so với số đặt cược giảm.
- **Cách tính:** Lấy từ sàn; so với 30 ngày gần đây.
- **Cách đọc:** Rất lệch về long = đám đông lạc quan quá mức; thường đọc ngược.
- **Lưu ý:** Đếm theo số tài khoản, không theo số tiền.
- **Bằng chứng đã đo:** Chưa có phép đo trong phần mềm.
- **Xem ở:** Trang Bối cảnh · bot /boicanh

### Sợ hãi – Tham lam

- **Xếp hạng:** CHƯA ĐO
- **Tên khác:** fear & greed index
- **Đo gì:** Tâm lý chung của thị trường coin trên thang 0 (sợ hãi tột độ) đến 100 (tham lam tột độ).
- **Cách tính:** Chỉ số tổng hợp của bên ngoài (biến động, khối lượng, mạng xã hội, độ thống trị BTC…).
- **Cách đọc:** Dưới 25 = sợ hãi tột độ; trên 75 = tham lam tột độ. Dùng để biết đám đông đang ở trạng thái nào.
- **Lưu ý:** Có thể nằm ở vùng cực đoan nhiều tuần.
- **Bằng chứng đã đo:** Chưa có phép đo trong phần mềm.
- **Xem ở:** Trang Bối cảnh · bot /boicanh

### Biến động kỳ vọng BTC (DVOL)

- **Xếp hạng:** CHƯA ĐO
- **Tên khác:** implied volatility, IV
- **Đo gì:** Thị trường quyền chọn đang định giá BTC sẽ dao động bao nhiêu % một năm.
- **Cách tính:** Chỉ số DVOL của sàn Deribit.
- **Cách đọc:** Cao = thị trường chờ biến động lớn (không nói hướng). Thấp kéo dài = yên ắng, thường kết thúc bằng một cú chạy mạnh.
- **Lưu ý:** Chỉ có cho BTC.
- **Bằng chứng đã đo:** Chưa có phép đo riêng; mô hình dự báo có dùng số này.
- **Xem ở:** Trang Bối cảnh · bot /boicanh

## Thị trường chung

*Bối cảnh chung đang thuận hay nghịch?* Những thứ nằm ngoài biểu đồ của riêng một coin: BTC đang làm gì, tiền đang chảy về đâu.

### Độ thống trị BTC

- **Xếp hạng:** CHƯA ĐO
- **Tên khác:** BTC dominance
- **Đo gì:** BTC chiếm bao nhiêu % tổng vốn hóa thị trường coin.
- **Cách tính:** Số liệu bên ngoài, cập nhật tối đa 6 giờ một lần.
- **Cách đọc:** Tăng = tiền đang rút khỏi các coin nhỏ về BTC (thận trọng). Giảm = tiền đang lan sang coin nhỏ.
- **Lưu ý:** Thay đổi chậm.
- **Bằng chứng đã đo:** Chưa có phép đo trong phần mềm.
- **Xem ở:** Trang Bối cảnh · bot /boicanh

### Dòng tiền quỹ ETF Bitcoin (Mỹ)

- **Xếp hạng:** CHƯA ĐO
- **Tên khác:** ETF flow
- **Đo gì:** Các quỹ ETF Bitcoin ở Mỹ đang mua ròng hay bán ròng.
- **Cách tính:** Tổng dòng tiền 7 ngày và 30 ngày, triệu USD.
- **Cách đọc:** Mua ròng đều = có lực cầu từ tổ chức.
- **Lưu ý:** Số liệu trễ 1 ngày làm việc, không có cuối tuần.
- **Bằng chứng đã đo:** Chưa có phép đo trong phần mềm.
- **Xem ở:** Trang Bối cảnh · bot /boicanh

### Mạnh / yếu so với BTC

- **Xếp hạng:** HAY NGƯỢC
- **Tên khác:** relative strength, sức mạnh tương đối
- **Đo gì:** Coin tăng nhiều hơn hay ít hơn BTC trong cùng kỳ.
- **Cách tính:** Lợi suất của coin trừ lợi suất của BTC (7 ngày, 30 ngày).
- **Cách đọc:** Cho biết coin nào đang được tiền chọn.
- **Lưu ý:** Phép đo: lúc BTC quá bán sâu, coin vừa MẠNH hơn BTC lại hồi KÉM hơn coin vừa bị bán mạnh (trái với suy nghĩ thông thường). "Mạnh hơn" không có nghĩa sẽ tiếp tục mạnh.
- **Bằng chứng đã đo:** Khi BTC có RSI 1 giờ dưới 20 (109 lần): nhóm coin mạnh hơn BTC +0,87% sau 24 giờ, nhóm yếu hơn +1,88%; nhóm mạnh chỉ thắng nhóm yếu 33% số lần.
- **Xem ở:** Trang Bối cảnh, Tổng quan (BTC hồi – chọn coin) · bot /boicanh

### BTC biến động từ 2% trong 1 giờ

- **Xếp hạng:** BẰNG CHỨNG YẾU
- **Tên khác:** cú sốc BTC
- **Đo gì:** BTC vừa tăng hoặc rơi mạnh trong 1 giờ.
- **Cách tính:** Thay đổi giá 1 giờ của BTC ≥ +2% hoặc ≤ −2%.
- **Cách đọc:** Sau cả hai trường hợp, các coin có xu hướng tăng nhẹ trong 24 giờ tới.
- **Lưu ý:** Mỗi năm chỉ vài chục đợt nên chưa chắc.
- **Bằng chứng đã đo:** Nến 1 giờ, kiểm trên 2024–nay, đã trừ phí: giữ 24 giờ - 3271 lần, đúng chiều 53,3% (lúc thường 47,8%), trung bình +0,87% mỗi lần, 43/47 coin có lời. Đặt sẵn giá bán +3% trong 24 giờ: có lời 52,8% (lúc thường 45,3%), trung bình +0,09%.
- **Xem ở:** Bot /tinhhuong

## Mốc giá

*Giá đang ở đâu so với đáy / đỉnh gần đây?* Sự việc khách quan: giá vừa thấp nhất / cao nhất trong bao lâu.

### BTC chạm đáy / đỉnh các khung

- **Xếp hạng:** KHÔNG HƠN MAY RỦI
- **Tên khác:** thấp nhất, cao nhất, đáy 30 ngày, đỉnh 1 năm
- **Đo gì:** Giá BTC vừa thấp hơn (cao hơn) mọi mức của 24 giờ, 7 ngày, 30 ngày, 90 ngày hoặc 1 năm trước đó.
- **Cách tính:** So giá thấp nhất / cao nhất của nến 1 giờ vừa đóng với giá thấp nhất / cao nhất của cả khung trước đó. Chỉ tính khung lớn nhất bị chạm.
- **Cách đọc:** Là sự việc khách quan, KHÔNG phải dự đoán đáy. Thủng đáy 30 ngày: một tuần sau giá thường thấp hơn nữa. Vượt đỉnh 1 năm: một tháng sau giá thường cao hơn.
- **Lưu ý:** "Chạm đáy thì mua" không được dữ liệu ủng hộ. Giá thấp nhất tính đến giờ chưa chắc là đáy thật.
- **Bằng chứng đã đo:** BTC, 7 năm, chưa trừ phí: sau khi thủng đáy 30 ngày (89 lần): 7 ngày sau giá cao hơn 46% (lúc thường 53%), trung bình −2,2% (lúc thường +0,9%); sau khi vượt đỉnh 30 ngày (96 lần): 7 ngày sau giá cao hơn 53% (lúc thường 53%), trung bình +0,7% (lúc thường +0,9%); sau khi vượt đỉnh 1 năm (87 lần): 30 ngày sau giá cao hơn 67% (lúc thường 55%), trung bình +12,2% (lúc thường +4,3%). Chạm đáy không phải tín hiệu bật lại.
- **Xem ở:** Bot /daydinh · cảnh báo "BTC chạm đáy / đỉnh các khung"

### Mốc hỗ trợ / kháng cự

- **Xếp hạng:** KHÔNG HƠN MAY RỦI
- **Tên khác:** support, resistance, đáy đỉnh xoay, MA50 MA200
- **Đo gì:** Các mức giá mà thị trường hay nhìn vào: đáy / đỉnh của 24 giờ, 7 ngày, 30 ngày, 90 ngày; MA50, MA200 nến 1 giờ, MA 50 ngày; vùng đỉnh / đáy xoay của 30 ngày qua.
- **Cách tính:** Đáy / đỉnh: giá thấp / cao nhất của khung. Đỉnh (đáy) xoay: nến cao (thấp) nhất trong 12 nến mỗi bên, gom các điểm cách nhau dưới 0,4%, từ 2 lần chạm mới tính. Mốc dưới giá gọi là hỗ trợ, trên giá gọi là kháng cự.
- **Cách đọc:** Dùng làm điểm tham chiếu: mốc cách bao xa, xác suất chạm trong khung là bao nhiêu, có nằm trong biên độ dao động 70% không.
- **Lưu ý:** Phép đo cho thấy đáy / đỉnh các khung KHÔNG cản giá: giá chạm chúng nhiều đúng bằng một mức giá bất kỳ ở cùng khoảng cách. Chỉ MA 50 ngày có cản nhẹ. Đừng coi mốc là "tường".
- **Bằng chứng đã đo:** Kiểm 2024–nay, khung 1 ngày, 49 coin - tỷ lệ chạm thật so với một mức giá bất kỳ cùng khoảng cách: đáy / đỉnh 7 ngày 0,99; đáy / đỉnh 30 ngày 0,97 / 1,01; đáy / đỉnh 90 ngày 0,98 / 1,02; MA 50 ngày 0,90–0,95 (có cản nhẹ).
- **Xem ở:** Trang Vùng giá & mốc · bot /moc btc, /moc eth 4h

## Rủi ro

*Nếu sai thì mất bao nhiêu?* Các con số về mức thua lỗ có thể gặp. Nên xem TRƯỚC khi xem xác suất thắng.

### Rủi ro 1 ngày (mức 90%)

- **Xếp hạng:** KHÁI NIỆM
- **Tên khác:** value at risk, VaR
- **Đo gì:** Trong 1 ngày tới, danh mục có thể mất tối đa bao nhiêu ở 9/10 trường hợp.
- **Cách tính:** Lấy từ mép dưới vùng dự báo 1 ngày của từng coin, nhân với giá trị đang giữ, có tính tương quan giữa các coin.
- **Cách đọc:** Ví dụ "−6%" nghĩa là 9/10 ngày sẽ không lỗ quá 6%; 1/10 ngày CÓ THỂ lỗ hơn thế.
- **Lưu ý:** Không phải mức lỗ tối đa. Cần nhập danh mục ở trang Ra quyết định.
- **Bằng chứng đã đo:** Dựa trên vùng dự báo 90% (được chấm ở trang Sức khỏe mô hình).
- **Xem ở:** Trang Ra quyết định, Công cụ rủi ro · bot /danhmuc · cảnh báo "Rủi ro danh mục vượt ngưỡng"

### 5% lần xấu nhất / 1% lần xấu nhất

- **Xếp hạng:** KHÁI NIỆM
- **Tên khác:** tail risk, phân vị
- **Đo gì:** Trong những lần tình huống xảy ra, 5% (hoặc 1%) lần tệ nhất đã lỗ bao nhiêu.
- **Cách tính:** Xếp mọi kết quả từ xấu đến tốt, lấy mức ở vị trí 5% (1%).
- **Cách đọc:** Cho biết một lần sai có thể đau đến đâu. Ví dụ mua khi RSI dưới 20: trung bình +0,8% nhưng 1% lần xấu nhất lỗ khoảng 15%.
- **Lưu ý:** Quan trọng hơn tỷ lệ thắng khi quyết định bỏ bao nhiêu tiền.
- **Bằng chứng đã đo:** Số đo có trong bảng tra /tinhhuong.
- **Xem ở:** Bot /tinhhuong

### Phí và trượt giá

- **Xếp hạng:** KHÁI NIỆM
- **Tên khác:** fee, slippage
- **Đo gì:** Chi phí của mỗi lần mua rồi bán.
- **Cách tính:** Phần mềm giả định 0,1% mỗi chiều = 0,2% một vòng. Trượt giá (khớp không đúng giá mong muốn) CHƯA được tính.
- **Cách đọc:** Mọi tín hiệu chỉ được vài phần vạn mỗi lần đều thua phí. Đây là lý do không tình huống nào giữ dưới 4 giờ có lời.
- **Lưu ý:** Lúc thị trường hoảng loạn trượt giá có thể lớn hơn cả phí.
- **Bằng chứng đã đo:** Mọi phép đo tình huống đều trừ 0,2%.
- **Xem ở:** Mọi bảng có ghi "sau phí"

## Đọc độ tin cậy

*Con số này tin được đến đâu?* Các thuật ngữ thống kê xuất hiện trên mọi trang. Hiểu nhóm này thì đọc được tất cả các bảng còn lại.

### Xác suất đúng (đúng chiều)

- **Xếp hạng:** KHÁI NIỆM
- **Tên khác:** tỷ lệ đúng, hit rate
- **Đo gì:** Trong các lần chỉ số báo, bao nhiêu % lần giá sau đó đi đúng chiều nó báo.
- **Cách tính:** Báo tăng mà sau N nến giá đóng cao hơn = đúng; báo giảm mà giá thấp hơn = đúng.
- **Cách đọc:** Phải so với "lúc thường / đoán mò" ngay bên cạnh. 54% so với 50% là có ý nghĩa nếu lặp lại hàng nghìn lần; 54% trên 50 lần thì chưa nói được gì.
- **Lưu ý:** Đúng chiều nhiều KHÔNG có nghĩa là có lãi: còn phụ thuộc đúng được bao nhiêu và sai mất bao nhiêu.
- **Xem ở:** Trang Chỉ số & xác suất đúng · bot /chiso

### Lúc thường / đoán mò

- **Xếp hạng:** KHÁI NIỆM
- **Tên khác:** baseline, mức nền
- **Đo gì:** Kết quả nếu vào lệnh bất kỳ lúc nào, không cần tín hiệu gì.
- **Cách tính:** Tính trên mọi nến của cùng coin, cùng giai đoạn, cùng thời gian giữ.
- **Cách đọc:** Mọi con số phải được so với cột này. Trong thị trường tăng, mua bừa cũng thắng nhiều - nên chỉ phần HƠN lúc thường mới là công của tín hiệu.
- **Lưu ý:** Bảng nào không có cột này thì đừng tin.
- **Xem ở:** Mọi bảng thống kê

### Tỷ lệ có lời và lời trung bình mỗi lần

- **Xếp hạng:** KHÁI NIỆM
- **Tên khác:** win rate, kỳ vọng
- **Đo gì:** Hai con số khác nhau: bao nhiêu % lần kết thúc có lời, và tính bình quân mỗi lần được / mất bao nhiêu.
- **Cách tính:** Lời trung bình = tổng lời lỗ của mọi lần chia cho số lần, đã trừ phí.
- **Cách đọc:** Luôn nhìn LỜI TRUNG BÌNH trước. Mua bừa rồi đặt chốt lời +1%: 72% lần có lời nhưng trung bình −0,25% mỗi lần, vì 28% lần còn lại lỗ khoảng −3%.
- **Lưu ý:** Cái bẫy phổ biến nhất: chọn cách có tỷ lệ thắng cao.
- **Xem ở:** Bot /tinhhuong

### Khoảng 95% và số lần

- **Xếp hạng:** KHÁI NIỆM
- **Tên khác:** khoảng tin cậy, cỡ mẫu
- **Đo gì:** Với số lần đã quan sát, tỷ lệ thật có thể nằm trong khoảng nào.
- **Cách tính:** Khoảng Wilson cho tỷ lệ.
- **Cách đọc:** "Đúng 67,7% (khoảng 95%: 50–81%)" trên 31 lần nghĩa là tỷ lệ thật có thể chỉ là 50%. Khoảng càng rộng = càng ít lần = càng chưa chắc.
- **Lưu ý:** Dưới 30 lần: coi như chưa biết. Dưới 100 lần: chỉ là gợi ý.
- **Xem ở:** Bot /theodoi, /daydinh · trang Chỉ số & xác suất đúng

### Nhãn CÓ GIÁ TRỊ / NGƯỢC / ĐẠT / YẾU / MẤT TÁC DỤNG

- **Xếp hạng:** KHÁI NIỆM
- **Tên khác:** nhãn đánh giá
- **Đo gì:** Kết luận ngắn mà phần mềm gắn cho từng chỉ số hoặc tình huống.
- **Cách tính:** CÓ GIÁ TRỊ: ≥ 100 lần, hơn đoán mò có ý nghĩa sau khi hiệu chỉnh vì thử nhiều, và cả hai nửa lịch sử đều hơn. NGƯỢC: như trên nhưng ngược chiều. ĐẠT (tình huống): ở phần kiểm có lời sau phí, hơn lúc thường rõ theo tháng, ≥ 60% coin có lời. YẾU: có lời nhưng chưa chắc khác lúc thường. MẤT TÁC DỤNG: có lời ở phần học, không còn ở phần kiểm.
- **Cách đọc:** CÓ GIÁ TRỊ nói về ĐOÁN ĐÚNG CHIỀU; ĐẠT nói về CÓ LỜI SAU PHÍ. Một chỉ số có thể CÓ GIÁ TRỊ mà tình huống tương ứng vẫn không ĐẠT.
- **Lưu ý:** Nhãn có thể đổi ở lần đo sau.
- **Xem ở:** Trang Chỉ số & xác suất đúng · bot /chiso, /tinhhuong

### Phần học và phần kiểm

- **Xếp hạng:** KHÁI NIỆM
- **Tên khác:** in-sample, out-of-sample, ngoài mẫu
- **Đo gì:** Cách chống tự lừa mình: chọn quy tắc trên một nửa dữ liệu, kiểm trên nửa còn lại.
- **Cách tính:** Phép đo tình huống chọn chiều và thời gian giữ trên dữ liệu trước 2024, rồi chỉ báo kết quả của 2024–nay.
- **Cách đọc:** Chỉ kết quả ở PHẦN KIỂM mới đáng tin. Thử đủ nhiều cách thì thế nào cũng có cách trông đẹp trên dữ liệu đã thấy.
- **Lưu ý:** Vài phép đo (tiêu chí BTC quá bán, mua dần) chưa tách học / kiểm - đã ghi rõ ở từng chỗ.
- **Xem ở:** Bot /tinhhuong · docs\D7_TINH_HUONG.md

### Sổ theo dõi (kết quả thật về sau)

- **Xếp hạng:** KHÁI NIỆM
- **Tên khác:** forward test, paper trading
- **Đo gì:** Tín hiệu được ghi lại TRƯỚC khi biết kết quả, rồi tự chấm khi đến hạn.
- **Cách tính:** Mỗi giờ phần mềm ghi tín hiệu mới và chấm tín hiệu đến hạn bằng giá thật.
- **Cách đọc:** Đây là bằng chứng mạnh nhất, vì không thể chỉnh sửa sau. So số ở đây với số quá khứ để biết quy luật còn đúng không.
- **Lưu ý:** Cần vài tháng mới đủ lần.
- **Xem ở:** Bot /theodoi · trang Chỉ số & xác suất đúng
