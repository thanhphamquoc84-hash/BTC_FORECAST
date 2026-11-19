# Crypto Forecast v1.5 — Dự báo vùng giá BTC, ETH, SOL, BNB và top 50 coin

Hệ thống chạy 24/7 trên máy của bạn: tự lấy dữ liệu, dự báo **vùng giá theo xác suất** cho 4 khung (1 giờ, 1 ngày, 1 tuần, 1 tháng), tự chấm điểm độ chính xác, và gửi báo cáo cùng cảnh báo qua Telegram.

- **Watchlist** (mặc định BTC, ETH, SOL, BNB): báo cáo chi tiết đủ 4 khung, cảnh báo khi giá phá vùng.
- **Top 50 vốn hóa**: một bảng gọn gồm biên độ dự kiến 1 ngày và 1 tuần, xác suất tăng 1 tuần, và danh sách coin đáng chú ý.

> **Kỳ vọng thực tế:** Không mô hình nào dự báo đúng *mức giá* một cách ổn định. Hệ thống này trả lời câu hỏi "với xác suất 70%/90%, giá nằm trong vùng nào", và tự đo xem vùng đó có trúng đúng tỷ lệ hay không. Xác suất tăng chỉ được hiển thị như tín hiệu khi mô hình đã chứng minh có ích trên dữ liệu ngoài mẫu; nếu không, báo cáo ghi rõ đó chỉ là tần suất lịch sử.

## 1. Báo cáo Telegram (07:00 mỗi ngày)

Báo cáo gồm 3 phần, gửi thành các tin liên tiếp.

**1. Tin đầu:** sự kiện 10 ngày tới (FOMC, CPI, ngày đáo hạn quyền chọn) và độ tin cậy gộp của mọi coin.

**2. Mỗi coin trong watchlist một tin**, ví dụ:
```
ETH · 2.377
1 giờ: 2.361 – 2.392 (70%)
   2.350 – 2.403 (90%)
   ⚪ tăng ~51% (tần suất lịch sử)
1 ngày: 2.300 – 2.452 (70%) ...
1 tuần / 1 tháng ...
🎯 1h 71%/90% · 1d 69%/89%
```

**3. Bảng top 50:**
```
Coin           Giá  1 ngày  1 tuần  ↑1T
BTC         80.710   ±1,9%   ±4,9%  52%
ETH          2.377   ±2,6%   ±6,8%    –
SOL         185,23   ±3,4%   ±9,1%  54%
...
⚡ Biến động dự kiến lớn nhất (1 ngày): ...
🟢 Nghiêng tăng 1 tuần: ...   🔴 Nghiêng giảm 1 tuần: ...
```

Cách đọc bảng:
- **±%** là nửa độ rộng vùng 70%. Ví dụ ±3,4% nghĩa là khoảng 70% khả năng giá sau 1 ngày nằm trong khoảng ±3,4% quanh giá hiện tại. Dùng con số này để đặt cắt lỗ hoặc chọn giá thực hiện quyền chọn.
- **↑1T** là xác suất tăng sau 1 tuần. Dấu "–" nghĩa là mô hình không chứng minh được có ích, nên coi như 50/50.

**Cảnh báo:** khi giá một coin trong watchlist phá vùng 90% của khung 1 giờ hoặc 1 ngày (kiểm tra mỗi 5 phút), và nhắc 24 giờ, 1 giờ trước các sự kiện vĩ mô.

## 2. Cài đặt

Yêu cầu:
- Python 3.10 trở lên, máy chạy liên tục.
- Truy cập được api.binance.com, fapi.binance.com, deribit.com, api.coingecko.com và api.telegram.org.
- Với top 50: khoảng 2 GB RAM và 2 GB ổ đĩa.

### Windows
1. Giải nén, chạy `deploy\setup_windows.bat` (cài thư viện, tạo `.env`, kiểm thử, tải lịch sử, huấn luyện, dự báo lần đầu).
2. Chạy `deploy\run_daemon_windows.bat` để hệ thống chạy 24/7. Muốn tự chạy khi bật máy: vào Task Scheduler, chọn trigger "At startup", trỏ tới file này.

### Linux
```bash
cd /opt/btc_forecast
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env && nano .env         # điền Telegram
python run.py selftest                     # kiểm thử dữ liệu giả, ~1 phút
python run.py coins                        # xem danh sách coin sẽ theo dõi
python run.py init                         # tải lịch sử: ~15 phút (4 coin) đến ~1 giờ (top 50)
python run.py train                        # huấn luyện: ~20–40 giây/coin
python run.py forecast                     # dự báo + gửi báo cáo đầu tiên
sudo cp deploy/btc-forecast.service /etc/systemd/system/   # sửa User/đường dẫn trước
sudo systemctl daemon-reload && sudo systemctl enable --now btc-forecast
```

**Mẹo:** muốn chạy thử nhanh, đặt `universe_size: 0` trong `config.yaml` để chỉ chạy watchlist. Sau đó bật lại 50 và chạy `init` + `train`.

### Tạo bot Telegram
1. Nhắn **@BotFather**, gõ `/newbot`, lấy **token**.
2. Nhắn một tin bất kỳ cho bot vừa tạo.
3. Mở `https://api.telegram.org/bot<TOKEN>/getUpdates` và tìm `"chat":{"id": ...}`. Đó là **chat_id**.
4. Điền cả hai vào `.env`, rồi chạy `python run.py testtg`.

### Nâng cấp từ v1.0
Chép đè mã mới, **giữ nguyên** thư mục `data/` và file `.env`. Lần chạy đầu tiên, CSDL tự nâng cấp (dữ liệu BTC cũ được giữ). Sau đó chạy `python run.py init` rồi `python run.py train` để tải và huấn luyện các coin mới.

## 3. Lệnh

| Lệnh | Việc làm |
|---|---|
| `python run.py selftest` | Kiểm thử toàn hệ thống bằng dữ liệu giả (không cần mạng) |
| `python run.py coins` | Làm mới và in danh sách coin (watchlist + top N) |
| `python run.py init` | Tải lịch sử mọi coin (chạy lần đầu hoặc sau khi thêm coin) |
| `python run.py train` | Huấn luyện lại; kết quả ở `models/<COIN>/metrics.json` |
| `python run.py forecast` | Cập nhật dữ liệu, dự báo, gửi báo cáo |
| `python run.py report` | Gửi lại báo cáo mới nhất |
| `python run.py daemon` | Chạy 24/7 theo lịch |
| `python run.py testtg` | Gửi tin thử Telegram |
| `python run.py liqdata` | Tải lịch sử OI nhiều năm cho bản đồ thanh lý (v1.2) |
| `python run.py liqstudy` | Kiểm định giá có bị hút về vùng thanh lý; báo cáo ở `reports/` (v1.2) |
| `python run.py liqselftest` | Kiểm thử phép kiểm định bằng dữ liệu giả (v1.2) |
| `python run.py trend` | Trạng thái xu hướng 4 khung, mốc gãy cho watchlist (v1.3) |
| `python run.py trendstudy` | Kiểm định lịch sử tín hiệu xu hướng và đổi chiều; báo cáo ở `reports/` (v1.3) |
| `python run.py trendselftest` | Kiểm thử module xu hướng bằng dữ liệu giả (v1.3) |
| `python run.py rs` | Bảng mạnh/yếu so với BTC 4 khung cho top 50; báo cáo `reports/rs_vs_btc.html` + `.csv` (v1.4) |
| `python run.py rsstudy` | Như `rs` + kiểm định: coin mạnh có mạnh tiếp không (v1.4) |
| `python run.py rsselftest` | Kiểm thử module mạnh/yếu bằng dữ liệu giả (v1.4) |
| `python run.py rebound` | BTC có đang hồi từ đáy 24 giờ không + 10 coin top 50 nên chọn (v1.5) |
| `python run.py reboundstudy` | Kiểm định 6 cách chọn coin khi BTC hồi; báo cáo `reports/rebound_study.html` (v1.5) |
| `python run.py reboundselftest` | Kiểm thử module chọn coin khi BTC hồi bằng dữ liệu giả (v1.5) |

Thêm `--only ETHUSDT,SOLUSDT` để chỉ chạy `init`/`train`/`forecast` cho vài coin (BTC luôn đi kèm).

Lịch của daemon (giờ Việt Nam):
- **Phút 02 mỗi giờ:** cập nhật dữ liệu, chấm điểm, dự báo mọi coin.
- **Mỗi 5 phút:** canh giá watchlist.
- **07:00:** gửi báo cáo ngày.
- **03:15 Chủ nhật:** làm mới top 50 và huấn luyện lại (khoảng 20–40 phút với 50 coin).

## 4. Cách hệ thống dự báo

1. **Độ biến động nền:** trộn GARCH(1,1) Student-t (từ lịch sử giá theo giờ) với IV DVOL của Deribit. Chỉ BTC và ETH có DVOL; các coin khác dùng GARCH.
2. **Chuẩn hóa:** lợi nhuận tương lai được chia cho độ biến động nền.
3. **Học máy phân vị:** Gradient Boosting dự báo các phân vị 5/15/50/85/95%. Mỗi coin có mô hình riêng. Đặc trưng gồm:
   - Giá, khối lượng, phái sinh (funding, OI, Long/Short), quyền chọn, ETF, on-chain, lịch sự kiện.
   - **Đặc trưng liên coin** cho altcoin: lợi nhuận và biến động của BTC, DVOL BTC, beta và tương quan với BTC trong 30 ngày, sức mạnh tương đối 7 ngày. Lý do: altcoin phần lớn đi theo BTC.
4. **Hiệu chỉnh conformal (CQR):** vùng 70% và 90% được chỉnh theo sai số thực tế của giai đoạn gần nhất, để trúng đúng tỷ lệ.
5. **Tự kiểm định:** học máy chỉ được dùng khi thắng mô hình nền trên dữ liệu ngoài mẫu. Xác suất tăng được co về tần suất gốc theo mức độ thực sự có ích.
6. **Coin lịch sử ngắn:** giai đoạn hiệu chỉnh tự co lại (tối đa 30% dữ liệu, nhưng luôn có ít nhất 8 cửa sổ độc lập). Khung nào không đủ dữ liệu thì bỏ qua và ghi rõ trong báo cáo. Ví dụ: khung 1 tháng cần khoảng 13 tháng lịch sử.
7. **Chống nhìn trước tương lai:** mỗi đặc trưng chỉ dùng dữ liệu đã biết khi nến đóng; dữ liệu ETF và on-chain được lùi 1 ngày; có khoảng trống giữa tập huấn luyện và tập kiểm định.

## 5. Nguồn dữ liệu

| Dữ liệu | Nguồn | Coin | Lịch sử |
|---|---|---|---|
| Nến giá + khối lượng | Binance Spot (dự phòng data-api.binance.vision) | mọi coin | từ 2019 hoặc ngày niêm yết |
| Funding, OI, Long/Short | Binance Futures | coin có hợp đồng vĩnh cửu | funding đầy đủ; OI, L/S chỉ 30 ngày, tự tích lũy |
| DVOL, Put/Call, max pain | Deribit | BTC, ETH | DVOL từ 03/2021; PCR tự tích lũy |
| Dòng tiền ETF | farside.co.uk | BTC, ETH | từ khi ETF ra đời |
| On-chain | blockchain.info | BTC | nhiều năm |
| Danh sách top vốn hóa | CoinGecko (dự phòng: top khối lượng Binance) | — | làm mới mỗi tuần |
| FOMC, CPI | `events.yaml` (nhập tay) | mọi coin | đáo hạn quyền chọn tự tính |

**Cần làm định kỳ:** cập nhật lịch CPI trong `events.yaml` theo bls.gov, và kiểm tra lịch FOMC năm 2027 khi Fed công bố.

## 6. Giới hạn cần biết

- Altcoin có tin riêng (niêm yết, mở khóa token, hack) mà dữ liệu không thấy trước, nên vùng 90% sẽ trượt thường xuyên hơn so với BTC.
- Coin mới niêm yết có ít dữ liệu, nên phần lớn sẽ dùng mô hình nền.
- Top 50 thay đổi theo tuần. Coin rời top vẫn giữ dữ liệu cũ nhưng không được dự báo nữa.
- Đây là công cụ hỗ trợ quyết định, **không phải tín hiệu vào lệnh tự động**.

## 7. Bản đồ thanh lý và kiểm định "giá bị hút về vùng nhiều lệnh" (v1.2)

**Câu hỏi:** giá có xu hướng dịch chuyển về vùng tập trung nhiều lệnh Long/Short (vùng sẽ bị thanh lý) không?

**Bước 1 — Ước lượng bản đồ thanh lý.** Sàn không công bố vị thế, nên hệ thống ước lượng như các bản đồ thương mại, nhưng công khai mọi giả định:
- Mỗi giờ, phần OI tăng thêm (không tính phần giảm do thanh lý) được coi là vị thế mới, mở ở giá trung bình nến.
- Chia Long/Short theo tỷ phần mua chủ động trên futures. Rải theo đòn bẩy giả định 5x–100x.
- Mức thanh lý Long = giá vào × (1 − 1/đòn bẩy + 0,5%), Short = giá vào × (1 + 1/đòn bẩy − 0,5%).
- Khi giá chạm mức, khối lượng đó bị xóa (đã thanh lý). Vị thế cũ đóng dần, bán rã 7 ngày.
- Lịch sử OI nhiều năm lấy từ kho công khai **data.binance.vision** (API thường chỉ có 30 ngày).

**Bước 2 — Kiểm định so với mức ngẫu nhiên.** Cụm thanh lý luôn nằm sát giá ở cả hai phía, nên "giá chạm cụm" xảy ra rất thường xuyên dù không có lực hút nào. Phép thử đúng phải so với 50/50:

| Phép thử | Câu hỏi |
|---|---|
| T1 | Độ mất cân bằng thanh lý ±5% có tương quan với lợi nhuận 4h / 24h / 72h tới? |
| T2 | Khi phía trên nhiều Short bị thanh lý hơn, giá chạm +2% (hoặc +4%) trước −2% nhiều hơn? |
| T3 | Khi một phía có cụm lớn hơn hẳn (≥ 1,5 lần), giá chạm cụm đó trước điểm đối xứng phía bên kia? |
| T4 | Mật độ thanh lý gần giá cao → biên độ 24h tới lớn hơn? (so trong cùng trạng thái biến động) |

Kết luận "Có bằng chứng" chỉ khi khoảng tin cậy 99% (bootstrap khối) loại trừ "không hiệu ứng" **và** hai nửa thời gian cùng dấu. Báo cáo kèm bảng độ nhạy: đổi giả định đòn bẩy và thời gian giữ lệnh, kết luận có giữ không.

**Cách chạy:**
```bash
python run.py liqselftest    # ~15 giây: kiểm tra phép kiểm định phát hiện đúng / không báo nhầm
python run.py liqdata        # tải OI nhiều năm cho watchlist (lần đầu ~3–5 phút/coin)
python run.py liqstudy       # chạy kiểm định, mở reports/liq_study_BTCUSDT.html
```
`init` cũng tự tải dữ liệu này; daemon cập nhật mỗi ngày lúc 07:00. Các đặc trưng bản đồ thanh lý được đưa vào mô hình dự báo, và chỉ được dùng nếu giúp mô hình tốt hơn trên dữ liệu ngoài mẫu (như mọi đặc trưng khác). Tin Telegram của mỗi coin watchlist có thêm dòng: 🧲 Cụm thanh lý ước lượng: Short … · Long …

**Đã kiểm thử bằng dữ liệu giả:** thị trường giả có lực hút về vùng thanh lý → T1 (4h, 24h) và T2 (±2%) báo "Có bằng chứng"; thị trường giả không có lực hút → mọi phép thử "Không có bằng chứng". Phép T4 ban đầu báo nhầm ở thị trường không có hiệu ứng (vị thế tích tụ khi thị trường yên, và sau giai đoạn yên biến động thường tăng lại); đã sửa bằng cách so trong cùng trạng thái biến động.

## 8. Trạng thái xu hướng và điểm đổi chiều (v1.3)

Mỗi khung dùng nến riêng, **chỉ tính nến đã đóng**, và chấm 3 tiêu chí (mỗi tiêu chí −1 / 0 / +1):

| Khung | Nến | MA | Đỉnh/đáy xác nhận sau | Khoảng kiểm định |
|---|---|---|---|---|
| Giờ | 1h | 50 nến (≈ 2 ngày) | 5 nến | 12 giờ |
| Ngày | 4h | 150 nến (= 25 ngày) | 3 nến | 3 ngày |
| Tuần | 1 ngày | 99 nến (MA99 trên biểu đồ ngày Binance) | 3 nến | 2 tuần |
| Tháng | 1 tuần | 50 nến (≈ 1 năm) | 2 nến | 8 tuần |

1. **Cấu trúc:** đỉnh cao dần và đáy cao dần = +1; đỉnh thấp dần và đáy thấp dần = −1. Đóng nến dưới đáy gần nhất là **gãy cấu trúc tăng** (−1 ngay), đóng nến trên đỉnh gần nhất là **gãy cấu trúc giảm** (+1 ngay).
2. **Đường trung bình:** giá trên MA và MA dốc lên = +1; dưới MA và MA dốc xuống = −1.
3. **Động lượng:** lợi nhuận trong nửa chiều dài MA, bỏ qua vùng nhiễu ±0,25σ.

Tổng ≥ +2 là **TĂNG**, ≤ −2 là **GIẢM**, còn lại **ĐI NGANG**. Cảnh báo sớm (cấp 1): phân kỳ RSI tại hai đỉnh/đáy gần nhất, giá cách MA xa hơn 95% các lần trước.

**Tín hiệu đổi chiều có 2 cấp:** cấp 2 là gãy cấu trúc (sớm, hay báo nhầm), cấp 3 là đổi hẳn trạng thái TĂNG ↔ GIẢM (muộn, chắc hơn). Lệnh `trendstudy` đo trên toàn bộ lịch sử: tỷ lệ đi đúng hướng so với mức đoán bừa, tỷ lệ báo nhầm, và **đến muộn bao nhiêu** (giá đã chạy bao xa từ đỉnh/đáy khi có tín hiệu).

Tin Telegram của mỗi coin có thêm:
```
📈 Xu hướng: Giờ ▼ · Ngày ▼ · Tuần ▲ · Tháng ▲
   Ngày: GIẢM · đảo lên nếu đóng nến trên 83.400
   Tuần: TĂNG · gãy nếu đóng nến dưới 74.800 · ⚠️ phân kỳ âm
```
Khi một khung (mặc định ngày, tuần, tháng) đổi trạng thái hoặc gãy cấu trúc, hệ thống gửi cảnh báo riêng, mỗi sự kiện một lần.

**Đã kiểm thử:**
- Trạng thái tính trên dữ liệu bị cắt tại t trùng với trạng thái tại t khi có toàn bộ dữ liệu (không nhìn trước).
- Trên dữ liệu giả có các giai đoạn tăng/giảm thật, khung tuần khớp giai đoạn thật 65% khi báo TĂNG/GIẢM, báo ngược hẳn 6%.
- Trên bước ngẫu nhiên, trạng thái không "báo trước" được lợi nhuận.

## 9. Mạnh / yếu so với BTC theo giờ, ngày, tuần, tháng (v1.4)

**Bốn khung**: 1 giờ, 24 giờ, 7 ngày, 30 ngày — tính tại giờ đóng nến gần nhất, cho top N coin theo khối lượng USDT 30 ngày (mặc định N = `universe_size`).

**Ba thước đo cho mỗi khung**
- **Chênh lệch thô** = lợi nhuận coin − lợi nhuận BTC. Đúng bằng biến động của biểu đồ COIN/BTC.
- **Alpha** = lợi nhuận coin − β × lợi nhuận BTC, với β hồi quy 30 ngày theo giờ. Coin β cao (thường là altcoin nhỏ) tự động "hơn BTC" khi thị trường lên và "kém BTC" khi xuống — đó là đòn bẩy theo thị trường, không phải sức mạnh riêng. Alpha khử phần này.
- **Điểm z** = alpha ÷ (biến động riêng của coin × √số giờ), để so được coin biến động mạnh với coin biến động nhẹ.

**Hai cách đọc**
- **Điểm 0–100 (so với nhóm)**: thứ hạng phần trăm của z trong nhóm, gộp 1h 10% · 24h 20% · 7 ngày 30% · 30 ngày 40%. 50 = ngang nhóm.
- **Nhãn so với BTC**: từ z gộp — *Mạnh hơn BTC rõ* (≥ 1) · *Mạnh hơn BTC* (≥ 0,3) · *Ngang BTC* · *Yếu hơn BTC* (≤ −0,3) · *Yếu hơn BTC rõ* (≤ −1). Một coin có thể đứng đầu nhóm mà vẫn yếu hơn BTC nếu cả nhóm cùng yếu.
- Báo cáo HTML thêm xu hướng của **cặp COIN/BTC** (khung ngày, tuần) bằng module xu hướng v1.3.

**Kiểm định (`rsstudy`)**: chia lịch sử thành các kỳ không chồng nhau theo từng khung, mua nhóm 20% mạnh nhất / bán nhóm 20% yếu nhất, đo chênh lệch kỳ sau (Q5−Q1), IC xếp hạng, khoảng tin cậy bootstrap khối và kiểm tra hai nửa lịch sử. Kết luận một trong ba: *Động lượng: mạnh thường mạnh tiếp* · *Đảo chiều: mạnh thường hụt hơi* · *Không ổn định*. Nghiên cứu học thuật thường thấy động lượng ở 1–4 tuần và đảo chiều ngắn hạn ở vài giờ, nhưng hãy tin kết quả trên dữ liệu của bạn.

**Giới hạn**: danh sách top 50 là danh sách hiện tại, nên kiểm định bỏ sót coin đã rớt hạng hoặc bị hủy niêm yết (thiên lệch sống sót — kết quả động lượng thường đẹp hơn thực tế). Coin có dưới 10 ngày lịch sử chưa được xếp hạng. Đây là bảng đọc thị trường, không phải tín hiệu mua bán.

**Telegram**: báo cáo 07:00 thêm dòng `💪 So với BTC` cho mỗi coin trong watchlist và bảng 8 coin mạnh nhất / yếu nhất (tắt bằng `rs_daily: false`).

## 10. Chọn coin top 50 khi BTC hồi từ đáy 24 giờ (v1.5)

**Tín hiệu BTC** (tính khi nến 1 giờ đóng, không nhìn trước):
- Đáy = giá thấp nhất 24 giờ qua, đã giữ ít nhất 3 giờ. Đỉnh = giá cao nhất 72 giờ trước đáy.
- Nhịp giảm đỉnh → đáy phải ≥ max(3%, 1,5 × biến động ngày của BTC) — lọc dao động thường.
- **Cấp 1 – Dấu hiệu sớm**: đã lấy lại ≥ 25% nhịp giảm. **Cấp 2 – Xác nhận**: ≥ 45%, giá trên EMA20 khung giờ, đáy giữ ≥ 4 giờ.
- Bỏ qua nếu đã lấy lại > 85% (vào quá muộn). Mỗi cấp tối đa 1 tín hiệu / 24 giờ.

**6 cách chọn coin** (đều tính tại giờ tín hiệu):
| Mã | Cách chọn | Ý tưởng |
|---|---|---|
| `beta` | Beta cao | Coin chạy mạnh hơn BTC theo đòn bẩy thị trường |
| `ben` | Bền khi giảm | Giảm ít hơn mức beta dự kiến trong nhịp đỉnh → đáy — có lực mua riêng |
| `dau` | Dẫn đầu nhịp hồi | Hồi mạnh hơn mức beta dự kiến từ đáy đến nay |
| `sau` | Giảm sâu nhất | Bắt đáy: kỳ vọng bật mạnh nhất |
| `rs` | Mạnh so với BTC | Điểm 0–100 của module v1.4 |
| `tonghop` | Tổng hợp | Trung bình thứ hạng của `ben`, `dau`, `rs` |

**Kiểm định (`reboundstudy`)**: với mọi tín hiệu trong lịch sử, so rổ 10 coin của mỗi cách chọn với rổ mua đều top 50, sau 24 giờ / 3 ngày / 7 ngày. Một cách chọn chỉ được coi là **Vượt rổ đều** khi khoảng tin cậy 99% ở khung 3 ngày nằm trên 0, cả hai nửa lịch sử đều dương và chênh lệch ≥ 0,3%. Dùng 99% (không phải 95%) vì thử 6 cách cùng lúc. `rebound_strategy: auto` dùng cách vượt rổ đều tốt nhất; nếu không có cách nào, tin nhắn ghi rõ "chưa kiểm định — chỉ tham khảo" và khuyên mua rổ đều hoặc chỉ BTC.
Báo cáo còn cho biết **bản thân tín hiệu** có giá trị không (BTC sau tín hiệu so với bình thường) và **tỷ lệ BTC thủng đáy** trong 24 giờ / 3 ngày / 7 ngày — tức là cắt lỗ dưới đáy bị chạm bao nhiêu lần.
Kiểm định tự chạy lại mỗi Chủ nhật sau khi huấn luyện lại.

**Telegram**: ngay khi nến giờ đóng có tín hiệu → tin 🟡 (sớm) hoặc 🟢 (xác nhận) gồm đáy, mức hồi, thống kê lịch sử, 10 coin được chọn kèm beta, mức giảm, alpha nhịp giảm, mức hồi, đáy gần của từng coin (mốc cắt lỗ tham khảo). Mỗi tín hiệu gửi 1 lần. Tắt bằng `rebound_alert: false`, chỉ nhận cấp xác nhận bằng `rebound_levels: [2]`.

**Giới hạn**: thiên lệch sống sót như v1.4; số tín hiệu thực tế vài chục đến vài trăm nên khoảng tin cậy rộng; bắt nhịp hồi là bắt dao rơi — xem cột "BTC thủng đáy" trước khi dùng.

## Nhật ký phiên bản
- **v1.5 (25/10/2026):** Tín hiệu BTC hồi từ đáy 24 giờ (2 cấp); 6 cách chọn coin top 50; kiểm định so với rổ mua đều (khoảng tin cậy 99%, hai nửa lịch sử, ngưỡng 0,3%), tự chọn cách thắng; cảnh báo Telegram kèm danh sách coin và mốc cắt lỗ; kiểm định chạy lại hằng tuần; lệnh `rebound`, `reboundstudy`, `reboundselftest`; selftest bước 10.
- **v1.4 (25/10/2026):** Module mạnh/yếu so với BTC 4 khung cho top 50 (chênh lệch thô, alpha khử beta, điểm z, điểm nhóm 0–100, nhãn so với BTC); xu hướng cặp COIN/BTC; kiểm định động lượng/đảo chiều Q5−Q1; báo cáo HTML bản đồ nhiệt; dòng và bảng mạnh/yếu trong Telegram; lệnh `rs`, `rsstudy`, `rsselftest`; selftest bước 9.
- **v1.3 (25/10/2026):** Module xu hướng 4 khung (cấu trúc, MA, động lượng), mốc gãy, cảnh báo sớm; kiểm định lịch sử tín hiệu đổi chiều (đúng bao nhiêu, muộn bao lâu, báo nhầm bao nhiêu); dòng xu hướng trong tin Telegram và cảnh báo đổi trạng thái; lệnh `trend`, `trendstudy`, `trendselftest`.
- **v1.2 (25/10/2026):** Bản đồ thanh lý ước lượng từ OI (lịch sử nhiều năm từ data.binance.vision); lệnh `liqdata`, `liqstudy`, `liqselftest`; báo cáo kiểm định HTML có bản đồ nhiệt, 7 phép thử, bảng độ nhạy; đặc trưng thanh lý đưa vào mô hình; dòng cụm thanh lý trong tin Telegram.
- **v1.1 (24/10/2026):** Hỗ trợ đa coin (watchlist BTC/ETH/SOL/BNB và top N vốn hóa từ CoinGecko). Thêm đặc trưng liên coin (beta, tương quan, sức mạnh tương đối so với BTC); DVOL, quyền chọn và ETF cho ETH; tự co giai đoạn hiệu chỉnh và bỏ khung khi coin thiếu lịch sử. Báo cáo chia thành tin từng coin cùng bảng top N; cảnh báo theo coin. CSDL tự nâng cấp từ v1.0. Thêm lệnh `coins` và tùy chọn `--only`.
- **v1.0 (24/10/2026):** Bản đầu tiên, chỉ BTC.
