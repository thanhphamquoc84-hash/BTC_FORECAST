# -*- coding: utf-8 -*-
"""P6 - khoa chong chay chong cua lavita_cap_nhat.py (data\\lich.khoa), btcf / bi_mat GIA, khong mang, chi thu vien chuan.

- Khoa moi (< 3 gio) -> bo qua lan nay, KHONG xoa khoa cua lan dang chay.
- Khoa cu (>= 3 gio, lan truoc bi tat ngang) -> chay binh thuong, xong thi xoa.
- Trong luc chay khoa ton tai va ghi PID; xong (ca khi loi) thi xoa.
- Hai tien trinh THAT chay cung luc: dung 1 tien trinh chay hourly_job.
"""
import logging, os, shutil, subprocess, sys, tempfile, textwrap, time, types, unittest
from pathlib import Path

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
import lavita_cap_nhat as CN      # noqa: E402
import lavita_van_hanh as VH      # noqa: E402
import lavita_kiem_du_lieu as KD  # noqa: E402
sys.path.insert(0, os.path.join(GOC, 'tests'))
from test_van_hanh import tao_db, chuoi, H   # noqa: E402


def _db(g):
    bay = int(time.time() * 1000) // H * H
    tao_db(os.path.join(g, 'data', 'btc.sqlite'), {'BTCUSDT': chuoi(20, tu=bay - 20 * H)})


class KhoaChayChong(unittest.TestCase):
    def setUp(self):
        self.g = tempfile.mkdtemp(prefix='p6_khoa_')
        os.makedirs(os.path.join(self.g, 'data'))
        _db(self.g)
        self.khoa = os.path.join(self.g, 'data', 'lich.khoa')
        self.cu = dict(kd=KD.GOC, goc=CN.GOC, vh=VH.GOC, ngu=VH._NGU, mang=VH.mang_on, gui=VH.gui_telegram, tk=list(VH._TK))
        CN.GOC, VH.GOC, KD.GOC, VH._NGU = Path(self.g), self.g, self.g, (lambda s: None)
        VH._TK[:] = ['']
        VH.gui_telegram = lambda t: True
        VH.mang_on = lambda: (True, '')
        self.goi = []
        cfg = types.SimpleNamespace(db_path=Path(self.g, 'data', 'btc.sqlite'), model_dir=Path(self.g, 'models'), daily_report_time='99:00')
        pl = types.ModuleType('btcf.pipeline')
        pl.hourly_job = lambda c, d: self.hourly()
        pl.daily_job = pl.weekly_job = lambda c, d: None
        mods = {'btcf': types.ModuleType('btcf'), 'btcf.pipeline': pl,
                'btcf.config': types.SimpleNamespace(load_config=lambda: cfg),
                'btcf.db': types.SimpleNamespace(DB=lambda p: None),
                'lavita_bi_mat': types.SimpleNamespace(nap_va_che=lambda: None),
                'lavita_canh_bao_rieng': types.SimpleNamespace(kiem_tra_lich=lambda p: []),
                'lavita_xu_huong': types.SimpleNamespace(moi_gio=lambda p: None)}
        mods['btcf'].pipeline = pl
        self.sm = {k: sys.modules.get(k) for k in mods}
        sys.modules.update(mods)
        self.hourly = lambda: self.goi.append('hourly')
        self.sao_luu, VH.sao_luu = VH.sao_luu, (lambda p: {})

    def tearDown(self):
        for k, v in self.sm.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
        CN.GOC, VH.GOC, VH._NGU, VH.mang_on, VH.gui_telegram = self.cu['goc'], self.cu['vh'], self.cu['ngu'], self.cu['mang'], self.cu['gui']
        VH._TK[:] = self.cu['tk']
        KD.GOC, VH.sao_luu = self.cu['kd'], self.sao_luu
        root = logging.getLogger()
        for h in list(root.handlers):
            h.close()
            root.removeHandler(h)
        shutil.rmtree(self.g, ignore_errors=True)

    def _khoa_tuoi(self, giay):
        with open(self.khoa, 'w') as f:
            f.write('99999')
        t = time.time() - giay
        os.utime(self.khoa, (t, t))

    def test_khoa_moi_bo_qua_va_giu_khoa(self):
        self._khoa_tuoi(2 * 3600 + 3500)                     # 2 gio 58 phut: van coi la dang chay
        self.assertEqual(CN.main(), 0)
        self.assertEqual(self.goi, [])
        self.assertTrue(os.path.exists(self.khoa))           # khong xoa khoa cua lan dang chay
        self.assertEqual(open(self.khoa).read(), '99999')
        self.assertEqual(VH.doc_nhat_ky()[0]['loai'], 'bo_qua')

    def test_khoa_cu_3_gio_thi_chay_va_xoa(self):
        self._khoa_tuoi(3 * 3600 + 60)                       # lan truoc bi tat ngang
        self.assertEqual(CN.main(), 0)
        self.assertEqual(self.goi, ['hourly'])
        self.assertFalse(os.path.exists(self.khoa))

    def test_khoa_ghi_pid_trong_luc_chay(self):
        thay = []
        self.hourly = lambda: thay.append(open(self.khoa).read())
        self.assertEqual(CN.main(), 0)
        self.assertEqual(thay, [str(os.getpid())])
        self.assertFalse(os.path.exists(self.khoa))

    def test_loi_van_xoa_khoa(self):
        def hong():
            raise ValueError('hong')
        self.hourly = hong
        self.assertEqual(CN.main(), 1)
        self.assertFalse(os.path.exists(self.khoa))
        self.assertFalse(VH.doc_trang_thai()['lan_cuoi_ok'])

    def test_lan_sau_chay_duoc_sau_khi_bo_qua(self):
        self._khoa_tuoi(60)
        CN.main()
        os.remove(self.khoa)                                 # lan truoc xong
        self.assertEqual(CN.main(), 0)
        self.assertEqual(self.goi, ['hourly'])


class HaiTienTrinhCungLuc(unittest.TestCase):
    """2 tien trinh python that cung goi lavita_cap_nhat.main(): hourly_job gia ngu 3 giay. Dung 1 lan chay."""

    def test_chi_1_lan_chay(self):
        g = tempfile.mkdtemp(prefix='p6_khoa2_')
        try:
            os.makedirs(os.path.join(g, 'data'))
            _db(g)
            kb = os.path.join(g, 'chay.py')
            with open(kb, 'w', encoding='utf-8') as f:
                f.write(textwrap.dedent('''
                    import os, sys, time, types
                    from pathlib import Path
                    sys.path.insert(0, %r)
                    G = %r
                    import lavita_cap_nhat as CN, lavita_van_hanh as VH, lavita_kiem_du_lieu as KD
                    CN.GOC, VH.GOC, KD.GOC = Path(G), G, G
                    VH.mang_on = lambda: (True, '')
                    CN._dang_test = lambda: True          # tien trinh con khong mang ten test_*: chan cac buoc goi mang / chay nang (vd kiem thu chien luoc Chu nhat 05 gio)
                    VH.gui_telegram = lambda t: True
                    VH.sao_luu = lambda p: {}
                    cfg = types.SimpleNamespace(db_path=Path(G, 'data', 'btc.sqlite'), model_dir=Path(G, 'models'), daily_report_time='99:00')
                    def hourly(c, d):
                        with open(os.path.join(G, 'chay.txt'), 'a') as f:
                            f.write('%%d\\n' %% os.getpid())
                        time.sleep(3)
                    pl = types.ModuleType('btcf.pipeline'); pl.hourly_job = hourly; pl.daily_job = pl.weekly_job = lambda c, d: None
                    b = types.ModuleType('btcf'); b.pipeline = pl
                    sys.modules.update({'btcf': b, 'btcf.pipeline': pl, 'btcf.config': types.SimpleNamespace(load_config=lambda: cfg),
                                        'btcf.db': types.SimpleNamespace(DB=lambda p: None),
                                        'lavita_bi_mat': types.SimpleNamespace(nap_va_che=lambda: None),
                                        'lavita_canh_bao_rieng': types.SimpleNamespace(kiem_tra_lich=lambda p: []),
                                        'lavita_xu_huong': types.SimpleNamespace(moi_gio=lambda p: None)})
                    sys.exit(CN.main())
                ''' % (GOC, g)))
            env = dict(os.environ, PYTHONIOENCODING='utf-8')
            a = subprocess.Popen([sys.executable, kb], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
            for _ in range(100):                             # cho tien trinh 1 tao khoa
                if os.path.exists(os.path.join(g, 'data', 'lich.khoa')):
                    break
                time.sleep(0.1)
            b = subprocess.run([sys.executable, kb], capture_output=True, env=env, timeout=60)
            a.wait(60)
            self.assertEqual((a.returncode, b.returncode), (0, 0))
            self.assertEqual(len(open(os.path.join(g, 'chay.txt')).read().split()), 1)
            self.assertFalse(os.path.exists(os.path.join(g, 'data', 'lich.khoa')))
        finally:
            shutil.rmtree(g, ignore_errors=True)


if __name__ == '__main__':
    unittest.main()
