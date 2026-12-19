# -*- coding: utf-8 -*-
"""K1 - ban tin GON de hieu (ban gui hang ngay): ngan, khong thuat ngu viet tat, khong loi khuyen, thieu du lieu khong nem loi;
gui theo lich va /bantin dung ban gon, /bantin daydu van ra ban day du nhu truoc."""
import os, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
sys.path.insert(0, os.path.join(GOC, 'tests'))
import lavita_ban_tin as BT                              # noqa: E402
from test_d4_ban_tin import tao, ms, COINS               # noqa: E402


class Gon(unittest.TestCase):
    def test_ban_sang_gon(self):
        with tempfile.TemporaryDirectory() as g:
            b = ms(2026, 11, 23, 7, 5)
            tao(g, b)
            t = BT.noi_dung_gon(g, b, coins=COINS)
            self.assertTrue(t.startswith('BẢN TIN SÁNG – thứ Hai 23/11/2026'))
            self.assertIn('TÓM TẮT', t)
            self.assertIn('• BTC đang ở ', t)
            self.assertIn('tăng ', t)
            self.assertIn('Xu hướng BTC: ngắn hạn tăng; trong ngày tăng; dài hạn tăng.', t)
            self.assertIn('CÁC COIN KHÁC', t)
            self.assertIn('• ETH ', t)
            self.assertIn('xu hướng ngày đi ngang', t)
            self.assertNotIn('HỆ THỐNG', t.replace('HỆ THỐNG: ⚠', ''))                 # he thong binh thuong thi khong noi
            self.assertTrue(t.endswith('Tham khảo, không phải khuyến nghị đầu tư.'))
            self.assertIn('/bantin daydu', t)
            self.assertLess(len(t), 1500)
            for cam in ('nên mua', 'nên bán', 'Cách đọc', '▲', '▼', '1h ', '4h ', '1d ', 'ADX '):
                self.assertNotIn(cam, t)

    def test_xu_huong_khong_dong_nhat_noi_ro_tung_khung(self):
        with tempfile.TemporaryDirectory() as g:
            b = ms(2026, 11, 23, 7, 5)
            tao(g, b)
            import json
            p = os.path.join(g, 'reports', 'xu_huong_hien_tai.json')
            with open(p, 'w', encoding='utf-8') as f:
                json.dump(dict(coin=dict(BTCUSDT={'1h': dict(state=1), '4h': dict(state=0), '8h': dict(state=-1), '1d': dict(state=-1), '1w': dict(state=-1)})), f)
            t = BT.noi_dung_gon(g, b, coins=COINS)
            self.assertIn('ngắn hạn chưa rõ (1 giờ tăng, 4 giờ đi ngang); trong ngày giảm; dài hạn giảm.', t)

    def test_thu_muc_trong_khong_nem_loi(self):
        with tempfile.TemporaryDirectory() as g:
            t = BT.noi_dung_gon(g, ms(2026, 11, 23, 7), coins=COINS)
            self.assertIn('BẢN TIN SÁNG', t)
            self.assertIn('không phải khuyến nghị', t)

    def test_so_cu_duoc_bao(self):
        with tempfile.TemporaryDirectory() as g:
            b = ms(2026, 11, 23, 7, 5)
            tao(g, b)
            self.assertIn('SỐ CŨ', BT.noi_dung_gon(g, b + 6 * 3600000, coins=COINS))

    def test_ban_tuan_co_tuan_qua(self):
        with tempfile.TemporaryDirectory() as g:
            b = ms(2026, 11, 22, 8)
            tao(g, b)
            t = BT.noi_dung_gon(g, b, tuan=True, coins=COINS)
            self.assertTrue(t.startswith('BẢN TIN TUẦN – Chủ nhật 22/11/2026'))
            self.assertIn('TUẦN QUA', t)

    def test_gui_theo_lich_dung_ban_gon(self):
        with tempfile.TemporaryDirectory() as g:
            b = ms(2026, 11, 23, 7, 5)
            tao(g, b)
            ra = []
            self.assertTrue(BT.gui(g, b, gui_ham=lambda t: ra.append(t) or True, coins=COINS))
            t = '\n'.join(ra)
            self.assertIn('TÓM TẮT', t)
            self.assertNotIn('XU HƯỚNG (1h 4h', t)

    def test_bot_gon_va_day_du(self):
        import lavita_bot_telegram as BOT
        with tempfile.TemporaryDirectory() as g:
            b = ms(2026, 11, 23, 12)
            tao(g, b)
            gon, day = BOT.tra_loi('/bantin gon', g, b), BOT.tra_loi('/bantin daydu', g, b)      # N2: /bantin mac dinh la ban gop
            self.assertIn('TÓM TẮT', gon)
            self.assertNotIn('TÓM TẮT', day)
            self.assertIn('XU HƯỚNG (1h 4h', day)                                     # ban day du giu nguyen nhu truoc
            self.assertLess(len(gon), len(day))
            self.assertIn('TUẦN QUA', BOT.tra_loi('/bantin chu tuan', g, b))
            self.assertIn('TUẦN QUA', BOT.tra_loi('/bantin daydu tuan', g, b))
            self.assertIn('daydu', BOT.TRO_GIUP)


if __name__ == '__main__':
    unittest.main()
