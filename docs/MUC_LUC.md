# Mục lục – việc gì nằm ở đâu (bản 21/11/2026)

Tham khảo, không phải khuyến nghị đầu tư. Phần mềm đọc dữ liệu thị trường công khai; riêng trang **Binance › Tài khoản** nối tài khoản Binance Futures của anh (mặc định testnet, tắt đặt lệnh – bật trong `.env`).

**Người mới tiếp nhận:** đọc quy tắc thực hiện và nhật ký ở [NHAT_KY_CONG_VIEC.md](NHAT_KY_CONG_VIEC.md).

## 1. Tôi muốn… thì xem ở đâu

| Tôi muốn | Trang (menu) | Lệnh bot |
|---|---|---|
| Xem nhanh tình hình lúc này | Trang chủ | `/bantin`, `/btc` |
| Xem vùng giá dự báo của một coin | Bảng giá › Chi tiết coin | `/btc 4h`, `/bieudo btc` |
| Biết giá đang đi hướng nào | Xu hướng › Đa khung | `/xuhuong` |
| Biết đám đông, dòng tiền đang thế nào | Xu hướng › Bối cảnh | `/boicanh` |
| Biết chỉ số nào đáng tin | Hệ thống › Chỉ số & xác suất đúng | `/chiso`, `/chiso eth 4h` |
| Biết tình huống nào đã qua kiểm chứng | Quyết định › Tình huống & đáy / đỉnh | `/tinhhuong` |
| Biết BTC cách đáy / đỉnh bao xa | Quyết định › Tình huống & đáy / đỉnh | `/daydinh` |
| Xem quy tắc theo từng coin đã kiểm thử | Quyết định › Chiến lược theo coin | `/chienluoc` |
| Xem tín hiệu đã ghi có đúng về sau không | Hệ thống › Chỉ số & xác suất đúng (cuối trang) | `/theodoi` |
| Bật / tắt cảnh báo, giờ yên lặng, bản tin sáng | Cảnh báo › Tự động | `/canhbao` |
| Tự đặt cảnh báo theo mức giá | Cảnh báo › Tự đặt | – |
| Tính rủi ro danh mục, cỡ lệnh | Quyết định › Ra quyết định, Công cụ rủi ro | `/danhmuc` |
| Biết mô hình còn đáng tin không | Hệ thống › Sức khỏe mô hình | `/suckhoe` |
| Biết máy có chạy đều không | Hệ thống › Vận hành | `/suckhoe` |
| Hiểu một chỉ số đo gì, đọc thế nào | Hướng dẫn › Từ điển chỉ số | `/giaithich rsi` |

## 2. Menu giao diện (12 trang – cập nhật 29/12/2026)

Máy tính (menu bên) và điện thoại (4 tab dưới + "Thêm") dùng **chung một cấu trúc**, khai báo một lần ở `CAU_TRUC_MENU` trong `giao_dien\khung.py`.

| Nhóm | Trang | Thẻ con (trang cũ) |
|---|---|---|
| Tổng quan | **Trang chủ** | – |
| Thị trường | **Bảng giá** | Bảng dự báo · Chi tiết coin |
| | **Xu hướng** | Đa khung · Bối cảnh · ADX |
| | **Mốc giá** | Vùng giá & mốc · Kháng cự & Hỗ trợ |
| | **Nến & AI** | Trực tiếp & AI · Mẫu nến tăng · Mẫu nến giảm |
| Giao dịch | **Quyết định** | Ra quyết định · Tư vấn trong ngày · Tình huống & đáy / đỉnh · Chiến lược theo coin · Công cụ rủi ro |
| | **Binance** | Tài khoản · Chỉ số |
| | **Rổ Long/Short** | – |
| | **Cảnh báo** | Tự động · Tự đặt |
| Tiện ích | **Báo cáo** | Báo cáo PDF · Báo cáo tuần |
| | **Hướng dẫn** | Đọc bảng dự báo · Từ điển chỉ số · Hỏi – đáp · Nghiên cứu |
| | **Hệ thống** | Cài đặt / Chạy · Vận hành · Sức khỏe mô hình · Chỉ số & xác suất đúng · Người dùng |

Địa chỉ cũ (`#adx`, `#canh-bao`…) vẫn mở đúng thẻ. Điện thoại: 4 tab dưới là Trang chủ, Thị trường, Nến & AI, Giao dịch; Cảnh báo và nhóm Tiện ích nằm trong "Thêm". Trang mới chưa xếp nhóm sẽ hiện ở nhóm "Khác" cuối menu.
Hai trang Mẫu hình nến tăng / giảm dùng chung `giao_dien\mau_nen_chung.py` (tính toán + khuôn giao diện); mỗi trang chỉ giữ nội dung riêng.

## 3. Mã nguồn theo thư mục

```
BTC_FORECAST\
├─ btcf\                      LÕI MÔ HÌNH (cần .venv): tải dữ liệu, đặc trưng, huấn luyện, dự báo, chấm
├─ lavita\                    MÃ NGHIỆP VỤ, chia theo việc (mỗi file có "cầu nối" cùng tên ở thư mục gốc)
│  ├─ van_hanh\               chạy theo lịch và giám sát
│  │    lavita_cap_nhat        1 lần cập nhật mỗi giờ (lịch Windows LAVITA_DU_BAO_COIN gọi)
│  │    lavita_van_hanh        kiểm mạng, thử lại, nhật ký, sao lưu, báo lỗi Telegram
│  │    lavita_do_tai          thời gian từng bước + tải máy của mỗi lần cập nhật (dòng thoi_gian trong logs\van_hanh.jsonl)
│  │    lavita_tu_bat          tự bật lại giao diện + bot (lịch LAVITA_COIN_TU_BAT, 10 phút)
│  │    lavita_kiem_du_lieu    kiểm nến thiếu / cũ / bất thường
│  ├─ tin_hieu\               đo và đọc tín hiệu
│  │    lavita_xu_huong        trạng thái xu hướng 6 khung
│  │    lavita_adx             ADX + DI (14) của 50 coin, 5 khung (trang ADX)
│  │    lavita_boi_canh        tâm lý, funding, OI, dòng tiền, mạnh / yếu so với BTC
│  │    lavita_chi_so          xác suất đúng của 18 chỉ số × coin × khung × giai đoạn
│  │    lavita_tinh_huong      22 tình huống khung ngắn, đặt sẵn giá bán, bảng tra
│  │    lavita_tu_dien         từ điển chỉ số (nguồn của trang, bot /giaithich, docs\TU_DIEN_CHI_SO.md)
│  ├─ canh_bao\               cảnh báo và sổ theo dõi
│  │    lavita_canh_bao_tm     cảnh báo TỰ ĐỘNG (chống gửi trùng, giờ yên lặng)
│  │    lavita_canh_bao_kc     KIỂM CHỨNG: sau mỗi loại cảnh báo giá đi thế nào
│  │    lavita_btc_day_dinh    BTC chạm đáy / đỉnh các khung
│  │    lavita_theo_doi        sổ theo dõi: ghi tín hiệu lúc xảy ra, tự chấm khi đến hạn
│  ├─ tin\                    gửi cho người
│  │    lavita_bot_telegram    bot chỉ đọc + giám sát
│  │    lavita_ban_tin         bản tin sáng / tuần
│  │    lavita_bieu_do         ảnh biểu đồ cho bot
│  ├─ quyet_dinh\
│  │    lavita_cong_cu         danh mục, rủi ro 1 ngày, cỡ lệnh
│  │    lavita_chien_luoc      kiểm thử quy tắc theo từng coin
│  ├─ nghien_cuu\             phép đo một lần / công cụ dữ liệu
│  │    lavita_mua_dan         mua 1 lần so với chia 3 mua dần
│  │    lavita_so_xu_huong     so 7 cách tính xu hướng (3 tiêu chí, ADX, Donchian…)
│  │    lavita_nghien_cuu      kho nghiên cứu: 10 phép đo đo lại được, lưu số cho trang Nghiên cứu
│  │    lavita_tai_nen_ngan    tải nến 15 phút / 5 phút vào data\nen_ngan.sqlite
│  │    lavita_so_sanh         so sánh hai phiên bản mô hình
│  └─ thu_nghiem_mo_hinh\     thử nghiệm nâng độ chính xác mô hình (đợt P2, R5)
│       lavita_p2_*, lavita_r5_*
├─ giao_dien\                 GIAO DIỆN (chỉ thư viện chuẩn, chạy bằng _python)
│    khung.py, khung.css       khung nhiều trang, menu theo nhóm, máy chủ 127.0.0.1:8766
│    trang_*.py                mỗi file 1 trang (tự nạp)
│    trang_coin.py             Tổng quan + Chi tiết, Cảnh báo tự đặt, Sức khỏe, Cài đặt, Đọc bảng dự báo
│    xu_huong.py, quyet_dinh.py, van_hanh.py   3 trang đời đầu
├─ thong_ke\                  số liệu đo lưu trong Git: tinh_huong.json, btc_day_dinh.json
├─ tests\                     kiểm thử (không cần mạng)
├─ docs\                      tài liệu (mục 5)
└─ lavita_*.py ở gốc           cầu nối (đừng sửa) + 6 file còn nằm ở gốc: lavita_bi_mat, lavita_run, lavita_btc_hoi, lavita_canh_bao_rieng (cảnh báo tự đặt),
                               lavita_kiem_dinh_lui, lavita_mo_phong (bị test / trang gọi theo đường dẫn file – chuyển sau)
```

Không vào Git: `.venv\`, `_python\`, `data\` (CSDL), `models\`, `reports\` (kết quả đo lại được), `logs\`.

## 4. Quy ước khi sửa

- Sửa nghiệp vụ trong `lavita\<nhóm>\`, **không sửa file cầu nối** ở gốc.
- Lịch Windows, file `.bat`, lệnh `python lavita_<x>.py` và `import lavita_<x>` vẫn dùng tên cũ.
- Thêm chỉ số mới: thêm mục vào `lavita\tin_hieu\lavita_tu_dien.py`, chạy `python lavita_tu_dien.py --tai-lieu`.
- Thêm trang mới: tạo `giao_dien\trang_<tên>.py` và xếp vào `NHOM_MENU` trong `khung.py`.
- Giao diện chạy bằng `_python` (không có pandas / numpy): mã mà trang gọi trực tiếp chỉ được dùng thư viện chuẩn.

## 5. Tài liệu

| File | Nội dung |
|---|---|
| `MUC_LUC.md` | trang này |
| `HUONG_DAN_SU_DUNG.md` | cách dùng hằng ngày |
| `TU_DIEN_CHI_SO.md` | mọi chỉ số: đo gì, tính thế nào, đọc thế nào, bằng chứng (sinh tự động) |
| `CACH_HOAT_DONG.md` | mô hình dự báo làm gì và không làm gì |
| `KIEN_TRUC.md` | luồng chạy theo lịch, CSDL, cách cắm trang |
| `XU_LY_SU_CO.md` | khi máy không chạy |
| `D0_CHI_SO_XU_HUONG.md` | phép đo xác suất đúng của chỉ số |
| `D7_TINH_HUONG.md` | phép đo tình huống khung ngắn, chốt lời, mua dần |
| `P2_DU_BAO_CHINH_XAC.md`, `R5_DU_BAO_CHINH_XAC.md` | thử nghiệm nâng độ chính xác mô hình |
| `P4_GIAO_DIEN.md` | khung giao diện, xem trên điện thoại |
| `KE_HOACH_NANG_CAP_LON*.md` | kế hoạch các đợt (lịch sử) |
