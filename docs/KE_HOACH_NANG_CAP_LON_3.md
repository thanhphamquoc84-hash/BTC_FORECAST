# Kế hoạch nâng cấp lớn đợt 3 – Dự báo coin (BTC_FORECAST) – 21/11/2026, CHỜ anh Thành duyệt

Anh chọn cả 4 hướng + "tập trung vào chiến lược mua bán đã được kiểm thử, xác suất thắng cao trong quá khứ, cho từng coin trong top 50".
Nguyên tắc giữ nguyên: chỉ đọc dữ liệu thị trường công khai, không nối tài khoản sàn, không đặt lệnh; mọi con số kèm độ đúng đã đo;
"tham khảo, không phải khuyến nghị đầu tư" – phần mềm trình bày KẾT QUẢ KIỂM THỬ, không ghi "nên mua / nên bán".

Hiện trạng (21/11): main `3414922` có đợt 1 (P1–P6) và đợt 2 (Q1, Q2, Q3, Q5). Bot Telegram chạy nền. Máy vẫn bị tiến trình lạ
`audiodgsvc.exe` chiếm CPU (chờ anh tắt bằng quyền Admin) → việc nặng chạy rất chậm.

## R1 – Chiến lược đã kiểm thử cho từng coin top 50 (trọng tâm, làm đầu tiên)
Điều cần nói thẳng trước: thử nhiều quy tắc trên 50 coin thì CHẮC CHẮN có quy tắc "thắng cao" chỉ do may. Bảng xếp hạng thô sẽ đánh lừa.
Vì vậy "đã kiểm thử" ở đây nghĩa là qua đủ 4 cửa, cửa nào không qua thì ghi rõ:
1. Bộ quy tắc cố định, khai báo trước (khoảng 20–30 quy tắc: 5 cách vào hiện có × vài bộ tham số × vài cách ra có cắt lỗ / chốt lời / giữ tối đa),
   chỉ mua (spot), có phí + trượt giá, khớp lệnh ở nến sau – dùng lại bộ máy `lavita_mo_phong.py` (đã kiểm không nhìn trước).
2. Chọn trên dữ liệu CŨ, chấm trên dữ liệu MỚI: tìm quy tắc tốt nhất của từng coin trên phần đầu lịch sử, rồi chấm trên phần sau mà quy tắc chưa "thấy"
   (đi tới nhiều lượt – walk-forward). Con số hiển thị là kết quả NGOÀI MẪU.
3. So với may rủi: phải hơn ≥ 95% số lần vào lệnh ngẫu nhiên cùng tần suất, sau khi đã hiệu chỉnh vì thử nhiều quy tắc × nhiều coin.
4. Đủ mẫu và ổn định: ≥ 30 lệnh ngoài mẫu; tỷ lệ thắng kèm khoảng tin cậy; không được chỉ thắng ở một giai đoạn; so với "mua rồi giữ".
Kết quả trình bày:
- Trang "Chiến lược theo coin": mỗi coin 1 dòng – quy tắc tốt nhất ngoài mẫu, tỷ lệ thắng (kèm khoảng tin cậy), lãi/lỗ trung bình mỗi lệnh,
  sụt giảm lớn nhất, số lệnh, hơn may rủi bao nhiêu, nhãn: ĐẠT / CHƯA ĐỦ BẰNG CHỨNG / KHÔNG ĐẠT. Coin không có quy tắc nào đạt thì ghi đúng như vậy.
- Lưu ý "tỷ lệ thắng cao" không đủ: quy tắc thắng 80% lần nhưng mỗi lần thua mất gấp 5 lần thắng vẫn lỗ → luôn hiện kèm kỳ vọng mỗi lệnh.
- Tín hiệu hiện tại: quy tắc ĐẠT nào đang ở trạng thái "điều kiện vào thỏa" → ghi ở trang + (tùy chọn) báo Telegram, kèm kết quả kiểm thử của chính quy tắc đó.
- Theo dõi tiến về sau: mỗi tín hiệu được ghi lại và tự chấm khi đến hạn → sau vài tháng có "kết quả thật" so với kết quả kiểm thử; quy tắc tụt thì tự hạ nhãn.
- Khả năng thực tế: nhiều coin (kể cả BTC trong lần thử 21/11) sẽ ra "không quy tắc nào đạt". Đó là kết quả trung thực, không phải lỗi.
Tính toán: 50 coin × ~25 quy tắc × ngẫu nhiên – chạy nền, lưu `reports/chien_luoc/`; chạy lại hằng tuần. Máy đang chậm nên lượt đầu có thể mất nhiều giờ.

## R2 – Hoàn thiện phần còn dở của đợt 2
1. Bot: `/danhmuc`, `/chienluoc` (R1), ảnh biểu đồ vùng giá kèm tin.
2. Đo độ đúng lịch sử từng loại cảnh báo tự động (sau cảnh báo, giá đi thế nào – không nhìn trước); loại không có giá trị thì tắt mặc định.
3. Cảnh báo rủi ro danh mục (vượt ngưỡng mất X% theo vùng 90%).
4. So sánh quy tắc tự đặt nhiều tham số (hiện chỉ đổi điều kiện vào).

## R3 – Bối cảnh thị trường (cần tải thêm dữ liệu công khai, chỉ đọc)
Trang "Bối cảnh": độ thống trị BTC, funding, open interest, chỉ số sợ hãi – tham lam, coin mạnh / yếu so với BTC; mỗi chỉ số 1 câu diễn giải +
"đang ở mức nào so với 1 năm qua". P2 đã đo: dữ liệu phái sinh CHƯA đủ bằng chứng cải thiện dự báo → trang này chỉ là bối cảnh, không đưa vào mô hình.

## R4 – Tự chạy, tự hồi phục (thay đổi máy – từng việc hỏi anh trước)
1. Bot và giao diện tự bật khi đăng nhập Windows; tự bật lại khi chết (tác vụ lịch Windows mới).
2. Lần cập nhật có giới hạn thời gian (quá hạn thì dừng, ghi lỗi, báo Telegram) – tránh treo 10 giờ như 20/11.
3. Ghi file mô hình an toàn (ghi tạm rồi đổi tên, nạp thử sau khi ghi) – tránh lặp lại lỗi file ADA hỏng.

## R5 – Dự báo chính xác hơn (= Q4 đợt 2, nặng máy)
Mô hình chung 50 coin cho khung 1 ngày / 1 tuần / 1 tháng; vùng nền HAR-RV; champion / challenger – chỉ thay khi thắng trên kiểm định lùi.

## Thứ tự & cách làm
- Đề xuất: R1 trước (trọng tâm anh nêu) → R4 mục 2–3 (không cần sửa lịch) → R2 → R3 → R5; R4 mục 1 khi anh đồng ý sửa lịch Windows.
- Mỗi phần 1 nhánh Git, test + thử trình duyệt, anh duyệt rồi mới gộp `main`.
- Nên tắt tiến trình lạ trước R1 và R5: với máy hiện tại hai phần này chạy rất chậm.

## TÌNH TRẠNG (21/11/2026)
- R3 + R4 (mục 2, 3) trên nhánh `r3r4-boi-canh-tu-chay`, chờ duyệt:
  - R3: `lavita_boi_canh.py` + trang "Bối cảnh" (`giao_dien/trang_boi_canh.py`) + lệnh bot `/boicanh`. Funding, open interest, long/short, DVOL, ETF, mạnh/yếu so với BTC
    lấy từ dữ liệu đã có; tải thêm 2 chỉ số (sợ hãi – tham lam từ alternative.me, độ thống trị BTC từ CoinGecko), tối đa 6 giờ 1 lần, trong lần cập nhật theo lịch.
    Độ thống trị BTC chỉ có giá trị hiện tại → lịch sử tự tích lũy từ 21/11.
  - R4 mục 2: lần cập nhật tự dừng khi quá 170 phút (ghi lỗi, gỡ khóa; Telegram khi hỏng 2 lần liên tiếp). Mục 3: file mô hình ghi tạm → nạp thử → đổi tên;
    file hỏng chỉ mất khung đó, không mất cả coin.
  - R4 mục 1 (tự bật bot + giao diện cùng máy) CHƯA làm – cần thêm tác vụ vào lịch Windows, chờ anh đồng ý.
- Việc cũ thấy lại: lệnh `lich_xem` của trang coin thỉnh thoảng trả lỗi 400 (đọc lịch Windows) – chưa tìm nguyên nhân.
- 21/11 08:32 – R3 + R4 ĐÃ GỘP main. R4 mục 1 XONG (anh đồng ý): tác vụ lịch Windows `LAVITA_COIN_TU_BAT` (quyền người dùng thường, 10 phút 1 lần,
  `.venv\Scripts\pythonw.exe lavita_tu_bat.py`): giao diện 8766 hoặc bot chết thì bật lại; nhật ký `logs\tu_bat.log`. Đã thử: tắt bot → tự bật lại.
  Chỉ chạy khi anh đang đăng nhập Windows. Gỡ: xóa tác vụ đó trong Task Scheduler. Muốn tắt hẳn bot / giao diện thì phải tắt tác vụ trước, không thì 10 phút sau tự bật lại.
- R1 trên nhánh `r1-chien-luoc`, chờ duyệt: `lavita_chien_luoc.py` (27 quy tắc cố định, đi tới 365 ngày chọn → 90 ngày chấm, 500 lần ngẫu nhiên, hiệu chỉnh
  Benjamini-Hochberg 10%), trang "Chiến lược theo coin", lệnh bot `/chienluoc`, tự chạy lại Chủ nhật 05 giờ. Kết quả 21/11 (`reports\chien_luoc\ket_qua.json`):
  ĐẠT 0 · chưa đủ bằng chứng 6 (DOGE, ENA, ETC, NEAR, POL, QNT) · không đạt 34 · không đủ dữ liệu 10.
  CHƯA LÀM: theo dõi tín hiệu về sau và tự chấm (chỉ có ý nghĩa khi có quy tắc ĐẠT); báo Telegram khi quy tắc ĐẠT thỏa điều kiện vào.
- R1 ĐÃ GỘP main (`4577a71`). R2 trên nhánh `r2-hoan-thien`, chờ duyệt:
  - Bot: `/danhmuc` (giá trị, lãi/lỗ, rủi ro 1 ngày, nếu BTC giảm 10/20%), `/bieudo btc` (ảnh PNG giá 7 ngày + vùng dự báo, `lavita_bieu_do.py`).
  - `lavita_canh_bao_kc.py` → `reports\canh_bao_kiem_chung.json`: sau cảnh báo ra dưới / trên vùng 90% và vùng rộng, 24 giờ sau giá đi thế nào (vùng thay thế từ biến động 90 ngày,
    vì lịch sử dự báo thật còn ngắn); câu kiểm chứng gắn vào tin cảnh báo + bảng ở trang Cảnh báo tự động; tự đo lại Chủ nhật 05 giờ.
    Kết quả 21/11: ra DƯỚI vùng 90% → 24 giờ sau tăng nhiều hơn bình thường rõ ở 18/48 coin; ra TRÊN → không khác bình thường (45/48); vùng rộng → biến động sau đó lớn hơn ở 39/48 coin.
  - Cảnh báo "Rủi ro danh mục vượt ngưỡng" (ngưỡng % đặt ở trang Cảnh báo tự động, mặc định 10%).
  - Trang Công cụ rủi ro: so sánh 2–5 quy tắc tự đặt (tham số riêng).
  - CHƯA LÀM: kiểm chứng riêng cho gãy mốc / nhiều khung đổi xu hướng (dùng kiểm chứng của trang Xu hướng).
- R2 ĐÃ GỘP main (`57e27e2`). R5 trên nhánh `r5-chinh-xac`, chờ duyệt: `lavita_r5_thu_nghiem.py` + `docs/R5_DU_BAO_CHINH_XAC.md` + `reports\r5\ket_qua.json`.
  Thử nghiệm 41 coin × 3 năm: hiệu chuẩn chung mọi coin thắng ở cả 5 khung; HAR-RV + chung tốt nhất ở 1 ngày, 1 tuần. CHƯA thay mô hình đang chạy
  (champion trong thử nghiệm là vùng nền thuần; cần tích hợp + kiểm định lùi bằng bộ máy thật trước).
- 21/11 11:50 – R5 ĐÃ GỘP main (`11b13a7`). R5b trên nhánh `r5b-tich-hop`, chờ duyệt (chi tiết `docs/R5_DU_BAO_CHINH_XAC.md` mục R5b; `reports\r5b\ket_qua.json`):
  kiểm định lùi thật 1 năm, 8 coin. Hiệu chuẩn chung mọi coin KHÔNG thắng ở 1h / 1 ngày / 1 tuần / 1 tháng (IS ×1,007 – ×1,306) → không đưa vào.
  HAR-RV thay GARCH: 1 tuần THẮNG (IS ×0,983, 4/8 coin), 1 ngày không (×0,991). Mặc định vẫn `sigma_kieu: garch`; CHƯA bật HAR-RV (chờ anh quyết, nên chờ thắng lần chạy thứ 2;
  bật riêng khung 1 tuần cần thêm cấu hình theo khung).
