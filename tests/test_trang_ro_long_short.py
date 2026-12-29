# -*- coding: utf-8 -*-
"""Kiem thu trang Ro coin Long/Short trung hoa Beta (giao_dien/trang_ro_long_short.py)."""
import json, os, sys, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))

import khung as K  # noqa: E402
import trang_ro_long_short as RLS  # noqa: E402


class TestTrangRoLongShort(unittest.TestCase):
    def test_hop_dong_va_menu(self):
        K.chuan_bi()
        self.assertEqual(K.nhom_cua('ro-long-short')[2], 'Giao dịch')
        self.assertIn('id="p-ro-long-short"', K.HTML)
        self.assertIn('data-p="ro-long-short"', K.HTML)
        self.assertIn('khoi_tao', RLS.TRANG['get'])
        self.assertIn('mo_phong', RLS.TRANG['get'])

    def test_de_xuat_va_can_bang_beta(self):
        stats = {
            'BTCUSDT': {'symbol': 'BTCUSDT', 'gia': 50000.0, 'beta': 1.0, 'corr': 1.0, 'alpha_7d': 0.0, 'alpha_30d': 0.0, 'vol_7d': 8.0, 'resid_7d': 0.0, 'rs_score': 0.0, 'so_gio': 1000},
            'SOLUSDT': {'symbol': 'SOLUSDT', 'gia': 150.0, 'beta': 1.4, 'corr': 0.8, 'alpha_7d': 4.0, 'alpha_30d': 8.0, 'vol_7d': 12.0, 'resid_7d': 6.0, 'rs_score': 1.8, 'so_gio': 1000},
            'BNBUSDT': {'symbol': 'BNBUSDT', 'gia': 600.0, 'beta': 0.8, 'corr': 0.7, 'alpha_7d': 2.5, 'alpha_30d': 5.0, 'vol_7d': 9.0, 'resid_7d': 5.0, 'rs_score': 1.2, 'so_gio': 1000},
            'DOGEUSDT': {'symbol': 'DOGEUSDT', 'gia': 0.15, 'beta': 1.6, 'corr': 0.75, 'alpha_7d': -3.5, 'alpha_30d': -7.0, 'vol_7d': 15.0, 'resid_7d': 8.0, 'rs_score': -1.5, 'so_gio': 1000},
            'AVAXUSDT': {'symbol': 'AVAXUSDT', 'gia': 25.0, 'beta': 1.2, 'corr': 0.78, 'alpha_7d': -2.0, 'alpha_30d': -4.0, 'vol_7d': 13.0, 'resid_7d': 7.0, 'rs_score': -1.1, 'so_gio': 1000},
        }
        ro = RLS.de_xuat_ro(stats, che_do='trung_hoa', von=1000.0, don_bay=1.0, so_moi_chan=2)
        self.assertEqual(len(ro), 4)
        # Kiem tra Net Beta ~ 0
        tong = sum(x['usd'] for x in ro)
        self.assertAlmostEqual(tong, 1000.0, delta=1.0)
        net_b = sum((1 if x['chieu'] == 'LONG' else -1) * (x['usd'] / tong) * stats[x['symbol']]['beta'] for x in ro)
        self.assertAlmostEqual(net_b, 0.0, delta=0.02)

        # Kiem tra can_bang_beta khi nguoi dung sua lech USD
        ro[0]['usd'] = 700.0
        ro2 = RLS.can_bang_beta(ro, stats, beta_muc_tieu=0.0)
        tong2 = sum(x['usd'] for x in ro2)
        net_b2 = sum((1 if x['chieu'] == 'LONG' else -1) * (x['usd'] / tong2) * stats[x['symbol']]['beta'] for x in ro2)
        self.assertAlmostEqual(net_b2, 0.0, delta=0.02)

    def test_api_khoi_tao_du_lieu_that(self):
        d = RLS.api_khoi_tao({'che_do': 'trung_hoa', 'von': '1000', 'so_moi_chan': '3', 'ky_bt': '30d'})
        mp = d['mo_phong']
        self.assertNotIn('loi', mp)
        self.assertEqual(len(mp['items']), 6)
        self.assertEqual(len(mp['duong_pnl']), 31)   # -15% -> +15%
        self.assertLess(abs(mp['tong_hop']['net_beta_von']), 0.05)
        self.assertTrue(mp['backtest']['du'])
        json.dumps(d)


if __name__ == '__main__':
    unittest.main()
