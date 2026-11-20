# -*- coding: utf-8 -*-
"""Kiem thu trang Bao cao tuan (giao_dien/trang_bao_cao_tuan.py, P4): gop do trung tuan, HTML bao cao, ten tep an toan, in PDF bang Edge."""
import os, shutil, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'giao_dien'))
import trang_bao_cao_tuan as B   # noqa: E402

N = B.NGAY
DEN = 1000 * N


def du_lieu_gia():
    ls = [[DEN - (30 - i) * N, 100 + i] for i in range(31)]           # 100 -> 130
    k = dict(hz='1d', ten='1 ngày', q05=90, q15=95, q50=100, q85=105, q95=110, p_up=0.6, hien_xs=True, xs_dat=True)
    return dict(
        luc=DEN, xu_huong=None,
        du_bao=dict(co=True, tao_luc=DEN, watch=[dict(symbol='BTCUSDT', gia=130, khung=[k])], lich_su={'BTCUSDT': ls}),
        do_trung=dict(co=True, tong={'1d': dict(n=10, hit70=.7, hit90=.9, huong=.5)}, cho={'1d': 3},
                      ngay={'1d': [[DEN - 20 * N, 4, 0.5, 1.0, 0.5], [DEN - 2 * N, 2, 1.0, 1.0, 0.0], [DEN - N, 2, 0.5, 0.5, 1.0]]}),
        suc_khoe=dict(co=True, coin=['BTCUSDT'], o={'BTCUSDT': {'1d': dict(mau='vang', kd=dict(chon=dict(n=5, hit70=.66, hit90=.85)))}},
                      canh_bao=['BTC 1 ngày: thấp'], kiem_dinh=dict(tao_luc=DEN)))


class TestBaoCaoTuan(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp()
        self.goc = B.T.GOC
        B.T.GOC = self.td

    def tearDown(self):
        B.T.GOC = self.goc
        shutil.rmtree(self.td, ignore_errors=True)

    def test_tuan_va_doi(self):
        t = B._tuan(du_lieu_gia()['do_trung'], DEN)['1d']
        self.assertEqual(t['n'], 4)                                       # chi 2 ngay trong 7 ngay qua
        self.assertAlmostEqual(t['hit70'], 0.75); self.assertAlmostEqual(t['hit90'], 0.75); self.assertAlmostEqual(t['huong'], 0.5)
        ls = du_lieu_gia()['du_bao']['lich_su']['BTCUSDT']
        self.assertAlmostEqual(B._doi(ls, 7), 130 / 123 - 1)
        self.assertIsNone(B._doi(ls[:1], 7))
        self.assertEqual(B._g(61643.2), '61.643'); self.assertEqual(B._g(72.534), '72,53'); self.assertEqual(B._p(0.137, 1), '+13,7%')

    def test_html(self):
        h = B.lam_html(du_lieu_gia())
        for s in ('báo cáo tuần', '1. Giá', '2. Dự báo', '3. Độ trúng', '4. Sức khỏe', '5. Xu hướng', 'không phải khuyến nghị đầu tư',
                  '95,00 – 105,00', 'tăng 60,0%', '75,0%', 'theo dõi', 'BTC 1 ngày: thấp', '<svg', 'Chưa có (phần Xu hướng'):
            self.assertIn(s, h)
        d = du_lieu_gia(); d['du_bao'] = dict(co=False); d['do_trung'] = dict(co=False); d['suc_khoe'] = dict(_loi='x')
        d['xu_huong'] = '<p>XH-P1</p>'
        h = B.lam_html(d)                                                 # thieu so lieu -> ghi "chua co", khong loi
        self.assertIn('Chưa có dự báo', h); self.assertIn('Chưa có kết quả kiểm định lùi', h); self.assertIn('XH-P1', h)

    def test_ten_tep_an_toan(self):
        os.makedirs(B.THU_MUC_RA())
        with open(os.path.join(B.THU_MUC_RA(), 'bao_cao_tuan_261120.pdf'), 'wb') as f:
            f.write(b'%PDF-x')
        self.assertEqual(B.tai({'ten': 'bao_cao_tuan_261120.pdf'})['_tep'][0], b'%PDF-x')
        for x in ('../../config.yaml', 'bao_cao_tuan_261121.pdf', 'x.pdf', ''):
            with self.assertRaises(ValueError):
                B.tai({'ten': x})
        self.assertEqual([x['ten'] for x in B.ds()['ds']], ['bao_cao_tuan_261120.pdf'])
        with mock.patch.object(B.T.BM, 'doc', return_value=(None, None)):
            with self.assertRaises(RuntimeError):
                B.gui_tg({'ten': 'bao_cao_tuan_261120.pdf'})

    def test_tao_pdf(self):
        if not B.tim_trinh_duyet():
            self.skipTest('máy không có Edge / Chrome')
        with mock.patch.object(B, 'du_lieu', du_lieu_gia):
            r = B.tao_pdf()
        p = os.path.join(B.THU_MUC_RA(), r['ten'])
        with open(p, 'rb') as f:
            self.assertEqual(f.read(5), b'%PDF-')

    def test_dang_ky(self):
        self.assertEqual(B.TRANG['ma'], 'bao-cao-tuan')
        self.assertIn('id="p-bao-cao-tuan"', B.TRANG['html'])
        self.assertEqual(set(B.TRANG['get']), {'ds', 'xem', 'tai'}); self.assertEqual(set(B.TRANG['post']), {'tao_pdf', 'gui_tg'})


if __name__ == '__main__':
    unittest.main()
