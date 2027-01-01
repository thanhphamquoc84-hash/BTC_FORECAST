# -*- coding: utf-8 -*-
"""Kiem thu trang Chi so Binance (giao_dien/trang_chi_so_binance.py) bang du lieu GIA LAP - khong goi mang."""
import os, sys, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))

import trang_chi_so_binance as CSB  # noqa: E402

T0 = 1767000000000


def http_gia(path, p):
    n = int(p.get('limit', 1))
    if path == '/fapi/v1/premiumIndex':
        return {'symbol': p['symbol'], 'markPrice': '50000', 'indexPrice': '49990', 'lastFundingRate': '0.0006', 'nextFundingTime': T0}
    if path == '/fapi/v1/ticker/24hr':
        return {'lastPrice': '50000', 'priceChangePercent': '3.2', 'quoteVolume': '1.5e10'}
    if path == '/fapi/v1/openInterest':
        return {'openInterest': '80000'}
    if path == '/futures/data/openInterestHist':        # OI tang deu 1%/diem
        return [{'timestamp': T0 + i * 3600000, 'sumOpenInterest': '1', 'sumOpenInterestValue': str(1e9 * 1.001 ** i)} for i in range(n)]
    if path == '/futures/data/topLongShortPositionRatio':
        return [{'timestamp': T0 + i, 'longShortRatio': '1.4', 'longAccount': '0.58'} for i in range(n)]
    if path == '/futures/data/topLongShortAccountRatio':
        return [{'timestamp': T0 + i, 'longShortRatio': '1.2', 'longAccount': '0.55'} for i in range(n)]
    if path == '/futures/data/globalLongShortAccountRatio':
        return [{'timestamp': T0 + i, 'longShortRatio': '0.9', 'longAccount': '0.4737'} for i in range(n)]
    if path == '/futures/data/takerlongshortRatio':
        return [{'timestamp': T0 + i, 'buySellRatio': '1.2', 'buyVol': '1', 'sellVol': '1'} for i in range(n)]
    if path == '/fapi/v1/fundingRate':
        return [{'fundingTime': T0 + i, 'fundingRate': '0.0001'} for i in range(n)]
    if path == '/futures/data/basis':
        return [{'timestamp': T0 + i, 'basisRate': '0.0002'} for i in range(n)]
    if path == '/fapi/v1/depth':
        return {'bids': [['49900', '3'], ['40000', '100']], 'asks': [['50100', '1'], ['60000', '100']]}
    raise RuntimeError('khong co ' + path)


class TestChiSoBinance(unittest.TestCase):
    def setUp(self):
        CSB._HTTP = http_gia
        CSB._CACHE.clear()

    def tearDown(self):
        CSB._HTTP = None
        CSB._CACHE.clear()

    def test_chi_tiet_tinh_dung(self):
        d = CSB.chi_tiet('btc', '1h')
        c = d['chi_so']
        self.assertEqual(c['sym'], 'BTCUSDT')
        self.assertEqual(c['funding'], 0.06)                        # 0.0006 -> 0.06%/8h
        self.assertEqual(c['funding_nam'], 65.7)                    # x3 x365
        self.assertAlmostEqual(c['oi_24h'], round((1.001 ** 24 - 1) * 100, 2))
        self.assertEqual((c['ls_top_vt'], c['ls_toan'], c['taker'], c['long_pt_toan']), (1.4, 0.9, 1.2, 47.4))
        self.assertEqual(c['basis_pt'], 0.02)
        # so lenh: chi tinh trong +-1% -> mua 49900*3, ban 50100*1
        self.assertAlmostEqual(c['so_lenh'], round((149700 - 50100) / (149700 + 50100) * 100, 1))
        self.assertEqual(len(d['chuoi']['oi_usd']), 48)
        self.assertEqual(d['loi'], {})
        ten = [x['tieu_de'] for x in d['nhan_dinh']]
        self.assertTrue(any('Funding cao' in t for t in ten))
        self.assertTrue(any('Giá tăng + OI tăng' in t for t in ten))
        self.assertTrue(any('Top trader nghiêng Long' in t for t in ten))
        self.assertTrue(any('Mua chủ động' in t for t in ten))

    def test_nhan_dinh_bon_truong_hop_gia_oi(self):
        def ma(dg, doi):
            return [x['tieu_de'] for x in CSB.nhan_dinh({'gia_24h': dg, 'oi_24h': doi})][0]
        self.assertIn('Giá tăng + OI tăng', ma(2, 5))
        self.assertIn('Giá tăng + OI giảm', ma(2, -5))
        self.assertIn('Giá giảm + OI tăng', ma(-2, 5))
        self.assertIn('Giá giảm + OI giảm', ma(-2, -5))
        self.assertIn('đứng yên', ma(2, 0.3))

    def test_nhan_dinh_funding_va_taker(self):
        self.assertEqual(CSB.nhan_dinh({'funding': -0.05})[0]['muc'], 'ok')
        self.assertEqual(CSB.nhan_dinh({'funding': 0.0})[0]['muc'], 'in')
        self.assertEqual(CSB.nhan_dinh({'taker': 0.8})[0]['muc'], 'er')
        self.assertEqual(CSB.nhan_dinh({}), [])

    def test_mot_nguon_loi_khong_hong_ca_trang(self):
        def http_loi(path, p):
            if path == '/futures/data/basis':
                raise RuntimeError('basis loi')
            return http_gia(path, p)
        CSB._HTTP = http_loi
        d = CSB.chi_tiet('ETH', '4h')
        self.assertIn('basis', d['loi'])
        self.assertIsNone(d['chi_so']['basis_pt'])
        self.assertEqual(d['chi_so']['khung'], '4h')

    def test_quet_nhieu_coin(self):
        d = CSB.quet(['BTC', 'ETH'])
        self.assertEqual([r['sym'] for r in d['ds']], ['BTCUSDT', 'ETHUSDT'])
        self.assertEqual(d['ds'][0]['funding'], 0.06)
        self.assertTrue(d['ds'][0]['nhan'])

    def test_ma_coin_sai(self):
        with self.assertRaises(ValueError):
            CSB.chi_tiet('BTC&x=1')

    def test_menu(self):
        import khung as K
        K.chuan_bi()
        self.assertIn('id="p-chi-so-binance"', K.HTML)
        self.assertIn(('Dòng tiền', 'tt', ['manh-hon-btc', 'manh-11-khung', 'top-100', 'chi-so-binance'], 'Thị trường'), K.TRANG_GOP)


if __name__ == '__main__':
    unittest.main()
