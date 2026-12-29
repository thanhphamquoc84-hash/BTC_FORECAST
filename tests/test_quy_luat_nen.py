# -*- coding: utf-8 -*-
import os, sys, unittest

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'giao_dien'))
import quy_luat_nen as Q  # noqa: E402

NGAY = 86400000


def nen(ds_r, t0='2020-01-06', freq='D'):
    """DataFrame nen tu day % thay doi."""
    r = np.array(ds_r, dtype=float)
    c = 100 * np.cumprod(1 + r / 100)
    o = c / (1 + r / 100)
    x = pd.DataFrame(dict(o=o, h=np.maximum(o, c) * 1.01, l=np.minimum(o, c) * 0.99, c=c), index=pd.date_range(t0, periods=len(r), freq=freq))
    x['r'], x['xanh'] = r, r > 0
    x['bien'] = (x['h'] / x['l'] - 1) * 100
    return x


class TestDemNen(unittest.TestCase):
    def test_bo_nen_chua_dong(self):
        ds = [[i * NGAY, '100', '110', '90', '105', '1', (i + 1) * NGAY - 1] for i in range(3)]
        self.assertEqual(len(Q.thanh_khung(ds, 2.5 * NGAY)), 2)

    def test_dem_va_chuoi(self):
        d = Q.dem_nen(nen([1, 2, 3, -1, -5, 4, -1, -1]))
        self.assertEqual((d['n'], d['xanh'], d['do']), (8, 4, 4))
        self.assertEqual((d['chuoi_xanh'], d['chuoi_do'], d['hien_tai']), (3, 2, (False, 2)))
        self.assertAlmostEqual(d['max_giam'][0], -5)
        self.assertEqual(d['nam'], {2020: (4, 4)})

    def test_so_sanh_dung_nen_ke_tiep(self):
        x = nen([1, -1] * 100)                                  # luon doi mau: sau xanh khong bao gio xanh
        k = Q._so_sanh('t', x['xanh'], x['xanh'].astype(float).shift(-1), x['r'].shift(-1))
        self.assertEqual((k['xanh'], k['con_lai'], k['on_dinh']), (0, 100, True))
        self.assertLess(k['p'], 1e-6)
        self.assertIsNone(Q._so_sanh('it mau', pd.Series([True] * 5 + [False] * 195, x.index), x['xanh'].astype(float), x['r']))

    def test_hieu_chinh_nhieu_gia_thuyet(self):
        ds = Q.hieu_chinh([dict(p=0.0001, on_dinh=True), dict(p=0.0002, on_dinh=False), dict(p=0.03, on_dinh=True)] + [dict(p=0.5, on_dinh=True)] * 0
                          + [dict(p=0.5 + i / 100, on_dinh=True) for i in range(17)])
        self.assertEqual([k['loai'] for k in ds[:4]], ['dat', 'theo_doi', 'theo_doi', 'khong'])
        self.assertAlmostEqual(ds[0]['q'], 0.002)
        self.assertEqual([k['q'] for k in ds], sorted(k['q'] for k in ds))

    def test_ngau_nhien_khong_ra_quy_luat(self):
        rng = np.random.default_rng(3)
        D = {'1d': nen(rng.normal(0, 2, 2100)), '1w': nen(rng.normal(0, 5, 300), freq='7D'), '1M': nen(rng.normal(0, 10, 100), freq='MS')}
        ql = Q.quy_luat(D)
        self.assertGreater(len(ql['ds']), 40)
        self.assertEqual([k['ten'] for k in ql['ds'] if k['loai'] == 'dat'], [])
        for k in ('day', 'dinh', 'day_nn', 'dinh_nn'):
            self.assertAlmostEqual(ql['tuan'][k].sum(), 100, places=6)
        self.assertLess(np.abs(ql['tuan']['z_day']).max(), 4)    # khong co thien lech theo thu
        self.assertTrue(all(n >= 1 for _, _, n, _ in Q.dang_xay_ra(D, ql)))


if __name__ == '__main__':
    unittest.main()
