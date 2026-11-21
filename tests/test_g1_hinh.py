# -*- coding: utf-8 -*-
"""G1 - hinh anh + giai thich cho Telegram: 3 hinh ve duoc tu du lieu, loi giai thich vua khung Telegram, ban tin gui hinh truoc chu,
hinh loi khong lam hong ban tin, bot /hinh + /vunggia, muc moi cua ban tin co 'Cach doc'."""
import json, os, shutil, sqlite3, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
import numpy as np
import lavita_ban_tin as BT
import lavita_bien_do as BD
import lavita_bot_telegram as BOT
import lavita_hinh as HI
import lavita_moc_gia as MG

GIO = BD.GIO
T0 = 1790000000000 // GIO * GIO
N = 2300
PNG = b'\x89PNG\r\n\x1a\n'


def tao_goc():
    g = tempfile.mkdtemp()
    for tm in ('data', 'thong_ke', 'reports'):
        os.makedirs(os.path.join(g, tm))
    shutil.copy(os.path.join(GOC, 'thong_ke', 'bien_do.json'), os.path.join(g, 'thong_ke'))
    shutil.copy(os.path.join(GOC, 'thong_ke', 'moc_gia.json'), os.path.join(g, 'thong_ke'))
    c = sqlite3.connect(os.path.join(g, 'data', 'btc.sqlite'))
    c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, volume REAL)')
    c.execute('CREATE TABLE forecasts (symbol TEXT, created_ts INTEGER, horizon TEXT, target_ts INTEGER, price_now REAL, q05 REAL, q15 REAL, q50 REAL, q85 REAL, q95 REAL)')
    for k, (coin, gia0) in enumerate((('BTCUSDT', 60000.0), ('ETHUSDT', 1700.0))):
        r = np.random.default_rng(k + 1)
        d = gia0 * np.exp(np.cumsum(r.normal(0, 0.008, N)))
        for i, x in enumerate(d):
            c.execute('INSERT INTO klines VALUES (?,?,?,?,?,?,?,?)', (coin, '1h', T0 + i * GIO, x, x * 1.003, x * 0.997, x, 1))
        luc = T0 + N * GIO
        for hz, h in (('1h', 1), ('4h', 4), ('8h', 8), ('1d', 24), ('1w', 168)):
            c.execute('INSERT INTO forecasts VALUES (?,?,?,?,?,?,?,?,?,?)', (coin, luc, hz, luc + h * GIO, d[-1], d[-1] * 0.9, d[-1] * 0.96, d[-1], d[-1] * 1.04, d[-1] * 1.1))
    c.commit()
    c.close()
    with open(os.path.join(g, 'reports', 'xu_huong_hien_tai.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(coin={'BTCUSDT': {k: dict(state=-1) for k in ('1h', '4h', '8h', '1d', '1w', '1m')}, 'ETHUSDT': {'1h': dict(state=1), '1d': dict(state=0)}}), f)
    bay_gio = T0 + N * GIO + 5
    MG.tinh_hien_tai(g, coins=['BTCUSDT', 'ETHUSDT'], bay_gio=bay_gio)
    return g, bay_gio


class Hinh(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g, cls.bay_gio = tao_goc()
        cls.ds = HI.bo_anh(cls.g, ['BTCUSDT', 'ETHUSDT'])

    def test_ve_du_3_hinh_png(self):
        self.assertEqual(len(self.ds), 3)
        for x in self.ds:
            self.assertTrue(x['anh'].startswith(PNG))
            self.assertGreater(len(x['anh']), 15000)

    def test_loi_giai_thich(self):
        dau = ('TOÀN CẢNH', 'VÙNG GIÁ BTC', 'BTC GIỮA ĐÁY VÀ ĐỈNH')
        for x, d in zip(self.ds, dau):
            self.assertTrue(x['chu'].startswith(d), x['chu'][:40])
            self.assertLessEqual(len(x['chu']), 1000)                       # chu thich anh Telegram toi da 1024 ky tu
            self.assertGreater(len(x['chu']), 300)                         # giai thich chi tiet, khong chi 1 dong
            self.assertIn('không phải khuyến nghị đầu tư', x['chu'])
            for cam in ('nên mua', 'nên bán', 'Nên mua', 'Nên bán'):
                self.assertNotIn(cam, x['chu'])
        self.assertIn('7/10 lần', self.ds[1]['chu'])
        self.assertIn('KHÔNG có nghĩa sẽ bật lại', self.ds[2]['chu'])

    def test_thieu_du_lieu_thi_bo_qua_khong_loi(self):
        t = tempfile.mkdtemp()
        self.assertEqual(HI.bo_anh(t, ['BTCUSDT']), [])
        self.assertIsNone(HI.anh_vung_gia(self.g, 'KHONGCOUSDT'))
        self.assertTrue(HI.anh_vung_gia(self.g, 'ETHUSDT')['chu'].startswith('VÙNG GIÁ ETH'))


class BanTin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g, cls.bay_gio = tao_goc()

    def test_muc_moi_co_cach_doc(self):
        t = BT.noi_dung(self.g, self.bay_gio, coins=['BTCUSDT', 'ETHUSDT'])
        for can in ('VÙNG GIÁ 24 GIỜ TỚI (mức 70%)', 'MỐC GIÁ BTC GẦN NHẤT', 'BTC SO VỚI ĐÁY / ĐỈNH', '/hinh', '/giaithich'):
            self.assertIn(can, t, can)
        self.assertGreaterEqual(t.count('Cách đọc:'), 3)
        for cam in ('nên mua', 'nên bán'):
            self.assertNotIn(cam, t)

    def test_muc_tinh_huong(self):
        import lavita_theo_doi as TD
        g = tempfile.mkdtemp()
        self.assertEqual(BT.muc_tinh_huong(g), [])                           # so chua bat dau -> khong noi gi
        d = TD.doc(g)
        d['bat_dau'] = T0
        TD._ghi(d, g)
        self.assertIn('hiện không coin nào', BT.muc_tinh_huong(g)[0])
        d['cho'].append(dict(k='th', coin='ETHUSDT', ma='rsi_20', luc=T0, gia=100.0, rsi=17.4))
        TD._ghi(d, g)
        ra = BT.muc_tinh_huong(g)
        self.assertIn('ETH (RSI 17)', ra[1])
        self.assertIn('Cách đọc:', ra[-1])

    def test_gui_hinh_truoc_roi_moi_gui_chu(self):
        thu_tu = []
        ok = BT.gui(self.g, self.bay_gio, gui_ham=lambda t: thu_tu.append('chu') or True, coins=['BTCUSDT'],
                    gui_anh=lambda a, c: thu_tu.append('anh') or True, bo_anh=lambda g, cs: [dict(anh=PNG, chu='a'), dict(anh=PNG, chu='b')])
        self.assertTrue(ok)
        self.assertEqual(thu_tu[:2], ['anh', 'anh'])
        self.assertIn('chu', thu_tu[2:])

    def test_hinh_loi_khong_lam_hong_ban_tin(self):
        def no(*a):
            raise RuntimeError('mat mang')
        chu = []
        self.assertTrue(BT.gui(self.g, self.bay_gio, gui_ham=lambda t: chu.append(t) or True, coins=['BTCUSDT'], gui_anh=no, bo_anh=lambda g, cs: [dict(anh=PNG, chu='a')]))
        self.assertTrue(chu)
        self.assertTrue(BT.gui(self.g, self.bay_gio, gui_ham=lambda t: True, coins=['BTCUSDT'], gui_anh=lambda a, c: True, bo_anh=no))

    def test_tat_hinh_trong_cau_hinh(self):
        with open(os.path.join(self.g, 'data', 'ban_tin.json'), 'w', encoding='utf-8') as f:
            json.dump(dict(BT.MAC_DINH, hinh=False), f)
        try:
            anh = []
            BT.gui(self.g, self.bay_gio, gui_ham=lambda t: True, coins=['BTCUSDT'], gui_anh=lambda a, c: anh.append(1), bo_anh=lambda g, cs: [dict(anh=PNG, chu='a')])
            self.assertEqual(anh, [])
        finally:
            os.remove(os.path.join(self.g, 'data', 'ban_tin.json'))

    def test_cach_goi_cu_khong_ve_hinh(self):
        """Test / ma cu goi gui(goc, gui_ham=...) khong truyen gui_anh: khong duoc tu ve hinh va gui ra ngoai."""
        goi = []
        BT.gui(self.g, self.bay_gio, gui_ham=lambda t: True, coins=['BTCUSDT'], bo_anh=lambda g, cs: goi.append(1) or [])
        self.assertEqual(goi, [])


class Bot(unittest.TestCase):
    def test_lenh_hinh_va_vunggia(self):
        g, bay_gio = tao_goc()
        tl = BOT.tra_loi('/vunggia eth', g, bay_gio)
        self.assertEqual(len(tl['ds_anh']), 1)
        self.assertTrue(tl['ds_anh'][0]['anh'].startswith(PNG))
        self.assertIn('Chưa có số liệu vùng giá của ABC', BOT.tra_loi('/vunggia abc', g, bay_gio))
        anh, chu = [], []
        cn = [dict(update_id=1, message=dict(chat=dict(id=1), text='/vunggia btc'))]
        BOT.xu_ly(cn, '1', chu.append, g, bay_gio, gui_anh=lambda a, c: anh.append(c))
        self.assertEqual(len(anh), 1)
        self.assertTrue(anh[0].startswith('VÙNG GIÁ BTC'))
        chu2 = []
        BOT.xu_ly(cn, '1', chu2.append, g, bay_gio)                          # khong co kenh gui anh -> van tra loi bang chu
        self.assertIn('Không gửi được ảnh', ' '.join(chu2))
        for lenh in ('/hinh', '/vunggia'):
            self.assertIn(lenh, BOT.TRO_GIUP)
        self.assertLess(max(len(d) for d in BOT.TRO_GIUP.split('\n')), 75)


if __name__ == '__main__':
    unittest.main()
