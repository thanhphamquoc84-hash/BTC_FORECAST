# -*- coding: utf-8 -*-
"""R4 - tu bat / tu hoi phuc: khong bat tien trinh that, khong dung lich Windows."""
import os, sys, tempfile, time, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
import lavita_tu_bat as TB   # noqa: E402


class TuBat(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.g = self._t.name
        os.makedirs(os.path.join(self.g, 'data'))
        os.makedirs(os.path.join(self.g, '_python'))
        open(os.path.join(self.g, '_python', 'python.exe'), 'w').close()

    def tearDown(self):
        self._t.cleanup()

    def _nhip(self, tuoi, pid='123'):
        p = os.path.join(self.g, 'data', 'bot_telegram.nhip')
        with open(p, 'w') as f:
            f.write(pid)
        os.utime(p, (time.time() - tuoi,) * 2)

    def test_trang_thai_bot(self):
        self.assertEqual(TB.bot_tt(self.g), 'chet')                               # chua co file nhip
        self._nhip(10)
        self.assertEqual(TB.bot_tt(self.g, con=lambda p: False), 'chay')
        self._nhip(1000)
        self.assertEqual(TB.bot_tt(self.g, con=lambda p: True), 'treo')
        self.assertEqual(TB.bot_tt(self.g, con=lambda p: False), 'chet')
        self._nhip(1000, 'khong phai so')
        self.assertEqual(TB.bot_tt(self.g, con=lambda p: True), 'chet')

    def test_dang_chay_thi_khong_bat_gi(self):
        da = []
        ra = TB.kiem(self.g, cong=lambda: True, bot=lambda g: 'chay', bat=lambda *a: da.append(a))
        self.assertEqual(da, [])
        self.assertEqual(ra, ['giao dien: dang chay', 'bot: dang chay'])

    def test_chet_thi_bat_lai_ca_hai(self):
        da = []
        ra = TB.kiem(self.g, cong=lambda: False, bot=lambda g: 'chet', bat=lambda lenh, goc, log: da.append((lenh, log)) or 77)
        self.assertEqual(len(da), 2)
        self.assertIn('khung.py', da[0][0][1])
        self.assertIn('--khong_mo', da[0][0])                                     # khong tu mo trinh duyet moi 10 phut
        self.assertEqual(da[1][0][-1], 'lavita_bot_telegram.py')
        self.assertTrue(all('da bat lai (pid 77)' in x for x in ra))

    def test_bot_treo_thi_khong_bat_them(self):
        da = []
        ra = TB.kiem(self.g, cong=lambda: True, bot=lambda g: 'treo', bat=lambda *a: da.append(a))
        self.assertEqual(da, [])
        self.assertIn('TREO', ra[1])

    def test_chi_xem_khong_bat(self):
        da = []
        ra = TB.kiem(self.g, chi_xem=True, cong=lambda: False, bot=lambda g: 'chet', bat=lambda *a: da.append(a))
        self.assertEqual(da, [])
        self.assertTrue(all('KHONG chay' in x for x in ra))

    def test_tien_trinh_hien_tai_con_song(self):
        self.assertTrue(TB.tien_trinh_con(os.getpid()))
        self.assertFalse(TB.tien_trinh_con('abc'))

    def test_bot_ghi_nhip(self):
        import lavita_bot_telegram as BOT
        BOT.nhip(self.g)
        with open(os.path.join(self.g, 'data', 'bot_telegram.nhip')) as f:
            self.assertEqual(f.read(), str(os.getpid()))
        self.assertEqual(TB.bot_tt(self.g), 'chay')


if __name__ == '__main__':
    unittest.main()
