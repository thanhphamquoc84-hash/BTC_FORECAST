# -*- coding: utf-8 -*-
"""N7 (19/12/2026) - /tuvan: tu van tung chien luoc (danh gia chung, luc nay, lenh 7 ngay + nguyen nhan, goi y)."""
import os, sys, time, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'lavita', 'tin'))

from lavita.tin import lavita_tu_van as TV          # noqa: E402

GIO = 3600000


def _x(tb, hon, tb12=None, so=200):
    return dict(so=1, ten='x', tong=dict(so=so, thang=0.5, tb=tb), ngau_nhien=dict(hon=hon),
                gan_12=dict(so=20, tb=tb12, thang=0.5) if tb12 is not None else {})


class TuVan(unittest.TestCase):
    def test_danh_gia(self):
        self.assertEqual(TV.danh_gia(_x(-0.001, 0.9))[0], 'KHÔNG CÓ LỢI THẾ')
        self.assertEqual(TV.danh_gia(_x(0.004, 0.5))[0], 'LỢI THẾ YẾU')
        self.assertEqual(TV.danh_gia(_x(0.004, 0.95, -0.002))[0], 'CÓ LỢI THẾ NHƯNG ĐANG YẾU ĐI')
        self.assertEqual(TV.danh_gia(_x(0.004, 0.95, 0.003))[0], 'CÓ LỢI THẾ')
        self.assertEqual(TV.danh_gia(_x(0.004, 0.95, so=10))[0], 'ÍT MẪU')

    def test_goi_y_theo_nguyen_nhan(self):
        g = TV.goi_y({}, 'CÓ LỢI THẾ', None, dict(thua={'BỊ QUÉT': 3, 'ĐÚNG HƯỚNG RỒI ĐẢO CHIỀU': 2, 'SAI HƯỚNG NGAY': 1}, thang={}))
        s = ' '.join(g)
        self.assertIn('cắt lỗ có thể quá gần', s)
        self.assertIn('hòa vốn', s)
        self.assertNotIn('sai hướng ngay từ đầu', s)

    def test_danh_sach_du_36(self):
        v = TV.danh_sach(GOC)
        if v.startswith('Chưa có'):
            self.skipTest('chua co ket qua chien luoc')
        for so in range(1, 37):
            self.assertIn('/tuvan %d –' % so, v)

    def test_tu_van_1_chien_luoc(self):
        bay = int(time.time() * 1000)
        q = dict(luc=bay, tu=bay - 30 * 60000, loi=[], nguon={}, ds={5: dict(dat=True, luc=[bay - 15 * 60000], chieu=[1], gia=[45000.0])})
        z = dict(t_th=bay - 50 * GIO, t_vao=bay - 50 * GIO, chieu=1, gia_vao=44000.0, lai=-0.01, dong=True, t_ra=bay - 48 * GIO, ly_do='cắt lỗ',
                 nn=dict(nhan='ĐÚNG HƯỚNG RỒI ĐẢO CHIỀU + BỊ QUÉT', cau=['Đã có lúc lãi tạm +0,80%.']))
        lq = dict(tu=bay - 7 * 24 * GIO, den=bay, luc=bay, loi=[], nguon={}, ds={5: [z, dict(z, lai=0.02, nn=dict(nhan='ĐÚNG HƯỚNG NGAY', cau=['ok']))]})
        v = TV.tu_van(GOC, 5, bay, _q=q, _lq=lq)
        if v.startswith('Chưa có'):
            self.skipTest('chua co ket qua chien luoc')
        for k in ('TƯ VẤN CHIẾN LƯỢC 5', '1) ĐÁNH GIÁ CHUNG', '2) LÚC NÀY', 'Tín hiệu 30 phút qua: CÓ: mua', '3) LỆNH 7 NGÀY QUA',
                  'Tổng 2 lệnh đã đóng: 1 thắng, 1 thua', 'Thua do: ĐÚNG HƯỚNG RỒI ĐẢO CHIỀU 1; BỊ QUÉT 1', '4) GỢI Ý', 'không phải khuyến nghị'):
            self.assertIn(k, v)
        self.assertIn('Không có chiến lược số 99', TV.tu_van(GOC, 99, bay, _q=q, _lq=lq))

    def test_lap_pdf(self):
        try:
            import matplotlib                                # noqa: F401
        except ImportError:
            self.skipTest('khong co matplotlib')
        import tempfile, shutil
        g = tempfile.mkdtemp(prefix='n7_')
        try:
            p, chu, ten = TV.lap_pdf(GOC, None, duong_dan=os.path.join(g, 'ds.pdf'))
            if p is None:
                self.skipTest('chua co ket qua chien luoc')
            self.assertEqual(open(p, 'rb').read(5), b'%PDF-')
            self.assertTrue(ten.startswith('tu_van_danh_sach_'))
            p, chu, ten = TV.lap_pdf(GOC, 99, duong_dan=os.path.join(g, 'x.pdf'))
            self.assertIsNone(p)
            self.assertIn('Không có chiến lược số 99', chu)
        finally:
            shutil.rmtree(g, ignore_errors=True)

    def test_bot(self):
        import lavita_bot_telegram as BOT
        goc_lap = TV.lap_pdf
        TV.lap_pdf = lambda goc, so, bay, dd: ('x.pdf', 'chu %s' % so, 'ten.pdf') if so != 99 else (None, 'Không có', '')
        try:
            self.assertEqual(BOT.tra_loi('/tuvan', GOC), dict(tep='x.pdf', ten='ten.pdf', chu='chu None'))
            self.assertEqual(BOT.tra_loi('/tuvan 34', GOC)['chu'], 'chu 34')
            self.assertEqual(BOT.tra_loi('/tuvan 99', GOC), 'Không có')
        finally:
            TV.lap_pdf = goc_lap
        self.assertIn('/tuvan', BOT.TRO_GIUP)
        nut = [b['text'] for h in BOT.ban_phim('/tuvan 34')['keyboard'] for b in h]
        self.assertIn('/tuvan 34', nut)
        self.assertNotIn('/tuvan 34', [b['text'] for h in BOT.ban_phim('/bantin')['keyboard'] for b in h])


if __name__ == '__main__':
    unittest.main()
