# -*- coding: utf-8 -*-
import os, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import bao_cao_dinh_ky as K   # noqa: E402
import manh_hon_btc as M   # noqa: E402
import so_bai_hoc as B   # noqa: E402
import trang_manh_11_khung as T   # noqa: E402


class Khung11(unittest.TestCase):
    def test_lui_dung_so_nen_va_thieu_lich_su(self):
        m5 = [float(i + 1) for i in range(290)]
        r = M.thay_doi_11(m5, [1.0] * 100 + [2.0], [1.0] + [2.0] * 364 + [4.0])
        for ma, n in (('15m', 3), ('30m', 6), ('1h', 12), ('4h', 48), ('12h', 144), ('24h', 288)):
            self.assertAlmostEqual(r[ma], (290 / (290 - n) - 1) * 100)
        self.assertIsNone(r['7d'])
        self.assertAlmostEqual(r['90d'], 100.0)
        self.assertAlmostEqual(r['365d'], 300.0)
        self.assertEqual([k[0] for k in M.KHUNG_11], ['15m', '30m', '1h', '4h', '12h', '24h', '7d', '30d', '90d', '180d', '365d'])

    def test_hon_btc_khac_voi_tu_tang(self):
        D = {'BTCUSDT': {'1h': -5.0}, 'AUSDT': {'1h': 2.0}, 'BUSDT': {'1h': -1.0}, 'CUSDT': {'1h': -9.0}, 'DUSDT': {'1h': None}}
        r = M.xep_11(D)['1h']
        self.assertEqual((r['co'], r['hon'], r['tang']), (3, 2, 1))
        self.assertEqual([x[0] for x in r['ds']], ['AUSDT', 'BUSDT'])
        self.assertAlmostEqual(r['ds'][0][2], 7.0)
        self.assertEqual([x[0] for x in K.gon_11(D)['1h']['ds']], ['AUSDT'])
        self.assertEqual(M.xep_11(D)['365d']['co'], 0)          # BTC thieu so -> khong so


class BangLon(unittest.TestCase):
    def test_to_mau_dung_o_va_xep_theo_cot(self):
        d = lambda **k: dict({m: None for m in T.MA}, **k)
        D = {'BTCUSDT': d(**{'1h': -5.0, '24h': 1.0}), 'AUSDT': d(**{'1h': 2.0, '24h': 1.5}), 'BUSDT': d(**{'1h': -1.0, '24h': 9.0}), 'CUSDT': d(**{'1h': -9.0})}
        h = T.bang(D, '1h')
        hang = {x.split('</td>')[0]: x for x in h.split('<tr><td>')[1:]}
        self.assertEqual(list(hang), ['A', 'B', 'C'])
        self.assertIn('class="t" title="So với chính nó +2,0%">+7,0<', hang['A'])
        self.assertIn('<td title="So với chính nó −1,0%">+4,0<', hang['B'])          # hon BTC nhung van giam: khong to
        self.assertIn('class="a" title="So với chính nó −9,0%">−4,0<', hang['C'])
        self.assertEqual(list(x.split('</td>')[0] for x in T.bang(D, 'sai').split('<tr><td>')[1:]), ['B', 'A', 'C'])     # cot la -> 1 ngay, thieu so xuong cuoi
        self.assertEqual(h.count('<th'), 13)                                          # <thead> + Coin + 11 khung


class BaiHoc(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tep = os.path.join(t.name, 'a.json')

    def test_can_du_mau_moi_thanh_quy_tac(self):
        x = B.them('OI tăng thì giá đi xa', 'thử', self.tep)
        self.assertEqual(B.them('oi tăng thì giá đi xa', 'khác', self.tep)['ma'], x['ma'])
        with self.assertRaises(ValueError):
            B.doi_bac(x['ma'], 'quy_tac', 29, 'chưa đủ', self.tep)
        with self.assertRaises(ValueError):
            B.doi_bac(x['ma'], 'quy_tac', 40, ' ', self.tep)
        B.doi_bac(x['ma'], 'quy_tac', 40, 'đúng 30/40', self.tep)
        d = B.xem(self.tep)
        self.assertEqual((d['bai'][0]['bac'], len(d['doi'])), ('quy_tac', 1))

    def test_chi_ghi_khi_doi_hang(self):
        ds = [dict(ten='Vùng 1 giờ', muc='it')]
        self.assertEqual(B.dong_bo(ds, None, 1, self.tep), [])
        self.assertEqual(B.dong_bo(ds, None, 2, self.tep), [])
        self.assertEqual(B.dong_bo([dict(ten='Vùng 1 giờ', muc='tot')], None, 3, self.tep), ['Vùng 1 giờ: ít mẫu → dùng được.'])
        self.assertEqual(len(B.xem(self.tep)['doi']), 1)

    def test_tep_hong_khong_bi_ghi_de(self):
        with open(self.tep, 'w') as f:
            f.write('{hong')
        with self.assertRaises(ValueError):
            B.them('a', 'b', self.tep)
        with open(self.tep) as f:
            self.assertEqual(f.read(), '{hong')


if __name__ == '__main__':
    unittest.main()
