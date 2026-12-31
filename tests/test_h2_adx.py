# -*- coding: utf-8 -*-
"""H2 - trang ADX: gop nen va ADX thuan Python khop ban pandas (btcf.trend.bars + lavita_so_xu_huong.adx), chi nen da dong, khong nhin truoc,
module + trang khong can pandas, trang co trong menu nhom Tin hieu, API tra du so lieu."""
import json, os, sqlite3, subprocess, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import numpy as np
import pandas as pd
import lavita_adx as AD
from btcf import trend
from lavita.nghien_cuu import lavita_so_xu_huong as SX

GIO = AD.GIO
T0 = 1790000000000 // (168 * GIO) * (168 * GIO) + AD.LECH_TUAN        # dung 00:00 UTC thu Hai


def nen_gio(n, hat=1, bat_dau=T0):
    r = np.random.default_rng(hat)
    c = 100 * np.exp(np.cumsum(r.normal(0, 0.006, n)))
    return [(bat_dau + i * GIO, float(x * (1 + abs(r.normal(0, 0.003)))), float(x * (1 - abs(r.normal(0, 0.003)))), float(x)) for i, x in enumerate(c)]


class Tinh(unittest.TestCase):
    def test_gop_nen_khop_ban_pandas(self):
        dong = nen_gio(24 * 7 * 30 + 37)
        kl = pd.DataFrame([(d[1], d[1], d[2], d[3], 1.0) for d in dong], columns=['open', 'high', 'low', 'close', 'volume'],
                          index=pd.to_datetime([d[0] for d in dong], unit='ms'))
        for key, _, gio in AD.KHUNG:
            b = trend.bars(kl, trend.FRAME_BY_KEY[key])
            g = AD.gop(dong, gio)
            self.assertEqual(len(g), len(b), key)
            self.assertEqual([x[0] for x in g[-5:]], [int(t.value // 10**6) for t in trend.bar_end(b.index, trend.FRAME_BY_KEY[key])[-5:]], key)
            np.testing.assert_allclose([x[1] for x in g], b.high.values)
            np.testing.assert_allclose([x[3] for x in g], b.close.values)

    def test_nen_chua_dong_bi_bo(self):
        dong = nen_gio(24 * 20 + 3)                                  # 3 gio le cua nen 4h / ngay dang chay
        self.assertEqual(AD.gop(dong, 4)[-1][0], T0 + 24 * 20 * GIO)
        self.assertEqual(AD.gop(dong, 24)[-1][0], T0 + 24 * 20 * GIO)
        self.assertEqual(AD.gop(dong, 168)[-1][0], T0 + 168 * 2 * GIO)

    def test_adx_khop_ban_numpy(self):
        dong = nen_gio(700, 2)
        h, l, c = (np.array([d[i] for d in dong]) for i in (1, 2, 3))
        a, p, m = AD.adx_day(list(h), list(l), list(c))
        tt = [AD.ket_luan(a[i], p[i], m[i]) if i >= 3 * AD.N else 0 for i in range(len(c))]
        self.assertEqual(tt, list(SX.adx(h, l, c)))
        self.assertTrue(0 <= min(a) and max(a) <= 100)

    def test_tang_deu_giam_deu_di_ngang(self):
        len_ = [100 * 1.004 ** i for i in range(300)]
        for c, dau in ((len_, 1), (len_[::-1], -1)):
            x = AD.tinh_khung([(i, v * 1.002, v * 0.998, v) for i, v in enumerate(c)])
            self.assertEqual(x['tt'], dau)
            self.assertGreater(x['adx'], 40)
            self.assertEqual(x['tu'], 300 - 3 * AD.N)
        ngang = [100 + (i % 2) * 0.2 for i in range(300)]
        self.assertEqual(AD.tinh_khung([(i, v + 0.3, v - 0.3, v) for i, v in enumerate(ngang)])['tt'], 0)
        self.assertIsNone(AD.tinh_khung([(i, 1.1, 0.9, 1.0) for i in range(30)]))

    def test_khong_nhin_truoc(self):
        dong = nen_gio(900, 3)
        day = AD.adx_day(*[[d[i] for d in dong] for i in (1, 2, 3)])[0]
        for cat in (400, 655):
            ngan = AD.adx_day(*[[d[i] for d in dong[:cat]] for i in (1, 2, 3)])[0]
            self.assertEqual(ngan, day[:cat])

    def test_cua_so_ngan_gan_bang_ca_lich_su(self):
        dong = nen_gio(3000, 4)
        full = AD.adx_day(*[[d[i] for d in dong] for i in (1, 2, 3)])[0][-1]
        self.assertAlmostEqual(AD.tinh_khung(AD.gop(dong, 1)[-AD.SO_NEN:])['adx'], full, 1)


def tao_goc():
    g = tempfile.mkdtemp()
    for tm in ('data', 'thong_ke', 'reports'):
        os.makedirs(os.path.join(g, tm))
    c = sqlite3.connect(os.path.join(g, 'data', 'btc.sqlite'))
    c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, volume REAL)')
    n = 168 * 130
    for k, coin in enumerate(('BTCUSDT', 'ETHUSDT', 'MOIUSDT')):
        ds = nen_gio(n if coin != 'MOIUSDT' else 24 * 80, k + 5, T0 + (0 if coin != 'MOIUSDT' else (n - 24 * 80) * GIO))
        c.executemany('INSERT INTO klines VALUES (?,?,?,?,?,?,?,?)', [(coin, '1h', t, cl, h, l, cl, 1) for t, h, l, cl in ds])
    c.commit()
    c.close()
    with open(os.path.join(g, 'data', 'universe.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(coins=[dict(symbol=s) for s in ('BTCUSDT', 'ETHUSDT', 'MOIUSDT', 'KHONGCOUSDT')]), f)
    return g, T0 + n * GIO + 5 * 60000


class HienTai(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g, cls.bay_gio = tao_goc()
        cls.ra = AD.tinh_hien_tai(cls.g, bay_gio=cls.bay_gio)

    def test_ghi_file_du_coin_du_khung(self):
        d = AD.doc_hien_tai(self.g)
        self.assertEqual(sorted(d['coin']), ['BTCUSDT', 'ETHUSDT', 'MOIUSDT'])           # coin khong co nen -> bo qua, khong loi
        self.assertEqual(sorted(d['coin']['BTCUSDT']), sorted(k for k, _, _ in AD.KHUNG))
        self.assertNotIn('1w', d['coin']['MOIUSDT'])                                    # coin moi: chua du nen tuan -> khong bia so
        x = d['coin']['BTCUSDT']['1d']
        self.assertEqual(x['luc'], self.bay_gio // (24 * GIO) * 24 * GIO)                # nen ngay DA DONG gan nhat
        self.assertEqual(len(x['chuoi']['adx']), AD.CHUOI)
        self.assertEqual(x['tt'], AD.ket_luan(x['adx'], x['pdi'], x['mdi']))
        self.assertLess(os.path.getsize(os.path.join(self.g, 'reports', 'adx', 'hien_tai.json')), 60000)

    def test_khong_dung_nen_sau_bay_gio(self):
        som = AD.tinh_hien_tai(self.g, bay_gio=self.bay_gio - 30 * GIO, ghi=False)
        self.assertLess(som['coin']['BTCUSDT']['1h']['luc'], self.ra['coin']['BTCUSDT']['1h']['luc'])
        self.assertLessEqual(som['coin']['BTCUSDT']['1h']['luc'], self.bay_gio - 30 * GIO)

    def test_moi_gio_khong_nem_loi(self):
        ghi = []
        AD.moi_gio(os.path.join(self.g, 'khong-co'), os.path.join(self.g, 'khong-co.sqlite'), ghi.append)
        self.assertIn('ADX loi', ghi[0])
        AD.moi_gio(self.g, None, ghi.append)
        self.assertRegex(ghi[-1], r'^ADX: [23] coin$')                              # dung gio that cua may: coin moi co the chua co nen

    def test_van_ban(self):
        t = AD.van_ban(self.g, 'BTCUSDT')
        self.assertIn('1 ngày: ADX', t)
        self.assertIn('không phải khuyến nghị đầu tư', t)
        self.assertIn('mô tả quá khứ gần', t)                                            # nhan dinh da chot 22/11/2026
        for cam in ('nên mua', 'nên bán'):
            self.assertNotIn(cam, t)
        self.assertIn('Chưa có số liệu ADX của ABC', AD.van_ban(self.g, 'ABCUSDT'))

    def test_so_sanh_doi_sang_phan_tram(self):
        self.assertIsNone(AD.so_sanh(self.g))
        x = dict(mt=dict(theo=0.0, suot=-0.2, hon=0.8, sut_theo=0.7, sut_suot=2.0, doi=18.0), dbe=dict(kiem=dict(t=0.5, coin_duong=0.6), dat=False, nguoc=False))
        with open(os.path.join(self.g, 'thong_ke', 'so_xu_huong.json'), 'w', encoding='utf-8') as f:
            json.dump(dict(tao_luc=1, nam_kiem=2024, so_coin=46, phi=0.001, khung={'1d': dict(adx=x, hien_tai=x)}), f)
        try:
            s = AD.so_sanh(self.g)['khung']['1d']['adx']
            self.assertAlmostEqual(s['suot'], -0.1813, 3)
            self.assertAlmostEqual(s['sut_suot'], 0.8647, 3)
            self.assertEqual(s['doi'], 18.0)
        finally:
            os.remove(os.path.join(self.g, 'thong_ke', 'so_xu_huong.json'))


class Trang(unittest.TestCase):
    def test_khong_can_pandas(self):
        ma = ('import sys\nsys.path.insert(0, %r)\nsys.path.insert(0, %r)\nimport trang_adx, lavita_adx\n'
              'assert "pandas" not in sys.modules and "numpy" not in sys.modules, "trang ADX keo theo pandas / numpy"\nprint("OK")'
              % (GOC, os.path.join(GOC, 'giao_dien')))
        r = subprocess.run([sys.executable, '-c', ma], capture_output=True, text=True)
        self.assertIn('OK', r.stdout, r.stderr)

    def test_trang_trong_menu_va_api(self):
        import khung as K
        import trang_adx as TA
        import xu_huong as XH
        K.chuan_bi()
        self.assertEqual(K.nhom_cua('adx')[2], 'Phân tích coin')
        self.assertLess(K.HTML.index('data-p="xu-huong"'), K.HTML.index('data-p="adx"'))
        self.assertIn('id="p-adx"', K.HTML)
        g, bay_gio = tao_goc()
        AD.tinh_hien_tai(g, bay_gio=bay_gio)
        with open(os.path.join(g, 'reports', 'xu_huong_hien_tai.json'), 'w', encoding='utf-8') as f:
            json.dump(dict(coin={'ETHUSDT': {'1d': dict(state=-1), '1h': dict(state=0)}}), f)
        cu = dict(XH._G)
        XH._G.update(goc=g, watchlist=lambda: ['ETHUSDT'], bat_dau=lambda *a: None)
        try:
            d = TA.tt(dict(coin='eth<script>usdt'))
            self.assertEqual(d['coin'], 'ETHSCRIPTUSDT')
            self.assertFalse(d['co'])
            d = TA.tt(dict(coin='ethusdt'))
            self.assertTrue(d['co'])
            self.assertEqual(d['ds_coin'][0], 'ETHUSDT')                                # coin dang theo doi len dau
            self.assertEqual(d['xu_huong'], {'1d': -1, '1h': 0})
            self.assertIn('KHÔNG phải dự báo', d['nhan_dinh'])
            self.assertEqual(len(d['bang']), 3)
            self.assertNotIn('chuoi', d['bang'][0]['khung']['1h'])                      # bang 50 coin khong mang chuoi do thi
            json.dumps(d)
        finally:
            XH._G.clear()
            XH._G.update(cu)

    def test_tu_dien_chi_toi_trang_adx(self):
        import lavita_tu_dien as TD
        muc = [m for m in TD.DS if m[0] == 'adx'][0]
        self.assertIn('Trang ADX', ' '.join(str(x) for x in muc))
        self.assertIn('mô tả quá khứ gần', ' '.join(str(x) for x in muc))


if __name__ == '__main__':
    unittest.main()
