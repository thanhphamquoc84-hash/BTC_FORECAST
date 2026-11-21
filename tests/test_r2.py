# -*- coding: utf-8 -*-
"""R2: bot /danhmuc + /bieudo, canh bao rui ro danh muc, kiem chung canh bao, so sanh quy tac tu dat. Khong mang, thu muc tam."""
import json, os, sqlite3, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import lavita_bot_telegram as BOT   # noqa: E402
import lavita_canh_bao_tm as CB     # noqa: E402
import lavita_cong_cu as CC         # noqa: E402

GIO, NGAY = 3600000, 86400000
T0 = 1795132800000


def goc_tam(t, dm=True, q05=90.0):
    g = tempfile.mkdtemp(dir=t)
    os.makedirs(os.path.join(g, 'data'))
    os.makedirs(os.path.join(g, 'reports'))
    c = sqlite3.connect(os.path.join(g, 'data', 'btc.sqlite'))
    c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, close REAL)')
    c.execute('CREATE TABLE forecasts (symbol TEXT, created_ts INTEGER, horizon TEXT, target_ts INTEGER, price_now REAL, q05 REAL, q15 REAL, q50 REAL, q85 REAL, q95 REAL)')
    for i in range(200):
        c.execute("INSERT INTO klines VALUES ('BTCUSDT','1h',?,?)", (T0 - (199 - i) * GIO, 100.0 + (i % 7)))
    c.execute("INSERT INTO klines VALUES ('ALTUSDT','1h',?,?)", (T0, 10.0))
    for h, gio in (('1h', 1), ('1d', 24), ('1w', 168)):
        c.execute("INSERT INTO forecasts VALUES ('BTCUSDT',?,?,?,100,?,95,100,105,110)", (T0, h, T0 + gio * GIO, q05))
    c.commit()
    c.close()
    if dm:
        with open(os.path.join(g, 'data', 'danh_muc.json'), 'w', encoding='utf-8') as f:
            json.dump(dict(ds=[dict(coin='BTCUSDT', so_luong=2, gia_von=80), dict(coin='ALTUSDT', so_luong=10, gia_von=0), dict(coin='KHONGUSDT', so_luong=1, gia_von=1)]), f)
    return g


class Tam(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.t = self._t.name

    def tearDown(self):
        self._t.cleanup()


class DanhMuc(Tam):
    def test_tom_tat(self):
        tt = CC.danh_muc_tom_tat(goc_tam(self.t))
        btc = next(d for d in tt['dong'] if d['coin'] == 'BTCUSDT')
        gia = btc['gia']
        self.assertAlmostEqual(tt['tong'], 2 * gia + 100.0)
        self.assertAlmostEqual(tt['lai'], 2 * gia - 160)                       # chi tinh dong co gia von
        self.assertAlmostEqual(tt['rui_ro_1d'], 2 * gia * (90 / 100 - 1))      # ALT khong co vung -> khong tinh
        self.assertEqual(tt['thieu_vung'], ['ALTUSDT'])
        self.assertEqual(tt['thieu_gia'], ['KHONGUSDT'])

    def test_chua_nhap(self):
        tt = CC.danh_muc_tom_tat(goc_tam(self.t, dm=False))
        self.assertFalse(tt['co'])
        self.assertIn('Chưa nhập danh mục', CC.danh_muc_van_ban(tt))

    def test_bot_danhmuc(self):
        t = BOT.tra_loi('/danhmuc', goc_tam(self.t), T0)
        self.assertIn('DANH MỤC', t)
        self.assertIn('Rủi ro 1 ngày', t)
        self.assertIn('Chưa có vùng dự báo', t)
        self.assertIn('không phải khuyến nghị', t)
        self.assertIn('Chưa nhập danh mục', BOT.tra_loi('/danhmuc', goc_tam(self.t, dm=False), T0))

    def test_canh_bao_rui_ro_danh_muc(self):
        g = goc_tam(self.t, q05=70.0)                                           # BTC co the mat 30% -> danh muc ~ -20%
        tt = CC.danh_muc_tom_tat(g)
        self.assertIsNone(CB.kiem_danh_muc(tt, 50, T0))
        sk = CB.kiem_danh_muc(tt, 10, T0)
        self.assertEqual(sk['loai'], 'rui_ro_danh_muc')
        self.assertIn('vượt ngưỡng 10%', sk['noi_dung'])
        self.assertIn('không phải mức chặn lỗ', sk['noi_dung'])
        self.assertIsNone(CB.kiem_danh_muc(dict(co=False), 10, T0))
        tin = []
        ra = CB.quet(g, T0 + 12 * GIO, lambda x: tin.append(x) or True, ['BTCUSDT'])
        self.assertIn('rui_ro_danh_muc', [x['loai'] for x in ra])
        self.assertEqual([x['loai'] for x in CB.quet(g, T0 + 13 * GIO, lambda x: True, ['BTCUSDT']) if x['loai'] == 'rui_ro_danh_muc'], [])   # khong bao lai

    def test_nguong_cau_hinh(self):
        g = goc_tam(self.t)
        self.assertEqual(CB.luu_cau_hinh(dict(nguong_danh_muc=25), g)['nguong_danh_muc'], 25)
        with self.assertRaises(ValueError):
            CB.luu_cau_hinh(dict(nguong_danh_muc=0), g)
        self.assertEqual(CB.doc(g)['cau_hinh']['nguong_danh_muc'], 25)


class KiemChungTrongTin(unittest.TestCase):
    def test_them_cau_kiem_chung(self):
        kc = {'BTCUSDT': dict(loai=dict(ngoai_vung_duoi=dict(n=300, ket_luan='24 giờ sau giá tăng 59% số lần', khac_nen=True)))}
        sk = CB.them_kiem_chung(dict(loai='ngoai_vung_90', coin='BTCUSDT', tieu_de='BTC ra DƯỚI vùng 90%', noi_dung='x.'), kc)
        self.assertIn('Kiểm chứng quá khứ (300 lần tương tự): 24 giờ sau giá tăng 59%', sk['noi_dung'])
        sk2 = CB.them_kiem_chung(dict(loai='ngoai_vung_90', coin='BTCUSDT', tieu_de='BTC ra TRÊN vùng 90%', noi_dung='x.'), kc)
        self.assertIn('chưa đo', sk2['noi_dung'])                               # chua co so cho chieu TREN -> noi ro
        sk3 = CB.them_kiem_chung(dict(loai='gay_moc', coin='BTCUSDT', tieu_de='t', noi_dung='x.'), kc)
        self.assertEqual(sk3['noi_dung'], 'x.')


class BieuDo(Tam):
    def test_du_lieu_va_anh(self):
        try:
            import matplotlib  # noqa: F401
        except ImportError as e:
            self.skipTest('thieu thu vien: %s' % e)
        import lavita_bieu_do as BD
        g = goc_tam(self.t)
        dl = BD.du_lieu(g, 'BTCUSDT')
        self.assertEqual(len(dl['gia']), 169)                                   # 7 ngay nen 1 gio
        self.assertEqual(len(dl['vung']), 3)
        anh = BD.ve(g, 'BTCUSDT')
        self.assertTrue(anh.startswith(b'\x89PNG'))
        self.assertGreater(len(anh), 5000)
        self.assertIsNone(BD.ve(g, 'KHONGUSDT'))
        self.assertIsNone(BD.ve(g, 'ALTUSDT'))                                  # 1 nen -> khong du de ve

    def test_bot_gui_anh_va_du_phong(self):
        try:
            import matplotlib  # noqa: F401
        except ImportError as e:
            self.skipTest('thieu thu vien: %s' % e)
        g = goc_tam(self.t)
        cn = [dict(update_id=1, message=dict(chat=dict(id=1), text='/bieudo btc'))]
        anh, chu = [], []
        BOT.xu_ly(cn, '1', chu.append, g, T0, gui_anh=lambda a, c: anh.append((a, c)))
        self.assertEqual(len(anh), 1)
        self.assertTrue(anh[0][0].startswith(b'\x89PNG'))
        self.assertEqual(chu, [])
        def hong(a, c):
            raise TimeoutError('x')
        BOT.xu_ly(cn, '1', chu.append, g, T0, gui_anh=hong)
        self.assertIn('Không gửi được ảnh', chu[0])
        self.assertIn('Chưa có dữ liệu', BOT.tra_loi('/bieudo khongco', g, T0))
        self.assertEqual(BOT.tra_loi('/bieudo ../x', g, T0), BOT.TRO_GIUP)

    def test_multipart(self):
        goi = []

        class R:
            def __enter__(self):
                import io
                return io.BytesIO(b'{"ok": true}')

            def __exit__(self, *a):
                return False
        def mo(req, timeout=0):
            goi.append(req)
            return R()
        BOT.gui_anh_tg('123:ABC', '99', b'\x89PNGdata', 'chú thích', _mo=mo)
        than = goi[0].data
        self.assertIn(b'name="chat_id"\r\n\r\n99', than)
        self.assertIn(b'\x89PNGdata', than)
        self.assertIn('chú thích'.encode('utf-8'), than)
        self.assertIn('multipart/form-data; boundary=', goi[0].headers['Content-type'])


class KiemChung(unittest.TestCase):
    def setUp(self):
        try:
            import numpy as np
            import pandas as pd
            import lavita_canh_bao_kc as KC
        except ImportError as e:
            self.skipTest('thieu thu vien: %s' % e)
        self.np, self.pd, self.KC = np, pd, KC

    def test_su_kien_cach(self):
        m = self.np.zeros(100, bool)
        m[[5, 6, 7, 20, 25, 40]] = True
        self.assertEqual(self.KC.su_kien_cach(m, 12), [5, 20, 40])

    def test_so_sanh(self):
        np, KC = self.np, self.KC
        nen = np.array([0.01, -0.01] * 500)
        self.assertFalse(KC.so_sanh([], nen, 'ngoai_vung_duoi')['khac_nen'])
        self.assertIn('chưa đủ', KC.so_sanh([0.01] * 10, nen, 'ngoai_vung_duoi')['ket_luan'])            # it mau -> khong ket luan
        r = KC.so_sanh([0.01] * 80 + [-0.01] * 20, nen, 'ngoai_vung_duoi')
        self.assertTrue(r['khac_nen'])
        self.assertIn('nghiêng tăng', r['ket_luan'])
        r2 = KC.so_sanh([0.01] * 52 + [-0.01] * 48, nen, 'ngoai_vung_tren')
        self.assertFalse(r2['khac_nen'])
        self.assertIn('không khác bình thường', r2['ket_luan'])
        r3 = KC.so_sanh([0.03, -0.03] * 30, nen, 'vung_rong')
        self.assertTrue(r3['khac_nen'])
        self.assertIn('gấp 3,0 lần', r3['ket_luan'])
        self.assertIn('ít giá trị', KC.so_sanh([0.011, -0.011] * 30, nen, 'vung_rong')['ket_luan'])

    def test_khong_nhin_truoc(self):
        """Doi gia tuong lai khong lam doi tap su kien da xay ra truoc do."""
        np, pd, KC = self.np, self.pd, self.KC
        rng = np.random.default_rng(3)
        c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 9000)))
        def sk(gia):
            df = pd.DataFrame(dict(c=gia))
            r = np.log(df['c'] / df['c'].shift(KC.H))
            q = r.rolling(KC.MP.CUA_SO_VUNG, min_periods=KC.MP.CUA_SO_VUNG // 3).quantile(0.05).shift(KC.H)
            return (df['c'] < df['c'].shift(KC.H) * np.exp(q)).to_numpy()[:6000]
        c2 = c.copy()
        c2[6000:] *= 3
        self.assertTrue((sk(c) == sk(c2)).all())
        kq = KC.kiem_coin(pd.DataFrame(dict(c=c)))
        self.assertEqual(set(kq['loai']), {'ngoai_vung_duoi', 'ngoai_vung_tren', 'vung_rong'})
        self.assertGreater(kq['loai']['ngoai_vung_duoi']['n'], 10)


class QuyTacTuDat(unittest.TestCase):
    def test_kiem_dau_vao(self):
        import trang_cong_cu as TC
        cu = TC.QD._py
        TC.QD._py = lambda: sys.executable
        try:
            for ds in ([dict(vao='pha_dinh')], [dict(vao='pha_dinh')] * 6, [dict(vao='pha_dinh'), dict(vao='lenh_la')], [dict(vao='pha_dinh'), 'x']):
                with self.assertRaises(ValueError):
                    TC.so_sanh(dict(coin='BTC', ds=ds))
        finally:
            TC.QD._py = cu
        self.assertIn('ra_chot_loi', TC.KHOA_QT)
        self.assertIn('id="ssQT"', TC.TRANG['html'])


if __name__ == '__main__':
    unittest.main()
