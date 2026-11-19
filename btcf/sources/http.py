"""HTTP GET có thử lại và giãn cách khi bị giới hạn tần suất."""
from __future__ import annotations

import logging
import time

import requests

log = logging.getLogger("btcf.http")
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "Mozilla/5.0 (btc-forecast/1.0)"})


def get_json(url: str, params: dict | None = None, retries: int = 4, timeout: int = 20):
    delay = 2.0
    for i in range(retries):
        try:
            r = SESSION.get(url, params=params, timeout=timeout)
            if r.status_code in (418, 429):          # Binance rate limit
                wait = int(r.headers.get("Retry-After", 30))
                log.warning("Bị giới hạn tần suất %s, chờ %ss", url, wait)
                time.sleep(wait)
                continue
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:
            if i == retries - 1:
                raise
            log.warning("Lỗi %s (%s) — thử lại sau %.0fs", url, e, delay)
            time.sleep(delay)
            delay *= 2


def get_bytes(url: str, retries: int = 3, timeout: int = 30) -> bytes | None:
    """Tải file nhị phân; trả None nếu 404 (file không tồn tại)."""
    for i in range(retries):
        try:
            r = SESSION.get(url, timeout=timeout)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            return r.content
        except requests.RequestException:
            if i == retries - 1:
                raise
            time.sleep(3 * (i + 1))


def get_text(url: str, retries: int = 3, timeout: int = 30) -> str:
    for i in range(retries):
        try:
            r = SESSION.get(url, timeout=timeout)
            r.raise_for_status()
            return r.text
        except requests.RequestException:
            if i == retries - 1:
                raise
            time.sleep(3 * (i + 1))
