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


if __name__ == '__main__':
    unittest.main()
