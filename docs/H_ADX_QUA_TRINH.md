# Xu hướng, ADX và RSI – ghi lại quá trình làm việc để ra kết luận

Ngày làm: 22/11/2026 (từ khoảng 04 giờ đến 07 giờ sáng). Người yêu cầu: anh Thành. Người làm: Claude.
Nhánh mã: `h1-so-xu-huong`. Dữ liệu: nến 1 giờ trong `data\btc.sqlite`, 50 coin, BTC có từ 01/09/2019 đến 21/11/2026.

Tài liệu này ghi lại **từng câu hỏi anh đặt ra, em đã đo thế nào, ra số gì, và kết luận gì** – kể cả những chỗ em làm sai hoặc kết quả không như mong đợi.
Mọi số liệu chỉ để tham khảo, không phải khuyến nghị đầu tư.

---

## Tóm tắt kết luận

1. Phần xu hướng của phần mềm **tính đúng công thức**, nhưng công thức là tự đặt, không lấy từ nguồn chuẩn nào.
2. Trạng thái TĂNG / GIẢM (của cách đang dùng, của ADX, và của 5 cách thông dụng khác) **chỉ mô tả hiện trạng, không dự báo được giá**.
3. **Nhận định đã chốt:** ADX báo TĂNG nghĩa là giá đã và đang đi lên mạnh trong 14 nến vừa qua. Đây là mô tả quá khứ gần, không phải dự báo.
4. Ghép ADX với 21 chỉ số khác nâng tỷ lệ "nến kế tiếp tăng" từ 47–48% lên 52–57%, phần lớn không bù được phí.
5. **Luật đang theo dõi (chưa phải luật chắc):** ở khung ngày, khi BTC báo TĂNG, coin cũng báo TĂNG và nến ngày vừa đóng giảm mạnh, thì đỉnh nến ngày kế tiếp cao hơn giá đóng từ 1% ở gần 9/10 lần. Riêng năm 2026 luật này chỉ hòa vốn. Đã đưa vào sổ theo dõi để phần mềm tự chấm bằng dữ liệu mới.
6. **Kết hợp ADX với vùng giá:** lợi thế đến từ vùng giá, không phải ADX. Ở khung ngày, đặt mua chờ ở cận dưới biên độ 70% rồi bán cuối ngày cho trung bình +0,47% mỗi lần khớp sau phí (từ 2024); lọc thêm coin TĂNG + BTC TĂNG thì năm nào cũng dương nhưng mỏng dần (2026: +0,25%). Không có cắt lỗ. Đã đưa vào sổ theo dõi.
7. **RSI:** vùng giữa 30–70 không cho thông tin. Quá bán chỉ ổn định ở nến 1 giờ dưới 20 (trên 45 coin, không đúng cho riêng BTC). RSI rất cao không phải tín hiệu giảm. Với nến ngày, quá bán tốt khi cả thị trường cùng quá bán và ở ngày thứ 1–2; kéo dài từ ngày thứ 5 thì xấu. RSI nến ngày dưới 30 của BTC từng hay hồi nhưng 4 đợt gần nhất đều giảm tiếp.
8. **Đỉnh và đáy:** trên thang log, giá từ đỉnh giảm và giá từ đáy tăng đi với tốc độ gần bằng nhau; giảm nhanh hơn rõ chỉ ở BTC trong cú sập một ngày (−40% so với ngày tốt nhất +20%) và ở mức giảm cỡ 30%. Sau ngày giảm trên 10%, hôm sau hay bật lại (58% số lần với các coin, 68% với BTC).
9. **Bán gần đỉnh (BTC):** không cách nào làm được ổn định. Các cách báo quá nóng (RSI cao) báo quá sớm; các cách đi sau giá (giảm 5% từ đỉnh 90 ngày, đóng dưới MA20) có mặt ở 12/13 đỉnh lớn với giá bán thấp hơn đỉnh 7,5–9,6% nhưng báo giả nhiều trong thị trường tăng.
10. **Bán rồi mua lại (BTC):** là cách giảm rủi ro, không phải kiếm thêm. "Bán khi đóng dưới MA50, mua lại khi ADX báo TĂNG" giảm mức sụt từ 77% xuống 31%, nhưng năm tăng mạnh chỉ được khoảng một nửa giữ suốt; trong 120 tổ hợp chỉ 8 tổ hợp lời hơn giữ suốt ở cả hai giai đoạn.

---

## Cách đo dùng chung

Các nguyên tắc dưới đây áp dụng cho mọi phép đo trong tài liệu, để kết quả không bị "đẹp giả":

| Nguyên tắc | Làm gì | Để tránh |
|---|---|---|
| Chỉ dùng nến đã đóng | Trạng thái ở mỗi nến chỉ tính từ dữ liệu có tới lúc đó | Nhìn trước tương lai |
| Mẫu không chồng lấn | Đo N nến sau thì cứ N nến mới lấy 1 mẫu | Đếm một đợt giá nhiều lần |
| Học trước 2024, kiểm từ 2024 | Mốc, ngưỡng, luật chọn trên phần trước 2024; kết quả báo trên phần từ 2024 | Luật chỉ khớp quá khứ |
| So với "lúc thường" | Luôn đặt cạnh tỷ lệ của mọi coin, mọi nến | Nhầm đặc tính chung của coin thành tín hiệu |
| Trừ phí 0,2% mỗi vòng | 0,1% lúc mua, 0,1% lúc bán | Lời trên giấy |
| Đếm theo thời điểm / theo tháng | Nhiều coin báo cùng lúc tính là một phiếu | Coin đi cùng nhau làm số mẫu trông lớn |

---

## Bước 1. Xem lại phần xu hướng

**Anh hỏi:** "Tôi muốn xem lại phần xu hướng."

**Em làm:** đọc `btcf\trend.py`, `btcf\xuhuong.py`, số liệu `reports\xu_huong_hien_tai.json` và kết quả kiểm chứng `reports\xu_huong.json` (đo ngày 20/11 trên 9 coin theo dõi).

**Kết quả:**
- Xu hướng chấm 6 khung, mỗi khung 3 tiêu chí (cấu trúc đỉnh–đáy, đường trung bình, động lượng), mỗi cái −1/0/+1; tổng ≥ +2 là TĂNG, ≤ −2 là GIẢM.
- Kiểm chứng có sẵn: không khung nào đạt tiêu chí "có giá trị dự báo cùng chiều". Khung 1 giờ và 4 giờ còn hơi ngược (BTC 1 giờ: sau GIẢM nến kế tăng 52,5%, sau TĂNG 48,7%, lúc thường 50,6%).
- Em nêu 5 điểm yếu: chưa đo nhiều khung đồng thuận; chưa đo lúc đổi trạng thái; mới kiểm 9/50 coin; khung tuần/tháng chậm; chỉ đo tỷ lệ tăng, chưa đo mức lời/lỗ.

## Bước 2. Xu hướng tính có đúng không

**Anh hỏi:** "Xu hướng này tính đúng không."

**Em làm:** viết một bản tính lại **độc lập**, không dùng mã của phần mềm (gộp nến bằng cách khác), rồi so từng con số.

| Kiểm tra | Kết quả |
|---|---|
| Gộp nến, giá đóng, đường trung bình, động lượng của BTC | Khớp 6/6 khung |
| Bản tính nhanh mỗi giờ so với bản trên toàn bộ lịch sử (9 coin × 6 khung) | Khớp 54/54 |
| Không nhìn trước (cắt dữ liệu ở 200 thời điểm ngẫu nhiên) | Sai 0/200 |
| Dữ liệu nến 1 giờ của BTC | Thiếu 36 giờ trên 63.297 |

**Kết luận:** tính đúng công thức.

**Phát hiện thêm:** mỗi lần cập nhật theo giờ đang mất 63–85 phút (máy chậm) nên số liệu xu hướng trên trang cũ 1–3 giờ. Chưa sửa.

**Chỗ em làm sai:** bản tính lại đầu tiên ra kết quả "LỆCH" – do em gộp nến sai đơn vị thời gian trong script kiểm tra, không phải do phần mềm. Sửa script thì khớp.

## Bước 3. Điều kiện để ghi GIẢM, và cách tính lấy ở đâu

**Anh hỏi:** "Điều kiện để xu hướng giảm" và "Cách tính này bạn lấy ở đâu."

**Trả lời:**
- GIẢM khi tổng 3 tiêu chí ≤ −2. Cấu trúc −1: đỉnh và đáy cùng thấp dần, hoặc giá đóng thủng đáy gần nhất. Đường trung bình −1: giá dưới đường trung bình 50 nến và đường này dốc xuống. Động lượng −1: giá giảm so với 25 nến trước, vượt ngưỡng nhiễu 0,25 lần mức dao động.
- Nguồn gốc: ba ý tưởng là kiến thức phổ biến (lý thuyết Dow, đường trung bình, động lượng), nhưng **cách gộp và các con số (50, 5, 25, 0,25…) là tự đặt**, chưa từng được tối ưu hay so với bộ số khác. Bản 4 khung có trong gói v1.5; bản 6 khung do Claude viết ngày 20/11.

## Bước 4. So 7 cách tính xu hướng

**Anh đồng ý** cho em so cách đang dùng với các cách thông dụng.

**Em làm:** viết `lavita\nghien_cuu\lavita_so_xu_huong.py` (8 test), chạy trên 46 coin (4 coin thiếu dữ liệu), 5 khung. Bảy cách: 3 tiêu chí đang dùng; từng tiêu chí dùng riêng (3 cách); MA20 cắt MA50; ADX + DI; kênh Donchian 20 nến.

**Câu hỏi 1 – dự báo:** sau TĂNG giá có đi tốt hơn sau GIẢM không (cần mức tin cậy t ≥ 2, tính theo tháng)?
- Không cách nào đạt, ở bất kỳ khung nào. Cao nhất: MA20 cắt MA50 khung 1 giờ, t = 1,6, hơn khoảng 0,12% mỗi lần.
- Khung 1 tuần: cả 7 cách đi ngược; Donchian t = −2,8.

**Câu hỏi 2 – mô tả:** nếu chỉ giữ coin khi trạng thái TĂNG (khung 1 ngày, coin ở giữa, từ 2024, đã trừ phí):

| Cách tính | Mỗi năm | Lần sụt lớn nhất | Đổi trạng thái / năm | Coin hơn giữ suốt |
|---|---|---|---|---|
| Giữ suốt | khoảng −18% | khoảng 86% | – | – |
| 3 tiêu chí (đang dùng) | khoảng +2% | khoảng 59% | 46 | 85% |
| ADX + DI | khoảng +1% | khoảng 54% | 18 | 85% |
| Chỉ động lượng | khoảng +5% | khoảng 61% | 60 | 78% |
| Chỉ đường trung bình 50 | khoảng +2% | khoảng 67% | 34 | 76% |
| MA20 cắt MA50 | khoảng −4% | khoảng 68% | 8 | 78% |
| Kênh Donchian | khoảng −7% | khoảng 69% | 8 | 71% |

**Kết luận:** cách đang dùng không kém các cách thông dụng → không có lý do thay. Giá trị của xu hướng là né đợt giảm, không phải kiếm thêm lời. Khung 1 giờ quá nhiễu (đổi trạng thái hơn 1.000 lần/năm). ADX ít nhiễu nhất.

**Giới hạn:** chỉ một giai đoạn, phần lớn coin trong đó giảm giá; số là coin ở giữa; chưa tách riêng BTC.

## Bước 5. Tìm hiểu ADX và làm trang riêng

**Anh hỏi:** "Nói thêm về ADX", rồi "Tôi muốn có 1 trang riêng về ADX."

**ADX là gì:** chỉ số của J. Welles Wilder (1978). ADX (0–100) đo xu hướng mạnh hay yếu, không đo hướng; +DI là sức đẩy lên, −DI là sức đẩy xuống. Kết luận dùng trong phần mềm: ADX trên 25 và +DI lớn hơn → TĂNG; ADX trên 25 và −DI lớn hơn → GIẢM; còn lại KHÔNG RÕ. Chu kỳ 14 và ngưỡng 25 là số mặc định, chưa thử số khác.

**Em làm:**
- `lavita\tin_hieu\lavita_adx.py`: tính ADX cho 50 coin × 5 khung trong mỗi lần cập nhật theo giờ (khoảng 6 giây), chỉ dùng thư viện chuẩn để trang gọi được.
- `giao_dien\trang_adx.py`: trang ADX trong nhóm Tín hiệu – bảng 5 khung đặt cạnh cách 3 tiêu chí, đồ thị 60 nến, cách đọc, bảng đã kiểm chứng, bảng 50 coin.
- 14 test, trong đó có test so bản tính thuần Python với bản dùng pandas (khớp), và test trang không kéo theo pandas.

**Đã kiểm bằng mắt:** mở trang với dữ liệu thật ở máy tính và cỡ điện thoại; hai bảng rộng bị tràn trên điện thoại, đã cho cuộn ngang.

## Bước 6. Khi ADX báo TĂNG thì thực tế giá tăng hay giảm

**Anh hỏi:** "Xu hướng khi ADX nhận định tăng thì thực tế tăng hay giảm."

**Em đo** (46 coin, toàn bộ lịch sử, mẫu không chồng lấn):

| Khung (quãng đo sau đó) | Sau ADX báo TĂNG: tỷ lệ giá tăng | Sau ADX báo GIẢM | Lúc thường |
|---|---|---|---|
| 1 giờ (24 giờ sau) | 46,4% | 51,6% | 48,8% |
| 4 giờ (1 ngày sau) | 47,3% | 52,2% | 49,0% |
| 8 giờ (3 ngày sau) | 48,7% | 49,4% | 48,3% |
| 1 ngày (7 ngày sau) | 47,2% | 47,3% | 47,3% |
| 1 tuần (4 tuần sau) | 46,0% | 45,1% | 44,9% |

- Số lần thắng không nhiều hơn, nhưng lần thắng to hơn: khung 1 ngày trung bình +2,20% sau TĂNG so với +0,27% sau GIẢM, trong khi lần ở giữa là −0,83%. Từ 2024 phần chênh này nhỏ hẳn.
- Riêng BTC: toàn lịch sử khung 8 giờ và 1 ngày có vẻ đúng chiều (56–57% so với 53%), nhưng từ 2024 chỉ còn 50–51%.

## Bước 7. Ghép ADX với dự báo của mô hình (BTC)

**Anh hỏi:** ADX báo TĂNG cùng với dự báo tăng đối với BTC thì sao.

**Em đo** trên BTC, 12 tháng (20/11/2025–20/11/2026), dùng bộ dự báo kiểm định lùi của mô hình:

| Khung | Số lần cả hai cùng báo TĂNG | Giá thực tế tăng | Lúc thường |
|---|---|---|---|
| 1 giờ | 205 | 49% | 49% |
| 4 giờ | 249 | 49% | 50% |
| 8 giờ | 205 | 51% | 50% |
| 1 ngày | 89 | 48% | 48% |
| 1 tuần | 11 | 27% | 42% |

- Mô hình thiên về "tăng" ở khung dài: dự báo tăng 93% số lần ở khung ngày, 100% ở khung tuần, trong khi BTC năm đó giảm từ khoảng 91.500 xuống 60.000.
- Khi cả hai cùng báo GIẢM ở khung 4 giờ và 8 giờ, giá giảm tiếp khoảng 58% số lần – quan sát mỏng (một năm, chỉ BTC).

**Chỗ em làm sai:** lần chạy đầu mọi dòng đều ra "ADX không rõ" vì script ghép sai đơn vị thời gian. Sửa rồi chạy lại.

### Nhận định anh chốt

> ADX báo TĂNG nghĩa là giá ĐÃ VÀ ĐANG đi lên mạnh trong 14 nến vừa qua (báo GIẢM: đã và đang đi xuống mạnh). Đây là mô tả quá khứ gần, KHÔNG phải dự báo giá sắp tới.

Đã ghi vào trang ADX (ô đầu trang), Từ điển chỉ số và phần chữ của ADX. Vế "báo GIẢM" do em thêm cho đối xứng.

## Bước 8. Nến kế tiếp sau 14 nến tăng hay giảm

**Anh hỏi:** "Tôi muốn xem cây nến tiếp theo sau 14 cây nến vừa qua sẽ tăng hay giảm."

| Khung | Sau ADX báo TĂNG: nến kế tiếp tăng | Sau ADX báo GIẢM | Lúc thường |
|---|---|---|---|
| 1 giờ | 47,5% | 50,4% | 48,6% |
| 4 giờ | 48,4% | 50,5% | 49,2% |
| 8 giờ | 48,6% | 50,6% | 49,3% |
| 1 ngày | 48,7% | 49,8% | 49,1% |
| 1 tuần | 46,6% | 47,5% | 46,3% |

**Kết luận:** gần như 50/50, còn hơi ngược (sau TĂNG dễ giảm hơn). Khớp với nhận định đã chốt.

## Bước 9. Những lần nến kế tiếp tăng có điểm chung gì

**Anh hỏi:** kiểm tra các trường hợp ADX báo tăng mà nến sau đó tăng thì có điểm chung gì.

**Em làm:** lấy mọi lần ADX báo TĂNG (khoảng 448.000 lần ở khung 1 giờ), với mỗi đặc điểm chia 5 nhóm từ thấp đến cao theo mốc trước 2024, so tỷ lệ nến kế tiếp tăng giữa nhóm thấp nhất và cao nhất ở cả hai giai đoạn.

**Giữ được ở cả hai giai đoạn (khung 1 giờ, 4 giờ, 8 giờ):**

| Đặc điểm | Khung | Tỷ lệ nến kế tiếp tăng (trước 2024 / từ 2024) |
|---|---|---|
| Nến vừa đóng giảm mạnh | 4 giờ | 55,0% / 51,7% |
| Nến vừa đóng tăng mạnh | 4 giờ | 45,1% / 45,9% |
| Giá sát đỉnh 20 nến | 1 giờ | 42,1% / 45,3% |
| Giá đã lùi xa đỉnh 20 nến | 1 giờ | 51,6% / 49,8% |
| RSI thấp nhất trong nhóm | 1 giờ | 51,1% / 50,1% |
| RSI cao nhất trong nhóm | 1 giờ | 44,2% / 46,6% |

**Không phân biệt được:** mức ADX, ADX đang mạnh lên hay yếu đi, đã báo TĂNG bao lâu, khối lượng.

**Quan sát mới, chưa kiểm kỹ:** khung ngày phụ thuộc BTC (BTC báo GIẢM: 39,5%; BTC báo TĂNG: 49,1%, từ 2024); nến 23 giờ–07 giờ (giờ Việt Nam) hay tăng hơn nến 15–23 giờ ở khung 4 giờ và 8 giờ.

**Điểm chung:** trong đợt tăng, sau một nhịp lùi thì nến kế tiếp dễ bật lại.

## Bước 10. Kết hợp thêm các chỉ số khác

**Anh yêu cầu:** kết hợp thêm với các chỉ số khác.

**Em làm:** thêm 9 chỉ số (MACD mức và chiều đổi, Bollinger, Stochastic, MA20 so với MA50, lợi nhuận 5 nến, khoảng cách tới đáy, nến BTC vừa đóng, RSI của BTC) → tổng 22 đặc điểm. Hai cách ghép, đều học trước 2024, kiểm từ 2024.

**Cách 1 – mô hình ghép tất cả** (10% số lần chấm cao nhất, phần kiểm):

| Khung | Nến kế tiếp tăng | Mức chung | Lời trung bình mỗi nến, sau phí |
|---|---|---|---|
| 1 giờ | 52,4% | 47,6% | −0,14% |
| 4 giờ | 52,9% | 48,2% | −0,05% |
| 8 giờ | 55,7% | 48,2% | +0,15% |
| 1 ngày | 50,8% | 46,9% | +0,37% |

Khả năng phân biệt chỉ 0,52–0,53 (0,50 là đoán mò).

**Cách 2 – luật 2–3 điều kiện** (2.500–8.000 luật mỗi khung, lấy 50 luật tốt nhất phần học):

| Khung | Lúc học | Khi kiểm | Luật còn lời sau phí |
|---|---|---|---|
| 1 giờ | 57,6% | 53,2% | 0/50 |
| 4 giờ | 62,2% | 55,0% | 17/50 |
| 8 giờ | 62,4% | 57,3% | 44/50 |
| 1 ngày | 65,1% | 51,2% | 32/50 |

**Luật đẹp nhất và vì sao chưa tin:** khung 8 giờ, "nến vừa đóng giảm mạnh + dao động cao + RSI của BTC cao" cho 68,7% khi kiểm. Nhưng 351 lần đó chỉ rơi vào **60 thời điểm** (nhiều coin báo cùng lúc); tính mỗi thời điểm một phiếu còn 56,7%; phần lớn lời đến từ năm 2024.

**Điểm chung của các luật tốt:** coin đang trong đợt tăng, vừa lùi một nhịp, trong khi BTC vẫn khỏe.

## Bước 11. Kiểm luật "coin đang tăng, vừa lùi, BTC khỏe" ở khung ngày

**Anh hỏi:** "Tôi chốt luật này ổn không… Đặc biệt khung ngày."

**Em làm:** kiểm bằng **định nghĩa cố định, không dò tìm**: coin báo TĂNG + nến ngày vừa đóng là nến giảm + BTC báo TĂNG. 45 coin (không tính BTC), mỗi thời điểm một phiếu.

| Trường hợp (nến ngày kế tiếp) | Trước 2024 | Từ 2024 |
|---|---|---|
| Mọi lúc | 56% tăng, +0,23% | 51% tăng, 0,00% |
| Coin TĂNG, vừa lùi, **BTC không tăng** | 51%, −0,05% | 45%, −0,24% |
| Coin TĂNG, BTC TĂNG, chưa lùi | 52%, +0,61% | 52%, +0,38% |
| **Luật: TĂNG + vừa lùi + BTC TĂNG** | 56%, +0,45% | 55%, +0,33% |
| Luật chặt: lùi mạnh + BTC TĂNG | 59%, +0,71% | 54%, +0,69% |

**Rút ra:**
- Phần quan trọng nhất là "BTC khỏe": cùng tình huống mà BTC không tăng thì còn tệ hơn lúc thường.
- "Vừa lùi" chỉ góp thêm một ít (52% lên 55%).
- Chỉ đúng cho 1 nến kế tiếp; giữ 7 ngày thì từ 2024 chỉ còn 47% (2025: 39%, 2026: 42%).
- Đang mỏng dần: +0,45% (2024), +0,18% (2025), +0,28% (2026) mỗi nến, trước phí.

**Trả lời anh:** chốt được ở mức "có căn cứ, đang theo dõi", chưa nên chốt như luật chắc.

## Bước 12. Đổi câu chốt thành "đỉnh nến cao hơn giá hiện tại 1%"

**Anh hỏi:** nếu thay "nến tăng" bằng "đỉnh nến luôn cao hơn giá hiện tại 1%".

| Trường hợp (khung ngày) | Đỉnh nến kế tiếp ≥ +1%: trước 2024 | Từ 2024 |
|---|---|---|
| Mọi lúc | 78% | 76% |
| Coin TĂNG, vừa lùi, BTC không tăng | 83% | 78% |
| Luật: TĂNG + vừa lùi + BTC TĂNG | 84% | 81% |
| Luật chặt: lùi mạnh + BTC TĂNG | 90% | 87% |

Đặt sẵn bán +1%, không chạm thì tính giá đóng, trừ phí 0,2%:

| Trường hợp | Trung bình mỗi lần, trước 2024 | Từ 2024 |
|---|---|---|
| Mọi lúc | −0,17% | −0,19% |
| Luật | −0,06% | −0,09% |
| Luật chặt | +0,28% | +0,31% |

**Kết luận:**
- Không dùng được chữ "luôn": 81–84%, và lúc thường đã 76–78%.
- Tỷ lệ cao mà vẫn không lời vì khoảng 18% số lần không chạm, những lần đó giá đóng ở −3,7% đến −4,3%.
- Chỉ bản **luật chặt** dương sau phí ở cả hai giai đoạn. Nó có 273 ngày trong cả lịch sử, 115 ngày từ 2024.

## Bước 13. Ghi luật chặt vào sổ theo dõi và trang ADX

**Anh yêu cầu:** "Ghi vào sổ và vào trang ADX."

**Em làm:**
- `lavita\canh_bao\lavita_theo_doi.py`: thêm `ghi_adx_lui` (mỗi ngày kiểm một lần khi nến ngày đóng, 07:00 giờ Việt Nam), `cham_adx_lui` (chấm sau đúng một nến ngày), `tom_tat_adx`. Bot `/theodoi` có thêm dòng về luật.
- Trang ADX: ô "Luật đang theo dõi" – câu chốt, bảng quá khứ, cột "Từ khi theo dõi", coin đang chờ chấm.
- 10 test mới. Không thêm cảnh báo Telegram vì anh chưa yêu cầu. Phần mềm không đặt lệnh.

**Đối chiếu trước khi tin:** em chạy lại luật **bằng chính mã của sổ** trên dữ liệu 01/01–20/11/2026:

| | Quá khứ từ 2024 | Riêng năm 2026 |
|---|---|---|
| Đỉnh nến ngày kế tiếp chạm +1% | 87% | 80% |
| Đặt sẵn bán +1%, trung bình mỗi lần sau phí | +0,31% | 0,00% (hòa vốn) |
| Số lần | 115 ngày | 365 lần trong 54 ngày |

Phần lời "từ 2024" chủ yếu đến từ năm 2024. Trong năm 2026, giữ tới giá đóng nến ngày kế tiếp (trung bình +0,71% trước phí) còn tốt hơn đặt sẵn bán +1%. Điều này đã ghi rõ trên trang.

**Lỗi phát hiện khi viết test:** giá đứng im hoàn toàn từng bị tính nhầm là "có xu hướng" (hai đường DI gần bằng 0). Đã chặn trong `lavita_adx.py`.

**Câu chốt đang hiện trên trang:**

> ĐANG THEO DÕI (chốt 22/11/2026): khi BTC đang báo TĂNG ở khung ngày (ADX trên 25, +DI lớn hơn −DI), coin cũng đang báo TĂNG mà nến ngày vừa đóng GIẢM MẠNH (giảm nhiều hơn mức dao động thường của coin đó), thì đỉnh nến ngày kế tiếp cao hơn giá đóng từ 1% ở gần 9 trong 10 lần (lúc thường khoảng 7,5 trong 10). Những lần không chạm, giá đóng thấp hơn khoảng 3–4%. Không có BTC tăng thì luật này không đúng. Lợi thế nhỏ, chỉ cho 1 nến ngày.

## Bước 14. Báo cáo hằng ngày qua Telegram

**Anh yêu cầu:** "Hàng ngày gửi báo cáo cho tôi qua Telegram."

**Em làm:** thêm mục ADX vào bản tin sáng (tự gửi mỗi ngày sau 07 giờ, cũng là lúc nến ngày vừa đóng): ADX của BTC ở 5 khung, ADX nến ngày của các coin đang theo dõi, số coin TĂNG / GIẢM / không rõ, tình trạng hai luật đang theo dõi (hôm nay có coin nào thỏa, hôm qua chấm ra sao, tổng từ khi theo dõi). Thêm lệnh bot `/adx btc`.

## Bước 15. Kết hợp ADX với vùng giá

**Anh yêu cầu:** "Kết hợp ADX với vùng giá để tìm ra chiến lược phù hợp."

**Em làm:** mỗi khi nến khung (ngày, 4 giờ) đóng, lấy ADX của coin, ADX của BTC và vùng giá thống kê 70% của khung tới (đúng công thức trang Vùng giá & mốc). Thử 4 cách vào (mua ngay; đặt mua chờ ở cận dưới vùng giá đóng 70%, cận dưới biên độ 50%, cận dưới biên độ 70%) × 4 cách ra (bán cuối khung; đặt bán ở giữa vùng, cận trên vùng giá đóng 70%, cận trên biên độ 70%), mô phỏng bằng nến 1 giờ, phí 0,2%, 45 coin.

**Khung ngày, từ 2024, trung bình mỗi lần khớp:**

| Cách làm | Tỷ lệ khớp | Trung bình mỗi lần, sau phí |
|---|---|---|
| Mua ngay ở giá đóng, bán cuối ngày | 100% | −0,16% |
| Đặt mua ở cận dưới vùng giá đóng 70%, bán cuối ngày | 36% | +0,12% |
| Đặt mua ở cận dưới biên độ 50%, bán cuối ngày | 27% | +0,23% |
| Đặt mua ở cận dưới biên độ 70%, bán cuối ngày | 16% | +0,47% |

**ADX thêm được gì:**
- ADX của coin gần như không thêm gì.
- ADX của BTC có tác dụng: kém nhất khi BTC không rõ xu hướng; khi BTC báo TĂNG trung bình cao hơn nhưng thất thường (năm 2025: −1,45% mỗi lần).
- Ghép coin TĂNG + BTC TĂNG cho kết quả đều nhất.

**Tổ hợp đều nhất** – coin TĂNG + BTC TĂNG, đặt mua chờ ở cận dưới biên độ 70%, bán ở giá đóng cũ (không chạm thì bán cuối ngày):

| Năm | Số lần khớp | Tỷ lệ có lời | Trung bình mỗi lần, sau phí |
|---|---|---|---|
| 2020 | 251 | 59% | +1,07% |
| 2021 | 225 | 66% | +2,89% |
| 2022 | 23 | 52% | +0,72% |
| 2023 | 431 | 59% | +0,78% |
| 2024 | 254 | 60% | +1,02% |
| 2025 | 161 | 58% | +0,41% |
| 2026 | 376 | 55% | +0,25% |

**Rủi ro và giới hạn:** không có cắt lỗ (từ 2024: 5% số lần xấu nhất lỗ từ 5,3%, lần xấu nhất −14,6%; ngày xấu nhất trung bình −7%); nhiều coin khớp cùng ngày khi thị trường rơi; danh sách coin là top 50 hiện tại nên quá khứ có phần lạc quan; giả định lệnh chờ khớp đúng giá đặt; khung 4 giờ âm khi tính theo lần (−0,09% đến −0,15%).

**Chỗ cần cẩn thận khi đọc số:** đếm "mỗi ngày một phiếu" cho số đẹp hơn nhiều (+1,0% thay vì +0,47%) vì ngày chỉ một coin khớp thường là coin đó sụt riêng rồi bật lại. Tài liệu dùng số theo lần vì sát với tiền thật hơn.

**Kết luận:** lợi thế đến từ vùng giá (mua sâu dưới giá đóng), không phải từ ADX; ADX chỉ giúp kết quả đều hơn.

## Bước 16. Đưa tổ hợp ADX + vùng giá vào sổ

**Anh yêu cầu:** "Đưa vào sổ."

**Em làm:** `lavita_theo_doi.py` thêm `ghi_vung_gia` (ghi lệnh chờ mô phỏng khi nến ngày đóng mà BTC và coin đều báo TĂNG; giá đặt mua lấy đúng công thức của `lavita_bien_do`), `cham_vung_gia` (chấm bằng nến 1 giờ sau một ngày), `tom_tat_vg`. Trang ADX có ô "ADX + vùng giá" với bảng theo năm và danh sách lệnh chờ hôm nay; bản tin sáng và `/theodoi` có thêm dòng. 9 test mới.

**Đối chiếu:** chạy lại bằng chính mã của sổ trên 01/01–20/11/2026 ra 2.525 lệnh chờ, khớp 387 (15%), 55% có lời, trung bình +0,25% mỗi lần – khớp với nghiên cứu (376 lần, 55%, +0,25%).

**Phát hiện khi đối chiếu:** trong 387 lần khớp chỉ có 23 lần giá lên lại được giá đóng cũ trong cùng ngày. Tức gần như mọi lần đều kết thúc bằng "bán cuối ngày"; phần "đặt bán ở giá đóng cũ" hầu như không có tác dụng.

## Bước 17. Nghiên cứu RSI – tổng quát

**Anh yêu cầu:** "Tôi muốn nghiên cứu về RSI."

**Em làm:** đo RSI(14) trên 45 coin (không tính BTC) và riêng BTC, 4 khung (1 giờ, 4 giờ, 8 giờ, 1 ngày), học trước 2024 và kiểm từ 2024. Năm phần: theo mức (8 nhóm), theo sự kiện, sự kiện ghép với ADX, chu kỳ 7/14/21, theo năm.

**Kết quả:**

1. **Vùng giữa (30–70) không cho thông tin**: tỷ lệ tăng và mức lời gần bằng lúc thường ở mọi khung.
2. **Quá bán chỉ ổn định ở một trường hợp** (trung bình mỗi lần, sau phí 0,2%):

| Sự kiện | Giữ | Trước 2024 | Từ 2024 | Theo năm |
|---|---|---|---|---|
| Nến 1 giờ, RSI xuống dưới 20 | 24 giờ | +1,17% | +0,84% | dương mọi năm từ 2020 |
| Nến 1 giờ, RSI xuống dưới 30 | 24 giờ | +0,32% | −0,12% | quanh 0 |
| Nến 4 giờ, RSI xuống dưới 20 | 3 ngày | −0,43% | +4,69% | 2022: −3,25% |
| Nến 8 giờ, RSI xuống dưới 20 | 3 ngày | −0,27% | +4,29% | 2022: −2,70% |
| Nến ngày, RSI xuống dưới 30 | 7 ngày | +2,52% | +1,84% | 2022: −1,40%, 2026: −3,77% |

3. **RSI rất cao không phải tín hiệu giảm**: sau khi RSI lên trên 80, giá tăng khoảng một nửa số lần nhưng trung bình vẫn dương rõ (nến ngày, 7 ngày sau: +11,18% / +6,82%). Con số bị thổi lên vì danh sách coin là top 50 hiện tại; điều chắc chắn chỉ là "RSI trên 80 không làm giá dễ giảm hơn".
4. **Ba cách dùng phổ biến không có tác dụng**: RSI cắt mốc 50; RSI thoát lên khỏi 30 ("chờ xác nhận"); RSI rơi xuống khỏi 70.
5. **Ghép với ADX**: quá bán ghép ADX không có chiều ổn định. RSI nến ngày lên trên 70 khi BTC báo TĂNG: 7 ngày sau 58% tăng, +8,86% (BTC không rõ: 44%, +1,53%) – chịu cùng lưu ý về danh sách coin.
6. **Chu kỳ dài hơn thì tốt hơn** (RSI xuống dưới 30, nến ngày, 7 ngày sau, trước 2024 / từ 2024): chu kỳ 7: 50% / 48%; chu kỳ 14: 59% / 54%; chu kỳ 21: 71% / 66%. Chiều này giống nhau ở cả 4 khung.

## Bước 18. RSI nến ngày của riêng BTC

**Anh hỏi:** "Nói rõ BTC khung ngày."

**Em làm:** đo riêng BTC trên toàn bộ lịch sử (2.563 nến ngày từ 11/2019), liệt kê theo đợt vì số lần ít.

| RSI nến ngày | Số ngày | 7 ngày sau | 30 ngày sau |
|---|---|---|---|
| Dưới 20 | 10 | 62%, +4,9% | 75%, +7,5% |
| 20–30 | 91 | 63%, +2,8% | 67%, +4,5% |
| 30–40 | 358 | 50%, −0,6% | 49%, −1,0% |
| 70–80 | 197 | 62%, +3,4% | 74%, +11,8% |
| Trên 80 | 84 | 71%, +4,3% | 89%, +11,9% |
| Mọi lúc | 2.563 | 53%, +0,9% | 55%, +4,4% |

- 22 đợt RSI xuống dưới 30: sau 7 ngày 12/22 tăng, sau 30 ngày 12/21 tăng; trung bình 30 ngày +5,6% nhưng đợt ở giữa chỉ +2,0% (bị kéo bởi 3/2020, 3/2023, 12/2019). Trong 7 ngày sau, đáy sâu thêm khoảng 8% ở đợt điển hình.
- **Đang yếu đi:** trước 2024, 7 ngày sau 65% tăng, +4,6%; từ 2024, 59% tăng, 0,0%. Bốn đợt gần nhất đã đủ 30 ngày (02/2025, 11/2025, 02/2026, 06/2026) đều giảm tiếp.
- 17 đợt RSI lên trên 75: sau 30 ngày 13/17 tăng, đợt ở giữa +11,3%.
- Lúc đo (nến đóng 21/11/2026): RSI 17,4, giá 58.952.

## Bước 19. Các đợt RSI dưới 20

**Anh yêu cầu:** "Đánh giá tiếp về các trường hợp RSI dưới 20."

**BTC nến ngày – 5 đợt:** 13/03/2020 (+43,3% sau 30 ngày), 19/08/2023 (+1,8%), 06/02/2026 (+6,9%), 04/06/2026 (−2,4%), 15/11/2026 (đang diễn ra). Đợt nào giá cũng xuống thêm trước (4% đến 21%).

**BTC các khung ngắn hơn:**

| Khung | Số đợt | Quãng đo | Tỷ lệ tăng | Đợt ở giữa |
|---|---|---|---|---|
| 8 giờ | 16 | 3 ngày | 27% | −3,7% |
| 8 giờ | 16 | 14 ngày | 29% | −3,7% |
| 4 giờ | 31 | 7 ngày | 53% | +0,7% |
| 1 giờ | 110 | 24 giờ | 50% | −0,1% |

Khung 8 giờ: cả 4 đợt năm 2022 và 4 đợt năm 2026 đều giảm tiếp. Khung 1 giờ: BTC khác các coin nhỏ – tình huống "RSI nến 1 giờ dưới 20" có lời trên 45 coin nhưng riêng BTC chỉ như tung đồng xu.

**46 coin nến ngày – 64 đợt trong 28 ngày khác nhau:**

| Trường hợp | Số đợt | Sau 7 ngày | Sau 30 ngày |
|---|---|---|---|
| Tất cả | 64 | 71%, giữa +3,7% | 71%, giữa +4,5% |
| BTC cũng quá bán (RSI dưới 30) | 51 | 76%, giữa +3,8% | 76%, giữa +5,4% |
| BTC không quá bán (coin sụt riêng) | 13 | 54%, trung bình −0,9% | 54%, trung bình −0,8% |
| Đợt chỉ 1 ngày dưới 20 | 36 | 88%, giữa +6,0% | 70%, giữa +6,2% |
| Đợt kéo dài từ 3 ngày | 14 | 29%, giữa −3,2% | 57%, giữa +0,7% |

Đợt điển hình xuống thêm khoảng 11% và chạm đáy sau 3 ngày; RSI trở lại trên 30 sau khoảng 6 ngày.

## Bước 20. Đợt quá bán kéo dài – tính từ ngày thứ 2, thứ 3

**Anh yêu cầu:** "Đo tiếp."

**45 coin, RSI nến ngày dưới 20, theo ngày thứ mấy liên tiếp:**

| Ngày thứ | Số lần | Sau 7 ngày | Sau 30 ngày |
|---|---|---|---|
| 1 | 66 | 70%, +3,9% | 70%, +5,2% |
| 2 | 26 | 72%, +5,2% | 64%, +4,7% |
| 3 | 13 | 54%, +1,3% | 62%, +5,4% |
| 4 | 9 | 67%, +0,9% | 44%, −0,8% |
| 5 trở đi | 22 | 41%, −1,1% | 27%, −6,9% |

- BTC khỏe hay yếu quyết định nhiều hơn số ngày: ngày thứ 1 và BTC cũng quá bán: 78% tăng sau 7 ngày; BTC không quá bán: 47%.
- Ngược trực giác: từ ngày thứ 2, "RSI đã nhích lên" (vẫn dưới 20) cho 38% tăng sau 7 ngày; "RSI vẫn giảm" cho 67%. Mẫu nhỏ (21 và 49 lần).
- Với ngưỡng 30 (hơn 2.700 lần), số ngày gần như không quan trọng: 58–64% tăng sau 7 ngày ở mọi ngày thứ; sau 30 ngày chỉ như tung đồng xu.

**BTC lúc đo:** ngày thứ 9 liên tiếp dưới 30, lần thứ hai dưới 20 trong 10 ngày (chưa có tiền lệ). Tiền lệ "ngày thứ 7 liên tiếp dưới 30": 19/03/2020 (+23,8% sau 7 ngày), 20/06/2022 (+2,3%), 24/08/2023 (+3,3%), 09/06/2026 (+5,1%) – cả 4 đều cao hơn sau 7 ngày, đáy chỉ sâu thêm 2,5–4,6%. Đợt hiện tại đã xuống thêm 8,4% sau hai ngày, xấu hơn cả 4 tiền lệ.

## Bước 21. Đưa RSI nến ngày của BTC vào bản tin sáng

**Anh yêu cầu:** "Ghi và thêm."

**Em làm:** `lavita_ban_tin.py` thêm `rsi_ngay_btc` và `muc_rsi`: RSI nến ngày của BTC, hôm trước, đang ở ngày thứ mấy liên tiếp dưới 30 hoặc trên 70, số ngày RSI dưới 20 trong lịch sử, và tiền lệ tính ngay từ lịch sử trong máy (không ghi cứng). Chạy với dữ liệu thật cho đúng 4 tiền lệ như Bước 20.

## Bước 22. Diễn biến theo ngày khi RSI nến ngày của BTC xuống dưới 20

**Anh yêu cầu:** "Viết tiếp về diễn biến theo ngày của BTC, các coin top và RSI khi RSI dưới 20."

**Em làm:** với mỗi đợt, lấy **ngày 0** là ngày đầu tiên RSI nến ngày của BTC đóng dưới 20, rồi theo dõi từng ngày từ ngày −5 đến ngày +30: giá và RSI của BTC, 5 coin lớn (ETH, BNB, SOL, XRP, DOGE), trung bình 10 coin đầu danh sách (ETH, BNB, XRP, SOL, TRX, ZEC, DOGE, LINK, ADA, XLM), và số coin đang quá bán. Mọi phần trăm tính so với giá đóng ngày 0.

### Hai kiểu diễn biến

Bốn đợt đã kết thúc chia thành hai kiểu rất khác nhau:

| | Kiểu A: sập một ngày rồi bật ngay | Kiểu B: trượt dần |
|---|---|---|
| Các đợt | 13/03/2020, 06/02/2026 | 19/08/2023, 04/06/2026 |
| Ngày 0 BTC giảm | −39,5% và −14,0% trong một ngày | −2,1% và −3,9% (hôm trước đã giảm 6–7%) |
| Ngày +1 | +16,2% và +12,2% | +0,2% và −0,4% |
| Đáy của BTC | chính là ngày 0 | ngày +24 và ngày +27 |
| RSI BTC trở lại trên 30 | sau 7 ngày và 1 ngày | sau 11 ngày và 8 ngày |
| Sau 30 ngày | +43,3% và +6,9% | +1,8% và −2,4% |

Dấu hiệu phân biệt sớm nhất là **ngày +1**: kiểu A bật mạnh ngay hôm sau, kiểu B gần như không nhúc nhích.

### Đợt 13/03/2020 (kiểu A) – BTC 4.800, RSI 15,3

| Ngày | BTC | RSI BTC | ETH | BNB | XRP | DOGE | 10 coin đầu | Coin RSI dưới 30 |
|---|---|---|---|---|---|---|---|---|
| −1 | +65,3% | 33 | +80,5% | +79,0% | +53,6% | +35,8% | +67,2% | 1/17 |
| 0 | 0 | 15,3 | 0 | 0 | 0 | 0 | 0 | 16/17 |
| +1 | +16,2% | 26 | +24,3% | +18,0% | +17,1% | +9,2% | +18,6% | 7/17 |
| +3 | +11,7% | 27 | +14,8% | +12,2% | +13,0% | +5,9% | +12,1% | 6/17 |
| +7 | +28,4% | 39 | +26,4% | +32,4% | +21,5% | +10,7% | +25,3% | 0/17 |
| +14 | +40,4% | 48 | +28,4% | +42,6% | +29,8% | +15,8% | +30,0% | 0/17 |
| +30 | +43,3% | 50 | +46,8% | +49,2% | +39,1% | +22,8% | +46,0% | 0/17 |

Một ngày mất gần 40%, gần như mọi coin cùng quá bán. Sáu ngày đầu giá giằng co trong khoảng +5% đến +16% và RSI vẫn dưới 30; từ ngày +7 mới bứt lên. Các coin đi sát BTC.

### Đợt 19/08/2023 (kiểu B) – BTC 26.054, RSI 18,6

| Ngày | BTC | RSI BTC | ETH | BNB | SOL | XRP | DOGE | 10 coin đầu | Coin RSI dưới 30 |
|---|---|---|---|---|---|---|---|---|---|
| −1 | +2,2% | 21 | +1,2% | +0,9% | +1,5% | 0,0% | −3,5% | −0,7% | 23/33 |
| 0 | 0 | 18,6 | 0 | 0 | 0 | 0 | 0 | 0 | 20/33 |
| +1 | +0,2% | 19 | +0,5% | +0,3% | +2,6% | +2,7% | +0,8% | +1,9% | 15/33 |
| +3 | +0,3% | 21 | +0,4% | −2,6% | −0,7% | +3,6% | −1,2% | +1,1% | 13/33 |
| +7 | 0,0% | 25 | −0,5% | +1,1% | −4,3% | +3,9% | −0,2% | +1,1% | 9/33 |
| +11 | +6,4% | 53 | +4,1% | +5,0% | +2,1% | +6,6% | +5,0% | +4,7% | 0/33 |
| +14 | −1,0% | 36 | −2,0% | −1,1% | −9,4% | −1,6% | +1,0% | −1,9% | 6/33 |
| +30 | +1,8% | 51 | −2,4% | +0,2% | −11,9% | −2,7% | −2,8% | −0,8% | 4/33 |

Giá đi ngang suốt 10 ngày trong biên độ dưới 2%, RSI bò từ 19 lên 27. Ngày +11 bật +6% trong một ngày rồi trả lại hết sau hai ngày. Đáy thật đến ở ngày +24 (−3,4%). Sau một tháng gần như về chỗ cũ.

### Đợt 06/02/2026 (kiểu A) – BTC 62.910, RSI 15,8

| Ngày | BTC | RSI BTC | ETH | BNB | SOL | XRP | DOGE | 10 coin đầu | Coin RSI dưới 30 |
|---|---|---|---|---|---|---|---|---|---|
| −1 | +16,3% | 23 | +17,6% | +14,6% | +17,6% | +24,5% | +17,3% | +17,0% | 21/46 |
| 0 | 0 | 15,8 | 0 | 0 | 0 | 0 | 0 | 0 | 36/46 |
| +1 | +12,2% | 33 | +12,9% | +8,0% | +11,6% | +21,0% | +11,3% | +12,0% | 6/46 |
| +3 | +11,8% | 34 | +14,4% | +5,2% | +11,0% | +17,8% | +9,2% | +10,9% | 13/46 |
| +7 | +5,3% | 29 | +6,6% | +1,0% | +0,1% | +12,3% | +5,1% | +6,3% | 14/46 |
| +9 | +11,0% | 38 | +14,2% | +4,0% | +12,4% | +24,3% | +25,5% | +19,7% | 0/46 |
| +14 | +6,5% | 34 | +6,7% | −0,1% | +5,3% | +15,8% | +11,2% | +10,0% | 3/46 |
| +30 | +6,9% | 45 | +7,8% | +2,0% | +6,2% | +11,7% | +1,6% | +4,8% | 0/46 |

Trước ngày 0 thị trường đã quá bán sẵn 5 ngày (RSI 23–29). Ngày 0 rơi thêm 14%, hôm sau lấy lại 12%. Sau cú bật, giá trả lại một nửa trong tuần đầu rồi đi ngang; cả tháng không vượt nổi mức của ngày −1.

### Đợt 04/06/2026 (kiểu B) – BTC 64.143, RSI 18,7

| Ngày | BTC | RSI BTC | ETH | BNB | SOL | XRP | DOGE | 10 coin đầu | Coin RSI dưới 30 |
|---|---|---|---|---|---|---|---|---|---|
| −1 | +4,1% | 22 | +2,6% | +4,8% | +3,7% | +0,9% | +1,5% | +2,5% | 18/48 |
| 0 | 0 | 18,7 | 0 | 0 | 0 | 0 | 0 | 0 | 16/48 |
| +1 | −0,4% | 18 | −2,3% | −2,6% | −3,8% | −2,7% | −3,1% | −5,8% | 21/48 |
| +3 | −5,1% | 15,5 | −13,4% | −7,4% | −13,1% | −9,0% | −10,4% | −12,9% | 24/48 |
| +7 | −4,1% | 24 | −10,6% | −5,5% | −11,8% | −8,7% | −9,2% | −12,5% | 20/48 |
| +12 | +3,4% | 44 | −0,9% | −0,4% | +3,3% | +3,1% | −3,6% | −2,8% | 0/48 |
| +14 | +0,6% | 39 | −3,4% | −3,1% | +0,6% | −1,2% | −6,0% | −5,1% | 0/48 |
| +30 | −2,4% | 48 | −3,0% | −7,5% | +15,0% | −5,5% | −15,2% | −6,2% | 0/48 |

RSI ở dưới 20 liền 4 ngày và xuống tới 15,5 ở ngày +3. Trong lúc BTC chỉ mất thêm 5%, các coin lớn mất 9–13%. Đỉnh hồi ở ngày +12 (+3,4%), rồi lại xuống đáy mới ở ngày +27 (−8,6%).

### Đợt 15/11/2026 (đang diễn ra) – BTC 64.150, RSI 19,7

| Ngày | BTC | RSI BTC | ETH | BNB | SOL | XRP | DOGE | 10 coin đầu | Coin RSI dưới 30 |
|---|---|---|---|---|---|---|---|---|---|
| −1 | +6,5% | 25 | +9,1% | +8,3% | +11,3% | +10,6% | +12,5% | +9,5% | 13/48 |
| 0 | 0 | 19,7 | 0 | 0 | 0 | 0 | 0 | 0 | 30/48 |
| +1 | +1,9% | 24 | +3,7% | +2,6% | +3,5% | +6,5% | +4,4% | +4,1% | 17/48 |
| +3 | +1,2% | 24 | +3,1% | +2,7% | +7,0% | +7,6% | +4,8% | +5,2% | 10/48 |
| +5 | −3,4% | 20 | −0,7% | −0,3% | +4,1% | +5,0% | +1,5% | +1,6% | 20/48 |
| +6 | −8,1% | 17,4 | −8,3% | −7,1% | −2,0% | −0,4% | −5,2% | −4,9% | 31/48 |

Ngày +1 chỉ bật +1,9%, tức giống kiểu B. Đến ngày +6 BTC đã thấp hơn ngày 0 là 8,1%, xấu hơn cả 4 đợt trước ở cùng thời điểm (ngày +6 của các đợt trước: +12,4%, +0,5%, +6,6%, −3,8%). Điểm khác lần này: các coin lớn đang giữ giá tốt hơn BTC (10 coin đầu −4,9%, XRP −0,4%, SOL −2,0%), ngược với đợt 06/2026.

### Trung bình 4 đợt đã kết thúc

| Ngày | BTC trung bình | BTC thấp nhất đến cao nhất | RSI BTC | 10 coin đầu | Tỷ lệ coin RSI dưới 30 |
|---|---|---|---|---|---|
| −1 | +22,0% | +2,2% đến +65,3% | 25 | +21,5% | 40% |
| 0 | 0 | | 17 | 0 | 67% |
| +1 | +7,0% | −0,4% đến +16,2% | 24 | +6,7% | 36% |
| +3 | +4,7% | −5,1% đến +11,8% | 24 | +2,8% | 38% |
| +7 | +7,4% | −4,1% đến +28,4% | 29 | +5,0% | 25% |
| +10 | +7,8% | +0,3% đến +21,2% | 34 | +5,1% | 5% |
| +14 | +11,6% | −1,0% đến +40,4% | 39 | +8,2% | 6% |
| +30 | +12,4% | −2,4% đến +43,3% | 48 | +10,9% | 3% |

Số trung bình bị đợt 3/2020 kéo lên rất mạnh; cột "thấp nhất đến cao nhất" cho thấy các đợt lệch nhau thế nào.

### Điều rút ra

- **RSI của BTC cần 1–11 ngày để trở lại trên 30**, và 11–32 ngày để trở lại 50. Ngay cả đợt hồi mạnh nhất (3/2020) RSI cũng nằm dưới 30 suốt 6 ngày.
- **Cả thị trường cùng quá bán:** ngày 0 trung bình 67% số coin có RSI dưới 30. Sau 8–11 ngày con số này về gần 0, kể cả ở những đợt giá không hồi – tức RSI hết quá bán không có nghĩa là giá đã lên lại.
- **Các coin lớn đi cùng BTC nhưng mạnh tay hơn:** khi bật thì bật bằng hoặc hơn BTC; khi trượt thì trượt sâu hơn (06/2026: BTC −5%, các coin lớn −9% đến −13%).
- **Ngày +1 là chỗ nhìn đầu tiên:** hai đợt bật trên 10% ngay hôm sau có đáy đúng ở ngày 0; hai đợt gần như đứng im hôm sau thì đáy thật đến sau 24–27 ngày.

**Giới hạn:** chỉ 4 đợt đã kết thúc, chia hai kiểu thì mỗi kiểu 2 đợt – đây là mô tả những gì đã xảy ra, không đủ để coi là quy luật. Các đợt đầu có ít coin hơn (17 coin năm 2020).

## Bước 23. Cảnh báo RSI riêng cho BTC

**Anh yêu cầu:** "Làm cảnh báo riêng RSI."

**Em làm:** `lavita\canh_bao\lavita_rsi_btc.py` – khi nến ngày của BTC vừa đóng (07:00 giờ Việt Nam) mà vượt một trong sáu mốc thì gửi một tin Telegram qua hệ cảnh báo tự động: RSI xuống dưới 30; xuống dưới 20; trở lại trên 30; lên trên 70; nến ngày tăng từ 10%; nến ngày giảm từ 10%. Mỗi ngày tối đa một tin (gộp các mốc cùng xảy ra), kèm câu "đã từng ra sao" lấy từ Bước 18–22 và tiền lệ tính từ lịch sử trong máy. Không báo lại mỗi ngày khi RSI vẫn nằm dưới mốc. 8 test.

**Thử trên dữ liệu thật:** ngày 07/02/2026 ra đúng tin "RSI trở lại trên 30 + nến ngày tăng từ 10%"; ngày 12/06/2026 ra "RSI trở lại trên 30"; nến đóng 21/11/2026 ra "RSI xuống dưới 20".

## Bước 24. Giá từ đỉnh giảm có nhanh hơn giá từ đáy đi lên không

**Anh yêu cầu:** nghiên cứu việc giá trên đỉnh giảm sẽ nhanh hơn giá ở đáy đi lên trong thị trường coin.

**Cách đo:** dùng thang log để hai chiều cân nhau (giảm 20% tương đương tăng 25%; giảm 30% tương đương tăng 43%; giảm 50% tương đương tăng 100%). Chia giá đóng nến ngày thành các sóng: một đỉnh được xác nhận khi giá giảm đủ ngưỡng từ đó, một đáy được xác nhận khi giá tăng đủ ngưỡng. So "số ngày từ đỉnh đến khi giảm đủ ngưỡng" với "số ngày từ đáy đến khi tăng đủ ngưỡng". 45 coin và riêng BTC.

**Số ngày để đi hết ngưỡng (sóng ở giữa), nến ngày:**

| Ngưỡng | 45 coin: từ đỉnh xuống | 45 coin: từ đáy lên | BTC: xuống | BTC: lên |
|---|---|---|---|---|
| giảm 20% / tăng 25% | 9 ngày (1.122 sóng) | 9 ngày (1.134 sóng) | 24 ngày (15 sóng) | 23 ngày (15 sóng) |
| giảm 30% / tăng 43% | 17 ngày (517 sóng) | 21 ngày (528 sóng) | 33 ngày (5 sóng) | 44 ngày (5 sóng) |
| giảm 50% / tăng 100% | 54 ngày (176 sóng) | 57 ngày (185 sóng) | quá ít | quá ít |

- Ở ngưỡng 20% và 50%: hai chiều gần bằng nhau. Ở ngưỡng 30%: giảm nhanh hơn khoảng 20%, đúng ở 28/41 coin.
- Theo giai đoạn: trước 2022 giảm nhanh hơn rõ (ngưỡng 50%: 30 so với 46 ngày); từ 2024 gần bằng nhau (63 so với 65 ngày).
- Tính trên cả sóng (từ đỉnh tới đáy, từ đáy tới đỉnh): sóng lên của các coin còn ngắn hơn và nhanh hơn sóng xuống (1,57% so với 1,26% mỗi ngày ở ngưỡng 30%).
- Khung 4 giờ cho kết quả tương tự.

**Ngày biến động lớn (thang log):**

| | Ngày giảm trên 10% | Ngày tăng trên 10% | Ngày xấu nhất | Ngày tốt nhất | Độ lệch |
|---|---|---|---|---|---|
| 45 coin (83.009 ngày) | 2.363 | 2.685 | −52% | +392% | +0,56 |
| BTC (2.632 ngày) | 19 | 15 | −40% | +20% | −1,46 |

- BTC: ngày sập lớn hơn hẳn ngày bật (−40% so với +20%) – đây là chỗ nhận định của anh đúng rõ nhất.
- Các coin nhỏ thì ngược lại: ngày tăng cực lớn nhiều hơn ngày giảm cực lớn.
- Cửa sổ 7 ngày của BTC: 1% xấu nhất là −21%, 1% tốt nhất là +24%. Cửa sổ 30 ngày: −35% và +55%.

**Sau một ngày giảm mạnh thì hôm sau hay bật lại; sau một ngày tăng mạnh thì không:**

| Ngày biến động trên 10% | Hôm sau tăng | Trung bình hôm sau |
|---|---|---|
| 45 coin, sau ngày giảm (2.359 ngày) | 58% | +1,46% |
| 45 coin, sau ngày tăng (2.685 ngày) | 45% | +0,09% |
| BTC, sau ngày giảm (19 ngày) | 68% | +2,17% |
| BTC, sau ngày tăng (15 ngày) | 40% | −0,31% |

**Kết luận:** nhận định "giảm từ đỉnh nhanh hơn tăng từ đáy" chỉ đúng một phần. Đúng với BTC ở cú sập một ngày và ở mức giảm cỡ 30%; đúng hơn ở giai đoạn trước 2022. Tính chung trên thang log thì hai chiều đi với tốc độ gần bằng nhau, và với các coin nhỏ thì chiều lên còn có nhiều ngày cực lớn hơn. Cảm giác "giảm nhanh hơn" một phần đến từ phép tính phần trăm: giảm 50% rồi phải tăng 100% mới về chỗ cũ.

**Giới hạn:** đỉnh và đáy chỉ biết sau khi giá đã đảo chiều đủ ngưỡng, nên đây là mô tả hình dạng thị trường, không dùng để vào lệnh. BTC chỉ có 3–15 sóng tùy ngưỡng. Danh sách coin là top 50 hiện tại nên chiều lên có phần được thổi lên.

## Bước 25. Tìm cách bán gần đỉnh – áp dụng cho BTC

**Anh yêu cầu:** "Tôi muốn tìm phương án để bán gần đỉnh. Áp dụng BTC."

**Cách đo:** BTC nến ngày (2.633 nến từ 09/2019). Thử 25 cách báo bán, mỗi cách chỉ dùng dữ liệu có tới lúc báo; các lần báo cách nhau dưới 10 ngày gộp làm một. Chấm mỗi lần báo bằng ba số:
- **Cách đỉnh:** giá lúc báo so với giá đóng cao nhất trong 90 ngày trước và 90 ngày sau (0% = đúng đỉnh).
- **Bỏ lỡ:** sau khi báo, giá còn lên thêm tối đa bao nhiêu trước khi rơi 20% dưới giá báo.
- **Né được:** giá thấp nhất trong 90 ngày sau so với giá báo.

Một lần báo được tính là **gần đỉnh** khi cách đỉnh không quá 10% và bỏ lỡ không quá 10%. Ngoài ra, với 13 **đỉnh lớn** (sau đó giá giảm từ 20%), xem cách nào có báo trong vòng 21 ngày quanh đỉnh và ở giá nào.

**13 đỉnh lớn của BTC trông thế nào lúc tạo đỉnh:** RSI nến ngày từ 62 đến 90, đỉnh ở giữa khoảng 68; chỉ 4/13 đỉnh có RSI trên 75. Giá so với đường trung bình 200 ngày từ −26% đến +183%. Tức là không có một mức "quá mua" chung cho các đỉnh.

**Kết quả chính:**

| Cách báo | Số lần | Gần đỉnh | Bỏ lỡ (lần ở giữa) | Bắt được trong 13 đỉnh lớn | Giá bán so với đỉnh | Sớm / muộn |
|---|---|---|---|---|---|---|
| Bán vào một ngày bất kỳ (để so) | | 14% | +41,8% | | | |
| RSI ngày lên trên 70 | 32 | 19% | +104,7% | 7 | −0,9% | sớm 7 ngày |
| RSI ngày lên trên 80 | 15 | 13% | +182,8% | 3 | −21,9% | sớm 11 ngày |
| RSI ngày rơi xuống khỏi 70 | 31 | 23% | +69,5% | 9 | −4,9% | muộn 1 ngày |
| RSI tuần lên trên 80 | 5 | 0% | +139,1% | 2 | −23,0% | sớm 12 ngày |
| Giá cao hơn MA200 từ 30% | 16 | 19% | +182,1% | 2 | −9,7% | sớm 9 ngày |
| Phân kỳ âm RSI | 19 | 32% | +35,1% | 5 | 0,0% | đúng ngày |
| Giảm 5% từ đỉnh 90 ngày | 36 | 28% | +26,0% | 12 | −7,5% | muộn 3 ngày |
| Giảm 8% từ đỉnh 90 ngày | 33 | 21% | +44,1% | 10 | −10,8% | muộn 3 ngày |
| Giảm 10% từ đỉnh 90 ngày | 26 | 0% | +36,9% | 10 | −11,0% | muộn 4 ngày |
| Đóng dưới MA20 sau khi lập đỉnh 90 ngày | 35 | 26% | +43,7% | 12 | −9,6% | muộn 4 ngày |
| Đóng dưới MA50 sau khi lập đỉnh 90 ngày | 25 | 20% | +18,0% | 8 | −10,6% | muộn 11 ngày |
| MA20 cắt xuống MA50 | 26 | 12% | +25,3% | 9 | −11,7% | muộn 17 ngày |
| +DI cắt xuống −DI khi ADX trên 25 | 22 | 18% | +40,4% | 7 | −11,1% | muộn 6 ngày |

**Điều rút ra:**

1. **Không cách nào bán gần đỉnh một cách ổn định.** Tốt nhất cũng chỉ khoảng 1/3 số lần báo là gần đỉnh (bán bừa: 14%).
2. **Các cách báo "quá nóng" (RSI cao, giá xa đường trung bình) báo quá sớm.** Sau khi RSI ngày lên trên 80, giá còn lên thêm +183% ở lần điển hình. Chúng phù hợp để biết thị trường đang mạnh, không phải để bán.
3. **Các cách "đi sau đỉnh" bắt được gần hết các đỉnh lớn nhưng báo giả nhiều.** "Giảm 5% từ đỉnh 90 ngày" và "đóng dưới MA20" có mặt ở 12/13 đỉnh lớn, bán ở giá thấp hơn đỉnh 7,5–9,6%, muộn 3–4 ngày. Đổi lại, 36 lần báo chỉ có 13 đỉnh thật; các lần báo giả trong đợt tăng 2020–2021 và 2023–2024 bỏ lỡ hàng trăm phần trăm.
4. **Phân kỳ âm RSI là cách duy nhất từng trúng đúng ngày đỉnh** (5/13 đỉnh lớn), nhưng chỉ bắt được 5 đỉnh và cũng báo giả nhiều trong đợt tăng mạnh.
5. **Kết quả phụ thuộc mạnh vào giai đoạn.** "Giảm 5% từ đỉnh 90 ngày": trước tháng 12/2024 có 25 lần báo, 3 lần gần đỉnh; từ tháng 12/2024 có 11 lần báo, 7 lần gần đỉnh. Trong thị trường tăng dài các cách này liên tục bán hớ; trong thị trường đi ngang rồi giảm thì chúng làm tốt.

**Kết luận:** bán đúng đỉnh không làm được bằng các chỉ số thông dụng. Thứ làm được là bán sau đỉnh khoảng 5–10% bằng một quy tắc đi sau giá, và chấp nhận rằng trong thị trường tăng mạnh quy tắc đó sẽ báo giả nhiều lần.

**Giới hạn:** một coin, 13 đỉnh lớn, 7 năm; "gần đỉnh" được chấm bằng dữ liệu về sau nên chỉ dùng để so các cách với nhau; chưa đo phần mua lại sau khi bán, nên chưa biết một chiến lược trọn vẹn sẽ ra sao; chưa trừ phí.

## Bước 26. Chiến lược trọn vẹn cho BTC: bán theo quy tắc đi sau giá rồi mua lại

**Anh yêu cầu:** "Đo tiếp."

**Cách đo:** BTC nến ngày từ 21/03/2020 đến 21/11/2026. Đang giữ thì bán theo một trong 10 quy tắc; đang đứng ngoài thì mua lại theo một trong 12 quy tắc; tổng 120 tổ hợp. Khớp ở giá đóng nến ngày có tín hiệu, phí 0,1% mỗi lần mua hoặc bán. Chọn tổ hợp trên dữ liệu trước 2024, rồi xem dữ liệu từ 2024.

**Mốc so sánh – giữ suốt:** trước 2024 lời +66% mỗi năm, sụt sâu nhất 77%; từ 2024 +12% mỗi năm, sụt 53%; cả kỳ +40% mỗi năm (vốn nhân 9,5 lần), sụt 77%.

**Tổng quan 120 tổ hợp:**

| | Trước 2024 | Từ 2024 | Cả hai giai đoạn |
|---|---|---|---|
| Sụt nhỏ hơn giữ suốt | 120/120 | 115/120 | |
| Lời mỗi năm cao hơn giữ suốt | 13/120 | 46/120 | 8/120 |

Tức là gần như tổ hợp nào cũng giảm được mức sụt, nhưng rất ít tổ hợp lời hơn giữ suốt ở cả hai giai đoạn.

**Các tổ hợp đứng đầu (chọn theo lời chia cho mức sụt, trước 2024):**

| Bán khi | Mua lại khi | Trước 2024 | Từ 2024 | Cả kỳ | Số lần bán | Thời gian giữ coin |
|---|---|---|---|---|---|---|
| (giữ suốt) | | +66%/năm, sụt 77% | +12%/năm, sụt 53% | +40%/năm, sụt 77%, ×9,5 | 0 | 100% |
| đóng dưới MA50 | ADX báo TĂNG | +89%/năm, sụt 25% | +8%/năm, sụt 31% | +48%/năm, sụt 31%, ×13,7 | 23 | 38% |
| đóng dưới MA50 | đóng trên MA200 | +82%/năm, sụt 33% | +24%/năm, sụt 29% | +54%/năm, sụt 33%, ×17,7 | 40 | 44% |
| đóng dưới MA50 | đóng trên MA50 | +82%/năm, sụt 58% | +30%/năm, sụt 26% | +57%/năm, sụt 58%, ×20,3 | 65 | 55% |
| MA20 dưới MA50 | đóng trên MA200 | +61%/năm, sụt 27% | +22%/năm, sụt 39% | +43%/năm, sụt 39%, ×10,6 | 19 | 45% |
| giảm 5% từ đỉnh 90 ngày | hồi 20% từ đáy sau khi bán | +43%/năm, sụt 19% | +5%/năm, sụt 20% | +25%/năm, sụt 20%, ×4,5 | 26 | 15% |

**Theo từng năm** (giữ suốt so với "bán khi đóng dưới MA50, mua lại khi ADX báo TĂNG"):

| Năm | Giữ suốt | Chiến lược |
|---|---|---|
| 2020 (từ 21/03) | +365% | +148% |
| 2021 | +63% | +160% |
| 2022 | −65% | −8% |
| 2023 | +154% | +84% |
| 2024 | +120% | +42% |
| 2025 | −5% | −5% |
| 2026 (đến 21/11) | −33% | −6% |

**Điều rút ra:**

1. **Đây là cách giảm rủi ro, không phải cách kiếm thêm.** Năm thị trường tăng mạnh (2020, 2023, 2024) chiến lược chỉ được khoảng một nửa so với giữ suốt; năm giảm (2022, 2026) nó né được phần lớn.
2. **Đa số lần bán là bán hớ nhẹ.** Ở tổ hợp đứng đầu, chỉ 32% số lần mua lại được ở giá thấp hơn giá bán; lần ở giữa mua lại cao hơn 5,3%. Lợi ích đến từ vài lần né cú giảm lớn: bán 04/2021 mua lại thấp hơn 30%; bán 11/2021 thấp hơn 23%; bán 02/2022 thấp hơn 51%; bán 10/2025 thấp hơn 20%; bán 01/2026 thấp hơn 18%.
3. **Quy tắc bán "đóng dưới MA50" tốt nhất trong 10 quy tắc bán.** Các quy tắc "giảm X% từ đỉnh 90 ngày" – vốn bắt đỉnh tốt ở Bước 25 – lại cho kết quả trọn vẹn kém hơn, vì chúng bán và mua lại quá nhiều lần.
4. **Hai cách mua lại không dùng được:** "mua lại khi RSI ngày dưới 30" (gần như không bao giờ giữ coin) và "mua lại khi giá vượt lại giá đã bán" (luôn mua lại cao hơn).
5. **Lúc đo:** cả ba tổ hợp đứng đầu đều đang đứng ngoài, lần bán gần nhất là 23/10/2026 ở giá 81.416; giá lúc đo 58.952.

**Giới hạn:** tổ hợp đứng đầu được chọn từ 120 tổ hợp nên có phần may mắn – ở giai đoạn kiểm nó chỉ +8% mỗi năm, thấp hơn giữ suốt (+12%). Chỉ một coin, một đoạn lịch sử, khoảng 20–40 lần bán. Điểm bắt đầu 21/03/2020 nằm ngay sau đáy nên con số giữ suốt rất cao. Khớp ở giá đóng nến ngày; chưa tính thuế và trượt giá.

---

## Những điều chưa làm, chưa chắc

- **Chưa kiểm** các đặc điểm ở Bước 9–10 có riêng cho lúc ADX báo TĂNG không, hay là hiện tượng "lùi rồi bật" chung của giá.
- **Chưa kiểm kỹ** hai quan sát: khung ngày phụ thuộc BTC; giờ trong ngày ở khung 4 giờ và 8 giờ.
- **Chưa thử** ngưỡng ADX khác 25 và chu kỳ khác 14.
- **RSI:** chưa đo phân kỳ RSI; chưa loại ảnh hưởng của danh sách coin "sống sót"; các nhóm "ngày thứ 3 trở đi" chỉ có 9–22 lần; riêng BTC nến ngày chỉ có 4–5 đợt dưới 20.
- **Luật ở Bước 13** được chọn sau khi đã nhìn nhiều kết quả, nên số quá khứ có phần lạc quan. Chỉ số liệu "từ khi theo dõi" trong sổ mới là kiểm chứng thật; cần đủ 100 lần mới kết luận.
- **Phí thật** có thể cao hơn 0,2% khi giá chạy nhanh; chưa tính trượt giá.
- **Số liệu xu hướng trên trang đang trễ 1–3 giờ** do lần cập nhật chạy lâu; chưa sửa.
- Bộ test toàn bộ chạy lúc 06 giờ 22/11: 422 test đạt (4 bỏ qua, 1 lỗi đã biết trước).
- Một test có sẵn (`test_p6_khoa`) hỏng nếu chạy đúng Chủ nhật 05–06 giờ; không liên quan phần này, chưa sửa.

## Mã và dữ liệu nằm ở đâu

| Thứ | Nơi |
|---|---|
| So 7 cách tính xu hướng | `lavita\nghien_cuu\lavita_so_xu_huong.py`, kết quả `thong_ke\so_xu_huong.json` |
| Tính ADX mỗi giờ | `lavita\tin_hieu\lavita_adx.py`, kết quả `reports\adx\hien_tai.json` |
| Trang ADX | `giao_dien\trang_adx.py` |
| Luật trong sổ | `lavita\canh_bao\lavita_theo_doi.py` (phần "luat ADX"), sổ `data\tin_hieu_theo_doi.json` |
| Test | `tests\test_h1_so_xu_huong.py`, `test_h2_adx.py`, `test_h3_so_adx.py` |
| Tổ hợp ADX + vùng giá trong sổ | `lavita\canh_bao\lavita_theo_doi.py` (phần "to hop ADX + VUNG GIA"), test `tests\test_h5_so_vung_gia.py` |
| Script đo của Bước 2, 6–12, 15, 17–20, 22, 24–26 (chạy một lần, không có test) | `docs\h_adx_script\` |

Cách chạy lại một script đo, ví dụ Bước 12:

```
.venv\Scripts\python.exe docs\h_adx_script\luat_cham.py <thư mục mã> data\btc.sqlite 1d
```
