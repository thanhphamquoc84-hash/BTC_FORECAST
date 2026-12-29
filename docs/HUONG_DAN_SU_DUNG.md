# Hướng dẫn sử dụng – Dự báo coin (BTC_FORECAST)

Bản 20/11/2026 (P1 xu hướng, P3 vận hành, P4 giao diện nhiều trang, P5 ra quyết định). Phần mềm chạy trên máy anh, dữ liệu nằm trong
`E:\THANH\BTC_FORECAST\data\btc.sqlite`. Không có máy chủ ngoài; chỉ tải giá từ Binance/Deribit… và gửi Telegram.

> Đọc trước: [CACH_HOAT_DONG.md](CACH_HOAT_DONG.md) – phần mềm **không đoán được hướng**, nó đưa ra **vùng giá theo xác suất tại thời điểm hết hạn**.

## 1. Mở giao diện

1. Bấm đúp `CHAY_GIAO_DIEN.bat` (thư mục gốc). Trình duyệt tự mở `http://127.0.0.1:8766`.
2. Cửa sổ đen phải để mở; đóng cửa sổ = tắt giao diện (việc dự báo theo lịch Windows vẫn chạy riêng).
3. Chỉ máy này mở được (nghe 127.0.0.1), không cần đăng nhập.
4. Xem trên điện thoại (cùng Wi-Fi nhà, **chỉ xem**): chạy thêm `XEM_TREN_DIEN_THOAI.bat` (cổng 8767, có mật khẩu) –
   chi tiết và rủi ro ở [P4_GIAO_DIEN.md](P4_GIAO_DIEN.md).

## 2. Các trang (menu bên trái, 12 trang)

Menu có 12 trang; trang gộp nhiều chức năng có dải thẻ ở đầu trang (bảng trang › thẻ: [MUC_LUC.md](MUC_LUC.md) mục 2).
Menu thu gọn bằng nút `‹`; màn hình hẹp dùng nút ☰. Mỗi thẻ có địa chỉ riêng (`#chi-tiet`, `#suc-khoe`…), nút Lùi dùng được.
Nền sáng/tối theo máy hoặc chọn ở cuối menu. Bảng "tôi muốn… thì xem ở đâu": [MUC_LUC.md](MUC_LUC.md).

| Chủ đề | Chức năng (thẻ) | Dùng để |
|---|---|---|
| **Tổng quan** | Tổng quan | Thẻ coin theo dõi + bảng top 50: giá, vùng 70% và 90% cho 6 khung; xác suất tăng (chỉ hiện khi đã qua kiểm định lùi). |
| | Chi tiết coin | Biểu đồ nến, vùng dự báo mới nhất, diễn giải, mạnh/yếu so với BTC. |
| | Báo cáo tuần | Báo cáo 7/30 ngày, in PDF, nút gửi Telegram. |
| **Tín hiệu** | Xu hướng | Trạng thái TĂNG / ĐI NGANG / GIẢM 6 khung, lý do, mốc gãy, ma trận top 50. |
| | Bối cảnh | Tâm lý, funding, open interest, dòng tiền ETF, coin mạnh / yếu so với BTC. |
| | Chỉ số & xác suất đúng | 18 chỉ số đoán đúng bao nhiêu % theo coin × khung × giai đoạn; cuối trang là sổ theo dõi kết quả thật. Bấm tên chỉ số để mở giải thích. |
| | Tình huống & đáy / đỉnh | BTC cách đáy / đỉnh các khung bao xa; bảng 22 tình huống đã kiểm chứng; cách bỏ vốn; vì sao không nhìn tỷ lệ thắng một mình. |
| | Chiến lược theo coin | Quy tắc vào / ra kiểm thử riêng cho từng coin. |
| **Cảnh báo** | Cảnh báo tự động | Bật / tắt từng loại cảnh báo, giờ yên lặng, bản tin sáng, nhật ký đã gửi, kết quả kiểm chứng từng loại. |
| | Cảnh báo tự đặt | Tự đặt ngưỡng giá / % cho từng coin. |
| **Quyết định** | Ra quyết định | Lọc coin, mô phỏng quy tắc trên quá khứ, danh mục tự nhập. |
| | Công cụ rủi ro | Rủi ro 1 ngày của danh mục, cỡ lệnh. |
| **Hệ thống** | Sức khỏe mô hình | Độ trúng thực tế theo thời gian + kiểm định lùi từng coin × khung. Đỏ = nên huấn luyện lại. |
| | Vận hành | Lần chạy theo lịch gần nhất, lỗi liên tiếp, kiểm tra dữ liệu, sao lưu, nhật ký. |
| | Cài đặt / Chạy | Trạng thái gói, token Telegram, lịch Windows, nút chạy lệnh. |
| **Giải thích** | Từ điển chỉ số | Mọi chỉ số xếp theo câu hỏi nó trả lời: đo gì, tính thế nào, đọc thế nào, lưu ý, bằng chứng đã đo. Có ô tìm. |
| | Đọc bảng dự báo | Giải thích các cột của bảng dự báo theo số liệu đang có. |
| | Hỏi – đáp | Câu hỏi thường gặp. |

### Lệnh bot Telegram (chỉ đọc)

| Nhóm | Lệnh |
|---|---|
| Xem nhanh | `/bantin` · `/btc` (hoặc `/eth`, `/sol`…) · `/btc 4h` · `/bieudo btc` |
| Tín hiệu | `/xuhuong` · `/boicanh` · `/daydinh` · `/tinhhuong` |
| Độ tin cậy | `/chiso` · `/chienluoc` · `/theodoi` · `/giaithich rsi` |
| Cảnh báo, danh mục, hệ thống | `/canhbao` · `/danhmuc` · `/suckhoe` |

Gõ `/trogiup` để xem danh sách kèm giải thích; bot có nút bấm sẵn bên dưới ô nhập.

## 3. Cài lần đầu (đã làm trên máy anh – chỉ cần khi cài lại)

1. `deploy\setup_windows.bat` – tạo `.venv`, cài thư viện, kiểm thử, tải lịch sử, huấn luyện, dự báo lần đầu.
2. Trang Cài đặt / Chạy → **Telegram**: dán bot token + chat_id → Lưu → Gửi thử. Token lưu trong Windows Credential Manager
   (mục `LAVITA_DU_BAO_COIN_TELEGRAM`), không nằm trong file nào.
3. Cài đặt / Chạy → **Lịch Windows** → Bật "mỗi giờ" (tạo task `LAVITA_DU_BAO_COIN`, chạy `lavita_cap_nhat.bat` phút 05).
   Muốn chạy cả khi chưa đăng nhập Windows: trang Vận hành → "Chạy cả khi chưa đăng nhập" (Windows hỏi mật khẩu trong cửa sổ lệnh riêng).

## 4. Việc tự động (theo lịch Windows, không cần mở trang)

| Khi nào | Việc |
|---|---|
| Mỗi giờ (phút 05) | Tải giá mới → chấm điểm dự báo đến hạn → dự báo lại mọi coin → xu hướng 6 khung → cảnh báo (phá vùng, đổi xu hướng, BTC hồi, cảnh báo riêng) → kiểm tra dữ liệu → sao lưu CSDL (1 lần/ngày, giữ 7 bản). |
| 07 giờ | Thêm báo cáo ngày gửi Telegram. |
| Chủ nhật 03 giờ | Làm mới top 50 + huấn luyện lại toàn bộ mô hình (20–60 phút). |

Hỏng 2 lần liên tiếp → Telegram báo; hồi phục → báo lại. Nhật ký: `logs\lich.log`, `logs\van_hanh.jsonl`.

## 5. Lệnh tay (cửa sổ lệnh trong thư mục gốc)

```
.venv\Scripts\python.exe run.py forecast      :: cập nhật + dự báo + in báo cáo
.venv\Scripts\python.exe run.py train         :: huấn luyện lại (lâu)
.venv\Scripts\python.exe run.py trend         :: xu hướng watchlist
.venv\Scripts\python.exe lavita_cap_nhat.py   :: chạy đúng 1 lần như lịch
.venv\Scripts\python.exe lavita_kiem_dinh_lui.py   :: kiểm định lùi (walk-forward) → reports\kiem_dinh_lui.json
CHAY_TEST.bat                                 :: chạy toàn bộ kiểm thử (xem mục 7)
```
Đổi coin theo dõi: sửa dòng `watchlist: [...]` trong `config.yaml` (hoặc nút trên trang), rồi chạy `init` + `train` cho coin mới.

## 6. Đọc số cho đúng

- **Vùng 70%**: khoảng 7/10 lần giá **lúc hết hạn** nằm trong vùng. 3/10 lần nằm ngoài là bình thường.
- **Vùng 90%**: 1/10 lần ngoài vùng là bình thường. Ngoài vùng 90% nhiều lần liên tiếp → xem trang Sức khỏe.
- **"tăng ~52% (tần suất lịch sử)"** = mô hình không có kỹ năng đoán hướng ở khung đó; chỉ là tỷ lệ tăng trong quá khứ. Coi như 50/50.
- **"vùng: mô hình nền"** = học máy không thắng mô hình đơn giản (GARCH + phân vị cố định) nên dùng mô hình nền – vẫn hiệu chỉnh đúng tỷ lệ.
- **Xu hướng** mô tả quá khứ đã đóng nến; kiểm chứng P1 cho thấy nó **không báo trước** hướng giá (xem CACH_HOAT_DONG.md).

## 7. Kiểm thử

`CHAY_TEST.bat` (đầy đủ, ~40 phút) hoặc `CHAY_TEST.bat nhanh` (bỏ selftest toàn hệ thống, ~20 phút; máy bận thì lâu hơn).
Chạy hết unittest trong `tests\` + các selftest dữ liệu giả, in bảng **DAT / TRUOT**, log từng bước ở `logs\test_*.log`.
Không cần mạng, không đụng CSDL thật. Nên chạy sau mỗi lần cập nhật mã.

## 8. Khi có sự cố

Xem [XU_LY_SU_CO.md](XU_LY_SU_CO.md). Cấu trúc file và luồng chạy: [KIEN_TRUC.md](KIEN_TRUC.md).
