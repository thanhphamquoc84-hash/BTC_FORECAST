# -*- coding: utf-8 -*-
"""Kiem thu trang chuyen sau Mau hinh nen giam (giao_dien/trang_mau_nen_giam.py)."""
import json, os, sqlite3, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))

import khung as K  # noqa: E402
import mau_hinh_nen as MH  # noqa: E402
import trang_mau_nen_giam as MNG  # noqa: E402


class TestTrangMauNenGiam(unittest.TestCase):
    def test_hop_dong_va_menu(self):
        K.chuan_bi()
        self.assertEqual(K.nhom_cua('mau-nen-giam')[2], 'Phân tích coin')
        self.assertIn('id="p-mau-nen-giam"', K.HTML)
        self.assertIn('data-p="mau-nen-giam"', K.HTML)
        self.assertEqual(MNG.TRANG['ma'], 'mau-nen-giam')
        self.assertIn('du_lieu', MNG.TRANG['get'])
        self.assertIn('quet', MNG.TRANG['get'])

    def test_du_18_mau_giam_va_chi_tiet(self):
        bear = [ma for ma, v in MH.MAU.items() if v[2] == -1]
        self.assertEqual(len(bear), 18)
        for ma in bear:
            self.assertIn(ma, MNG.CHI_TIET_GIAM)
        d = MNG.api_du_lieu({})
        self.assertEqual(len(d['mau']), 18)
        self.assertEqual({x['ma'] for x in d['mau']}, set(bear))
        json.dumps(d)

    def test_gop_nen_va_do_khung_lon(self):
        td = tempfile.mkdtemp()
        os.makedirs(os.path.join(td, 'data'), exist_ok=True)
        db = os.path.join(td, 'data', 'btc.sqlite')
        c = sqlite3.connect(db)
        c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, volume REAL)')
        t0 = 1700000000000
        px = 60000.0
        rows = []
        for i in range(400):
            o = px
            delta = 300.0 if (i % 12 < 6) else -340.0
            cl = max(1000.0, o + delta)
            hi = max(o, cl) + 180.0
            lo = min(o, cl) - 120.0
            rows.append(('BTCUSDT', '1h', t0 + i * 3600000, o, hi, lo, cl, 100.0))
            px = cl
        c.executemany('INSERT INTO klines VALUES (?,?,?,?,?,?,?,?)', rows)
        c.commit()
        c.close()
        htf = MNG._do_khung_lon(td)
        self.assertIn('4h', htf)
        self.assertGreaterEqual(htf['4h']['so_nen'], 95)

    def test_api_quet_chi_tra_mau_giam(self):
        cu = MNG._tai_nen_binance
        try:
            t0 = 1700000000000
            nen = []
            px = 50000.0
            for i in range(60):
                # 8 nen tang lien tiep roi 1 nen nhan chim giam
                if i < 50:
                    o, cl = px, px + 150.0
                elif i == 50:
                    o, cl = px, px + 350.0
                elif i == 51:
                    o, cl = px + 10.0, px - 520.0
                else:
                    o, cl = px, px - 100.0
                hi, lo = max(o, cl) + 80.0, min(o, cl) - 60.0
                nen.append({'t': t0 + i * 3600000, 'o': o, 'h': hi, 'l': lo, 'c': cl, 'v': 50.0})
                px = cl
            MNG._tai_nen_binance = lambda sym, khung, limit=95: nen
            d = MNG.api_quet({'coin': 'btc', 'khung': '1h'})
            self.assertEqual(d['symbol'], 'BTCUSDT')
            self.assertTrue(len(d['ket_qua']) >= 1)
            for m in d['ket_qua']:
                self.assertEqual(MH.MAU[m['ma']][2], -1)
                self.assertIn('diem_vao', m)
                self.assertIn('kiem_nghiem', m)
        finally:
            MNG._tai_nen_binance = cu


if __name__ == '__main__':
    unittest.main()
