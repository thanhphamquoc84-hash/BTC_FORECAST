# -*- coding: utf-8 -*-
"""L3 - nghien cuu "Xem ky ORB": lenh chi vao sau khung mo phien, moi phien 1 lenh, dung chieu pha bien ; lenh dung KHONG dung khoi luong / ATR cua nen pha
(chua biet luc khop) ; phi theo cach khop ; chay tron tren CSDL nen ngan gia lap, dung khuon, dang ky trong kho."""
import json, os, shutil, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'tests'))
import numpy as np
import pandas as pd
import lavita_nghien_cuu as NC
from lavita.nghien_cuu import lavita_orb as OR
from lavita.nghien_cuu import lavita_trong_ngay as TN
from test_l1_trong_ngay import tao_nen_ngan


class Orb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = tempfile.mkdtemp()
        tao_nen_ngan(cls.g)
        cls.p = os.path.join(cls.g, 'data', 'nen_ngan.sqlite')
        cls.d = TN.doc_nen(cls.p, 'BTCUSDT', '15m')
        cls.cb = TN.chi_bao(cls.d)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.g, ignore_errors=True)

    def test_vao_sau_khung_dung_chieu_moi_phien_1_lenh(self):
        d, cb = self.d, self.cb
        L = OR.orb(d, cb, ('N',), **OR.MAC_DINH)
        self.assertGreater(len(L), 50)
        ngay = L.t.values // 86400000
        self.assertEqual(len(ngay), len(set(ngay)))                                    # 1 phien / ngay -> toi da 1 lenh
        mo = {s // 86400000: s for s in TN._mo_phien(cb['ngay'][0], cb['ngay'][-1], *OR.PHIEN['N'])}
        t, h, l, c = d.t.values, d.h.values, d.l.values, d.c.values
        for r in L.itertuples():
            s = mo[r.t // 86400000]
            a, b = np.searchsorted(t, s), np.searchsorted(t, s + 30 * 60000)
            self.assertGreaterEqual(r.vao - 1, b)                                     # nen tin hieu sau khung 30 phut
            i = r.vao - 1
            self.assertTrue(c[i] > h[a:b].max() if r.ch > 0 else c[i] < l[a:b].min())
            self.assertEqual(r.gia, d.o.values[r.vao])

    def test_lenh_dung_khong_dung_so_cua_nen_pha(self):
        p = dict(OR.MAC_DINH, vao='dung', sl='atr')
        L = OR.orb(self.d, self.cb, ('N', 'L'), **p)
        self.assertGreater(len(L), 50)
        d2 = self.d.copy()
        cb2 = dict(self.cb)
        v = d2.v.values.copy()
        v[L.vao.values] = 0.0                                                         # khoi luong nen pha -> 0
        d2['v'] = v
        cb2['atr'] = self.cb['atr'].copy()
        cb2['atr'][L.vao.values] *= 5                                                 # ATR nen pha -> doi han
        L2 = OR.orb(d2, cb2, ('N', 'L'), **p)
        pd.testing.assert_frame_equal(L.reset_index(drop=True), L2.reset_index(drop=True))

    def test_phi_va_theo_R(self):
        L = pd.DataFrame(dict(t=[0, 86400000 * 100], loi=[0.01, -0.005], kc=[0.005, 0.005], ly=['TP', 'SL']))
        self.assertEqual(list(OR.phi_thuc(L, 'maker')), [0.0005 + 0.00018, 0.001])
        sau, tong, sut, q, nq = OR.theo_R(L, OR.phi_thuc(L, '0,12'))
        self.assertAlmostEqual(tong, (0.01 - 0.0012) / 0.005 + (-0.005 - 0.0012) / 0.005)
        self.assertAlmostEqual(sut, (0.005 + 0.0012) / 0.005)
        self.assertEqual((q, nq), (1, 2))

    def test_do_tron_dung_khuon(self):
        kq = NC.do_orb(self.g, os.path.join(self.g, 'data', 'btc.sqlite'), lap=3, chi_coin=['BTCUSDT'])
        self.assertEqual(len(kq['bang']), 6)
        for b in kq['bang']:
            self.assertTrue(b['dong'], b['tieu_de'])
            for r in b['dong']:
                self.assertEqual(len(r), len(b['cot']), (b['tieu_de'], r))
                self.assertTrue(all(isinstance(x, str) for x in r))
        self.assertEqual([r[0] for r in kq['bang'][0]['dong']], ['London (08:00 giờ Anh)', 'New York (09:30 giờ Mỹ)', 'Cả hai phiên'])
        self.assertEqual(kq['bang'][2]['dong'][0][1], '1.296')
        self.assertIn('New York', kq['hien_tai'])
        json.dumps(kq)

    def test_thieu_nen_ngan_bao_loi_ro(self):
        g = tempfile.mkdtemp()
        try:
            with self.assertRaises(RuntimeError):
                NC.do_orb(g, os.path.join(g, 'data', 'btc.sqlite'))
        finally:
            shutil.rmtree(g, ignore_errors=True)

    def test_dang_ky(self):
        x = NC.THEO_MA['orb']
        self.assertTrue(x['nang'])
        self.assertNotEqual(x['nhan_dinh'], 'CHƯA VIẾT')
        self.assertIn('xu hướng', x['nhan_dinh'])
        self.assertIs(NC.HAM['orb'], NC.do_orb)


if __name__ == '__main__':
    unittest.main()
