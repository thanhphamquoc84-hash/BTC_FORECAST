# P2 – Dự báo chính xác hơn: kết quả kiểm định lùi (20/11/2026)

Mọi số đo dưới đây là kiểm định lùi theo thời gian (walk-forward): mỗi dự báo chỉ dùng dữ liệu trước thời điểm đó,
huấn luyện lại theo mốc. Chạy trên BẢN CHÉP `data\btc.sqlite` trong worktree, không gọi mạng, không ghi CSDL chính.
"Thắng" = quy tắc champion/challenger trong `btcf/phien_ban.py`.

## Mốc hiện tại (reports\kiem_dinh_lui.json thư mục chính, 1 năm, 8 coin)
| khung | trúng 70% (TB 8 coin) | trúng 90% | ghi chú |
|---|---|---|---|
| 1h | 71,9% | 90,9% | học máy hơn nền 2–6% interval score |
| 1d | 71,7% | 90,5% | |
| 1w | 71,7% | 90,4% | |
| 1m | 65,0% | 85,7% | "hơi hẹp" |
Xác suất tăng: không đạt ở mọi coin × khung (Brier không hơn tỷ lệ gốc). 4h/8h chưa có kiểm định lùi (việc nền đang chạy).

## 1. Hiệu chuẩn vùng thích nghi (conformal cửa sổ trượt) – `btcf/hieu_chuan.py` → KHÔNG dùng (trừ đề xuất nhỏ ở 1h)
Nới/thu vùng theo phân vị sai lệch của các dự báo cũ đã đến hạn (không nhìn trước; test chứng minh).
- **1 tháng, kiểm định lùi 4 năm** (BTC, ETH, SOL, BNB; `reports\p2\goc_1460d`): trúng 72,3/88,2 · 67,4/88,2 · 72,4/92,5 · 67,8/88,9 → cả 4 "XANH".
  Vùng chỉ hẹp trong năm 2026 (BTC 60/78%); 2023–2025 đạt. Tức "1 tháng hơi hẹp" là do giai đoạn 2026, không phải lỗi hệ thống.
  Hiệu chuẩn thích nghi (W = 365/730 ngày, gộp hoặc riêng coin) đều làm độ trúng xa 70/90 hơn và interval score tệ hơn 0–11% → bỏ.
- 1 năm, 8 coin: 1w, 1m xấu đi (IS +5–28%); 1d lẫn lộn; **1h**: độ lệch trúng vùng giảm (vd SOL 73,0/91,6 → 69,2/90,1)
  với interval score +0,0–0,4% → thắng theo quy tắc (b) ở BTC, BNB, ETH, LINK, SOL, XRP 1h và XRP 1d. Lợi ích nhỏ (vùng 1h vốn đã "XANH").

## 2. Dữ liệu phái sinh – `btcf/features_p2.py`
- Phát hiện: CSDL ĐÃ CÓ nhiều năm theo giờ (kho data.binance.vision): OI, long/short tài khoản & tài khoản lớn, taker mua/bán
  cho BTC (từ 09/2020), ETH/SOL/BNB (từ 12/2021), HYPE. Nhưng `features.py` chỉ dùng `oi`, `ls_ratio` (API 30 ngày) → bị bỏ khi huấn luyện.
  Funding đã có từ 2019 (mọi coin). Chưa có: basis (premium index), độ thống trị BTC.
- Thử thêm 9 đặc trưng (thay đổi OI 24h/7 ngày, OI z 30 ngày, taker, L/S, top-L/S, funding z 90 ngày) cho BTC/ETH/SOL/BNB, khung 1h/1d:
  đã đo xong BTC, ETH (SOL/BNB dừng giữa chừng do máy quá tải CPU):
  | coin khung | cũ trúng 70/90 · IS | +phái sinh trúng 70/90 · IS |
  |---|---|---|
  | BTC 1h | 72,0/90,3 · 0,0304 | 71,9/90,0 · 0,0305 (+0,3%) |
  | ETH 1h | 71,6/91,0 · 0,0410 | 72,0/91,5 · 0,0411 (+0,2%) |
  | BTC 1d | 70,4/88,2 · 0,1772 | 70,4/88,8 · 0,1756 (−0,9%) |
  | ETH 1d | 73,2/89,3 · 0,2441 | 72,9/89,3 · 0,2425 (−0,7%) |
  Kết luận: KHÔNG thắng (chênh < 1%, dưới ngưỡng) → không móc vào features.py. Có thể chạy lại khi máy rảnh.
- Không tải gì mới. Nếu muốn thử thêm (cần anh đồng ý): metrics data.binance.vision cho LINK/XRP/STX/ZEC (~7.000 file zip nhỏ ≈ 100 MB tải,
  +≈40 MB sqlite, 1–2 giờ); premium index 1h (basis) Binance fapi 8 coin (~300 lần gọi, ≈20 MB, vài phút). Với kết quả trên, em KHÔNG khuyến nghị.

## 3. Mô hình hướng mới – `lavita_p2_huong.py` → KHÔNG đạt, bỏ
Logistic (đặc trưng xu hướng + phái sinh, co về tỷ lệ gốc) và "theo trạng thái" (MA25 × lợi nhuận 7 ngày × funding cao/thấp),
8 coin × 6 khung, kiểm định lùi 1 năm và 4 năm (`reports\p2\huong_365d.json`, `huong_1460d.json`):
Brier tốt nhất 0,2491 vs tỷ lệ gốc 0,2500 (logistic 4h/8h, 4 năm) – cải thiện ≤ 0,4% < ngưỡng 0,5%; 1/96 ô "đạt" (XRP 1m) – đúng mức may rủi.
→ Tiếp tục chỉ hiện vùng giá, không hiện xác suất tăng.

## 4. Champion / challenger – `btcf/phien_ban.py`, `lavita_p2_champion.py`
- So 2 bộ CSV kiểm định lùi trên cùng mốc dự báo; challenger thắng khi: (a) interval score ≤ 99% và độ lệch trúng vùng không tệ hơn 0,02;
  hoặc (b) độ lệch giảm ≥ 0,01 xuống ≤ 0,03 và interval score ≤ 100,5%. Xác suất tăng: Brier ≤ 99,5% gốc, ECE ≤ 0,05, tốt hơn champion. < 100 mẫu → giữ cũ.
- Sổ `models\<COIN>\phien_ban.json` (champion đang dùng + 50 lần so gần nhất); thay mô hình thì chép bản cũ vào `models\<COIN>\lich_su\` (giữ 5).
  (P3 có bảng `lavita_phien_ban_du_bao` ghi phiên bản theo từng dự báo – bổ sung cho nhau.)
- Đề xuất lịch tuần (CHƯA gắn): Chủ nhật 02:00 – `lavita_kiem_dinh_lui.py` (champion) → `lavita_p2_thu_nghiem.py` (challenger)
  → `lavita_p2_champion.py --ghi_so`; challenger thắng 2 tuần liên tiếp mới thay. Máy hiện tại: ~30 phút/coin cho 1h+1d.

## Lệnh
```
.venv\Scripts\python.exe lavita_p2_thu_nghiem.py --bien_the arc --coin BTCUSDT,ETHUSDT --khung 1h,1d
.venv\Scripts\python.exe lavita_p2_huong.py --coin BTCUSDT,ETHUSDT --ngay 1460
.venv\Scripts\python.exe lavita_p2_champion.py --champion reports --hieu_chuan --cua_so 90 --rieng_coin
.venv\Scripts\python.exe -m unittest tests.test_p2_chinh_xac
```
