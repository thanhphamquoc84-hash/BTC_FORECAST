# -*- coding: utf-8 -*-
"""E2 - menu theo nhom, trang 'Tinh huong & day / dinh', tro giup bot theo nhom. Chi thu vien chuan (giao dien chay khong co pandas)."""
import html
import os, sqlite3, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import khung as K


class Menu(unittest.TestCase):
    def setUp(self):
        K.chuan_bi()

    def test_moi_trang_thuoc_1_nhom(self):
        tat = [ma for _, ds in K.NHOM_MENU for ma in ds]
        self.assertEqual(len(tat), len(set(tat)))                              # 1 trang chi nam trong 1 nhom
        for m in K.muc_menu():
            self.assertLess(K.nhom_cua(m[1])[0], len(K.NHOM_MENU), 'trang %s chua duoc xep nhom' % m[1])
        self.assertEqual(K.nhom_cua('trang-la')[2], K.NHOM_KHAC)

    def test_menu_co_tieu_de_nhom_dung_thu_tu(self):
        h = K.HTML
        vt = [h.index('<div class="nav-nhom"><span>%s</span>' % html.escape(ten)) for ten, _ in K.NHOM_MENU]
        self.assertEqual(vt, sorted(vt))
        self.assertEqual(h.count('class="nav-nhom"'), len(K.NHOM_MENU))        # khong co nhom 'Khac' khi moi trang da xep
        self.assertLess(h.index('data-p="xu-huong"'), h.index('data-p="quyet-dinh"'))
        self.assertLess(h.index('data-p="nhanh"'), h.index('data-p="xu-huong"'))             # Tong quan truoc Thi truong
        self.assertLess(h.index('data-p="xu-huong"'), h.index('data-p="canh-bao-tm"'))       # Thi truong truoc Giao dich
        self.assertIn('Cảnh báo tự đặt', h)                                    # ten ro nghia hon de khong lan voi 'Canh bao tu dong'
        with open(os.path.join(GOC, 'giao_dien', 'khung.css'), encoding='utf-8') as f:
            self.assertIn('.nav-nhom{', f.read())


class MayChu(unittest.TestCase):
    def test_hang_cho_rong_va_goi_lai_khi_loi_mang(self):
        """Mo trang gui ~10 yeu cau cung luc: hang cho mac dinh (5) lam Windows tu choi ket noi -> trang hien 'Failed to fetch'."""
        self.assertGreaterEqual(K.May.request_queue_size, 64)
        self.assertTrue(issubclass(K.May, K.ThreadingHTTPServer))
        import socket, threading, urllib.request
        may = K.May(('127.0.0.1', 0), K.H)
        try:
            threading.Thread(target=may.serve_forever, daemon=True).start()
            cong, loi, ds = may.server_address[1], [], []

            def goi():
                try:
                    with urllib.request.urlopen('http://127.0.0.1:%d/' % cong, timeout=30) as r:
                        ds.append(r.status)
                except Exception as e:
                    loi.append(type(e).__name__)
            ts = [threading.Thread(target=goi) for _ in range(40)]
            for t in ts:
                t.start()
            for t in ts:
                t.join()
            self.assertEqual(loi, [])
            self.assertEqual(len(ds), 40)
        finally:
            may.shutdown()
            may.server_close()
        self.assertIn('lan>=2', K.JS_CHUNG)                                   # api(): GET goi lai toi da 2 lan khi loi mang
        self.assertIn('b!==undefined||', K.JS_CHUNG)                          # POST khong goi lai (tranh lam 2 lan)


class TrangTinhHuong(unittest.TestCase):
    def test_trang_va_du_lieu(self):
        import trang_tinh_huong as T
        import xu_huong as XH
        self.assertEqual((T.TRANG['ma'], T.TRANG['khi_mo']), ('tinh-huong', 'thTai()'))
        self.assertIn('id="p-tinh-huong"', T.TRANG['html'])
        g = tempfile.mkdtemp()
        os.makedirs(os.path.join(g, 'data'))
        c = sqlite3.connect(os.path.join(g, 'data', 'btc.sqlite'))
        c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, volume REAL)')
        t0 = 1790000000000 // 3600000 * 3600000
        for i in range(300):
            c.execute('INSERT INTO klines VALUES (?,?,?,?,?,?,?,?)', ('BTCUSDT', '1h', t0 + i * 3600000, 100, 101 + i % 3, 99 - i % 2, 100, 1))
        c.commit()
        c.close()
        cu = dict(XH._G)
        try:
            XH._gan_mac_dinh()
            XH._G['goc'] = g
            d = T.tt()
        finally:
            XH._G.clear()
            XH._G.update(cu)
        self.assertFalse(d['co'])                                              # thu muc tam: chua co thong ke tinh huong
        self.assertNotIn('btc_loi', d)
        self.assertEqual([m['ten'] for m in d['btc']['hien_tai']['muc']], ['24 giờ', '7 ngày'])

    def test_doc_thong_ke_that(self):
        import trang_tinh_huong as T
        import xu_huong as XH
        cu = dict(XH._G)
        try:
            XH._gan_mac_dinh()
            XH._G['goc'] = GOC
            d = T.tt()
        finally:
            XH._G.clear()
            XH._G.update(cu)
        self.assertTrue(d['co'])
        r = next(x for x in d['tinh_huong'] if x['ma'] == 'rsi_20')
        self.assertEqual(r['nhan'], 'dat')
        self.assertIn('chot', r)
        self.assertEqual(len(d['khung_ngan']), 2)
        self.assertTrue(d['mua_dan'] and d['luc_thuong_chot'])

    def test_khong_can_pandas(self):
        """Giao dien chay bang _python (chi thu vien chuan): nap trang + tinh du lieu khong duoc keo pandas / numpy vao."""
        import subprocess
        ma = ("import sys; sys.path.insert(0, r'%s'); sys.path.insert(0, r'%s')\n"
              "import builtins; goc = builtins.__import__\n"
              "def chan(ten, *a, **k):\n"
              "    if ten.split('.')[0] in ('pandas', 'numpy'): raise ImportError('khong duoc dung ' + ten)\n"
              "    return goc(ten, *a, **k)\n"
              "builtins.__import__ = chan\n"
              "import trang_tinh_huong as T, trang_tu_dien as D, xu_huong as XH\n"
              "XH._gan_mac_dinh(); XH._G['goc'] = r'%s'\n"
              "d = T.tt(); assert d['co'] and d.get('btc_loi') in (None, 'OperationalError'), d.get('btc_loi')\n"
              "assert len(D.tt()['muc']) > 30\nprint('OK')\n") % (GOC, os.path.join(GOC, 'giao_dien'), GOC)
        r = subprocess.run([sys.executable, '-c', ma], capture_output=True, text=True, timeout=120)
        self.assertIn('OK', r.stdout, r.stderr[-600:])


class TroGiupBot(unittest.TestCase):
    def test_tro_giup_theo_nhom(self):
        import lavita_bot_telegram as BOT
        t = BOT.TRO_GIUP
        vt = [t.index(x) for x in ('XEM NHANH', 'TÍN HIỆU', 'ĐỘ TIN CẬY', 'CẢNH BÁO, DANH MỤC, HỆ THỐNG')]
        self.assertEqual(vt, sorted(vt))
        for lenh in BOT.LENH_CHUNG:
            if lenh not in ('start', 'help', 'trogiup'):
                self.assertIn('/' + lenh, t, lenh)                             # lenh nao cung co trong tro giup
        self.assertLess(max(len(d) for d in t.split('\n')), 75)
        self.assertLess(len(t), BOT.TG_MAX)


if __name__ == '__main__':
    unittest.main()
