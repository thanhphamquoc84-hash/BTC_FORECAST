# -*- coding: utf-8 -*-
"""D7 - mua 1 lan so voi chia 3 phan mua dan khi gia giam."""
import os, sys, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
import numpy as np
import lavita_mua_dan as MD

PHI = MD.PHI


def duong(dong, thap=None, cao=None, w=24):
    """Gia vao 100 tai nen 0; dong / thap / cao: {vi tri: gia}; con lai 100."""
    c, h, l = np.full(w + 1, 100.0), np.full(w + 1, 100.0), np.full(w + 1, 100.0)
    for i, g in dong.items():
        c[i] = g
    for i, g in (thap or {}).items():
        l[i] = g
    for i, g in (cao or {}).items():
        h[i] = g
    return c, h, l, np.array([0])


class MuaDan(unittest.TestCase):
    def test_mua_1_lan(self):
        loi, von = MD.mo_phong(*duong({24: 105}), (1, 0.0, None, 24))
        self.assertAlmostEqual(loi[0], 0.05 - PHI)
        self.assertAlmostEqual(von[0], 1.0)

    def test_chia_3_gia_len_ngay_chi_dung_1_phan(self):
        loi, von = MD.mo_phong(*duong({24: 106}), (3, 0.02, None, 24))
        self.assertAlmostEqual(von[0], 1 / 3)
        self.assertAlmostEqual(loi[0], (0.06 - PHI) / 3)                 # chi 1/3 von huong loi

    def test_chia_3_gia_giam_mua_du_3_phan(self):
        loi, von = MD.mo_phong(*duong({24: 94}, thap={3: 97.9, 6: 95.9}), (3, 0.02, None, 24))
        self.assertAlmostEqual(von[0], 1.0)
        mong = (94 / 100 + 94 / 98 + 94 / 96 - 3 - 3 * PHI) / 3
        self.assertAlmostEqual(loi[0], mong)
        mot, _ = MD.mo_phong(*duong({24: 94}), (1, 0.0, None, 24))
        self.assertGreater(loi[0], mot[0])                               # gia von thap hon -> lo it hon mua 1 lan

    def test_chot_tren_gia_von_trung_binh(self):
        # mua them o 98 tai nen 3 -> gia von TB = 2 / (1 + 1/0,98) ~ 98,99; chot +2% + phi ~ 101,17
        loi, von = MD.mo_phong(*duong({24: 90}, thap={3: 97.9}, cao={8: 101.3}), (3, 0.02, 0.02, 24))
        self.assertAlmostEqual(von[0], 2 / 3)
        self.assertAlmostEqual(loi[0], 2 * 0.02 / 3)
        loi, _ = MD.mo_phong(*duong({24: 90}, thap={3: 97.9}, cao={3: 101.3}), (3, 0.02, 0.02, 24))
        self.assertLess(loi[0], 0)                                       # cung nen vua mua them: khong tinh chot -> ban cuoi ky, lo

    def test_ten(self):
        self.assertEqual(len(MD.PHUONG_AN), 12)
        self.assertIn('chia 3', MD.ten_pa((3, 0.02, 0.02, 24)))


if __name__ == '__main__':
    unittest.main()
