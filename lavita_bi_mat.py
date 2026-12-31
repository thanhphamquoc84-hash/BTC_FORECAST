# -*- coding: utf-8 -*-
r"""LAVITA (20/11/2026) - token Telegram cua module Du bao coin trong Windows Credential Manager (thay file .env).

Chi dung thu vien chuan (ctypes -> advapi32 CredWriteW / CredReadW / CredDeleteW, loai CRED_TYPE_GENERIC),
nen chay duoc ca tu Python LAVITA (_CONG_CU\python) lan .venv cua btc_forecast.
  Muc: "LAVITA_DU_BAO_COIN_TELEGRAM"  (UserName = chat_id, mat khau = bot token). Xem / xoa tay: Control Panel >
  Credential Manager > Windows Credentials > Generic Credentials.
Thu tu uu tien khi chay btc_forecast: Credential Manager -> bien moi truong / .env (giu tuong thich cu).
  nap_env()        : dua token vao TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID truoc khi btcf.config.load_config chay
                     (load_dotenv khong ghi de bien da co -> Credential Manager thang .env).
  che_nhat_ky(tk)  : moi dong nhat ky / stdout / stderr co token -> thay bang ban che (requests in URL .../bot<token>/...).
Token KHONG bao gio duoc tra ve trinh duyet, ghi file, ghi nhat ky hay dua vao Git: ngoai doc() chi dung che().
"""
import json
import logging
import os
import re
import sys

TARGET = 'LAVITA_DU_BAO_COIN_TELEGRAM'
RE_TOKEN = re.compile(r'^\d{3,15}:[A-Za-z0-9_-]{4,100}$')
RE_CHAT = re.compile(r'^(-?\d{1,20}|@[A-Za-z][A-Za-z0-9_]{3,40})$')


class _KhoWindows:
    """Windows Credential Manager qua ctypes (chi tao khi can, may khong phai Windows -> loi ro rang)."""
    CRED_TYPE_GENERIC = 1
    CRED_PERSIST_LOCAL_MACHINE = 2
    ERROR_NOT_FOUND = 1168

    def __init__(self):
        import ctypes
        from ctypes import wintypes as W
        if os.name != 'nt':
            raise OSError('Credential Manager chỉ có trên Windows')

        class CREDENTIAL(ctypes.Structure):
            _fields_ = [('Flags', W.DWORD), ('Type', W.DWORD), ('TargetName', W.LPWSTR), ('Comment', W.LPWSTR),
                        ('LastWritten', W.FILETIME), ('CredentialBlobSize', W.DWORD),
                        ('CredentialBlob', ctypes.POINTER(ctypes.c_ubyte)), ('Persist', W.DWORD),
                        ('AttributeCount', W.DWORD), ('Attributes', ctypes.c_void_p),
                        ('TargetAlias', W.LPWSTR), ('UserName', W.LPWSTR)]
        self.ct, self.CRED = ctypes, CREDENTIAL
        a = ctypes.WinDLL('advapi32', use_last_error=True)
        P = ctypes.POINTER(CREDENTIAL)
        self.w = a.CredWriteW
        self.w.argtypes, self.w.restype = [P, W.DWORD], W.BOOL
        self.r = a.CredReadW
        self.r.argtypes, self.r.restype = [W.LPCWSTR, W.DWORD, W.DWORD, ctypes.POINTER(P)], W.BOOL
        self.d = a.CredDeleteW
        self.d.argtypes, self.d.restype = [W.LPCWSTR, W.DWORD, W.DWORD], W.BOOL
        self.f = a.CredFree
        self.f.argtypes, self.f.restype = [ctypes.c_void_p], None

    def _loi(self, viec):
        e = self.ct.get_last_error()
        return OSError(e, 'Credential Manager: %s lỗi (mã %s)' % (viec, e))

    def ghi(self, target, user, blob):
        ct = self.ct
        buf = (ct.c_ubyte * len(blob)).from_buffer_copy(blob)
        c = self.CRED(Type=self.CRED_TYPE_GENERIC, TargetName=target, Comment='LAVITA du bao coin - Telegram',
                      CredentialBlobSize=len(blob), CredentialBlob=ct.cast(buf, ct.POINTER(ct.c_ubyte)),
                      Persist=self.CRED_PERSIST_LOCAL_MACHINE, UserName=user)
        if not self.w(ct.byref(c), 0):
            raise self._loi('ghi')

    def doc(self, target):
        ct = self.ct
        p = ct.POINTER(self.CRED)()
        if not self.r(target, self.CRED_TYPE_GENERIC, 0, ct.byref(p)):
            if ct.get_last_error() == self.ERROR_NOT_FOUND:
                return None
            raise self._loi('đọc')
        try:
            c = p.contents
            return c.UserName or '', ct.string_at(c.CredentialBlob, c.CredentialBlobSize)
        finally:
            self.f(p)

    def xoa(self, target):
        if not self.d(target, self.CRED_TYPE_GENERIC, 0):
            if self.ct.get_last_error() == self.ERROR_NOT_FOUND:
                return False
            raise self._loi('xóa')
        return True


TEP_TAT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'telegram.json')
TB_TAT = 'Đang tắt gửi Telegram cho toàn phần mềm (data/telegram.json, "bat": false).'


def tg_tat():
    """Cong tac chung (31/12/2026): True = khong gui gi len Telegram. Moi ham gui deu hoi cho nay. Khong co tep -> dang bat.
    Bat lai: sua data/telegram.json thanh {"bat": true}; lich 10 phut tu chay lai bot."""
    try:
        with open(TEP_TAT, encoding='utf-8-sig') as f:
            return json.load(f).get('bat') is False
    except FileNotFoundError:
        return False
    except (OSError, ValueError, AttributeError):       # tep hong -> chon phia khong gui
        return True


_KHO = None      # test thay bang kho gia (co ghi/doc/xoa)


def _kho():
    global _KHO
    if _KHO is None:
        _KHO = _KhoWindows()
    return _KHO


def kiem(token, chat_id):
    """Chuan hoa + kiem dang. Loi KHONG chua token."""
    token, chat_id = (token or '').strip(), (chat_id or '').strip()
    if not RE_TOKEN.match(token):
        raise ValueError('Token không đúng dạng (số:chuỗi, vd 123456789:AAE…) – lấy ở @BotFather.')
    if not RE_CHAT.match(chat_id):
        raise ValueError('chat_id không đúng dạng (số, vd 123456789 hoặc -100…; hoặc @ten_kenh).')
    return token, chat_id


def luu(token, chat_id):
    token, chat_id = kiem(token, chat_id)
    _kho().ghi(TARGET, chat_id, token.encode('utf-8'))
    return che(token)


def doc():
    """(token, chat_id) hoac (None, None). CHI dung de nap vao tien trinh btc_forecast - khong tra ve trinh duyet."""
    try:
        kq = _kho().doc(TARGET)
    except OSError:
        return None, None
    if not kq:
        return None, None
    user, blob = kq
    return blob.decode('utf-8', 'replace') or None, user or None


def xoa():
    return _kho().xoa(TARGET)


def che(token):
    """'9065…eovk' - an toan de hien / ghi nhat ky."""
    t = token or ''
    return (t[:4] + '…' + t[-4:]) if len(t) > 12 else ('…' if t else '')


def trang_thai():
    """Cho trang: chi co ban che, khong co token."""
    try:
        token, chat = doc()
        loi = ''
    except Exception as e:                     # pragma: no cover - doc() da bat OSError
        token, chat, loi = None, None, str(e)
    return dict(da_luu=bool(token), che=che(token), chat_id=chat or '', loi=loi, tat=tg_tat())


def nap_env(env=None):
    """Dua token trong Credential Manager vao env (mac dinh os.environ), uu tien hon .env / bien san co.
    Tra ve token (de che nhat ky) hoac None neu chua luu."""
    env = os.environ if env is None else env
    token, chat = doc()
    if token and chat:
        env['TELEGRAM_BOT_TOKEN'] = token
        env['TELEGRAM_CHAT_ID'] = chat
        return token
    return None


class _LuongChe:
    """Boc stdout/stderr: thay token bang ban che truoc khi ghi."""
    def __init__(self, goc, token):
        self._goc, self._tk, self._che = goc, token, che(token)

    def write(self, s):
        return self._goc.write(s.replace(self._tk, self._che) if isinstance(s, str) else s)

    def __getattr__(self, k):
        return getattr(self._goc, k)


def che_nhat_ky(token):
    """Moi ban ghi logging (ca traceback) va stdout/stderr cua tien trinh nay khong con chua token."""
    if not token:
        return
    c = che(token)
    goc = logging.getLogRecordFactory()

    def tao(*a, **k):
        r = goc(*a, **k)
        try:
            m = r.getMessage()
            if token in m:
                r.msg, r.args = m.replace(token, c), ()
            if r.exc_info and not r.exc_text:
                r.exc_text = logging.Formatter().formatException(r.exc_info).replace(token, c)
        except Exception:
            pass
        return r
    logging.setLogRecordFactory(tao)
    if not isinstance(sys.stdout, _LuongChe) and sys.stdout is not None:
        sys.stdout = _LuongChe(sys.stdout, token)
    if not isinstance(sys.stderr, _LuongChe) and sys.stderr is not None:
        sys.stderr = _LuongChe(sys.stderr, token)


def nap_va_che():
    """Goi o dau moi tien trinh LAVITA chay btc_forecast."""
    tk = nap_env()
    che_nhat_ky(tk or os.environ.get('TELEGRAM_BOT_TOKEN'))
    return tk
