# Kế hoạch nâng cấp lớn – Dự báo coin (BTC_FORECAST) – 20/11/2026, CHỜ anh Thành duyệt

Anh chọn cả 5 hướng + "giải thích chi tiết, thêm xu hướng tăng / giảm theo khung 4h, 8h, 1 ngày…".
Nguyên tắc giữ nguyên: chỉ đọc dữ liệu thị trường công khai, không nối tài khoản sàn, không đặt lệnh;
mọi con số kèm độ đúng đã đo; mô hình / quy tắc mới chỉ được dùng khi thắng cái cũ trên kiểm định lùi;
"tham khảo, không phải khuyến nghị đầu tư".

Hiện trạng (20/11 tối): app riêng cổng 8766; dự báo vùng giá 6 khung (1h, 4h, 8h mới thêm, 1d, 1w, 1m);
kiểm định lùi: vùng 70/90% đúng tỷ lệ ở 1h/1d/1w, 1 tháng hơi hẹp; **xác suất tăng KHÔNG đạt ở mọi coin × khung**
(mô hình chưa đoán được hướng). Có sẵn `btcf/trend.py` (trạng thái TĂNG / ĐI NGANG / GIẢM theo 4 khung, 3 tiêu chí)
và `trendstudy.py` (thống kê sau mỗi trạng thái) nhưng chưa đưa lên trang.

## P1 – Xu hướng đa khung + giải thích chi tiết (làm đầu tiên)
1. Xu hướng 6 khung 1h / 4h / 8h / 1 ngày / 1 tuần / 1 tháng cho mọi coin theo dõi (mở rộng `trend.py`):
   TĂNG / ĐI NGANG / GIẢM + 3 tiêu chí (cấu trúc đỉnh đáy, đường trung bình, động lượng) + mốc gãy xu hướng (giá đóng nến dưới X thì đổi chiều).
2. Kiểm chứng xu hướng (không nhìn trước): sau khi khung ở trạng thái TĂNG, N nến sau giá tăng bao nhiêu % số lần, lãi/lỗ trung bình,
   so với tỷ lệ nền. Trang chỉ ghi "nghiêng tăng / nghiêng giảm" khi chênh lệch có ý nghĩa thống kê; không thì ghi rõ "trạng thái mô tả, chưa có giá trị dự báo".
3. Bảng "Xu hướng & vùng giá" từng coin: mỗi khung 1 dòng – xu hướng, lý do, mốc gãy, vùng 70/90%, độ đúng đã đo; diễn giải tiếng Việt từng ô.
4. Ma trận nhiệt top 50 × 6 khung (màu xu hướng), lọc "đồng thuận tăng ở 4h + 1 ngày + 1 tuần".

## P2 – Dự báo chính xác hơn
1. Dữ liệu mới (công khai, chỉ đọc): funding rate, open interest, basis hợp đồng tương lai, tỷ lệ long/short, khối lượng taker, độ thống trị BTC.
2. Hiệu chuẩn vùng theo kiểu conformal (tự nới / thu vùng theo sai số gần đây) → vùng 1 tháng trúng đúng 70/90%.
3. Mô hình hướng mới (phân loại theo sự kiện, kết hợp xu hướng P1); champion / challenger tự động: chỉ thay khi thắng trên kiểm định lùi.
4. Kiểm định lùi chạy định kỳ (hằng tuần) + lưu lịch sử phiên bản mô hình.

## P3 – Vận hành chắc chắn (kế hoạch cũ GĐ2 mục 5, 6, 8)
1. Kiểm dữ liệu mỗi lần chạy: nến thiếu / lặp / bất thường → ghi và báo.
2. Sao lưu `btc.sqlite` hằng ngày (giữ 7 bản), ghi phiên bản mô hình theo từng dự báo.
3. Lịch chạy cả khi chưa đăng nhập (cần anh tự nhập mật khẩu Windows khi tạo lịch), tự thử lại, báo Telegram khi hỏng 2 lần liên tiếp.
4. Nhật ký có cấu trúc + trang "Lỗi & vận hành", tự xóa sau 30 ngày; đồng hồ "lần chạy gần nhất".

## P4 – Giao diện mới dễ dùng
1. Chia trang có menu: Tổng quan · Chi tiết coin · Xu hướng · Cảnh báo · Sức khỏe mô hình · Vận hành · Ý nghĩa chỉ số.
2. Xem được trên điện thoại trong mạng nội bộ (tùy chọn, có mật khẩu – hỏi anh trước khi mở ra ngoài 127.0.0.1); chế độ tối.
3. Báo cáo tuần PDF (kế hoạch cũ mục 11) + gửi Telegram.

## P5 – Công cụ ra quyết định (không nối sàn, không đặt lệnh)
1. Bộ lọc chọn coin (xu hướng, mạnh/yếu so với BTC, biến động, vùng giá).
2. Mô phỏng quy tắc trên dữ liệu quá khứ: anh đặt quy tắc vào/ra (vd "4h + 1 ngày cùng TĂNG, thoát khi gãy mốc") → lãi/lỗ, sụt giảm lớn nhất, tỷ lệ thắng, có phí.
3. Danh mục tự nhập (coin, giá vốn, số lượng): lãi/lỗ theo giá trực tiếp, rủi ro theo vùng 90% (mất tối đa bao nhiêu với 90% khả năng).

## P6 – Test + tài liệu (kế hoạch cũ GĐ4 mục 13–14) – làm dần trong từng phần.

## Thứ tự & cách làm
- Đề xuất: P1 và P3 làm song song (2 phiên, khác file); sau đó P4 (dựng lại khung giao diện), rồi P2, P5.
- Mỗi phần 1 nhánh Git trong `E:\THANH\BTC_FORECAST`, test + thử trình duyệt, anh duyệt rồi mới gộp `main`.
- Việc thay đổi máy (lịch Windows, mở cổng mạng, tải dữ liệu mới) đều hỏi anh trước.
