---
name: rut-bai-hoc
description: Rút nhận xét sau mỗi báo cáo hoặc nhận định BTC / coin, ghi vào sổ bài học và nâng dần thành quy tắc khi đủ bằng chứng. Dùng sau mỗi lần nhận định coin, khi anh Thành hỏi "rút ra nhận xét", "rút kinh nghiệm", "rút ra chiến lược", "loại báo cáo nào đúng".
---

# Rút bài học

Mục đích: nhận xét chỉ thành quy tắc khi đã được kiểm, không phải vì nghe hợp lý.

## 1. Đọc trước khi làm
```bash
_python/python.exe -X utf8 giao_dien/so_bai_hoc.py
_python/python.exe -X utf8 giao_dien/bao_cao_dinh_ky.py --danh_gia
```
Dùng các quy tắc đã đạt. Không lặp lại điều đã bác bỏ như thể nó đúng.

## 2. Ghi nhận xét mới
Mỗi lần tối đa 2 nhận xét, chỉ ghi điều kiểm được bằng số: điều kiện, kết quả mong đợi, thời hạn. Ví dụ: "OI tăng trên 5% mà giá đi ngang trong 4 giờ thì 24 giờ sau BTC đi quá 3%". Không có gì mới thì không ghi.
```bash
_python/python.exe -X utf8 giao_dien/so_bai_hoc.py --them "NỘI DUNG" "nhật ký #ID"
```
Không ghi vị thế, số dư hay lệnh của anh.

## 3. Kiểm và đổi bậc
Bậc: mới nhận xét → đang theo dõi → thành quy tắc hoặc đã bác bỏ.
- Kiểm được trên nến cũ thì thêm vào `lavita/nghien_cuu/lavita_rut_chien_luoc.py` rồi chạy lại bằng `.venv/Scripts/python.exe`. Chia trước / từ 2025, trừ phí, phải đạt cả hai giai đoạn.
- Không có dữ liệu cũ (OI, long/short) thì đếm từ nhật ký; dưới 30 lần chỉ để "đang theo dõi".
- Thử nhiều biến thể thì nói rõ đã thử bao nhiêu. Không chọn riêng biến thể đẹp nhất.
```bash
_python/python.exe -X utf8 giao_dien/so_bai_hoc.py --bac MÃ theo_doi|quy_tac|bac_bo SỐ_LẦN "LÝ DO KÈM SỐ"
```

## 4. Đưa vào kỹ năng
Khi một bài thành quy tắc, đề nghị anh cho thêm vào skill `nhan-dinh-coin` hoặc báo cáo. Chỉ sửa skill và mã khi anh đồng ý.

## 5. Trả lời
Nêu: điều đã đứng vững, điều bị bác bỏ, điều còn chờ mẫu, kèm số lần kiểm. Quy tắc mô tả quá khứ, không phải lời khuyên mua bán.
