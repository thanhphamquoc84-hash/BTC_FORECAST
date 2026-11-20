# -*- coding: utf-8 -*-
"""Kiem thu khung giao dien rieng (giao_dien/khung.py): trang HTML, API get/post, chan Host la / thieu header."""
import http.client, json, os, sys, threading, unittest
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'giao_dien'))
import khung as K   # noqa: E402


class TestKhung(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        K.HTML = K.trang_html()
        cls.may = ThreadingHTTPServer(('127.0.0.1', 0), K.H)
        cls.cong = cls.may.server_address[1]
        threading.Thread(target=cls.may.serve_forever, daemon=True).start()
        K.T.TRANG['get']['_thu'] = lambda q: {'ok': q.get('x')}
        K.T.TRANG['post']['_thu'] = lambda d: {'thong_bao': 'nhan ' + d.get('x', '')}

    @classmethod
    def tearDownClass(cls):
        cls.may.shutdown(); cls.may.server_close()
        K.T.TRANG['get'].pop('_thu', None); K.T.TRANG['post'].pop('_thu', None)

    def goi(self, method, path, body=None, host='127.0.0.1', hdr=True):
        c = http.client.HTTPConnection('127.0.0.1', self.cong, timeout=10)
        h = {'Host': host}
        if hdr:
            h['X-Lavita'] = '1'
        if body is not None:
            h['Content-Type'] = 'application/json'
            body = json.dumps(body)
        c.request(method, path, body, h)
        r = c.getresponse(); d = r.read().decode('utf-8'); c.close()
        return r.status, d

    def test_trang(self):
        st, d = self.goi('GET', '/', hdr=False)
        self.assertEqual(st, 200)
        for s in ('id="p-coin"', 'class="page on"', 'function api(', 'function hoi(', "let trang='coin'", 'cnTai()', '--card:'):
            self.assertIn(s, d)

    def test_api(self):
        st, d = self.goi('GET', '/api/mr/coin?lenh=_thu&x=5')
        self.assertEqual((st, json.loads(d)), (200, {'ok': '5'}))
        st, d = self.goi('POST', '/api/mr/coin', {'lenh': '_thu', 'x': 'a'})
        self.assertEqual((st, json.loads(d)['thong_bao']), (200, 'nhan a'))
        self.assertEqual(self.goi('GET', '/api/mr/coin?lenh=khong_co')[0], 404)
        self.assertEqual(self.goi('GET', '/api/mr/khac?lenh=_thu')[0], 404)

    def test_chan(self):
        self.assertEqual(self.goi('GET', '/', host='evil.com')[0], 403)
        self.assertEqual(self.goi('GET', '/api/mr/coin?lenh=_thu', host='evil.com')[0], 403)
        self.assertEqual(self.goi('GET', '/api/mr/coin?lenh=_thu', hdr=False)[0], 404)
        self.assertEqual(self.goi('POST', '/api/mr/coin', {'lenh': '_thu'}, hdr=False)[0], 404)

    def test_du_lenh_cua_trang(self):
        for k in ('tom_tat', 'du_bao', 'btc_hoi', 'nen', 'suc_khoe'):
            self.assertIn(k, K.T.TRANG['get'])
        for k in ('cai_dat', 'chay', 'lich_bat', 'lich_tat', 'tg_luu', 'canh_bao_luu'):
            self.assertIn(k, K.T.TRANG['post'])


if __name__ == '__main__':
    unittest.main()
