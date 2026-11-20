# -*- coding: utf-8 -*-
"""Luong lavita_cap_nhat.main() voi btcf / bi_mat GIA: mat mang -> loi + dem; loi mang hourly -> thu lai; tot -> sao luu + kiem."""
import logging, os, shutil, sqlite3, sys, tempfile, types, unittest
from pathlib import Path

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'tests'))
import lavita_cap_nhat as CN      # noqa: E402
import lavita_van_hanh as VH      # noqa: E402
import lavita_kiem_du_lieu as KD  # noqa: E402
from test_van_hanh import tao_db, chuoi, H   # noqa: E402


class CapNhat(unittest.TestCase):
    def setUp(self):
        self.g = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.g, 'data'))
        self.db = os.path.join(self.g, 'data', 'btc.sqlite')
        import time
        bay = int(time.time() * 1000) // H * H
        tao_db(self.db, {'BTCUSDT': chuoi(20, tu=bay - 20 * H)})
        self.cu = dict(kd=KD.GOC, goc=CN.GOC, vh=VH.GOC, ngu=VH._NGU, mang=VH.mang_on, gui=VH.gui_telegram, tk=list(VH._TK))
        CN.GOC, VH.GOC, KD.GOC, VH._NGU = Path(self.g), self.g, self.g, (lambda s: None)
        VH._TK[:] = ['']
        self.tin = []
        VH.gui_telegram = lambda t: self.tin.append(t) or True
        self.goi = []
        cfg = types.SimpleNamespace(db_path=Path(self.db), model_dir=Path(self.g, 'models'), daily_report_time='99:00')
        pl = types.ModuleType('btcf.pipeline')
        pl.hourly_job = lambda c, d: self.goi.append('hourly') or self.hourly()
        pl.daily_job = pl.weekly_job = lambda c, d: None
        self.mods = {'btcf': types.ModuleType('btcf'), 'btcf.pipeline': pl,
                     'btcf.config': types.SimpleNamespace(load_config=lambda: cfg),
                     'btcf.db': types.SimpleNamespace(DB=lambda p: None),
                     'lavita_bi_mat': types.SimpleNamespace(nap_va_che=lambda: None),
                     'lavita_canh_bao_rieng': types.SimpleNamespace(kiem_tra_lich=lambda p: [])}
        self.mods['btcf'].pipeline = pl
        self.sm = {k: sys.modules.get(k) for k in self.mods}
        sys.modules.update(self.mods)
        self.hourly = lambda: None

    def tearDown(self):
        for k, v in self.sm.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
        CN.GOC, VH.GOC, VH._NGU, VH.mang_on, VH.gui_telegram = self.cu['goc'], self.cu['vh'], self.cu['ngu'], self.cu['mang'], self.cu['gui']
        VH._TK[:] = self.cu['tk']
        KD.GOC = self.cu['kd']
        root = logging.getLogger()
        for h in list(root.handlers):
            h.close()
            root.removeHandler(h)
        shutil.rmtree(self.g, ignore_errors=True)

    def test_tot(self):
        VH.mang_on = lambda: (True, '')
        self.assertEqual(CN.main(), 0)
        tt = VH.doc_trang_thai()
        self.assertTrue(tt['lan_cuoi_ok'])
        self.assertEqual(tt['kiem_muc'], 'ok')
        self.assertEqual(len(VH.ds_sao_luu()), 1)
        self.assertFalse(os.path.exists(os.path.join(self.g, 'data', 'lich.khoa')))
        self.assertTrue(os.path.isfile(os.path.join(self.g, 'data', 'kiem_du_lieu.json')))

    def test_mat_mang_2_lan_bao_roi_hoi_phuc(self):
        VH.mang_on = lambda: (False, 'Mất mạng')
        self.assertEqual(CN.main(), 1)
        self.assertEqual(CN.main(), 1)
        self.assertEqual(self.goi, [])
        self.assertEqual(len(self.tin), 1)
        VH.mang_on = lambda: (True, '')
        self.assertEqual(CN.main(), 0)
        self.assertEqual(len(self.tin), 2)

    def test_loi_mang_trong_hourly_thu_lai(self):
        VH.mang_on = lambda: (True, '')
        dem = []

        def h():
            dem.append(1)
            if len(dem) < 2:
                raise ConnectionError('rot mang')
        self.hourly = h
        self.assertEqual(CN.main(), 0)
        self.assertEqual(len(dem), 2)
        self.assertEqual(VH.doc_nhat_ky(loai='thu_lai')[0]['viec'], 'hourly_job')

    def test_khoa_bo_qua(self):
        open(os.path.join(self.g, 'data', 'lich.khoa'), 'w').close()
        self.assertEqual(CN.main(), 0)
        self.assertEqual(VH.doc_nhat_ky()[0]['loai'], 'bo_qua')


if __name__ == '__main__':
    unittest.main()
