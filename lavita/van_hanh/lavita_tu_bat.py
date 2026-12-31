# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TU BAT / TU HOI PHUC giao dien + bot Telegram (R4, 21/11/2026) - chi thu vien chuan.

Lich Windows LAVITA_COIN_TU_BAT goi 10 phut 1 lan (chay bang pythonw, khong hien cua so):
  giao dien: cong 127.0.0.1:8766 khong ai nghe  -> bat  _python\python.exe giao_dien\khung.py --khong_mo
  bot      : file nhip data\bot_telegram.nhip cu qua 5 phut va tien trinh ghi trong do khong con -> bat lavita_bot_telegram.py
Khong bat trung: cai nao dang chay thi de nguyen. Bot treo (tien trinh con nhung nhip cu) -> KHONG bat them, chi ghi nhat ky.
Nhat ky: logs\tu_bat.log (chi ghi khi co viec). Go: xoa tac vu LAVITA_COIN_TU_BAT trong Task Scheduler.
Chay tay:  .venv\Scripts\python.exe lavita_tu_bat.py [--xem]   (--xem: chi bao tinh trang, khong bat gi)
"""
import ctypes, json, os, socket, subprocess, sys, time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # goc repo (file nay nam trong lavita\<nhom>\)
CONG = 8766
NHIP_CU_GIAY = 300
TEN_LICH = 'LAVITA_COIN_TU_BAT'


def cong_mo(cong=CONG):
    s = socket.socket()
    s.settimeout(3)
    try:
        return s.connect_ex(('127.0.0.1', cong)) == 0
    finally:
        s.close()


def tien_trinh_con(pid):
    """True neu tien trinh pid con chay (Windows). Khong xac dinh duoc -> False."""
    try:
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, int(pid))        # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        ma = ctypes.c_ulong()
        ok = ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(ma))
        ctypes.windll.kernel32.CloseHandle(h)
        return bool(ok) and ma.value == 259                                    # STILL_ACTIVE
    except (AttributeError, ValueError, OSError):
        return False


def bot_tt(goc=None, bay_gio=None, con=tien_trinh_con):
    """-> 'chay' | 'treo' | 'chet'."""
    p = os.path.join(goc or GOC, 'data', 'bot_telegram.nhip')
    try:
        tuoi = (bay_gio or time.time()) - os.path.getmtime(p)
        with open(p) as f:
            pid = f.read().strip()
    except OSError:
        return 'chet'
    if tuoi <= NHIP_CU_GIAY:
        return 'chay'
    return 'treo' if pid.isdigit() and con(pid) else 'chet'


def _py(goc, *duong):
    for d in duong:
        p = os.path.join(goc, *d)
        if os.path.isfile(p):
            return p
    return None


def _bat(lenh, goc, log_ten):
    """Bat tien trinh tach roi, khong cua so; ra man hinh -> logs\\<log_ten>."""
    os.makedirs(os.path.join(goc, 'logs'), exist_ok=True)
    ra = open(os.path.join(goc, 'logs', log_ten), 'a', encoding='utf-8')
    co = getattr(subprocess, 'DETACHED_PROCESS', 0) | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0) | getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    return subprocess.Popen(lenh, cwd=goc, stdout=ra, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, creationflags=co,
                            env=dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1')).pid


def tg_tat(goc):
    """Cong tac chung data/telegram.json: {"bat": false} -> khong bat bot. Tep hong -> coi nhu tat."""
    try:
        with open(os.path.join(goc, 'data', 'telegram.json'), encoding='utf-8-sig') as f:
            return json.load(f).get('bat') is False
    except FileNotFoundError:
        return False
    except (OSError, ValueError, AttributeError):
        return True


def kiem(goc=None, chi_xem=False, cong=cong_mo, bot=bot_tt, bat=_bat):
    """-> ds dong da lam / tinh trang."""
    goc = goc or GOC
    ra = []
    if cong():
        ra.append('giao dien: dang chay')
    else:
        py = _py(goc, ('_python', 'python.exe'), ('.venv', 'Scripts', 'python.exe'))
        if chi_xem or not py:
            ra.append('giao dien: KHONG chay' + ('' if py else ' (khong thay Python)'))
        else:
            ra.append('giao dien: da bat lai (pid %s)' % bat([py, os.path.join('giao_dien', 'khung.py'), '--khong_mo'], goc, 'giao_dien_tu_bat.log'))
    if tg_tat(goc):
        ra.append('bot: tat theo data\\telegram.json')
        return ra
    tt = bot(goc)
    if tt == 'chay':
        ra.append('bot: dang chay')
    elif tt == 'treo':
        ra.append('bot: TREO (tien trinh con nhung khong co nhip) - khong bat them, can xem logs\\bot_telegram.log')
    else:
        py = _py(goc, ('.venv', 'Scripts', 'python.exe'), ('_python', 'python.exe'))
        if chi_xem or not py:
            ra.append('bot: KHONG chay' + ('' if py else ' (khong thay Python)'))
        else:
            ra.append('bot: da bat lai (pid %s)' % bat([py, '-u', 'lavita_bot_telegram.py'], goc, 'bot_telegram.log'))
    return ra


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    ra = kiem(chi_xem='--xem' in argv)
    if '--xem' in argv or any('da bat' in x or 'TREO' in x or 'KHONG' in x for x in ra):
        try:
            with open(os.path.join(GOC, 'logs', 'tu_bat.log'), 'a', encoding='utf-8') as f:
                f.write('%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), ' | '.join(ra)))
        except OSError:
            pass
    if sys.stdout:                                       # pythonw: khong co man hinh
        try:
            print('\n'.join(ra))
        except (OSError, ValueError):
            pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
