# Xử lý sự cố

Chỗ xem đầu tiên: trang **Vận hành** (lần chạy gần nhất, lỗi, kiểm tra dữ liệu) và các file:
`logs\lich.log` (mỗi lần chạy theo lịch), `logs\van_hanh.jsonl` (nhật ký vận hành), `logs\btcf.log` (lệnh run.py),
`data\kiem_du_lieu.json` (kiểm tra dữ liệu gần nhất).

## 1. Lịch Windows không chạy / dự báo không mới

1. Trang Cài đặt / Chạy → Lịch Windows: có task `LAVITA_DU_BAO_COIN` không, "Lần trước", "Kết quả".
   Hoặc trong cửa sổ lệnh: `schtasks /Query /TN LAVITA_DU_BAO_COIN /V /FO LIST`
2. Kết quả `0x0` = chạy xong tốt; `0x1` = `lavita_cap_nhat.py` chạy nhưng có bước lỗi → xem `logs\lich.log` (dòng `LOI`).
3. `logs\lich.log` có "Lan truoc chua xong … bo qua lan nay": còn file khóa `data\lich.khoa`.
   - Đang huấn luyện Chủ nhật (lâu) → bình thường, đợi.
   - Máy bị tắt ngang khi đang chạy → khóa tự hết hạn sau **3 giờ**. Muốn chạy ngay: kiểm tra không còn `python.exe`
     nào chạy `lavita_cap_nhat.py` (Task Manager → Details, cột Command line) rồi xóa `data\lich.khoa`.
4. Không có dòng nào mới trong `logs\lich.log`: Windows không gọi task → xem mục 2 (mã lỗi), máy ngủ/tắt, hoặc task bị tắt
   (Task Scheduler → Task Scheduler Library → `LAVITA_DU_BAO_COIN` → Enable).
5. Chạy tay 1 lần để thấy lỗi ngay: `.venv\Scripts\python.exe lavita_cap_nhat.py`.

## 2. Mã 0x800710E0 trong Task Scheduler

Nghĩa: *"The operator or administrator has refused the request"* – Windows từ chối chạy task. Thường gặp:
- Task đặt **"Run only when user is logged on"** mà lúc đó anh chưa đăng nhập / đã khóa phiên kiểu khác → không chạy.
  Sửa: trang **Vận hành → "Chạy cả khi chưa đăng nhập"**: mở cửa sổ lệnh tạo lại task với
  `/RU <máy\người dùng> /RP *` – Windows hỏi mật khẩu Windows ngay trong cửa sổ đó (phần mềm không lưu mật khẩu).
  Lệnh tương đương (trang hiện sẵn): `schtasks /Create /TN LAVITA_DU_BAO_COIN /TR "\"…\lavita_cap_nhat.bat\"" /SC HOURLY /MO 1 /ST 00:05 /RU "<máy>\<tên>" /RP * /F`
- Điều kiện **"Start the task only if the computer is on AC power"** (laptop chạy pin) → Task Scheduler → task → Conditions → bỏ chọn.
- Lần chạy trước còn treo và cài đặt "Do not start a new instance" → End task trong Task Scheduler, xóa `data\lich.khoa` (mục 1.3).
- Đổi mật khẩu Windows sau khi tạo task "chạy khi chưa đăng nhập" → tạo lại task như trên.

## 3. Thiếu `.venv` (trang báo "chưa có .venv", lệnh báo không tìm thấy python)

- Giao diện chạy được bằng `_python\` (chỉ thư viện chuẩn) nhưng **dự báo, huấn luyện, kiểm định cần `.venv`** (pandas, sklearn, arch).
- Kiểm tra: `E:\THANH\BTC_FORECAST\.venv\Scripts\python.exe -c "import pandas, sklearn, arch"`.
- Tạo lại: chạy `deploy\setup_windows.bat` (tạo `.venv` + `pip install -r requirements.txt`), hoặc:
  ```
  py -3.12 -m venv .venv
  .venv\Scripts\python.exe -m pip install -r requirements.txt
  ```
  Không cần tải lại dữ liệu: `data\btc.sqlite` và `models\` giữ nguyên.
- Chạy test bằng Python khác: đặt biến `LAVITA_COIN_PY=<đường dẫn python có pandas>` trước khi chạy `CHAY_TEST.bat`.

## 4. SQLite bị khóa ("database is locked")

- Nguyên nhân: 2 việc cùng ghi `data\btc.sqlite` (lịch mỗi giờ + bấm "Dự báo"/"Huấn luyện" trên trang cùng lúc; hoặc
  chương trình xem SQLite như DB Browser đang mở file ở chế độ ghi).
- Trang chỉ **đọc** (mở `mode=ro`) nên không gây khóa; btcf chờ tới 60 giây trước khi báo lỗi.
- Xử lý: đóng chương trình xem SQLite; đợi việc nền xong (trang Cài đặt / Chạy → "Việc đang chạy"); chạy lại.
- Khóa mãi không hết: tắt mọi `python.exe` của phần mềm (giao diện + lịch), mở lại. Không xóa file `btc.sqlite-wal` / `-shm`
  khi còn tiến trình đang chạy.
- File hỏng ("database disk image is malformed"): khôi phục bản sao lưu ở mục 6.

## 5. Telegram không nhận tin

1. Trang Cài đặt / Chạy → Telegram → **Gửi thử**. Thông báo lỗi trên trang nói rõ lý do (token sai, chat_id sai, không có mạng).
2. Token lưu trong Windows Credential Manager mục `LAVITA_DU_BAO_COIN_TELEGRAM` (Control Panel → Credential Manager →
   Windows Credentials → Generic). Lưu lại trên trang nếu đổi bot. File `.env` cũ chỉ dùng khi Credential Manager trống.
3. Chưa nhắn tin cho bot lần nào → bot không gửi được; nhắn 1 tin cho bot rồi gửi thử lại. Nhóm: chat_id có dấu `-`.
4. `logs\lich.log` có "Gửi Telegram lỗi": thường là mất mạng tạm thời. Báo cáo ngày không tự gửi lại (bấm "Dự báo + báo cáo"
   trên trang nếu cần). Báo "hỏng 2 lần liên tiếp / hồi phục" của Vận hành thì gửi lại lần sau nếu lần này lỗi.
5. Không thấy cảnh báo trùng là đúng: mỗi cảnh báo (phá vùng, sự kiện, xu hướng, BTC hồi) có khóa trong bảng `alerts_log`.
   Lưu ý: khóa được ghi **kể cả khi gửi Telegram lỗi**, nên cảnh báo bị lỗi gửi sẽ không gửi lại.

## 6. Quay lại bản cũ

**Mã nguồn** (Git, thư mục `E:\THANH\BTC_FORECAST`):
```
git log --oneline -20                 :: xem các bản
git switch -c thu_ban_cu <mã commit>  :: chạy thử bản cũ trên nhánh riêng
git switch main                       :: quay về bản mới
```
Muốn bỏ hẳn 1 lần gộp đã lên `main`: `git revert -m 1 <mã commit gộp>` (tạo commit đảo ngược, không mất lịch sử).
Dữ liệu (`data\`, `models\`, `reports\`, `.venv\`) nằm ngoài Git nên không bị ảnh hưởng.

**CSDL**: bản sao lưu hằng ngày `data\sao_luu\btc_YYYYMMDD.sqlite` (giữ 7 bản). Khôi phục: tắt giao diện + tắt lịch
(trang Cài đặt / Chạy → Tắt tự chạy), đổi tên `data\btc.sqlite` → `btc_hong.sqlite`, chép bản sao lưu thành `data\btc.sqlite`,
bật lại lịch. Các giờ sau bản sao lưu sẽ tự tải lại giá; dự báo trong khoảng đó mất.

**Mô hình**: huấn luyện lại tạo mô hình mới đè lên `models\<COIN>\`. Muốn giữ bản tốt: chép cả thư mục `models\` sang chỗ
khác trước khi huấn luyện. Bảng `lavita_phien_ban_du_bao` ghi mỗi dự báo dùng mô hình huấn luyện lúc nào.

## 7. Kiểm thử báo trượt

- `CHAY_TEST.bat` in bước trượt + 15 dòng cuối log; log đủ ở `logs\test_<bước>.log`.
- `run.py selftest` bước 6 (cảnh báo phá vùng) từng trượt ngẫu nhiên trước bản P6: nguyên nhân là **giờ đồng hồ**, không
  phải dữ liệu – dự báo 1 giờ tạo lúc sinh dữ liệu giả đã hết hạn khi selftest chạy qua mốc giờ tròn tiếp theo
  (huấn luyện 6 khung mất 15–30 phút). Đã sửa trong `btcf/selftest.py` (xem lịch sử Git).
