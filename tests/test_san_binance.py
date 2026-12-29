# -*- coding: utf-8 -*-
"""Kiem thu ket noi Binance Futures (giao_dien/san_binance.py) bang API GIA LAP - khong goi mang, khong dat lenh that."""
import json, os, shutil, sys, tempfile, unittest
from urllib.parse import urlparse, parse_qs

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))

import san_binance as SB  # noqa: E402

INFO = {'symbols': [{'symbol': 'BTCUSDT', 'status': 'TRADING', 'filters': [
    {'filterType': 'PRICE_FILTER', 'tickSize': '0.10'},
    {'filterType': 'LOT_SIZE', 'stepSize': '0.001', 'minQty': '0.001'},
    {'filterType': 'MARKET_LOT_SIZE', 'stepSize': '0.001', 'minQty': '0.001', 'maxQty': '120'},
    {'filterType': 'MIN_NOTIONAL', 'notional': '100'}]}]}


class HttpGia:
    def __init__(self, hedge=False, vi_the=None, loi_lenh=None, loi_dk=None, dk_cho=None):
        self.goi, self.hedge, self.loi_lenh, self.loi_dk = [], hedge, loi_lenh, loi_dk
        self.vt = vi_the or []
        self.dk_cho = dk_cho or []

    def __call__(self, method, url, headers):
        u = urlparse(url)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        self.goi.append((method, u.path, q, headers))
        p = u.path
        if p == '/fapi/v1/exchangeInfo':
            return 200, INFO
        if p == '/fapi/v1/ticker/price':
            return 200, {'symbol': q['symbol'], 'price': '50000.0'}
        if p == '/fapi/v1/positionSide/dual':
            return 200, {'dualSidePosition': self.hedge}
        if p == '/fapi/v2/positionRisk':
            return 200, self.vt
        if p == '/fapi/v1/leverage':
            return 200, {'leverage': int(q['leverage'])}
        if p == '/fapi/v1/order' and method == 'POST':
            if self.loi_lenh:
                return 400, {'code': self.loi_lenh, 'msg': 'Margin is insufficient.'}
            return 200, {'orderId': 1, 'clientOrderId': q['newClientOrderId'], 'status': 'FILLED', 'executedQty': q['quantity'],
                         'avgPrice': '50001.0', 'side': q['side'], 'type': q['type'], 'symbol': q['symbol']}
        if p == '/fapi/v1/algoOrder' and method == 'POST':
            if self.loi_dk:
                return 400, {'code': self.loi_dk, 'msg': 'Order would immediately trigger.'}
            return 200, {'algoId': 77, 'clientAlgoId': q['clientAlgoId'], 'algoStatus': 'NEW', 'orderType': q['type']}
        if p == '/fapi/v1/openAlgoOrders':
            return 200, self.dk_cho
        if p == '/fapi/v1/algoOrder' and method == 'DELETE':
            return 200, {'algoId': int(q['algoId']), 'code': '200', 'msg': 'success'}
        return 404, {'code': -1, 'msg': 'khong co'}


def cfg(**k):
    c = {'key': 'AAAAkey1234', 'secret': 'bimat', 'testnet': True, 'cho_dat_lenh': True, 'cho_tu_xa': False,
         'gioi_han_usd': 200.0, 'don_bay_toi_da': 5}
    c.update(k)
    return c


class TestSanBinance(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        SB._CHO.clear()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_chu_ky_dung_vi_du_tai_lieu_binance(self):
        sec = 'NhqPtmdSJYdKjVHjA7PZj4Mge3R5YNiP1e3UZjInClVN65XAbvqqM6A7H5fATj0j'
        q = 'symbol=LTCBTC&side=BUY&type=LIMIT&timeInForce=GTC&quantity=1&price=0.1&recvWindow=5000&timestamp=1499827319559'
        self.assertEqual(SB.ky(sec, q), 'c8db56825ae71d6d79447849e617115f4a920fa2acdcab2b053c4b2838bd6b71')

    def test_lam_tron_xuong(self):
        self.assertEqual(SB.lam_tron_xuong(0.0019999, '0.001'), '0.001')
        self.assertEqual(SB.lam_tron_xuong(0.0039, '0.00100000'), '0.003')
        self.assertEqual(SB.lam_tron_xuong(50012.37, '0.10'), '50012.3')
        self.assertEqual(SB.lam_tron_xuong(27, '10'), '20')
        self.assertEqual(SB.lam_tron_xuong(5, '1.00000000'), '5')

    def test_mac_dinh_an_toan(self):
        with open(os.path.join(self.tmp, '.env'), 'w', encoding='utf-8') as f:
            f.write('BINANCE_API_KEY=k\nBINANCE_API_SECRET=s\n')
        c = SB.doc_cau_hinh(self.tmp, env={})
        self.assertTrue(c['testnet'])
        self.assertFalse(c['cho_dat_lenh'])
        self.assertFalse(c['cho_tu_xa'])
        self.assertEqual(SB.URL_THU, SB.SanBinance('k', 's', True).url)

    def test_ky_va_gui_key_trong_header(self):
        h = HttpGia()
        san = SB.SanBinance('KEY', 'SEC', True, http=h, dong_ho=lambda: 1000.0)
        san.vi_the()
        m, p, q, hd = h.goi[-1]
        self.assertEqual(hd['X-MBX-APIKEY'], 'KEY')
        self.assertEqual(q['timestamp'], '1000000')
        self.assertIn('signature', q)
        self.assertNotIn('SEC', json.dumps(h.goi))

    def test_tat_dat_lenh_thi_tu_choi(self):
        san = SB.SanBinance('k', 's', True, http=HttpGia())
        with self.assertRaises(SB.LoiBinance):
            SB.xem_truoc_mo({'sym': 'BTC', 'chieu': 'LONG', 'usd': 150, 'don_bay': 2}, cfg(cho_dat_lenh=False), san)
        with self.assertRaises(SB.LoiBinance):     # tu xa khi chua cho phep
            SB.xem_truoc_mo({'sym': 'BTC', 'chieu': 'LONG', 'usd': 150, 'don_bay': 2}, cfg(), san, tu_may_nay=False)

    def test_gioi_han_usd_don_bay_va_toi_thieu(self):
        san = SB.SanBinance('k', 's', True, http=HttpGia())
        for d in ({'usd': 250, 'don_bay': 2}, {'usd': 150, 'don_bay': 9}, {'usd': 60, 'don_bay': 2}, {'usd': 150, 'don_bay': 2, 'loai': 'LIMIT', 'gia': 70000}):
            with self.assertRaises(SB.LoiBinance, msg=d):
                SB.xem_truoc_mo(dict(sym='BTC', chieu='LONG', **d), cfg(), san)
        self.assertEqual(sum(1 for g in san.http.goi if g[1] == '/fapi/v1/order'), 0)

    def test_xem_truoc_roi_xac_nhan_mot_lan(self):
        h = HttpGia()
        san = SB.SanBinance('k', 's', True, http=h)
        r = SB.xem_truoc_mo({'sym': 'btc', 'chieu': 'SHORT', 'usd': 150, 'don_bay': 3}, cfg(), san, bay_gio=100)
        t = r['tom_tat']
        self.assertEqual((t['sym'], t['so_luong'], t['gia_tri_usd'], t['ky_quy_usd']), ('BTCUSDT', '0.003', 150.0, 50.0))
        self.assertEqual(sum(1 for g in h.goi if g[1] == '/fapi/v1/order'), 0)     # xem truoc chua dat lenh
        kq = SB.xac_nhan(r['ma_xac_nhan'], cfg(), san, bay_gio=110, goc=self.tmp)
        self.assertEqual(kq['lenh']['status'], 'FILLED')
        dat = [g for g in h.goi if g[1] == '/fapi/v1/order']
        self.assertEqual(len(dat), 1)
        self.assertEqual((dat[0][2]['side'], dat[0][2]['type'], dat[0][2]['quantity']), ('SELL', 'MARKET', '0.003'))
        self.assertNotIn('positionSide', dat[0][2])
        self.assertEqual([g[2]['leverage'] for g in h.goi if g[1] == '/fapi/v1/leverage'], ['3'])
        with self.assertRaises(SB.LoiBinance):          # dung lai ma -> tu choi
            SB.xac_nhan(r['ma_xac_nhan'], cfg(), san, bay_gio=111, goc=self.tmp)
        nk = SB.doc_nhat_ky(self.tmp)
        self.assertEqual(len(nk), 1)
        self.assertNotIn('bimat', json.dumps(nk))
        self.assertNotIn('signature', json.dumps(nk))

    def test_ma_het_han(self):
        san = SB.SanBinance('k', 's', True, http=HttpGia())
        r = SB.xem_truoc_mo({'sym': 'BTC', 'chieu': 'LONG', 'usd': 150, 'don_bay': 1}, cfg(), san, bay_gio=100)
        with self.assertRaises(SB.LoiBinance):
            SB.xac_nhan(r['ma_xac_nhan'], cfg(), san, bay_gio=100 + SB.HAN_XAC_NHAN + 1, goc=self.tmp)
        self.assertEqual(sum(1 for g in san.http.goi if g[1] == '/fapi/v1/order'), 0)

    def test_doi_san_that_thu_giua_chung(self):
        san = SB.SanBinance('k', 's', True, http=HttpGia())
        r = SB.xem_truoc_mo({'sym': 'BTC', 'chieu': 'LONG', 'usd': 150, 'don_bay': 1}, cfg(), san)
        with self.assertRaises(SB.LoiBinance):
            SB.xac_nhan(r['ma_xac_nhan'], cfg(testnet=False), san, goc=self.tmp)

    def test_hedge_mode_va_limit(self):
        h = HttpGia(hedge=True)
        san = SB.SanBinance('k', 's', True, http=h)
        r = SB.xem_truoc_mo({'sym': 'BTC', 'chieu': 'LONG', 'usd': 150, 'don_bay': 2, 'loai': 'LIMIT', 'gia': 49000.07}, cfg(), san)
        SB.xac_nhan(r['ma_xac_nhan'], cfg(), san, goc=self.tmp)
        p = [g for g in h.goi if g[1] == '/fapi/v1/order'][0][2]
        self.assertEqual((p['positionSide'], p['price'], p['timeInForce'], p['quantity']), ('LONG', '49000.0', 'GTC', '0.003'))

    def test_dong_vi_the(self):
        vt = [{'symbol': 'BTCUSDT', 'positionSide': 'BOTH', 'positionAmt': '-0.004', 'entryPrice': '51000', 'markPrice': '50000', 'unRealizedProfit': '4'}]
        h = HttpGia(vi_the=vt)
        san = SB.SanBinance('k', 's', True, http=h)
        r = SB.xem_truoc_dong({'sym': 'BTCUSDT', 'position_side': 'BOTH'}, cfg(), san)
        SB.xac_nhan(r['ma_xac_nhan'], cfg(), san, goc=self.tmp)
        p = [g for g in h.goi if g[1] == '/fapi/v1/order'][0][2]
        self.assertEqual((p['side'], p['quantity'], p['reduceOnly']), ('BUY', '0.004', 'true'))
        self.assertEqual([g for g in h.goi if g[1] == '/fapi/v1/leverage'], [])

    def test_loi_binance_duoc_dich_va_ghi_nhat_ky(self):
        san = SB.SanBinance('k', 's', True, http=HttpGia(loi_lenh=-2019))
        r = SB.xem_truoc_mo({'sym': 'BTC', 'chieu': 'LONG', 'usd': 150, 'don_bay': 1}, cfg(), san)
        with self.assertRaises(SB.LoiBinance) as cm:
            SB.xac_nhan(r['ma_xac_nhan'], cfg(), san, goc=self.tmp)
        self.assertIn('Không đủ ký quỹ', str(cm.exception))
        self.assertIn('loi', SB.doc_nhat_ky(self.tmp)[0])


class TestCatLoChotLoi(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        SB._CHO.clear()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _dk(self, h):
        return [g for g in h.goi if g[1] == '/fapi/v1/algoOrder' and g[0] == 'POST']

    def test_long_kem_sl_tp_dung_api_algo(self):
        h = HttpGia()
        san = SB.SanBinance('k', 's', True, http=h)
        r = SB.xem_truoc_mo({'sym': 'BTC', 'chieu': 'LONG', 'usd': 150, 'don_bay': 2, 'sl': 49000.06, 'tp': 52000}, cfg(), san)
        t = r['tom_tat']
        self.assertEqual((t['sl'], t['tp'], t['lo_khi_sl'], t['lai_khi_tp']), (49000.0, 52000.0, 3.0, 6.0))
        self.assertEqual(self._dk(h), [])                       # xem truoc chua dat gi
        kq = SB.xac_nhan(r['ma_xac_nhan'], cfg(), san, goc=self.tmp)
        self.assertEqual(len(kq['dk']), 2)
        self.assertEqual(kq['canh_bao'], [])
        sl, tp = [g[2] for g in self._dk(h)]
        self.assertEqual((sl['algoType'], sl['type'], sl['side'], sl['triggerPrice'], sl['quantity'], sl['reduceOnly'], sl['workingType']),
                         ('CONDITIONAL', 'STOP_MARKET', 'SELL', '49000.0', '0.003', 'true', 'MARK_PRICE'))
        self.assertEqual((tp['type'], tp['side'], tp['triggerPrice']), ('TAKE_PROFIT_MARKET', 'SELL', '52000.0'))
        self.assertNotIn('closePosition', sl)
        self.assertNotIn('stopPrice', sl)
        # lenh chinh dat truoc, SL/TP sau
        thu_tu = [g[1] for g in h.goi if g[0] == 'POST']
        self.assertLess(thu_tu.index('/fapi/v1/order'), thu_tu.index('/fapi/v1/algoOrder'))

    def test_short_hedge_mode(self):
        h = HttpGia(hedge=True)
        san = SB.SanBinance('k', 's', True, http=h)
        r = SB.xem_truoc_mo({'sym': 'BTC', 'chieu': 'SHORT', 'usd': 150, 'don_bay': 2, 'sl': 51000}, cfg(), san)
        SB.xac_nhan(r['ma_xac_nhan'], cfg(), san, goc=self.tmp)
        sl = self._dk(h)[0][2]
        self.assertEqual((sl['side'], sl['positionSide'], sl['type']), ('BUY', 'SHORT', 'STOP_MARKET'))
        self.assertNotIn('reduceOnly', sl)

    def test_sai_phia_gia_bi_chan(self):
        san = SB.SanBinance('k', 's', True, http=HttpGia())
        for d in ({'chieu': 'LONG', 'sl': 51000}, {'chieu': 'LONG', 'tp': 49000}, {'chieu': 'SHORT', 'sl': 49000},
                  {'chieu': 'SHORT', 'tp': 51000}, {'chieu': 'LONG', 'sl': 10000}):
            with self.assertRaises(SB.LoiBinance, msg=d):
                SB.xem_truoc_mo(dict(sym='BTC', usd=150, don_bay=2, **d), cfg(), san)
        with self.assertRaises(SB.LoiBinance):                 # lenh gioi han khong kem SL/TP
            SB.xem_truoc_mo({'sym': 'BTC', 'chieu': 'LONG', 'usd': 150, 'don_bay': 2, 'loai': 'LIMIT', 'gia': 49500, 'sl': 48000}, cfg(), san)

    def test_sl_loi_thi_canh_bao_va_ghi_nhat_ky(self):
        h = HttpGia(loi_dk=-2021)
        san = SB.SanBinance('k', 's', True, http=h)
        r = SB.xem_truoc_mo({'sym': 'BTC', 'chieu': 'LONG', 'usd': 150, 'don_bay': 2, 'sl': 49000}, cfg(), san)
        kq = SB.xac_nhan(r['ma_xac_nhan'], cfg(), san, goc=self.tmp)
        self.assertEqual(kq['lenh']['status'], 'FILLED')       # lenh chinh van khop
        self.assertTrue(any('THIẾU cắt lỗ'.lower() in c.lower() or 'thiếu' in c for c in kq['canh_bao']))
        self.assertIn('canh_bao', SB.doc_nhat_ky(self.tmp)[0])

    def test_sltp_cho_vi_the_dang_mo(self):
        vt = [{'symbol': 'BTCUSDT', 'positionSide': 'BOTH', 'positionAmt': '0.004', 'entryPrice': '49000', 'markPrice': '50000'}]
        h = HttpGia(vi_the=vt)
        san = SB.SanBinance('k', 's', True, http=h)
        r = SB.xem_truoc_sltp({'sym': 'BTCUSDT', 'position_side': 'BOTH', 'sl': 48500, 'tp': 53000}, cfg(), san)
        self.assertEqual((r['tom_tat']['lo_khi_sl'], r['tom_tat']['lai_khi_tp']), (-2.0, 16.0))
        kq = SB.xac_nhan(r['ma_xac_nhan'], cfg(), san, goc=self.tmp)
        self.assertEqual(len(kq['dk']), 2)
        self.assertEqual([g for g in h.goi if g[1] in ('/fapi/v1/order', '/fapi/v1/leverage')], [])
        self.assertEqual(self._dk(h)[0][2]['quantity'], '0.004')
        with self.assertRaises(SB.LoiBinance):
            SB.xem_truoc_sltp({'sym': 'BTCUSDT', 'position_side': 'BOTH'}, cfg(), san)

    def test_dong_vi_the_huy_sltp_treo(self):
        vt = [{'symbol': 'BTCUSDT', 'positionSide': 'BOTH', 'positionAmt': '0.004', 'entryPrice': '49000', 'markPrice': '50000'}]
        h = HttpGia(vi_the=vt, dk_cho=[{'algoId': 5, 'symbol': 'BTCUSDT', 'positionSide': 'BOTH'}, {'algoId': 6, 'symbol': 'BTCUSDT', 'positionSide': 'BOTH'}])
        san = SB.SanBinance('k', 's', True, http=h)
        r = SB.xem_truoc_dong({'sym': 'BTCUSDT', 'position_side': 'BOTH'}, cfg(), san)
        SB.xac_nhan(r['ma_xac_nhan'], cfg(), san, goc=self.tmp)
        huy = [g[2]['algoId'] for g in h.goi if g[1] == '/fapi/v1/algoOrder' and g[0] == 'DELETE']
        self.assertEqual(huy, ['5', '6'])


class TestTrangVaKhung(unittest.TestCase):
    def test_trang_chi_admin_va_menu(self):
        import khung as K
        import trang_san_binance as T
        K.chuan_bi()
        self.assertTrue(T.TRANG['chi_admin'])
        self.assertIn('id="p-san-binance"', K.HTML)
        self.assertEqual(K.nhom_cua('san-binance')[2], 'Giao dịch')
        self.assertNotIn('BINANCE_API_SECRET=' + 'x', K.HTML)

    def test_chua_co_key_khong_goi_mang(self):
        import trang_san_binance as T
        cu = T._cfg
        T._cfg = lambda: cfg(key='', secret='')
        try:
            kq = T.api_trang_thai({'_tu_may_nay': True})
        finally:
            T._cfg = cu
        self.assertFalse(kq['co_key'])
        self.assertNotIn('tai_khoan', kq)


if __name__ == '__main__':
    unittest.main()
