# -*- coding: utf-8 -*-
"""Kiem thu khung giao dien nhieu trang (giao_dien/khung.py, P4): menu, nap module, trang con, cho cam P1/P3,
module loi khong lam hong app, API get/post theo ma trang, gui file, chan Host la / thieu header, mang noi bo (tat mac dinh)."""
import http.client, json, os, shutil, sys, tempfile, threading, unittest
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'giao_dien'))
import khung as K   # noqa: E402
import mang_noi_bo as MNB   # noqa: E402


def goi(cong, method, path, body=None, host='127.0.0.1', hdr=True, them=None, raw=None):
    c = http.client.HTTPConnection('127.0.0.1', cong, timeout=10)
    h = {'Host': host}
    if hdr:
        h['X-Lavita'] = '1'
    if body is not None:
        h['Content-Type'] = 'application/json'
        raw = json.dumps(body)
    h.update(them or {})
    c.request(method, path, raw, h)
    r = c.getresponse(); d = r.read(); c.close()
    return r.status, d, r


class TestKhung(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        K.chuan_bi()
        cls.may = ThreadingHTTPServer(('127.0.0.1', 0), K.H)
        cls.cong = cls.may.server_address[1]
        threading.Thread(target=cls.may.serve_forever, daemon=True).start()
        K.T.TRANG['get']['_thu'] = lambda q: {'ok': q.get('x')}
        K.T.TRANG['post']['_thu'] = lambda d: {'thong_bao': 'nhan ' + d.get('x', '')}
        cls.coin = K._tim('coin')
        cls.coin['get']['_tep'] = lambda q: {'_tep': (b'%PDF-1.4 x', 'application/pdf', 'a.pdf')}

    @classmethod
    def tearDownClass(cls):
        cls.may.shutdown(); cls.may.server_close()
        for k in ('_thu', '_tep'):
            K.T.TRANG['get'].pop(k, None); K.T.TRANG['post'].pop(k, None)

    def g(self, *a, **k):
        st, d, r = goi(self.cong, *a, **k)
        return st, d.decode('utf-8', 'replace')

    def test_trang(self):
        st, d = self.g('GET', '/', hdr=False)
        self.assertEqual(st, 200)
        for s in ('id="nav"', 'id="nutGon"', 'id="nutMenu"', 'id="nutNen"', 'function api(', 'function hoi(', 'function di(', "let trang=''",
                  'cnTai()', '--card:', 'prefers-color-scheme:dark', '[data-theme=toi]', 'max-width:760px', 'name="viewport"'):
            self.assertIn(s, d)
        # moi muc menu theo ke hoach, dung thu tu; moi muc co <section id="p-...">
        menu = [m[1] for m in K.muc_menu()]
        self.assertEqual(menu, ['nhanh',
                                'coin', 'chi-tiet', 'manh-hon-btc', 'manh-11-khung', 'top-100', 'chi-so-binance', 'boi-canh', 'tinh-huong',
                                'nhan-dinh', 'tin-phan-tich', 'xu-huong', 'adx', 'vung-gia', 'khang-cu-ho-tro', 'nen-truc-tiep', 'mau-nen-tang', 'mau-nen-giam',
                                'quyet-dinh', 'cong-cu', 'tu-van-tn', 'chien-luoc', 'ro-long-short', 'canh-bao-tm', 'canh-bao', 'san-binance',
                                'bao-cao-dinh-ky', 'bao-cao-btc', 'tai-pdf', 'bao-cao-tuan', 'suc-khoe', 'chi-so', 'nghien-cuu', 'y-nghia', 'tu-dien', 'hoi-dap',
                                'cai-dat', 'van-hanh', 'nguoi-dung'])
        # menu ben chi co 16 trang; trang nhieu the -> co dai the con; ma tab dien thoai deu ton tai
        nav = d[d.index('<nav id="nav">'):d.index('</nav>')]
        self.assertEqual([x[0] for x in K.TRANG_GOP], ['Trang chủ', 'Bảng giá', 'Dòng tiền', 'Bối cảnh', 'Nhận định coin', 'Xu hướng', 'Mốc giá', 'Nến & AI',
                                                       'Quyết định', 'Chiến lược', 'Cảnh báo', 'Tài khoản Binance', 'Báo cáo', 'Kiểm chứng', 'Hướng dẫn', 'Hệ thống'])
        self.assertEqual(nav.count('<a data-g='), 16)
        self.assertEqual(d.count('class="the-ds"'), sum(1 for x in K.TRANG_GOP if len(x[2]) > 1))
        self.assertLessEqual({x[1] for x in K.TRANG_GOP} - {None}, {t[0] for t in K.TAB_DT})
        for ma in menu:
            self.assertIn('data-p="%s"' % ma, d)
            self.assertEqual(d.count('id="p-%s"' % ma), 1, ma)
        # id cu cua trang coin van con (JS cu dung)
        for s in ('id="cnTQ"', 'id="cnDB"', 'id="cnHoi"', 'id="cnCTThe"', 'id="cnCB"', 'id="cnSK"', 'id="cnDT"', 'id="cnTT"', 'id="cnLog"', 'id="cnYN"', 'id="cnLamMoi"'):
            self.assertEqual(d.count(s), 1, s)
        self.assertNotIn('cnGon', d)
        self.assertNotIn('trang!=CNM', d)
        # moi module 1 <script> rieng
        self.assertGreaterEqual(d.count('<script>/* '), 2)

    def test_cho_cam_chua_cai(self):
        st, d = self.g('GET', '/', hdr=False)
        if not os.path.isfile(os.path.join(K.THU_MUC, 'xu_huong.py')):
            self.assertIn('Trang Xu hướng chưa được cài', d)
        if not os.path.isfile(os.path.join(K.THU_MUC, 'van_hanh.py')):
            self.assertIn('Trang Vận hành chưa được cài', d)

    def test_api(self):
        st, d = self.g('GET', '/api/mr/coin?lenh=_thu&x=5')
        self.assertEqual((st, json.loads(d)), (200, {'ok': '5'}))
        st, d = self.g('POST', '/api/mr/coin', {'lenh': '_thu', 'x': 'a'})
        self.assertEqual((st, json.loads(d)['thong_bao']), (200, 'nhan a'))
        self.assertEqual(self.g('GET', '/api/mr/coin?lenh=khong_co')[0], 404)
        self.assertEqual(self.g('GET', '/api/mr/khac?lenh=_thu')[0], 404)
        self.assertEqual(self.g('GET', '/api/mr/bao-cao-tuan?lenh=_thu')[0], 404)        # lenh cua trang khac
        st, d, r = goi(self.cong, 'GET', '/api/mr/coin?lenh=_tep')
        self.assertEqual((st, d, r.getheader('Content-Type')), (200, b'%PDF-1.4 x', 'application/pdf'))
        self.assertIn('a.pdf', r.getheader('Content-Disposition'))
        self.assertEqual(r.getheader('X-Frame-Options'), 'DENY')

    def test_chan(self):
        self.assertEqual(self.g('GET', '/', host='evil.com')[0], 403)
        self.assertEqual(self.g('GET', '/api/mr/coin?lenh=_thu', host='evil.com')[0], 403)
        self.assertEqual(self.g('GET', '/api/mr/coin?lenh=_thu', hdr=False)[0], 404)
        self.assertEqual(self.g('POST', '/api/mr/coin', {'lenh': '_thu'}, hdr=False)[0], 404)
        self.assertEqual(self.g('GET', '/dang-nhap')[0], 404)                       # may nay khong can dang nhap
        self.assertFalse(K.H.mang_noi_bo)                                            # tat mac dinh

    def test_du_lenh_cua_trang(self):
        for k in ('tom_tat', 'du_bao', 'btc_hoi', 'nen', 'suc_khoe'):
            self.assertIn(k, K.T.TRANG['get'])
        for k in ('cai_dat', 'chay', 'lich_bat', 'lich_tat', 'tg_luu', 'canh_bao_luu'):
            self.assertIn(k, K.T.TRANG['post'])
        self.assertIn('cnCBTai()', K.T.TRANG['khoi_dong'])


class TestNapModule(unittest.TestCase):
    """Module loi / module moi (P1, P3) - dung thu muc tam lam THU_MUC."""

    def setUp(self):
        self.td = tempfile.mkdtemp()
        self.cu = (K.THU_MUC, K.DS_MODULE, list(sys.path), K.TRANGS, K.LOI_NAP, K.T)
        for f in ('khung.css',):
            shutil.copy(os.path.join(K.THU_MUC, f), self.td)
        K.THU_MUC = self.td
        K.DS_MODULE = ['xu_huong', 'van_hanh', 'quyet_dinh']
        sys.path.insert(0, self.td)
        self.mod_cu = {m: sys.modules.pop(m) for m in ('xu_huong', 'van_hanh', 'quyet_dinh', 'trang_hong') if m in sys.modules}

    def tearDown(self):
        K.THU_MUC, K.DS_MODULE, sys.path[:], K.TRANGS, K.LOI_NAP, K.T = self.cu
        for m in ('xu_huong', 'van_hanh', 'quyet_dinh', 'trang_hong'):
            sys.modules.pop(m, None)
        sys.modules.update(self.mod_cu)
        shutil.rmtree(self.td, ignore_errors=True)

    def viet(self, ten, noi_dung):
        with open(os.path.join(self.td, ten), 'w', encoding='utf-8') as f:
            f.write(noi_dung)

    def test_cam_p1_va_module_loi(self):
        self.viet('xu_huong.py', "TRANG=dict(ma='xu-huong',ten='Xu hướng',html='<section class=\"page\" id=\"p-xu-huong\">XH</section>',"
                                 "js='function xhTai(){}',khi_mo='xhTai()',get={'bang':lambda q:{'n':1}},post={})\n")
        self.viet('van_hanh.py', "raise RuntimeError('hong')\n")
        self.viet('trang_hong.py', "TRANG=dict(ten='thieu ma')\n")
        K.chuan_bi()
        self.assertEqual([t['ma'] for t in K.TRANGS], ['xu-huong'])
        self.assertEqual({x[0] for x in K.LOI_NAP}, {'van_hanh', 'trang_hong'})
        h = K.HTML
        self.assertEqual(h.count('id="p-xu-huong"'), 1)
        self.assertIn('KHI_MO["xu-huong"]=()=>{xhTai()}', h)
        self.assertIn('Trang này lỗi khi nạp', h)                       # cho Van hanh bao loi, app van co
        self.assertIn('RuntimeError: hong', h)
        self.assertIn('id="p-trang_hong"', h)
        self.assertEqual([m[1] for m in K.muc_menu()][:3], ['xu-huong', 'quyet-dinh', 'van-hanh'])


class TestMangNoiBo(unittest.TestCase):
    """Tuy chon mang noi bo: may chu van chi nghe 127.0.0.1; gia lap IP khach mang rieng."""

    @classmethod
    def setUpClass(cls):
        cls.td = tempfile.mkdtemp()
        cls.tep_cu = MNB.TEP
        MNB.TEP = os.path.join(cls.td, 'mnb.json')
        MNB.dat_mat_khau('mat-khau-thu-123')
        K.chuan_bi()

        class HL(K.H):
            mang_noi_bo = True
            ten_may = {'127.0.0.1', 'localhost', '192.168.1.10', 'may-thanh'}
            ip_gia = '192.168.1.20'

            def _ip(self):
                return self.ip_gia
        cls.HL = HL
        cls.may = ThreadingHTTPServer(('127.0.0.1', 0), HL)
        cls.cong = cls.may.server_address[1]
        threading.Thread(target=cls.may.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.may.shutdown(); cls.may.server_close()
        MNB.TEP = cls.tep_cu
        MNB._SAI.clear(); MNB._PHIEN.clear()
        shutil.rmtree(cls.td, ignore_errors=True)

    def setUp(self):
        self.HL.ip_gia = '192.168.1.20'
        MNB._SAI.clear()

    def dang_nhap(self, mk):
        return goi(self.cong, 'POST', '/dang-nhap', host='192.168.1.10', hdr=False,
                   them={'Content-Type': 'application/x-www-form-urlencoded'}, raw='mat_khau=' + mk)

    def test_ham(self):
        self.assertTrue(MNB.la_may_nay('127.0.0.1'))
        self.assertTrue(MNB.la_mang_rieng('192.168.1.5') and MNB.la_mang_rieng('10.0.0.2'))
        self.assertFalse(MNB.la_mang_rieng('8.8.8.8') or MNB.la_mang_rieng('127.0.0.1'))
        with self.assertRaises(ValueError):
            MNB.dat_mat_khau('ngan', os.path.join(self.td, 'x.json'))
        with open(MNB.TEP, encoding='utf-8') as f:
            self.assertNotIn('mat-khau-thu-123', f.read())                       # chi luu ban bam
        self.assertTrue(all(MNB.la_mang_rieng(ip) for ip in MNB.ip_lan()))
        cu = K.MANG_TT
        try:
            K.MANG_TT = '<div class="mang-tt">Điện thoại (chỉ xem): 192.168.1.10:8767</div>'
            self.assertIn('192.168.1.10:8767', K.trang_html())
        finally:
            K.MANG_TT = cu
        self.assertNotIn('mang-tt">', K.trang_html())                               # mac dinh khong hien

    def test_can_dang_nhap_va_chi_xem(self):
        st, d, r = goi(self.cong, 'GET', '/', host='192.168.1.10', hdr=False)
        self.assertEqual((st, r.getheader('Location')), (303, '/dang-nhap'))
        self.assertEqual(goi(self.cong, 'GET', '/api/mr/coin?lenh=tom_tat', host='192.168.1.10')[0], 401)
        self.assertEqual(goi(self.cong, 'GET', '/', host='evil.com', hdr=False)[0], 403)       # chong DNS rebinding
        self.assertEqual(self.dang_nhap('sai')[0], 401)
        st, d, r = self.dang_nhap('mat-khau-thu-123')
        self.assertEqual(st, 303)
        ck = r.getheader('Set-Cookie')
        self.assertIn('HttpOnly', ck); self.assertIn('SameSite=Strict', ck)
        ck = ck.split(';')[0]
        st, d, _ = goi(self.cong, 'GET', '/', host='192.168.1.10', hdr=False, them={'Cookie': ck})
        self.assertEqual(st, 200); self.assertIn(b'id="nav"', d)
        st, d, _ = goi(self.cong, 'POST', '/api/mr/coin', {'lenh': 'chay'}, host='192.168.1.10', them={'Cookie': ck})
        self.assertEqual(st, 403)                                                # tu may khac: chi xem
        self.assertIn('chỉ được xem', json.loads(d)['loi'])

    def test_ip_ngoai_va_khoa(self):
        self.HL.ip_gia = '8.8.8.8'
        self.assertEqual(goi(self.cong, 'GET', '/', host='192.168.1.10', hdr=False)[0], 403)
        self.HL.ip_gia = '192.168.1.21'
        for _ in range(MNB.SAI_TOI_DA):
            self.dang_nhap('sai')
        st, d, _ = self.dang_nhap('mat-khau-thu-123')                            # dung mat khau nhung dang bi khoa
        self.assertEqual(st, 401); self.assertIn('Sai quá nhiều lần', d.decode('utf-8'))


class TestTuXa(unittest.TestCase):
    """Che do --tu_xa: may chu chi nghe 127.0.0.1, khach den qua cloudflared (header CF-Connecting-IP), mat khau rieng."""
    HOST = 'abc-def.trycloudflare.com'

    @classmethod
    def setUpClass(cls):
        cls.td = tempfile.mkdtemp()
        cls.tep_cu = MNB.TEP
        MNB.TEP = os.path.join(cls.td, 'mnb.json')
        MNB.dat_mat_khau('mat-khau-thu-123')
        K.chuan_bi()

        class HT(K.H):
            tu_xa = True
            ds_domain = ['*.trycloudflare.com']
        cls.may = ThreadingHTTPServer(('127.0.0.1', 0), HT)
        cls.cong = cls.may.server_address[1]
        threading.Thread(target=cls.may.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.may.shutdown(); cls.may.server_close()
        MNB.TEP = cls.tep_cu
        MNB._SAI.clear(); MNB._PHIEN.clear()
        shutil.rmtree(cls.td, ignore_errors=True)

    def setUp(self):
        MNB._SAI.clear()

    def g(self, method, path, body=None, ip='1.2.3.4', host=None, hdr=True, them=None, raw=None):
        h = {'CF-Connecting-IP': ip, 'X-Forwarded-Proto': 'https'}
        h.update(them or {})
        return goi(self.cong, method, path, body, host=host or self.HOST, hdr=hdr, them=h, raw=raw)

    def dang_nhap(self, mk, ip='1.2.3.4'):
        return self.g('POST', '/dang-nhap', ip=ip, hdr=False,
                      them={'Content-Type': 'application/x-www-form-urlencoded'}, raw='mat_khau=' + mk)

    def test_mac_dinh_tat(self):
        self.assertFalse(K.H.tu_xa)

    def test_dang_nhap_va_quyen(self):
        st, d, r = self.g('GET', '/', hdr=False)
        self.assertEqual((st, r.getheader('Location')), (303, '/dang-nhap'))
        st, d, _ = self.g('GET', '/dang-nhap', hdr=False)
        self.assertEqual(st, 200); self.assertIn('mật khẩu riêng', d.decode('utf-8'))
        self.assertEqual(self.g('GET', '/api/mr/coin?lenh=tom_tat')[0], 401)
        self.assertEqual(self.g('GET', '/', host='evil.com', hdr=False)[0], 403)          # Host la
        self.assertEqual(goi(self.cong, 'GET', '/', host=self.HOST, hdr=False)[0], 403)    # khong qua cloudflared
        self.assertEqual(self.dang_nhap('sai')[0], 401)
        st, d, r = self.dang_nhap('mat-khau-thu-123')
        self.assertEqual(st, 303)
        ck = r.getheader('Set-Cookie')
        for x in ('HttpOnly', 'SameSite=Strict', 'Secure'):
            self.assertIn(x, ck)
        ck = ck.split(';')[0]
        st, d, _ = self.g('GET', '/', hdr=False, them={'Cookie': ck})
        self.assertEqual(st, 200); self.assertIn(b'id="nav"', d)
        st, d, _ = self.g('POST', '/api/mr/coin', {'lenh': 'chay'}, them={'Cookie': ck})
        self.assertEqual(st, 403)                                   # trang thuong: van chi xem tu xa
        st, d, r = self.g('GET', '/dang-xuat', hdr=False, them={'Cookie': ck})
        self.assertEqual((st, r.getheader('Location')), (303, '/dang-nhap'))
        self.assertEqual(self.g('GET', '/', hdr=False, them={'Cookie': ck})[0], 303)       # phien da huy

    def test_khoa_theo_ip_va_khoa_chung(self):
        for _ in range(MNB.SAI_TOI_DA):
            self.dang_nhap('sai', ip='5.5.5.5')
        st, d, _ = self.dang_nhap('mat-khau-thu-123', ip='5.5.5.5')
        self.assertEqual(st, 401); self.assertIn('Sai quá nhiều lần', d.decode('utf-8'))
        self.assertEqual(self.dang_nhap('mat-khau-thu-123', ip='6.6.6.6')[0], 303)        # IP khac khong bi
        MNB._SAI.clear()
        for i in range(MNB.SAI_CHUNG_TOI_DA):                                              # doi IP lien tuc
            self.dang_nhap('sai', ip='9.9.%d.%d' % (i // 200, i % 200))
        st, d, _ = self.dang_nhap('mat-khau-thu-123', ip='7.7.7.7')
        self.assertEqual(st, 401); self.assertIn('Sai quá nhiều lần', d.decode('utf-8'))


if __name__ == '__main__':
    unittest.main()
