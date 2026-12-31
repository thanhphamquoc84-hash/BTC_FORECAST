# -*- coding: utf-8 -*-
"""Cong tac chung data/telegram.json (31/12/2026): tat -> khong ham nao goi mang Telegram, tu bat khong mo lai bot. Khong goi mang that."""
import json, os, sys, tempfile, unittest
from unittest import mock

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [GOC, os.path.join(GOC, 'giao_dien')]
import lavita_bi_mat as BM   # noqa: E402
import lavita_bot_telegram as BOT   # noqa: E402
import lavita_canh_bao_rieng as CB   # noqa: E402
import lavita_tu_bat as TB   # noqa: E402
import lavita_van_hanh as VH   # noqa: E402


class TatTelegram(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.g = t.name; os.makedirs(os.path.join(self.g, 'data'))
        self.p = os.path.join(self.g, 'data', 'telegram.json')
        for x in (mock.patch.object(BM, 'TEP_TAT', self.p), mock.patch.object(BM, 'doc', lambda: ('123456789:ABCDEFGHIJ', '1')),
                  mock.patch.object(VH, 'ghi', lambda *a, **k: None)):
            x.start(); self.addCleanup(x.stop)
        m = mock.patch('urllib.request.urlopen', side_effect=AssertionError('khong duoc goi mang'))
        self.mang = m.start(); self.addCleanup(m.stop)

    def dat(self, nd):
        with open(self.p, 'w', encoding='utf-8') as f:
            f.write(nd)

    def test_doc_cong_tac(self):
        self.assertFalse(BM.tg_tat())                          # chua co tep -> nhu cu
        for nd, kq in (('{"bat": false}', True), ('{"bat": true}', False), ('hong', True), ('[]', True)):
            self.dat(nd)
            self.assertEqual((BM.tg_tat(), TB.tg_tat(self.g)), (kq, kq), nd)

    def test_tat_thi_khong_gui(self):
        self.dat(json.dumps(dict(bat=False)))
        self.assertFalse(VH.gui_telegram('x'))
        self.assertFalse(CB.gui_telegram('x'))
        for f in (lambda: BOT.gui_anh_tg('t', '1', b'x'), lambda: BOT.gui_tep_tg('t', '1', b'x', 'a.pdf')):
            self.assertRaises(RuntimeError, f)
        self.assertEqual(BOT.vong_lap(self.g), 0)              # bot thoat ngay
        self.assertIn('đang tắt', BOT.kiem_ket_noi())
        import trang_bao_cao_tuan as BCT, trang_coin as TC, xac_thuc_google as XG
        self.assertRaisesRegex(RuntimeError, 'Đang tắt', BCT.gui_tg, {'ten': 'a.pdf'})
        ham = [v for k, v in vars(XG).items() if callable(v) and 'tele' in k.lower()]
        self.assertTrue(ham)
        ham[0]('a@b.c', 'A')
        self.assertTrue(TC.BM.trang_thai()['tat'])
        self.mang.assert_not_called()

    def test_tat_thi_khong_bat_lai_bot(self):
        self.dat('{"bat": false}')
        da = []
        ra = TB.kiem(self.g, cong=lambda: True, bot=lambda g: 'chet', bat=lambda *a: da.append(a))
        self.assertEqual(da, [])
        self.assertIn('tat theo', ra[1])


if __name__ == '__main__':
    unittest.main()
