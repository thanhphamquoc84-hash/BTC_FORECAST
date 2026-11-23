# -*- coding: utf-8 -*-
"""I1 (23/11/2026) - do thoi gian tung buoc cua 1 lan cap nhat + muc tai may trong luc do.

Vi sao: 21 - 23/11 moi lan cap nhat mat 75 - 115 phut (binh thuong ~5 phut) roi tu het, khong con so do nao de biet do dau.
Tu nay moi lan chay ghi 1 dong `thoi_gian` vao logs\\van_hanh.jsonl:
  buoc   : {ten buoc: giay}                       (buoc nao cham)
  cpu_tb : % CPU ca may trung binh trong lan chay  (may co ban khong)
  cpu_minh: % CPU cua chinh lan cap nhat           (ban do minh hay do chuong trinh khac)
  top    : [[ten chuong trinh, giay CPU da dung trong lan chay], ...]  (chuong trinh nao chiem may)

Chi doc so do cua Windows (ctypes, thu vien chuan), khong dung / khong dong / khong doi uu tien tien trinh nao.
Khong doc duoc (khong phai Windows, bi tu choi quyen) -> truong do = None, KHONG lam hong lan cap nhat.
"""
import contextlib
import os
import sys
import time

SO_TOP = 5
CHAM_GIAY = 900            # lan chay dai hon muc nay -> ghi them 1 dong canh bao vao lich.log


# ======================= thoi gian tung buoc =======================
class DongHo:
    """Cong don thoi gian theo ten buoc. `with dh.buoc('ten'):` hoac `dh.boc(module, 'ten_ham', 'ten buoc')`."""

    def __init__(self, gio=time.time):
        self._gio = gio
        self.buoc_giay = {}
        self._moc = gio()

    def moc(self, ten=None):
        """Thoi gian tu moc truoc den gio tinh cho buoc `ten` (ten=None: chi dat lai moc)."""
        t = self._gio()
        if ten:
            self.cong(ten, t - self._moc)
        self._moc = t

    def cong(self, ten, giay):
        self.buoc_giay[ten] = self.buoc_giay.get(ten, 0.0) + max(0.0, giay)

    @contextlib.contextmanager
    def buoc(self, ten):
        t = self._gio()
        try:
            yield
        finally:
            self.cong(ten, self._gio() - t)

    @contextlib.contextmanager
    def boc(self, doi_tuong, ham):
        """Tam thay cac ham cua `doi_tuong` bang ban co bam gio; ra khoi `with` thi tra lai nguyen ban (ke ca khi loi).
        ham = {ten_ham: ten_buoc}. Ham khong ton tai -> bo qua."""
        cu = {}
        for ten_ham, ten_buoc in ham.items():
            goc = getattr(doi_tuong, ten_ham, None)
            if not callable(goc):
                continue
            cu[ten_ham] = goc
            setattr(doi_tuong, ten_ham, self._bam(goc, ten_buoc))
        try:
            yield
        finally:
            for ten_ham, goc in cu.items():
                setattr(doi_tuong, ten_ham, goc)

    def _bam(self, goc, ten_buoc):
        def ham(*a, **k):
            t = self._gio()
            try:
                return goc(*a, **k)
            finally:
                self.cong(ten_buoc, self._gio() - t)
        ham.__name__ = getattr(goc, '__name__', 'ham')
        return ham

    def tom_tat(self):
        return {k: round(v, 1) for k, v in sorted(self.buoc_giay.items(), key=lambda kv: -kv[1])}


# ======================= tai may (Windows, chi doc) =======================
def _ft(ft):
    return ((ft.dwHighDateTime << 32) | ft.dwLowDateTime) / 1e7        # FILETIME (100 ns) -> giay


def cpu_may():
    """(giay ban, giay tong) cong don cua ca may tu luc bat may; None neu khong doc duoc."""
    if os.name != 'nt':
        return None
    try:
        import ctypes
        from ctypes import wintypes
        i, k, u = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
        if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u)):
            return None
        tong = _ft(k) + _ft(u)                      # kernel da gom ca idle
        return tong - _ft(i), tong
    except Exception:
        return None


def cpu_tien_trinh():
    """{pid: (ten, giay CPU da dung)} cua cac tien trinh doc duoc; {} neu khong doc duoc gi."""
    if os.name != 'nt':
        return {}
    try:
        import ctypes
        from ctypes import wintypes
        k32, psapi = ctypes.windll.kernel32, ctypes.windll.psapi
        k32.OpenProcess.restype = wintypes.HANDLE
        k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k32.CloseHandle.argtypes = [wintypes.HANDLE]
        k32.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
        k32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
        mang = (wintypes.DWORD * 4096)()
        can = wintypes.DWORD()
        if not psapi.EnumProcesses(ctypes.byref(mang), ctypes.sizeof(mang), ctypes.byref(can)):
            return {}
        kq = {}
        for pid in mang[:can.value // ctypes.sizeof(wintypes.DWORD)]:
            if not pid:
                continue
            h = k32.OpenProcess(0x1000, False, pid)             # PROCESS_QUERY_LIMITED_INFORMATION: chi doc
            if not h:
                continue
            try:
                c, e, kt, ut = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
                if not k32.GetProcessTimes(h, ctypes.byref(c), ctypes.byref(e), ctypes.byref(kt), ctypes.byref(ut)):
                    continue
                dem = ctypes.create_unicode_buffer(520)
                n = wintypes.DWORD(520)
                ten = os.path.basename(dem.value) if k32.QueryFullProcessImageNameW(h, 0, dem, ctypes.byref(n)) else '?'
                kq[int(pid)] = (ten or '?', _ft(kt) + _ft(ut))
            finally:
                k32.CloseHandle(h)
        return kq
    except Exception:
        return {}


def so_nhan():
    return os.cpu_count() or 1


def chup():
    """Anh chup luc bat dau lan chay."""
    return dict(luc=time.time(), may=cpu_may(), tt=cpu_tien_trinh(), minh=time.process_time())


def so_sanh(dau, cuoi=None, pid_minh=None, so_top=SO_TOP):
    """So 2 anh chup -> cpu_tb (% ca may), cpu_minh (% ca may do chinh tien trinh nay), top chuong trinh dung CPU nhieu nhat.
    Tien trinh da tat giua chung khong dem duoc (thieu so cuoi) - cpu_tb van tinh du vi lay tu so cua ca may."""
    cuoi = cuoi or chup()
    pid_minh = os.getpid() if pid_minh is None else pid_minh
    giay = max(1e-6, cuoi['luc'] - dau['luc'])
    kq = dict(giay=round(giay, 1), so_nhan=so_nhan(), cpu_tb=None, cpu_minh=None, top=[])
    if dau.get('may') and cuoi.get('may'):
        tong = cuoi['may'][1] - dau['may'][1]
        if tong > 0:
            kq['cpu_tb'] = round(100.0 * max(0.0, cuoi['may'][0] - dau['may'][0]) / tong, 1)
    kq['cpu_minh'] = round(100.0 * max(0.0, cuoi['minh'] - dau['minh']) / (giay * so_nhan()), 1)
    gop = {}
    for pid, (ten, cpu) in (cuoi.get('tt') or {}).items():
        truoc = (dau.get('tt') or {}).get(pid)
        da_dung = cpu - truoc[1] if truoc and truoc[0] == ten and cpu >= truoc[1] else cpu if not truoc else 0.0
        if pid == pid_minh:
            ten = '(lần cập nhật này)'
        if da_dung > 0:
            gop[ten] = gop.get(ten, 0.0) + da_dung
    kq['top'] = [[ten, round(s, 1)] for ten, s in sorted(gop.items(), key=lambda kv: -kv[1])[:so_top] if s >= 1.0]
    return kq


def cau_tom_tat(buoc, tai):
    """1 dong de doc trong lich.log."""
    b = ', '.join('%s %.0fs' % (k, v) for k, v in list(buoc.items())[:6] if v >= 1) or 'khong buoc nao tren 1 giay'
    cpu = 'CPU may %s%%, rieng lan nay %s%%' % ('?' if tai.get('cpu_tb') is None else tai['cpu_tb'], '?' if tai.get('cpu_minh') is None else tai['cpu_minh'])
    top = '; dung CPU nhieu nhat: ' + ', '.join('%s %.0fs' % (t, s) for t, s in tai.get('top') or []) if tai.get('top') else ''
    return 'Thoi gian: %s | %s%s' % (b, cpu, top)


def ket_thuc(dh, dau, VH=None, log=None, goc=None):
    """Goi cuoi lan cap nhat: ghi 1 dong `thoi_gian` vao van_hanh.jsonl + 1 dong vao lich.log. Loi o day khong duoc lam hong lan chay."""
    try:
        tai = so_sanh(dau)
        buoc = dh.tom_tat()
        if VH is not None:
            VH.ghi('thoi_gian', goc=goc, giay=tai['giay'], buoc=buoc, cpu_tb=tai['cpu_tb'], cpu_minh=tai['cpu_minh'], so_nhan=tai['so_nhan'], top=tai['top'])
        if log is not None:
            log.info(cau_tom_tat(buoc, tai))
            if tai['giay'] > CHAM_GIAY:
                log.warning('LAN CHAY CHAM (%.0f phut) - xem dong "Thoi gian" o tren de biet buoc nao / chuong trinh nao', tai['giay'] / 60)
        return dict(tai, buoc=buoc)
    except Exception as e:
        if log is not None:
            log.warning('Khong ghi duoc thoi gian (%s)', e)
        return None


def doc_gan_day(n=24, goc=None, VH=None):
    """n dong `thoi_gian` gan nhat (moi nhat truoc) - cho CLI / trang Van hanh."""
    VH = VH or __import__('lavita_van_hanh')
    return VH.doc_nhat_ky(n, 'thoi_gian', goc=goc)


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    ds = doc_gan_day(int(sys.argv[1]) if len(sys.argv) > 1 else 24)
    if not ds:
        print('Chua co dong thoi_gian nao (cho lan cap nhat ke tiep).')
    for d in ds:
        print('%s  %5.0f giay | %s' % (d.get('ts', '?'), d.get('giay') or 0, cau_tom_tat(d.get('buoc') or {}, d)))
