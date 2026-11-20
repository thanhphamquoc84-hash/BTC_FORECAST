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

## Xem từ điện thoại trong mạng nội bộ (anh Thành chọn "Bật, chỉ xem" 20/11/2026)
Giao diện thường (`CHAY_GIAO_DIEN.bat`, cổng 8766) vẫn chỉ máy này. Xem trên điện thoại = chạy thêm `XEM_TREN_DIEN_THOAI.bat` (cổng riêng 8767):
1. Lần đầu bat hỏi mật khẩu (≥ 10 ký tự, gõ 2 lần; chỉ lưu bản băm PBKDF2 ở `data\mang_noi_bo.json`). Đổi mật khẩu: xóa file đó rồi chạy lại bat.
2. Windows hỏi tường lửa: chỉ tick **Private networks**, không tick Public.
3. Cửa sổ in địa chỉ (vd `http://192.168.1.x:8767/`); điện thoại cùng Wi-Fi nhà mở địa chỉ đó, nhập mật khẩu. Menu bên trên máy tính cũng hiện địa chỉ.
4. Đóng cửa sổ bat = tắt. Muốn tự bật cùng máy: hỏi lại (cần sửa lịch Windows).

Rủi ro:
- HTTP thường, không mã hóa: người cùng mạng Wi-Fi có thể nghe lén mật khẩu / phiên → chỉ dùng mạng nhà tin cậy, không dùng Wi-Fi công cộng.
- Ai có mật khẩu xem được dự báo, cảnh báo, danh sách coin (không xem được token Telegram).
- Mở cổng 8767 trên tường lửa Windows cho mạng Private (thay đổi máy, anh tự bấm cho phép).

Đã giảm rủi ro: từ máy khác **chỉ xem** (mọi lệnh chạy / lịch / Telegram / cài đặt bị chặn); chỉ nhận IP mạng riêng (192.168.x, 10.x, 172.16–31.x);
Host phải là IP / tên máy này (chống DNS rebinding); sai 5 lần khóa IP 15 phút; phiên 12 giờ, cookie HttpOnly + SameSite=Strict.
