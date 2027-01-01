---
name: nhan-dinh-coin
description: Quy trình nhận định / đánh giá một hoặc nhiều coin cho anh Thành trong BTC_FORECAST – phần mềm và Google AI làm độc lập, Claude kiểm nguyên nhân từ bài gốc rồi tổng hợp, ghi nhật ký, xuất infographic và hồ sơ NotebookLM. Dùng khi anh hỏi "nhận định btc", "đánh giá zec", "tình hình coin X hiện tại".
---

# Nhận định coin

Quy tắc chung (dữ liệu, an toàn, trình bày) ở `CLAUDE.md`. Tệp này chỉ ghi cách làm từng bước. Chạy từ thư mục gốc dự án; nhiều coin thì làm lần lượt. `TAM` là thư mục tạm của phiên.

## 1. Phần mềm + Google AI
```bash
_python/python.exe -X utf8 giao_dien/nhan_dinh_coin.py MÃ --ai > TAM/MÃ.json
_python/python.exe -X utf8 .claude/skills/nhan-dinh-coin/in_kq.py TAM/MÃ.json
```
Dòng đầu in ra số ID trong nhật ký. Lệnh này đã gồm: số liệu, nến, Gemini viết độc lập, dò số Gemini, Gemini tra nguyên nhân. Mỗi lần chạy tốn lượt Gemini (khoảng 20 lượt/ngày/model), không chạy lại nếu không cần.

Không gọi lệnh này với `--help` hay để trống mã: nó sẽ nhận định BTC và ghi một dòng thừa vào nhật ký. Muốn chạy thử thì thêm `--khong_luu`.

## 2. Tự kiểm
- **Google AI:** `khong_khop` rỗng chưa có nghĩa là đúng. Gemini có lúc viết số bằng chữ (`khop` = 0) hoặc bỏ sót; đọc lại từng số. Đã gặp: TAO "hai phần trăm trong 24 giờ" (đúng −8,7%), long/short BTC 24 giờ trước 2,03 (đúng 1,63).
- **Nguyên nhân:** mở bài gốc, so giờ đăng với nến 1 giờ. Giờ đăng trong trang thường là UTC, cộng 7 ra giờ Việt Nam. Bài đăng sau khi giá đã chạy không phải bằng chứng gây ra cú chạy đó. Không chắc thì ghi "chưa rõ".
- **Google AI ghi "chưa rõ":** vẫn tìm thêm bằng WebSearch và danh sách tin (`TIN`) trong kết quả.
- **OI:** giá tăng mà OI giảm nghiêng về đóng short; giá giảm mà OI tăng nghiêng về short mới. Đây là suy luận, ghi "nghiêng về".
- **Mẫu nến:** nêu số lần và tỷ lệ đúng; dưới 30 lần thì ghi ít mẫu.
- **Anh quan tâm nhất:** khung 12 giờ, long/short, OI, thanh khoản, ETF.

## 3. Lưu
Viết hai tệp chữ UTF-8 trong `TAM`: tổng hợp (Kết luận, Khung 12 giờ, Dòng tiền, Mốc giá, Rủi ro, chỗ Google AI sai) và kết quả kiểm nguyên nhân.
```bash
_python/python.exe -X utf8 giao_dien/nhan_dinh_coin.py --tong_hop ID TAM/t.txt --gon
_python/python.exe -X utf8 giao_dien/nhan_dinh_coin.py --kiem_nguyen_nhan ID TAM/k.txt --gon
_python/python.exe -X utf8 .claude/skills/nhan-dinh-coin/xuat.py ID
```
Phải lưu tổng hợp trước khi xuất. Gửi tệp HTML bằng SendUserFile, không tự vẽ bố cục khác.

## 4. Trả lời
Tóm tắt ngắn trong chat: kết luận đậm, các khung (có 12 giờ), dòng tiền, mốc giá và kịch bản, nguyên nhân kèm link, chỗ Google AI sai, giờ cần theo dõi. Kết thúc bằng "Số liệu tham khảo, không phải khuyến nghị đầu tư." Nếu lệch với lần nhận định trước thì nói rõ.

## 5. Chấm đúng / sai
Trang Nhận định coin tự chấm sau 24 giờ và 7 ngày. "Lẫn lộn" không chấm. Mỗi coin chỉ tính một lần trong 24 giờ, vì các lần sát nhau là cùng một kết quả. Khi nói về thành tích phải nêu số mẫu.

## 6. Rút bài học
Sau khi trả lời xong phần nhận định, làm theo skill `rut-bai-hoc`: đọc sổ, ghi tối đa 2 nhận xét kiểm được bằng số, không có gì mới thì bỏ qua.
