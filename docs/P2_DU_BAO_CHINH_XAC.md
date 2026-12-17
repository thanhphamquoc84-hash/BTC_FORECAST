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
  đo đủ 4 coin (SOL, BNB chạy lại 21/11/2026 khi máy rảnh):
  | coin khung | cũ trúng 70/90 · IS | +phái sinh trúng 70/90 · IS |
  |---|---|---|
  | BTC 1h | 72,0/90,3 · 0,0304 | 71,9/90,0 · 0,0305 (+0,3%) |
  | ETH 1h | 71,6/91,0 · 0,0410 | 72,0/91,5 · 0,0411 (+0,2%) |
  | SOL 1h | 73,0/91,6 · 0,0461 | 73,5/91,5 · 0,0461 (0,0%) |
  | BNB 1h | 71,8/91,3 · 0,0318 | 71,6/91,2 · 0,0318 (0,0%) |
  | BTC 1d | 70,4/88,2 · 0,1772 | 70,4/88,8 · 0,1756 (−0,9%) |
  | ETH 1d | 73,2/89,3 · 0,2441 | 72,9/89,3 · 0,2425 (−0,7%) |
  | SOL 1d | 71,2/91,0 · 0,2512 | 71,0/91,2 · 0,2554 (+1,7%) |
  | BNB 1d | 72,0/90,4 · 0,1746 | 71,8/92,3 · 0,1734 (−0,7%) |
  Kết luận: KHÔNG thắng ở ô nào trong 8 ô (1h không đổi; 1d ba coin tốt hơn < 1%, SOL kém 1,7%) → không móc vào features.py.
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

## 5. "Hướng 3" – vùng giá từ IV quyền chọn Deribit (21/11/2026) – `btcf/vung_iv.py`, `lavita_p2_iv.py` → CHƯA thay, có 1 ứng viên (1 tuần)
- **Hiện trạng**: mô hình ĐÃ dùng IV – sigma nền = trộn GARCH 50% + DVOL 50% (`config.yaml` weight_garch / weight_iv). Câu hỏi thật là "tăng tỷ trọng IV có tốt hơn không".
- **Dữ liệu**: DVOL theo giờ BTC, ETH đã có sẵn trong CSDL từ 24/03/2021 đến nay (5,6 năm) → KHÔNG tải gì mới. DVOL là IV kỳ hạn 30 ngày;
  IV ATM theo từng kỳ hạn (8h, 1 ngày, 1 tuần) KHÔNG có lịch sử công khai miễn phí nên không kiểm định lùi được – chưa thử.
- **Cách đo**: walk-forward 26/03/2022 → 20/11/2026 (4,6 năm), học lại GARCH + phân vị z mỗi 30 ngày từ dữ liệu đã đến hạn. Biến thể: trọng số IV 0 / 25 / 50 / 75 / 100%,
  IV thô (không hiệu chuẩn), IV × hệ số c, và "tự chọn" trọng số theo 365 ngày trước đó. Báo cáo đầy đủ: `reports\p2\iv_1700d.json`, `logs\p2_iv_1700d.log`.
- **IV cao hơn biến động thực**: hệ số c (thực / IV) ≈ 0,86 (BTC), 0,93 (ETH). IV thô cho vùng quá rộng ở khung ngắn (1h trúng 85–87% thay vì 70%) → bắt buộc hiệu chuẩn.
- **Kết quả 4,6 năm – interval score so với trộn 50/50 (âm = tốt hơn), trong ngoặc là trúng 70/90 của biến thể đó**:
  | khung | BTC IV 75% | BTC IV 100% | ETH IV 75% | ETH IV 100% |
  |---|---|---|---|---|
  | 1h | +1,4% | +3,7% (69,8/90,5) | +1,0% | +3,3% (71,6/90,6) |
  | 4h | +0,5% | +2,0% | +0,5% | +2,2% |
  | 8h | +0,6% | +1,8% | +0,5% | +2,2% |
  | 1d | +0,1% | +1,0% | 0,0% | +1,1% |
  | 1w | −0,6% (70,0/90,0) | −0,5% (69,0/89,5) | −1,6% (70,9/90,1) | −2,2% (69,8/89,1) |
  | 1m | −1,9% (69,2/86,7) | −3,1% (68,0/86,2) | −1,7% (64,6/85,3) | −2,7% (64,2/84,9) |
- **Đọc kết quả**:
  - 1h → 1 ngày: tăng IV không giúp gì, thuần IV kém 1–4%. Trộn 50/50 hiện tại gần tối ưu. Ở 1h mọi biến thể đều thua champion (học máy) 3–7%.
  - 1 tuần: nghiêng về IV tốt hơn một chút (ETH rõ hơn BTC). So với champion trên 1 năm gần nhất (359 mốc ≈ 52 tuần độc lập – ít):
    BTC IV 75% interval score 0,979 lần, trúng 69,1/89,7 → thắng; ETH IV 100% 0,953 lần, trúng 73,3/90,8 → thắng; biến thể "tự chọn" cũng thắng cả hai.
    Nhưng trộn 50/50 dựng theo cách này cũng đã đạt 0,982 / 0,968 → phần lợi riêng của việc tăng IV chỉ khoảng 0,3–1,5%.
  - 1 tháng: IV làm vùng hẹp hơn 8% và interval score tốt hơn 2–3%, nhưng độ trúng 90% tụt (4,6 năm 85–86%; riêng 1 năm gần nhất chỉ 74–82%) → thua theo quy tắc. KHÔNG dùng: sẽ làm bệnh "1 tháng hơi hẹp" nặng thêm.
  - 4h, 8h: chưa có CSV champion (việc nền thư mục chính chưa xong) nên chỉ so được với trộn 50/50: không biến thể nào hơn.
- **Kết luận champion/challenger**: không thay gì lúc này. Ứng viên duy nhất: khung 1 tuần, tăng trọng số IV lên 75% (BTC, ETH).
  Cần thận trọng vì đã thử 8 biến thể × 6 khung × 2 coin (dễ thắng do may) và mẫu 1 tuần độc lập ít → đề xuất theo dõi thêm qua lịch champion/challenger hằng tuần, thắng lặp lại mới thay.
- Ghi nhận phụ: ở 1 ngày, mô hình nền học phân vị trên toàn bộ lịch sử cho interval score 0,98–0,99 lần champion học máy trong 1 năm gần nhất (BTC, ETH) – đáng kiểm tra riêng, không liên quan IV.

- **Theo dõi ứng viên 1 tuần (anh đồng ý 21/11/2026)** – `lavita_p2_iv_theo_doi.py`: so vùng IV 75% với DỰ BÁO THẬT 1 tuần đã phát hành (bảng `forecasts`, mở chỉ đọc)
  trên cùng mốc, khi dự báo đến hạn – thuần tương lai nên không bị chọn lọc sau khi xem kết quả. Mỗi lần chạy ghi 1 dòng vào `reports/p2/theo_doi_iv_1w.json`.
  Chỉ đề xuất thay khi thắng ở cả BTC và ETH trong ≥ 4 lần ghi hằng tuần liên tiếp VÀ đã có ≥ 8 tuần dự báo đến hạn. Chạy tay mỗi tuần 1 lần (CHƯA gắn lịch Windows).
  Lần đầu 21/11/2026: 10 dự báo thật mỗi coin (từ 19/11), chưa cái nào đến hạn → kết quả đầu tiên sau 26/11; cần ≥ 100 mốc đến hạn mới chấm.

## N1 – Khung 1 tuần chỉ dùng vùng nền (17/12/2026) – ĐÃ ÁP DỤNG

Dự báo thật 1 tuần (27/11–17/12/2026, 50 coin, 21.406 dự báo) trúng 62,2% / 80,2%, thấp hơn cam kết 70 / 90. Chẩn đoán:
- **Phần lớn là do đợt giảm chung** từ 30/11 (BTC −10–13%/tuần): gần như mọi lần trượt ở phía DƯỚI. Dự báo các coin đi cùng nhau
  nên chỉ tương đương 3–4 tuần thị trường. Trên kiểm định lùi 1 năm (R5b, 8 coin, trúng chung 71,2 / 90,2), 22% số cửa sổ 21 ngày
  cũng trúng ≤ 62%, thấp nhất 30% (đầu 02/2026) → không phải dấu hiệu mô hình hỏng. Không nới vùng theo đợt này.
- Đã thử "sàn biến động" (sigma 1 tuần ≥ f × biến động thực 180/365 ngày, f = 0,6–0,9): trên dự báo thật gần như không đổi (62,2 → 63%),
  vì sigma lúc đó không thấp bất thường → không áp dụng.
- **Lỗi thật – vùng học máy ở 1 tuần**: 6/54 coin (có BTC) chọn vùng học máy cho 1 tuần. Vùng này lệch tâm lên ~+0,25 sigma
  (vùng nền −0,05), trúng 44 / 70 trên dự báo thật so với ~62 / 78 nếu dùng vùng nền (tính lại bằng mô hình hiện tại, xấp xỉ);
  kiểm định lùi 1 năm 66 / 86 so với 68 / 86. Phép chọn "học máy tốt hơn 1%" dựa trên ~52 tuần độc lập nên dễ do may.

Thay đổi: `btcf/models.py` – `KHUNG_CHI_NEN = ("1w",)`; `chon_vung_hoc_may` không bao giờ chọn học máy cho khung này, và
`load_model` ép `use_ml_bands = False` cho mô hình 1 tuần đã huấn luyện trước đó (có hiệu lực ngay, không cần huấn luyện lại).
Nhãn dự báo 1 tuần từ nay là `base` / `base+p`. `metrics.json` của 6 coin đó vẫn ghi `ml` đến lần huấn luyện lại Chủ nhật.
Test: `tests/test_n1_vung_1w_nen.py`.

Không làm – cảnh báo "3 tuần gần nhất vùng 1 tuần trúng thấp": trên cả kiểm định lùi và dự báo thật, sau 21 ngày trúng thấp thì
dự báo MỚI lại trúng cao hơn bình thường (lùi 75 / 94, thật 76 / 98), vì lúc dự báo đến hạn thì đợt sập đã qua và GARCH đã nới vùng.
Cảnh báo kiểu đó sẽ bảo "đừng tin" đúng lúc vùng đã ổn.

## Lệnh
```
.venv\Scripts\python.exe lavita_p2_thu_nghiem.py --bien_the arc --coin BTCUSDT,ETHUSDT --khung 1h,1d
.venv\Scripts\python.exe lavita_p2_huong.py --coin BTCUSDT,ETHUSDT --ngay 1460
.venv\Scripts\python.exe lavita_p2_champion.py --champion reports --hieu_chuan --cua_so 90 --rieng_coin
.venv\Scripts\python.exe lavita_p2_iv.py --coin BTCUSDT,ETHUSDT --khung 1h,4h,8h,1d,1w,1m --ngay 1700
.venv\Scripts\python.exe lavita_p2_iv_theo_doi.py --db data/btc.sqlite
.venv\Scripts\python.exe -m unittest tests.test_p2_chinh_xac
```
