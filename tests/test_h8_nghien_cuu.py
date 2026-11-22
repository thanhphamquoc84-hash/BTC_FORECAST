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
            if ma == 'xu_huong_adx':
                continue                                   # phep so 7 cach tinh da co test rieng (test_h1) va chay lau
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

    def test_loi_1_nghien_cuu_khong_lam_hong_cai_khac(self):
        cu = NC.HAM['dinh_day']
        NC.HAM['dinh_day'] = lambda *a: (_ for _ in ()).throw(RuntimeError('hong'))
        try:
            kq = {}
            for x in NC.DS:
                if x['ma'] in ('xu_huong_adx', 'rsi_su_kien', 'rsi_qua_ban_ngay'):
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
        self.assertEqual(K.nhom_cua('nghien-cuu')[2], 'Giải thích')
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
