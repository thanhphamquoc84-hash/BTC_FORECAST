# -*- coding: utf-8 -*-
"""D7 - so theo doi: 2 tinh huong RSI cuc doan tren nen 1 gio (ghi luc xay ra, cham sau 24 gio, canh bao)."""
import os, sqlite3, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
import lavita_theo_doi as TD

GIO = TD.GIO
T0 = 1790000000000 // GIO * GIO


def csdl(gia, coin='AAAUSDT', cao=None):
    """gia: day gia dong nen 1 gio lien tiep tu T0. cao: {vi tri: gia cao nhat}."""
    c = sqlite3.connect(':memory:')
    c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, volume REAL)')
    them(c, gia, 0, coin, cao)
    return c


def them(c, gia, tu, coin='AAAUSDT', cao=None):
    for i, g in enumerate(gia):
        c.execute('INSERT INTO klines VALUES (?,?,?,?,?,?,?,?)', (coin, '1h', T0 + (tu + i) * GIO, g, (cao or {}).get(tu + i, g), g, g, 10))


def roi(n=150):
    """n nen dao dong nhe roi roi lien tiep 2% cho toi khi RSI LAN DAU xuong duoi 20 (nen cuoi la nen vua xay ra tinh huong)."""
    gia = [100 + (i % 2) * 0.5 for i in range(n)]
    while TD.rsi_wilder(gia)[-1] >= 20:
        gia.append(gia[-1] * 0.98)
    return gia


class Rsi(unittest.TestCase):
    def test_giong_cach_tinh_cua_phep_do(self):
        import numpy as np
        import pandas as pd
        import lavita_tinh_huong as TH
        r = np.random.default_rng(3)
        c = 100 * np.exp(np.cumsum(r.normal(0, 0.012, 600)))
        kl = pd.DataFrame(dict(open=c, high=c, low=c, close=c, volume=1.0), index=pd.date_range('2025-01-01', periods=600, freq='1h'))
        dk = TH.dieu_kien(kl)
        rs = TD.rsi_wilder(list(c))
        for i in range(50, 600):
            self.assertEqual(rs[i] < 30, bool(dk['rsi_30'][i]), i)
            self.assertEqual(rs[i] > 70, bool(dk['rsi_70'][i]), i)
        self.assertIsNone(rs[5])

    def test_cuc_doan(self):
        self.assertLess(TD.rsi_wilder(roi())[-1], 20)
        self.assertGreater(TD.rsi_wilder([200 - x for x in roi()])[-1], 80)


class GhiCham(unittest.TestCase):
    def test_ghi_1_lan_khi_vua_xay_ra(self):
        gia = roi()
        c, d = csdl(gia), TD.doc(tempfile.mkdtemp())
        bay_gio = T0 + len(gia) * GIO + 60000
        self.assertEqual(TD.ghi_tinh_huong(d, c, ['AAAUSDT', 'KHONGCO'], bay_gio), 1)
        e = d['cho'][0]
        self.assertEqual((e['k'], e['ma'], e['coin'], e['luc']), ('th', 'rsi_20', 'AAAUSDT', T0 + len(gia) * GIO))
        self.assertAlmostEqual(e['gia'], gia[-1])
        self.assertEqual(TD.ghi_tinh_huong(d, c, ['AAAUSDT'], bay_gio), 0)                 # goi lai: khong ghi trung
        them(c, [gia[-1] * 0.98], len(gia))                                               # nen sau van RSI < 20: van la cung 1 dot
        self.assertEqual(TD.ghi_tinh_huong(d, c, ['AAAUSDT'], bay_gio + GIO), 0)

    def test_nen_cu_qua_thi_khong_ghi(self):
        gia = roi()
        c, d = csdl(gia), TD.doc(tempfile.mkdtemp())
        self.assertEqual(TD.ghi_tinh_huong(d, c, ['AAAUSDT'], T0 + (len(gia) + 5) * GIO), 0)

    def _vao(self, sau, cao=None):
        gia = roi()
        c, d = csdl(gia), TD.doc(tempfile.mkdtemp())
        n = len(gia)
        TD.ghi_tinh_huong(d, c, ['AAAUSDT'], T0 + n * GIO)
        vao = gia[-1]
        them(c, [vao * x for x in sau], n, cao={n + k: vao * v for k, v in (cao or {}).items()})
        return c, d, n

    def test_chua_du_24_nen_thi_cho(self):
        c, d, n = self._vao([1.0] * 10)
        self.assertEqual(TD.cham_tinh_huong(d, c, T0 + (n + 10) * GIO), 0)
        self.assertEqual(len(d['cho']), 1)
        self.assertEqual(TD.cham_tinh_huong(d, c, T0 + (n + 24 + 73) * GIO), 0)             # qua han ma van thieu nen: bo
        self.assertEqual(len(d['cho']), 0)

    def test_cham_muc_chot(self):
        c, d, n = self._vao([1.0] * 23 + [0.99], cao={5: 1.04})                            # co luc len +4%, cuoi 24 gio -1%
        self.assertEqual(TD.cham_tinh_huong(d, c, T0 + (n + 24) * GIO), 1)
        x = d['xong'][-1]
        self.assertTrue(x['cham'] and x['dung'])
        self.assertAlmostEqual(x['lai'], TD.CHOT_TH)
        self.assertAlmostEqual(x['lai_giu'], -0.01 - TD.PHI_TH)
        self.assertEqual(d['dem_th']['rsi_20'][:2] + d['dem_th']['rsi_20'][3:4] + d['dem_th']['rsi_20'][5:], [1, 0, 1, 1])

    def test_khong_cham_thi_ban_cuoi_24_gio(self):
        c, d, n = self._vao([1.0] * 23 + [1.02], cao={5: 1.025})                           # cao nhat +2,5% < 3% + phi
        TD.cham_tinh_huong(d, c, T0 + (n + 24) * GIO)
        x = d['xong'][-1]
        self.assertFalse(x['cham'])
        self.assertAlmostEqual(x['lai'], 0.02 - TD.PHI_TH)
        self.assertTrue(x['dung'])


class CanhBaoVanBan(unittest.TestCase):
    def test_su_kien_va_van_ban(self):
        g = tempfile.mkdtemp()
        d = TD.doc(g)
        d['bat_dau'] = T0
        d['cho'].append(dict(k='th', coin='ETHUSDT', ma='rsi_20', luc=T0, gia=100.0, rsi=17.4))
        d['dem_th']['rsi_80'] = [4, 3, 0.02, 2, 0.05, 1]
        TD._ghi(d, g)
        sk = TD.su_kien_tinh_huong(g, T0 + GIO)
        self.assertEqual(len(sk), 1)
        self.assertEqual((sk[0]['loai'], sk[0]['coin']), ('tinh_huong', 'ETHUSDT'))
        self.assertIn('17,4', sk[0]['noi_dung'])
        self.assertIn('KHÔNG đặt lệnh', sk[0]['noi_dung'])
        self.assertEqual(TD.su_kien_tinh_huong(g, T0 + 5 * GIO), [])                       # qua 3 gio: khong bao nua
        vb = TD.van_ban(g)
        self.assertIn('ETH (RSI 17)', vb)
        self.assertIn('4 lần đã chấm', vb)
        self.assertIn('không phải khuyến nghị đầu tư', vb)
        for cam in ('nên mua', 'nên bán'):
            self.assertNotIn(cam, vb + sk[0]['noi_dung'] + sk[0]['tieu_de'])
        t = TD.tom_tat(g)
        self.assertEqual((t['th'][0]['ma'], t['th'][0]['n'], t['cho_th'][0]['coin']), ('rsi_80', 4, 'ETHUSDT'))

    def test_loai_canh_bao(self):
        import lavita_canh_bao_tm as CB
        self.assertIn('tinh_huong', CB.LOAI)
        self.assertEqual(len(CB.LOAI['tinh_huong']), 4)


if __name__ == '__main__':
    unittest.main()
