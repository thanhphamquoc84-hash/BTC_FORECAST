# -*- coding: utf-8 -*-
"""D0 - xac suat dung cua cac chi so xu huong: cham khong nhin truoc, so voi doan mo, nhan, nhom x giai doan, trang va bot. Du lieu gia lap."""
import os, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import lavita_chi_so as CS      # phan doc ket qua chi dung thu vien chuan
try:
    import numpy as np
    import pandas as pd
    from btcf import trend
    THIEU = None
except ImportError as e:                                   # can pandas (moi truong .venv)
    THIEU = str(e)

GIO = 3600000
T0 = 1640995200000          # 01/01/2022 00:00 UTC


def nen(n, seed=1, troi=0.0):
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(rng.normal(troi, 0.01, n)))
    o = np.concatenate(([100.0], c[:-1]))
    v = rng.uniform(50, 150, n)
    df = pd.DataFrame(dict(open_time=T0 + np.arange(n, dtype=np.int64) * GIO, open=o, high=np.maximum(o, c) * 1.002, low=np.minimum(o, c) * 0.998,
                           close=c, volume=v, quote_volume=v * c, taker_buy_base=v * rng.uniform(0.4, 0.6, n)))
    df.index = pd.DatetimeIndex(pd.to_datetime(df['open_time'], unit='ms', utc=True)).as_unit('ns')
    return df


def mau(n=4000, dung=0.5, seed=0):
    """fwd ngau nhien + tin hieu dung voi xac suat 'dung' (bao moi mau)."""
    rng = np.random.default_rng(seed)
    fwd = rng.normal(0, 0.01, n)
    sig = np.where(rng.random(n) < dung, np.sign(fwd), -np.sign(fwd)).astype(np.int8)
    return sig, fwd, np.repeat([2022, 2023], n // 2), np.array((['btc_tang'] * (n // 4) + ['btc_giam'] * (n // 4)) * 2, dtype=object)


class Thuan(unittest.TestCase):
    def test_bo_chi_so_co_dinh(self):
        self.assertEqual(len(CS.CHI_SO), 18)
        self.assertEqual(len({c[0] for c in CS.CHI_SO}), 18)
        self.assertEqual({c[1] for c in CS.CHI_SO}, {k for k, _ in CS.NHOM})

    def test_nguong_bh(self):
        self.assertEqual(CS.nguong_bh([0.5, 0.6, 0.7]), 0.0)                     # khong phep thu nao qua
        self.assertAlmostEqual(CS.nguong_bh([0.001, 0.02, 0.5, 0.9], 0.10), 0.02)  # 0.02 <= 0.1 * 2/4
        self.assertEqual(CS.nguong_bh([0.04] * 100, 0.10), 0.04)

    def test_nhan(self):
        x = dict(n=500, p=0.001, hon=0.05, nua=[0.04, 0.06])
        self.assertEqual(CS.nhan(x, 0.01), 'co_gia_tri')
        self.assertEqual(CS.nhan(dict(x, hon=-0.05, nua=[-0.04, -0.06]), 0.01), 'nguoc')
        self.assertEqual(CS.nhan(dict(x, nua=[0.04, -0.01]), 0.01), 'khong')      # 2 nua khac dau
        self.assertEqual(CS.nhan(dict(x, p=0.03), 0.01), 'chua_du')               # khong qua hieu chinh nhieu phep thu
        self.assertEqual(CS.nhan(dict(x, n=99), 0.01), 'it_mau')
        self.assertEqual(CS.nhan(x, 0.0), 'chua_du')                              # nguong 0 = khong gi qua
        self.assertEqual(CS.nhan(None, 0.01), 'it_mau')

    def test_nhom_ro(self):
        nhom = dict(dao_chieu={'tat_ca': [4, 0.03, 3.1], '2022': [4, 0.01, 0.8]}, xu_huong={'tat_ca': [6, -0.02, -2.5]})
        hon, nguoc = CS.nhom_ro(nhom, 'tat_ca')
        self.assertEqual([r[0] for r in hon], ['dao_chieu'])
        self.assertEqual([r[0] for r in nguoc], ['xu_huong'])
        self.assertEqual(CS.nhom_ro(nhom, '2022'), ([], []))                     # z < 2: khong ket luan
        self.assertIn('không nhóm nào', CS._cau_nhom(nhom, '2022'))
        chung = dict(dao_chieu={'tat_ca': [48, 40, 0.03]}, xu_huong={'tat_ca': [48, 20, -0.001]}, khoi_luong={'tat_ca': [3, 3, 0.05]})
        hon, nguoc = CS.nhom_ro(chung, 'tat_ca', True)
        self.assertEqual([r[0] for r in hon], ['dao_chieu'])                     # xu_huong 28/48 kem: chua toi 2/3; khoi_luong: duoi 5 coin
        self.assertEqual(nguoc, [])


@unittest.skipIf(THIEU, 'thieu thu vien: %s' % THIEU)
class Cham(unittest.TestCase):
    def test_tin_hieu_dung_thi_co_gia_tri(self):
        x = CS.cham(*mau(4000, 0.56))
        self.assertGreater(x['hon'], 0.03)
        self.assertLess(x['p'], 1e-6)
        self.assertEqual(CS.nhan(x, 0.001), 'co_gia_tri')
        self.assertEqual(set(x['gd']), {'2022', '2023', 'btc_tang', 'btc_giam'})
        self.assertTrue(all(v[1] > 0 for v in x['gd'].values()))

    def test_tin_hieu_nguoc(self):
        x = CS.cham(*mau(4000, 0.44))
        self.assertEqual(CS.nhan(x, 0.001), 'nguoc')

    def test_ngau_nhien_khong_co_gia_tri(self):
        dem = 0
        for seed in range(40):
            x = CS.cham(*mau(2000, 0.5, seed))
            dem += CS.nhan(x, 0.001) in ('co_gia_tri', 'nguoc')
        self.assertEqual(dem, 0)

    def test_luon_bao_tang_khong_hon_doan_mo(self):
        """Thi truong tang 60% so lan: chi so luon bao tang 'dung' 60% nhung hon nen = 0 -> khong duoc goi la co gia tri."""
        rng = np.random.default_rng(1)
        fwd = np.where(rng.random(3000) < 0.6, 0.01, -0.01)
        x = CS.cham(np.ones(3000, dtype=np.int8), fwd, np.full(3000, 2022), np.full(3000, 'btc_tang', dtype=object))
        self.assertAlmostEqual(x['dung'], x['kv'], places=6)
        self.assertEqual(x['hon'], 0)
        self.assertEqual(CS.nhan(x, 0.05), 'khong')

    def test_giai_doan_dung_nen_rieng(self):
        """Chi so chi dung trong nam 2022 -> gd 2022 hon nen, gd 2023 khong."""
        s1, f1, _, _ = mau(2000, 0.60, 1)
        s2, f2, _, _ = mau(2000, 0.50, 2)
        x = CS.cham(np.r_[s1, s2], np.r_[f1, f2], np.repeat([2022, 2023], 2000), np.full(4000, None, dtype=object))
        self.assertGreater(x['gd']['2022'][1], 0.06)
        self.assertGreater(x['gd']['2022'][2], 4)
        self.assertLess(abs(x['gd']['2023'][2]), 3)
        self.assertNotIn('btc_tang', x['gd'])

    def test_khong_nhin_truoc(self):
        """Tin hieu tai nen j khong doi khi cat bo du lieu sau j."""
        kl = nen(1500, seed=5)
        tf = trend.FRAME_BY_KEY['1h']
        f = pd.Series(np.random.default_rng(2).normal(0, 1e-4, 300), index=kl.index[::5] + pd.Timedelta(hours=1))
        day = CS.tin_hieu(CS._nen_khung(kl, tf), trend.analyze(kl, tf), f)
        self.assertEqual(set(day), {c[0] for c in CS.CHI_SO})
        for m in (900, 1200):
            cat = kl.iloc[:m]
            ngan = CS.tin_hieu(CS._nen_khung(cat, tf), trend.analyze(cat, tf), f[f.index <= cat.index[-1] + pd.Timedelta(hours=1)])
            for ma in day:
                self.assertTrue((day[ma][:m] == ngan[ma]).all(), '%s nhin truoc (cat %d)' % (ma, m))
        for ma, s in day.items():
            self.assertTrue(set(np.unique(s)) <= {-1, 0, 1}, ma)

    def test_che_do_btc(self):
        n = 24 * 200
        kl = nen(n, seed=1, troi=0.0)
        kl['close'] = 100 * np.exp(np.arange(n) * 0.0002)             # tang deu ~54% / 90 ngay
        s = CS.che_do_btc(kl)
        self.assertIsNone(s.iloc[24 * 90 - 1])                         # chua du 90 ngay
        self.assertEqual(s.iloc[-1], 'btc_tang')
        self.assertEqual(s.index[0], kl.index[0] + pd.Timedelta(hours=1))   # danh theo gio DONG nen
        kl['close'] = 100.0
        self.assertEqual(CS.che_do_btc(kl).iloc[-1], 'btc_ngang')


@unittest.skipIf(THIEU, 'thieu thu vien: %s' % THIEU)
class ChayVaDoc(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from btcf.db import DB
        cls.tam = tempfile.TemporaryDirectory()
        cls.g = cls.tam.name
        os.makedirs(os.path.join(cls.g, 'data'))
        cls.db = os.path.join(cls.g, 'data', 'btc.sqlite')
        db = DB(cls.db)
        for i, s in enumerate(('BTCUSDT', 'AAUSDT')):
            db.upsert_klines(s, '1h', nen(24 * 420, seed=10 + i))
        db.upsert_klines('NGANUSDT', '1h', nen(24 * 30, seed=3))
        cls.th = CS.chay(['BTCUSDT', 'AAUSDT', 'NGANUSDT'], cls.g, cls.db, in_ra=lambda *a: None)

    @classmethod
    def tearDownClass(cls):
        cls.tam.cleanup()

    def test_ket_qua(self):
        th = self.th
        self.assertEqual([c['coin'] for c in th['coin']], ['AAUSDT', 'BTCUSDT'])          # coin thieu lich su bi bo qua
        self.assertEqual(sum(th['dem'].values()), sum(len(k[nk]['cs']) for c in ('AAUSDT', 'BTCUSDT')
                                                      for k in CS.doc_coin(self.g, c)['khung'].values() for nk in ('N1', 'Ne') if nk in k))
        self.assertEqual(th['dem']['co_gia_tri'] + th['dem']['nguoc'], 0)                  # gia ngau nhien: khong chi so nao duoc khen / che
        d = CS.doc_coin(self.g, 'BTCUSDT')
        self.assertIn('1h', d['khung'])
        self.assertIn('1d', d['khung'])
        self.assertNotIn('1w', d['khung'])                                                 # 60 nen tuan: khong du
        t = d['khung']['1h']['N1']
        self.assertEqual(t['N'], 1)
        self.assertAlmostEqual(t['nen_tang'] + t['nen_giam'], 1, places=2)
        self.assertEqual(set(t['cs']) | {'funding'}, {c[0] for c in CS.CHI_SO})            # khong co funding trong CSDL gia lap
        self.assertIn('btc_ngang', th['giai_doan'])
        self.assertIn('không phải khuyến nghị', th['ghi_chu'])

    def test_hien_tai_va_moi_gio(self):
        h = CS.doc_hien_tai(self.g)
        self.assertEqual(set(h['coin']), {'AAUSDT', 'BTCUSDT'})
        cs = h['coin']['BTCUSDT']['1h']['cs']
        self.assertTrue(all(v in (-1, 0, 1) for v in cs.values()))
        os.remove(os.path.join(self.g, 'reports', 'chi_so', 'hien_tai.json'))
        CS.moi_gio(self.g, self.db)
        self.assertIsNotNone(CS.doc_hien_tai(self.g))
        CS.moi_gio(os.path.join(self.g, 'khong-co'), self.db)                              # chua co ket qua: khong lam gi, khong nem loi

    def test_van_ban_va_bot(self):
        import lavita_bot_telegram as BOT
        for t in (BOT.tra_loi('/chiso', self.g), BOT.tra_loi('/chiso btc', self.g), BOT.tra_loi('/chiso aa 4h', self.g)):
            self.assertIn('không phải khuyến nghị', t)
            self.assertLess(len(t), 3500)
            for cam in ('nên mua', 'nên bán'):
                self.assertNotIn(cam, t.lower())
        self.assertIn('KHUNG 1 NGÀY', BOT.tra_loi('/chiso', self.g))
        self.assertIn('Không chỉ số nào hơn đoán mò', BOT.tra_loi('/chiso btc', self.g))
        self.assertIn('khung 4 giờ', BOT.tra_loi('/chiso btc 4h', self.g))
        self.assertIn('Chưa có kết quả đo chỉ số cho XYZ', BOT.tra_loi('/chiso xyz', self.g))
        self.assertIn('Không có khung', BOT.tra_loi('/chiso btc 3h', self.g))
        self.assertIn('/chiso', BOT.TRO_GIUP)
        with tempfile.TemporaryDirectory() as g2:
            self.assertIn('Chưa có kết quả', BOT.tra_loi('/chiso', g2))

    def test_trang(self):
        import trang_chi_so as TC
        import xu_huong as XH
        self.assertEqual(TC.TRANG['ma'], 'chi-so')
        self.assertIn('id="p-chi-so"', TC.TRANG['html'])
        self.assertEqual(set(TC.TRANG['post']), {'chay'})
        XH._gan_mac_dinh()
        cu = XH._G['goc']
        try:
            XH._G['goc'] = self.g
            d = TC.tt(dict(coin='aausdt', khung='4h', tam='Ne'))
            self.assertTrue(d['co'] and d['co_khung'])
            self.assertEqual((d['coin'], d['khung'], d['tam']), ('AAUSDT', '4h', 'Ne'))
            self.assertEqual(d['N'], trend.FRAME_BY_KEY['4h'].eval_bars)
            self.assertTrue(all(x['nhan'] in CS.NHAN and x['dang'] in (-1, 0, 1) for x in d['bang']))
            self.assertTrue(d['nhan_dinh'])
            d = TC.tt(dict(coin='KHONGCO', khung='zz'))                                    # tham so la -> mac dinh
            self.assertEqual(d['khung'], '1d')
            self.assertFalse(TC.tt(dict(coin='BTCUSDT', khung='1w'))['co_khung'])
            XH._G['goc'] = os.path.join(self.g, 'khong-co')
            self.assertFalse(TC.tt()['co'])
        finally:
            XH._G['goc'] = cu


if __name__ == '__main__':
    unittest.main()
