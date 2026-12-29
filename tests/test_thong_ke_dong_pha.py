# -*- coding: utf-8 -*-
import os, sys, unittest

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'giao_dien'))
import thong_ke_dong_pha as K  # noqa: E402


class TestDongPha(unittest.TestCase):
    def test_xep_loai(self):
        self.assertEqual(K.xep_loai(dict(r=0.84, n=2600))[0], 'Đồng pha rất mạnh')
        self.assertEqual(K.xep_loai(dict(r=-0.38, n=1250))[0], 'Ngược pha vừa')
        self.assertEqual(K.xep_loai(dict(r=0.05, n=2600))[0], 'không đáng kể')
        self.assertEqual(K.xep_loai(dict(r=0.15, n=50))[0], 'không đáng kể')     # duoi 2/sqrt(50)=0,28

    def test_co_lech_can_ca_nguong_va_0_1(self):
        self.assertFalse(K._co_lech(dict(n=2600, dan=-0.08), 'dan'))            # vuot 2/sqrt(n) nhung < 0,1
        self.assertTrue(K._co_lech(dict(n=750, theo=0.39), 'theo'))
        self.assertFalse(K._co_lech(dict(n=750, theo=None), 'theo'))

    def test_r_va_cung_chieu(self):
        rng = np.random.default_rng(1)
        a = pd.Series(rng.normal(size=500))
        r, n, cung = K._r(a, -a)
        self.assertAlmostEqual(r, -1.0)
        self.assertEqual(n, 500)
        self.assertEqual(cung, 0)

    def test_bien_dong_thoi_gian(self):
        idx = pd.date_range('2025-01-06', periods=24 * 7 * 60, freq='h')
        c = pd.Series(100 + np.arange(len(idx)) * 0.01, index=idx)
        b = pd.DataFrame(dict(open=c, high=c * 1.01, low=c, close=c, volume=1.0))
        A = K.bien_dong_thoi_gian(dict(btc=b))
        self.assertEqual(len(A['gio_1n']), 24)
        self.assertEqual(len(A['thu_1n']), 7)
        self.assertAlmostEqual(A['gio_1n']['bien'].mean(), 1.0, places=6)


if __name__ == '__main__':
    unittest.main()
