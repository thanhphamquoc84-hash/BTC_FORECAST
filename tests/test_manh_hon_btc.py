# -*- coding: utf-8 -*-
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'giao_dien'))
import manh_hon_btc as M  # noqa: E402

K = [k for k, _, _ in M.KHUNG]
d = lambda *v: dict(zip(K, v))


class TestManhHonBTC(unittest.TestCase):
    def test_thay_doi_dung_moc_va_thieu_lich_su(self):
        r = M.thay_doi([80.0] + [100.0] * 240 + [110.0] * 36 + [120.0] * 11 + [121.0], [50.0] + [100.0] * 167 + [121.0])   # 289 nen 5 phut
        self.assertAlmostEqual(r['1h'], 10)                 # du 12 nen 5 phut
        self.assertAlmostEqual(r['4h'], 21)
        self.assertAlmostEqual(r['24h'], 51.25)
        self.assertAlmostEqual(r['7d'], 142)
        self.assertIsNone(r['30d'])

    def test_xep_hang_khi_btc_giam(self):
        D = {'BTCUSDT': d(-1, -2, -3, 5, -10), 'AUSDT': d(-0.5, 1, 2, 80, 3), 'BUSDT': d(-2, 3, -4, 6, -20), 'CUSDT': d(1, 1, 1, None, None)}
        bang, moi, dem = M.xep_hang(D)
        self.assertEqual([x[0] for x in bang['1h']], ['CUSDT', 'AUSDT'])        # giam it hon BTC van la manh hon
        self.assertEqual((moi, dem['4h'], dem['7d']), (['AUSDT'], (3, 3), (2, 2)))
        s, m = M.bao_cao(dict(luc=0, gia_btc=48000.0, coin=D), dict(luc=0, ca_5=['BUSDT']))
        self.assertEqual(m, ['AUSDT'])
        self.assertIn('mới vào nhóm 5 khung: A; rời nhóm: B', s)
        self.assertIn('Tăng sốc (> 60% / 7 ngày): A', s)

    def test_chon_coin_bo_hop_dong_khac(self):
        c = lambda s, **k: dict(dict(symbol=s, quoteAsset='USDT', contractType='PERPETUAL', status='TRADING', underlyingType='COIN'), **k)
        info = dict(symbols=[c('BTCUSDT'), c('AUSDT'), c('BUSDT'), c('TSLAUSDT', underlyingType='EQUITY'), c('XUSDT', status='SETTLING')])
        tk = [dict(symbol=s, quoteVolume=v) for s, v in (('BTCUSDT', 9), ('AUSDT', 1), ('BUSDT', 2), ('TSLAUSDT', 8), ('XUSDT', 7))]
        self.assertEqual(M.chon_coin(info, tk), ['BUSDT', 'AUSDT'])

    def test_do_sau_chi_giu_muc_phu_het(self):
        so = dict(bids=[['99.9', '1'], ['99.4', '2']], asks=[['100.1', '1'], ['100.7', '3']])
        r = M.do_sau(so)
        self.assertEqual([x[0] for x in r], [0.2, 0.5])
        self.assertAlmostEqual(r[0][1], 99.9)
        self.assertAlmostEqual(r[1][2], 100.1)

    def test_dong_tien_thieu_nguon_van_bao(self):
        def get(u):
            raise RuntimeError('mat mang')
        d = M.muc_dong_tien(48000.0, ['AUSDT'], get, db='khong_co.sqlite')
        self.assertEqual(sum('KHÔNG LẤY ĐƯỢC' in x for x in d), 3)
        self.assertEqual(d[-1], 'ETF BTC: chưa có số liệu')


if __name__ == '__main__':
    unittest.main()
