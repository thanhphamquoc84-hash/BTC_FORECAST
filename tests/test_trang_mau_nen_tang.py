# -*- coding: utf-8 -*-
"""Kiem thu trang chuyen sau Mau hinh nen tang (giao_dien/trang_mau_nen_tang.py)."""
import json, os, sqlite3, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))

import khung as K  # noqa: E402
import mau_hinh_nen as MH  # noqa: E402
import trang_mau_nen_tang as MNT  # noqa: E402


class TestTrangMauNenTang(unittest.TestCase):
    def test_hop_dong_va_menu(self):
        K.chuan_bi()
        self.assertEqual(K.nhom_cua('mau-nen-tang')[2], 'Phân tích coin')
        self.assertIn('id="p-mau-nen-tang"', K.HTML)
        self.assertIn('data-p="mau-nen-tang"', K.HTML)
        self.assertEqual(MNT.TRANG['ma'], 'mau-nen-tang')
        self.assertIn('du_lieu', MNT.TRANG['get'])
        self.assertIn('quet', MNT.TRANG['get'])

    def test_du_18_mau_tang_va_chi_tiet(self):
        bull = [ma for ma, v in MH.MAU.items() if v[2] == 1]
        self.assertEqual(len(bull), 18)
        for ma in bull:
            self.assertIn(ma, MNT.CHI_TIET_TANG)
        d = MNT.api_du_lieu({})
        self.assertEqual(len(d['mau']), 18)
        self.assertEqual({x['ma'] for x in d['mau']}, set(bull))
        json.dumps(d)

    def test_gop_nen_va_do_khung_lon(self):
        td = tempfile.mkdtemp()
        os.makedirs(os.path.join(td, 'data'), exist_ok=True)
        db = os.path.join(td, 'data', 'btc.sqlite')
        c = sqlite3.connect(db)
        c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, volume REAL)')
        t0 = 1700000000000
        px = 40000.0
        rows = []
        for i in range(400):
            o = px
            delta = -300.0 if (i % 12 < 6) else 320.0
            cl = max(1000.0, o + delta)
            hi = max(o, cl) + 120.0
            lo = min(o, cl) - 180.0
            rows.append(('BTCUSDT', '1h', t0 + i * 3600000, o, hi, lo, cl, 100.0))
            px = cl
        c.executemany('INSERT INTO klines VALUES (?,?,?,?,?,?,?,?)', rows)
        c.commit()
        c.close()
        htf = MNT._do_khung_lon(td)
        self.assertIn('4h', htf)
        self.assertGreaterEqual(htf['4h']['so_nen'], 95)

    def test_api_quet_chi_tra_mau_tang(self):
        cu = MNT._tai_nen_binance
        try:
            t0 = 1700000000000
            nen = []
            px = 50000.0
            for i in range(60):
                # 8 nen giam lien tiep roi 1 nen bua / nhan chim tang
                if i < 50:
                    o, cl = px, px - 150.0
                elif i == 50:
                    o, cl = px, px - 400.0
                elif i == 51:
                    o, cl = px - 10.0, px + 500.0
                else:
                    o, cl = px, px + 100.0
                hi, lo = max(o, cl) + 60.0, min(o, cl) - 80.0
                nen.append({'t': t0 + i * 3600000, 'o': o, 'h': hi, 'l': lo, 'c': cl, 'v': 50.0})
                px = cl
            MNT._tai_nen_binance = lambda sym, khung, limit=95: nen
            d = MNT.api_quet({'coin': 'btc', 'khung': '1h'})
            self.assertEqual(d['symbol'], 'BTCUSDT')
            self.assertTrue(len(d['ket_qua']) >= 1)
            for m in d['ket_qua']:
                self.assertEqual(MH.MAU[m['ma']][2], 1)
        finally:
            MNT._tai_nen_binance = cu


if __name__ == '__main__':
    unittest.main()
