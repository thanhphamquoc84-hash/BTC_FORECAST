# -*- coding: utf-8 -*-
"""D6 - dieu kien 'dang chay test' cua lavita_cap_nhat: phai SAI trong lan chay that du numpy / pandas da nap unittest (loi cu: luon dung -> viec theo lich bi bo)."""
import os, subprocess, sys, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)


class DieuKienTest(unittest.TestCase):
    def test_trong_test_thi_dung(self):
        import lavita_cap_nhat as CN
        self.assertTrue(CN._dang_test())

    def test_chay_that_thi_sai_du_da_nap_unittest(self):
        ma = ("import sys, unittest; sys.path.insert(0, %r); import lavita_cap_nhat as CN; "
              "print('unittest' in sys.modules, CN._dang_test())" % GOC)
        ra = subprocess.run([sys.executable, '-c', ma], capture_output=True, text=True, timeout=120)
        self.assertEqual(ra.stdout.strip(), 'True False', ra.stderr[-300:])

    def test_khong_con_dieu_kien_cu(self):
        with open(os.path.join(GOC, 'lavita', 'van_hanh', 'lavita_cap_nhat.py'), encoding='utf-8') as f:
            s = f.read()
        self.assertNotIn("'unittest' not in sys.modules", s)
        self.assertEqual(s.count('not _dang_test()'), 3)


if __name__ == '__main__':
    unittest.main()
