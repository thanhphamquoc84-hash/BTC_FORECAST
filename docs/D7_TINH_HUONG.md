# D7 – Sổ tay tình huống khung ngắn (21/11/2026)

Tham khảo, không phải khuyến nghị đầu tư. Kết quả đo trên quá khứ; quá khứ không bảo đảm tương lai. Phần mềm không đặt lệnh.

## Tra cứu ở đâu
- **Bot Telegram `/tinhhuong`**: bảng tra nhanh – tình huống nào đã qua kiểm chứng, giữ bao lâu, tỷ lệ có lời, lời trung bình, lần xấu nhất.
- **Bot `/theodoi`** và trang "Chỉ số & xác suất đúng": kết quả THẬT từ khi bắt đầu theo dõi (ghi lúc tình huống xảy ra, tự chấm sau 24 giờ).
- **Cảnh báo Telegram** loại "RSI cực đoan trên nến 1 giờ": gửi khi một coin trong danh sách top vừa có RSI(14) nến 1 giờ dưới 20 hoặc trên 80.
- **File số liệu đầy đủ (trong Git)**: `thong_ke\tinh_huong.json` – mọi tình huống × 3 khung, phương án chốt lời, phương án mua dần.

## Cách đo
- 22 tình huống cố định (không dò tham số), tính lúc nến ĐÃ ĐÓNG: RSI 20/30/70/80, đóng ngoài dải Bollinger (có tách theo xu hướng ngày),
  nến tăng / giảm rất mạnh, 5 nến cùng màu, khối lượng gấp 3, phá đỉnh / đáy 20 nến, BTC ±2% trong 1 giờ, nến râu dài.
- Mỗi lần chỉ tính lần đầu xuất hiện sau một quãng yên (không chồng lấn). Giá vào = giá đóng nến. Phí 0,2% (vào + ra). Chưa tính trượt giá.
- **Chọn** chiều + thời gian giữ trên dữ liệu trước 2024; **kiểm** trên 2024–nay. Chỉ ghi ĐẠT khi ở phần kiểm: có lời sau phí, hơn "lúc thường"
  (vào bất kỳ lúc nào, cùng thời gian giữ) rõ theo tháng (t ≥ 2), và ≥ 60% số coin có lời.
- Ba khung: 1 giờ (CSDL chính), 15 phút và 5 phút (`data\nen_ngan.sqlite`, tải từ kho công khai data.binance.vision bằng `lavita_tai_nen_ngan.py`).

## Kết quả chính (lần đo 21/11/2026, 47–49 coin)
1. **Không tình huống nào giữ dưới 4 giờ bù được phí**, ở cả 3 khung. Xuống khung ngắn đoán chiều dễ hơn một chút nhưng mỗi lần chỉ được vài phần vạn.
2. **Nến 1 giờ, RSI(14) dưới 20** là tình huống duy nhất ĐẠT khi giữ 24 giờ: 1 589 lần, đúng chiều 56,3% (lúc thường 47,8%), trung bình +0,83% mỗi lần sau phí.
3. **Đặt sẵn giá bán +3% (tối đa 24 giờ)**: ĐẠT với RSI dưới 20 (có lời 63,6%, TB +0,28%) và RSI trên 80 (có lời 61,8%, TB +0,32%); lúc thường có lời 52,7%, TB −0,25%.
4. Mức YẾU (có lời nhưng chưa chắc khác lúc thường): BTC tăng / rơi từ 2% trong 1 giờ, RSI trên 80 khi giữ 24 giờ.
5. 16 tình huống còn lại (Bollinger, phá đỉnh / đáy, khối lượng lớn, RSI 30/70, 5 nến liên tiếp, nến râu dài…) không có lợi thế sau phí.
6. "Nến tăng rất mạnh" đạt ở lần đo đầu nhưng KHÔNG đạt khi đổi cách lấy mẫu không chồng lấn → kết quả mỏng, dễ đổi; chỉ nên tin tình huống đạt ổn định.

## Bài học khi đọc số
- **Tỷ lệ có lời cao chưa chắc là có lãi.** Mua bất kỳ lúc nào, đặt chốt +1%: 72% lần có lời nhưng trung bình −0,25% mỗi lần (28% lần còn lại lỗ trung bình khoảng −3%).
  Đổi mức chốt (1% / 2% / 3%) chỉ đổi tỷ lệ thắng, lời trung bình vẫn ≈ −0,25%.
- **Cắt lỗ −3% / −5%** không cải thiện trung bình trong phép đo này.
- **Chia 3 phần mua dần khi giá giảm** (`lavita_mua_dan.py`): lúc thường vẫn không có lời (chỉ đỡ lỗ vì dùng ít vốn hơn). Khi RSI dưới 20: lời tương đương mua 1 lần
  (+0,9 đến +1,0% trên vốn dự định) nhưng chỉ dùng 54–68% vốn và lần xấu nhất nhẹ hơn; 1% lần xấu nhất vẫn lỗ 11–15%.
  Phép so sánh này làm trên cùng giai đoạn 2024–nay (không tách chọn / kiểm) nên chênh lệch nhỏ giữa các nấc chưa đáng tin.

## Giới hạn
- Giá vào là giá đóng nến, chưa tính trượt giá (lúc RSI dưới 20 thường là lúc trượt giá lớn nhất).
- Phần kiểm chỉ gần 3 năm; đã thử 22 tình huống × 3 khung × nhiều cách thoát nên vài kết quả đạt do may rủi là có thể.
- Danh sách coin là coin lớn hiện nay (coin đã rớt hạng không có mặt).

## Chạy lại
```
.venv\Scripts\python.exe lavita_tinh_huong.py                      (khung 1 giờ)
.venv\Scripts\python.exe lavita_tinh_huong.py --khung 15m --db data\nen_ngan.sqlite --universe data\universe.json
.venv\Scripts\python.exe lavita_tinh_huong.py --khung 5m  --db data\nen_ngan.sqlite --universe data\universe.json
.venv\Scripts\python.exe lavita_tinh_huong.py --chot               (đặt sẵn giá bán trong 24 giờ)
.venv\Scripts\python.exe lavita_mua_dan.py --db data\btc.sqlite    (mua 1 lần so với chia 3)
.venv\Scripts\python.exe lavita_tinh_huong.py --luu-thong-ke       (gộp reports\tinh_huong → thong_ke\tinh_huong.json, in bảng tra)
```
Sau khi đo lại: cập nhật `TH_QK` trong `lavita_theo_doi.py` (số ghi trong cảnh báo) cho khớp, rồi commit `thong_ke\tinh_huong.json`.
