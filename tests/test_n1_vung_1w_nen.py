# -*- coding: utf-8 -*-
"""N1 (17/12/2026) - khung 1 tuan chi dung vung NEN, khong dung vung hoc may (btcf.models.KHUNG_CHI_NEN).

1. chon_vung_hoc_may: khung 1w luon tra False, ke ca khi hoc may tot hon nhieu; khung khac giu quy tac "tot hon >= 1%".
2. load_model: mo hinh 1w da luu voi use_ml_bands=True (huan luyen truoc 17/12/2026) -> nap ra la False; khung 1d giu nguyen.
3. z_quantiles cua mo hinh 1w nap lai = vung nen (base_q + adj['base']), khong goi qmodels.

Can pandas/joblib -> chay bang .venv; thieu thi bo qua.
"""
import os, shutil, sys, tempfile, unittest
from pathlib import Path

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if GOC not in sys.path:
    sys.path.insert(0, GOC)

try:
    import numpy as np
    import pandas as pd
    import joblib
    from btcf import models as M
    from btcf.config import Config
    CO_PANDAS = True
except ImportError:
    CO_PANDAS = False


class _QModelHong:
    def predict(self, X):
        raise AssertionError('khung 1w khong duoc dung vung hoc may')


@unittest.skipUnless(CO_PANDAS, 'can pandas/joblib (.venv)')
class Vung1wNen(unittest.TestCase):
    def setUp(self):
        self.g = tempfile.mkdtemp(prefix='n1_')
        self.cfg = Config(model_dir=Path(self.g))

    def tearDown(self):
        shutil.rmtree(self.g, ignore_errors=True)

    def _luu(self, hz, use_ml=True):
        m = M.HorizonModel(horizon=hz, h=168 if hz == '1w' else 24, features=['a'], garch={},
                           qmodels={q: _QModelHong() for q in M.QS}, clf=None,
                           base_q=[-1.6, -1.0, 0.0, 1.0, 1.6],
                           adj={'ml': {'90': 0.0, '70': 0.0}, 'base': {'90': 0.2, '70': 0.1}},
                           use_ml_bands=use_ml, k_up=0.0, base_rate=0.5)
        d = Path(self.g) / 'BTCUSDT'
        d.mkdir(parents=True, exist_ok=True)
        joblib.dump(m, d / f'model_{hz}.joblib')

    def test_chon_vung(self):
        self.assertFalse(M.chon_vung_hoc_may('1w', 0.5, 1.0))
        self.assertTrue(M.chon_vung_hoc_may('1d', 0.98, 1.0))
        self.assertFalse(M.chon_vung_hoc_may('1d', 0.995, 1.0))
        self.assertIn('1w', M.KHUNG_CHI_NEN)
        self.assertNotIn('1h', M.KHUNG_CHI_NEN)

    def test_nap_mo_hinh_cu(self):
        self._luu('1w')
        self._luu('1d')
        self.assertFalse(M.load_model(self.cfg, 'BTCUSDT', '1w').use_ml_bands)
        self.assertTrue(M.load_model(self.cfg, 'BTCUSDT', '1d').use_ml_bands)

    def test_vung_1w_la_vung_nen(self):
        self._luu('1w')
        m = M.load_model(self.cfg, 'BTCUSDT', '1w')
        zq = m.z_quantiles(pd.DataFrame({'a': [1.0]}))[0]
        np.testing.assert_allclose(zq, [-1.8, -1.1, 0.0, 1.1, 1.8])


if __name__ == '__main__':
    unittest.main()
