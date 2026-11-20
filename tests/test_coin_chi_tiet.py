# -*- coding: utf-8 -*-
"""Kiem thu chi tiet coin (nen, rs) + canh bao tu dat (khong can mang, khong can pandas)."""
import json, os, shutil, sqlite3, sys, tempfile, unittest

GOC_MA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC_MA, "giao_dien"))
import trang_coin as C          # noqa: E402
import coin_chi_tiet as CT  # noqa: E402

H = 3600000
T0 = 1795000000000 // (24 * H) * (24 * H)          # 00:00 UTC


def tao_db(goc, so_gio=60):
    os.makedirs(os.path.join(goc, 'data'), exist_ok=True)
    c = sqlite3.connect(os.path.join(goc, 'data', 'btc.sqlite'))
    c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, quote_volume REAL)')
    c.execute('CREATE TABLE forecasts (symbol TEXT, created_ts INTEGER, horizon TEXT, target_ts INTEGER, price_now REAL,'
              ' q05 REAL, q15 REAL, q50 REAL, q85 REAL, q95 REAL, p_up REAL, model TEXT)')
    for i in range(so_gio):
        c.execute("INSERT INTO klines VALUES ('BTCUSDT','1h',?,?,?,?,?,1)", (T0 + i * H, 100 + i, 100 + i + 5, 100 + i - 5, 101 + i))
    t = T0 + so_gio * H
    for ct, h, g in ((t - H, '1d', 150), (t, '1d', 160), (t, '1h', 160), (t, '1m', 160)):
        c.execute("INSERT INTO forecasts VALUES ('BTCUSDT',?,?,?,?,?,?,?,?,?,0.5,'ml')", (ct, h, ct + 24 * H, g, g * .8, g * .9, g, g * 1.1, g * 1.2))
    c.commit(); c.close()


class NenChiTiet(unittest.TestCase):
    def setUp(self):
        self.g = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.g, ignore_errors=True)

    def test_gop_nen(self):
        rows = [(T0 + i * H, 10 + i, 20 + i, 1 + i, 11 + i, 2) for i in range(6)]
        self.assertEqual(CT.gop_nen(rows, 1)[0], [T0, 10, 20, 1, 11, 2])
        g4 = CT.gop_nen(rows, 4)
        self.assertEqual(g4, [[T0, 10, 23, 1, 14, 8], [T0 + 4 * H, 14, 25, 5, 16, 4]])   # nen 4h cuoi chua du (2 gio)

    def test_nen(self):
        self.assertEqual(CT.nen(self.g, {'symbol': 'BTCUSDT'}), dict(co=False))
        tao_db(self.g)
        with self.assertRaises(ValueError):
            CT.nen(self.g, {'khung': '5m'})
        with self.assertRaises(ValueError):
            CT.nen(self.g, {'symbol': "BTC';--"})
        os.makedirs(os.path.join(self.g, 'reports'))
        with open(os.path.join(self.g, 'reports', 'rs_vs_btc.csv'), 'w', encoding='utf-8') as f:
            f.write('symbol,price,beta,corr,score,rank,alpha_1d\nBTCUSDT,1,1.2,0.8,75.5,3,0.01\n')
        d = CT.nen(self.g, {'symbol': 'btcusdt', 'khung': '1d'})
        self.assertTrue(d['co'])
        self.assertEqual([x[0] for x in d['nen']], [T0, T0 + 24 * H, T0 + 48 * H])
        self.assertEqual(d['nen'][1][1:5], [124, 152, 119, 148])                    # mo, cao, thap, dong ngay 2
        self.assertEqual([f['horizon'] for f in d['du_bao']], ['1h', '1d', '1m'])                  # ban moi nhat, theo thu tu khung
        self.assertEqual(d['du_bao'][1]['price_now'], 160)
        self.assertEqual((d['rs']['score'], d['rs']['beta'], d['rs']['rank']), (75.5, 1.2, 3.0))
        self.assertEqual(len(CT.nen(self.g, {'khung': '1h'})['nen']), 60)
        self.assertFalse(CT.nen(self.g, {'symbol': 'ETHUSDT'})['co'])


class CanhBao(unittest.TestCase):
    def setUp(self):
        self.goc_cu = C.GOC
        self.g = tempfile.mkdtemp()
        C.GOC = self.g
        self.m = C._cb()

    def tearDown(self):
        C.GOC = self.goc_cu
        C._cb()
        shutil.rmtree(self.g, ignore_errors=True)

    def test_luu_sua_xoa(self):
        self.assertEqual(C.canh_bao_ds({})['quy_tac'], [])
        for xau in (dict(coin='BTC', loai='x', nguong=1), dict(coin='BTC', loai='gia_tren', nguong='abc'), dict(coin='B;T', loai='gia_tren', nguong=1),
                    dict(coin='BTC', loai='ngoai_vung', khung='2h', vung='90'), dict(coin='BTC', loai='btc_hoi', nguong=3), dict(coin='BTC', loai='gia_tren', nguong=-1)):
            with self.assertRaises(ValueError):
                C.canh_bao_luu(dict(xau, lenh='canh_bao_luu'))
        r = C.canh_bao_luu(dict(lenh='canh_bao_luu', coin='btc', loai='gia_tren', nguong='65.000,5'.replace('.', ''), telegram=1, nhac_lai_phut=1))
        q = r['quy_tac'][0]
        self.assertEqual((q['coin'], q['nguong'], q['nhac_lai_phut'], q['telegram']), ('BTCUSDT', 65000.5, 5, True))   # toi thieu 5 phut
        self.assertIn('BTC lên tới', q['mo_ta'])
        r = C.canh_bao_luu(dict(lenh='canh_bao_luu', coin='ETH', loai='ngoai_vung', khung='1d', vung=70))
        self.assertEqual(r['quy_tac'][1]['mo_ta'], 'ETH ra ngoài vùng 70% dự báo 1 ngày')
        i = q['id']
        C.canh_bao_luu(dict(lenh='canh_bao_luu', id=i, bat=0))
        self.assertFalse(C.canh_bao_ds()['quy_tac'][0]['bat'])
        C.canh_bao_luu(dict(lenh='canh_bao_luu', id=i, xoa=1))
        self.assertEqual([x['coin'] for x in C.canh_bao_ds()['quy_tac']], ['ETHUSDT'])
        with self.assertRaises(ValueError):
            C.canh_bao_luu(dict(lenh='canh_bao_luu', id='khong_co', bat=1))

    def test_bao_chong_lap_va_telegram(self):
        gui = []
        r = C.canh_bao_luu(dict(coin='BTC', loai='gia_duoi', nguong=100, telegram=1, nhac_lai_phut=60))['quy_tac'][0]
        f = lambda t: (gui.append(t), True)[1]   # noqa: E731
        self.assertTrue(self.m.bao(r['id'], 'BTC = 99', bay_gio=1000, gui=f)['da_bao'])
        self.assertFalse(self.m.bao(r['id'], 'BTC = 98', bay_gio=1000 + 59 * 60000, gui=f)['da_bao'])   # trong 60 phut -> bo qua
        self.assertTrue(self.m.bao(r['id'], 'BTC = 97', bay_gio=1000 + 61 * 60000, gui=f)['telegram'])
        self.assertEqual(len(gui), 2)
        self.assertIn('không phải khuyến nghị đầu tư', gui[0])
        d = C.canh_bao_ds()
        self.assertEqual(d['quy_tac'][0]['lan_cuoi'], 1000 + 61 * 60000)
        self.assertEqual([x['noi_dung'] for x in d['nhat_ky']], ['BTC = 97', 'BTC = 99'])           # moi nhat truoc
        self.assertFalse(d['co_telegram'])                                                          # chua co .env
        with open(os.path.join(self.g, '.env'), 'w') as fh:
            fh.write('TELEGRAM_BOT_TOKEN=123456789:AAxxxx\nTELEGRAM_CHAT_ID=1\n')                     # con la mau -> khong tinh
        self.assertFalse(C.canh_bao_ds()['co_telegram'])

    def test_danh_gia(self):
        dg = self.m.danh_gia
        self.assertIsNone(dg(dict(coin='BTCUSDT', loai='gia_tren', nguong=100), 99))
        self.assertIn('≥', dg(dict(coin='BTCUSDT', loai='gia_tren', nguong=100), 100))
        self.assertIn('≤', dg(dict(coin='BTCUSDT', loai='gia_duoi', nguong=100), 90))
        self.assertIn('-10.0%', dg(dict(coin='BTCUSDT', loai='bien_dong_24h', nguong=5), 90, 100))
        self.assertIsNone(dg(dict(coin='BTCUSDT', loai='bien_dong_24h', nguong=5), 97, 100))
        v = dict(q05=80, q15=90, q85=110, q95=120)
        self.assertIn('TRÊN vùng 70%', dg(dict(coin='BTCUSDT', loai='ngoai_vung', khung='1d', vung='70'), 111, vung=v))
        self.assertIsNone(dg(dict(coin='BTCUSDT', loai='ngoai_vung', khung='1d', vung='90'), 111, vung=v))
        self.assertIn('DƯỚI vùng 90%', dg(dict(coin='BTCUSDT', loai='ngoai_vung', khung='1d', vung='90'), 79, vung=v))

    def test_kiem_tra_lich(self):
        tao_db(self.g)                         # gia dong cuoi = 160, 24 gio truoc = 136, du bao 1d moi nhat q15/q85 = 144/176
        for q in (dict(coin='BTC', loai='gia_tren', nguong=150), dict(coin='BTC', loai='gia_tren', nguong=500), dict(coin='BTC', loai='bien_dong_24h', nguong=10),
                  dict(coin='BTC', loai='ngoai_vung', khung='1d', vung='70'), dict(coin='BTC', loai='btc_hoi', nguong=1), dict(coin='ETH', loai='gia_tren', nguong=1)):
            C.canh_bao_luu(q)
        gui = []
        ra = self.m.kiem_tra_lich(gui=lambda t: gui.append(t) or True)
        self.assertEqual(len(ra), 2)                                                                 # gia >= 150 va +17,6%/24h
        self.assertTrue(any('≥ 150' in x for x in ra) and any('+17.6%' in x for x in ra))
        self.assertEqual(gui, [])                                                                    # khong chon Telegram
        self.assertEqual(self.m.kiem_tra_lich(), [])                                                 # chong lap
        self.assertEqual({x['nguon'] for x in C.canh_bao_ds()['nhat_ky']}, {'lich'})

    def test_trang_dang_ky(self):
        for k in ('nen', 'canh_bao_ds'):
            self.assertIn(k, C.TRANG['get'])
        for k in ('canh_bao_luu', 'canh_bao_bao'):
            self.assertIn(k, C.TRANG['post'])
            self.assertEqual(C.TRANG['quyen'][k], ('SO_HOA', 'GHI'))
        for x in ('id="cnCTThe"', 'id="cnCB"', 'id="cnDGN"'):
            self.assertIn(x, C.TRANG['html'])
        self.assertIn('function cnDienGiai', C.TRANG['js'])
        self.assertIn('cnCBTai()', C.TRANG['khoi_dong'])
        r = C.canh_bao_luu(dict(lenh='canh_bao_luu', coin='BTC', loai='gia_tren', nguong=1))
        self.assertTrue(C.canh_bao_bao(dict(lenh='canh_bao_bao', id=r['quy_tac'][0]['id'], noi_dung='x' * 500))['da_bao'])
        self.assertEqual(len(C.canh_bao_ds()['nhat_ky'][0]['noi_dung']), 300)


if __name__ == '__main__':
    unittest.main()
