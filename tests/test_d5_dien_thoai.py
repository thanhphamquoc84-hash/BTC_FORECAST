# -*- coding: utf-8 -*-
"""D5 - dung tren dien thoai: nut bam cua bot Telegram (ban phim tra loi theo ngu canh), trang co gon o man hinh hep. Chi thu vien chuan."""
import os, sys, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import lavita_bot_telegram as BOT


def nut(bp):
    return [[x['text'] for x in h] for h in bp['keyboard']]


class BanPhim(unittest.TestCase):
    def test_mac_dinh(self):
        bp = BOT.ban_phim('/trogiup', ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'XRPUSDT'])
        self.assertEqual(nut(bp), [['/btc', '/eth', '/sol', '/bnb'], ['/bantin', '/xuhuong', '/canhbao'], ['/danhmuc', '/chiso', '/trogiup']])
        self.assertTrue(bp['resize_keyboard'] and bp['is_persistent'])
        self.assertEqual(nut(BOT.ban_phim())[0], ['/btc'])                       # khong co danh sach -> BTC

    def test_theo_ngu_canh_coin(self):
        for cau in ('/eth', '/ETH 4h', '/ethusdt', '/bieudo eth', '/chiso eth 4h', '/eth@lavita_bot'):
            h = nut(BOT.ban_phim(cau, ['BTCUSDT', 'ETHUSDT']))
            self.assertEqual(h[0], ['/eth 4h', '/eth 1d', '/eth 1w'], cau)
            self.assertEqual(h[1], ['/eth', '/bieudo eth', '/chiso eth'], cau)
            self.assertEqual(h[2], ['/btc', '/eth'], cau)
        for cau in ('/xuhuong', '/chiso', '/bantin tuan', 'xin chào', '', '/bieudo', '/a-b'):
            self.assertEqual(len(nut(BOT.ban_phim(cau, ['BTCUSDT']))), 3, cau)     # lenh chung: khong co hang khung

    def test_moi_nut_la_lenh_bot_hieu(self):
        """Bam nut = gui dung dong chu tren nut -> tra_loi phai hieu (khong roi ve tro giup do sai cu phap)."""
        import tempfile
        with tempfile.TemporaryDirectory() as g:
            for h in nut(BOT.ban_phim('/eth', ['BTCUSDT', 'ETHUSDT'])):
                for t in h:
                    if t.startswith('/bieudo'):
                        continue                                                 # can thu vien ve
                    tl = BOT.tra_loi(t, g)
                    self.assertTrue(tl)
                    if t != '/trogiup':
                        self.assertNotEqual(tl, BOT.TRO_GIUP, t)

    def test_xu_ly_gan_ban_phim_vao_phan_cuoi(self):
        import tempfile
        gui = []
        with tempfile.TemporaryDirectory() as g:
            cn = [dict(update_id=5, message=dict(chat=dict(id=1), text='/trogiup')), dict(update_id=6, message=dict(chat=dict(id=2), text='/trogiup'))]
            off, tra, bo = BOT.xu_ly(cn, '1', lambda t, bp=None: gui.append((t, bp)), g, ban_phim=lambda text: BOT.ban_phim(text, ['BTCUSDT']))
        self.assertEqual((off, tra, bo), (7, 1, 1))                              # chat la: bo qua, khong gui nut
        self.assertEqual(len(gui), 1)
        self.assertEqual(nut(gui[0][1])[0], ['/btc'])
        cu = []
        BOT.xu_ly(cn[:1], '1', cu.append)                                        # cach goi cu (khong ban phim) van chay
        self.assertEqual(cu, [BOT.TRO_GIUP])

    def test_tro_giup_vua_man_hinh_nho(self):
        self.assertLess(max(len(d) for d in BOT.TRO_GIUP.split('\n')), 75)


class ManHinhHep(unittest.TestCase):
    def test_css_co_gon(self):
        with open(os.path.join(GOC, 'giao_dien', 'khung.css'), encoding='utf-8') as f:
            css = f.read()
        hep = css[css.index('@media (max-width:760px)'):]
        for can in ('.card{', 'overflow-x:auto', 'aside{position:fixed', 'input,select{max-width:100%}', 'pre{'):
            self.assertIn(can, hep, can)

    def test_trang_moi_khong_dat_be_ngang_cung(self):
        import re
        for ten in ('trang_chi_so', 'trang_canh_bao_tm'):
            m = __import__(ten)
            for w in re.findall(r'(?:min-)?width:\s*(\d+)px', m.TRANG['html'] + m.TRANG['js']):
                self.assertLessEqual(int(w), 360, '%s: be ngang cung %spx' % (ten, w))


if __name__ == '__main__':
    unittest.main()
