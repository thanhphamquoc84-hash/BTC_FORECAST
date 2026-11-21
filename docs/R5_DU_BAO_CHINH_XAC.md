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
