# R5 – Dự báo chính xác hơn: HAR-RV và hiệu chuẩn chung (21/11/2026) – THỬ NGHIỆM, chưa thay mô hình

Chạy: `.venv\Scripts\python.exe lavita_r5_thu_nghiem.py` → `reports\r5\ket_qua.json`. Chỉ đọc nến 1 giờ; không sửa mô hình đang chạy.
Kiểm định lùi đi tới 3 năm, 41 coin đủ lịch sử (9 coin mới niêm yết bị loại), mỗi 24 giờ 1 dự báo, 29.000–37.000 dự báo mỗi khung.
Champion = "GARCH + hiệu chuẩn riêng coin" = cách làm vùng NỀN hiện tại (không trộn IV, không học máy).
Thắng / thua theo `btcf/phien_ban.quyet_dinh` (như P2). IS = interval score 70% + 90% so với champion (nhỏ hơn 1 là tốt hơn).

| Khung | Champion trúng 70/90 | GARCH + chung | HAR-RV + riêng | HAR-RV + chung |
|---|---|---|---|---|
| 4 giờ | 67,7 / 87,2 | 69,6 / 89,5 · IS ×0,986 · THẮNG (31/41 coin) | 67,7 / 87,1 · ×1,010 · không | 69,5 / 89,3 · ×0,995 · THẮNG (22/41) |
| 8 giờ | 68,9 / 88,1 | 70,1 / 89,8 · ×0,992 · THẮNG (12/41) | 68,6 / 88,1 · ×1,003 · không | 70,0 / 89,7 · ×0,993 · THẮNG (7/41) |
| 1 ngày | 69,2 / 88,7 | 70,2 / 89,9 · ×0,992 · THẮNG (20/41) | 69,0 / 88,7 · ×0,994 · không | 69,9 / 89,8 · ×0,984 · THẮNG (26/41) |
| 1 tuần | 71,9 / 90,4 | 72,8 / 91,5 · ×0,988 · THẮNG (13/41) | 69,6 / 88,9 · ×0,971 · THẮNG (24/41) | 70,3 / 89,9 · ×0,955 · THẮNG (28/41) |
| 1 tháng | 69,7 / 88,9 | 71,6 / 91,7 · ×0,947 · THẮNG (17/41) | 66,4 / 85,8 · ×0,940 · không (vùng hẹp quá) | 68,2 / 88,1 · ×0,889 · không (trúng thiếu) |

Đọc kết quả:
- **Hiệu chuẩn chung mọi coin** (học phân vị z từ tất cả coin thay vì riêng từng coin) thắng ở cả 5 khung: tỷ lệ trúng sát 70/90 hơn, vùng không rộng hơn.
  Lợi ích chính là ổn định (nhiều mẫu hơn), mức cải thiện interval score nhỏ (0,8–5%). Nó cũng cho coin mới một vùng dùng được ngay.
- **HAR-RV** tự nó chỉ hơn GARCH từ 1 tuần trở lên; kết hợp với hiệu chuẩn chung là tốt nhất ở 1 ngày (−1,6%) và 1 tuần (−4,5%).
- **1 tháng**: HAR-RV cho vùng hẹp hơn 11% nhưng trúng thiếu (68/88) → theo quy tắc là KHÔNG thắng; ở khung này "GARCH + chung" thắng (−5,3%).
- Ứng viên: 4h / 8h / 1 tháng → GARCH + chung; 1 ngày / 1 tuần → HAR-RV + chung.

Giới hạn – vì sao CHƯA thay:
1. Champion ở đây là vùng nền thuần. Mô hình đang chạy còn trộn 50% IV Deribit (BTC, ETH), dùng vùng học máy ở nơi học máy thắng (chủ yếu 1h/4h/8h),
   và hiệu chuẩn theo cách riêng trong `train_horizon`. Phải đưa ứng viên vào `btcf/models.py` rồi chạy lại `lavita_kiem_dinh_lui.py` so với mô hình thật.
2. Mức cải thiện nhỏ; cần thêm bước "thắng 2 lần chạy liên tiếp" như P2 đề xuất trước khi thay.
3. Khung 1 giờ chưa thử (điểm dự báo mỗi 24 giờ không hợp với khung 1 giờ).
Việc tiếp (cần anh duyệt, nặng máy): tích hợp ứng viên vào mô hình nền, kiểm định lùi bằng bộ máy thật cho 10 coin theo dõi, rồi mới quyết định thay.

## R5b – Kiểm định thật trên dự báo của chính mô hình đang dùng (21/11/2026) – CHƯA thay mô hình

Nhánh `r5b-tich-hop`. Chạy: `lavita_kiem_dinh_lui.py --sigma garch|har ... --ra reports\r5b\<kiểu>` rồi `lavita_r5_tich_hop.py` → `reports\r5b\ket_qua.json`.
Kiểm định lùi đi tới 1 năm, 8 coin (BTC, ETH, SOL, BNB, XRP, ZEC, LINK, STX). Champion = mô hình đang chạy (GARCH + học máy + hiệu chuẩn riêng).
IS = interval score 70% + 90% so với champion (nhỏ hơn 1 là tốt hơn). Thắng / thua theo `btcf/phien_ban.quyet_dinh` (cần IS ≤ ×0,99 và trúng không lệch thêm quá 2 điểm).

**A. Hiệu chuẩn chung mọi coin (lớp phủ sau mô hình) – KHÔNG thắng ở khung nào → không đưa vào.**

| Khung | Đang dùng trúng 70/90 | Phân vị z chung (cách R5) | Conformal chung | Conformal riêng (đối chứng) |
|---|---|---|---|---|
| 1 giờ | 71,6 / 90,8 | 69,8 / 89,7 · IS ×1,035 · 0/8 coin | 69,1 / 89,6 · ×1,007 · 1/8 | 69,3 / 89,7 · ×1,010 · 1/8 |
| 1 ngày | 71,8 / 90,2 | 70,7 / 88,7 · ×1,015 · 0/8 | 69,2 / 88,2 · ×1,012 · 0/8 | 68,5 / 87,5 · ×1,021 · 0/8 |
| 1 tuần | 70,4 / 89,7 | 66,3 / 84,8 · ×1,044 · 0/8 | 63,6 / 86,3 · ×1,028 · 0/8 | 66,6 / 88,7 · ×1,024 · 0/8 |
| 1 tháng | 63,9 / 87,3 | 57,5 / 77,2 · ×1,306 · 1/8 | 63,7 / 91,0 · ×1,130 · 0/8 | 65,1 / 93,7 · ×1,132 · 0/8 |

Lý do khác R5: mô hình thật đã tự hiệu chuẩn trong `train_horizon`, nên phủ thêm một lớp chỉ làm vùng lệch đi. Kết quả "thắng cả 5 khung" của R5 là so với vùng nền thuần.

**B. sigma HAR-RV thay GARCH trong mô hình (`cfg.sigma_kieu: har`), so trên cùng mốc dự báo.**

| Khung | GARCH (đang dùng) trúng 70/90 | HAR-RV trúng 70/90 | IS | Coin thắng | Kết luận gộp 8 coin |
|---|---|---|---|---|---|
| 1 ngày (2.920 dự báo) | 71,3 / 90,6 | 71,6 / 90,3 | ×0,991 | 4/8 (BNB, SOL, STX, ZEC) | KHÔNG thắng (thiếu ngưỡng ×0,99 một chút) |
| 1 tuần (2.872 dự báo) | 71,2 / 90,2 | 72,1 / 90,0 | ×0,983 | 4/8 (LINK, STX, XRP, ZEC) | THẮNG |

Đọc kết quả:
- 1 tuần: HAR-RV tốt hơn 1,7% theo interval score, tỷ lệ trúng vẫn sát 70/90 → đạt quy tắc. Nhưng chỉ 4/8 coin tự thắng riêng (BTC, ETH, SOL, BNB không), và mới 1 lần chạy.
- 1 ngày: tốt hơn 0,9%, chưa đủ ngưỡng → giữ GARCH.
- Mức cải thiện nhỏ hơn thử nghiệm R5 (1 tuần −2,9% đến −4,5%) vì mô hình thật đã có hiệu chuẩn và (ít) vùng học máy.
- Khung 4h, 8h, 1h, 1 tháng chưa chạy với HAR-RV (R5 cho thấy HAR-RV không hơn ở khung ngắn; 1 tháng trúng thiếu).

Đề xuất (chờ anh quyết): gộp nhánh (mặc định vẫn `garch`, không đổi dự báo đang chạy). Bật `sigma_kieu: har` cho khung 1 tuần là tùy chọn – theo P2 nên chờ "thắng 2 lần chạy liên tiếp"
(chạy lại sau 2–4 tuần) rồi mới bật. Lưu ý `sigma_kieu` hiện là 1 giá trị cho mọi khung; muốn chỉ bật cho 1 tuần cần thêm cấu hình theo khung (chưa làm).
Tham khảo, không phải khuyến nghị đầu tư.
