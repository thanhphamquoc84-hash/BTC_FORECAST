"""Đọc cấu hình từ config.yaml và biến môi trường (.env)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent

try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except Exception:  # dotenv là tùy chọn
    pass

# Các khung dự báo: tên -> số giờ
HORIZONS = {"1h": 1, "4h": 4, "8h": 8, "1d": 24, "1w": 168, "1m": 720}      # 4h, 8h them 20/11/2026
HORIZON_VN = {"1h": "1 giờ", "4h": "4 giờ", "8h": "8 giờ", "1d": "1 ngày", "1w": "1 tuần", "1m": "1 tháng"}
MARKET = "BTCUSDT"           # coin dẫn dắt thị trường, dùng làm đặc trưng cho altcoin


def coin(symbol: str) -> str:
    """BTCUSDT -> BTC"""
    return symbol[:-4] if symbol.endswith("USDT") else symbol


@dataclass
class Config:
    # Coin theo dõi chi tiết (báo cáo đầy đủ + cảnh báo phá vùng)
    watchlist: list = field(default_factory=lambda: ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT"])
    # Số coin vốn hóa lớn nhất dự báo thêm (0 = chỉ watchlist)
    universe_size: int = 50
    history_start: str = "2019-09-01"
    db_path: Path = ROOT / "data" / "btc.sqlite"
    model_dir: Path = ROOT / "models"
    timezone: str = "Asia/Ho_Chi_Minh"
    binance_spot: str = "https://api.binance.com"
    binance_spot_fallback: str = "https://data-api.binance.vision"
    binance_futures: str = "https://fapi.binance.com"
    deribit: str = "https://www.deribit.com"
    use_etf: bool = True
    use_onchain: bool = True
    use_deribit: bool = True
    weight_garch: float = 0.5
    weight_iv: float = 0.5
    sigma_kieu: str = "garch"        # "garch" (mặc định) | "har" (HAR-RV, R5 – chỉ dùng khi kiểm định lùi thật thắng)
    calib_days: dict = field(default_factory=lambda: {"1h": 60, "4h": 60, "8h": 90, "1d": 120, "1w": 365, "1m": 540})
    daily_report_time: str = "07:00"
    notify_hourly: bool = False
    notify_weekly: bool = True       # gửi kết quả huấn luyện + kiểm định mỗi Chủ nhật
    alert_band: str = "90"           # phá vùng 70 hay 90 thì cảnh báo
    alert_horizons: list = field(default_factory=lambda: ["1h", "1d"])
    event_reminder_hours: list = field(default_factory=lambda: [24, 1])
    telegram_token: str = ""
    telegram_chat_id: str = ""
    # Bản đồ thanh lý (v1.2)
    use_liq_map: bool = True
    liq_symbols: list = field(default_factory=lambda: ["watchlist"])   # "watchlist" hoặc danh sách cặp
    liq_leverage: dict = field(default_factory=lambda: {5: 0.15, 10: 0.30, 25: 0.30, 50: 0.15, 100: 0.10})
    liq_mm: float = 0.005
    liq_half_life_h: float = 168
    # Xu hướng (v1.3)
    trend_alert_tfs: list = field(default_factory=lambda: ["1d", "1w", "1m"])
    rs_top_n: int = 0               # 0 = bằng universe_size
    rs_daily: bool = True           # thêm bảng mạnh/yếu so với BTC vào báo cáo ngày
    # Chọn coin khi BTC hồi từ đáy 24 giờ (v1.5)
    rebound_alert: bool = True
    rebound_levels: list = field(default_factory=lambda: [1, 2])
    rebound_dd_min: float = 0.03
    rebound_dd_sigma: float = 1.5
    rebound_retr_early: float = 0.25
    rebound_retr_confirm: float = 0.45
    rebound_top_k: int = 10
    rebound_strategy: str = "auto"
    rebound_cost: float = 0.002
    symbol: str = ""                 # (v1.0) giữ để tương thích, nay dùng watchlist

    @property
    def liq_set(self) -> list:
        out = []
        for s in self.liq_symbols:
            out += self.watchlist if str(s).lower() == "watchlist" else [str(s).upper()]
        return list(dict.fromkeys(out))

    @property
    def telegram_enabled(self) -> bool:
        return bool(self.telegram_token and self.telegram_chat_id)


def load_config(path: str | Path | None = None) -> Config:
    path = Path(path) if path else ROOT / "config.yaml"
    raw = {}
    if path.exists():
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    cfg = Config()
    for k, v in raw.items():
        if hasattr(cfg, k) and v is not None:
            if k in ("db_path", "model_dir"):
                v = (ROOT / v) if not Path(v).is_absolute() else Path(v)
            if k == "calib_days" and isinstance(v, dict):      # config.yaml cu chua co khung moi -> giu mac dinh
                v = {**Config().calib_days, **v}
            setattr(cfg, k, v)
    if cfg.symbol and "watchlist" not in raw:          # cấu hình v1.0
        cfg.watchlist = [cfg.symbol]
    cfg.watchlist = [s.upper() for s in cfg.watchlist]
    cfg.liq_leverage = {float(k): float(v) for k, v in cfg.liq_leverage.items()}
    if MARKET not in cfg.watchlist:                     # BTC luôn được tải vì altcoin cần nó
        cfg.watchlist = [MARKET] + cfg.watchlist
    cfg.telegram_token = os.getenv("TELEGRAM_BOT_TOKEN", cfg.telegram_token)
    cfg.telegram_chat_id = os.getenv("TELEGRAM_CHAT_ID", cfg.telegram_chat_id)
    cfg.db_path.parent.mkdir(parents=True, exist_ok=True)
    cfg.model_dir.mkdir(parents=True, exist_ok=True)
    return cfg
