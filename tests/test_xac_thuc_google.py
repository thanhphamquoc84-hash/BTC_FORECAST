# -*- coding: utf-8 -*-
"""Kiem thu Web App Public: dang nhap Google, quy trinh Admin duyet, chong bypass proxy va PWA."""
import http.client
import json
import os
import sys
import tempfile
import threading
import unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))

import khung as K  # noqa: E402
import xac_thuc_google as XG  # noqa: E402
import trang_nguoi_dung as TND  # noqa: E402


class _TestPublicGoogle(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.tep_nd = os.path.join(self.tmp.name, 'nguoi_dung.json')
        self.cfg = {'client_id': 'test-client-id.apps.googleusercontent.com', 'admin_emails': ['admin@gmail.com'], 'public_hosts': []}

        self._old_tep = XG.TEP_NGUOI_DUNG
        self._old_cfg = K.H.google_cfg
        self._old_htep = K.H.google_tep
        self._old_ver = K.H.google_verifier
        self._old_pub = K.H.che_do_public
        self._old_mnb = K.H.mang_noi_bo
        self._old_dom = K.H.ds_domain
        self._old_trangs = list(K.TRANGS)
        self._old_html = K.HTML

        XG.TEP_NGUOI_DUNG = self.tep_nd
        XG._PHIEN.clear()

        def fake_verify(token, cid):
            if cid != self.cfg['client_id']:
                raise ValueError('Sai client_id')
            if token == 'TOK_ADMIN':
                return {'email': 'admin@gmail.com', 'ten': 'Admin Thanh', 'anh': ''}
            if token == 'TOK_KHACH':
                return {'email': 'khach@gmail.com', 'ten': 'Khach Moi', 'anh': ''}
            raise ValueError('Token khong hop le')

        K.H.che_do_public = True
        K.H.mang_noi_bo = False
        K.H.ds_domain = []
        K.H.google_cfg = self.cfg
        K.H.google_tep = self.tep_nd
        K.H.google_verifier = staticmethod(fake_verify)

        # Trang gia de test API GET/POST nhanh
        self.trang_thu = dict(
            ma='thu-pub', ten='Thu', thu_tu=1, html='<section class="page" id="p-thu-pub"></section>', js='',
            get={'xem': lambda q: {'ok': True, 'du_lieu': 123}},
            post={'ghi': lambda d: {'ok': True, 'da_ghi': True}},
        )
        K.TRANGS = [self.trang_thu, TND.TRANG]
        K.HTML = '<!doctype html><html><body>OK_APP</body></html>'

        self.srv = K.May(('127.0.0.1', 0), K.H)
        self.port = self.srv.server_address[1]
        self.th = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.th.start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        XG.TEP_NGUOI_DUNG = self._old_tep
        XG._PHIEN.clear()
        K.H.google_cfg = self._old_cfg
        K.H.google_tep = self._old_htep
        K.H.google_verifier = self._old_ver
        K.H.che_do_public = self._old_pub
        K.H.mang_noi_bo = self._old_mnb
        K.H.ds_domain = self._old_dom
        K.TRANGS = self._old_trangs
        K.HTML = self._old_html
        self.tmp.cleanup()

    def _req(self, method, path, headers=None, body=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=5)
        h = dict(headers or {})
        if body is not None and not isinstance(body, (bytes, bytearray)):
            body = json.dumps(body).encode('utf-8')
            h.setdefault('Content-Type', 'application/json')
        conn.request(method, path, body=body, headers=h)
        r = conn.getresponse()
        data = r.read()
        hdrs = dict(r.getheaders())
        conn.close()
        return r.status, hdrs, data

    def _hdr_proxy(self, cookie='', extra=None):
        h = {
            'Host': 'btc.trycloudflare.com',
            'CF-Connecting-IP': '203.0.113.10',
            'X-Forwarded-Proto': 'https',
            'X-Lavita': '1',
        }
        if cookie:
            h['Cookie'] = cookie
        if extra:
            h.update(extra)
        return h

    def test_chong_bypass_proxy_va_pwa(self):
        # Truy cap qua proxy chua dang nhap -> phai chuyen ve /dang-nhap (khong duoc coi la local!)
        st, hdrs, _ = self._req('GET', '/', self._hdr_proxy())
        self.assertEqual(st, 303)
        self.assertEqual(hdrs.get('Location'), '/dang-nhap')

        st, _, _ = self._req('GET', '/api/mr/thu-pub?lenh=xem', self._hdr_proxy())
        self.assertEqual(st, 401)

        # PWA manifest & icon mo cong khai duoc de mobile cai ra man hinh chinh
        st, _, data = self._req('GET', '/manifest.json', self._hdr_proxy())
        self.assertEqual(st, 200)
        mf = json.loads(data.decode('utf-8'))
        self.assertEqual(mf['display'], 'standalone')

        st, _, data = self._req('GET', '/icon.svg', self._hdr_proxy())
        self.assertEqual(st, 200)
        self.assertIn(b'<svg', data)

    def test_luong_user_moi_cho_duyet_admin_duyet_va_thu_hoi(self):
        # 1. Khach moi dang nhap Google -> cho_duyet (403)
        st, _, data = self._req('POST', '/dang-nhap-google', self._hdr_proxy(), {'credential': 'TOK_KHACH'})
        self.assertEqual(st, 403)
        j = json.loads(data.decode('utf-8'))
        self.assertEqual(j['trang_thai'], 'cho_duyet')
        self.assertIn('khach@gmail.com', j['thong_bao'])

        # 2. Admin dang nhap Google -> tu dong duoc duyet (200) + co cookie Secure
        st, hdrs, data = self._req('POST', '/dang-nhap-google', self._hdr_proxy(), {'credential': 'TOK_ADMIN'})
        self.assertEqual(st, 200)
        sc = hdrs.get('Set-Cookie', '')
        self.assertIn(XG.COOKIE + '=', sc)
        self.assertIn('Secure', sc)
        ck_admin = sc.split(';', 1)[0]

        # Admin xem danh sach user va duyet khach ngay tu dien thoai (qua proxy)
        st, _, data = self._req('GET', '/api/mr/nguoi-dung?lenh=ds', self._hdr_proxy(ck_admin))
        self.assertEqual(st, 200)
        ds = json.loads(data.decode('utf-8'))['nguoi_dung']
        self.assertTrue(any(u['email'] == 'khach@gmail.com' and u['trang_thai'] == 'cho_duyet' for u in ds))

        st, _, _ = self._req('POST', '/api/mr/nguoi-dung', self._hdr_proxy(ck_admin),
                             {'lenh': 'duyet', 'email': 'khach@gmail.com', 'trang_thai': 'da_duyet'})
        self.assertEqual(st, 200)

        # 3. Khach dang nhap lai -> duoc vao (200)
        st, hdrs, _ = self._req('POST', '/dang-nhap-google', self._hdr_proxy(), {'credential': 'TOK_KHACH'})
        self.assertEqual(st, 200)
        ck_khach = hdrs['Set-Cookie'].split(';', 1)[0]

        # Khach xem duoc trang chinh & GET du lieu
        st, _, data = self._req('GET', '/', self._hdr_proxy(ck_khach))
        self.assertEqual(st, 200)
        self.assertIn(b'OK_APP', data)

        st, _, data = self._req('GET', '/api/mr/thu-pub?lenh=xem', self._hdr_proxy(ck_khach))
        self.assertEqual(st, 200)
        self.assertEqual(json.loads(data.decode('utf-8'))['du_lieu'], 123)

        # Khach bi chan POST he thong (chi doc) va bi chan trang quan tri nguoi-dung
        st, _, _ = self._req('POST', '/api/mr/thu-pub', self._hdr_proxy(ck_khach), {'lenh': 'ghi'})
        self.assertEqual(st, 403)

        st, _, _ = self._req('GET', '/api/mr/nguoi-dung?lenh=ds', self._hdr_proxy(ck_khach))
        self.assertEqual(st, 403)

        # 4. Admin thu hoi quyen -> Khach bi da ra ngay lap tuc (401)
        st, _, _ = self._req('POST', '/api/mr/nguoi-dung', self._hdr_proxy(ck_admin),
                             {'lenh': 'duyet', 'email': 'khach@gmail.com', 'trang_thai': 'tu_choi'})
        self.assertEqual(st, 200)

        st, _, _ = self._req('GET', '/api/mr/thu-pub?lenh=xem', self._hdr_proxy(ck_khach))
        self.assertEqual(st, 401)


if __name__ == '__main__':
    unittest.main()
