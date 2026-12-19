# -*- coding: utf-8 -*-
"""R1 - chien luoc da kiem thu theo coin: chon tren qua khu / cham ngoai mau, so ngau nhien, hieu chinh nhieu coin. Du lieu gia lap."""
import os, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
try:
    import numpy as np
    import pandas as pd
    import lavita_chien_luoc as CL
    THIEU = None
except ImportError as e:                                   # can pandas (moi truong .venv)
    THIEU = str(e)

GIO = 3600000


def L(vao, ra, lai):
    return dict(vao=vao, ra=ra, lai=lai, mo=False)


def nen_gia(n, seed=1, troi=0.0):
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(rng.normal(troi, 0.01, n)))
    o = np.concatenate(([100.0], c[:-1]))
    return pd.DataFrame(dict(t=np.arange(n, dtype=np.int64) * GIO, o=o, h=np.maximum(o, c) * 1.002, l=np.minimum(o, c) * 0.998, c=c))


@unittest.skipIf(THIEU, 'thieu thu vien: %s' % THIEU)
class Thuan(unittest.TestCase):
    def test_bo_quy_tac_co_dinh(self):
        self.assertEqual(len(CL.QUY_TAC), 27)
        ten = {CL.ten_quy_tac(CL.MP.chuan_hoa(dict(r, coin='BTCUSDT'))) for r in CL.QUY_TAC}
        self.assertEqual(len(ten), 27)                                           # ten khac nhau, khong con "N gio"
        self.assertFalse(any('N giờ' in t or 'X%' in t for t in ten))

    def test_wilson(self):
        lo, hi = CL.wilson(50, 100)
        self.assertAlmostEqual(lo, 0.404, places=2)
        self.assertAlmostEqual(hi, 0.596, places=2)
        self.assertIsNone(CL.wilson(0, 0))
        self.assertLess(CL.wilson(3, 3)[0], 0.5)                                  # 3/3 thang van chua noi len gi

    def test_bh(self):
        self.assertEqual(CL.bh({'A': 0.001, 'B': 0.08, 'C': 0.5}), {'A'})         # 0.08 > 0.1 x 2/3 -> B khong qua
        self.assertEqual(CL.bh({'A': 0.001, 'B': 0.01, 'C': 0.5}), {'A', 'B'})
        self.assertEqual(CL.bh({'A': 0.2, 'B': 0.3}), set())
        self.assertEqual(CL.bh({}), set())

    def test_chon_chi_dung_lenh_da_dong_truoc_moc(self):
        tot = [L(i * 10, i * 10 + 5, 0.02) for i in range(10)]                    # 10 lenh lai, dong truoc 100
        nhin_truoc = [L(i * 10, 150, 0.50) for i in range(10)]                    # vao truoc 100 nhung DONG SAU 100 -> khong duoc dung
        self.assertEqual(CL.chon([nhin_truoc, tot], 100, 0), 1)
        self.assertIsNone(CL.chon([nhin_truoc], 100, 0))
        self.assertIsNone(CL.chon([[L(i, i + 1, -0.01) for i in range(20)]], 100, 0))     # lo -> dung ngoai
        self.assertIsNone(CL.chon([tot[:3]], 100, 0))                             # qua it lenh

    def test_di_toi_cham_tren_doan_sau(self):
        a_tot = [L(i * 10, i * 10 + 5, 0.02) for i in range(10)] + [L(100 + i * 10, 105 + i * 10, -0.03) for i in range(10)]
        doan = CL.di_toi([a_tot], 0, 200, chon_gio=100, cham_gio=50)
        self.assertEqual([(d['a'], d['b'], d['qt']) for d in doan], [(100, 150, 0), (150, 200, None)])
        self.assertEqual([x['lai'] for x in doan[0]['lenh']], [-0.03] * 5)        # chon vi qua khu dep, ngoai mau lo -> duoc tinh du
        self.assertEqual(doan[1]['lenh'], [])                                     # doan 2: 365 "ngay" truoc da lo -> dung ngoai

    def test_thong_ke(self):
        tk = CL.thong_ke([0.10, -0.05, 0.10, -0.05])
        self.assertEqual(tk['so_lenh'], 4)
        self.assertAlmostEqual(tk['ty_le_thang'], 0.5)
        self.assertAlmostEqual(tk['lai'], 1.1 * 0.95 * 1.1 * 0.95 - 1)
        self.assertAlmostEqual(tk['sut_giam'], -0.05)
        self.assertAlmostEqual(tk['thang_tb'], 0.10)
        self.assertEqual(CL.thong_ke([])['so_lenh'], 0)

    def test_thang_cao_van_co_the_lo(self):
        tk = CL.thong_ke([0.01] * 8 + [-0.10] * 2)                                # thang 80% nhung lo
        self.assertAlmostEqual(tk['ty_le_thang'], 0.8)
        self.assertLess(tk['lai_tb'], 0)
        x = dict(coin='A', co=True, ngoai_mau=dict(tk, so_lenh=40), nua=[0.1, 0.1], p_ngau_nhien=0.001)
        self.assertEqual(CL.gan_nhan([x])[0]['nhan'], 'khong_dat')

    def test_gan_nhan(self):
        def x(coin, n, tb, nua, p):
            return dict(coin=coin, co=True, ngoai_mau=dict(so_lenh=n, lai_tb=tb), nua=nua, p_ngau_nhien=p)
        ds = CL.gan_nhan([x('DAT', 60, 0.01, [0.2, 0.1], 0.002), x('IT', 12, 0.02, [0.1, 0.1], 0.002), x('MAY', 60, 0.01, [0.2, 0.1], 0.6),
                          x('LECH', 60, 0.01, [0.5, -0.2], 0.002), dict(coin='MOI', co=False, ly_do='Chưa đủ lịch sử')])
        nhan = {d['coin']: d['nhan'] for d in ds}
        self.assertEqual(nhan, dict(DAT='dat', IT='chua_du', MAY='khong_dat', LECH='khong_dat', MOI='khong_du_du_lieu'))
        self.assertIn('ngẫu nhiên', next(d for d in ds if d['coin'] == 'MAY')['ly_do_nhan'])
        self.assertIn('nửa', next(d for d in ds if d['coin'] == 'LECH')['ly_do_nhan'])


@unittest.skipIf(THIEU, 'thieu thu vien: %s' % THIEU)
class Coin(unittest.TestCase):
    def test_thieu_lich_su(self):
        x = CL.kiem_coin(nen_gia(5000), 'MOIUSDT', so_lan=5)
        self.assertFalse(x['co'])
        self.assertIn('Chưa đủ lịch sử', x['ly_do'])

    def test_gia_ngau_nhien_khong_duoc_dat(self):
        """Buoc ngau nhien khong co loi the: sau hieu chinh nhieu coin khong coin nao duoc gan DAT."""
        ds = [CL.kiem_coin(nen_gia(20000, seed=s), 'C%dUSDT' % s, so_lan=40, seed=s) for s in range(1, 6)]
        self.assertTrue(all(x['co'] for x in ds))
        self.assertTrue(all(x['so_doan'] >= 3 for x in ds))
        self.assertEqual([x['coin'] for x in CL.gan_nhan(ds) if x['nhan'] == 'dat'], [])

    def test_khong_nhin_truoc(self):
        """Them du lieu tuong lai khong lam doi ket qua cac doan da qua."""
        df = nen_gia(22000, seed=7)
        ngan, dai = CL.kiem_coin(df.iloc[:17480].reset_index(drop=True), 'AUSDT', 5, 1), CL.kiem_coin(df, 'AUSDT', 5, 1)
        self.assertTrue(ngan['co'] and dai['co'])
        self.assertEqual(ngan['tu'], dai['tu'])
        self.assertLess(ngan['so_doan'], dai['so_doan'])

    def test_luu_doc_va_chay_gop(self):
        with tempfile.TemporaryDirectory() as g:
            x = CL.kiem_coin(nen_gia(20000, seed=3), 'AUSDT', 5, 1)
            kq = CL.luu([x, dict(coin='BUSDT', co=False, ly_do='Chưa đủ lịch sử')], g, so_lan=5)
            self.assertEqual(sum(kq['dem'].values()), 2)
            d = CL.doc(g)
            self.assertEqual([c['coin'] for c in d['ds']], ['AUSDT', 'BUSDT'])
            self.assertEqual(d['so_quy_tac'], 27)
            self.assertIn('không phải khuyến nghị', d['ghi_chu'])
            self.assertIsNone(CL.doc(os.path.join(g, 'khong-co')))


@unittest.skipIf(THIEU, 'thieu thu vien: %s' % THIEU)
class TrangVaBot(unittest.TestCase):
    def test_hop_dong_trang(self):
        import trang_chien_luoc as TC
        self.assertEqual(TC.TRANG['ma'], 'chien-luoc')
        self.assertIn('id="p-chien-luoc"', TC.TRANG['html'])
        self.assertEqual(set(TC.TRANG['post']), {'chay'})
        self.assertEqual(set(TC.NHAN), {'dat', 'chua_du', 'khong_dat', 'khong_du_du_lieu'})

    def test_bot_chienluoc(self):
        import lavita_bot_telegram as BOT
        with tempfile.TemporaryDirectory() as g:
            self.assertIn('Chưa có kết quả', BOT.tra_loi('/chienluoc', g))
            x = CL.kiem_coin(nen_gia(20000, seed=3), 'AAUSDT', 5, 1)
            tot = dict(coin='TOTUSDT', co=True, ngoai_mau=dict(so_lenh=60, ty_le_thang=0.6, lai_tb=0.01, lai=0.8), nua=[0.3, 0.3], p_ngau_nhien=0.001,
                       mua_giu=0.1, hien_tai=dict(ten='Quy tắc X', dieu_kien_vao=True))
            CL.luu([x, tot], g, so_lan=5)
            t = BOT.tra_loi('/chienluoc coin', g)      # N4: bang theo coin chuyen sang /chienluoc coin
            self.assertIn('1) ĐẠT (1)', t)                                        # B4 mau chung
            self.assertIn('TOT: 60 lệnh, thắng 60%', t)
            self.assertIn('ĐIỀU KIỆN VÀO ĐANG THỎA: Quy tắc X', t)
            self.assertIn('không phải khuyến nghị', t)
            for cam in ('nên mua', 'nên bán'):
                self.assertNotIn(cam, t.lower())


if __name__ == '__main__':
    unittest.main()
