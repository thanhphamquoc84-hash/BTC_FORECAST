# -*- coding: utf-8 -*-
"""H8 - kho nghien cuu + trang Nghien cuu: moi nghien cuu do duoc tren du lieu gia, ghi JSON dung khuon, doc lai khong can pandas (lay ban moi hon),
loi 1 nghien cuu khong lam hong cai khac, trang co trong menu, nut do lai chi nhan ma hop le."""
import json, os, shutil, sqlite3, subprocess, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import numpy as np
import lavita_nghien_cuu as NC

GIO = 3600000
T0 = 1640995200000            # 01/01/2022 00:00 UTC -> du lieu gia vat qua moc 2024
SO_GIO = 24 * 1100
COINS = ['BTCUSDT', 'AAAUSDT', 'BBBUSDT', 'CCCUSDT']


def tao():
    g = tempfile.mkdtemp()
    os.makedirs(os.path.join(g, 'data'))
    c = sqlite3.connect(os.path.join(g, 'data', 'btc.sqlite'))
    c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, volume REAL)')
    for k, coin in enumerate(COINS):
        r = np.random.default_rng(k + 11)
        # song dai + nhieu: du co dinh / day, RSI cham ca 2 dau
        x = np.cumsum(r.normal(0, 0.006, SO_GIO)) + 0.9 * np.sin(np.arange(SO_GIO) / (24 * 55.0) + k) + 0.25 * np.sin(np.arange(SO_GIO) / (24 * 9.0))
        gia = 100 * np.exp(x)
        truoc = np.r_[gia[0], gia[:-1]]
        c.executemany('INSERT INTO klines VALUES (?,?,?,?,?,?,?,?)',
                      [(coin, '1h', T0 + i * GIO, float(truoc[i]), float(max(gia[i], truoc[i]) * 1.002), float(min(gia[i], truoc[i]) * 0.998), float(gia[i]), 10.0) for i in range(SO_GIO)])
    c.commit()
    c.close()
    with open(os.path.join(g, 'data', 'universe.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(coins=[dict(symbol=s) for s in COINS]), f)
    return g


class Do(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = tao()
        cls.db = os.path.join(cls.g, 'data', 'btc.sqlite')
        cls.kq = {}
        for ma in NC.HAM:
            if ma in ('xu_huong_adx', 'trong_ngay', 'orb'):
                continue                                   # xu_huong_adx: test_h1, chay lau ; trong_ngay: can nen_ngan.sqlite, test rieng test_l1
            cls.kq[ma] = NC.chay(ma, cls.g, cls.db)

    def test_danh_sach_khop_ham(self):
        self.assertEqual(sorted(NC.HAM), sorted(x['ma'] for x in NC.DS))
        for x in NC.DS:
            for k in ('ten', 'nhom', 'cau_hoi', 'nhan_dinh', 'gioi_han', 'viet'):
                self.assertTrue(x[k], (x['ma'], k))
            for cam in ('nên mua', 'nên bán', 'Nên mua', 'Nên bán'):
                self.assertNotIn(cam, x['nhan_dinh'] + x['cau_hoi'])

    def test_moi_nghien_cuu_ra_bang_dung_khuon(self):
        for ma, o in self.kq.items():
            self.assertTrue(o['bang'], ma)
            self.assertEqual(o['du_lieu_den'], T0 + SO_GIO * GIO, ma)
            for b in o['bang']:
                self.assertTrue(b['tieu_de'] and b['cot'] and b['dong'], (ma, b.get('tieu_de')))
                for r in b['dong']:
                    self.assertEqual(len(r), len(b['cot']), (ma, b['tieu_de'], r))
                    self.assertTrue(all(isinstance(v, str) for v in r), (ma, r))
            json.dumps(o)

    def test_ghi_file_va_doc_lai_lay_ban_moi_hon(self):
        ds = {x['ma']: x for x in NC.doc_tat_ca(self.g)}
        self.assertTrue(ds['rsi_btc_ngay']['co'])
        self.assertEqual(ds['rsi_btc_ngay']['nguon'], 'đo lại trên máy')
        self.assertFalse(ds['xu_huong_adx']['co'])                                   # chua do -> trang hien "chua co so do", khong loi
        os.makedirs(os.path.join(self.g, 'thong_ke', 'nghien_cuu'))
        cu = dict(self.kq['rsi_btc_ngay'], do_luc=1, bang=[dict(tieu_de='cu', cot=['a'], dong=[['1']])])
        with open(os.path.join(self.g, 'thong_ke', 'nghien_cuu', 'rsi_btc_ngay.json'), 'w', encoding='utf-8') as f:
            json.dump(cu, f)
        self.assertNotEqual(NC.doc_tat_ca(self.g)[1]['bang'][0]['tieu_de'], 'cu')    # ban do lai moi hon ban mau
        moi = dict(cu, do_luc=self.kq['rsi_btc_ngay']['do_luc'] + 10**6)
        with open(os.path.join(self.g, 'thong_ke', 'nghien_cuu', 'rsi_btc_ngay.json'), 'w', encoding='utf-8') as f:
            json.dump(moi, f)
        x = [v for v in NC.doc_tat_ca(self.g) if v['ma'] == 'rsi_btc_ngay'][0]
        self.assertEqual((x['bang'][0]['tieu_de'], x['nguon']), ('cu', 'bản mẫu kèm phần mềm'))
        shutil.rmtree(os.path.join(self.g, 'thong_ke'))

    def test_ban_mua_lai_co_giu_suot_va_khop_so_cot(self):
        b = self.kq['ban_mua_lai']['bang'][0]
        self.assertEqual(b['dong'][0][0], '(giữ suốt)')
        self.assertEqual(len(b['dong']), 9)
        self.assertIn('ĐANG', self.kq['ban_mua_lai']['hien_tai'])
        self.assertIn('120 tổ hợp', b['ghi_chu'])

    def test_dinh_day_tach_coin_va_btc(self):
        b = self.kq['dinh_day']['bang']
        self.assertEqual(len(b[0]['dong']), 3)
        self.assertEqual([r[0] for r in b[1]['dong']], ['Các coin (không tính BTC)', 'BTC'])

    def test_h9_adx_ghep(self):
        b = self.kq['adx_ghep']['bang']
        self.assertEqual(b[0]['dong'][0][0], 'Mọi lần ADX báo TĂNG (để so)')
        self.assertTrue(any('Ghép phi tuyến' in r[0] for r in b[0]['dong']))          # co sklearn trong moi truong do
        self.assertEqual(len(NC.TEN_CS), 21)                                          # dung "21 chi so" nhu ten nghien cuu

    def test_h9_adx_vung_gia(self):
        b = self.kq['adx_vung_gia']['bang']
        self.assertEqual(len(b[0]['dong']), 15)                                       # 4 cach vao x 4 cach ra, bo "mua ngay -> ban o gia dong cu"
        self.assertEqual(b[0]['dong'][0][0], 'mua ngay ở giá đóng → bán cuối ngày')
        self.assertEqual(b[0]['dong'][0][2], '100%')                                  # mua ngay thi luon khop
        self.assertEqual(b[1]['dong'][0][0], 'Coin bất kỳ, BTC bất kỳ')

    def test_h9_mo_phong_lenh_cho(self):
        hi = np.array([[101.0, 103.0, 104.0], [101.0, 101.0, 101.0], [100.5, 106.0, 100.0]])
        lo = np.array([[97.0, 99.0, 100.0], [99.0, 99.0, 99.0], [94.0, 99.0, 98.0]])
        cl = np.array([[100.0, 102.0, 103.0], [100.0, 100.0, 100.5], [99.0, 100.0, 99.0]])
        c0 = np.array([100.0, 100.0, 100.0])
        khop, loi = NC._vg_mo_phong(hi, lo, cl, c0, np.array([98.0, 98.0, 95.0]), np.array([100.0, 100.0, 100.0]))
        self.assertEqual(list(khop), [True, False, True])
        self.assertAlmostEqual(loi[0], 100.0 / 98.0 - 1 - NC.PHI)                     # khop nen 0, cham gia ban o nen SAU
        self.assertAlmostEqual(loi[2], 100.0 / 95.0 - 1 - NC.PHI)
        khop, loi = NC._vg_mo_phong(hi, lo, cl, c0, np.array([98.0, 98.0, 95.0]), None)
        self.assertAlmostEqual(loi[2], 99.0 / 95.0 - 1 - NC.PHI)                      # khong dat ban: ban o gia dong cuoi khung
        khop, loi = NC._vg_mo_phong(hi, lo, cl, c0, None, np.array([200.0, 200.0, 200.0]))
        self.assertTrue(khop.all())
        self.assertAlmostEqual(loi[1], 100.5 / 100.0 - 1 - NC.PHI)

    def test_h10_nhan_sut_giam_va_dot(self):
        c = np.array([100.0, 100, 100, 89, 100, 100, 100, 100, 100, 100, 100, 84, 100, 100, 100, 100, 100, 100, 100, 100, 100, 100, 100, 100, 100, 100, 100, 95, 100])
        y = NC._nhan_sut_giam(c)
        self.assertEqual([i for i in range(len(c)) if y[i]], [0, 1, 2, 4, 5, 6, 7, 8, 9, 10])     # 3 ngay truoc cu -11%; 7 ngay truoc cu -16%; -5% thi khong
        self.assertEqual(NC._cac_dot(y), [(0, 10)])                                              # cach nhau <= 7 ngay la 1 dot
        y2 = np.zeros(40, bool)
        y2[[3, 4, 20]] = True
        self.assertEqual(NC._cac_dot(y2), [(3, 4), (20, 20)])

    def test_h10_gia_tri_tai_luc_khong_nhin_truoc(self):
        ts, v = np.array([10, 20, 30], dtype='int64'), np.array([1.0, 2.0, 3.0])
        r = NC._tai_luc(ts, v, np.array([5, 10, 19, 20, 99], dtype='int64'))
        self.assertTrue(np.isnan(r[0]))
        self.assertEqual(list(r[1:]), [1.0, 1.0, 2.0, 3.0])
        self.assertTrue(np.isnan(NC._tai_luc(np.array([], dtype='int64'), np.array([]), np.array([5], dtype='int64'))[0]))

    def test_h10_sut_giam_lon_thieu_chuoi_ngoai_van_do_duoc(self):
        o = self.kq['sut_giam_lon']                                       # CSDL gia lap khong co bang series
        b = o['bang'][0]
        self.assertEqual(len(b['dong']), 16)
        self.assertEqual(b['dong'][0][0], 'Giá dưới MA50')
        self.assertNotEqual(b['dong'][0][1], '–')                         # dieu kien theo gia: co so
        etf = [r for r in b['dong'] if r[0].startswith('ETF rút ròng từ 1 tỷ')][0]
        self.assertEqual(etf[1:], ['–'] * 8)                              # khong co du lieu ETF -> gach, khong bia so
        self.assertIn('đang bật', o['hien_tai'])

    def test_loi_1_nghien_cuu_khong_lam_hong_cai_khac(self):
        cu = NC.HAM['dinh_day']
        NC.HAM['dinh_day'] = lambda *a: (_ for _ in ()).throw(RuntimeError('hong'))
        try:
            kq = {}
            for x in NC.DS:
                if x['ma'] in ('xu_huong_adx', 'rsi_su_kien', 'rsi_qua_ban_ngay', 'adx_ghep', 'adx_vung_gia', 'trong_ngay', 'orb'):
                    continue
                try:
                    kq[x['ma']] = NC.chay(x['ma'], self.g, self.db)['giay']
                except Exception as e:
                    kq[x['ma']] = 'LOI: %s' % e
            self.assertIn('LOI', str(kq['dinh_day']))
            self.assertIsInstance(kq['ban_gan_dinh'], float)
            self.assertTrue(os.path.isfile(os.path.join(self.g, 'reports', 'nghien_cuu', 'dinh_day.json')))     # file cu van con
        finally:
            NC.HAM['dinh_day'] = cu

    def test_chay_tat_ca_chi_nhe(self):
        ghi = []
        kq = NC.chay_tat_ca(self.g, self.db, chi_nhe=True, log=ghi.append)
        self.assertEqual(sorted(kq), sorted(x['ma'] for x in NC.DS if not x['nang']))
        self.assertTrue(all(isinstance(v, float) for v in kq.values()), kq)
        self.assertEqual(len(ghi), len(kq))


class Trang(unittest.TestCase):
    def test_doc_khong_can_pandas(self):
        ma = ('import sys\nsys.path.insert(0, %r)\nsys.path.insert(0, %r)\nimport trang_nghien_cuu, lavita_nghien_cuu as NC\nNC.doc_tat_ca(%r)\n'
              'assert "pandas" not in sys.modules and "numpy" not in sys.modules\nprint("OK")' % (GOC, os.path.join(GOC, 'giao_dien'), GOC))
        r = subprocess.run([sys.executable, '-c', ma], capture_output=True, text=True)
        self.assertIn('OK', r.stdout, r.stderr)

    def test_menu_va_api(self):
        import khung as K
        import trang_nghien_cuu as TN
        import xu_huong as XH
        K.chuan_bi()
        self.assertEqual(K.nhom_cua('nghien-cuu')[2], 'Nghiên cứu – Giải thích')
        self.assertIn('id="p-nghien-cuu"', K.HTML)
        goi = []
        cu = dict(XH._G)
        XH._G.update(goc=GOC, watchlist=lambda: ['BTCUSDT'], bat_dau=lambda ten, buoc: goi.append((ten, buoc)) or dict(thong_bao='ok'), py=lambda: 'py.exe', can_venv=lambda: None)
        try:
            d = TN.tt({})
            self.assertEqual([x['ma'] for x in d['ds']], [x['ma'] for x in NC.DS])
            json.dumps(d)
            TN.do_lai(dict(ma='ban_gan_dinh'))
            self.assertEqual(goi[-1][1], [['py.exe', 'lavita_nghien_cuu.py', 'ban_gan_dinh']])
            TN.do_lai(dict(ma='nhe'))
            self.assertEqual(goi[-1][1], [['py.exe', 'lavita_nghien_cuu.py', '--chi-nhe']])
            for xau in ('', 'khong_co', '../../x', 'ban_gan_dinh; del'):
                with self.assertRaises(ValueError):
                    TN.do_lai(dict(ma=xau))
        finally:
            XH._G.clear()
            XH._G.update(cu)

    def test_ban_mau_di_kem_du_cho_cac_nghien_cuu(self):
        thieu = [x['ma'] for x in NC.DS if not os.path.isfile(os.path.join(GOC, 'thong_ke', 'nghien_cuu', x['ma'] + '.json'))]
        self.assertEqual(thieu, [], 'thieu ban mau: chay  lavita_nghien_cuu.py --tat-ca --luu-mau')


if __name__ == '__main__':
    unittest.main()
