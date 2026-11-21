# D0 – Chỉ số nào đoán đúng xu hướng (đợt 4, 21/11/2026)

Tham khảo, không phải khuyến nghị đầu tư. Kết quả đo trên quá khứ; quá khứ không bảo đảm tương lai.

## Dùng ở đâu
- Trang **"Chỉ số & xác suất đúng"** (menu bên trái): chọn coin, khung (1 giờ … 1 tuần), tầm (1 nến tới / dài hơn).
  Có 4 khối: Nhận định bằng câu thường · bảng Từng chỉ số (nhãn, đang báo gì, đúng bao nhiêu %, đoán mò bao nhiêu %) ·
  bảng Nhóm chỉ số theo giai đoạn (từng năm, BTC tăng mạnh / đi ngang / giảm mạnh) · Toàn thị trường.
- Bot Telegram: `/chiso` (toàn thị trường, mỗi khung 1 dòng) · `/chiso btc` · `/chiso eth 4h`.
- Tự đo lại Chủ nhật 05 giờ (trong lần cập nhật có sẵn); "chỉ số đang báo gì" cập nhật mỗi giờ. Đo tay: nút "Đo lại" trên trang
  hoặc `.venv\Scripts\python.exe lavita_chi_so.py` (khoảng 3 phút cho 50 coin, không gọi mạng).
- File: `lavita_chi_so.py`, `giao_dien/trang_chi_so.py`, kết quả ở `reports\chi_so\` (`tong_hop.json`, `hien_tai.json`, `coin\<MÃ>.json`).

## Cách đo (không nhìn trước)
- 18 chỉ số, tham số cố định (không dò cho đẹp), 5 nhóm + 1 dòng tổng hợp:
  **Theo xu hướng** (giá/MA50, MA20/MA50, MACD, phá đỉnh–đáy 20 nến, cấu trúc đỉnh–đáy, ADX+DI) · **Động lượng** (lợi nhuận 25 nến, RSI 50, Stochastic) ·
  **Đảo chiều** (RSI quá mua/quá bán, dải Bollinger, giá xa MA bất thường, phân kỳ RSI) · **Khối lượng** (OBV, nến khối lượng lớn, tỷ lệ mua chủ động) ·
  **Phái sinh** (funding bất thường, đọc ngược đám đông) · **Tổng hợp** (trạng thái xu hướng 3 tiêu chí của trang Xu hướng).
- Tại mỗi nến ĐÃ ĐÓNG, chỉ số báo tăng / báo giảm / không báo. "Đúng" = báo tăng rồi giá đóng N nến sau cao hơn, hoặc báo giảm rồi thấp hơn.
  Mẫu không chồng lấn. N = 1 nến và N dài hơn (1h→24h, 4h→1 ngày, 8h→3 ngày, 1 ngày→1 tuần, 1 tuần→4 tuần).
- So với **đoán mò**: nếu báo cùng số lần tăng / giảm mà không biết gì thì đúng bao nhiêu % (theo tỷ lệ giá tăng / giảm của chính coin đó, trong chính giai đoạn đó).
  Chỉ số "luôn báo tăng" trong thị trường tăng nhờ vậy KHÔNG được tính là giỏi.
- Nhãn **CÓ GIÁ TRỊ**: ≥ 100 lần báo; hơn đoán mò có ý nghĩa sau hiệu chỉnh Benjamini-Hochberg 10% trên toàn bộ phép thử (mọi coin × khung × tầm × chỉ số);
  cả hai nửa lịch sử đều hơn. **NGƯỢC**: như trên nhưng ngược chiều. Còn lại: chưa đủ bằng chứng / không hơn may rủi / ít mẫu.
- Nhóm theo giai đoạn: điểm nhóm = trung bình "hơn đoán mò" của các chỉ số trong nhóm. Với 1 coin chỉ gọi là "rõ" khi z trung bình của nhóm ≥ 2;
  toàn thị trường chỉ gọi là "rõ" khi ≥ 2/3 số coin cùng chiều.

## Kết quả lần đo 21/11/2026 (48 coin có đủ lịch sử, 5 993 phép thử đủ mẫu)
Có giá trị 313 · ngược 1 009 · chưa đủ bằng chứng 334 · không hơn may rủi 4 337 · ít mẫu 1 644.

| Khung (1 nến tới) | Nhóm hơn đoán mò | Nhóm hay ngược | Ổn định qua các năm |
|---|---|---|---|
| 1 giờ | Đảo chiều: 48/48 coin, trung vị +3,6 điểm % | Động lượng, Theo xu hướng, Khối lượng, Tổng hợp (≥ 47/48 coin) | Đảo chiều 8/8 năm |
| 4 giờ | Đảo chiều 47/48 (+3,0) · Phái sinh 37/44 (+1,0) | như trên | Đảo chiều 8/8 năm |
| 8 giờ | Đảo chiều 45/48 (+3,0) · Phái sinh 38/44 (+1,6) | như trên | Đảo chiều 7/7 năm |
| 1 ngày | Đảo chiều 43/46 (+3,9) · Phái sinh 29/43 (+1,1) | Khối lượng, Theo xu hướng, Động lượng, Tổng hợp | Đảo chiều 6/7 năm |
| 1 tuần | không nhóm nào | Khối lượng 19/25 (−1,7) | không nhóm nào |

Chỉ số nổi bật (số coin đạt CÓ GIÁ TRỊ / số coin đủ mẫu, tỷ lệ đúng trung vị):
- 1 giờ: dải Bollinger 43/48 (đúng 54,1%) · RSI quá mua/quá bán 42/47 (53,9%) · giá xa MA 38/48 (52,5%). Hay ngược: phá đỉnh–đáy 20 nến 40/48 coin (đúng 43,5%).
- 4 giờ: Bollinger 28/48 · RSI quá mua/quá bán 27/46 · giá xa MA 21/46 (đúng ~53–54%). Hay ngược: phá đỉnh–đáy 24/47, RSI 50: 34/48.
- 1 ngày: Bollinger 9/36 · RSI quá mua/quá bán 3/34 (đúng ~54%) – ít coin đạt vì ít mẫu.
- Tầm dài hơn (1 ngày → 1 tuần; 1 tuần → 4 tuần): KHÔNG chỉ số nào đạt CÓ GIÁ TRỊ.

## Nhận định rút ra
1. Trong dữ liệu 2019–2026, ở khung ngắn (1 giờ → 1 ngày) các chỉ số **đảo chiều** (giá đi quá xa thì hay bật lại) mới là nhóm đoán được chiều của nến kế tiếp,
   và điều này đúng ở cả khi BTC tăng mạnh, đi ngang lẫn giảm mạnh, lặp lại qua hầu hết các năm.
2. Các chỉ số **theo xu hướng / động lượng / khối lượng** – kể cả "trạng thái xu hướng 3 tiêu chí" của trang Xu hướng – ở tầm 1 nến tới lại đúng ÍT hơn đoán mò
   (báo tăng thì nến sau hay giảm nhẹ). Chúng mô tả xu hướng đang có, không dự đoán được nến kế tiếp.
3. Mức hơn chỉ vài điểm % (đúng ~53–55% so với 50%). **Chưa tính phí và trượt giá**; giá vào giả định là giá đóng nến. Chưa chắc đủ để có lãi –
   trang Chiến lược (R1) đã kiểm thử cả quy tắc "ra ngoài vùng dưới" tương tự và chưa coin nào ĐẠT.
4. Ở khung 1 tuần và các tầm dài hơn: chưa có bằng chứng chỉ số nào đoán được xu hướng.

## Chưa kiểm thử thật / giới hạn
- "Chỉ số đang báo gì" mỗi giờ mới chạy bằng test và bản thử; sau khi gộp main cần 1 lần cập nhật theo lịch để xác nhận.
- Tín hiệu liên tiếp nhau có tương quan (nhất là chỉ số "trạng thái" báo ở mọi nến) → khoảng tin cậy hơi lạc quan; đã bù bằng điều kiện 2 nửa lịch sử và hiệu chỉnh nhiều phép thử.
- Funding chỉ có ở coin có hợp đồng tương lai; coin mới niêm yết có ít khung.
- Chưa theo dõi về sau (ghi tín hiệu hôm nay, chấm khi đến hạn) – thuộc phần D1.
