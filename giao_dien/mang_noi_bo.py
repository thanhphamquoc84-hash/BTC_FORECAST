# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TUY CHON XEM TRONG MANG NOI BO (P4, 20/11/2026) - MAC DINH TAT.

Chi duoc dung khi anh Thanh dong y. Mac dinh khung.py chi nghe 127.0.0.1 (may nay), file nay khong lam gi.
Bat: XEM_TREN_DIEN_THOAI.bat (lan dau hoi dat mat khau; cong rieng 8767, app 8766 giu nguyen chi may nay)
     = python giao_dien\khung.py --dat_mat_khau ; python giao_dien\khung.py --mang_noi_bo --cong 8767
     (nghe 0.0.0.0; lan dau Windows hoi cho phep qua tuong lua -> anh chon "Private networks" thoi)
Rui ro (ghi ro de anh quyet):
  - HTTP thuong (khong ma hoa): ai cung mang Wi-Fi co the nghe len mat khau / phien dang nhap -> chi dung mang nha tin cay.
  - Nguoi biet mat khau xem duoc toan bo du bao, canh bao, danh sach coin theo doi (khong xem duoc token Telegram).
  - Tu may khac CHI XEM: moi lenh POST (chay, lich, Telegram, cai dat, canh bao...) bi chan -> khong ai dieu khien may tu xa.
Bao ve: mat khau bam PBKDF2-SHA256 (200 000 vong, muoi rieng) luu data\mang_noi_bo.json (ngoai Git);
  phien = cookie HttpOnly SameSite=Strict 12 gio; sai 5 lan -> khoa IP 15 phut; chi nhan IP mang rieng (192.168/10/172.16-31);
  Host phai la IP / ten may nay (chong DNS rebinding); API van can header X-Lavita.
"""
import hashlib, hmac, ipaddress, json, os, secrets, socket, threading, time

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEP = os.path.join(GOC, 'data', 'mang_noi_bo.json')
VONG = 200000
PHIEN_GIAY = 12 * 3600
SAI_TOI_DA, KHOA_GIAY = 5, 15 * 60
SAI_CHUNG_TOI_DA = 20          # che do --tu_xa: tong so lan sai tu moi IP truoc khi khoa
_KHOA_CHUNG = '*tu_xa*'
COOKIE = 'cn_phien'

_PHIEN = {}          # token -> het han (time)
_SAI = {}            # ip -> [so lan sai, khoa den]
_KHOA = threading.Lock()


def la_may_nay(ip):
    try:
        return ipaddress.ip_address(ip).is_loopback
    except ValueError:
        return False


def la_mang_rieng(ip):
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return a.is_private and not a.is_loopback and not a.is_link_local


def ten_hop_le():
    """Ten / IP cua may nay duoc phep o header Host khi bat mang noi bo."""
    s = {'127.0.0.1', 'localhost'}
    try:
        h = socket.gethostname()
        s.update({h.lower(), h.lower() + '.local'})
        s.update(x[4][0] for x in socket.getaddrinfo(h, None, socket.AF_INET))
    except OSError:
        pass
    return s


def ip_lan():
    """IP mang rieng (IPv4) cua may nay - dia chi de dien thoai mo."""
    try:
        ds = {x[4][0] for x in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)}
    except OSError:
        ds = set()
    return sorted(ip for ip in ds if la_mang_rieng(ip))


def bam(mat_khau, muoi):
    return hashlib.pbkdf2_hmac('sha256', mat_khau.encode('utf-8'), bytes.fromhex(muoi), VONG).hex()


def dat_mat_khau(mat_khau, tep=None):
    if len(mat_khau or '') < 10:
        raise ValueError('Mật khẩu cần ít nhất 10 ký tự')
    muoi = secrets.token_hex(16)
    tep = tep or TEP
    os.makedirs(os.path.dirname(tep), exist_ok=True)
    with open(tep, 'w', encoding='utf-8') as f:
        json.dump(dict(muoi=muoi, bam=bam(mat_khau, muoi), vong=VONG, luc=int(time.time())), f)


def co_mat_khau(tep=None):
    try:
        with open(tep or TEP, encoding='utf-8') as f:
            d = json.load(f)
        return bool(d.get('muoi') and d.get('bam'))
    except (OSError, ValueError):
        return False


def kiem_mat_khau(ip, mat_khau, tep=None, gioi_han_chung=False):
    """-> (token phien | None, thong bao loi).
    gioi_han_chung=True (che do --tu_xa qua Internet): them bo dem chung cho moi IP (SAI_CHUNG_TOI_DA lan sai
    -> khoa dang nhap tu xa KHOA_GIAY) de ke doi IP lien tuc cung khong do mat khau duoc."""
    now = time.time()
    khoa = [ip] + ([_KHOA_CHUNG] if gioi_han_chung else [])
    with _KHOA:
        for k in khoa:
            s = _SAI.get(k, [0, 0])
            if s[1] > now:
                return None, 'Sai quá nhiều lần – thử lại sau %d phút' % (int(s[1] - now) // 60 + 1)
    try:
        with open(tep or TEP, encoding='utf-8') as f:
            d = json.load(f)
        dung = hmac.compare_digest(bam(mat_khau or '', d['muoi']), d['bam'])
    except (OSError, ValueError, KeyError):
        return None, 'Chưa đặt mật khẩu mạng nội bộ'
    with _KHOA:
        if not dung:
            for k in khoa:
                s = _SAI.setdefault(k, [0, 0])
                s[0] += 1
                if s[0] >= (SAI_CHUNG_TOI_DA if k == _KHOA_CHUNG else SAI_TOI_DA):
                    s[:] = [0, now + KHOA_GIAY]
            return None, 'Sai mật khẩu'
        _SAI.pop(ip, None)
        tk = secrets.token_urlsafe(32)
        for k in [k for k, v in _PHIEN.items() if v < now]:
            _PHIEN.pop(k, None)
        _PHIEN[tk] = now + PHIEN_GIAY
        return tk, ''


def phien_hop_le(cookie_hdr):
    tk = ''
    for p in (cookie_hdr or '').split(';'):
        k, _, v = p.strip().partition('=')
        if k == COOKIE:
            tk = v
    with _KHOA:
        return bool(tk) and _PHIEN.get(tk, 0) > time.time()


def dang_xuat(cookie_hdr):
    for p in (cookie_hdr or '').split(';'):
        k, _, v = p.strip().partition('=')
        if k == COOKIE:
            with _KHOA:
                _PHIEN.pop(v, None)


TRANG_DANG_NHAP = '''<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dự báo coin – đăng nhập</title><style>body{font:15px system-ui,sans-serif;background:#f3f4f7;color:#18202c;display:grid;place-items:center;min-height:100vh;margin:0}
@media (prefers-color-scheme:dark){body{background:#0f141b;color:#e7ebf1}form{background:#171d26!important}}
form{background:#fff;padding:24px;border-radius:12px;width:min(340px,92vw);box-shadow:0 4px 20px rgba(0,0,0,.1)}
input,button{font:inherit;width:100%;padding:10px;margin-top:10px;border-radius:8px;border:1px solid #ccd}button{background:#b6342a;color:#fff;border:0}
.l{color:#c0392b;font-size:13px}</style></head><body><form method="post" action="/dang-nhap"><b>Dự báo coin</b>
<div style="font-size:13px;opacity:.7">Xem từ mạng nội bộ (chỉ xem)</div>{LOI}
<input type="password" name="mat_khau" autocomplete="current-password" placeholder="Mật khẩu" autofocus required><button>Vào</button></form></body></html>'''
