# Kế hoạch nâng cấp lớn đợt 4 – Dự báo coin (BTC_FORECAST) – 21/11/2026

Anh Thành chọn (21/11): trọng tâm mới **D0 – xác suất đúng của các chỉ số xu hướng**, cùng D1, D2, D3, D4, D5. Không làm D6 (danh mục & rủi ro mở rộng).
Nguyên tắc giữ nguyên: chỉ đọc dữ liệu công khai đã tải, không nối sàn, không đặt lệnh, không số liệu giả, không viết "nên mua / nên bán",
luôn ghi "tham khảo, không phải khuyến nghị đầu tư". Mỗi phần 1 nhánh Git, có test, anh nói "gộp" mới gộp main. Không thay mô hình đang chạy.
Các nhánh xếp chồng theo thứ tự làm (gộp `--ff-only` lần lượt). Worktree làm việc: `E:\THANH\BTC_FORECAST_D4`.

## D0 – Chỉ số nào đoán đúng xu hướng (TRỌNG TÂM, làm đầu tiên) – nhánh `d4-0-chi-so`
Câu hỏi của anh: mỗi chỉ số báo "tăng" / "giảm" thì đúng bao nhiêu %; trong từng giai đoạn trước, NHÓM chỉ số nào dự đoán được xu hướng.
1. Bộ chỉ số cố định (không dò tham số), mỗi chỉ số tại mỗi nến ĐÃ ĐÓNG cho 1 tín hiệu: báo tăng / báo giảm / không báo. 5 nhóm:
   - **Theo xu hướng**: giá so với MA50 · MA20 cắt MA50 · MACD · phá đỉnh / đáy 20 nến · cấu trúc đỉnh – đáy · ADX + DI.
   - **Động lượng**: lợi nhuận nửa MA (ngoài vùng nhiễu) · RSI trên / dưới 50 · Stochastic.
   - **Đảo chiều**: RSI quá mua / quá bán · chạm dải Bollinger · giá xa MA bất thường · phân kỳ RSI.
   - **Khối lượng**: OBV so với trung bình · nến khối lượng lớn · tỷ lệ mua chủ động.
   - **Phái sinh** (coin có dữ liệu): funding cao / thấp bất thường (ngược chiều đám đông).
   - Thêm 1 dòng **Tổng hợp** = trạng thái xu hướng 3 tiêu chí đang dùng ở trang Xu hướng.
2. Chấm không nhìn trước, mỗi coin × khung (1h, 4h, 8h, 1 ngày, 1 tuần) × 2 tầm (1 nến sau; tầm dài hơn của khung đó), mẫu không chồng lấn:
   xác suất đúng khi báo tăng, khi báo giảm, chung; so với **tỷ lệ nền** (giá vốn tăng bao nhiêu % số lần); khoảng tin cậy 95%; số mẫu.
3. Giai đoạn: (a) từng năm; (b) theo bối cảnh BTC lúc đó – BTC đang tăng mạnh / giảm mạnh / đi ngang (lợi nhuận 90 ngày của BTC, biết được tại thời điểm đó).
   Mỗi giai đoạn: điểm của từng nhóm = mức hơn nền trung bình của các chỉ số trong nhóm; nhóm nào đứng đầu.
4. Nhãn mỗi chỉ số: **CÓ GIÁ TRỊ** (≥ 100 mẫu; hơn nền có ý nghĩa sau hiệu chỉnh vì thử nhiều chỉ số – Benjamini-Hochberg 10%; cùng dấu ở cả 2 nửa lịch sử) ·
   **NGƯỢC** (có ý nghĩa nhưng ngược chiều – báo riêng) · **CHƯA ĐỦ BẰNG CHỨNG** · **KHÔNG HƠN MAY RỦI** · **ÍT MẪU**.
5. Nơi xem: trang "Chỉ số & xác suất đúng" (chọn coin, khung; bảng chỉ số; bảng nhóm × giai đoạn; nhận định bằng câu thường; chỉ số đang báo gì lúc này kèm xác suất đã đo),
   lệnh bot `/chiso` và `/chiso eth`. Tự đo lại Chủ nhật 05 giờ (dùng lần chạy có sẵn, không thêm tác vụ Windows).
Xong khi: `lavita_chi_so.py` + trang + lệnh bot; test trên dữ liệu giả lập (chỉ số "biết trước" phải ra CÓ GIÁ TRỊ, chỉ số ngẫu nhiên không; chống nhìn trước);
chạy thật top 50, ghi kết quả thật vào tài liệu `docs/D0_CHI_SO_XU_HUONG.md` – kể cả khi kết quả là "không chỉ số nào hơn may rủi".

## D2 – Kiểm chứng cảnh báo "gãy mốc" và "đổi nhiều khung" – nhánh `d4-2-kiem-chung-canh-bao`
Sau 2 loại cảnh báo này giá đi thế nào (24 giờ, 3 ngày, 7 ngày) so với bình thường, theo từng coin; câu kiểm chứng gắn vào tin cảnh báo + bảng ở trang Cảnh báo tự động.
Xong khi: mở rộng `lavita_canh_bao_kc.py`, test giả lập, kết quả thật trong `reports\canh_bao_kiem_chung.json`.

## D1 – Theo dõi tín hiệu về sau – nhánh `d4-1-theo-doi-tin-hieu`
Mỗi giờ ghi lại tín hiệu (quy tắc chiến lược ĐẠT / chưa đủ bằng chứng đang thỏa điều kiện vào; chỉ số CÓ GIÁ TRỊ của D0 đang báo), đến hạn tự chấm đúng / sai;
bảng "từ khi theo dõi: bao nhiêu tín hiệu, đúng bao nhiêu" trên trang; Telegram khi quy tắc ĐẠT thỏa điều kiện vào (chống trùng, tôn trọng giờ yên lặng).
Xong khi: sổ tín hiệu `data\tin_hieu_theo_doi.json`, test ghi – chấm – chống trùng, tin Telegram thử bằng chế độ không gửi.

## D4 – Bản tin ngày / tuần qua Telegram – nhánh `d4-4-ban-tin`
Mỗi sáng 1 tin gọn (giờ gửi đặt được, mặc định 07 giờ): xu hướng các coin đang theo dõi, cảnh báo 24 giờ qua, danh mục, bối cảnh, sức khỏe hệ thống.
Chủ nhật thêm bản tuần (tuần qua dự báo đúng bao nhiêu, chỉ số / nhóm chỉ số đang có giá trị). Lệnh `/bantin` xem ngay. Gửi trong lần cập nhật mỗi giờ có sẵn.
Xong khi: test nội dung + chống gửi trùng; anh nhận 1 tin thử thật.

## D5 – Dùng trên điện thoại – nhánh `d4-5-dien-thoai`
Bot: nút bấm thay gõ lệnh (bàn phím lệnh + nút chọn coin / khung dưới tin), tin ngắn vừa màn hình nhỏ. Giao diện: các trang co gọn theo màn hình hẹp (bảng cuộn ngang, menu thu gọn).
Xem giao diện từ ngoài nhà cần mở cổng mạng → KHÔNG làm trong phần này, hỏi anh riêng.
Xong khi: test nút bấm; chụp thử trang ở bề ngang 375 px.

## D3 – Tự bật bot + giao diện
ĐÃ XONG từ 21/11 (tác vụ `LAVITA_COIN_TU_BAT`, 10 phút 1 lần). Đợt này chỉ kiểm tra tác vụ còn chạy và ghi lại; không thêm tác vụ mới.

## TÌNH TRẠNG
- 21/11: lập kế hoạch; bắt đầu D0.
- 21/11 – D0 XONG trên nhánh `d4-0-chi-so`, chờ anh duyệt: `lavita_chi_so.py` + trang "Chỉ số & xác suất đúng" + lệnh bot `/chiso` + 15 test.
  Đo thật 48 coin: nhóm ĐẢO CHIỀU hơn đoán mò ở khung 1 giờ → 1 ngày (≥ 43/46 coin, +3 đến +4 điểm %, ổn định qua các năm);
  nhóm theo xu hướng / động lượng / khối lượng hay NGƯỢC ở tầm 1 nến tới; khung 1 tuần và tầm dài hơn: chưa chỉ số nào có giá trị.
  Chi tiết: `docs/D0_CHI_SO_XU_HUONG.md`.
- 21/11 – D2 XONG trên nhánh `d4-2-kiem-chung-canh-bao` (xếp trên D0), chờ anh duyệt: `lavita_canh_bao_kc.py` thêm 8 loại (phá đỉnh / thủng đáy khung 4 giờ, 1 ngày, 1 tuần;
  nhiều khung đổi xu hướng lên / xuống), so giá 24 giờ / 3 ngày / 7 ngày sau với bình thường; câu kiểm chứng tự gắn vào tin cảnh báo; bảng ở trang Cảnh báo tự động; 8 test.
  Kết quả thật 48 coin: phá đỉnh 4 giờ – khác bình thường ở 0/46 coin; thủng đáy 4 giờ – 4/46 (3 coin nghiêng TĂNG sau 24 giờ, 1 nghiêng giảm); phá đỉnh / thủng đáy 1 ngày – 0/29;
  khung 1 tuần – chưa coin nào đủ 30 lần; nhiều khung đổi LÊN – 2/48 (nghiêng GIẢM sau 24 giờ); đổi XUỐNG – 0/48.
  → Hai loại cảnh báo này mô tả việc vừa xảy ra, gần như KHÔNG cho biết giá đi tiếp hay quay lại (khớp với D0: tín hiệu theo xu hướng không hơn đoán mò).
- 21/11 – D1 XONG trên nhánh `d4-1-theo-doi-tin-hieu` (xếp trên D2), chờ anh duyệt: `lavita_theo_doi.py` – mỗi giờ ghi tín hiệu lúc nó xuất hiện
  (chỉ số CÓ GIÁ TRỊ / hay NGƯỢC của coin đang theo dõi, khung 1h–1 ngày; quy tắc chiến lược ĐẠT / chưa đủ bằng chứng thỏa điều kiện vào), đến hạn tự chấm
  (chỉ số: sau 1 nến, mỗi nến 1 phiếu theo đa số; chiến lược: bằng đúng bộ mô phỏng có phí). Sổ: `data\tin_hieu_theo_doi.json`. Xem: khối "Theo dõi về sau" ở trang Chỉ số, bot `/theodoi`.
  Quy tắc ĐẠT thỏa điều kiện vào → cảnh báo Telegram loại mới "Quy tắc ĐẠT kiểm thử thỏa điều kiện vào" (bật / tắt ở trang Cảnh báo tự động, chống trùng 24 giờ, theo giờ yên lặng). 7 test.
  Thử với dữ liệu thật (trong worktree): ghi 59 tín hiệu chỉ số của BTC / ETH / SOL và 2 lệnh mô phỏng (ETC, NEAR – nhãn chưa đủ bằng chứng).
  Chưa kiểm thử thật: chưa có tín hiệu nào đến hạn chấm bằng dữ liệu thật; tin Telegram "quy tắc ĐẠT" chỉ mới thử bằng test (hiện chưa coin nào ĐẠT).
- 21/11 – D4 XONG trên nhánh `d4-4-ban-tin` (xếp trên D1), chờ anh duyệt: `lavita_ban_tin.py` – bản tin sáng (giá 24 giờ / 7 ngày, xu hướng 6 khung, cảnh báo 24 giờ qua,
  danh mục, bối cảnh, chỉ số BTC đang báo gì, sổ theo dõi, sức khỏe hệ thống); Chủ nhật kèm "Tuần qua" (dự báo đã chấm đúng bao nhiêu, số cảnh báo, kết quả đo chỉ số).
  Gửi trong lần cập nhật đầu tiên từ giờ đã đặt (mặc định 07 giờ, muộn nhất 21 giờ), mỗi ngày 1 lần; gửi hỏng thì giờ sau thử lại. Mặc định BẬT.
  Cài đặt + "Xem thử" + "Gửi thử qua Telegram" ở trang Cảnh báo tự động; bot `/bantin`, `/bantin tuan`. Cấu hình `data\ban_tin.json`. 10 test.
  Chưa kiểm thử thật: chưa gửi tin thật nào qua Telegram (nội dung đã xem thử với số liệu thật). Lưu ý: bản báo cáo ngày kiểu cũ (`pipeline.daily_job`, 07:00) vẫn giữ nguyên –
  nếu anh thấy 2 tin buổi sáng thì báo để tắt bản cũ.
- 21/11 – D5 XONG trên nhánh `d4-5-dien-thoai` (xếp trên D4), chờ anh duyệt: bot có NÚT BẤM (bàn phím trả lời của Telegram, bấm nút = gửi đúng lệnh đó):
  hàng coin đang theo dõi, /bantin /xuhuong /canhbao, /danhmuc /chiso /trogiup; vừa hỏi 1 coin thì thêm hàng khung (4h, 1d, 1w) + biểu đồ + chỉ số của coin đó.
  Giao diện: khung đã có sẵn bố cục màn hình hẹp (menu trượt); thêm quy tắc cho bảng cài đặt cảnh báo, bảng chỉ số, khung xem thử bản tin, nút to hơn.
  Đã xem thử ở bề ngang 375 px: trang Chỉ số và Cảnh báo tự động không tràn ngang, bảng rộng cuộn trong thẻ. 7 test.
  Chưa kiểm thử thật: nút bấm chưa thử trên Telegram thật (cần gộp main rồi khởi động lại bot). Xem giao diện từ ngoài nhà: KHÔNG làm (cần mở cổng mạng – hỏi anh riêng).
- 21/11 – D3: kiểm tra lại tác vụ `LAVITA_COIN_TU_BAT` – đang bật, lần chạy gần nhất 12:12 kết quả 0, giao diện 8766 đang nghe trên 127.0.0.1. Không đổi gì.
- 21/11 – Toàn bộ `unittest discover -s tests` trên nhánh `d4-5-dien-thoai`: 287 test đạt (4 bỏ qua, 1 lỗi dự kiến có sẵn).
- CÁCH GỘP (khi anh nói "gộp"): các nhánh xếp chồng D0 → D2 → D1 → D4 → D5, gộp cả đợt bằng `git merge --ff-only refs/heads/d4-5-dien-thoai`, hoặc từng phần theo đúng thứ tự đó.
  Sau khi gộp: (1) mở trang Chỉ số bấm "Đo lại" (3 phút); (2) chạy `.venv\Scripts\python.exe lavita_canh_bao_kc.py` (1,5 phút); (3) khởi động lại bot + giao diện
  (tắt 2 cửa sổ, `LAVITA_COIN_TU_BAT` tự bật lại trong 10 phút) để có nút bấm và trang mới.
  D2 – chưa kiểm thử thật: chưa có tin cảnh báo thật nào được gửi kèm câu mới (chờ lần cảnh báo kế tiếp sau khi gộp và sau lần đo Chủ nhật / chạy tay `lavita_canh_bao_kc.py`). Kết quả thật đang nằm ở `E:\THANH\BTC_FORECAST_D4\reports\chi_so\` – sau khi gộp main cần bấm "Đo lại" 1 lần (3 phút).
