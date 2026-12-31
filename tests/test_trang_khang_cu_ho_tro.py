# -*- coding: utf-8 -*-
"""Kiem thu trang Khang cu & Ho tro da khung va da phuong phap (giao_dien/trang_khang_cu_ho_tro.py)."""
import json, math, os, sys, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))

import khung as K  # noqa: E402
import trang_khang_cu_ho_tro as KCHT  # noqa: E402


class TestTrangKhangCuHoTro(unittest.TestCase):
    def test_hop_dong_va_menu(self):
        K.chuan_bi()
        self.assertEqual(K.nhom_cua('khang-cu-ho-tro')[2], 'Phân tích coin')
        self.assertIn('id="p-khang-cu-ho-tro"', K.HTML)
        self.assertIn('data-p="khang-cu-ho-tro"', K.HTML)
        self.assertIn('khoi_tao', KCHT.TRANG['get'])
        self.assertIn('da_khung', KCHT.TRANG['get'])

    def test_tinh_6_phuong_phap_va_hop_luu(self):
        t0 = 1700000000000
        nen = []
        for i in range(180):
            px = 48000.0 + 1800.0 * math.sin(i / 8.0) + 400.0 * math.cos(i / 3.0)
            o = px - 120.0
            c = px + 120.0
            h = max(o, c) + 250.0
            l = min(o, c) - 250.0
            nen.append({'t': t0 + i * 3600000, 'o': o, 'h': h, 'l': l, 'c': c, 'v': 100.0 + (i % 7) * 20.0})
        r = KCHT.tinh_khang_cu_ho_tro(nen, '1h', 'BTCUSDT')
        self.assertEqual(set(r['phuong_phap'].keys()), {'swing', 'pivot', 'fibo', 'vp', 'dong', 'tron'})
        for k, ds in r['phuong_phap'].items():
            self.assertGreaterEqual(len(ds), 2, k)
        self.assertGreaterEqual(len(r['hop_luu']['khang_cu']) + len(r['hop_luu']['ho_tro']), 1)
        self.assertEqual(len(r['nen']), 70)
        self.assertEqual(len(r['vp_profile']), 24)
        json.dumps(r)


if __name__ == '__main__':
    unittest.main()
