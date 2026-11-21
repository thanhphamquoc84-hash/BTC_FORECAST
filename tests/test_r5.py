# -*- coding: utf-8 -*-
"""R5 - thu nghiem HAR-RV + hieu chuan chung: khong nhin truoc, cham dung, ket luan theo quy tac champion / challenger. Du lieu gia lap."""
import os, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
try:
    import numpy as np
    import pandas as pd
    import lavita_r5_thu_nghiem as R
    THIEU = None
except ImportError as e:
    THIEU = str(e)

GIO = 3600000


def gia(n, seed, vol=0.01):
    """Buoc ngau nhien co bien dong thay doi theo cum (de HAR / GARCH co cai de hoc)."""
    rng = np.random.default_rng(seed)
    s = vol * (1 + 0.6 * np.sin(np.arange(n) / 700.0))
    return pd.DataFrame(dict(t=np.arange(n, dtype=np.int64) * GIO, c=100 * np.exp(np.cumsum(rng.normal(0, 1, n) * s))))


@unittest.skipIf(THIEU, 'thieu thu vien: %s' % THIEU)
class Har(unittest.TestCase):
    def setUp(self):
        r = np.diff(np.log(gia(6000, 1)['c'].to_numpy()), prepend=np.log(100.0))
        self.cum = np.cumsum(r ** 2)

    def test_dac_trung_chi_dung_qua_khu(self):
        i = np.array([2000, 3000])
        a = R.dac_trung_har(self.cum, i)
        cum2 = self.cum.copy()
        cum2[3001:] += 5.0                                         # doi tuong lai
        b = R.dac_trung_har(cum2, i)
        self.assertTrue(np.allclose(a, b))
        self.assertEqual(a.shape, (2, 4))

    def test_hoc_chi_dung_mau_da_den_han(self):
        b1, _ = R.hoc_har(self.cum, 3000, 24)
        cum2 = self.cum.copy()
        cum2[3001:] *= 9.0
        b2, _ = R.hoc_har(cum2, 3000, 24)
        self.assertTrue(np.allclose(b1, b2))                       # du lieu sau moc hoc khong anh huong he so
        self.assertIsNone(R.hoc_har(self.cum, 800, 24))            # qua it mau

    def test_sigma_bam_theo_bien_dong(self):
        idx = np.arange(1500, 5900, 24)
        sig = R.sigma_har(self.cum, idx, 24)
        thuc = np.sqrt(self.cum[idx + 24] - self.cum[idx])
        ok = np.isfinite(sig)
        self.assertGreater(ok.mean(), 0.75)                     # cac moc dau chua du mau de hoc
        self.assertGreater(np.corrcoef(sig[ok], thuc[ok])[0, 1], 0.5)
        self.assertAlmostEqual(float(np.median(sig[ok] / thuc[ok])), 1.0, delta=0.35)


@unittest.skipIf(THIEU, 'thieu thu vien: %s' % THIEU)
class Cham(unittest.TestCase):
    def _bang(self, n_coin=3, n=600, lech=1.0):
        """Bang gia lap: sigma dung = 0.02, y ~ N(0, 0.02); 'har' co sigma dung, 'garch' bi lech he so."""
        ra = {}
        for k in range(n_coin):
            rng = np.random.default_rng(k)
            ra['C%dUSDT' % k] = pd.DataFrame(dict(t=np.arange(n, dtype=np.int64) * 24 * GIO, y=rng.normal(0, 0.02, n),
                                                  garch=np.full(n, 0.02 * lech), har=np.full(n, 0.02)))
        return ra

    def test_trung_dung_ty_le_va_cau_truc(self):
        kq = R.cham(self._bang(), '1d')
        g = kq['TAT_CA']
        for b in R.BIEN_THE:
            self.assertAlmostEqual(g[b]['hit70'], 0.70, delta=0.06)
            self.assertAlmostEqual(g[b]['hit90'], 0.90, delta=0.05)
        ns = {kq['C0USDT'][b]['n'] for b in R.BIEN_THE}
        self.assertEqual(len(ns), 1)                               # 4 bien the cham tren CUNG tap moc
        self.assertGreater(ns.pop(), 300)

    def test_hieu_chuan_bu_duoc_sigma_lech(self):
        """sigma lech 2 lan nhung phan vi z hoc tu qua khu bu lai -> van trung dung ty le (ban chat cua cach lam nen)."""
        g = R.cham(self._bang(lech=2.0), '1d')['TAT_CA']
        self.assertAlmostEqual(g['garch_rieng']['hit70'], 0.70, delta=0.06)
        self.assertAlmostEqual(g['garch_rieng']['is70'], g['har_rieng']['is70'], delta=0.004)

    def test_khong_nhin_truoc_trong_hieu_chuan(self):
        """Doi y cua 100 moc cuoi khong lam doi ket qua cham cac moc truoc do."""
        a = self._bang(n_coin=2)
        b = {s: d.copy() for s, d in a.items()}
        for d in b.values():
            d.loc[d.index[-100:], 'y'] *= 50
        cat = lambda bang: {s: d.iloc[:-130] for s, d in bang.items()}       # noqa: E731
        ka, kb = R.cham(cat(a), '1d'), R.cham(cat(b), '1d')
        self.assertEqual(ka, kb)

    def test_ket_luan(self):
        tot = dict(n=500, hit70=0.70, hit90=0.90, is70=0.10, is90=0.15)
        kem = dict(n=500, hit70=0.60, hit90=0.80, is70=0.12, is90=0.18)
        kq = {'1d': {'AUSDT': dict(garch_rieng=kem, garch_chung=tot, har_rieng=kem, har_chung=tot),
                     'TAT_CA': dict(garch_rieng=kem, garch_chung=tot, har_rieng=kem, har_chung=tot)}}
        kl = R.ket_luan(kq)['1d']
        self.assertTrue(kl['garch_chung']['gop_thang'])
        self.assertEqual((kl['garch_chung']['coin_thang'], kl['garch_chung']['so_coin']), (1, 1))
        self.assertFalse(kl['har_rieng']['gop_thang'])             # bang champion -> khong thang
        self.assertAlmostEqual(kl['har_chung']['is_ty'], 0.25 / 0.30)


@unittest.skipIf(THIEU, 'thieu thu vien: %s' % THIEU)
class DauCuoi(unittest.TestCase):
    def test_chay_tren_csdl_tam(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as g:
            os.makedirs(os.path.join(g, 'data'))
            p = os.path.join(g, 'data', 'btc.sqlite')
            c = sqlite3.connect(p)
            c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, close REAL)')
            for s, seed, n in (('AAUSDT', 1, 15000), ('BBUSDT', 2, 15000), ('MOIUSDT', 3, 3000)):
                d = gia(n, seed)
                c.executemany('INSERT INTO klines VALUES (?,?,?,?)', [(s, '1h', int(t), float(v)) for t, v in zip(d['t'], d['c'])])
            c.commit()
            c.close()
            d = R.chay(['AAUSDT', 'BBUSDT', 'MOIUSDT', 'KHONGUSDT'], goc=g, ngay=200, in_ra=lambda *a: None)
            self.assertEqual(d['thieu'], ['MOIUSDT', 'KHONGUSDT'])
            self.assertIn('1d', d['khung'])
            self.assertEqual(set(d['ket_luan']['1d']), {'garch_chung', 'har_rieng', 'har_chung'})
            self.assertTrue(os.path.isfile(os.path.join(g, 'reports', 'r5', 'ket_qua.json')))
            self.assertIn('Chỉ thay mô hình đang chạy khi', d['ghi_chu'])


if __name__ == '__main__':
    unittest.main()
