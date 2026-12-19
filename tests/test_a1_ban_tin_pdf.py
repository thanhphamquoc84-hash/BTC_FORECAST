# -*- coding: utf-8 -*-
"""A1 (19/12/2026) - ban tin sang bang PDF theo mau chung (o KET LUAN + muc danh so), gui 07:00 bang tep; /bantin = PDF, /bantin chu = ban chu."""
import os, shutil, sys, tempfile, time, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'lavita', 'tin'))

from lavita.tin import lavita_ban_tin_pdf as BTP     # noqa: E402


class BanTinPdf(unittest.TestCase):
    def test_gon_muc(self):
        d = ['TIÊU ĐỀ', '• a', '  ↳ Ý nghĩa: x', '  dòng nối của giải thích', '• b', '  ⚠ cảnh báo', '  – con', '  ↳ Tác động: y']
        self.assertEqual(BTP.gon_muc(d), ['• a', '• b', '  ⚠ cảnh báo', '  – con'])

    def test_tao_pdf(self):
        try:
            import matplotlib                                    # noqa: F401
        except ImportError:
            self.skipTest('khong co matplotlib')
        g = tempfile.mkdtemp(prefix='a1_')
        try:
            bay = int(time.time() * 1000)
            lq = dict(tu=bay, den=bay, luc=bay, loi=[], nguon={}, ds={1: [dict(t_vao=bay, chieu=1, gia_vao=1.0, lai=0.01, dong=True, t_ra=bay, ly_do='chốt lời')]})
            p, chu, ten = BTP.tao_pdf(GOC, os.path.join(g, 'bt.pdf'), bay, coins=['BTCUSDT'], _lq=lq, _bo_anh=lambda goc, c: [])
            self.assertEqual(open(p, 'rb').read(5), b'%PDF-')
            self.assertTrue(ten.startswith('ban_tin_sang_'))
            self.assertIn('không phải khuyến nghị đầu tư', chu)
        finally:
            shutil.rmtree(g, ignore_errors=True)

    def test_gui_07h_dung_pdf_loi_thi_ve_chu(self):
        import lavita_ban_tin as BT
        goc_pdf, goc_doc = BT.gui_pdf, BT.doc
        da = []
        try:
            BT.doc = lambda goc=None: dict(kieu='gop', pdf=True, hinh=False, bat=True)
            BT.gui_pdf = lambda *a, **k: da.append('pdf') or True
            self.assertTrue(BT.gui(GOC, coins=['BTCUSDT']))
            self.assertEqual(da, ['pdf'])
            BT.gui_pdf = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('x'))
            chu = []
            BT.gui(GOC, coins=['BTCUSDT'], gui_ham=lambda t: chu.append(t) or True)       # co gui_ham (test / ban chu) -> khong di duong PDF
            self.assertTrue(chu)
        finally:
            BT.gui_pdf, BT.doc = goc_pdf, goc_doc

    def test_bot_bantin(self):
        import lavita_bot_telegram as BOT
        goc_tao = BTP.tao_pdf
        BTP.tao_pdf = lambda *a, **k: ('x.pdf', 'chu', 'ban_tin_sang_x.pdf')
        try:
            self.assertEqual(BOT.tra_loi('/bantin', GOC), dict(tep='x.pdf', ten='ban_tin_sang_x.pdf', chu='chu'))
            self.assertIsInstance(BOT.tra_loi('/bantin gon', GOC), str)
        finally:
            BTP.tao_pdf = goc_tao


if __name__ == '__main__':
    unittest.main()
