"""Lịch sự kiện: FOMC, CPI (nhập tay trong events.yaml) và ngày đáo hạn quyền chọn (tự tính)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import yaml

from .config import ROOT

CAP_HOURS = 24 * 45   # quá 45 ngày coi như "rất xa"


def _last_friday(year: int, month: int) -> datetime:
    nxt = datetime(year + (month == 12), month % 12 + 1, 1, 8, tzinfo=timezone.utc)
    d = nxt - timedelta(days=1)
    while d.weekday() != 4:
        d -= timedelta(days=1)
    return d


def option_expiries(start: str = "2019-01-01", end: str | None = None) -> list[datetime]:
    s = pd.Timestamp(start)
    e = pd.Timestamp(end) if end else pd.Timestamp.utcnow() + pd.Timedelta(days=400)
    out, y, m = [], s.year, s.month
    while (y, m) <= (e.year, e.month):
        out.append(_last_friday(y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def load_events() -> dict[str, list[datetime]]:
    path = ROOT / "events.yaml"
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}
    raw = raw or {}

    def parse(lst):
        return sorted(pd.Timestamp(x, tz="UTC").to_pydatetime() for x in (lst or []))

    ev = {"fomc": parse(raw.get("fomc")), "cpi": parse(raw.get("cpi")), "expiry": option_expiries()}
    ev["other"] = [(o["name"], pd.Timestamp(o["time"], tz="UTC").to_pydatetime()) for o in (raw.get("other") or [])]
    return ev


def hours_to_next(index: pd.DatetimeIndex, times: list[datetime]) -> np.ndarray:
    """Số giờ tới sự kiện kế tiếp (giới hạn CAP_HOURS); NaN nếu không có lịch."""
    if not times:
        return np.full(len(index), np.nan)
    t = np.array([pd.Timestamp(x).value for x in times], dtype="int64")
    idx = pd.DatetimeIndex(index).as_unit("ns").asi8
    pos = np.searchsorted(t, idx, side="left")
    out = np.full(len(idx), float(CAP_HOURS))
    ok = pos < len(t)
    out[ok] = np.minimum((t[pos[ok]] - idx[ok]) / 3.6e12, CAP_HOURS)
    return out


def upcoming(now: datetime | None = None, within_hours: float = 24 * 10) -> list[tuple[str, datetime]]:
    now = now or datetime.now(timezone.utc)
    ev = load_events()
    out = []
    for name, lst in (("FOMC công bố lãi suất", ev["fomc"]), ("CPI Mỹ", ev["cpi"]),
                      ("Đáo hạn quyền chọn tháng", ev["expiry"])):
        out += [(name, t) for t in lst if 0 <= (t - now).total_seconds() <= within_hours * 3600]
    out += [(n, t) for n, t in ev["other"] if 0 <= (t - now).total_seconds() <= within_hours * 3600]
    return sorted(out, key=lambda x: x[1])
