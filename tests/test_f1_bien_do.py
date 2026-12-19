# -*- coding: utf-8 -*-
"""F1 - bien do dao dong: sigma 2 ban khop nhau, khong nhin truoc, he so cho dung ty le, hien tai chi thu vien chuan, bot, file thong ke trong Git."""
import json, os, sqlite3, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
import numpy as np
import pandas as pd
import lavita_bien_do as BD

GIO = BD.GIO
T0 = 1790000000000 // GIO * GIO


def nen(n=6000, hat=2, bat_dau='2023-08-01', sd=0.01):
    r = np.random.default_rng(hat)
    c = 100 * np.exp(np.cumsum(r.normal(0, sd, n)))
    h, l = c * (1 + r.uniform(0, 0.004, n)), c * (1 - r.uniform(0, 0.004, n))
    return pd.DataFrame(dict(high=h, low=l, close=c), index=pd.date_range(bat_dau, periods=n, freq='1h'))


class Sigma(unittest.TestCase):
    def test_hai_ban_khop(self):
        c = nen(500)['close'].values
        s = BD.sigma_np(c)
        for n in (300, 400, 500):
            self.assertAlmostEqual(BD.sigma_thuan(list(c[:n])), s[n - 1], places=12)

    def test_khong_nhin_truoc(self):
        kl = nen(2000)
        a, b, ok = BD.chuan_hoa(kl['high'].values, kl['low'].values, kl['close'].values, 24)
        self.assertFalse(ok[-24:].any())                                   # chua du 24 nen toi -> khong tinh
        self.assertFalse(ok[:BD.SPAN * 3].any())
        s1 = BD.sigma_np(kl['close'].values)
        c2 = kl['close'].values.copy()
        c2[1500:] *= 2
        self.assertTrue((BD.sigma_np(c2)[:1500] == s1[:1500]).all())

    def test_chuan_hoa_dung_dinh_nghia(self):
        kl = nen(1000)
        h, l, c = (kl[k].values for k in ('high', 'low', 'close'))
        a, b, ok = BD.chuan_hoa(h, l, c, 8)
        t = 500
        s = BD.sigma_np(c)[t] * 8 ** 0.5
        self.assertAlmostEqual(a[t], max(h[t + 1:t + 9].max() / c[t] - 1, 0) / s)
        self.assertAlmostEqual(b[t], max(1 - l[t + 1:t + 9].min() / c[t], 0) / s)


class CheDoBienDong(unittest.TestCase):
    """F4: keo sigma ve muc thuong 30 ngay (moi khung 1 muc keo hoc tu du lieu) de vung trung deu hon giua luc yen va luc bien dong manh."""

    def _gia(self):
        r = np.random.default_rng(9)
        c = 100 * np.exp(np.cumsum(r.normal(0, 0.008, 3000)))
        c[2600:] = c[2599] * np.exp(np.cumsum(r.normal(0, 0.03, 400)))          # cuoi day: bien dong vot len
        return c

    def test_g_0_la_sigma_goc_va_g_lon_keo_ve_muc_thuong(self):
        c = self._gia()
        s0, s5 = BD.sigma_np(c), BD.sigma_hc_np(c, 0.5)
        self.assertTrue((BD.sigma_hc_np(c, 0.0) == s0).all())
        self.assertLess(s5[-1], s0[-1])                                        # dang bien dong manh -> keo xuong
        self.assertGreater(s5[-1], np.median(s0[-721:-1]))                     # nhung khong xuong qua muc thuong
        self.assertAlmostEqual(BD.keo(4.0, 1.0, 0.5), 2.0)
        self.assertEqual(BD.keo(4.0, None, 0.5), 4.0)
        self.assertEqual(BD.keo(4.0, 1.0, 0.0), 4.0)

    def test_ban_thuan_khop_ban_numpy(self):
        c = self._gia()
        for g in (0.0, 0.25, 0.75):
            self.assertAlmostEqual(BD.sigma_hien_tai(list(c), g), BD.sigma_hc_np(c, g)[-1], places=10)
        s, tv = BD.sigma_hien_tai(list(c), None)
        self.assertAlmostEqual(BD.keo(s, tv, 0.25), BD.sigma_hc_np(c, 0.25)[-1], places=10)

    def test_khong_nhin_truoc(self):
        c = self._gia()
        c2 = c.copy()
        c2[2000:] *= 3
        self.assertTrue(np.allclose(BD.sigma_hc_np(c, 0.5)[:2000], BD.sigma_hc_np(c2, 0.5)[:2000]))

    def test_g_theo_khung(self):
        tk = dict(g={'1h': 0.0, '1w': 0.75})
        self.assertEqual((BD.g_cua(tk, '1h'), BD.g_cua(tk, '1w'), BD.g_cua(tk, '1d')), (0.0, 0.75, 0.0))
        self.assertEqual(BD.g_cua(dict(g=0.25), '4h'), 0.25)                   # file ban cu: 1 so chung
        self.assertEqual(BD.g_cua({}, '4h'), 0.0)
        sk = BD.sigma_khung(4.0, 1.0, tk)
        self.assertEqual(sk['1h'], 4.0)
        self.assertLess(sk['1w'], sk['1h'])

    def test_file_that_trung_deu_giua_cac_che_do(self):
        tk = BD.doc_thong_ke(GOC)
        self.assertEqual(set(tk['g']), {k[0] for k in BD.KHUNG})
        for key in ('4h', '8h', '1d', '1w'):
            for ten, x in tk['kiem_che_do'][key].items():
                self.assertTrue(0.60 <= x['trung'] <= 0.76, '%s %s %.3f' % (key, ten, x['trung']))   # truoc khi keo: 1w tu 0,53 den 0,89


class HocKiem(unittest.TestCase):
    def test_he_so_cho_dung_ty_le(self):
        r = np.random.default_rng(1)
        a, b = np.abs(r.normal(0, 1, 20000)), np.abs(r.normal(0, 1, 20000))
        for P in (0.5, 0.7, 0.9):
            A, B, q = BD.tim_he_so(a, b, P)
            self.assertAlmostEqual(((a <= A) & (b <= B)).mean(), P, delta=0.005)
            self.assertGreater(q, P)                                       # 2 dieu kien cung luc -> moi phia phai rong hon P

    def test_hoc_va_kiem(self):
        tk = BD.hoc_va_kiem({'A': nen(9000, 3), 'B': nen(9000, 4, sd=0.02)})
        self.assertEqual(set(tk['he_so']), {k[0] for k in BD.KHUNG})
        x = tk['he_so']['1d']
        self.assertLess(x['50']['A'], x['70']['A'])
        self.assertLess(x['70']['A'], x['90']['A'])                        # muc cao hon -> vung rong hon
        self.assertLess(x['70']['A1'], x['70']['A'])                       # 1 phia hep hon 2 phia
        k = tk['kiem']['1h']['70']
        self.assertAlmostEqual(k['trong'], 0.70, delta=0.05)               # du lieu gia dong nhat: phan kiem phai sat 70%
        self.assertEqual(k['so_coin'], 2)

    def test_file_thong_ke_that(self):
        tk = BD.doc_thong_ke(GOC)
        self.assertIsNotNone(tk, 'thieu thong_ke/bien_do.json')
        for key, _, _ in BD.KHUNG:
            for P in ('50', '70', '80', '90'):
                self.assertAlmostEqual(tk['kiem'][key][P]['trong'], int(P) / 100, delta=0.03, msg='%s %s' % (key, P))


class HienTai(unittest.TestCase):
    def _goc(self, gia):
        g = tempfile.mkdtemp()
        os.makedirs(os.path.join(g, 'data'))
        os.makedirs(os.path.join(g, 'thong_ke'))
        with open(os.path.join(g, 'thong_ke', 'bien_do.json'), 'w', encoding='utf-8') as f:
            json.dump(dict(he_so={k[0]: {'70': dict(A=1.5, B=1.4, A1=1.0, B1=0.9), '90': dict(A=2.2, B=2.1, A1=1.6, B1=1.5)} for k in BD.KHUNG},
                           kiem={k[0]: {'70': dict(trong=0.7)} for k in BD.KHUNG}), f)
        c = sqlite3.connect(os.path.join(g, 'data', 'btc.sqlite'))
        c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, volume REAL)')
        for i, x in enumerate(gia):
            c.execute('INSERT INTO klines VALUES (?,?,?,?,?,?,?,?)', ('BTCUSDT', '1h', T0 + i * GIO, x, x, x, x, 1))
        c.commit()
        c.close()
        return g

    def test_tinh_hien_tai_va_van_ban(self):
        gia = list(nen(400)['close'].values)
        g = self._goc(gia)
        ra = BD.tinh_hien_tai(g, coins=['BTCUSDT', 'KHONGCO'], bay_gio=T0 + 400 * GIO + 5)
        x = ra['coin']['BTCUSDT']
        self.assertEqual(list(ra['coin']), ['BTCUSDT'])
        self.assertAlmostEqual(x['gia'], gia[-1])
        s = BD.sigma_thuan(gia[-BD.SPAN * 6:])
        b = x['khung']['1d']['70']
        self.assertAlmostEqual(b['tren'], gia[-1] * (1 + 1.5 * s * 24 ** 0.5))
        self.assertAlmostEqual(b['duoi'], gia[-1] * (1 - 1.4 * s * 24 ** 0.5))
        self.assertLess(x['khung']['1d']['90']['duoi'], b['duoi'])
        self.assertLess(x['khung']['1h']['70']['tren'], b['tren'])         # khung ngan -> vung hep hon
        self.assertEqual(BD.doc_hien_tai(g)['coin']['BTCUSDT']['luc'], T0 + 400 * GIO)
        vb = BD.van_ban(g, 'BTCUSDT', '70')
        for can in ('BIÊN ĐỘ DAO ĐỘNG BTC', '1 ngày tới', 'nằm trọn 70%', 'không phải khuyến nghị đầu tư'):
            self.assertIn(can, vb, can)
        d_ = vb.split('\n')                                                            # B3 mau chung
        self.assertTrue(d_[1].startswith('KẾT LUẬN: ') and d_[-1].startswith('Số liệu '), vb)
        for cam in ('nên mua', 'nên bán'):
            self.assertNotIn(cam, vb)
        self.assertIn('Chưa có biên độ', BD.van_ban(g, 'ETHUSDT'))

    def test_bot_va_lich_va_tu_dien(self):
        import lavita_bot_telegram as BOT
        g = self._goc(list(nen(400)['close'].values))
        BD.tinh_hien_tai(g, coins=['BTCUSDT'], bay_gio=T0 + 400 * GIO + 5)
        self.assertIn('mức 70%', BOT.tra_loi('/biendo', g))
        self.assertIn('mức 90%', BOT.tra_loi('/biendo btc 90', g))
        self.assertIn('Chưa có biên độ dao động của ETH', BOT.tra_loi('/biendo eth', g))
        self.assertIn('/biendo', BOT.TRO_GIUP)
        self.assertLess(max(len(d) for d in BOT.TRO_GIUP.split('\n')), 75)
        import lavita_cap_nhat as CN
        with open(CN.__file__, encoding='utf-8') as f:
            self.assertIn("__import__('lavita_bien_do').moi_gio(", f.read())
        import lavita_tu_dien as TD
        self.assertEqual(TD.THEO_MA['bien_do']['nhom'], 'du_bao')
        loi = []
        BD.moi_gio(tempfile.mkdtemp(), log=loi.append)                     # khong co gi -> khong nem loi
        self.assertEqual(loi, [])


if __name__ == '__main__':
    unittest.main()
