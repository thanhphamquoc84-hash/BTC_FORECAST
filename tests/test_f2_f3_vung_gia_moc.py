# -*- coding: utf-8 -*-
"""F2 + F3 - vung gia dong 4 muc, xac suat cham, moc ho tro / khang cu, phep do "moc co can gia khong", trang, bot. """
import json, os, sqlite3, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import numpy as np
import pandas as pd
import lavita_bien_do as BD
import lavita_moc_gia as MG

GIO = BD.GIO
T0 = 1790000000000 // GIO * GIO


def nen(n=9000, hat=2, bat_dau='2023-08-01', sd=0.01):
    r = np.random.default_rng(hat)
    c = 100 * np.exp(np.cumsum(r.normal(0, sd, n)))
    h, l = c * (1 + r.uniform(0, 0.004, n)), c * (1 - r.uniform(0, 0.004, n))
    return pd.DataFrame(dict(high=h, low=l, close=c), index=pd.date_range(bat_dau, periods=n, freq='1h'))


class VungDongVaXsCham(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tk = BD.hoc_va_kiem({'A': nen(9000, 3), 'B': nen(9000, 4, sd=0.02)})

    def test_vung_dong(self):
        x = self.tk['he_so']['1d']
        self.assertLess(x['70']['Zd'], 0)
        self.assertGreater(x['70']['Zt'], 0)
        self.assertLess(x['90']['Zd'], x['70']['Zd'])
        self.assertLess(x['70']['Zt'], x['70']['A'])                       # vung gia dong hep hon bien do ca khung
        self.assertAlmostEqual(self.tk['kiem_dong']['1h']['70'], 0.70, delta=0.05)
        b = BD.bien_do(100.0, 0.01, self.tk)['1d']['70']
        self.assertLess(b['duoi'], b['dong_duoi'])
        self.assertLess(b['dong_tren'], b['tren'])

    def test_xs_cham(self):
        tk = self.tk
        self.assertEqual(len(tk['pv']['1d']['a']), 99)
        p = [BD.xs_cham(tk, '1d', k, 'len') for k in (0.2, 0.5, 1.0, 2.0, 4.0)]
        self.assertEqual(p, sorted(p, reverse=True))                       # cang xa cang kho cham
        self.assertGreater(p[0], 0.7)
        self.assertLess(p[-1], 0.05)
        self.assertEqual(BD.xs_cham(tk, '1d', 99.0, 'xuong'), 0.005)       # ngoai luoi: khong ngoai suy
        self.assertIsNone(BD.xs_cham({}, '1d', 1.0, 'len'))
        for x in tk['kiem_cham']['4h']:                                    # du bao sat thuc te o phan kiem (du lieu gia dong nhat)
            self.assertAlmostEqual(x['len_du_bao'], x['len_that'], delta=0.04)

    def test_file_that(self):
        tk = BD.doc_thong_ke(GOC)
        for key, _, _ in BD.KHUNG:
            for P in ('50', '70', '80', '90'):
                self.assertAlmostEqual(tk['kiem_dong'][key][P], int(P) / 100, delta=0.03, msg='%s %s' % (key, P))
        for key in ('1h', '4h', '8h', '1d'):
            for x in tk['kiem_cham'][key]:
                self.assertAlmostEqual(x['len_du_bao'], x['len_that'], delta=0.02)
                self.assertAlmostEqual(x['xuong_du_bao'], x['xuong_that'], delta=0.02)


class Moc(unittest.TestCase):
    def test_tim_moc(self):
        n = 2200
        c = [100 + 3 * np.sin(i / 40.0) for i in range(n)]
        h, l = [x + 0.2 for x in c], [x - 0.2 for x in c]
        moc = MG.tim_moc(h, l, c)
        nguon = {m['nguon'] for m in moc}
        for can in ('day_24', 'dinh_24', 'day_2160', 'dinh_2160', 'ma_50', 'ma_200', 'ma_1200', 'xoay_dinh', 'xoay_day'):
            self.assertIn(can, nguon, can)
        d = {m['nguon']: m for m in moc}
        self.assertAlmostEqual(d['dinh_2160']['gia'], max(h[-2160:]))
        self.assertAlmostEqual(d['ma_200']['gia'], sum(c[-200:]) / 200)
        self.assertGreaterEqual(d['xoay_dinh']['so_lan'], 2)               # song deu: cac dinh trung nhau -> gom thanh 1 vung

    def test_xoay_khong_nhin_truoc(self):
        n = 800
        c = [100 + 3 * np.sin(i / 40.0) for i in range(n)]
        h, l = [x + 0.2 for x in c], [x - 0.2 for x in c]
        h[-5] = 200.0                                                      # dinh qua moi (chua du 12 nen sau) -> chua duoc tinh la dinh xoay
        self.assertFalse(any(m['nguon'] == 'xoay_dinh' and m['gia'] > 150 for m in MG.tim_moc(h, l, c)))

    def test_ghep(self):
        tk = BD.hoc_va_kiem({'A': nen(9000, 3)})
        moc = [dict(gia=95.0, ten='Đáy 24 giờ', nguon='day_24'), dict(gia=95.0, ten='Đáy 7 ngày', nguon='day_168'), dict(gia=101.0, ten='MA50 (1 giờ)', nguon='ma_50'),
               dict(gia=140.0, ten='Đỉnh 90 ngày', nguon='dinh_2160')]
        g = MG.ghep(100.0, 0.01, moc, tk)
        self.assertEqual([m['gia'] for m in g], [140.0, 101.0, 95.0])      # cao -> thap, 2 day trung gia gop lam 1
        self.assertIn('7 ngày', g[2]['ten'])
        self.assertEqual((g[0]['vai_tro'], g[2]['vai_tro']), ('kháng cự', 'hỗ trợ'))
        self.assertGreater(g[1]['khung']['1d']['xs'], g[0]['khung']['1d']['xs'])       # moc gan de cham hon moc xa
        self.assertGreater(g[1]['khung']['1w']['xs'], g[1]['khung']['1h']['xs'])       # khung dai de cham hon
        self.assertTrue(g[1]['khung']['1d']['trong'])
        self.assertFalse(g[0]['khung']['1d']['trong'])                     # +40% ngoai bien do 1 ngay

    def test_do_moc(self):
        coin = {'A': nen(12000, 5, '2023-06-01'), 'B': nen(12000, 6, '2023-06-01')}
        tk = BD.hoc_va_kiem(coin)
        d = MG.do_moc(coin, tk)
        self.assertEqual(d['khung'], '1d')
        ten = [m['ten'] for m in d['moc']]
        self.assertIn('Đáy 7 ngày', ten)
        for m in d['moc']:
            self.assertGreater(m['n'], 30)
            self.assertTrue(0.5 < m['ty_le'] < 1.6, m)                     # buoc ngau nhien: moc khong the can manh
        that = MG.doc_thong_ke(GOC)
        self.assertIsNotNone(that, 'thieu thong_ke/moc_gia.json')
        self.assertGreaterEqual(len(that['moc']), 6)


class HienTaiTrangBot(unittest.TestCase):
    def _goc(self):
        g = tempfile.mkdtemp()
        os.makedirs(os.path.join(g, 'data'))
        os.makedirs(os.path.join(g, 'thong_ke'))
        with open(os.path.join(GOC, 'thong_ke', 'bien_do.json'), encoding='utf-8') as f, open(os.path.join(g, 'thong_ke', 'bien_do.json'), 'w', encoding='utf-8') as o:
            o.write(f.read())
        kl = nen(2300, 7)
        c = sqlite3.connect(os.path.join(g, 'data', 'btc.sqlite'))
        c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, volume REAL)')
        for i, r in enumerate(kl.itertuples()):
            c.execute('INSERT INTO klines VALUES (?,?,?,?,?,?,?,?)', ('BTCUSDT', '1h', T0 + i * GIO, r.close, r.high, r.low, r.close, 1))
        c.commit()
        c.close()
        return g, T0 + 2300 * GIO + 5

    def test_hien_tai_bot_trang(self):
        g, bay_gio = self._goc()
        ra = MG.tinh_hien_tai(g, coins=['BTCUSDT', 'KHONGCO'], bay_gio=bay_gio)
        x = ra['coin']['BTCUSDT']
        self.assertEqual(list(ra['coin']), ['BTCUSDT'])
        self.assertTrue(any(m['cach'] > 0 for m in x['moc']) and any(m['cach'] < 0 for m in x['moc']))
        self.assertIn('dong_duoi', x['bien_do']['1d']['70'])
        vb = MG.van_ban(g, 'BTCUSDT', '4h')
        for can in ('MỐC GIÁ BTC – khung 4 giờ', 'KHÁNG CỰ', 'HỖ TRỢ', 'chạm:', 'không phải khuyến nghị đầu tư'):
            self.assertIn(can, vb, can)
        d_ = vb.split('\n')                                                            # B3 mau chung
        self.assertTrue(d_[1].startswith('KẾT LUẬN: ') and d_[-1].startswith('Số liệu '), vb)
        for cam in ('nên mua', 'nên bán'):
            self.assertNotIn(cam, vb)
        self.assertNotIn('chạm: 0%', vb)                                   # qua nho -> ghi "dưới 1%"
        import lavita_bot_telegram as BOT
        self.assertIn('khung 1 ngày', BOT.tra_loi('/moc', g))
        self.assertIn('khung 1 tuần', BOT.tra_loi('/moc btc 1w', g))
        self.assertIn('Chưa có mốc giá của ETH', BOT.tra_loi('/moc eth', g))
        self.assertLess(max(len(d) for d in BOT.TRO_GIUP.split('\n')), 75)
        import trang_vung_gia as T
        import xu_huong as XH
        cu = dict(XH._G)
        try:
            XH._gan_mac_dinh()
            XH._G['goc'] = g
            d = T.tt(dict(coin='btcusdt'))
            trong = T.tt(dict(coin='ETHUSDT'))
        finally:
            XH._G.clear()
            XH._G.update(cu)
        self.assertTrue(d['co'])
        self.assertEqual(d['mo_hinh'], {})                                 # CSDL thu khong co bang forecasts -> khong loi, de trong
        self.assertEqual(len(d['khung']), 5)
        self.assertFalse(trong['co'])
        self.assertEqual((T.TRANG['ma'], T.TRANG['khi_mo']), ('vung-gia', 'vgTai()'))

    def test_hien_ca_hai_cach_tinh(self):
        """Anh Thanh yeu cau (21/11): dung CA HAI - da dieu chinh theo che do bien dong va chua dieu chinh."""
        tk = BD.doc_thong_ke(GOC)
        cd = tk['chua_dc']
        for k in ('he_so', 'pv', 'kiem', 'kiem_dong', 'kiem_cham', 'kiem_che_do'):
            self.assertEqual(set(cd[k]), {x[0] for x in BD.KHUNG}, k)
        self.assertTrue(all(v == 0.0 for v in cd['g'].values()))
        self.assertGreater(cd['kiem_che_do']['1w']['rat_cao']['trung'], tk['kiem_che_do']['1w']['rat_cao']['trung'] + 0.1)   # chua dieu chinh: qua rong luc bien dong manh
        self.assertLess(cd['kiem_che_do']['1w']['yen']['trung'], tk['kiem_che_do']['1w']['yen']['trung'] - 0.1)              # ... va qua hep luc yen
        g, bay_gio = self._goc()
        # lam cho nen cuoi bien dong manh de 2 cach tinh khac nhau ro
        c = sqlite3.connect(os.path.join(g, 'data', 'btc.sqlite'))
        r = c.execute('SELECT open_time, close FROM klines ORDER BY open_time DESC LIMIT 60').fetchall()
        for i, (t, x) in enumerate(r):
            c.execute('UPDATE klines SET close=?, high=?, low=? WHERE open_time=?', (x * (1 + 0.04 * (-1) ** i), x * 1.05, x * 0.95, t))
        c.commit()
        c.close()
        ra = MG.tinh_hien_tai(g, coins=['BTCUSDT'], bay_gio=bay_gio)['coin']['BTCUSDT']
        self.assertGreater(ra['sigma'], ra['sigma_thuong'] * 1.3)
        a, b = ra['bien_do']['1w']['70'], ra['bien_do_chua_dc']['1w']['70']
        self.assertLess(a['tren'] - a['duoi'], b['tren'] - b['duoi'])       # dang bien dong manh: ban da dieu chinh hep hon
        self.assertAlmostEqual(ra['bien_do']['1h']['70']['tren'] / ra['bien_do_chua_dc']['1h']['70']['tren'], 1.0, places=3)   # khung 1 gio: muc keo = 0 (he so 2 bo lech nhau rat nho do mau hoc khac vai nen dau)
        self.assertTrue(any(m['khung']['1w'].get('xs_chua_dc') is not None for m in ra['moc']))
        vb = MG.van_ban(g, 'BTCUSDT', '1w')
        self.assertIn('Chưa điều chỉnh theo mức dao động', vb)
        BD.tinh_hien_tai(g, coins=['BTCUSDT'], bay_gio=bay_gio)
        vb = BD.van_ban(g, 'BTCUSDT', '70')
        self.assertIn('chưa điều chỉnh:', vb)
        self.assertIn('mức dao động đang CAO', vb.lower().replace('cao', 'CAO'))
        import trang_vung_gia as T
        import xu_huong as XH
        cu = dict(XH._G)
        try:
            XH._gan_mac_dinh()
            XH._G['goc'] = g
            d = T.tt(dict(coin='BTCUSDT'))
        finally:
            XH._G.clear()
            XH._G.update(cu)
        self.assertTrue(d['che_do'] and d['che_do_chua_dc'] and d['g'])
        self.assertIn('bien_do_chua_dc', d['du_lieu'])
        self.assertIn('id="vgCheDo"', T.TRANG['html'])

    def test_lich_menu_tu_dien(self):
        import lavita_cap_nhat as CN
        with open(CN.__file__, encoding='utf-8') as f:
            self.assertIn("__import__('lavita_moc_gia').moi_gio(", f.read())
        import khung as K
        self.assertEqual(K.nhom_cua('vung-gia')[2], 'Phân tích coin')
        import lavita_tu_dien as TD
        for ma in ('vung_dong_tk', 'xs_cham', 'ho_tro_khang_cu'):
            self.assertIn(ma, TD.THEO_MA)
        loi = []
        MG.moi_gio(tempfile.mkdtemp(), log=loi.append)
        self.assertEqual(loi, [])


if __name__ == '__main__':
    unittest.main()
