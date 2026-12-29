# -*- coding: utf-8 -*-
"""Bao cao phan tich BTCUSDT: ham tinh thuan (khong goi mang)."""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'giao_dien'))
import bao_cao_phan_tich as B   # noqa: E402


class TestBaoCaoPhanTich(unittest.TestCase):
    def test_dinh_dang(self):
        self.assertEqual(B.g(48662.3), '48.662')
        self.assertEqual(B.pt(-1.234), '−1,2%')

    def test_gop_vung(self):
        self.assertEqual(B.gop_vung([47664, 47759, 47854, 50041], 95), ['47.616 – 47.902', '49.994 – 50.088'])
        self.assertEqual(B.gop_vung([], 95), [])

    def test_ra_so(self):
        goc = 'SuperTrend 53.284, VAL 48.187, OI 119.315 BTC'
        kq = B.ra_so('Giá dưới 53.284, hỗ trợ 48.190, mốc lạ 51.000', goc)
        self.assertEqual(kq['khop'], 2)               # 48.190 lech 0,006% voi 48.187 -> khop
        self.assertEqual(kq['khong_khop'], [51000.0])

    def test_moc_manh_bo_moc_qua_sat_va_yeu(self):
        ds = [dict(giua=48280, trong_so=5), dict(giua=48200, trong_so=1), dict(giua=48150, trong_so=3.5)]
        self.assertEqual(B._moc_manh(ds, 48276)['giua'], 48150)   # 48.280 cach <0,1%; 48.200 yeu

    def test_supertrend_huong(self):
        c = [100 + i for i in range(40)]
        st, hg, _ = B.supertrend([x + 1 for x in c], [x - 1 for x in c], c)
        self.assertEqual(hg[-1], 1)
        self.assertLess(st[-1], c[-1])
        c = [200 - i for i in range(40)]
        st, hg, _ = B.supertrend([x + 1 for x in c], [x - 1 for x in c], c)
        self.assertEqual(hg[-1], -1)


if __name__ == '__main__':
    unittest.main()
