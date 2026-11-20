# P4 – Giao diện mới (20/11/2026)

## Khung nhiều trang (`giao_dien/khung.py`)
- Menu bên, thu gọn được (nút `‹`, nhớ trong trình duyệt); màn hình hẹp (≤ 760 px): menu trượt bằng nút ☰.
- Nền sáng / tối theo máy, hoặc chọn tay ở cuối menu ("Nền: theo máy → sáng → tối").
- Trang: Tổng quan · Chi tiết coin · Xu hướng (chỗ cắm P1) · Cảnh báo · Sức khỏe mô hình · Vận hành (chỗ cắm P3) · Cài đặt / Chạy · Báo cáo tuần · Ý nghĩa chỉ số.
- Mỗi trang có địa chỉ riêng (`#chi-tiet`, `#suc-khoe`…), nút Lùi của trình duyệt dùng được.
- Giá trực tiếp, cảnh báo 15 giây, tải lại 5 phút chạy ở mọi trang (trước chỉ khi trang coin đang mở).
- Tự nạp module: `trang_coin`, `xu_huong`, `van_hanh` + mọi `giao_dien/trang_*.py`. Hợp đồng `TRANG` ghi ở đầu `khung.py`.
  Module lỗi → trang đó báo lỗi, các trang khác vẫn chạy; JS mỗi module nằm trong `<script>` riêng.
- `trang_coin.py` giữ nguyên API `/api/mr/coin?lenh=...` và mọi id phần tử; chỉ chia HTML thành các `<section>` + khai `trang_con`.

## Báo cáo tuần PDF (`giao_dien/trang_bao_cao_tuan.py`)
- Giá 7 / 30 ngày, dự báo mới nhất (vùng 70% / 90%), độ trúng tuần qua + toàn bộ, sức khỏe mô hình, xu hướng (khi P1 có hàm `bao_cao_tuan_html()` trong `xu_huong.py`).
- In PDF bằng Microsoft Edge có sẵn (chế độ headless) – không cài thêm thư viện. Lưu `reports\bao_cao_tuan\`.
- Nút "Gửi Telegram" (tay) dùng token đã lưu trong Credential Manager. Chưa tự gửi hằng tuần (cần sửa lịch – phần P3).

## Xem từ điện thoại trong mạng nội bộ – ĐÃ CHUẨN BỊ, ĐANG TẮT (chờ anh quyết)
Mặc định chỉ nghe `127.0.0.1` (chỉ máy này). Mã đã có sẵn trong `giao_dien/mang_noi_bo.py`, chỉ bật khi chạy tay:
1. `_python\python.exe giao_dien\khung.py --dat_mat_khau` (≥ 10 ký tự; lưu bản băm PBKDF2 ở `data\mang_noi_bo.json`).
2. `_python\python.exe giao_dien\khung.py --mang_noi_bo` → Windows hỏi mở tường lửa; điện thoại mở `http://<IP máy>:8766/`.

Rủi ro:
- HTTP thường, không mã hóa: người cùng mạng Wi-Fi có thể nghe lén mật khẩu / phiên → chỉ dùng mạng nhà tin cậy, không dùng Wi-Fi công cộng.
- Ai có mật khẩu xem được dự báo, cảnh báo, danh sách coin (không xem được token Telegram).
- Mở cổng 8766 trên tường lửa Windows (thay đổi máy).

Đã giảm rủi ro: từ máy khác **chỉ xem** (mọi lệnh chạy / lịch / Telegram / cài đặt bị chặn); chỉ nhận IP mạng riêng (192.168.x, 10.x, 172.16–31.x);
Host phải là IP / tên máy này (chống DNS rebinding); sai 5 lần khóa IP 15 phút; phiên 12 giờ, cookie HttpOnly + SameSite=Strict.
