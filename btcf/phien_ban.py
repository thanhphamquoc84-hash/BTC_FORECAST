"""P2 (20/11/2026) – Phiên bản mô hình + champion / challenger.

- Sổ phiên bản `models/<COIN>/phien_ban.json`: mỗi khung có `dang_dung` (champion) và `lich_su` (mọi lần so).
- Bản sao mô hình lưu ở `models/<COIN>/lich_su/model_<khung>_<id>.joblib` (giữ N bản gần nhất).
- `quyet_dinh(champion, challenger, khung)`: challenger chỉ THẮNG khi trên CÙNG kiểm định lùi (cùng mốc, cùng dữ liệu):
    * vùng giá: (a) interval score (70 + 90) ≤ 99% của champion VÀ độ lệch trúng vùng (|trúng70−70%| + |trúng90−90%|)
      không tệ hơn champion quá 0,02; hoặc (b) độ lệch giảm ≥ 0,01 xuống ≤ 0,03 VÀ interval score ≤ 100,5% champion;
    * hoặc (nếu so xác suất tăng) Brier ≤ 99,5% Brier tỷ lệ gốc VÀ ECE ≤ 0,05 VÀ Brier < champion.
  Không đủ mẫu (< 100 dự báo) -> giữ champion.
Chỉ đọc / ghi trong thư mục models; không gọi mạng. Chưa gắn lịch (đề xuất chạy hằng tuần – xem lavita_p2_champion.py).
"""
from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

GIU_TOI_DA = 5
N_TOI_THIEU = 100


def _lech(c: dict) -> float:
    return abs(c["hit70"] - 0.70) + abs(c["hit90"] - 0.90)


def quyet_dinh(champion: dict, challenger: dict, khung: str = "") -> dict:
    """champion / challenger = {'n', 'hit70', 'hit90', 'is70', 'is90'} (+ tùy chọn 'brier','brier_nen','ece').
    Trả về {'thang': bool, 'ly_do': str}."""
    if not challenger or challenger.get("n", 0) < N_TOI_THIEU:
        return {"thang": False, "ly_do": "chưa đủ mẫu kiểm định lùi"}
    if not champion or champion.get("n", 0) < N_TOI_THIEU:
        return {"thang": False, "ly_do": "champion chưa có số đo cùng kỳ – chạy kiểm định lùi cho cả hai trước"}
    ly = []
    if "brier" in challenger:
        ok = (challenger["brier"] <= challenger["brier_nen"] * 0.995 and challenger["ece"] <= 0.05
              and challenger["brier"] < champion.get("brier", 1.0))
        return {"thang": bool(ok), "ly_do": "xác suất tăng: Brier %.4f (gốc %.4f, champion %.4f), ECE %.3f" % (
            challenger["brier"], challenger["brier_nen"], champion.get("brier", float("nan")), challenger["ece"])}
    is_c = champion["is70"] + champion["is90"]
    is_n = challenger["is70"] + challenger["is90"]
    ty = is_n / max(1e-12, is_c)
    l_c, l_n = _lech(champion), _lech(challenger)
    ok_is = ty <= 0.99 and l_n <= l_c + 0.02                 # hẹp hơn mà vẫn trúng
    ok_hc = ty <= 1.005 and l_n <= l_c - 0.01 and l_n <= 0.03  # trúng đúng tỷ lệ hơn rõ, độ rộng gần như bằng
    ok = ok_is or ok_hc
    ly.append("interval score %.3f lần champion" % ty)
    ly.append("lệch trúng vùng %.3f (champion %.3f)" % (l_n, l_c))
    return {"thang": bool(ok), "ly_do": "; ".join(ly)}


def _so(dir_coin: Path) -> dict:
    p = dir_coin / "phien_ban.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def ghi_ket_qua(model_dir: Path, symbol: str, khung: str, ten_challenger: str, champion: dict, challenger: dict,
                kq: dict, mo_hinh_moi: Path | None = None) -> dict:
    """Ghi 1 lần so vào sổ; nếu thắng và có file mô hình mới -> lưu bản cũ vào lich_su/ rồi thay."""
    d = Path(model_dir) / symbol
    d.mkdir(parents=True, exist_ok=True)
    so = _so(d)
    k = so.setdefault(khung, {"dang_dung": {"ten": "goc", "tu": int(time.time() * 1000)}, "lich_su": []})
    vid = time.strftime("%Y%m%d_%H%M%S")
    k["lich_su"].append({"id": vid, "luc": int(time.time() * 1000), "champion": k["dang_dung"]["ten"],
                         "challenger": ten_challenger, "so_champion": champion, "so_challenger": challenger, **kq})
    k["lich_su"] = k["lich_su"][-50:]
    if kq.get("thang"):
        if mo_hinh_moi is not None and Path(mo_hinh_moi).exists():
            ls = d / "lich_su"
            ls.mkdir(exist_ok=True)
            cu = d / f"model_{khung}.joblib"
            if cu.exists():
                shutil.copy2(cu, ls / f"model_{khung}_{vid}_cu.joblib")
            shutil.copy2(mo_hinh_moi, cu)
            ban = sorted(ls.glob(f"model_{khung}_*.joblib"))
            for p in ban[:-GIU_TOI_DA]:
                p.unlink()
        k["dang_dung"] = {"ten": ten_challenger, "tu": int(time.time() * 1000), "id": vid}
    (d / "phien_ban.json").write_text(json.dumps(so, ensure_ascii=False, indent=1), encoding="utf-8")
    return so
