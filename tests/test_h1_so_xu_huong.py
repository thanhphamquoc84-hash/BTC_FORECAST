# -*- coding: utf-8 -*-
"""H1 - so cac cach tinh xu huong: cac cach khong nhin truoc, cham dung tren chuoi biet truoc, phep do nhan ra tin hieu that / tin hieu ngau nhien."""
import os, sys, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
import numpy as np
import pandas as pd
from lavita.nghien_cuu import lavita_so_xu_huong as SX
from btcf import trend


def nen(c, bat_dau='2022-01-01'):
    c = np.asarray(c, float)
    i = pd.date_range(bat_dau, periods=len(c), freq='1h')
    return pd.DataFrame(dict(open=c, high=c * 1.002, low=c * 0.998, close=c, volume=1.0), index=i)


class CachTinh(unittest.TestCase):
    def test_chuoi_tang_deu_va_giam_deu(self):
        len_ = 100 * np.exp(np.arange(400) * 0.004)
        for c, dau in ((len_, 1), (len_[::-1].copy(), -1)):
            h, l = c * 1.002, c * 0.998
            self.assertEqual(SX.ma50(c)[-1], dau)
            self.assertEqual(SX.ma20_50(c)[-1], dau)
            self.assertEqual(SX.adx(h, l, c)[-1], dau)
            self.assertEqual(SX.donchian(h, l, c)[-1], dau)

    def test_di_ngang_adx_khong_ro(self):
        r = np.random.default_rng(1)
        c = 100 * np.exp(np.cumsum(r.normal(0, 0.0005, 600)) * 0 + r.normal(0, 0.001, 600))
        self.assertEqual(SX.adx(c * 1.002, c * 0.998, c)[-1], 0)

    def test_khong_nhin_truoc(self):
        r = np.random.default_rng(2)
        c = 100 * np.exp(np.cumsum(r.normal(0, 0.01, 700)))
        h, l = c * 1.004, c * 0.996
        day = dict(ma50=SX.ma50(c), ma20_50=SX.ma20_50(c), adx=SX.adx(h, l, c), donchian=SX.donchian(h, l, c))
        for cat in (300, 455, 620):
            ngan = dict(ma50=SX.ma50(c[:cat]), ma20_50=SX.ma20_50(c[:cat]), adx=SX.adx(h[:cat], l[:cat], c[:cat]), donchian=SX.donchian(h[:cat], l[:cat], c[:cat]))
            for k in day:
                self.assertTrue((day[k][:cat] == ngan[k]).all(), k)

    def test_trang_thai_du_7_cach(self):
        r = np.random.default_rng(3)
        kl = nen(100 * np.exp(np.cumsum(r.normal(0, 0.006, 3000))))
        a, st = SX.trang_thai(kl, trend.FRAME_BY_KEY['4h'])
        self.assertEqual(sorted(st), sorted(m for m, _ in SX.CACH))
        for v in st.values():
            self.assertEqual(len(v), len(a))
            self.assertTrue(set(np.unique(v)) <= {-1, 0, 1})


class PhepDo(unittest.TestCase):
    def test_du_bao_tin_hieu_that_va_ngau_nhien(self):
        r = np.random.default_rng(4)
        n = 6000
        s = np.repeat(r.choice([-1, 1], n // 20), 20)
        that = np.r_[0.0, s[:-1] * 0.002] + r.normal(0, 0.004, n)         # gia di theo trang thai nen truoc
        c = 100 * np.exp(np.cumsum(that))
        kiem = np.arange(n) >= n // 2
        d = SX.do_du_bao(c, s, 5, kiem)['kiem']
        self.assertGreater(d['sau_tang'], d['sau_giam'])
        self.assertGreater(d['diem'].mean(), 0)
        ngau = r.choice([-1, 0, 1], n)
        d2 = SX.do_du_bao(c, ngau, 5, kiem)['kiem']
        self.assertLess(abs(d2['diem'].mean()), d['diem'].mean() / 3)

    def test_mau_khong_chong_lan_va_chia_hoc_kiem(self):
        c = 100 * np.exp(np.arange(1000) * 0.001)
        kiem = np.arange(1000) >= 600
        d = SX.do_du_bao(c, np.ones(1000, int), 10, kiem)
        self.assertEqual(d['hoc']['n'], 60)
        self.assertEqual(d['kiem']['n'], 39)
        self.assertAlmostEqual(d['kiem']['sau_tang'], 0.01, 6)

    def test_mo_ta_tru_phi_va_dung_ngoai(self):
        c = np.r_[np.full(100, 100.0), 100 * np.exp(np.arange(1, 101) * 0.01), np.full(100, 100 * np.exp(1.0))]
        s = np.r_[np.zeros(99, int), np.ones(101, int), np.zeros(100, int)]      # vao dung luc gia bat dau len, ra khi het len
        m = SX.do_mo_ta(c, s, np.ones(300, bool), 300)
        self.assertAlmostEqual(m['theo'] * m['nam'], 1.0 - 2 * SX.PHI, 6)   # an tron doan len, tru 2 lan phi
        self.assertAlmostEqual(m['suot'] * m['nam'], 1.0, 6)
        self.assertEqual(round(m['doi'] * m['nam']), 2)
        kh = SX.do_mo_ta(c, np.zeros(300, int), np.ones(300, bool), 300)
        self.assertEqual(kh['theo'], 0.0)                                     # khong bao gio TANG -> dung ngoai, loi 0

    def test_tong_hop_dat_khi_tin_hieu_that(self):
        r = np.random.default_rng(5)
        kq = {}
        for k in range(6):
            n = 24 * 900
            s = np.repeat(r.choice([-1, 1], n // 48), 48)
            c = 100 * np.exp(np.cumsum(np.r_[0.0, s[:-1] * 0.001] + r.normal(0, 0.004, n)))
            thang = (np.arange(n) // 720).astype(int)
            kiem = np.arange(n) >= n // 2
            o = {}
            for ma, _ in SX.CACH:
                ss = s if ma == 'hien_tai' else r.choice([-1, 0, 1], n)
                x = dict(mt=SX.do_mo_ta(c, ss, kiem, 8766))
                for nk, N in (('db1', 1), ('dbe', 24)):
                    d = SX.do_du_bao(c, ss, N, kiem)
                    for ph in ('hoc', 'kiem'):
                        d[ph]['thang'] = thang[d[ph].pop('vt')]
                    x[nk] = d
                o[ma] = x
            kq['C%d' % k] = {'1h': o}
        th = SX.tong_hop(kq, ('1h',))['1h']
        self.assertTrue(th['hien_tai']['dbe']['dat'])
        self.assertFalse(th['adx']['dbe']['dat'])
        self.assertEqual(th['hien_tai']['so_coin'], 6)


if __name__ == '__main__':
    unittest.main()
