# -*- coding: utf-8 -*-
"""H7 - canh bao RSI nen ngay cua BTC: dung moc, moi ngay 1 tin gop, chi nen ngay vua dong, khong bao lai, khong can pandas, co trong danh sach loai canh bao."""
import math, os, sqlite3, subprocess, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'tests'))
import lavita_canh_bao_tm as CB
import lavita_rsi_btc as RB
import test_h3_so_adx as H3

GIO, NGAY, T0 = RB.GIO, 24 * RB.GIO, H3.T0


def tao(buoc):
    """buoc: danh sach thay doi log tung ngay cua BTC. -> (thu muc goc, gio DONG nen ngay cuoi)."""
    g = tempfile.mkdtemp()
    os.makedirs(os.path.join(g, 'data'))
    c = sqlite3.connect(os.path.join(g, 'data', 'btc.sqlite'))
    c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, volume REAL)')
    c.execute('CREATE TABLE forecasts (symbol TEXT, created_ts INTEGER, horizon TEXT, target_ts INTEGER, price_now REAL, q05 REAL, q15 REAL, q50 REAL, q85 REAL, q95 REAL)')
    gia, x = [], 100.0
    for b in buoc:
        x *= math.exp(b)
        gia.append(x)
    H3.ghi_coin(c, 'BTCUSDT', gia)
    c.commit()
    c.close()
    return g, T0 + len(buoc) * NGAY


NEN = [0.004 if i % 2 else -0.004 for i in range(110)]           # di ngang -> RSI quanh 50


class Moc(unittest.TestCase):
    def test_cac_moc(self):
        self.assertEqual(RB.cac_moc(35, 28, -0.03), ['xuong_30'])
        self.assertEqual(RB.cac_moc(24, 19, -0.04), ['xuong_20'])                      # lan dau hay lan thu hai deu bao
        self.assertEqual(RB.cac_moc(31, 18, -0.12), ['xuong_20', 'giam_10'])           # nhay thang qua 30 xuong duoi 20: chi bao moc sau hon
        self.assertEqual(RB.cac_moc(19, 33, 0.12), ['len_30', 'tang_10'])
        self.assertEqual(RB.cac_moc(69, 72, 0.02), ['len_70'])
        self.assertEqual(RB.cac_moc(18, 17, -0.03), [])                                 # van duoi 20: khong bao lai moi ngay
        self.assertEqual(RB.cac_moc(45, 48, 0.02), [])
        self.assertEqual(sorted(RB.TEN_MOC), sorted(RB.DA_TUNG))

    def test_rsi_ngay_va_tien_le_khong_lay_chinh_dot_hien_tai(self):
        g, dong = tao(NEN + [-0.03] * 12)
        c = H3.mo(g)
        try:
            x = RB.rsi_ngay(c, dong + 5 * 60000)
            self.assertEqual(x['luc'], dong)
            self.assertLess(x['rsi'], 30)
            self.assertGreaterEqual(x['duoi_30'], 7)
            self.assertEqual(x['tien_le']['n7'], 0)                                     # ca lich su chi co dot nay -> khong co tien le
            self.assertIn('Chưa có tiền lệ', RB.cau_tien_le(x))
            self.assertEqual(RB.rsi_ngay(c, dong - 3 * GIO)['luc'], dong - NGAY)         # nen ngay chua dong -> dung nen truoc
        finally:
            c.close()

    def test_co_tien_le_khi_lich_su_co_dot_truoc(self):
        g, dong = tao(NEN + [-0.03] * 10 + [0.03] * 25 + NEN[:20] + [-0.03] * 9)
        c = H3.mo(g)
        try:
            x = RB.rsi_ngay(c, dong + 5 * 60000)
        finally:
            c.close()
        self.assertEqual(x['tien_le']['n7'], 1)
        self.assertIn('1 lần', RB.cau_tien_le(x))


class SuKien(unittest.TestCase):
    def test_xuong_duoi_30_roi_khong_bao_lai(self):
        buoc = NEN + [-0.03] * 3
        vt = None
        for k in range(1, 12):                                                           # tim ngay RSI vua cat xuong 30
            g, dong = tao(NEN + [-0.03] * k)
            sk = RB.su_kien(g, dong + 5 * 60000)
            if sk and 'xuong_30' in sk[0]['moc']:
                vt = k
                break
        self.assertIsNotNone(vt)
        s = sk[0]
        self.assertEqual((s['loai'], s['coin']), ('rsi_btc', 'BTCUSDT'))
        self.assertIn('RSI nến ngày xuống dưới 30', s['tieu_de'])
        self.assertIn('22 đợt', s['noi_dung'])
        self.assertIn('KHÔNG đặt lệnh', s['noi_dung'])
        for cam in ('nên mua', 'nên bán'):
            self.assertNotIn(cam, s['noi_dung'])
        g, dong = tao(NEN + [-0.03] * vt + [-0.004])                                     # hom sau van duoi 30, chua xuong 20: im lang
        self.assertEqual(RB.su_kien(g, dong + 5 * 60000), [])

    def test_bat_manh_gop_nhieu_moc_vao_1_tin(self):
        g, dong = tao(NEN + [-0.03] * 12 + [0.25])
        sk = RB.su_kien(g, dong + 5 * 60000)
        self.assertEqual(len(sk), 1)
        self.assertIn('tang_10', sk[0]['moc'])
        self.assertIn('len_30', sk[0]['moc'])
        self.assertIn(' + ', sk[0]['tieu_de'])
        self.assertIn('RSI hết quá bán KHÔNG có nghĩa giá đã lên lại', sk[0]['noi_dung'])

    def test_nen_cu_va_thieu_du_lieu(self):
        g, dong = tao(NEN + [-0.03] * 12 + [0.25])
        self.assertEqual(RB.su_kien(g, dong + 40 * GIO), [])                             # du lieu khong duoc cap nhat: nen ngay da cu -> khong bao
        self.assertEqual(RB.su_kien(tempfile.mkdtemp(), dong), [])
        g2, d2 = tao(NEN[:40])
        self.assertEqual(RB.su_kien(g2, d2 + 5 * 60000), [])

    def test_qua_canh_bao_tu_dong_chi_gui_1_lan(self):
        self.assertIn('rsi_btc', CB.LOAI)
        self.assertTrue(CB.MAC_DINH['loai']['rsi_btc'])
        g, dong = tao(NEN + [-0.03] * 12 + [0.25])
        luc = dong + 3 * GIO                                                             # 10 gio sang: ngoai gio yen lang
        tin = []
        r1 = [x for x in CB.quet(g, luc, gui=lambda t: tin.append(t) or True, coins=['BTCUSDT']) if x['loai'] == 'rsi_btc']
        self.assertEqual(len(r1), 1)
        self.assertTrue(r1[0]['da_gui'])
        self.assertTrue(any('BTC tăng từ 10% trong một ngày'.upper() in t.upper() for t in tin))
        r2 = [x for x in CB.quet(g, luc + GIO, gui=lambda t: tin.append(t) or True, coins=['BTCUSDT']) if x['loai'] == 'rsi_btc']
        self.assertEqual(r2, [])

    def test_khong_can_pandas(self):
        ma = ('import sys\nsys.path.insert(0, %r)\nimport lavita_rsi_btc, lavita_canh_bao_tm\n'
              'assert "pandas" not in sys.modules and "numpy" not in sys.modules\nprint("OK")' % GOC)
        r = subprocess.run([sys.executable, '-c', ma], capture_output=True, text=True)
        self.assertIn('OK', r.stdout, r.stderr)


if __name__ == '__main__':
    unittest.main()
