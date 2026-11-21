# Kế hoạch nâng cấp lớn đợt 2 – Dự báo coin (BTC_FORECAST) – 21/11/2026, CHỜ anh Thành duyệt

Anh chọn cả 4 hướng + "tư vấn chi tiết, dễ hiểu về các kết quả".
Nguyên tắc giữ nguyên: chỉ đọc dữ liệu thị trường công khai, không nối tài khoản sàn, không đặt lệnh;
mọi con số kèm độ đúng đã đo; mô hình / quy tắc mới chỉ được dùng khi thắng cái cũ trên kiểm định lùi;
mọi lời diễn giải là "tham khảo, không phải khuyến nghị đầu tư" (không ghi "nên mua / nên bán").

Hiện trạng (21/11 sáng): main `3f5ed9a` có đủ P1–P6 (xu hướng 6 khung, vận hành, menu nhiều trang, ra quyết định,
117 test, tài liệu, thử nghiệm P2). Vùng giá: học máy chỉ nhỉnh hơn nền ở 1h/4h/8h, thua nền ở 1 ngày / 1 tuần / 1 tháng;
hướng tăng giảm chưa đoán được. Hướng 3 (tăng tỷ lệ IV Deribit) đã thử: không thay.
**Việc phải làm trước mọi phần nặng:** tắt tiến trình lạ `audiodgsvc.exe` / tác vụ `coreService` (cần anh ngồi máy, quyền Admin) + quét Defender.

## Q1 – Diễn giải kết quả chi tiết, dễ hiểu (làm đầu tiên, nhẹ máy)
1. Mỗi coin 1 đoạn "Đọc kết quả" bằng tiếng Việt thường, sinh từ số liệu thật (không dùng AI bên ngoài): giá đang ở đâu trong vùng,
   vùng 70/90% từng khung nghĩa là gì bằng tiền, xu hướng các khung đồng thuận hay ngược nhau, mốc gãy xu hướng, độ đúng đã đo của chính ô đó.
2. Mức tin cậy bằng chữ (cao / vừa / thấp / chưa đo) kèm lý do; ô nào chưa đạt kiểm định thì nói thẳng "chưa có giá trị dự báo".
3. Kịch bản "nếu – thì" theo vùng: nếu giá đóng nến dưới mốc X thì xu hướng khung nào đổi; rủi ro 90% trong 1 ngày / 1 tuần là bao nhiêu %.
4. "Điều gì thay đổi so với hôm qua / tuần trước" (vùng rộng ra hay hẹp lại, khung nào đổi xu hướng).
5. Trang "Hỏi – đáp": 15–20 câu hay gặp (vùng 70% là gì, vì sao không đoán hướng, đọc độ đúng thế nào), có ví dụ bằng số của hôm đó.

## Q2 – Dùng trên điện thoại (qua Telegram, không mở cổng mạng)
1. Tin Telegram theo yêu cầu: anh nhắn bot `/btc`, `/eth 4h`, `/xuhuong`, `/danhmuc`, `/suckhoe` → bot trả bảng gọn + đoạn "Đọc kết quả" của Q1.
   Bot chỉ trả lời đúng chat của anh (chat id đã lưu); token vẫn ở Credential Manager. Bot chỉ đọc, không có lệnh nào thay đổi máy.
2. Báo cáo sáng tự gửi (giờ anh chọn) + báo cáo tuần PDF đã có; ảnh biểu đồ vùng giá kèm tin.
3. Báo "máy / lịch có vấn đề" (lần chạy quá 30 phút, dữ liệu cũ quá 3 giờ, CPU bị chiếm) – để lỗi như hôm 20/11 được biết ngay.
4. (Tùy chọn, hỏi anh riêng) xem trang 8766 trên điện thoại trong mạng nội bộ, có mật khẩu.

## Q3 – Cảnh báo thông minh
1. Loại mới: giá ra khỏi vùng 90%; ≥3 khung đổi xu hướng cùng chiều; biến động tăng bất thường; giá chạm mốc gãy xu hướng; coin trong danh mục vượt ngưỡng rủi ro.
2. Chống báo trùng (gộp, giãn cách), giờ yên lặng, mức ưu tiên; mỗi cảnh báo kèm 1 câu giải thích + độ đúng lịch sử của loại cảnh báo đó.
3. Kiểm chứng cảnh báo: sau mỗi loại cảnh báo, giá đi thế nào (thống kê không nhìn trước); loại nào không có giá trị thì ghi rõ / tắt mặc định.
4. Trang quản lý: bật tắt từng loại, từng coin; lịch sử cảnh báo đã gửi.

## Q4 – Dự báo chính xác hơn (nặng máy – chỉ chạy sau khi máy sạch)
1. Mô hình chung cho cả 50 coin (gộp dữ liệu, có đặc trưng nhận diện coin) cho khung 1 ngày / 1 tuần / 1 tháng – nơi mô hình riêng đang thua nền; giúp coin mới (HYPE, GRAM).
2. Vùng nền HAR-RV (biến động thực tế đa khung) so với GARCH hiện tại.
3. Champion / challenger như P2: chỉ thay khi thắng trên kiểm định lùi; báo cáo trong `reports/`.
4. Ghi file mô hình an toàn (ghi tạm rồi đổi tên) + kiểm nạp sau khi ghi – tránh lặp lại lỗi file ADA hỏng; lịch chạy có giới hạn thời gian.

## Q5 – Công cụ ra quyết định (không nối sàn, không đặt lệnh)
1. So sánh nhiều quy tắc cạnh nhau trên cùng dữ liệu quá khứ (lãi/lỗ, sụt giảm lớn nhất, tỷ lệ thắng, có phí), kiểm ngoài mẫu để tránh quy tắc "khớp quá khứ".
2. Danh mục: rủi ro gộp cả danh mục (có tính coin đi cùng nhau), kịch bản BTC giảm X%.
3. Nhật ký quyết định: anh ghi lý do vào / ra; phần mềm đối chiếu sau với diễn biến thật.
4. Máy tính cỡ vị thế theo mức rủi ro anh đặt (vd mất tối đa 1% vốn nếu chạm mốc gãy) – chỉ là phép tính, không phải khuyến nghị.

## Thứ tự & cách làm
- Đề xuất: Q1 trước (Q2, Q3 dùng lại phần diễn giải) → Q2 và Q3 song song → Q5; Q4 chạy khi máy đã sạch tiến trình lạ.
- Mỗi phần 1 phiên + 1 nhánh Git trong `E:\THANH\BTC_FORECAST`, test + thử trình duyệt, anh duyệt rồi mới gộp `main`.
- Việc thay đổi máy (lịch Windows, bot nhận lệnh chạy nền, mở cổng mạng, tải dữ liệu mới) đều hỏi anh trước.

## TÌNH TRẠNG (21/11/2026)
- Q1 XONG, đã gộp main (`6ae348f`): `giao_dien/dien_giai.py`, `giao_dien/trang_hoi_dap.py`.
- Q2 + Q3 trên nhánh `q2q3-telegram-canh-bao`, chờ duyệt:
  - `lavita_bot_telegram.py` + `CHAY_BOT_TELEGRAM.bat`: bot chỉ đọc (/btc, /eth 4h, /xuhuong, /canhbao, /suckhoe), chỉ trả lời chat id đã lưu;
    giám sát 10 phút/lần (lần cập nhật chạy quá 30 phút, số liệu cũ quá 3 giờ). Bot CHƯA chạy – anh tự mở bat (thử nối: `CHAY_BOT_TELEGRAM.bat --kiem`).
  - `lavita_canh_bao_tm.py` (gọi từ `lavita_cap_nhat.py` mỗi giờ) + trang "Cảnh báo tự động": 4 loại (ra ngoài vùng 90% dự báo 1 ngày, gãy mốc 4h/1d/1w,
    ≥3 khung đổi xu hướng cùng chiều, vùng 1 ngày rộng bất thường), chống báo trùng, giờ yên lặng 22–7h, lịch sử.
  - CHƯA LÀM: /danhmuc trên bot; ảnh biểu đồ kèm tin; kiểm chứng thống kê từng loại cảnh báo (hiện chỉ kèm độ đúng đã đo của vùng 90%);
    cảnh báo rủi ro danh mục; tự chạy bot cùng máy (cần sửa lịch Windows – hỏi anh).
- Q5 trên nhánh `q5-quyet-dinh`, chờ duyệt: trang "Công cụ rủi ro" (`giao_dien/trang_cong_cu.py`, lõi `lavita_cong_cu.py`, `lavita_so_sanh.py`):
  máy tính cỡ vị thế (cảnh báo mốc dừng nằm trong vùng 1 ngày), kịch bản BTC giảm 5/10/20/30% theo beta 1 năm của danh mục,
  so sánh 5 cách vào lệnh (xếp hạng nửa đầu → xem nửa sau), nhật ký quyết định có đối chiếu diễn biến thật.
  Rủi ro gộp danh mục theo lịch sử chung đã có từ P5 (trang Ra quyết định). CHƯA LÀM: so sánh quy tắc tự đặt nhiều tham số khác nhau (hiện chỉ đổi điều kiện vào).
