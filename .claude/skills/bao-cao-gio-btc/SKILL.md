---
name: bao-cao-gio-btc
description: Báo cáo giờ cho anh Thành – dòng tiền BTC và các coin mạnh hơn BTC theo 5 khung thời gian. Dùng khi có lời nhắc "Báo cáo mỗi giờ" hoặc anh hỏi "coin nào đang mạnh hơn btc".
---

# Báo cáo giờ

Chạy đúng một lệnh, từ thư mục gốc dự án:
```bash
_python/python.exe giao_dien/manh_hon_btc.py
```
Không tra tin, không sửa mã, không đặt câu hỏi cuối, không khuyên mua bán. Phần nào báo KHÔNG LẤY ĐƯỢC thì nói rõ.

Trả lời theo thứ tự:
1. **Kết luận** 1–2 câu đậm.
2. **Dòng tiền BTC:** long/short đám đông và top trader (nay, 4 giờ, 24 giờ trước); OI và taker 1 / 4 / 24 giờ; funding; sổ lệnh mua / bán; cụm thanh lý (ghi "ước lượng"); ETF 3 phiên và cả tháng; một câu ý nghĩa.
3. **Bảng 5 khung:** BTC đổi, số coin mạnh hơn, 5 coin dẫn đầu.
4. **Coin mạnh hơn ở cả 5 khung:** kèm OI, long/short. Coin không có số thì ghi "không có trong báo cáo". Nêu coin mới vào, rời nhóm, đánh dấu ⚠️ coin tăng sốc (trên 60% trong 7 ngày).

Câu cuối: "Số liệu tham khảo, không phải khuyến nghị đầu tư."

Nhiều lời nhắc dồn lại thì làm một báo cáo với số mới nhất. "Mới vào / rời nhóm" so với lần chạy gần nhất, có thể chỉ cách vài phút: ghi rõ giờ so sánh. Anh nói "dừng báo cáo giờ" thì xóa lịch nhắc (CronList rồi CronDelete).
