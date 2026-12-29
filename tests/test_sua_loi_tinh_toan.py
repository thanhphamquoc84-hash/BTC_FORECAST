# -*- coding: utf-8 -*-
"""Kiem thu 4 loi tinh toan da sua (29/12/2026):
  1. Ro Long/Short: backtest giu co dinh so luong + funding; walk-forward KHONG nhin tuong lai.
  2. EMA 200: moi bang SMA, can du n nen.
  3-4. Mau nen: moc so sanh moi nen + ty le thang SAU phi.
Du lieu gia lap - khong doc CSDL that."""
import math, os, sys, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))

import trang_ro_long_short as RLS  # noqa: E402
import trang_khang_cu_ho_tro as KC  # noqa: E402
import mau_hinh_nen as MH  # noqa: E402

H = 3600000


def panel_gia(so_gio=2000, them=None):
    ts = [1735689600000 + i * H for i in range(so_gio)]
    pn = {'BTCUSDT': {t: 50000.0 * (1 + 0.05 * math.sin(i / 50.0)) for i, t in enumerate(ts)}}
    for k, (b, xu) in enumerate([(1.2, 0.0004), (0.9, 0.0002), (1.1, -0.0003), (1.3, -0.0001), (1.0, 0.0001), (0.8, -0.0002)]):
        sym = 'C%dUSDT' % k
        pn[sym] = {}
        g = 10.0
        for i, t in enumerate(ts):
            rb = math.log(pn['BTCUSDT'][t] / pn['BTCUSDT'][ts[i - 1]]) if i else 0.0
            g *= math.exp(b * rb + xu + 0.004 * math.sin(i * (k + 2) * 0.7))
            pn[sym][t] = g
    if them:
        them(pn, ts)
    return pn, ts


class TestRoLongShort(unittest.TestCase):
    def test_giu_co_dinh_tinh_dung_lai_lo(self):
        ts = [0, H, 2 * H]
        pn = {'A': {0: 100.0, H: 110.0, 2 * H: 120.0}, 'B': {0: 50.0, H: 50.0, 2 * H: 40.0}}
        eq, fr = RLS._giu_co_dinh([('A', 1, 100.0), ('B', -1, 100.0)], pn, {}, ts, 1000.0)
        # Long A: 1 coin, +20 ; Short B: 2 coin, +20 -> 1040 (khong can lai ty trong)
        self.assertEqual(eq, [1000.0, 1010.0, 1040.0])
        self.assertEqual(fr, 0.0)

    def test_funding_long_tra_short_nhan(self):
        ts = [0, H]
        pn = {'A': {0: 100.0, H: 100.0}}
        eq, fr = RLS._giu_co_dinh([('A', 1, 1000.0)], pn, {'A': {H: 0.001}}, ts, 1000.0)
        self.assertAlmostEqual(fr, 1.0)              # Long 1000$ x 0,1% = tra 1$
        self.assertAlmostEqual(eq[-1], 999.0)
        eq, fr = RLS._giu_co_dinh([('A', -1, 1000.0)], pn, {'A': {H: 0.001}}, ts, 1000.0)
        self.assertAlmostEqual(eq[-1], 1001.0)       # Short duoc nhan

    def test_chi_so_khong_nhin_tuong_lai(self):
        pn, ts = panel_gia()
        e = 1200
        a = RLS.tinh_chi_so(pn, ts, e)
        # Lam hong toan bo gia SAU moc e -> chi so tai e khong doi
        for sym in pn:
            for t in ts[e + 1:]:
                pn[sym][t] *= 3.0
        b = RLS.tinh_chi_so(pn, ts, e)
        self.assertEqual(a, b)

    def test_walk_forward_khong_nhin_tuong_lai(self):
        pn, ts = panel_gia()
        goi = []
        goc = RLS.tinh_chi_so

        def ghi(panel, ts_all, e, rs_csv=None):
            goi.append(e)
            return goc(panel, ts_all, e, rs_csv)
        RLS.tinh_chi_so = ghi
        try:
            w = RLS.walk_forward(pn, {}, so_moi_chan=2, ky_bt='90d', buoc_gio=168)
        finally:
            RLS.tinh_chi_so = goc
        self.assertTrue(w['du'], w)
        self.assertGreaterEqual(min(goi), 720)                 # luon co >= 30 ngay truoc moc
        self.assertEqual(goi, sorted(goi))
        self.assertTrue(all(b - a == 168 for a, b in zip(goi, goi[1:])))
        self.assertEqual(w['so_ky'], len(goi))
        self.assertGreater(w['phi_pt'], 0)                     # co tru phi doi ro

    def test_backtest_ro_canh_bao_trong_mau(self):
        pn, ts = panel_gia()
        stats = RLS.tinh_chi_so(pn, ts, len(ts) - 1)
        ro = RLS.de_xuat_ro(stats, so_moi_chan=2)
        mp = RLS.mo_phong_va_backtest(ro, pn, stats, ky_bt='30d', funding={})
        self.assertTrue(mp['backtest']['du'])
        self.assertTrue(mp['backtest']['trong_mau'])
        self.assertIn('TRONG MẪU', mp['backtest']['canh_bao'])
        self.assertIn('funding_pt', mp['backtest'])


class TestEma(unittest.TestCase):
    def test_moi_bang_sma(self):
        self.assertIsNone(KC._ema([1.0] * 199, 200))
        self.assertAlmostEqual(KC._ema([float(i) for i in range(1, 201)], 200), 100.5)   # dung 200 gia = SMA
        v = [float(i) for i in range(1, 22)]                 # 20 gia dau SMA = 10.5, roi 1 buoc
        k = 2 / 21.0
        self.assertAlmostEqual(KC._ema(v, 20), 21 * k + 10.5 * (1 - k))
        self.assertEqual(KC.SO_NEN, 600)


class TestMauNen(unittest.TestCase):
    def nen(self, gia):
        return [{'t': i * H, 'o': g, 'h': g, 'l': g, 'c': g} for i, g in enumerate(gia)]

    def test_moc_moi_nen_sau_phi(self):
        nen = self.nen([100.0 * 1.001 ** i for i in range(50)])      # tang 0,1%/nen < phi 0,12% x? -> giu 4 nen ~0,3%
        m = MH.moc_moi_nen(nen, giu=4, phi=0.0012, huong=1)
        self.assertEqual(m['win'], 100.0)                            # 0,3% > 0,12%
        self.assertAlmostEqual(m['raw'], round((1.001 ** 3 - 1) * 100, 3), places=3)
        s = MH.moc_moi_nen(nen, giu=4, phi=0.0012, huong=-1)
        self.assertEqual(s['win'], 0.0)
        self.assertLess(s['net'], 0)
        y = MH.moc_moi_nen(nen, giu=4, phi=0.0012, huong=1, loc=lambda t: t < 10 * H)
        self.assertEqual(y['n'], 9)

    def test_thang_sau_phi_khac_truoc_phi(self):
        nen = self.nen([100.0 * 1.0002 ** i for i in range(60)])     # tang rat nhe: thang truoc phi nhung thua sau phi
        tk = MH.thong_ke(nen, giu=4, phi=0.0012)
        m = tk['_moi_nen']
        self.assertEqual(m['tang'], 1.0)
        self.assertEqual(m['tang_sau_phi'], 0.0)
        moc = MH.moc_tu_thong_ke(m, 1, 0.0012)
        self.assertEqual(moc['win'], 0.0)
        self.assertLess(moc['net'], 0)
        self.assertIsNone(MH.moc_tu_thong_ke({'n': 5, 'tb': 0.001, 'tang': 0.6}, 1)['win'])   # JSON cu


if __name__ == '__main__':
    unittest.main()
