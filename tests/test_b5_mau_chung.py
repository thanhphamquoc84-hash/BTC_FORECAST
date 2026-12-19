# -*- coding: utf-8 -*-
"""B5 (19/12/2026) - mau chung cho tin chu cua bot: lavita_mau.tin / chuan_hoa, /suckhoe, /canhbao."""
import os
import sys
import unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
from lavita.tin import lavita_mau as M      # noqa: E402

T0 = 1795300000000


class Tin(unittest.TestCase):
    def test_tin(self):
        t = M.tin('Thu', 'Ket luan', [('muc a', ['x', '   y']), ('muc b', ['z'])], luc=T0, luc_so_lieu=T0, ghi='giai thich').split('\n')
        self.assertRegex(t[0], r'^THU – \d\d:\d\d \d\d/\d\d$')
        self.assertEqual(t[1], 'KẾT LUẬN: Ket luan.')
        self.assertEqual(t[3:5], ['1) MUC A', '   • x'])
        self.assertEqual(t[5], '   y')
        self.assertEqual(t[-2], 'giai thich')
        self.assertTrue(t[-1].startswith('Số liệu ') and t[-1].endswith(M.MIEN_TRU))
        he = M.tin('May', 'On', [('a', ['b'])], luc=T0, mien_tru=False).split('\n')
        self.assertTrue(he[-1].startswith('Kiểm tra lúc '))
        self.assertNotIn('khuyến nghị', '\n'.join(he))

    def test_chuan_hoa(self):
        cu = 'BẢN TIN SÁNG – thứ Bảy 19/12/2026\n\nTÓM TẮT\n• BTC 100.\n• Xu hướng BTC: tăng.\n\nXU HƯỚNG (1h 4h · ▲ tăng)\nBTC   ▲ ▲\n  ghi chu\n\nTham khảo, không phải khuyến nghị đầu tư.'
        t = M.chuan_hoa(cu, T0, T0, nhan='gọn').split('\n')
        self.assertTrue(t[0].startswith('BẢN TIN SÁNG (GỌN) – '))
        self.assertEqual(t[1], 'KẾT LUẬN: BTC 100; xu hướng BTC: tăng.')
        self.assertIn('1) TÓM TẮT', t)
        self.assertIn('2) XU HƯỚNG (1h 4h · ▲ tăng)', t)
        self.assertIn('BTC   ▲ ▲', t)                                           # bang khong bi coi la muc
        self.assertIn('   • BTC 100.', t)
        self.assertEqual(sum('khuyến nghị' in x for x in t), 1)
        self.assertTrue(t[-1].startswith('Số liệu '))


if __name__ == '__main__':
    unittest.main()
