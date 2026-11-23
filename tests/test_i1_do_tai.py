# -*- coding: utf-8 -*-
"""I1 - do thoi gian tung buoc + tai may cua 1 lan cap nhat: dong ho cong don dung, boc ham roi tra lai nguyen ban (ke ca khi loi),
so sanh 2 anh chup ra dung %, khong doc duoc so do thi van chay, lan cap nhat ghi 1 dong `thoi_gian` (ke ca khi lan chay loi)."""
import os, subprocess, sys, types, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'tests'))
import lavita_do_tai as DO                              # noqa: E402
import lavita_cap_nhat as CN                            # noqa: E402
import lavita_van_hanh as VH                            # noqa: E402
import test_cap_nhat_van_hanh as _T                     # noqa: E402


class GioGia:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


class DongHo(unittest.TestCase):
    def test_buoc_moc_cong_don(self):
        g = GioGia()
        dh = DO.DongHo(g)
        with dh.buoc('a'):
            g.t += 5
        with dh.buoc('a'):
            g.t += 2
        dh.moc()
        g.t += 3
        dh.moc('b')
        g.t += 40
        dh.moc()                                        # dat lai moc: 40 giay nay khong tinh cho ai
        g.t += 1
        dh.moc('c')
        self.assertEqual(dh.tom_tat(), {'a': 7.0, 'b': 3.0, 'c': 1.0})
        self.assertEqual(list(dh.tom_tat()), ['a', 'b', 'c'])            # buoc cham nhat dung truoc

    def test_boc_bam_gio_va_tra_lai_nguyen_ban(self):
        g = GioGia()
        dh = DO.DongHo(g)
        m = types.SimpleNamespace(so=7)

        def f(x):
            g.t += 4
            return x * 2

        def hong():
            g.t += 1
            raise ValueError('x')
        m.f, m.hong = f, hong
        with dh.boc(m, {'f': 'buoc f', 'hong': 'buoc hong', 'khong_co': 'k', 'so': 's'}):
            self.assertIsNot(m.f, f)
            self.assertEqual(m.f(3), 6)
            self.assertEqual(m.f(1), 2)
            with self.assertRaises(ValueError):
                m.hong()
        self.assertIs(m.f, f)
        self.assertIs(m.hong, hong)
        self.assertEqual(m.so, 7)
        self.assertEqual(dh.tom_tat(), {'buoc f': 8.0, 'buoc hong': 1.0})
        with self.assertRaises(RuntimeError):
            with dh.boc(m, {'f': 'buoc f'}):
                raise RuntimeError('giua chung')
        self.assertIs(m.f, f)                                            # loi giua chung van tra lai ham goc


class TaiMay(unittest.TestCase):
    def test_so_sanh_2_anh_chup(self):
        dau = dict(luc=0.0, may=(100.0, 1000.0), minh=1.0, tt={1: ('a.exe', 10.0), 2: ('b.exe', 5.0), 3: ('a.exe', 1.0), 9: ('cu.exe', 50.0), 7: ('minh.exe', 0.0)})
        cuoi = dict(luc=100.0, may=(400.0, 1600.0), minh=31.0,
                    tt={1: ('a.exe', 70.0), 2: ('b.exe', 5.4), 3: ('a.exe', 21.0), 4: ('moi.exe', 8.0), 9: ('khac.exe', 3.0), 7: ('minh.exe', 30.0)})
        k = DO.so_sanh(dau, cuoi, pid_minh=7)
        self.assertEqual(k['cpu_tb'], 50.0)                              # (400-100) / (1600-1000)
        self.assertEqual(k['cpu_minh'], round(100.0 * 30 / (100 * DO.so_nhan()), 1))
        self.assertEqual(k['top'], [['a.exe', 80.0], ['(lần cập nhật này)', 30.0], ['moi.exe', 8.0]])     # gop cung ten; b.exe < 1 giay bi bo; pid 9 da doi chu -> khong tinh so cu
        self.assertEqual(DO.so_sanh(dau, cuoi, pid_minh=7, so_top=1)['top'], [['a.exe', 80.0]])

    def test_khong_doc_duoc_so_do_van_ra_ket_qua(self):
        k = DO.so_sanh(dict(luc=0.0, may=None, minh=0.0, tt={}), dict(luc=10.0, may=None, minh=0.0, tt={}))
        self.assertIsNone(k['cpu_tb'])
        self.assertEqual(k['top'], [])
        self.assertIn('CPU may ?%', DO.cau_tom_tat({}, k))

    @unittest.skipUnless(os.name == 'nt', 'chi Windows')
    def test_doc_so_that_tren_windows(self):
        a = DO.chup()
        self.assertGreater(a['may'][1], 0)
        self.assertIn(os.getpid(), a['tt'])
        __import__('time').sleep(0.4)                                    # so cua ca may chi nhich moi ~15 ms
        k = DO.so_sanh(a)
        self.assertTrue(0 <= k['cpu_tb'] <= 100, k)

    def test_cau_tom_tat(self):
        s = DO.cau_tom_tat({'du bao (tong)': 181.2, 'tai gia': 42.0, 'nho': 0.2}, dict(cpu_tb=41.5, cpu_minh=3.8, top=[['x.exe', 900.0]]))
        self.assertEqual(s, 'Thoi gian: du bao (tong) 181s, tai gia 42s | CPU may 41.5%, rieng lan nay 3.8%; dung CPU nhieu nhat: x.exe 900s')

    def test_ket_thuc_khong_bao_gio_nem_loi(self):
        class VHHong:
            def ghi(self, *a, **k):
                raise OSError('dia day')
        self.assertIsNone(DO.ket_thuc(DO.DongHo(), DO.chup(), VHHong(), None))

    def test_khong_keo_thu_vien_nang(self):
        ma = 'import sys\nsys.path.insert(0, %r)\nimport lavita_do_tai as D\nD.so_sanh(D.chup())\nassert "pandas" not in sys.modules and "numpy" not in sys.modules\nprint("OK")' % GOC
        r = subprocess.run([sys.executable, '-c', ma], capture_output=True, text=True)
        self.assertIn('OK', r.stdout, r.stderr)


class Luong(_T.CapNhat):
    """Lan cap nhat that (btcf gia) ghi dong `thoi_gian`."""
    test_tot = test_mat_mang_2_lan_bao_roi_hoi_phuc = test_loi_mang_trong_hourly_thu_lai = test_khoa_bo_qua = None

    def test_lan_chay_ghi_thoi_gian_tung_buoc(self):
        pl = self.mods['btcf.pipeline']
        pl.update_data = lambda: self.goi.append('tai')
        pl.forecast_all = lambda: self.goi.append('du_bao')
        goc_ham = pl.forecast_all
        self.hourly = lambda: (pl.update_data(), pl.forecast_all()) and None
        VH.mang_on = lambda: (True, '')
        self.assertEqual(CN.main(), 0)
        self.assertEqual(self.goi, ['hourly', 'tai', 'du_bao'])
        self.assertIs(pl.forecast_all, goc_ham)                           # da tra lai ham goc
        d = VH.doc_nhat_ky(loai='thoi_gian')
        self.assertEqual(len(d), 1)
        for k in ('hourly_job (tong)', 'tai gia', 'du bao (tong)', 'sao luu', 'kiem du lieu'):
            self.assertIn(k, d[0]['buoc'])
        self.assertNotIn('cham diem', d[0]['buoc'])                       # ham khong co trong pipeline gia -> bo qua
        self.assertEqual(d[0]['so_nhan'], DO.so_nhan())
        self.assertIsInstance(d[0]['top'], list)
        with open(os.path.join(self.g, 'logs', 'lich.log'), encoding='utf-8') as f:
            self.assertIn('Thoi gian: ', f.read())

    def test_lan_chay_loi_van_ghi_thoi_gian(self):
        VH.mang_on = lambda: (True, '')

        def hong():
            raise RuntimeError('hong giua chung')
        self.hourly = hong
        self.assertEqual(CN.main(), 1)
        self.assertEqual(len(VH.doc_nhat_ky(loai='thoi_gian')), 1)
        self.assertFalse(VH.doc_nhat_ky(loai='lan_chay')[0]['ok'])

    def test_ten_ham_boc_co_that_trong_pipeline(self):
        with open(os.path.join(GOC, 'btcf', 'pipeline.py'), encoding='utf-8') as f:
            ma = f.read()
        for ten in CN.BUOC_PIPELINE:
            self.assertTrue(('def %s(' % ten) in ma or ('import %s' % ten) in ma or (' %s,' % ten) in ma or (', %s' % ten) in ma, ten)


if __name__ == '__main__':
    unittest.main()
