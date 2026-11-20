# -*- coding: utf-8 -*-
"""Kiem thu P2 (du bao chinh xac hon) bang du lieu gia - khong mang, khong CSDL that:
hieu chuan vung thich nghi (khong nhin truoc, dua vung qua hep ve dung ty le), dac trung phai sinh nhieu nam (khong nhin truoc),
mo hinh huong walk-forward (khong nhin truoc), champion/challenger (quy tac + so phien ban + luu ban cu).
Can pandas/numpy/scikit-learn (chay bang .venv\\Scripts\\python.exe -m unittest tests.test_p2_chinh_xac); thieu thi bo qua.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
try:
    import numpy as np
    import pandas as pd
    CO_PD = True
except ImportError:                     # Python LAVITA khong co pandas
    CO_PD = False

H = 3_600_000


def _bang(n=1500, h=24, rong=0.5, seed=1, buoc=24):
    """Bang kiem dinh lui gia: z ~ N(0,1) nhung mo hinh cho vung qua hep (+-rong) -> trung it."""
    rng = np.random.default_rng(seed)
    t = 1_700_000_000_000 + np.arange(n) * buoc * H
    z = rng.standard_normal(n)
    sig = np.full(n, 0.02)
    gia = np.full(n, 100.0)
    zq = np.array([-1.6449, -1.0364, 0, 1.0364, 1.6449]) * rong
    d = pd.DataFrame(dict(symbol='BTCUSDT', khung='1d', t=t, gia=gia, sigma=sig, y=gia * np.exp(z * sig)))
    for c, v in zip(['q05', 'q15', 'q50', 'q85', 'q95'], zq):
        d[c] = gia * np.exp(v * sig)
    return d


@unittest.skipUnless(CO_PD, 'can pandas')
class HieuChuan(unittest.TestCase):
    def test_dua_vung_hep_ve_dung_ty_le(self):
        from btcf.hieu_chuan import hieu_chuan_lui
        d = _bang()
        a = hieu_chuan_lui(d, 24, cua_so_ngay=365, gop_coin=True, n_toi_thieu=30)
        a = a[a.n_hc >= 30]
        y = np.log(a.y / a.gia)
        h70 = np.mean((np.log(a.a15 / a.gia) <= y) & (y <= np.log(a.a85 / a.gia)))
        h90 = np.mean((np.log(a.a05 / a.gia) <= y) & (y <= np.log(a.a95 / a.gia)))
        goc90 = np.mean((np.log(d.q05 / d.gia) <= np.log(d.y / d.gia)) & (np.log(d.y / d.gia) <= np.log(d.q95 / d.gia)))
        self.assertLess(goc90, 0.75)
        self.assertAlmostEqual(h70, 0.70, delta=0.05)
        self.assertAlmostEqual(h90, 0.90, delta=0.04)

    def test_khong_nhin_truoc(self):
        from btcf.hieu_chuan import hieu_chuan_lui
        d = _bang(n=400)
        x = int(d.t.iloc[300])
        d2 = d.copy()
        d2.loc[d2.t >= x - 24 * H, 'y'] *= 3          # sua ket qua cua cac du bao den han SAU moc x
        a = hieu_chuan_lui(d, 24, cua_so_ngay=180).set_index('t')
        b = hieu_chuan_lui(d2, 24, cua_so_ngay=180).set_index('t')
        truoc = a.index[a.index < x]
        self.assertTrue(np.allclose(a.loc[truoc, ['a05', 'a95', 'delta90']].values, b.loc[truoc, ['a05', 'a95', 'delta90']].values))
        sau = a.index[a.index > x + 30 * 24 * H]
        self.assertFalse(np.allclose(a.loc[sau, 'delta90'].values, b.loc[sau, 'delta90'].values))

    def test_giu_thu_tu_phan_vi(self):
        from btcf.hieu_chuan import ap_dung
        q = ap_dung(np.array([-1.0, -0.5, 0.1, 0.6, 1.2]), {'70': -2.0, '90': -3.0})   # thu qua muc
        self.assertTrue(np.all(np.diff(q) >= 0))
        self.assertEqual(q[2], 0.1)

    def test_chua_du_mau_giu_nguyen(self):
        from btcf.hieu_chuan import delta_hien_tai
        d = _bang(n=10)
        self.assertEqual(delta_hien_tai(d, 24, int(d.t.iloc[-1]))['90'], 0.0)


class _DBGia:
    def __init__(self, s):
        self.s = s

    def load_series(self, name):
        return self.s.get(name.split(':')[1], pd.Series(dtype=float))


@unittest.skipUnless(CO_PD, 'can pandas')
class DacTrungPhaiSinh(unittest.TestCase):
    def test_khong_nhin_truoc(self):
        from btcf.features_p2 import them_dac_trung_arc
        idx = pd.date_range('2024-01-01', periods=3000, freq='h', tz='UTC').as_unit('ns')
        rng = np.random.default_rng(3)
        ser = {k: pd.Series(np.exp(rng.standard_normal(3000) * 0.01).cumprod() * 100, index=idx)
               for k in ('oi_usd_arc', 'taker_ratio_arc', 'ls_ratio_arc', 'top_ls_arc')}
        df = pd.DataFrame({'close': 1.0, 'funding': rng.standard_normal(3000) * 1e-4}, index=idx)
        a = them_dac_trung_arc(df, _DBGia(ser), 'BTCUSDT')
        ser2 = {k: v.copy() for k, v in ser.items()}
        for v in ser2.values():
            v.iloc[2500:] *= 5
        df2 = df.copy()
        df2.iloc[2500:, 1] *= 9
        b = them_dac_trung_arc(df2, _DBGia(ser2), 'BTCUSDT')
        cot = [c for c in a.columns if c.startswith('arc_') or c == 'funding_z_90d']
        self.assertGreaterEqual(len(cot), 8)
        pd.testing.assert_frame_equal(a[cot].iloc[:2500], b[cot].iloc[:2500])
        self.assertFalse(a[cot].iloc[2600:].equals(b[cot].iloc[2600:]))


@unittest.skipUnless(CO_PD, 'can pandas')
class MoHinhHuong(unittest.TestCase):
    def test_khong_nhin_truoc(self):
        import lavita_p2_huong as hg
        n = 24 * 400
        idx = pd.date_range('2024-01-01', periods=n, freq='h', tz='UTC').as_unit('ns')
        rng = np.random.default_rng(5)
        f = pd.DataFrame({c: rng.standard_normal(n) for c in hg.COT_XH}, index=idx)
        f['close'] = np.exp(np.cumsum(rng.standard_normal(n) * 0.01)) * 100
        tu = idx[-1] - pd.Timedelta(days=90)
        a = hg.kiem_huong(f, '1d', tu, symbol='X')
        f2 = f.copy()
        x = idx[-24 * 30]
        f2.loc[x:, 'close'] *= np.linspace(1, 3, len(f2.loc[x:]))
        b = hg.kiem_huong(f2, '1d', tu, symbol='X')
        tx = int(x.value // 10 ** 6) - 24 * H                  # du bao co nhan da biet truoc x
        ka, kb = a[a.t < tx], b[b.t < tx]
        self.assertGreater(len(ka), 20)
        self.assertTrue(np.allclose(ka[['logit', 'su_kien', 'nen']].values, kb[['logit', 'su_kien', 'nen']].values))
        r = hg.tom_tat(a)
        self.assertIn('dat', r['logit'])


@unittest.skipUnless(CO_PD, 'can pandas')
class ChampionChallenger(unittest.TestCase):
    C = dict(n=300, hit70=0.66, hit90=0.85, is70=1.0, is90=1.5)

    def test_quy_tac(self):
        from btcf.phien_ban import quyet_dinh
        self.assertTrue(quyet_dinh(self.C, dict(self.C, is70=0.9, is90=1.4))['thang'])                 # hep hon, trung bang
        self.assertTrue(quyet_dinh(self.C, dict(self.C, hit70=0.70, hit90=0.89, is70=1.004))['thang'])  # trung dung hon, rong ~bang
        self.assertFalse(quyet_dinh(self.C, dict(self.C, hit70=0.70, hit90=0.90, is70=1.3))['thang'])  # trung dung nhung rong qua
        self.assertFalse(quyet_dinh(self.C, dict(self.C, n=50, is70=0.5))['thang'])                     # it mau
        self.assertFalse(quyet_dinh(self.C, dict(n=300, brier=0.249, brier_nen=0.250, ece=0.02))['thang'])
        self.assertTrue(quyet_dinh(dict(self.C, brier=0.25), dict(n=300, brier=0.240, brier_nen=0.250, ece=0.02))['thang'])

    def test_so_phien_ban_va_luu_ban_cu(self):
        import json
        from btcf.phien_ban import ghi_ket_qua
        with tempfile.TemporaryDirectory() as td:
            d = Path(td) / 'BTCUSDT'
            d.mkdir()
            (d / 'model_1m.joblib').write_bytes(b'cu')
            moi = Path(td) / 'moi.joblib'
            moi.write_bytes(b'moi')
            ghi_ket_qua(Path(td), 'BTCUSDT', '1m', 'thu', self.C, self.C, {'thang': False, 'ly_do': 'x'}, moi)
            self.assertEqual((d / 'model_1m.joblib').read_bytes(), b'cu')
            so = ghi_ket_qua(Path(td), 'BTCUSDT', '1m', 'thu', self.C, self.C, {'thang': True, 'ly_do': 'y'}, moi)
            self.assertEqual((d / 'model_1m.joblib').read_bytes(), b'moi')
            self.assertEqual(len(list((d / 'lich_su').glob('model_1m_*_cu.joblib'))), 1)
            self.assertEqual(so['1m']['dang_dung']['ten'], 'thu')
            self.assertEqual(len(json.loads((d / 'phien_ban.json').read_text(encoding='utf-8'))['1m']['lich_su']), 2)

@unittest.skipUnless(CO_PD, 'can pandas')
class VungIV(unittest.TestCase):
    def _du_lieu(self, n=24 * 500, seed=7):
        idx = pd.date_range('2023-01-01', periods=n, freq='h', tz='UTC').as_unit('ns')
        rng = np.random.default_rng(seed)
        r = rng.standard_normal(n) * 0.005                       # bien dong thuc ~ 47% / nam
        c = pd.Series(100 * np.exp(np.cumsum(r)), index=idx)
        dvol = pd.Series(70.0, index=idx)                        # IV cao hon thuc te ~1,5 lan
        return c, np.log(c).diff(), dvol

    def test_cong_thuc(self):
        from btcf import vung_iv as vi
        self.assertAlmostEqual(vi.phuong_sai_iv(50.0, 8760), 0.25)
        s = vi.sigma_tron([0.04, 0.04], [0.16, np.nan], 0.5)
        self.assertAlmostEqual(s[0], 0.1 ** 0.5)
        self.assertAlmostEqual(s[1], 0.2)                        # thieu IV -> GARCH 100%
        self.assertAlmostEqual(vi.he_so_iv(np.full(100, 0.1), np.full(100, 0.04)), 0.5)

    def test_hieu_chuan_keo_iv_cao_ve_dung_ty_le_va_khong_nhin_truoc(self):
        import lavita_p2_iv as iv
        c, r1, dvol = self._du_lieu()
        a = iv.kiem_iv(c, r1, dvol, ['1d'], 120, 30, 'X', cho_ngay=200)
        cs = {b: iv.chi_so_vung(g, iv.COT_Q) for b, g in a.groupby('bien_the')}
        self.assertGreater(cs['iv_tho']['hit70'], 0.85)          # IV tho qua rong
        self.assertAlmostEqual(cs['w100']['hit70'], 0.70, delta=0.10)
        self.assertAlmostEqual(cs['iv_c']['hit90'], 0.90, delta=0.08)
        self.assertLess(a[a.bien_the == 'iv_c'].c_iv.mean(), 0.8)
        self.assertEqual(set(a[a.bien_the == 'tu_chon'].w_chon.unique()) - {0.0, 0.25, 0.5, 0.75, 1.0}, set())
        # sua gia SAU moc x: du bao truoc do (da biet het du lieu can) khong doi
        x = c.index[-24 * 40]
        c2 = c.copy()
        c2.loc[x:] *= np.linspace(1, 2, len(c2.loc[x:]))
        b = iv.kiem_iv(c2, np.log(c2).diff(), dvol, ['1d'], 120, 30, 'X', cho_ngay=200)
        tx = int(x.value // 10 ** 6)
        k = ['bien_the', 't']
        ka = a[a.t < tx - 24 * H].sort_values(k)[iv.COT_Q].values
        kb = b[b.t < tx - 24 * H].sort_values(k)[iv.COT_Q].values
        self.assertGreater(len(ka), 100)
        self.assertTrue(np.allclose(ka, kb))

    def test_theo_doi_so_voi_du_bao_that(self):
        import lavita_p2_iv_theo_doi as td
        n = 300
        t = 1_800_000_000_000 + np.arange(n) * H
        rng = np.random.default_rng(11)
        y = 100 * np.exp(rng.standard_normal(n) * 0.05)

        def bang(rong):
            d = pd.DataFrame(dict(t=t, gia=100.0, y=y))
            for c, z in zip(td.COT_Q, [-1.6449, -1.0364, 0, 1.0364, 1.6449]):
                d[c] = 100 * np.exp(z * 0.05 * rong)
            return d
        that = bang(2.5).drop(columns=['y']).rename(columns={'gia': 'price_now'})      # champion qua rong
        that.loc[0, 'price_now'] = 150.0                                               # 1 moc lech gia -> bi loai
        kq = td.so_sanh(that, bang(1.0))
        self.assertEqual((kq['n'], kq['lech_gia']), (n - 1, 1))
        self.assertTrue(kq['thang'])
        self.assertLess(kq['ty_le_is'], 0.9)
        self.assertEqual(td.so_sanh(that.iloc[0:0], bang(1.0))['n'], 0)
        d = dict(coin={'A': dict(thang=True, tuan=9), 'B': dict(thang=True, tuan=9)})
        self.assertIn('giu', td.ket_luan([d] * 3))
        self.assertIn('DE XUAT', td.ket_luan([d] * 4))
        self.assertIn('giu', td.ket_luan([d] * 4 + [dict(coin={'A': dict(thang=True, tuan=9), 'B': dict(thang=False, tuan=9)})]))


if __name__ == '__main__':
    unittest.main()
