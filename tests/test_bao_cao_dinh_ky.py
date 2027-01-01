# -*- coding: utf-8 -*-
"""Bao cao gio / ngay: so lieu gia, khong goi mang."""
import os, sqlite3, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import bao_cao_dinh_ky as K   # noqa: E402

GIO = K.GIO
T0 = 1798758000000 // GIO * GIO          # 01/01/2027, dau gio


def bang():
    d = lambda a: {'1h': a, '4h': a, '24h': a, '7d': a, '30d': a}
    b = dict(oi=1e5, oi_doi={1: .1, 4: 1, 24: 3.0}, ls=1.9, ls_cu={4: 2.0, 24: 1.5}, top=1.9, top_cu={4: 1.9, 24: 1.8}, taker={1: 1.0, 4: 1.1, 24: 1.0}, funding=.01)
    return 'ETF: KHÔNG LẤY ĐƯỢC (KeyError)\nxong', dict(x=dict(luc=T0 // 1000 + 360, gia_btc=50000.0, duong=[], coin={'BTCUSDT': d(1.0), 'AAAUSDT': d(5.0), 'BBBUSDT': d(-5.0)}), dong_tien=dict(btc=b))


def get(u):
    n = 260 if 'interval=1d' in u else 25
    return [[T0, '1', '51000', '49000', str(40000 + i), '1', T0, '1', 0, '1', '1', 0] for i in range(n)]


class DinhKy(unittest.TestCase):
    def setUp(self):
        self.tam = tempfile.TemporaryDirectory()
        self.addCleanup(self.tam.cleanup)
        self.db, self.d100 = (os.path.join(self.tam.name, x) for x in ('a.sqlite', 'b.sqlite'))
        self.muc = os.path.join(self.tam.name, 'bc')
        c = sqlite3.connect(self.db)
        c.execute('CREATE TABLE klines(symbol, interval, open_time, close)')
        c.execute('CREATE TABLE forecasts(symbol, horizon, created_ts, target_ts, price_now, q05, q15, q50, q85, q95, actual, hit70, hit90, up_correct)')
        for h, _, n in K.KHUNG_DB:
            c.execute('INSERT INTO forecasts VALUES(?,?,?,?,?,?,?,?,?,?,NULL,NULL,NULL,NULL)', ('BTCUSDT', h, T0, T0 + n * GIO, 5e4, 49000, 49500, 5e4, 50500, 51000))
        c.executemany("INSERT INTO klines VALUES('BTCUSDT','1h',?,?)", [(T0, 50200.0), (T0 + 3 * GIO, 50800.0), (T0 + 23 * GIO, 52000.0)])
        c.commit(); c.close()
        c = sqlite3.connect(self.d100)
        c.execute('CREATE TABLE do(luc, sym, gia)')
        c.executemany("INSERT INTO do VALUES(?,'AAAUSDT',?)", [(T0 + 400000, 10.0), (T0 + 24 * GIO + 400000, 11.0)])
        c.commit(); c.close()
        self.kw = dict(get=get, db=self.db, chay_bang=bang, doc_100=lambda: None, tep_bc='khong_co')

    def lap(self, loai, **kw):
        return K.lap(loai, muc=self.muc, drive=False, **self.kw, **kw)

    def test_gio_khong_goi_ai_va_neu_phan_thieu(self):
        r = self.lap('gio', goi=lambda p: self.fail('báo cáo giờ không được gọi AI'))
        self.assertEqual((r['loai'], r['thieu']), ('gio', 1))
        h = K.doc(r['ma'], self.muc).decode('utf-8')
        for x in ('49.500–50.500', 'AAA', 'ETF (KeyError)', K.N.MIEN_TRU):
            self.assertIn(x, h)
        self.assertNotIn('None', h)

    def test_ai_chi_nhan_so_tho(self):
        thay = []
        r = self.lap('ngay', goi=lambda p: (thay.append(p), ('HƯỚNG: TĂNG\nBTC\nGiá 50.000 và <b>99%</b>', 'thu'))[1])
        for x in ('49.500', '50.500', 'nghiêng về', 'mạnh hơn BTC'):       # vung du bao, ket luan, nhom cua phan mem
            self.assertNotIn(x, thay[0])
        h = K.doc(r['ma'], self.muc).decode('utf-8')
        self.assertIn('Hướng: tăng', h)
        self.assertIn('không có trong bảng gốc: 99%', h)
        self.assertNotIn('<b>99', h)

    def test_ai_loi_van_ra_bao_cao(self):
        def hong(p):
            raise RuntimeError('hết lượt')
        r = self.lap('ngay', goi=hong)
        self.assertIn('hết lượt', r['ai_loi'])
        self.assertIn('hết lượt', K.doc(r['ma'], self.muc).decode('utf-8'))

    def test_cham_khi_den_han(self):
        self.lap('ngay', goi=lambda p: ('HƯỚNG: GIẢM\nBTC yếu', 'thu'))
        S = K.tat_ca(self.muc)[0]
        self.assertFalse(K.cham(S, T0 + GIO // 2, self.db, self.d100))
        self.assertEqual(K.cham_het(T0 + 26 * GIO, self.muc, self.db, self.d100), 1)
        c = K.tat_ca(self.muc)[0]['cham']
        self.assertEqual([(c[h]['v70'], c[h]['v90']) for h in ('1h', '4h', '1d')], [(True, True), (False, True), (False, False)])
        self.assertAlmostEqual(c['manh']['tb'], 10.0)
        self.assertAlmostEqual(c['manh']['btc'], 4.0)
        self.assertFalse(c['ai']['dung'])
        self.assertEqual(K.cham_het(T0 + 26 * GIO, self.muc, self.db, self.d100), 0)

    def test_du_bao_cu_hoac_het_han_khong_dung(self):
        self.assertEqual([v['khung'] for v in K.vung_du_bao(T0 + 2 * GIO, self.db)], ['4h', '1d'])
        with self.assertRaises(RuntimeError):
            K.vung_du_bao(T0 + 3 * GIO, self.db)

    def test_lich_bao_cao_ngay_mot_lan(self):
        dem = []

        def lam(loai, muc=None):
            dem.append(loai)
            K._ghi(dict(ma='%s-%s' % (loai.upper(), K.gio(lam.now, '%Y%m%d-%H%M')), loai=loai, luc=lam.now), self.muc)
        moc = T0 - (int(K.gio(T0, '%H')) - 6) * GIO         # 06:00
        for i in range(4):
            lam.now = moc + i * GIO
            K.theo_lich(lam.now, self.muc, lam)
        self.assertEqual(dem, ['gio', 'gio', 'ngay', 'gio', 'gio'])

    def test_xep_loai(self):
        self.assertEqual(K._huong('a', '', 9, 10)['muc'], 'it')
        self.assertEqual(K._huong('a', '', 52, 100)['muc'], 'kem')
        self.assertEqual(K._huong('a', '', 80, 100)['muc'], 'tot')
        self.assertEqual(K._vung('a', '', [(i % 10 < 7, i % 10 < 9) for i in range(100)])['muc'], 'tot')
        self.assertEqual(K._vung('a', '', [(True, True)] * 100)['muc'], 'kem')

    def test_ma_sai(self):
        for x in ('../x', 'GIO-1', None, 'GIO-20270101-0601/..'):
            with self.assertRaises(ValueError):
                K.doc(x, self.muc)


if __name__ == '__main__':
    unittest.main()
