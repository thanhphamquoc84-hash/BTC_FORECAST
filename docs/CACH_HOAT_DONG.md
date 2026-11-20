# Cách hoạt động – và giới hạn

## 1. Phần mềm trả lời câu hỏi gì

**"Với xác suất 70% (hoặc 90%), giá lúc hết hạn X (1 giờ … 1 tháng) nằm trong vùng nào?"**

Nó **không** trả lời:
- Giá sẽ lên hay xuống (xem mục 4 – kỹ năng đoán hướng gần như bằng 0 ở đa số khung).
- Giá có chạm mức A **trong lúc** chờ hay không. Vùng là cho **giá tại đúng thời điểm hết hạn** (giá đóng nến 1 giờ kết thúc
  đúng `target_ts`). Trong khoảng giữa, giá có thể ra ngoài vùng rồi quay lại – điều đó không tính là trượt.
  → Không dùng mép vùng 90% làm điểm cắt lỗ/chốt lời như thể "giá không bao giờ chạm".

## 2. Các bước dự báo (mỗi coin, mỗi khung)

1. **Đặc trưng theo giờ** (`btcf/features.py`): lợi nhuận, biến động, RSI, khoảng cách MA, khối lượng, funding, OI, DVOL,
   ETF, on-chain, sự kiện (FOMC/CPI/đáo hạn), và với altcoin thêm đặc trưng của BTC (beta, tương quan). Mỗi dòng có mốc =
   **giờ đóng nến**; dữ liệu phụ ghép "giá trị mới nhất đã biết" (ghép lùi), nên không nhìn trước.
2. **Độ biến động nền σ** (`btcf/models.py`): GARCH(1,1) Student-t trên lợi nhuận giờ, trộn với DVOL (BTC, ETH).
3. **Chuẩn hóa** z = log(giá sau h giờ / giá bây giờ) / σ.
4. **Phân vị 5/15/50/85/95% của z** bằng Gradient Boosting; so với **mô hình nền** (phân vị cố định). Học máy chỉ được dùng
   nếu tốt hơn ≥ 1% trên giai đoạn hiệu chỉnh.
5. **Hiệu chỉnh conformal**: nới/co vùng theo sai số thật của giai đoạn gần nhất để vùng 70% trúng ~70%, 90% trúng ~90%.
   Giữa tập huấn luyện và tập hiệu chỉnh có khoảng trống h giờ để không rò rỉ.
6. **Xác suất tăng**: bộ phân loại, co về tần suất gốc theo hệ số k chọn trên dữ liệu ngoài mẫu; k = 0 nghĩa là "không có ích".
7. **Chấm điểm** (`btcf/forecast.py`): khi tới hạn, lấy giá đóng nến kết thúc đúng `target_ts`, ghi `hit70`, `hit90`,
   `up_correct`, `pinball`. Trang Độ trúng / Sức khỏe đọc các cột này.
8. **Huấn luyện lại** mỗi Chủ nhật; giữa tuần chỉ dự báo bằng mô hình đã lưu (`models\<COIN>\model_<khung>.joblib`).

## 3. Đã kiểm chứng bằng dữ liệu giả có đáp án (P6, `tests\test_p6_loi.py`)

| Kiểm tra | Kết quả mong đợi |
|---|---|
| Giá giả GARCH-t tham số biết trước, kiểm trên 2.500 giờ mô hình chưa thấy | Vùng 70% phủ 64–76%, vùng 90% phủ 86–94% (khung 1h); khung 4h trong sai số rộng hơn. Đã thử 5 hạt giống: 67–74% / 89–92%. |
| Biến động cố định, σ biết trước | σ ước lượng sai < 10%; nửa vùng 70% ≈ 1,04σ, 90% ≈ 1,64σ. |
| Đổi toàn bộ nến + chuỗi phụ **sau** thời điểm t | Đặc trưng, dự báo và xu hướng 6 khung tại ≤ t không đổi (không nhìn trước). |
| Chấm điểm | hit70/hit90/hướng/pinball đúng đáp án tính tay; chưa tới hạn hoặc thiếu nến → chưa chấm; không chấm lại. |

## 4. Giới hạn cần nhớ

- **Không đoán được hướng.** Ở đa số coin/khung, xác suất tăng không tốt hơn tần suất lịch sử, nên trang hiện "~5x% (tần
  suất lịch sử)" hoặc ẩn. Xác suất chỉ hiện khi qua kiểm định lùi (`reports\kiem_dinh_lui.json`).
- **Xu hướng không báo trước.** Kiểm chứng P1 (9 coin, ~7 năm): sau trạng thái TĂNG giá không tăng nhiều hơn bình thường ở
  khung nào; khung 1h/4h còn hơi đảo chiều. Xu hướng là mô tả, không phải tín hiệu.
- **Tỷ lệ trúng là trung bình dài hạn.** Một tuần biến động mạnh có thể trượt nhiều lần liên tiếp; thị trường đổi chế độ
  (tin lớn, sàn sập, niêm yết, hack) thì vùng sẽ hẹp hơn thực tế cho tới khi hiệu chỉnh bắt kịp.
- **Altcoin / coin mới**: ít lịch sử → mô hình nền, khung 1 tháng có thể bị bỏ; tin riêng của coin không có trong dữ liệu.
- **Dữ liệu chậm/thiếu** (mất mạng, Binance lỗi): dự báo dùng nến cuối cùng có; trang Vận hành báo "dữ liệu cũ".
- **Cảnh báo phá vùng** dùng vùng 90% khung 1h và 1 ngày của coin theo dõi, mỗi sự kiện gửi 1 lần.
- Đây là **công cụ hỗ trợ**, không phải lời khuyên đầu tư hay tín hiệu vào lệnh.
