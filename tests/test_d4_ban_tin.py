# -*- coding: utf-8 -*-
"""D4 - ban tin sang / tuan qua Telegram: noi dung, gui moi ngay 1 lan dung gio, khong gui trung, cau hinh, bot /bantin. Chi thu vien chuan."""
import datetime, json, os, sqlite3, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import lavita_ban_tin as BT

GIO = 3600000


def ms(nam, thang, ngay, gio, phut=0):
    return int(datetime.datetime(nam, thang, ngay, gio, phut).timestamp() * 1000)       # gio may (nhu lich Windows)


def tao(g, bay_gio):
    os.makedirs(os.path.join(g, 'data'))
    os.makedirs(os.path.join(g, 'reports'))
    c = sqlite3.connect(os.path.join(g, 'data', 'btc.sqlite'))
    c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, volume REAL, quote_volume REAL, taker_buy_base REAL)')
    c.execute('CREATE TABLE forecasts (id INTEGER PRIMARY KEY, symbol TEXT, created_ts INTEGER, horizon TEXT, hit70 INTEGER, hit90 INTEGER, up_correct INTEGER, scored_ts INTEGER)')
    t0 = bay_gio // GIO * GIO - 200 * GIO
    for s, p0 in (('BTCUSDT', 50000.0), ('ETHUSDT', 2000.0)):
        c.executemany('INSERT INTO klines VALUES (?,?,?,?,?,?,?,?,?,?)', [(s, '1h', t0 + i * GIO, p0, p0, p0, p0 * (1 + i / 1000), 1, 1, 1) for i in range(200)])
    c.executemany('INSERT INTO forecasts (symbol, created_ts, horizon, hit70, hit90, up_correct, scored_ts) VALUES (?,?,?,?,?,?,?)',
                  [('BTCUSDT', bay_gio - 2 * 24 * GIO, '1d', i % 4 != 0, 1, i % 2, bay_gio - 24 * GIO) for i in range(8)] +
                  [('BTCUSDT', bay_gio - 20 * 24 * GIO, '1d', 0, 0, 0, bay_gio - 19 * 24 * GIO)])          # qua 7 ngay: khong tinh
    c.commit()
    c.close()
    with open(os.path.join(g, 'reports', 'xu_huong_hien_tai.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(coin=dict(BTCUSDT={k: dict(state=1) for k in BT.KHUNG}, ETHUSDT={'1h': dict(state=-1), '1d': dict(state=0)})), f)


COINS = ['BTCUSDT', 'ETHUSDT']


class NoiDung(unittest.TestCase):
    def test_ban_sang(self):
        with tempfile.TemporaryDirectory() as g:
            b = ms(2026, 11, 23, 7, 5)                                             # thu Hai
            tao(g, b)
            t = BT.noi_dung(g, b, coins=COINS)
            self.assertTrue(t.startswith('BẢN TIN SÁNG – thứ Hai 23/11/2026'))
            self.assertIn('• BTC ', t)
            self.assertIn('24 giờ +', t)
            self.assertIn('BTC   ▲ ▲ ▲ ▲ ▲ ▲', t)
            self.assertIn('ETH   ▼ · · ▬ · ·', t)
            self.assertIn('CẢNH BÁO 24 GIỜ QUA: không có', t)
            self.assertNotIn('TUẦN QUA', t)
            self.assertNotIn('DANH MỤC', t)                                        # chua nhap danh muc -> khong co muc nay
            self.assertTrue(t.endswith('Tham khảo, không phải khuyến nghị đầu tư.'))
            self.assertLess(len(t), 2500)
            for cam in ('nên mua', 'nên bán'):
                self.assertNotIn(cam, t.lower())

    def test_ban_tuan(self):
        with tempfile.TemporaryDirectory() as g:
            b = ms(2026, 11, 22, 8)                                                # Chu nhat
            tao(g, b)
            t = BT.noi_dung(g, b, tuan=True, coins=COINS)
            self.assertTrue(t.startswith('BẢN TIN TUẦN – Chủ nhật 22/11/2026'))
            self.assertIn('TUẦN QUA', t)
            self.assertIn('Dự báo khung 1 ngày (8 lần đã chấm): giá nằm trong vùng 70% ở 75% số lần, vùng 90% ở 100%, đoán chiều đúng 50%', t)
            self.assertIn('• Cảnh báo 7 ngày qua: không có', t)

    def test_thieu_du_lieu_van_ra_tin(self):
        with tempfile.TemporaryDirectory() as g:
            t = BT.noi_dung(g, ms(2026, 11, 23, 7), coins=COINS)                   # thu muc trong: khong CSDL, khong bao cao
            self.assertIn('BẢN TIN SÁNG', t)
            self.assertIn('không phải khuyến nghị', t)

    def test_so_cu(self):
        with tempfile.TemporaryDirectory() as g:
            b = ms(2026, 11, 23, 7)
            tao(g, b - 10 * GIO)                                                   # nen moi nhat cu 10 gio
            self.assertIn('SỐ CŨ', BT.noi_dung(g, b, coins=COINS))


class GuiTheoLich(unittest.TestCase):
    def test_moi_ngay_1_lan_dung_gio(self):
        with tempfile.TemporaryDirectory() as g:
            tao(g, ms(2026, 11, 23, 6))
            gui = []
            ham = lambda t: gui.append(t) or True                                  # noqa: E731
            self.assertIsNone(BT.moi_gio(g, ms(2026, 11, 23, 6, 5), ham, COINS))    # truoc 7 gio: chua gui
            self.assertEqual(BT.moi_gio(g, ms(2026, 11, 23, 7, 5), ham, COINS), 'ngay')
            self.assertEqual(len(gui), 1)
            self.assertIsNone(BT.moi_gio(g, ms(2026, 11, 23, 8, 5), ham, COINS))    # da gui hom nay
            self.assertIsNone(BT.moi_gio(g, ms(2026, 11, 23, 20, 5), ham, COINS))
            self.assertEqual(BT.moi_gio(g, ms(2026, 11, 24, 9, 5), ham, COINS), 'ngay')   # may bat muon: van gui (truoc 21 gio)
            self.assertEqual(len(gui), 2)
            self.assertIsNone(BT.moi_gio(g, ms(2026, 11, 25, 22, 5), ham, COINS))   # qua 21 gio: khong gui ban dem
            self.assertEqual(BT.doc(g)['da_gui_ngay'], '20261124')

    def test_chu_nhat_kem_tuan_va_gui_loi_thi_thu_lai(self):
        with tempfile.TemporaryDirectory() as g:
            tao(g, ms(2026, 11, 22, 7))
            gui = []
            self.assertIsNone(BT.moi_gio(g, ms(2026, 11, 22, 7, 5), lambda t: False, COINS))        # Telegram hong: chua danh dau da gui
            self.assertEqual(BT.doc(g)['da_gui_ngay'], '')
            self.assertEqual(BT.moi_gio(g, ms(2026, 11, 22, 8, 5), lambda t: gui.append(t) or True, COINS), 'tuan')
            self.assertIn('TUẦN QUA', gui[0])
            self.assertEqual(BT.doc(g)['da_gui_tuan'], '20261122')

    def test_cau_hinh(self):
        with tempfile.TemporaryDirectory() as g:
            tao(g, ms(2026, 11, 22, 7))
            self.assertEqual(BT.doc(g), BT.MAC_DINH)
            d = BT.luu_cau_hinh(dict(bat=False, gio=9, tuan=False, da_gui_ngay='x', la=1), g)
            self.assertEqual((d['bat'], d['gio'], d['tuan'], d['da_gui_ngay']), (False, 9, False, ''))
            self.assertIsNone(BT.moi_gio(g, ms(2026, 11, 22, 10), lambda t: True, COINS))           # tat: khong gui
            with self.assertRaises(ValueError):
                BT.luu_cau_hinh(dict(gio=23), g)
            BT.luu_cau_hinh(dict(bat=True), g)
            gui = []
            self.assertIsNone(BT.moi_gio(g, ms(2026, 11, 22, 8, 30), lambda t: gui.append(t) or True, COINS))   # chua toi 9 gio
            self.assertEqual(BT.moi_gio(g, ms(2026, 11, 22, 9, 30), lambda t: gui.append(t) or True, COINS), 'ngay')
            self.assertNotIn('TUẦN QUA', gui[0])                                                     # da tat ban tuan

    def test_loi_khong_nem(self):
        self.assertIsNone(BT.moi_gio(os.path.join(tempfile.gettempdir(), 'khong-co-thu-muc-nay', 'x'), ms(2026, 11, 23, 7), lambda t: 1 / 0, COINS))


class BotVaTrang(unittest.TestCase):
    def test_bot(self):
        import lavita_bot_telegram as BOT
        with tempfile.TemporaryDirectory() as g:
            b = ms(2026, 11, 23, 12)
            tao(g, b)
            t = BOT.tra_loi('/bantin chu', g, b)
            self.assertIn('BẢN TIN SÁNG', t)
            self.assertIn('không phải khuyến nghị', t)
            self.assertIn('TUẦN QUA', BOT.tra_loi('/bantin chu tuan', g, b))
            self.assertIn('/bantin', BOT.TRO_GIUP)

    def test_trang(self):
        import trang_canh_bao_tm as TM
        from unittest import mock
        self.assertEqual(set(TM.TRANG['get']), {'tt', 'ban_tin'})
        self.assertEqual(set(TM.TRANG['post']), {'luu', 'ban_tin_luu', 'ban_tin_gui'})
        self.assertIn('id="tmBT"', TM.TRANG['html'])
        with tempfile.TemporaryDirectory() as g:
            tao(g, ms(2026, 11, 23, 12))
            with mock.patch.object(TM, '_goc', lambda: g), mock.patch.object(TM.CB, '_watchlist', lambda goc=None: COINS):
                d = TM.ban_tin()
                self.assertEqual(d['cau_hinh']['gio'], 7)
                self.assertIn('BẢN TIN SÁNG', d['xem_thu'])
                self.assertIn('BẢN TIN TUẦN', TM.ban_tin(dict(tuan='1'))['xem_thu'])
                self.assertEqual(TM.ban_tin_luu(dict(gio=8, bat=True, la=2))['cau_hinh']['gio'], 8)
                def hong(*a):
                    raise RuntimeError('khong gui duoc tep')
                with mock.patch.object(BT, '_gui_mac_dinh', lambda t: True), mock.patch.object(BT, '_gui_tep_mac_dinh', lambda p, ten, chu: True):
                    self.assertTrue(TM.ban_tin_gui({})['da_gui'])           # A1: gui thu = PDF
                with mock.patch.object(BT, '_gui_mac_dinh', lambda t: False), mock.patch.object(BT, '_gui_tep_mac_dinh', hong):
                    self.assertFalse(TM.ban_tin_gui({})['da_gui'])          # PDF hong -> ve ban chu -> cung hong
                self.assertEqual(BT.doc(g)['da_gui_ngay'], '')                     # gui thu khong tinh la ban tin cua ngay


if __name__ == '__main__':
    unittest.main()
