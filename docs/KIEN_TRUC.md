# Kiến trúc

Bản 20/11/2026: `main` có P1 (xu hướng), P3 (vận hành), P4 (giao diện nhiều trang), P5 (ra quyết định). P2 (dự báo chính
xác hơn) còn ở nhánh riêng. Chi tiết giao diện P4: [P4_GIAO_DIEN.md](P4_GIAO_DIEN.md).

## 1. Thư mục và file

```
BTC_FORECAST\
├─ run.py                     lệnh chính: init / train / forecast / report / daemon / *selftest / *study
├─ config.yaml, events.yaml   cấu hình (watchlist, top N, khung cảnh báo…), lịch FOMC/CPI nhập tay
├─ btcf\                      LÕI (cần .venv: pandas, numpy, sklearn, arch, apscheduler)
│  ├─ config.py               Config, HORIZONS = 1h/4h/8h/1d/1w/1m, đọc config.yaml + .env
│  ├─ db.py                   SQLite: klines, series, forecasts, alerts_log, meta (mốc = ms UTC)
│  ├─ sources\                tải dữ liệu: binance, binance_archive (OI nhiều năm), deribit, etf_onchain, universe (top N)
│  ├─ features.py             đặc trưng theo giờ (mốc = giờ đóng nến, ghép lùi – không nhìn trước)
│  ├─ models.py               GARCH + GB phân vị + conformal + xác suất tăng; lưu models\<COIN>\model_<khung>.joblib
│  ├─ forecast.py             run_forecast (dự báo mới nhất), score_forecasts (chấm), score_summary
│  ├─ pipeline.py             hourly_job / daily_job / weekly_job / run_daemon
│  ├─ notify.py               báo cáo Telegram, cảnh báo phá vùng / sự kiện / xu hướng / BTC hồi (chống lặp qua alerts_log)
│  ├─ trend.py, xuhuong.py    xu hướng (TFS 4 khung cũ; FRAMES 6 khung P1) + kiểm chứng
│  ├─ rs*.py, rebound*.py, liq*.py   mạnh/yếu so với BTC, BTC hồi từ đáy 24h, bản đồ thanh lý (+ study + selftest)
│  └─ selftest.py             kiểm thử toàn hệ thống dữ liệu giả (run.py selftest)
├─ lavita_cap_nhat.py/.bat    1 lần cập nhật theo LỊCH WINDOWS (thay daemon) – xem mục 2
├─ lavita_van_hanh.py         P3: kiểm mạng + thử lại, nhật ký JSONL, đếm lỗi → Telegram, sao lưu, phiên bản mô hình
├─ lavita_kiem_du_lieu.py     P3: kiểm nến thiếu / cũ / bất thường (chỉ đọc)
├─ lavita_xu_huong.py         P1: trạng thái 6 khung mỗi giờ + kiểm chứng lại mỗi 7 ngày → reports\xu_huong*.json
├─ lavita_kiem_dinh_lui.py    kiểm định lùi walk-forward → reports\kiem_dinh_lui.json (--tu_kiem)
├─ lavita_mo_phong.py         P5: mô phỏng quy tắc trên quá khứ (--tu_kiem)
├─ lavita_btc_hoi.py, lavita_canh_bao_rieng.py, lavita_bi_mat.py (token Telegram ↔ Credential Manager), lavita_run.py
├─ giao_dien\                 GIAO DIỆN (chỉ thư viện chuẩn, chạy được bằng _python)
│  ├─ khung.py, khung.css     khung nhiều trang (menu bên), máy chủ http 127.0.0.1:8766, tự nạp module trang
│  ├─ trang_coin.py           Tổng quan + các trang con (Chi tiết, Cảnh báo, Sức khỏe, Cài đặt, Ý nghĩa);
│  │                          API /api/mr/coin (tom_tat, du_bao, do_trung, suc_khoe, nen, lịch, Telegram…)
│  ├─ coin_chi_tiet.py        nến + vùng dự báo + thuật ngữ CN_YN
│  ├─ xu_huong.py (P1), quyet_dinh.py (P5), van_hanh.py (P3), trang_bao_cao_tuan.py (P4)   module trang
│  └─ mang_noi_bo.py          P4: xem chỉ-đọc từ điện thoại trong mạng nhà (cổng 8767, mật khẩu)
├─ tests\                     unittest (không mạng, CSDL giả); test_p6_*.py = P6
├─ CHAY_GIAO_DIEN.bat, XEM_TREN_DIEN_THOAI.bat, CHAY_TEST.bat
└─ (ngoài Git) .venv\, _python\, .env, data\, models\, reports\, logs\
```

## 2. Luồng chạy theo lịch (mỗi giờ, phút 05)

Task Windows `LAVITA_DU_BAO_COIN` → `lavita_cap_nhat.bat` → `.venv\Scripts\python.exe lavita_cap_nhat.py`:

1. Nạp token Telegram từ Credential Manager (`lavita_bi_mat.nap_va_che`), che token trong nhật ký.
2. **Khóa chống chạy chồng** `data\lich.khoa` (ghi PID). Khóa còn mới (< 3 giờ) → ghi "bỏ qua" rồi thoát; khóa cũ hơn coi
   như lần trước bị tắt ngang. Khóa luôn được xóa khi xong, kể cả khi lỗi.
3. Kiểm mạng (`VH.mang_on`, thử lại). Mất mạng → ghi lỗi, bỏ phần tải.
4. `pipeline.hourly_job` (tự thử lại khi lỗi mạng): tải nến + dữ liệu phụ → `score_forecasts` → `forecast_all` (BTC trước,
   làm đặc trưng thị trường cho altcoin) → cảnh báo xu hướng, BTC hồi → `watch_job` (cảnh báo phá vùng + nhắc sự kiện).
5. Ghi phiên bản mô hình cho các dự báo vừa tạo; `lavita_xu_huong.moi_gio` (P1); cảnh báo riêng.
6. Kiểm dữ liệu → `data\kiem_du_lieu.json`. Giờ báo cáo (07) → `daily_job`. Chủ nhật 03 → `weekly_job` (huấn luyện lại).
7. Sao lưu CSDL 1 lần/ngày (giữ 7). `VH.ket_thuc_lan`: cập nhật trạng thái, hỏng 2 lần liên tiếp → Telegram.
   Mã thoát 0 = tốt, 1 = có bước lỗi.

(`run.py daemon` – lịch APScheduler 24/7 kiểu cũ – vẫn còn nhưng không dùng trên máy anh.)

## 3. Dữ liệu (`data\btc.sqlite`)

| Bảng | Nội dung |
|---|---|
| `klines` | nến (symbol, interval='1h', open_time ms UTC, OHLC, volume, quote_volume, taker_buy_base). Giá **đóng** của nến mở lúc t biết được lúc t+1h. |
| `series` | chuỗi phụ tên `<COIN>:<tên>` (funding, oi, ls_ratio, dvol, pcr_all, major_maxpain, etf_flow, oc_*, liq_*), mốc = lúc biết được. |
| `forecasts` | mỗi (symbol, created_ts, horizon) 1 dòng: price_now, q05/q15/q50/q85/q95, p_up, model (`ml`/`base`, `+p` nếu xác suất có ích); sau khi tới hạn: actual, hit70, hit90, up_correct, pinball, scored_ts. |
| `alerts_log` | khóa cảnh báo đã gửi (`break:…`, `event:…`, `trend:…`, `rebound:…`) – chống gửi trùng. |
| `lavita_phien_ban_du_bao` | P3: dự báo nào dùng mô hình huấn luyện lúc nào (hash). |
| `meta` | schema_version. |

File khác: `data\universe.json` (top N), `data\lich.khoa`, `data\van_hanh_trang_thai.json`, `data\kiem_du_lieu.json`,
`data\sao_luu\`, `data\danh_muc.json` (P5); `models\<COIN>\model_<khung>.joblib` + `metrics.json`;
`reports\kiem_dinh_lui.json`, `reports\xu_huong.json`, `reports\xu_huong_hien_tai.json`, báo cáo HTML.
Giao diện chỉ **đọc** sqlite (`mode=ro`) và JSON trong `reports\`, không cần pandas.

## 4. Giao diện

`khung.py` nạp các module trang (`DS_MODULE` = trang_coin, xu_huong, quyet_dinh, van_hanh, rồi mọi `trang_*.py`), ghép thành
1 ứng dụng 1 trang có menu bên (mỗi module 1 `<section>` + 1 `<script>`), và phục vụ API:
`GET /api/mr/<mã>?lenh=…` → `TRANG['get'][lenh](q)`; `POST /api/mr/<mã>` `{"lenh": …}` → `TRANG['post'][lenh](d)`.
Chỉ nghe 127.0.0.1, kiểm Host và header `X-Lavita: 1`. Lệnh nặng (init/train/forecast…) chạy nền qua `trang_coin._bat_dau`
bằng `.venv`, log ở `logs\`.

## 5. Cắm thêm một module trang

Tạo file `giao_dien\trang_<ten>.py` (khung tự nạp mọi `trang_*.py`; không cần sửa `khung.py`) khai biến `TRANG`
(hợp đồng đầy đủ ở đầu `khung.py`):

```python
TRANG = dict(
    ma='ten-trang',                # mã: URL API /api/mr/ten-trang, id section #p-ten-trang, địa chỉ #ten-trang
    ten='Tên trên menu', icon='<svg …>', thu_tu=70,     # thu_tu: vị trí trên menu
    html='<section class="page" id="p-ten-trang"> … </section>',
    js='…',                        # JS thuần; có sẵn $, $$, esc, api, toast, hoi, di(ma), biến trang
    khi_mo='tenTai()',             # chạy mỗi lần mở trang
    khoi_dong='',                  # tùy chọn: chạy 1 lần khi tải ứng dụng
    trang_con=[…],                 # tùy chọn: thêm mục menu cho các <section> khác trong html
    get={'lenh': ham},             # ham(q: dict) -> dict (JSON), hoặc dict(_tep=(bytes, kiểu, tên)) để gửi file
    post={'lenh': ham},            # ham(d: dict) -> dict; lỗi → raise ValueError/RuntimeError (trang hiện thông báo)
)
```
Quy ước: tiền tố riêng cho hàm/biến JS (P1 `xh…`, P3 `vh…`, P5 `qd…`); màu bằng biến CSS (`--ok --er --wa --mu --bd --card --fg`);
lưới `repeat(auto-fit,minmax(min(360px,100%),1fr))`; module Python chỉ thư viện chuẩn, đọc CSDL chế độ chỉ đọc, việc nặng
gọi script `.venv` chạy nền.

- Module lỗi khi nạp → trang đó báo lỗi, các trang khác vẫn chạy; JS mỗi module nằm trong `<script>` riêng.
- **Không** ghép thêm module vào `trang_coin.py` (cách cũ trước P4) – trùng id phần tử, JS khai biến 2 lần sẽ lỗi.
- Từ điện thoại (mang_noi_bo) mọi lệnh POST bị chặn: trang mới phải xem được chỉ với GET.
- Viết test cho module trong `tests\test_<ten>.py` (CSDL giả trong thư mục tạm; đổi `GOC` của module về thư mục tạm, trả lại
  trong `tearDown`). Xem `tests\test_xu_huong.py`, `tests\test_van_hanh.py`, `tests\test_p6_loi.py` (ApiTrangTrenCsdlThat).

## 6. Kiểm thử

| Loại | Chạy | Python |
|---|---|---|
| unittest `tests\` | `_python\python.exe -m unittest discover -s tests` | _python; test cần pandas tự gọi `.venv` (hoặc `LAVITA_COIN_PY`), không có thì bỏ qua |
| selftest dữ liệu giả | `run.py selftest / trendselftest / rsselftest / reboundselftest / liqselftest`, `lavita_kiem_dinh_lui.py --tu_kiem`, `lavita_mo_phong.py --tu_kiem` | .venv |
| Tất cả | `CHAY_TEST.bat` (`nhanh` = bỏ `run.py selftest`) | tự chọn |
