# -*- coding: utf-8 -*-
"""M1 - ban tin gon 30 phut: vi tri so voi khoang ngay, muc "dang chu y" (chay manh, ra / vao khoang, doi xu huong 4h), lich :00 / :30
(moi luot 1 lan, qua tre thi bo, gio yen lang khong gui), tat duoc, mat mang dung gia trong may, lenh /bantin30 chi doc. Khong can mang."""
import json, os, sqlite3, sys, tempfile, time, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
from lavita.tin import lavita_ban_tin_30 as B
import lavita_bot_telegram as BOT


def luc(gio, phut, ngay=16):
    return int(time.mktime((2026, 12, ngay, gio, phut, 0, 0, 0, -1)) * 1000)


CS = ['BTCUSDT', 'ETHUSDT']
KH = {'BTCUSDT': (90.0, 110.0), 'ETHUSDT': (9.0, 11.0)}


class NoiDung(unittest.TestCase):
    def test_vi_tri(self):
        self.assertEqual([B.vi_tri(g, (90.0, 110.0)) for g in (111, 89, 108, 92, 100)], ['tren', 'duoi', 'gan_tren', 'gan_duoi', 'giua'])
        self.assertIsNone(B.vi_tri(100, None))

    def test_ban_dau_khong_co_30p_va_khong_chu_y(self):
        t, moi = B.noi_dung(luc(15, 0), CS, {'BTCUSDT': (100.0, 0.01), 'ETHUSDT': (10.0, -0.02)}, KH, {'BTCUSDT': (1, -1)}, {})
        self.assertIn('Không có gì khác thường', t)
        self.assertNotIn('30p +', next(x for x in t.split('\n\n') if 'GIÁ' in x))
        self.assertIn('• BTC', t)
        self.assertIn('XH 4h▲ 1d▼', t)
        self.assertEqual(moi['BTCUSDT'], dict(gia=100.0, vt='giua', xh4=1))
        self.assertIn('không phải khuyến nghị', t)
        for cam in ('nên mua', 'nên bán', 'Nên mua', 'Nên bán'):
            self.assertNotIn(cam, t)

    def test_dang_chu_y(self):
        truoc = {'BTCUSDT': dict(gia=100.0, vt='giua', xh4=1), 'ETHUSDT': dict(gia=11.5, vt='tren', xh4=-1)}
        t, _ = B.noi_dung(luc(15, 30), CS, {'BTCUSDT': (112.0, 0.05), 'ETHUSDT': (10.5, 0.0)}, KH, {'BTCUSDT': (-1, -1), 'ETHUSDT': (-1, -1)}, truoc)
        self.assertIn('ĐÁNG CHÚ Ý', t)
        self.assertIn('BTC TĂNG 12,0% trong 30 phút.', t)
        self.assertIn('BTC vừa VƯỢT TRÊN khoảng ngày', t)
        self.assertIn('ETH đã quay lại trong khoảng ngày.', t)
        self.assertIn('ETH GIẢM 8,7% trong 30 phút.', t)
        self.assertIn('BTC: xu hướng 4 giờ đổi từ tăng sang giảm.', t)
        self.assertNotIn('ETH: xu hướng', t)

    def test_dong_vua_man_hinh(self):
        t, _ = B.noi_dung(luc(15, 0), CS, {'BTCUSDT': (100000.0, 0.01), 'ETHUSDT': (3500.0, -0.02)}, KH, {'BTCUSDT': (1, -1), 'ETHUSDT': (0, 1)},
                          {'BTCUSDT': dict(gia=99000.0), 'ETHUSDT': dict(gia=3510.0)})
        self.assertLess(max(len(x.strip()) for x in t.split('\n') if x.strip().startswith('•')), 75)


class MauChungA2(unittest.TestCase):
    """A2 (19/12/2026): mau chung + muc tin hieu 36 chien luoc."""
    def th(self, co):
        ds = {k: dict(dat=False, luc=[], chieu=[], gia=[]) for k in range(1, 37)}
        for so in co:
            ds[so] = dict(dat=True, luc=[luc(15, 0)], chieu=[1], gia=[47000.0])
        return dict(luc=luc(15, 0), tu=luc(14, 30), loi=[], nguon={}, ds=ds)

    def test_mau_va_tin_hieu(self):
        t, _ = B.noi_dung(luc(15, 0), CS, {'BTCUSDT': (100.0, 0.01)}, KH, {}, {'BTCUSDT': dict(gia=99.0)}, None,
                          self.th([5, 34]), {5: ('Bộ 5 lớp', 'KHÔNG CÓ LỢI THẾ'), 34: ('Thuận xu hướng mạnh', 'CÓ LỢI THẾ')})
        d = t.split('\n')
        self.assertTrue(d[0].startswith('BẢN TIN 30 PHÚT – 15:00'))
        self.assertTrue(d[1].startswith('KẾT LUẬN: '))
        self.assertIn('2/36 chiến lược có tín hiệu', d[1])
        self.assertIn('1) TÍN HIỆU CHIẾN LƯỢC', t)
        self.assertIn('• 34 Thuận xu hướng mạnh: mua 15:00 (47.000) – có lợi thế', t)
        self.assertIn('34 chiến lược còn lại: không có tín hiệu', t)
        self.assertIn('2) GIÁ', t)
        self.assertTrue(d[-1].startswith('Số liệu 15:00 · Số liệu tham khảo'))
        t, _ = B.noi_dung(luc(15, 0), CS, {'BTCUSDT': (100.0, 0.01)}, KH, {}, {}, None, self.th([]))
        self.assertIn('0/36 chiến lược có tín hiệu', t)
        self.assertIn('Cả 36 chiến lược: không có tín hiệu', t)
        self.assertNotIn('PDF phân tích', t)

    def test_pdf_chi_gui_khi_co_tin_hieu(self):
        from lavita.tin import lavita_bao_cao_pdf as BCP
        g = tempfile.mkdtemp()
        gui = []
        goc_lap = BCP.lap
        BCP.lap = lambda goc, b, duong_dan=None, _quet=None: ('x.pdf', 'chu', 'ten.pdf')
        try:
            self.assertEqual(BCP.moi_vong(g, lambda *a: gui.append(a), luc(15, 1), _quet=lambda goc, b: self.th([])), 'khong_co_tin_hieu')
            self.assertEqual(BCP.moi_vong(g, lambda *a: gui.append(a), luc(15, 31), _quet=lambda goc, b: self.th([7])), 'da_gui')
            self.assertEqual(len(gui), 1)
        finally:
            BCP.lap = goc_lap


class Lich(unittest.TestCase):
    def setUp(self):
        self.g = tempfile.mkdtemp()
        self.gui = []
        self.gia = lambda cs: {'BTCUSDT': (100.0, 0.0), 'ETHUSDT': (10.0, 0.0)}

    def chay(self, t, gia=None):
        return B.moi_vong(self.g, self.gui.append, t, CS, gia or self.gia, _quet=lambda g, b: None)      # khong do tin hieu (mang)

    def test_moi_luot_1_lan_qua_tre_thi_bo(self):
        self.assertEqual(self.chay(luc(15, 2)), 'da_gui')
        self.assertEqual(self.chay(luc(15, 9)), 'da_gui_luot_nay')
        self.assertEqual(self.chay(luc(15, 31)), 'da_gui')
        self.assertEqual(self.chay(luc(16, 12)), 'qua_tre')                          # may tat / mat mang qua 10 phut: khong gui bu
        self.assertEqual(len(self.gui), 2)
        d = B.doc(self.g)
        self.assertEqual(d['coin']['BTCUSDT']['gia'], 100.0)                          # luu gia de lan sau so "30p"

    def test_lan_sau_co_30p(self):
        self.chay(luc(15, 0))
        self.chay(luc(15, 30), lambda cs: {'BTCUSDT': (102.0, 0.0), 'ETHUSDT': (10.0, 0.0)})
        self.assertIn('30p +2,0%', self.gui[-1])
        self.assertIn('BTC TĂNG 2,0% trong 30 phút.', self.gui[-1])

    def test_gio_yen_lang_khong_gui(self):
        self.assertEqual(self.chay(luc(23, 0)), 'yen_lang')                          # mac dinh 22-7 gio (dung chung canh bao tu dong)
        self.assertEqual(self.chay(luc(6, 30, 17)), 'yen_lang')
        self.assertEqual(self.chay(luc(7, 0, 17)), 'da_gui')
        self.assertEqual(len(self.gui), 1)

    def test_tat(self):
        with open(os.path.join(self.g, 'data', 'ban_tin_30.json') if os.path.isdir(os.path.join(self.g, 'data')) else self._tao(), 'w', encoding='utf-8') as f:
            json.dump(dict(bat=False), f)
        self.assertEqual(self.chay(luc(15, 0)), 'tat')
        self.assertEqual(self.gui, [])

    def _tao(self):
        os.makedirs(os.path.join(self.g, 'data'))
        return os.path.join(self.g, 'data', 'ban_tin_30.json')

    def test_mat_mang_dung_gia_trong_may(self):
        os.makedirs(os.path.join(self.g, 'data'), exist_ok=True)
        c = sqlite3.connect(os.path.join(self.g, 'data', 'btc.sqlite'))
        c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, volume REAL)')
        t0 = luc(14, 0)
        c.executemany('INSERT INTO klines VALUES (?,?,?,?,?,?,?,?)', [('BTCUSDT', '1h', t0 - 24 * 3600000, 1, 1, 1, 90.0, 1), ('BTCUSDT', '1h', t0, 1, 1, 1, 99.0, 1)])
        c.commit()
        c.close()
        self.assertEqual(self.chay(luc(15, 0), lambda cs: {}), 'da_gui')
        self.assertIn('Mất mạng: dùng giá trong máy lúc 15:00', self.gui[-1])
        self.assertIn('24h +10,0%', self.gui[-1])
        self.assertNotIn('ETH', next(x for x in self.gui[-1].split('\n\n') if 'GIÁ' in x))

    def test_khong_co_gia_khong_gui(self):
        self.assertEqual(self.chay(luc(15, 0), lambda cs: {}), 'khong_co_gia')
        self.assertEqual(self.gui, [])


class Bot(unittest.TestCase):
    def test_lenh_bantin30_chi_doc_va_co_trong_tro_giup(self):
        self.assertIn('/bantin30', BOT.TRO_GIUP)
        self.assertLess(max(len(d) for d in BOT.TRO_GIUP.split('\n')), 75)
        self.assertIn('bantin30', BOT.LENH_CHUNG)
        cu = B.gia_truc_tiep
        B.gia_truc_tiep = lambda cs, _mo=None: {}
        try:
            with tempfile.TemporaryDirectory() as g:
                tl = BOT.tra_loi('/bantin30', g)
                self.assertNotEqual(tl, BOT.TRO_GIUP)
                self.assertFalse(os.path.exists(os.path.join(g, 'data', 'ban_tin_30.json')))     # chi doc: khong ghi trang thai
        finally:
            B.gia_truc_tiep = cu

    def test_gia_truc_tiep_doc_dung_khuon_binance(self):
        class R:
            def __init__(s, b):
                s.b = b
            def read(s):
                return s.b
            def __enter__(s):
                return s
            def __exit__(s, *a):
                return False
        url = []
        mo = lambda rq, timeout=0: url.append(rq.full_url) or R(json.dumps([dict(symbol='BTCUSDT', lastPrice='100.5', priceChangePercent='-1.25')]).encode())
        self.assertEqual(B.gia_truc_tiep(['BTCUSDT'], _mo=mo), {'BTCUSDT': (100.5, -0.0125)})
        self.assertIn('symbols=%5B%22BTCUSDT%22%5D', url[0])
        self.assertEqual(B.gia_truc_tiep(['BTCUSDT'], _mo=lambda *a, **k: (_ for _ in ()).throw(OSError())), {})


if __name__ == '__main__':
    unittest.main()
