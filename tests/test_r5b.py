# -*- coding: utf-8 -*-
"""R5b - HAR-RV trong mo hinh that (tuy chon cfg.sigma_kieu = 'har'): khong nhin truoc, mac dinh van la GARCH, mo hinh cu van doc duoc."""
import os, sys, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
try:
    import numpy as np
    import pandas as pd
    from btcf import models as M
    from btcf.config import Config
    THIEU = None
except ImportError as e:
    THIEU = str(e)


def bang(n=6000, seed=1):
    rng = np.random.default_rng(seed)
    s = 0.01 * (1 + 0.6 * np.sin(np.arange(n) / 700.0))
    r = rng.normal(0, 1, n) * s
    idx = pd.date_range('2024-01-01', periods=n, freq='h', tz='UTC')
    return pd.DataFrame(dict(r1=r, close=100 * np.exp(np.cumsum(r)), dvol=np.nan), index=idx)


G = dict(mu=0.0, omega=0.02, alpha=0.05, beta=0.93, nu=6.0)


@unittest.skipIf(THIEU, 'thieu thu vien: %s' % THIEU)
class HarMoHinh(unittest.TestCase):
    def setUp(self):
        self.f = bang()

    def test_hoc_khong_nhin_truoc(self):
        a = M.fit_har(self.f['r1'], 24, 3000)
        r2 = self.f['r1'].copy()
        r2.iloc[3000:] *= 9
        self.assertEqual(a, M.fit_har(r2, 24, 3000))               # du lieu tu moc hoc tro di khong anh huong he so
        self.assertIsNone(M.fit_har(self.f['r1'], 24, 900))

    def test_du_bao_chi_dung_qua_khu(self):
        har = M.fit_har(self.f['r1'], 24, 3000)
        v = M.har_h_var(self.f['r1'], har, 24)
        r2 = self.f['r1'].copy()
        r2.iloc[4001:] *= 9
        v2 = M.har_h_var(r2, har, 24)
        self.assertTrue(np.allclose(v.iloc[720:4001], v2.iloc[720:4001]))
        self.assertTrue(v.iloc[:720].isna().all())

    def test_sigma_bam_bien_dong(self):
        har = M.fit_har(self.f['r1'], 24, 3000)
        sig = M.sigma_h(self.f, G, 24, Config(), har)
        self.assertTrue(np.isfinite(sig).all())                    # 720 dong dau lui ve GARCH
        i = np.arange(3000, 5900, 24)
        cum = np.cumsum(self.f['r1'].to_numpy() ** 2)
        thuc = np.sqrt(cum[i + 24] - cum[i])
        self.assertGreater(np.corrcoef(sig.to_numpy()[i], thuc)[0, 1], 0.5)
        self.assertAlmostEqual(float(np.median(sig.to_numpy()[i] / thuc)), 1.0, delta=0.3)

    def test_mac_dinh_la_garch_va_mo_hinh_cu(self):
        self.assertEqual(Config().sigma_kieu, 'garch')
        cu = M.sigma_h(self.f, G, 24, Config())
        goc = M.base_sigma(self.f, M.garch_h_var(M.garch_next_var(self.f['r1'], G), G, 24), 24, Config())
        self.assertTrue(np.allclose(cu, goc))

        class Cu:                                                   # mo hinh luu truoc R5b: khong co thuoc tinh har
            garch, h = G, 24
        self.assertAlmostEqual(M.sigma_cuoi(Cu(), self.f, Config()), float(M.sigma_h(self.f.iloc[-5000:], G, 24, Config()).iloc[-1]))

        class Moi(Cu):
            har = M.fit_har(self.f['r1'], 24, 3000)
        self.assertNotAlmostEqual(M.sigma_cuoi(Moi(), self.f, Config()), M.sigma_cuoi(Cu(), self.f, Config()), places=6)


@unittest.skipIf(THIEU, 'thieu thu vien: %s' % THIEU)
class TichHop(unittest.TestCase):
    """lavita_r5_tich_hop: lop phu hieu chuan chung tren CSV kiem dinh lui (du lieu gia lap)."""
    def _csv(self, g, thu_muc, he_so=1.0, n=400):
        import os
        os.makedirs(thu_muc, exist_ok=True)
        for k in range(3):
            rng = np.random.default_rng(k)
            t = np.arange(n, dtype=np.int64) * 86400000
            y = np.exp(rng.normal(0, 0.02, n)) * 100
            q = {c: 100 * np.exp(z * 0.02 * he_so) for c, z in zip(['q05', 'q15', 'q50', 'q85', 'q95'], [-1.645, -1.036, 0, 1.036, 1.645])}
            pd.DataFrame(dict(symbol='C%dUSDT' % k, khung='1d', t=t, y=y, gia=100.0, sigma=0.02, mo_hinh='ml', **q)).to_csv(
                os.path.join(thu_muc, 'kiem_dinh_lui_C%dUSDT.csv' % k), index=False)

    def test_phu_khong_nhin_truoc_va_sua_vung_hep(self):
        import tempfile, os
        import lavita_r5_tich_hop as T
        with tempfile.TemporaryDirectory() as g:
            self._csv(g, os.path.join(g, 'reports'), he_so=0.6)                 # mo hinh co vung QUA HEP
            d = T.doc(os.path.join(g, 'reports'))
            p = T.phu(d, '1d')
            d2 = d.copy()
            d2.loc[d2['t'] >= 300 * 86400000, 'y'] *= 3                         # doi tuong lai
            p2 = T.phu(d2, '1d')
            k = p['t'] < 300 * 86400000
            self.assertTrue(np.allclose(p.loc[k, 'c05'], p2.loc[k, 'c05'], equal_nan=True))
            self.assertTrue(np.allclose(p.loc[k, 'g95'], p2.loc[k, 'g95'], equal_nan=True))
            self.assertTrue(p.loc[p['t'] < 30 * 86400000, 'c05'].isna().all())    # chua co du bao den han -> khong phu
            r = T.so(p, dict(phan_vi_chung=['c05', 'c15', 'c85', 'c95']))['phan_vi_chung']
            self.assertLess(abs(r['challenger']['hit70'] - 0.70), abs(r['champion']['hit70'] - 0.70))
            self.assertTrue(r['gop_thang'])                                       # vung hep ro -> hieu chuan thang

    def test_so_har_cung_moc(self):
        import tempfile, os
        import lavita_r5_tich_hop as T
        with tempfile.TemporaryDirectory() as g:
            rp = os.path.join(g, 'reports')
            self._csv(g, os.path.join(rp, 'r5b', 'garch'), he_so=1.0)
            self._csv(g, os.path.join(rp, 'r5b', 'har'), he_so=1.0, n=350)
            self._csv(g, rp)
            kq = T.chay(g, in_ra=lambda *a: None)
            x = kq['har']['1d']['har']
            self.assertEqual(x['challenger']['n'], 3 * 350)                       # chi cham moc co o CA HAI
            self.assertFalse(x['gop_thang'])                                      # giong het champion -> khong thang
            self.assertTrue(os.path.isfile(os.path.join(rp, 'r5b', 'ket_qua.json')))


if __name__ == '__main__':
    unittest.main()
